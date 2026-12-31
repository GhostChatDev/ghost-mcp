#!/usr/bin/env python3
"""Checks a game plan and draws it on one page: can it be finished, and does the first room need the idea?

  python3 plan_page.py demo OUT_FOLDER            our invented plan passes, four spoiled copies are caught
  python3 plan_page.py check plan.json OUT_FOLDER your own plan (copy OUT_FOLDER/plan.json from the demo and change it)

Writes plan.png (one page) and plan.md (the same as text). Exit 0: this can be finished. Exit 1: something must change.
Needs Pillow. The room is text: # solid, P start, E exit, B the thing of the idea, f foe, ^ hurts. One letter is one body height."""
import copy, json, os, sys, textwrap
from PIL import Image, ImageDraw, ImageFont

PLAN = {
    "title": "Nine Quiet Bells", "sentence": "A bell-maker's daughter climbs a silent mountain and hangs bells whose ringing wakes the wind.",
    "feeling": "Small and brave, high up, then the wind carries me.",
    "loops": {"3 seconds": "Jump, strike a bell, ride its wind.", "3 minutes": "Find a place for a bell, clear it of foes, hang it, a new way opens.",
              "30 minutes": "Wake one side of the mountain with three bells, beat its keeper, learn one new use of the wind."},
    "verbs": ["jump", "strike", "hang"], "hours_a_week": 10, "weeks": 14, "reserve": 0.3,
    "jump_up": 2, "jump_far": 4, "lift_up": 7,
    "room": ["################################", "#..............................#", "#..............................#", "#..........................E...#", "#......................#########", "#......................#########",
             "#......................#########", "#......................#########", "#......................#########", "#......................#########", "#..P.....##.......f..B.#########", "###########^^^##################"],
    "steps": [  # kind: rules, test, art, sound, content, release. may_go: can be cut and the game is still whole
        {"name": "Gray hero", "kind": "rules", "hours": 6, "playable": "run and jump over boxes"},
        {"name": "Bell and wind", "kind": "rules", "hours": 9, "playable": "one bell lifts you onto a ledge"},
        {"name": "Fun test", "kind": "test", "hours": 3, "playable": "the first room, three people try it"},
        {"name": "One foe, one blow", "kind": "rules", "hours": 9, "playable": "the wind pushes a foe off the ledge"},
        {"name": "First side, gray", "kind": "content", "hours": 16, "playable": "ten rooms from the start to the third bell"},
        {"name": "First keeper", "kind": "content", "hours": 12, "playable": "a whole small game with an end"},
        {"name": "Real art", "kind": "art", "hours": 26, "playable": "the same game, now it looks like ours"},
        {"name": "Sound and music", "kind": "sound", "hours": 8, "playable": "every bell has its own note"},
        {"name": "Second side", "kind": "content", "hours": 12, "playable": "ten more rooms, wind across", "may_go": True},
        {"name": "Release", "kind": "release", "hours": 6, "playable": "strangers play it from a link"}],
    "art": [["Hero, 7 moves", 38, 13], ["Foes, 3 kinds", 30, 10], ["Keeper", 18, 14], ["Tiles", 24, 8], ["Backgrounds", 4, 60], ["Bells and wind", 12, 6]],  # name, pictures, minutes for each
    "cut": ["Shop and money", "A second hero", "Weather that changes by the clock", "Talking to villagers", "A map on a second screen", "Levels made by chance"],
    "questions": [["Phone or computer first?", "computer"], ["May the hero die?", "yes, back in 2 seconds"], ["How many hours a week do you have?", "10"]]}
SPOILED = {  # what is wrong: (how, a word that must stand in the finding)
    "twice the work": (lambda p: [s.update(hours=s["hours"] * 2) for s in p["steps"]], "too much"),
    "art before the fun test": (lambda p: p["steps"].insert(1, p["steps"].pop(6)), "art"),
    "a jump so high that nobody needs the bell": (lambda p: p.update(jump_up=7), "without"),
    "a feeling nobody can remember": (lambda p: p.update(feeling="A deep emotional journey with many systems, big worlds and a lot of freedom for everyone."), "feeling")}

