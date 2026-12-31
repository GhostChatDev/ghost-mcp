#!/usr/bin/env python3
"""Reads the attack table of a boss and says what is unfair or missing, before anybody draws or codes him.

  python3 boss_check.py demo OUT_FOLDER            our invented boss passes, five spoiled copies are caught
  python3 boss_check.py check boss.json OUT_FOLDER your own boss (copy OUT_FOLDER/boss.json from the demo and change it)

Writes boss.png (time lines and a card for each attack) and report.txt. Exit 0: fair. Exit 1: something is unfair.
Needs Pillow. Times are steps (60 = 1 second). Lengths are body heights of the hero, counted from the boss's front to the arena's far end."""
import copy, json, math, os, sys
from PIL import Image, ImageDraw, ImageFont

BOSS = {
    "name": "Ossa Tare, the Weighmaster", "idea": "The floor is a pair of scales: the heavier side sinks.", "health": 560, "arena": 18, "calm": 70,
    "hero": {"health": 100, "eyes": 18, "walk": 0.075, "jump_high": 1.9, "jump_steps": 42, "duck": 0.85, "dodge_safe": [2, 20], "parry_safe": [2, 11],
             "cut": {"sign": 9, "hits": 3, "back": 14, "damage": 9}, "windows_used": 0.6},
    # sign: steps you can see it coming; hits: steps it hurts; open: steps you may strike him after it; area: from, to, low, high
    "attacks": {
        "low hook": {"sign": 40, "hits": 6, "open": 48, "damage": 16, "area": [0, 4.5, 0, 0.7], "answers": ["jump", "dodge"], "pose": "arm far behind him, low", "sound": "chain drags"},
        "hook back": {"sign": 22, "hits": 6, "open": 44, "damage": 12, "after": "low hook", "area": [0, 4.5, 0, 0.7], "answers": ["jump"], "pose": "same arm, turned round", "sound": "chain drags, higher"},
        "iron weight": {"sign": 54, "hits": 5, "open": 62, "damage": 26, "area": [1.5, 4.0, 0, 3], "answers": ["walk", "dodge"], "pose": "both hands over his head", "sound": "a deep breath in"},
        "coins": {"sign": 34, "hits": 10, "open": 30, "damage": 10, "aimed": True, "area": [5, 18, 0, 1.4], "answers": ["walk", "dodge"], "pose": "hand in his coat", "sound": "coins ring"},
        "stamp": {"sign": 44, "hits": 4, "open": 56, "damage": 14, "area": [0, 18, 0, 0.35], "answers": ["jump"], "pose": "one knee at his chest", "sound": "wood creaks"},
        "chain whip": {"sign": 32, "hits": 5, "open": 40, "damage": 14, "area": [0, 8, 0.95, 2.2], "answers": ["duck", "dodge"], "pose": "arm straight up, chain turns", "sound": "a whistle that rises"},
        "high tide": {"sign": 128, "hits": 30, "open": 70, "damage": 28, "area": [0, 9, 0, 1.6], "answers": ["walk"], "pose": "he pulls the bell rope", "sound": "the bell, three times"}},
    "phases": [
        {"from": 1.0, "rest": 44, "order": ["low hook", "iron weight", "low hook", "coins"]},
        {"from": 0.65, "rest": 34, "order": ["stamp", "low hook", "hook back", "coins", "iron weight"]},
        {"from": 0.3, "rest": 26, "order": ["high tide", "chain whip", "low hook", "hook back", "stamp", "coins"]}]}
SPOILED = {  # what is wrong: (how, a word that must stand in the finding)
    "a big blow after a wink": (lambda b: b["attacks"]["iron weight"].update(sign=16), "iron weight"),
    "two attacks, one sign": (lambda b: b["attacks"]["chain whip"].update(pose="one knee at his chest", sound="wood creaks"), "look alike"),
    "a corner where nothing comes": (lambda b: [p["order"].remove("coins") for p in b["phases"]] + [p["order"].remove("stamp") for p in b["phases"][1:]], "stand"),
    "never a moment to strike": (lambda b: [a.update(open=14) for a in b["attacks"].values()], "strike"),
    "a jump that is too low": (lambda b: b["attacks"]["low hook"].update(area=[0, 4.5, 0, 1.85]), "jump")}

