"""The timing table of three blows, their key poses, and the rules both must keep. attack.py draws them.
  python3 blows.py check my.json     checks your own table (same words as timings.json of the demo), exit 1 if something is wrong
All numbers are steps of 1/60 second. ready: before it can hit. strike: it can hit, the first of these steps is the contact.
follow: the blade runs out. recover: back to the stance. freeze: both stand still at the contact, on top of the rest.
next: from this step a new blow may begin. dodge: from this step a dodge or jump may break it off. Counted from 0, without the freeze."""
import json, math, sys
from figure import BLADE, add, arm_to, joints, leg_to, shoulder, way

TIMES = {
    "light":  {"ready": 4,  "strike": 3, "follow": 3, "recover": 8,  "freeze": 2, "next": 8,    "dodge": 10},
    "middle": {"ready": 7,  "strike": 3, "follow": 4, "recover": 12, "freeze": 4, "next": 12,   "dodge": 14},
    "heavy":  {"ready": 14, "strike": 4, "follow": 6, "recover": 17, "freeze": 6, "next": None, "dodge": 30}}
CHAIN = ["light", "middle", "heavy"]
PARTS = {"ready": "#e8a33d", "strike": "#ff5d4d", "follow": "#5fc3c9", "recover": "#66789c"}

# Key poses. arm: where the hand is, seen from the shoulder (angle, reach 0..1). blade: its angle. front: x, y of the front foot.
STANCE = {"hip": (0, .465), "lean": 9, "head": 2, "front": (.16, 0), "heel": 12, "arm": (42, .70), "blade": 128}
KEYS = {  # wind = furthest back; contact = it touches; end = last step that can hit; out = where the swing runs out
    "light":  {"wind": {"hip": (-.05, .455), "lean": -9, "head": 4, "front": (.12, .02), "heel": 4, "arm": (168, .72), "blade": 246},
               "contact": {"hip": (.11, .435), "lean": 17, "head": 0, "front": (.33, 0), "heel": 34, "arm": (86, .97), "blade": 96},
               "end": {"hip": (.12, .425), "lean": 22, "head": 0, "front": (.33, 0), "heel": 38, "arm": (60, .96), "blade": 60},
               "out": {"hip": (.12, .425), "lean": 24, "head": -2, "front": (.33, 0), "heel": 38, "arm": (40, .88), "blade": 47}},
    "middle": {"wind": {"hip": (-.03, .415), "lean": 20, "head": -6, "front": (.14, .02), "heel": 10, "arm": (-38, .52), "blade": -86},
               "contact": {"hip": (.12, .455), "lean": 5, "head": 0, "front": (.34, 0), "heel": 34, "arm": (84, .97), "blade": 82},
               "end": {"hip": (.13, .465), "lean": -5, "head": 4, "front": (.34, 0), "heel": 42, "arm": (134, .97), "blade": 148},
               "out": {"hip": (.13, .470), "lean": -9, "head": 6, "front": (.34, 0), "heel": 42, "arm": (156, .92), "blade": 192}},
    "heavy":  {"wind": {"hip": (-.09, .450), "lean": -19, "head": 8, "front": (.06, .10), "heel": 0, "arm": (176, .86), "blade": 268},
               "contact": {"hip": (.19, .385), "lean": 27, "head": -4, "front": (.46, 0), "heel": 52, "arm": (80, .98), "blade": 90},
               "end": {"hip": (.21, .345), "lean": 36, "head": -8, "front": (.46, 0), "heel": 58, "arm": (44, .96), "blade": 55},
               "out": {"hip": (.21, .335), "lean": 38, "head": -10, "front": (.46, 0), "heel": 58, "arm": (38, .94), "blade": 52}}}
BACK_FOOT = -.17
FOE = (.98, .105)          # middle and half width of the training post