def reach(p, lift):
    """Can you get from P to E, with or without the thing of the idea? A rough check: only its own column must be free, other walls are not looked at."""
    m = p["room"]; w, h = max(map(len, m)), len(m); solid = lambda x, y: not (0 <= y < h and 0 <= x < len(m[y])) or m[y][x] == "#"
    stand = {(x, y) for y in range(h) for x in range(w) if not solid(x, y) and y + 1 < h and solid(x, y + 1)}
    find = lambda c: next(((r.index(c), y) for y, r in enumerate(m) if c in r), None)
    start, bell = find("P"), find("B"); seen, todo = {start}, [start]
    if lift and bell and any(solid(bell[0], bell[1] - i) for i in range(p["lift_up"])): lift = False  # rock over the bell: no wind
    while todo:
        x, y = todo.pop()
        up = p["lift_up"] if lift and bell and abs(bell[0] - x) <= 1 and abs(bell[1] - y) <= 1 else p["jump_up"]
        for q in stand - seen:
            if abs(q[0] - x) <= p["jump_far"] and y - q[1] <= up: seen.add(q); todo.append(q)
    return find("E") in seen

def study(p):
    bad, words = [], lambda s: len(s.split())
    if words(p["sentence"]) > 25: bad.append(f"the sentence has {words(p['sentence'])} words, at most 25")
    if words(p["feeling"]) > 10: bad.append(f"the feeling has {words(p['feeling'])} words, at most 10")
    if len(p["verbs"]) > 3: bad.append(f"{len(p['verbs'])} things to do at the start, at most 3")
    if len(p["questions"]) > 3 or any(not q[1] for q in p["questions"]): bad.append("at most 3 questions, each with an answer you take if nobody replies")
    if len(p["cut"]) < 5: bad.append("the cut list is short: write down at least 5 things you will not make")
    s = p["steps"]; work = sum(x["hours"] for x in s); has = p["hours_a_week"] * p["weeks"]; need = work * (1 + p["reserve"]); p["need"], p["has"] = need, has
    if need > has:
        go, left = [], need
        for x in reversed(s):
            if x.get("may_go") and left > has: go.append(x["name"]); left -= x["hours"] * (1 + p["reserve"])
        bad.append(f"too much: {need:.0f} hours with reserve, you have {has}. " + (f"Cut: {', '.join(go)}" if go else "Nothing is marked may_go") + ("" if left <= has else f", and still {left - has:.0f} hours more"))
    if s[0]["hours"] > max(8, 0.1 * work): bad.append(f"the first thing to play comes only after {s[0]['hours']} hours, at most 8")
    for x in s:
        if words(x.get("playable", "")) < 3: bad.append(f"{x['name']}: nothing to play at the end of this step")
        if x["hours"] > 0.25 * work: bad.append(f"{x['name']}: {x['hours']} hours in one step, split it")
    kinds = [x["kind"] for x in s]
    if "test" not in kinds: bad.append("no step where other people try it")
    elif "art" in kinds and kinds.index("art") < kinds.index("test"): bad.append("art comes before the fun test: you will paint things that go")
    paint = sum(n * t for _, n, t in p["art"]) / 60; room = sum(x["hours"] for x in s if x["kind"] == "art"); p["paint"] = paint
    if paint > room: bad.append(f"the art list needs {paint:.0f} hours, the art step has {room}")
    if not reach(p, True): bad.append("the exit of the first room can't be reached")
    elif reach(p, False): bad.append("the first room can be left without the idea: it teaches nothing")
    return bad

