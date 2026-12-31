#!/usr/bin/env python3
"""Does one move win always? Plays a table of moves against itself, step by step (60 steps = 1 second).

  python3 duel_lab.py demo OUT_FOLDER             our example: one fair table passes, three spoiled ones are caught
  python3 duel_lab.py check moves.json OUT_FOLDER your own table (copy OUT_FOLDER/moves.json from the demo and change it)

Writes duel.png and report.txt (demo also moves.json). Exit 0: fair. Exit 1: something wins too much or is never worth pressing.
Needs numpy and Pillow. Lengths are body heights of the hero, times are steps."""
import copy, functools, json, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FAIR = {
    "eyes": 18, "health": 100, "ammo": 2, "ammo_max": 3, "posture_worth": 0.3, "walk": 0.055,
    "parry_stagger": 36, "guard_stun": 12, "near": 1.2, "far": 3.6,
    "moves": {
        # sign: steps before it can hit, hits: steps it can hit, back: steps until free, step: body heights it moves
        "cut": {"kind": "blow", "sign": 9, "hits": 3, "back": 14, "reach": 1.4, "step": 0.3, "damage": 9, "posture": 8},
        "thrust": {"kind": "blow", "sign": 15, "hits": 4, "back": 24, "reach": 1.7, "step": 1.5, "damage": 15, "posture": 12},
        "heavy": {"kind": "blow", "sign": 26, "hits": 5, "back": 26, "reach": 1.8, "step": 0.6, "damage": 28, "posture": 34, "breaks_guard": True},
        "grab": {"kind": "grab", "sign": 16, "hits": 3, "back": 28, "reach": 1.2, "step": 0.4, "damage": 24, "posture": 10},
        "shot": {"kind": "shot", "sign": 16, "back": 22, "speed": 0.35, "reach": 7.0, "step": 0.0, "damage": 8, "posture": 4},
        "guard": {"kind": "guard", "safe": [2, 40], "all": 46},
        "parry": {"kind": "parry", "safe": [2, 11], "all": 34},
        "dodge": {"kind": "dodge", "safe": [2, 20], "all": 30, "step": -0.9},
        "wait": {"kind": "wait"}}}
SPOILED = {  # name: (what is changed, the move that must be blamed)
    "heavy as quick as a cut": (lambda t: t["moves"]["heavy"].update(sign=9, back=14), "heavy"),
    "parry without a price": (lambda t: t["moves"]["parry"].update(safe=[1, 40], all=41), "parry"),
    "shots without end": (lambda t: (t.update(ammo=999, ammo_max=999), t["moves"]["shot"].update(sign=8, back=8)), "shot")}
ATTACK = ("blow", "grab", "shot")

def total(m): return m["all"] if "all" in m else m["sign"] + m.get("hits", 1) + m["back"] if "sign" in m else 999