def mix(a, b, u):
    out = {}
    for k in a:
        out[k] = tuple(p + (q - p) * u for p, q in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u
    return out


def total(t):
    return t["ready"] + t["strike"] + t["follow"] + t["recover"]


def go_from(t):
    """The step in which the blade leaves the wind-up. A light blow has no step in between: held, then there."""
    return t["ready"] - 1 - min(t["ready"] // 7, 2)


def key_at(name, step, table, start=STANCE):
    """The pose as numbers at a step, also between two steps. start: where the body was when this blow began."""
    t, k = table[name], KEYS[name]
    back, go, hit = max(1, round(t["ready"] * .42)), go_from(t), t["ready"]
    last, out = hit + t["strike"] - 1, hit + t["strike"] - 1 + t["follow"]
    if step <= go:                                       # get ready: quick at first, then nearly still
        u = min(step / min(back, go or 1), 1)
        p = mix(start, k["wind"], 1 - (1 - u) ** 2)
        return mix(p, k["contact"], -.03 * max(0, step - back)) if step > back else p   # creeps on a little: alive, not frozen
    if step <= hit:                                      # leaves slowly, arrives fast
        return mix(key_at(name, go, table, start), k["contact"], ((step - go) / (hit - go)) ** 2.2)
    if step <= last:
        return mix(k["contact"], k["end"], 1 - (1 - (step - hit) / max(1, last - hit)) ** 2)
    if step <= out:
        return mix(k["end"], k["out"], 1 - (1 - (step - last) / t["follow"]) ** 2)
    u = min((step - out) / t["recover"], 1)
    u = u * u * (3 - 2 * u)
    p = mix(k["out"], STANCE, u)
    p["front"] = (p["front"][0], .05 * math.sin(math.pi * u))   # the foot steps back, it does not slide back
    return p


def pose_of(p):
    pose = {"hip": p["hip"], "lean": p["lean"], "head": p["head"], "blade": p["blade"]}
    pose["leg_n"] = leg_to(pose, BACK_FOOT, 0, p["heel"])
    pose["leg_f"] = leg_to(pose, p["front"][0], p["front"][1], 0)
    s, reach = shoulder(pose), p["arm"][1]
    while add(add(s, way(p["arm"][0], reach * .305)), way(p["blade"], BLADE))[1] < .01 and reach > .2:
        reach -= .02                                     # the elbow bends so that the blade does not go into the floor
    pose["arm_n"], hand = arm_to(pose, p["arm"][0], reach), add(s, way(p["arm"][0], reach * .305))
    grip = add(hand, way(p["blade"], -.065))             # the far hand holds the end of the grip
    x, y = grip[0] - s[0], grip[1] - s[1]
    pose["arm_f"] = arm_to(pose, math.degrees(math.atan2(x, -y)), min(math.hypot(x, y) / .305, .999))
    return pose


def pictures(t):
    """Which steps to draw, and how many steps each picture stands: the shortest list that still shows every key pose."""
    go, hit, last = go_from(t), t["ready"], t["ready"] + t["strike"] - 1
    marks = [0, max(1, round(t["ready"] * .42)), *range(go + 1, hit), hit, hit + 1, last + 1, last + 1 + t["follow"], last + 1 + t["follow"] + t["recover"] // 2]
    marks = sorted(set(marks))
    return [(a, b - a) for a, b in zip(marks, marks[1:] + [total(t)])]


def check(table):
    """Rules for the table alone. Returns what is wrong, in words."""
    bad, order = [], [n for n in CHAIN if n in table]
    # from the quick hero among many foes to the slow, readable blows of a duel between two
    span = {"light": ((3, 10), (2, 4), (2, 6), (2, 8)), "middle": ((6, 17), (2, 5), (3, 8), (3, 10)), "heavy": ((12, 30), (3, 6), (5, 10), (5, 16))}
    if not isinstance(table, dict) or not table:
        return ["this must be a table: {\"light\": {\"ready\": 4, ...}, ...}, see timings.json of the demo"]
    for n, t in table.items():
        wrong = [k for k in TIMES["light"] if not isinstance(t, dict) or k not in t or type(t[k]) is not int and not (k == "next" and t[k] is None)]
        if wrong:
            bad.append(f"{n}: {', '.join(wrong)} must be there as whole numbers (next may be null)")
    if bad:
        return bad
    for n, t in table.items():
        for key, (lo, hi) in zip(("ready", "strike", "follow", "freeze"), span.get(n, ())):
            if not lo <= t[key] <= hi:
                bad.append(f"{n}: {key} is {t[key]} steps, {lo} to {hi} works for a hero")
        if t["next"] is not None and not t["ready"] + t["strike"] <= t["next"] <= total(t):
            bad.append(f"{n}: next is {t['next']}, it must lie after the strike ({t['ready'] + t['strike']}) and before the end ({total(t)})")
        if not t["ready"] + t["strike"] <= t["dodge"] <= total(t) - 3:
            bad.append(f"{n}: dodge is {t['dodge']}, let the player out after the strike and at least 3 steps before the end")
        if t["recover"] < t["ready"]:
            bad.append(f"{n}: it recovers in {t['recover']} steps, less than it gets ready: no risk, players will only press this")
    for a, b in zip(order, order[1:]):
        for key in ("ready", "freeze"):
            if table[b][key] <= table[a][key]:
                bad.append(f"{b}: {key} must be longer than in {a}, or they feel the same")
        if total(table[b]) <= total(table[a]):
            bad.append(f"{b}: must take longer than {a}")
    return bad


def check_motion(table):
    """Rules for the drawn movement: does the body do what the table says?"""
    bad = []
    for n, t in table.items():
        if n not in KEYS:
            continue
        js = [joints(pose_of(key_at(n, s, table))) for s in range(total(t) + 1)]
        tip = [math.dist(a["tip"], b["tip"]) for a, b in zip(js, js[1:])]
        hit = t["ready"]
        held = sum(v < .06 for v in tip[:hit])
        touch = [any(abs(a["base"][0] + (a["tip"][0] - a["base"][0]) * i / 20 - FOE[0]) < FOE[1] and .3 < a["base"][1] + (a["tip"][1] - a["base"][1]) * i / 20 < .85 for i in range(21)) for a in js]
        lean = key_at(n, hit - 1 - (hit - 1 - go_from(t)), table)["hip"][0]
        slide = [abs(a["ball_f"][0] - b["ball_f"][0]) for a, b in zip(js, js[1:]) if max(a["ball_f"][1], b["ball_f"][1]) < .004]
        for ok, words in ((max(tip) == tip[hit - 1], "the blade must be fastest in the step before the contact"),
                          (touch[hit] and not any(touch[:hit]), "the blade must touch in the first step of the strike and not before"),
                          (held >= hit * .25, f"the wind-up is held for only {held} steps"),
                          (lean < 0, "the body must go back before it goes forward"),
                          (max(slide or [0]) < .012, "a standing foot slides"),
                          (max(abs(a["ball_n"][0] - BACK_FOOT) for a in js) < .012, "the back foot slides")):
            if not ok:
                bad.append(f"{n}: {words}")
        print(f"{n:7} {total(t):3} steps, blade {max(tip) * 60:5.1f} body heights a second at the contact, held {held} steps, {len(pictures(t))} pictures")
    return bad


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    try:
        with open(sys.argv[2], encoding="utf-8") as f:
            wrong = check(json.load(f))
    except (OSError, ValueError) as fault:
        sys.exit(f"{sys.argv[2]} cannot be read as JSON: {fault}")
    print("\n".join(wrong) or "PASS")
    sys.exit(1 if wrong else 0)