def as_text(p, bad):
    o = [f"# {p['title']}", "", p["sentence"], "", f"**Feeling:** {p['feeling']}", ""] + [f"- Every {k}: {v}" for k, v in p["loops"].items()]
    o += ["", "## First room", "", "```"] + p["room"] + ["```", "", "## Order of work", "", "| Step | Hours | Then you can play |", "|---|---|---|"] + [f"| {i + 1}. {s['name']}{' (may go)' if s.get('may_go') else ''} | {s['hours']} | {s['playable']} |" for i, s in enumerate(p["steps"])]
    o += ["", f"{p['need']:.0f} hours with {p['reserve']:.0%} reserve, {p['has']} hours are there.", "", "## Art list", "", "| What | Pictures | Minutes each |", "|---|---|---|"] + [f"| {a} | {n} | {t} |" for a, n, t in p["art"]]
    o += ["", "## Not in this game", ""] + [f"- {c}" for c in p["cut"]] + ["", "## Questions", ""] + [f"- {q} If you don't say: {a}." for q, a in p["questions"]]
    return "\n".join(o + ["", "## Check", ""] + ([f"- {b}" for b in bad] or ["- This can be finished."])) + "\n"

INK, SOFT, PAPER = "#191919", "#666666", "#f5f6f8"
KIND = {"rules": "#257de0", "test": "#ec4647", "content": "#257de0", "art": "#f47230", "sound": "#00b894", "release": "#6a4ce2"}
def font(s): return ImageFont.load_default(s)