def works(answer, a, hero, arena):
    """Can a hero who sees the sign and then reacts really do this? Returns (yes, why not)."""
    left = a["sign"] - (hero["eyes"] if "after" not in a else hero["eyes"] - 6)  # the second blow of a chain is expected
    lo, hi, bottom, top = a["area"]
    if answer == "jump":
        if top >= hero["jump_high"] - 0.1: return False, "it is as high as the jump"
        part = math.sqrt(1 - top / hero["jump_high"]); up = hero["jump_steps"] / 2 * (1 - part); air = hero["jump_steps"] * part
        return (left >= up and air >= a["hits"] + 6), f"needs {up:.0f} steps to get up and {a['hits'] + 6} in the air, has {left} and {air:.0f}"
    if answer == "duck": return bottom >= hero["duck"] and left >= 4, "it is too low to go under, or too quick"
    if answer in ("dodge", "parry"):
        s = hero[answer + "_safe"]; return left >= s[0] + 1 and (a["hits"] <= s[1] - s[0] - 4 if answer == "dodge" else a.get("parry", True)), f"{left} steps to press, safe for {s[1] - s[0]}, it hurts for {a['hits']}"
    if answer == "walk":
        if a.get("aimed"): far = 0.8                                 # an aimed shot flies to where you stood
        elif lo > 0.6 and hi < arena: far = (hi - lo) / 2            # out at the nearer end
        elif hi < arena: far = hi - max(lo, 1.0)                     # the hero stood beside him, one body height away
        else: far = arena - lo if lo > 0.6 else 999
        need = far / hero["walk"]; return left >= need, f"needs {need:.0f} steps to get out, has {left}"
    return False, "nobody knows this answer"

def beats(b, p):
    """One round of a phase: name, sign, hits, open, rest. Between two blows of a chain there is no time to strike."""
    at, o = b["attacks"], p["order"]
    return [(n, at[n]["sign"], at[n]["hits"]) + ((0, 6) if at[o[(i + 1) % len(o)]].get("after") == n else (at[n]["open"], p["rest"])) for i, n in enumerate(o)]