def exchange(t, a, b, dist):
    """Both choose at the same moment. Returns health lost and posture lost by each, blade hits, new distance."""
    mv = t["moves"]; lost = [0.0, 0.0]; tired = [0.0, 0.0]; blade = [0, 0]
    act = [dict(mv.get(n, {"kind": "walk"}), at=0) for n in (a, b)]  # at: the step in which it began
    done = [False, False]; stuck = [0, 0]                            # done: has struck or been answered; stuck: cannot act before this step
    def punish(me, now, left):
        best = None
        for m in mv.values():
            if m["kind"] == "blow" and m["sign"] < left and m["reach"] + m["step"] >= dist and (not best or m["damage"] > best["damage"]): best = m
        if best: lost[1 - me] += best["damage"]; tired[1 - me] += best["posture"]; blade[me] += 1
        return bool(best)
    for now in range(1, 140):
        for i in (0, 1):                                             # moving, and the one who waits looks and answers
            m, foe = act[i], act[1 - i]; k = now - m["at"]
            if m["kind"] == "walk" and k <= 24 and dist > 1.0: dist -= t["walk"]
            elif m.get("step") and k <= (m["sign"] if "sign" in m else m["safe"][1]) and (m["step"] < 0 or dist > 0.9):
                dist -= m["step"] / (m["sign"] if "sign" in m else m["safe"][1])
            if m["kind"] == "wait" and now >= t["eyes"]:             # he sees the start of a move only eyes steps later
                left = foe.get("sign", 0) - (now - foe["at"])
                if foe["kind"] in ("blow",) and 2 < left <= 6: act[i] = dict(mv["parry"], at=now)
                elif foe["kind"] in ("grab", "shot") and 2 < left + (dist / foe.get("speed", 9) if foe["kind"] == "shot" else 0) <= 8: act[i] = dict(mv["dodge"], at=now)
                elif foe["kind"] == "guard": act[i] = dict(mv["grab"], at=now)
                elif foe["kind"] == "parry" and punish(i, now, total(foe) - (now - foe["at"])): return lost, tired, blade, dist
        hits = []
        for i in (0, 1):
            m = act[i]; k = now - m["at"]
            if m["kind"] not in ATTACK or done[i]: continue
            if m["kind"] == "shot": arrives = k == m["sign"] + int(dist / m["speed"])
            else: arrives = m["sign"] <= k < m["sign"] + m["hits"] and dist <= m["reach"]
            if arrives and not (stuck[i] > now): hits.append(i)
        for i in hits:
            m, foe = act[i], act[1 - i]; k = now - foe["at"]; o = 1 - i
            safe = "safe" in foe and foe["safe"][0] <= k < foe["safe"][1]; way = foe["kind"] if safe else ""
            if way == "dodge": continue                              # it goes through him, he is free after his dodge
            done[i] = True
            if way == "parry" and m["kind"] != "grab":
                if m["kind"] == "shot": continue
                tired[i] += 20; punish(o, now, t["parry_stagger"]); return lost, tired, blade, dist
            if way == "guard" and m["kind"] != "grab" and not m.get("breaks_guard"):
                tired[o] += m["posture"] * 0.5; stuck[o] = now + t["guard_stun"]; act[o] = dict(foe, all=k + t["guard_stun"], safe=[0, 0]); continue
            lost[o] += m["damage"] * (0.5 if way == "guard" and m["kind"] != "grab" else 1); tired[o] += m["posture"]; blade[i] += m["kind"] != "shot"
        if any(lost): return lost, tired, blade, dist
        for i in (0, 1):                                             # who is free first strikes the one who is still busy
            me, foe = act[i], act[1 - i]; left = total(foe) - (now - foe["at"])
            missed = foe["kind"] not in ("blow", "grab") or now - foe["at"] >= foe["sign"] + foe["hits"]
            if now - me["at"] == total(me) and 0 < left < 200 and missed and foe["kind"] != "guard" and punish(i, now, left): return lost, tired, blade, dist
        if all(now - x["at"] >= min(total(x), 50) for x in act): break
    return lost, tired, blade, dist