def draw(p, bad, path):
    im = Image.new("RGB", (1500, 1160), "white"); d = ImageDraw.Draw(im)
    def wrap(x, y, text, size, width, color=INK, gap=5):
        for line in textwrap.wrap(text, int(width / (size * 0.49))): d.text((x, y), line, color, font(size)); y += size + gap
        return y
    d.text((40, 22), p["title"], INK, font(36)); d.text((40, 72), p["sentence"], INK, font(20)); d.text((40, 102), "Feeling: " + p["feeling"], "#1757ac", font(20))
    d.text((1460, 34), "CAN BE FINISHED" if not bad else "CHANGE THIS FIRST", "#0a7a18" if not bad else "#b42324", font(20), anchor="ra"); y = 150
    for k, v in p["loops"].items():
        d.rectangle((40, y, 470, y + 118), PAPER); d.text((56, y + 10), "Every " + k, INK, font(20)); wrap(56, y + 40, v, 17, 400, SOFT); y += 130
    c = 30; x0, y0 = 500, 180; d.text((500, 148), "The first room (one square is one body height)", INK, font(20)); m = p["room"]
    d.rectangle((x0, y0, x0 + c * len(m[0]), y0 + c * len(m)), "#e9eef5"); bell = None
    for y, r in enumerate(m):
        for x, ch in enumerate(r):
            a, b = x0 + x * c, y0 + y * c
            if ch == "#": d.rectangle((a, b, a + c, b + c), "#4a5262")
            if ch == "^": d.polygon([(a + 3, b + c), (a + c / 2, b + 8), (a + c - 3, b + c)], fill="#ec4647")
            if ch == "B": bell = (a, b)
    if bell:
        for i in range(p["lift_up"]): a, b = bell; d.line([(a + 2, b - i * c + 6), (a + 15, b - i * c - 8), (a + 28, b - i * c + 6)], "#84b9f3", 4)
    for y, r in enumerate(m):
        for x, ch in enumerate(r):
            a, b = x0 + x * c, y0 + y * c; tag = {"P": ("start", "#257de0"), "f": ("foe", "#ec4647"), "E": ("exit", "#008a17"), "B": ("bell: strike it, ride the wind", "#b97a00")}.get(ch)
            if not tag: continue
            if ch == "B": d.pieslice((a + 3, b + 2, a + 27, b + 46), 180, 360, "#f2a600"); d.ellipse((a + 11, b + 22, a + 19, b + 29), "#b97a00"); d.text((a - 8, b - p["lift_up"] // 2 * c + 6), tag[0], tag[1], font(16), anchor="ra")
            elif ch == "E": d.rectangle((a + 4, b - 14, a + 26, b + c), tag[1]); d.text((a + 15, b - 18), tag[0], tag[1], font(16), anchor="mb")
            else: d.rounded_rectangle((a + 7, b + 2, a + 23, b + c - 1), 7, tag[1]); d.text((a + 15, b - 2), tag[0], tag[1], font(16), anchor="mb")
    y = 566; d.text((40, y), f"Order of work: {p['need']:.0f} hours with reserve, {p['has']} hours are there", INK, font(20)); work = sum(s["hours"] for s in p["steps"]); px = 560 / work; x = 420; y += 34
    for i, s in enumerate(p["steps"]):
        d.text((40, y + 1), f"{i + 1}. {s['name']}", INK, font(17)); d.rectangle((x, y, x + s["hours"] * px - 2, y + 21), KIND.get(s["kind"], SOFT))
        d.text((405, y + 2), f"{s['hours']} h", SOFT, font(16), anchor="ra"); d.text((1010, y + 1), s["playable"] + (" (may go)" if s.get("may_go") else ""), INK, font(17)); x += s["hours"] * px; y += 28
    d.text((1010, 572), "Then you can play:", SOFT, font(16)); y = 910
    d.text((40, y), f"Art: {sum(a[1] for a in p['art'])} pictures, {p['paint']:.0f} hours", INK, font(20)); big = max(n * t for _, n, t in p["art"])
    for i, (a, n, t) in enumerate(p["art"]):
        b = y + 34 + i * 27; d.text((40, b), a, INK, font(16)); d.rectangle((190, b + 1, 190 + 170 * n * t / big, b + 17), "#f47230"); d.text((200 + 170 * n * t / big, b), f"{n} x {t} min", SOFT, font(16))
    d.text((530, y), "Not in this game", INK, font(20)); d.text((960, y), "Questions, and what I do without an answer", INK, font(20))
    for i, t in enumerate(p["cut"][:7]): d.text((530, y + 34 + i * 27), "- " + t, SOFT, font(17))
    b = y + 34
    if bad: b = wrap(960, b, "Change first: " + "; ".join(bad), 16, 500, "#b42324") + 6
    for q, a in p["questions"]: d.text((960, b), q, INK, font(17)); d.text((960, b + 21), a, SOFT, font(16)); b += 52
    im.save(path, optimize=True)

def main():
    if (sys.argv[1:2], len(sys.argv)) not in ((["demo"], 3), (["check"], 4)): print(__doc__); return 2
    out = sys.argv[-1]; os.makedirs(out, exist_ok=True); demo = sys.argv[1] == "demo"
    if demo: json.dump(PLAN, open(os.path.join(out, "plan.json"), "w", encoding="utf-8"), indent=1)
    p = copy.deepcopy(PLAN) if demo else json.load(open(sys.argv[2], encoding="utf-8")); bad = study(p); ok = not bad
    draw(p, bad, os.path.join(out, "plan.png")); open(os.path.join(out, "plan.md"), "w", encoding="utf-8").write(as_text(p, bad))
    print(f"{p['title']}: {p['need']:.0f} of {p['has']} hours, {p['paint']:.0f} hours of art"); print("\n".join("CHANGE: " + b for b in bad) or "This can be finished.")
    for name, (spoil, word) in SPOILED.items() if demo else ():
        s = copy.deepcopy(PLAN); spoil(s); found = study(s); caught = any(word in f for f in found); ok &= caught
        print(f"Spoiled on purpose: {name}: " + ("caught: " + next(f for f in found if word in f) if caught else "MISSED"))
        if word == "too much": draw(s, found, os.path.join(out, "spoiled.png"))
    if demo: print("PASS" if ok else "FAIL")
    return 0 if ok else 1

def start():
    if sys.argv[1:2] != ["check"]: return main()
    try: return main()
    except OSError as e: print(f"cannot open {sys.argv[2]}: {e.strerror}"); return 2
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration, ZeroDivisionError) as e:
        print(f"{sys.argv[2]} is not a whole plan ({type(e).__name__}: {e}). Make plan.json with the demo, copy it and change the numbers"); return 2

if __name__ == "__main__": sys.exit(start())