def study(b):
    bad, note, hero, arena, at = [], [], b["hero"], b["arena"], b["attacks"]
    for n, a in at.items():
        least = 14 if "after" in a else 24
        if a["sign"] < least: bad.append(f"{n}: a sign of {a['sign']} steps, at least {least} are needed")
        if a["damage"] > 0.55 * a["sign"] + 2: bad.append(f"{n}: {a['damage']} damage after only {a['sign']} steps of sign: longer sign or less damage")
        if a["damage"] > 0.4 * hero["health"]: bad.append(f"{n}: takes over 40 % of the hero's health")
        good = [x for x in a["answers"] if works(x, a, hero, arena)[0]]
        for x in a["answers"]:
            if x not in good: bad.append(f"{n}: the answer '{x}' does not work: {works(x, a, hero, arena)[1]}")
        if not good: bad.append(f"{n}: no answer works at all")
    names = list(at)
    for i, n in enumerate(names):
        for m in names[i + 1:]:
            same = [k for k in ("pose", "sound") if at[n].get(k) == at[m].get(k)]
            if same and set(at[n]["answers"]) != set(at[m]["answers"]): bad.append(f"{n} and {m} look alike ({', '.join(same)}) but want different answers")
    cut = hero["cut"]; whole = sum(cut.values()) - cut["damage"]; seconds = 0; known = set(); b["time"] = []
    for i, p in enumerate(b["phases"]):
        o = p["order"]; w = f"phase {i + 1}"; go = beats(b, p)
        free = sum(x[3] + x[4] for x in go); total = sum(x[1] + x[2] for x in go) + free
        cuts = [max(0, (x[3] - 6 - cut["sign"] - cut["hits"]) // whole + 1) for x in go]  # 6 steps to notice the chance
        strikes = sum(1 for c in cuts if c)
        for n in o:
            if "after" in at[n] and o[o.index(n) - 1] != at[n]["after"]: bad.append(f"{w}: {n} must follow {at[n]['after']}, alone its sign is too short")
        if strikes < len(o) / 2: bad.append(f"{w}: only after {strikes} of {len(o)} attacks is there time to strike him")
        if not 0.35 <= free / total <= 0.72: bad.append(f"{w}: {free / total:.0%} of the time is free for you, good is 35 to 72 %")
        places = [x / 2 for x in range(1, int(arena * 2) + 1)]
        calm = [x for x in places if not any(at[n]["area"][0] <= x <= at[n]["area"][1] for n in o)]
        if len(calm) > 2: bad.append(f"{w}: whoever stands {calm[0]:g} to {calm[-1]:g} body heights away is never attacked")
        kinds = {at[n]["answers"][0] for n in o}
        if len(kinds) < 2: bad.append(f"{w}: one answer beats every attack")
        new = [n for n in dict.fromkeys(o) if n not in known]
        if i and len(new) > 2: bad.append(f"{w}: {len(new)} new attacks at once, at most 2")
        if i and not new: note.append(f"{w}: nothing new happens")
        known |= set(o); health = b["health"] * (p["from"] - (b["phases"][i + 1]["from"] if i + 1 < len(b["phases"]) else 0))
        rounds = health / max(1, sum(cuts) * cut["damage"] * hero["windows_used"]); s = (rounds * total + b["calm"]) / 60; seconds += s
        b["time"].append((free / total, s, new))
    for n in at:
        if n not in known: note.append(f"{n} is in no phase")
    b["seconds"] = seconds; mean = sum(a["damage"] for a in at.values()) / len(at); b["mistakes"] = math.ceil(hero["health"] / mean)
    if not 45 <= seconds <= 200: bad.append(f"the fight takes about {seconds:.0f} s, good is 45 to 200")
    if not 4 <= b["mistakes"] <= 9: bad.append(f"the hero may make {b['mistakes']} mistakes, good is 4 to 9")
    return bad, note

def report(b, bad, note):
    out = [f"{b['name']}. {b['idea']}", f"about {b['seconds']:.0f} s for a calm player who uses {b['hero']['windows_used']:.0%} of his chances, {b['mistakes']} mistakes allowed"]
    out += [f"phase {i + 1}: {f:.0%} of the time is yours, about {s:.0f} s, new: {', '.join(n)}" for i, (f, s, n) in enumerate(b["time"])]
    return out + ["UNFAIR: " + x for x in bad] + ["NOTE: " + x for x in note] + ([] if bad else ["FAIR"])

INK, SOFT = "#191919", "#666666"; SIGN, HURT, OPEN, REST = "#f2a600", "#dc3c3d", "#0aac23", "#e4e6e9"
def font(s): return ImageFont.load_default(s)

def draw(b, bad, path, title=""):
    at = b["attacks"]; rows = len(b["phases"]); n = len(at); cols = 4; cw, ch = 355, 250; top = 200 + rows * 92
    im = Image.new("RGB", (1500, top + 60 + ch * math.ceil(n / cols)), "white"); d = ImageDraw.Draw(im)
    d.text((40, 22), title or b["name"], INK, font(30)); d.text((40, 62), b["idea"], SOFT, font(20))
    d.text((40, 92), ("UNFAIR: " + bad[0] + (f" (and {len(bad) - 1} more)" if len(bad) > 1 else "")) if bad else f"FAIR. About {b['seconds']:.0f} seconds, {b['mistakes']} mistakes allowed.", "#b42324" if bad else "#0a7a18", font(20))
    for j, (c, w) in enumerate(((SIGN, "sign: you see it coming"), (HURT, "it hurts"), (OPEN, "you may strike"), (REST, "rest"))):
        x = 40 + [0, 235, 345, 500][j]; d.rectangle((x, 134, x + 16, 150), c); d.text((x + 23, 131), w, SOFT, font(17))
    longest = max(sum(sum(x[1:]) for x in beats(b, p)) for p in b["phases"]); px = 1310 / longest
    for i, p in enumerate(b["phases"]):
        y = 178 + i * 92; x = 150; d.text((40, y + 6), f"Phase {i + 1}", INK, font(20)); d.text((40, y + 32), f"from {p['from']:.0%}", SOFT, font(16))
        for k, *parts in beats(b, p):
            d.text((x + 2, y + 44), k, INK, font(15))
            for w, c in zip(parts, (SIGN, HURT, OPEN, REST)):
                if w: d.rectangle((x, y, x + w * px - 2, y + 38), c); x += w * px
    d.text((40, top - 18), "Each attack in the step it hurts: red is where, the figure does the first answer", INK, font(20))
    for i, (k, a) in enumerate(at.items()):
        x0, y0 = 40 + i % cols * cw, top + 18 + i // cols * ch; w = cw - 20; d.rectangle((x0, y0, x0 + w, y0 + ch - 18), "#f7f7f8")
        u = 13.2; base = y0 + 118; fx = x0 + 72; lo, hi, bottom, up = a["area"]; hy = 26        # u: one body height across, hy: one body height up
        where = min(6.5 if a.get("aimed") else max(2.2, lo + 1.0), 16)
        if a.get("aimed"): d.line((fx - 14, base - 58, fx + where * u, base - 14), HURT, 3); lo, hi = where - .6, where + .6
        d.rectangle((fx + lo * u, base - up * hy, fx + hi * u, base - bottom * hy), "#f3b0b0"); d.rectangle((fx + lo * u, base - bottom * hy - 3, fx + hi * u, base - bottom * hy), HURT)
        d.polygon([(fx - 58, base), (fx - 52, base - 62), (fx - 36, base - 80), (fx - 14, base - 62), (fx - 2, base)], fill="#3b4252")
        ans = a["answers"][0]; hx = fx + where * u; rise = 0; tall = hy
        if ans == "jump": rise = min(1.5, up + .8) * hy; d.arc((hx - 22, base - rise - 14, hx + 22, base + rise + 10), 180, 360, SOFT, 2)
        if ans == "duck": tall = hy * .8
        if ans == "walk":
            to = where * u + 22 if a.get("aimed") else (hi + 1) * u; d.line((hx + 6, base - 9, fx + to, base - 9), SOFT, 2); d.polygon([(fx + to, base - 14), (fx + to + 8, base - 9), (fx + to, base - 4)], fill=SOFT); hx = fx + to + 17
        d.rounded_rectangle((hx - 6, base - rise - tall, hx + 6, base - rise - 1), 5, "#257de0"); d.line((x0 + 8, base + 1, x0 + w - 8, base + 1), INK, 2)
        d.text((x0 + 12, y0 + 8), k, INK, font(19)); d.text((x0 + 12, y0 + 128), f"sign {a['sign']}, hurts {a['hits']}, open {a['open']}, damage {a['damage']}", INK, font(16))
        d.text((x0 + 12, y0 + 152), "You see: " + a["pose"], SOFT, font(15)); d.text((x0 + 12, y0 + 174), "You hear: " + a["sound"], SOFT, font(15)); d.text((x0 + 12, y0 + 199), "Answer: " + " or ".join(a["answers"]), INK, font(17))
    im.save(path, optimize=True)

def main():
    if (sys.argv[1:2], len(sys.argv)) not in ((["demo"], 3), (["check"], 4)): print(__doc__); return 2
    out = sys.argv[-1]; os.makedirs(out, exist_ok=True); demo = sys.argv[1] == "demo"
    b = copy.deepcopy(BOSS) if demo else json.load(open(sys.argv[2], encoding="utf-8"))
    if demo: json.dump(BOSS, open(os.path.join(out, "boss.json"), "w", encoding="utf-8"), indent=1)
    bad, note = study(b); text = report(b, bad, note); draw(b, bad, os.path.join(out, "boss.png")); ok = not bad
    for name, (spoil, word) in SPOILED.items() if demo else ():
        s = copy.deepcopy(BOSS); spoil(s); found = study(s)[0]; caught = any(word in f for f in found); ok &= caught
        text += ["", f"Spoiled on purpose: {name}: " + ("caught" if caught else "MISSED")] + ["  " + f for f in found]
        if word == "stand": draw(s, found, os.path.join(out, "spoiled.png"), "Spoiled on purpose: " + name)
    open(os.path.join(out, "report.txt"), "w", encoding="utf-8").write("\n".join(text) + "\n"); print("\n".join(text))
    if demo: print("PASS" if ok else "FAIL")
    return 0 if ok else 1

def start():
    if sys.argv[1:2] != ["check"]: return main()
    try: return main()
    except OSError as e: print(f"cannot open {sys.argv[2]}: {e.strerror}"); return 2
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration, ZeroDivisionError) as e:
        print(f"{sys.argv[2]} is not a whole boss ({type(e).__name__}: {e}). Make boss.json with the demo, copy it and change the numbers"); return 2

if __name__ == "__main__": sys.exit(start())