class Lab:
    def __init__(self, table):
        self.t = table; self.names = list(table["moves"]); self.sim = functools.lru_cache(None)(lambda a, b, d: exchange(table, a, b, d))
        self.grid = functools.lru_cache(None)(self._grid)
    def worth(self, r): w = self.t["posture_worth"]; return (r[0][1] - r[0][0]) + w * (r[1][1] - r[1][0])
    def _grid(self, d): n = self.names; return np.array([[(self.worth(self.sim(a, b, d)) - self.worth(self.sim(b, a, d))) / 2 for b in n] for a in n])
    def best_mix(self, d, rounds=6000):
        """How often a perfect player would press each move at this distance (both learn from each other's past)."""
        g = self.grid(d); seen = np.ones(len(g))
        for _ in range(rounds): seen[int(np.argmax(g @ seen))] += 1
        return seen / seen.sum()
    def fight(self, trick, rng):
        """One player who knows only one move against one who learns. True if the one-move player wins."""
        t = self.t; hp = [t["health"]] * 2; ammo = [t["ammo"]] * 2; d = t["far"]; seen = np.full(len(self.names), 0.3); last = []
        for _ in range(90):
            key = round(min(6.0, max(0.8, d)) * 5) / 5; g = self.grid(key); n = self.names
            m = t["moves"].get(trick, {}); a = trick
            if trick == "a mix of all": a = n[rng.choices(range(len(n)), self.mix[key > 2.2])[0]]
            if a == "shot" and not ammo[0]: a = "dodge"
            elif t["moves"][a]["kind"] in ("blow", "grab") and t["moves"][a]["reach"] + t["moves"][a]["step"] < key: a = "walk"
            can = [i for i, x in enumerate(n) if x != "shot" or ammo[1]]
            best = max(can, key=lambda i: (g[i] @ seen, rng.random()))
            b = n[rng.choice(can)] if rng.random() < 0.45 else n[best] if g[best] @ seen > 2 * seen.sum() or key < 1.6 else "walk"
            lost, _, blade, d = self.sim(a, b, key)
            for i in (0, 1):
                hp[i] -= lost[i]; used = a if i == 0 else b
                ammo[i] = min(t["ammo_max"], ammo[i] - (used == "shot") + blade[i])
            if a in n: last = (last + [n.index(a)])[-8:]; seen = np.full(len(n), 0.15); np.add.at(seen, last, 1.0)
            if min(hp) <= 0: break
        return 1.0 if hp[0] > hp[1] else 0.5 if hp[0] == hp[1] else 0.0
    def study(self, fights=300):
        t = self.t; self.mix = [self.best_mix(t["near"]), self.best_mix(t["far"])]; rng = random.Random(7); bad = []
        self.wins = {n: sum(self.fight(n, rng) for _ in range(fights)) / fights for n in self.names + ["a mix of all"]}
        for n in self.names:
            i = self.names.index(n); g = self.grid(t["near"]); f = self.grid(t["far"]); kind = t["moves"][n]["kind"]
            if self.wins[n] > 0.35: bad.append((n, f"only {n} wins {self.wins[n]:.0%} of the fights: too strong"))
            if self.mix[0][i] > 0.6: bad.append((n, f"up close {n} is right {self.mix[0][i]:.0%} of the time: nothing else is worth pressing"))
            if kind in ATTACK and g[i].min() > -3: bad.append((n, f"no answer hurts {n}: it has no risk"))
            for j, o in enumerate(self.names):                       # is there a move that does all this one does, and more?
                if i != j and (g[i] >= g[j] - 0.5).all() and (f[i] >= f[j] - 0.5).all() and (g[i] - g[j]).max() > 3: bad.append((n, f"{n} does everything {o} does, and better: nobody will press {o}"))
            for o, m in t["moves"].items():                          # a short sign must be paid with less damage
                a = t["moves"][n]
                if kind == m["kind"] == "blow" and a["sign"] <= m["sign"] and a["damage"] > m["damage"]: bad.append((n, f"{n} comes as early as {o} or earlier and hurts more: the long sign of {o} pays for nothing"))
        self.idle = [n for i, n in enumerate(self.names) if self.mix[0][i] < 0.01 and self.mix[1][i] < 0.01]
        if len(self.idle) > 2: bad.append((self.idle[0], f"{len(self.idle)} moves are never worth pressing: {', '.join(self.idle)}"))
        return bad
    def lines(self, bad):
        t = self.t; out = ["What a choice is worth up close (health, plus a part of posture): row against column", " " * 8 + "".join(f"{n:>8}" for n in self.names)]
        out += [f"{n:8}" + "".join(f"{v:8.0f}" for v in row) for n, row in zip(self.names, self.grid(t["near"]))]
        out += ["", "move     wins alone   a perfect player presses it: close, far"]
        out += [f"{n:14}{self.wins[n]:5.0%}   {self.mix[0][i]:14.0%}{self.mix[1][i]:9.0%}" for i, n in enumerate(self.names)]
        out += [f"a mix of all  {self.wins['a mix of all']:5.0%}", ""]
        out += [f"NOTE: a perfect player never presses {n}: give it a job or leave it out" for n in self.idle]
        return out + (["NOT FAIR: " + b for _, b in bad] or ["FAIR: no move wins alone, none is a better copy of another"])

INK, SOFT, LINE = "#191919", "#666666", "#e2e2e2"
def font(s): return ImageFont.load_default(s)
def blend(v, top):
    a = min(1, abs(v) / top) ** 0.7; pole = (37, 125, 224) if v > 0 else (220, 60, 61)
    return tuple(int(239 + (p - 239) * a) for p in pole)

def draw(lab, bad, path, title):
    n = lab.names; im = Image.new("RGB", (1500, 860), "white"); d = ImageDraw.Draw(im)
    d.text((40, 24), title, INK, font(30)); d.text((40, 64), "NOT FAIR: " + "; ".join(b for _, b in bad[:2]) if bad else "FAIR: no move wins alone, none is a better copy of another", "#b42324" if bad else "#0a7a18", font(20))
    top, row = 170, 66; x0 = 130; px = 6
    d.text((40, 112), "1. The moves in steps (60 = 1 second)", INK, font(20))
    for j, (c, w) in enumerate((("#f2a600", "sign"), ("#dc3c3d", "hits"), ("#c9ccd1", "not free"), ("#0aac23", "safe"))):
        d.rectangle((40 + j * 105, 143, 54 + j * 105, 157), c); d.text((60 + j * 105, 141), w, SOFT, font(16))
    for i, name in enumerate(n):
        m = lab.t["moves"][name]; y = top + 14 + i * row; d.text((40, y + 6), name, INK, font(20)); x = x0
        if "sign" in m: parts = [(m["sign"], "#f2a600"), (m.get("hits", 2), "#dc3c3d"), (m["back"], "#c9ccd1")]
        elif "safe" in m: parts = [(m["safe"][0], "#c9ccd1"), (m["safe"][1] - m["safe"][0], "#0aac23"), (m["all"] - m["safe"][1], "#c9ccd1")]
        else: parts = []; d.text((x, y + 7), f"sees after {lab.t['eyes']} steps, then answers", SOFT, font(16))
        for w, c in parts: d.rectangle((x, y, x + w * px - 3, y + 30), c); d.text((x + 3, y + 32), str(w), SOFT, font(14)) if w > 3 else None; x += w * px
    gx, cell = 590, 62
    d.text((gx - 90, 112), "2. Up close: row against column (blue: good for the row)", INK, font(20)); g = lab.grid(lab.t["near"])
    for j, name in enumerate(n): d.text((gx + j * cell + cell / 2, 158), name, INK, font(16), anchor="mm")
    for i in range(len(n)):
        d.text((gx - 10, top + 30 + i * row), n[i], INK, font(18), anchor="rm")
        for j in range(len(n)):
            v = g[i, j]; x, y = gx + j * cell, top + i * row; d.rectangle((x, y, x + cell - 3, y + row - 3), blend(v, 32))
            d.text((x + cell / 2 - 1, y + row / 2 - 1), f"{v:+.0f}" if abs(v) >= .5 else "0", "white" if abs(v) >= 24 else INK, font(18), anchor="mm")
    wx = 1190; d.text((wx - 10, 96), "3. Fights won with", INK, font(20)); d.text((wx - 10, 120), "only this move", INK, font(20))
    for i, name in enumerate(n + ["a mix of all"]):
        y = top + 14 + i * row; w = lab.wins[name]; d.rectangle((wx, y, wx + 200, y + 28), "#f2f2f2")
        d.rectangle((wx, y, wx + max(2, 200 * w), y + 28), "#dc3c3d" if w > .35 and i < len(n) else "#257de0"); d.text((wx + 210, y + 3), f"{w:.0%}", INK, font(18))
    d.text((wx - 14, top + 28 + len(n) * row), "a mix of all moves", INK, font(18), anchor="rm")
    x = wx + 70; d.line((x, top - 16, x, top + len(n) * row - 10), SOFT, 2); d.text((x + 6, top - 18), "limit 35%", SOFT, font(14))
    im.save(path, optimize=True)

def main():
    if (sys.argv[1:2], len(sys.argv)) not in ((["demo"], 3), (["check"], 4)): print(__doc__); return 2
    out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
    if sys.argv[1] == "check":
        lab = Lab(json.load(open(sys.argv[2], encoding="utf-8"))); bad = lab.study(); text = lab.lines(bad); draw(lab, bad, os.path.join(out, "duel.png"), "Your table of moves")
        open(os.path.join(out, "report.txt"), "w", encoding="utf-8").write("\n".join(text) + "\n"); print("\n".join(text)); return 1 if bad else 0
    json.dump(FAIR, open(os.path.join(out, "moves.json"), "w", encoding="utf-8"), indent=1)
    lab = Lab(FAIR); bad = lab.study(); text = lab.lines(bad); ok = not bad; draw(lab, bad, os.path.join(out, "duel.png"), "A fair table of nine moves")
    for name, (spoil, blame) in SPOILED.items():
        t = copy.deepcopy(FAIR); spoil(t); sick = Lab(t); found = sick.study(120); caught = any(b[0] == blame for b in found); ok &= caught
        text += ["", f"Spoiled on purpose: {name}: " + ("caught" if caught else "MISSED")] + ["  " + b for _, b in found]
        draw(sick, found, os.path.join(out, f"spoiled_{blame}.png"), "Spoiled on purpose: " + name)
    open(os.path.join(out, "report.txt"), "w", encoding="utf-8").write("\n".join(text) + "\n"); print("\n".join(text)); print("PASS" if ok else "FAIL"); return 0 if ok else 1

def start():
    if sys.argv[1:2] != ["check"]: return main()
    try: return main()
    except OSError as e: print(f"cannot open {sys.argv[2]}: {e.strerror}"); return 2
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration, ZeroDivisionError) as e:
        print(f"{sys.argv[2]} is not a whole table of moves ({type(e).__name__}: {e}). Make moves.json with the demo, copy it and change the numbers"); return 2

if __name__ == "__main__": sys.exit(start())
