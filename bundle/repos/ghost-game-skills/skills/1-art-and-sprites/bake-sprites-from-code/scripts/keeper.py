"""The example figure for bake.py: a lamp keeper with a broad hat, a long coat, a scarf, a lantern at the belt and a long
water ladle for putting lamps out. Copy this file and change it, or write your own: bake.py needs only
CLIPS, start(), step(state, pose, move) and paint(canvas, pose, state).  All in figure units (1.0 = height), y down."""
import math

import numpy as np

from paint import rgb

COAT, LINING, SCARF = rgb("#b04a3a"), rgb("#6e2f3c"), rgb("#e0a23c")
HAT, TROUSER, BOOT = rgb("#2f6a73"), rgb("#3d4468"), rgb("#7a4d33")
SKIN, HAIR, WOOD = rgb("#e6ab82"), rgb("#c9c3bd"), rgb("#9a6a3c")
BRASS, FLAME = rgb("#c79a45"), rgb("#ffd980")
THIGH = SHIN = 0.232
HEAD = 1.14                  # the head a little large: the face stays readable at game size
UPPER, FORE = 0.155, 0.150


def along(p, deg, length):
    """0 = straight down, +90 = forward (right), 180 = up."""
    a = math.radians(deg)
    return np.array([p[0] + math.sin(a) * length, p[1] + math.cos(a) * length])


def knee(hip, foot, front=1.0):
    d = foot - hip
    ln = min(max(np.hypot(*d), 1e-5), THIGH + SHIN - 1e-4)
    d = d / max(np.hypot(*d), 1e-5)
    a = math.acos(np.clip((THIGH ** 2 + ln ** 2 - SHIN ** 2) / (2 * THIGH * ln), -1, 1))
    c, s = math.cos(-a * front), math.sin(-a * front)
    k = hip + np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c]) * THIGH
    return k


# ---- poses: rows of numbers. A new pose is an old one with a few numbers changed.
GUARD = dict(hx=0.0, hy=-0.456, lean=5.0, nod=0.0,            # hips, body lean, head
             nx=0.085, ny=0.0, na=0.0, fx=-0.085, fy=0.0, fa=0.0,  # near and far foot: place and toe angle
             u1=22.0, f1=80.0, tool=128.0,                    # near arm (holds the ladle) and the ladle's direction
             u2=-20.0, f2=8.0)                                # far arm


def pose(base=GUARD, **change):
    return {**base, **change}


def idle(i, n=6):
    w = 2 * math.pi * i / n
    return pose(hy=GUARD["hy"] + 0.009 * math.sin(w), lean=5 + 2.0 * math.sin(w - 0.6), nod=2.5 * math.sin(w - 1.2),
                u1=22 + 3 * math.sin(w - 0.9), f1=80 + 4 * math.sin(w - 0.9), tool=128 + 4 * math.sin(w - 1.1),
                u2=-20 - 3 * math.sin(w - 0.9))


STRIDE, STAY, FRONT, LIFT = 0.72, 0.625, 0.21, 0.075          # one walk cycle covers STRIDE (two steps)


def walk_foot(t):
    """-> x, y, toe angle, is it on the ground. On the ground it moves back evenly: that is why it does not slide."""
    t %= 1.0
    if t < STAY:
        k = t / STAY
        toe = -12 * max(0, 1 - k / 0.18) + 34 * max(0, (k - 0.7) / 0.3)
        return FRONT - STRIDE * t, 0.0, toe, True
    k = (t - STAY) / (1 - STAY)
    back = FRONT - STRIDE * STAY
    e = k * k * (3 - 2 * k)
    return back + (FRONT - back) * e, -LIFT * math.sin(math.pi * k ** 0.75), 34 - 46 * e, False


def walk(i, n=8):
    t = i / n
    nx, ny, na, _ = walk_foot(t)
    fx, fy, fa, _ = walk_foot(t + 0.5)
    w = 2 * math.pi * t
    return pose(hy=-0.450 - 0.011 * math.cos(2 * w - 2.2), lean=8 + 1.5 * math.cos(2 * w), nod=1.5 * math.sin(2 * w),
                nx=nx, ny=ny, na=na, fx=fx, fy=fy, fa=fa,
                u1=16 - 9 * math.cos(w), f1=74 - 10 * math.cos(w), tool=132 + 5 * math.sin(w),
                u2=26 * math.cos(w), f2=30 + 22 * math.cos(w))


BACK1 = pose(hy=-0.43, lean=-6, nod=6, nx=0.13, fx=-0.12, u1=222, f1=200, tool=250, u2=35, f2=80)
BACK2 = pose(BACK1, hy=-0.415, lean=-12, nod=9, u1=238, f1=198, tool=262, u2=55, f2=100)
BACK3 = pose(BACK2, hy=-0.405, lean=-16, u1=250, f1=196, tool=274, u2=62)
FLASH = pose(hy=-0.42, lean=12, nod=-2, nx=0.20, fx=-0.15, u1=115, f1=125, tool=140, u2=-10, f2=30)
STRIKE = pose(hy=-0.385, lean=26, nod=-8, nx=0.24, fx=-0.17, fa=22.0, u1=70, f1=82, tool=88, u2=-55, f2=-30)
LAND = pose(STRIKE, hy=-0.365, lean=31, u1=45, f1=55, tool=58, u2=-65)
HOLD = pose(LAND, hy=-0.372, lean=29, tool=54)
BACK = {k: GUARD[k] * 0.57 + HOLD[k] * 0.43 for k in GUARD}

WALK_PLANT = [[s for s, t in (("near", i / 8), ("far", i / 8 + 0.5)) if walk_foot(t)[3]] for i in range(8)]

CLIPS = {
    "idle": dict(frames=[idle(i) for i in range(6)], ticks=[9] * 6, loop=True, planted=[["near", "far"]] * 6),
    "walk": {"frames": [walk(i) for i in range(8)], "ticks": [6] * 8, "loop": True, "planted": WALK_PLANT,
             "travel": STRIDE / 48, "from": "idle"},          # travel: forward per tick while the clip plays
    "blow": {"frames": [BACK1, BACK2, BACK3, FLASH, STRIKE, LAND, HOLD, BACK], "ticks": [7, 8, 8, 2, 2, 3, 9, 6],
             "loop": False, "hit": [3, 4], "from": "idle"},
}


# ---- the things that lag: scarf, coat hem, lantern. Points in WORLD space, simulated tick by tick.
def body(p):
    hip = np.array([p["hx"], p["hy"]])
    chest = along(hip, 180 - p["lean"], 0.215)
    neck = along(chest, 180 - p["lean"] * 0.8, 0.055)
    head = along(neck, 180 - p["lean"] * 0.4 - p["nod"], 0.078)
    return hip, chest, neck, head


def start():
    return {"x": 0.0, "scarf": None, "hem": None, "lamp": None}


def chain(pts, prev, root, rest, drag, fall, wind, pull, floor=-0.012):
    new = [root]
    for i in range(1, len(pts)):
        q = pts[i] + (pts[i] - prev[i]) * (1 - drag) + np.array([wind, fall])
        q += (new[i - 1] + rest[i] - rest[i - 1] - q) * pull
        d = q - new[i - 1]
        length = np.hypot(*(rest[i] - rest[i - 1]))
        q = new[i - 1] + d / max(np.hypot(*d), 1e-6) * length
        q[1] = min(q[1], floor)
        new.append(q)
    return new


def step(state, p, move):
    """move = (dx, dy) the figure travels in this tick."""
    state["x"] += move[0]
    off = np.array([state["x"], 0.0])
    hip, chest, neck, _ = body(p)
    root = neck + off + (-0.025, 0.012)
    srest = [root + np.array(d) for d in ((0, 0), (-0.062, 0.018), (-0.115, 0.052), (-0.155, 0.098), (-0.182, 0.150))]
    back = hip + off + (-0.075, -0.01)
    hrest = [back, back + (-0.040, 0.12), back + (-0.072, 0.245)]
    lroot = hip + off + (-0.070, 0.008)
    lrest = [lroot, lroot + (0, 0.075)]
    for key, rest, args in (("scarf", srest, (0.09, 0.0007, -0.0009, 0.09)), ("hem", hrest, (0.10, 0.0016, -0.0004, 0.13)),
                            ("lamp", lrest, (0.035, 0.0022, 0.0, 0.0))):
        if state[key] is None:
            state[key] = ([q.copy() for q in rest], [q.copy() for q in rest])
        now, prev = state[key]
        state[key] = (chain(now, prev, rest[0], rest, *args), now)


def limbs(c, parts, colour, far, seed):
    """Several rods as one piece: ink them all, then paint them without their own lines."""
    c.ink(*parts, colour=colour)
    for i, s in enumerate(parts):
        c.paint(s, colour, far=far, seed=seed + i, line=False)


def boot(c, ankle, deg, far):
    a = math.radians(deg)
    toe = np.array([math.cos(a), math.sin(a)])
    up = np.array([math.sin(a), -math.cos(a)])

    def at(x, y):
        return ankle + toe * x + up * y

    shape = [at(-0.040, 0.088), at(0.034, 0.088), at(0.032, 0.022), at(0.062, 0.010), at(0.092, -0.004), at(0.098, -0.020),
             at(0.088, -0.031), at(-0.038, -0.031), at(-0.046, -0.012), at(-0.036, 0.020)]
    c.paint(c.cloth(shape, at(-0.01, 0.10), at(0.03, -0.04), folds=0.12, count=2), BOOT, far=far, seed=11, gloss=0.4 * (1 - far),
            stroke=(0.06, 0.012))
    c.mark(c.limb(at(-0.040, -0.024), at(0.092, -0.024), 0.0055, 0.0055), rgb("#35231f") * (1 - 0.3 * far))     # the sole
    c.paint(c.limb(at(-0.034, 0.088), at(0.030, 0.088), 0.0135, 0.0135), BOOT * 1.35, far=far, seed=13)          # turned top


def leg(c, hip, x, y, toe, far):
    a = math.radians(toe)
    sole = ((-0.046, -0.012), (-0.038, -0.031), (0.088, -0.031), (0.098, -0.020))
    low = max(math.sin(a) * px - math.cos(a) * py for px, py in sole)     # how far the turned boot reaches down
    shift = (0.085 * (1 - math.cos(a)) + 0.02 * math.sin(a)) if toe > 0 else 0.0     # heel up: the toe stays put
    ankle = np.array([x + shift, y - low - 0.004])
    k = knee(hip, ankle)
    limbs(c, [c.limb(hip, k, 0.060, 0.042), c.limb(k, ankle, 0.043, 0.031)], TROUSER, far, 2)
    boot(c, ankle, toe, far)


def arm(c, shoulder, u, f, far):
    elbow = along(shoulder, u, UPPER)
    hand = along(elbow, f, FORE)
    limbs(c, [c.limb(shoulder, elbow, 0.050, 0.038), c.limb(elbow, along(elbow, f, FORE * 0.80), 0.037, 0.048)], COAT * 1.04, far, 21)
    c.paint(c.limb(along(elbow, f, FORE * 0.74), along(elbow, f, FORE * 0.84), 0.049, 0.051), LINING * 1.45, far=far, seed=23)
    return hand


def hand_at(c, hand, deg, far):
    d = along((0, 0), deg, 1.0)
    w = np.array([-d[1], d[0]])
    limbs(c, [c.oval(hand, 0.030, 0.029), c.limb(hand + d * 0.012 - w * 0.004, hand + w * 0.028 + d * 0.012, 0.012, 0.010)],
          SKIN, far, 24)


def paint(c, p, state):
    """Paints one picture, back to front, and returns the points other things hang on (figure units from the foot)."""
    off = np.array([state["x"], 0.0])
    hip, chest, neck, head = body(p)
    lean = p["lean"]
    scarf = [q - off for q in state["scarf"][0]]
    hem = [q - off for q in state["hem"][0]]
    lamp = [q - off for q in state["lamp"][0]]
    sh_far, sh_near = chest + (0.020, -0.012), chest + (-0.018, -0.004)
    far_hand = arm(c, sh_far, p["u2"], p["f2"], 0.6)
    hand_at(c, far_hand, p["f2"], 0.6)
    # the loose end of the scarf, far leg, near leg
    wave = [scarf[0], *scarf[1:]]
    c.paint(c.ribbon(wave, [0.064, 0.070, 0.066, 0.060, 0.056]), SCARF, seed=30, stroke=(0.09, 0.012))
    end = scarf[-1] - scarf[-2]
    end = end / np.hypot(*end)
    side_w = np.array([-end[1], end[0]])
    for s in (-1.5, -0.5, 0.5, 1.5):
        q = scarf[-1] + side_w * s * 0.014
        c.paint(c.limb(q - end * 0.004, q + end * 0.036 + side_w * s * 0.004, 0.0065, 0.003), SCARF * 1.1, seed=36)
    c.mark(c.limb(scarf[-2] + side_w * 0.030, scarf[-2] - side_w * 0.030, 0.0085, 0.0085), LINING * 1.2)
    leg(c, hip + (0.028, 0.0), p["fx"], p["fy"], p["fa"], 0.55)
    leg(c, hip + (-0.012, 0.004), p["nx"], p["ny"], p["na"], 0.0)
    # the coat: shoulders, waist, a flaring skirt whose back hangs on the simulated hem
    side = np.array([math.cos(math.radians(lean)), math.sin(math.radians(lean))])
    front_x = max(p["nx"], p["fx"])
    kick = max(0.0, front_x - 0.10) * 0.55
    front_hem = hip + (0.112 + kick, 0.215)
    mid = (hem[2] + front_hem) / 2 + (0.0, 0.028)
    skirt = [hip + (-0.074, -0.035), hem[1] + (-0.022, 0), hem[2] + (-0.040, 0.004), mid, front_hem, hip + (0.082, 0.06),
             hip + (0.078, -0.035)]
    c.paint(c.cloth(skirt, hip + (0, -0.06), (hem[2] + front_hem) / 2, folds=0.55, count=3.4), COAT, seed=40, stroke=(0.11, 0.015))
    for a, b in ((hem[2] + (-0.028, -0.006), mid + (-0.004, -0.010)), (mid + (-0.004, -0.010), front_hem + (-0.012, -0.012))):
        c.mark(c.limb(a, b, 0.0075, 0.0075), BRASS * 0.95)    # a sewn band along the hem
    torso = [chest - side * 0.078 + (0, -0.012), neck + (-0.030, 0.004), neck + (0.032, 0.006), chest + side * 0.082 + (0, -0.004),
             hip + side * 0.072 + (0.004, -0.085), hip + side * 0.084 + (0, -0.015), hip - side * 0.076 + (0, -0.018),
             hip - side * 0.068 + (-0.004, -0.095)]
    c.paint(c.cloth(torso, neck, hip, folds=0.16, count=2.0), COAT, seed=41, stroke=(0.09, 0.016))
    for k in (0.28, 0.52):                                   # two brass buttons
        q = neck + (hip - neck) * k + side * (0.045 - k * 0.02)
        c.paint(c.oval(q, 0.011, 0.011), BRASS, seed=42, gloss=0.8)
    c.paint(c.limb(hip - side * 0.078 + (0, -0.040), hip + side * 0.082 + (0, -0.040), 0.019, 0.019), BOOT * 0.85, seed=43)
    c.paint(c.oval(hip + side * 0.030 + (0, -0.040), 0.018, 0.021), BRASS, seed=44, gloss=0.8)
    # lantern on the belt
    top, low = lamp
    d = (low - top) / max(np.hypot(*(low - top)), 1e-6)
    w = np.array([d[1], -d[0]])
    mid_l = low + d * 0.022
    c.paint(c.limb(top, low - d * 0.028, 0.006, 0.006), BRASS * 0.7, seed=50)
    c.paint(c.oval(mid_l, 0.036, 0.040, math.atan2(-d[0], d[1])), BRASS, seed=51)
    c.mark(c.oval(mid_l, 0.024, 0.029, math.atan2(-d[0], d[1])), FLAME)
    c.mark(c.oval(mid_l + d * 0.006, 0.010, 0.016), rgb("#fff7d8"))
    c.mark(c.limb(mid_l - d * 0.03, mid_l + d * 0.03, 0.0035, 0.0035), BRASS * 0.55)
    c.paint(c.limb(low - d * 0.022 - w * 0.033, low - d * 0.022 + w * 0.033, 0.012, 0.012), BRASS * 0.9, seed=52)
    c.paint(c.limb(low + d * 0.064 - w * 0.024, low + d * 0.064 + w * 0.024, 0.010, 0.010), BRASS * 0.8, seed=53)
    c.glow(mid_l, 0.17, (1.0, 0.70, 0.25), 0.55)
    def near_arm():
        # near arm and the ladle
        elbow = along(sh_near, p["u1"], UPPER)
        hand = along(elbow, p["f1"], FORE)
        butt, tip = along(hand, p["tool"], -0.14), along(hand, p["tool"], 0.37)
        c.paint(c.limb(butt, tip, 0.0125, 0.0115), WOOD, seed=80, stroke=(0.09, 0.006))
        c.paint(c.limb(butt, butt + (tip - butt) * 0.04, 0.017, 0.017), BRASS, seed=80)
        arm(c, sh_near, p["u1"], p["f1"], 0.0)
        hand_at(c, hand, p["tool"], 0.0)
        a = math.radians(p["tool"])
        d = np.array([math.sin(a), math.cos(a)])                 # along the pole
        w = np.array([d[1], -d[0]])                              # the ladle's mouth opens this way
        cup = tip + d * 0.040
        bowl = [cup + d * math.cos(t) * 0.052 - w * math.sin(t) * 0.050 for t in np.linspace(0, math.pi, 9)]
        c.paint(c.cloth(bowl, cup + w * 0.02, cup - w * 0.06), BRASS, seed=81, gloss=0.9, stroke=(0.04, 0.009))
        lip = [cup + d * math.cos(t) * 0.052 + w * math.sin(t) * 0.014 for t in np.linspace(0, 2 * math.pi, 16)]
        c.paint(c.cloth(lip, cup - d * 0.06, cup + d * 0.06), BRASS * 1.18, seed=82, gloss=0.6)
        c.mark(c.oval(cup, 0.040, 0.008, math.atan2(d[1], d[0])), rgb("#4a86a8"))             # water in it
        return cup

    behind = p["u1"] > 120                                   # arm raised high: it passes behind the head, the face stays
    if behind:
        cup = near_arm()
    # head: neck, face, ear, hair, hat; then the scarf round the neck
    turn = math.radians(lean * 0.4 + p["nod"])
    cs, sn = math.cos(turn), math.sin(turn)

    def at(x, y):
        return head + np.array([x * cs - y * sn, x * sn + y * cs]) * HEAD

    def ov(x, y, rx, ry, turned=True):
        return c.oval(at(x, y), rx * HEAD, ry * HEAD, turn if turned else 0.0)

    def rod(a, b, r1, r2):
        return c.limb(at(*a), at(*b), r1 * HEAD, r2 * HEAD)

    c.paint(c.limb(neck, head, 0.032, 0.032), SKIN * 0.85, seed=60, flat=0.3)
    c.paint(ov(-0.022, -0.004, 0.072, 0.078, False), HAIR, seed=61, stroke=(0.06, 0.010))
    c.paint(ov(0.012, 0.008, 0.064, 0.070), SKIN, seed=62, flat=0.45, stroke=(0.05, 0.02))
    c.paint(rod((0.064, 0.008), (0.080, 0.018), 0.009, 0.011), SKIN * 1.02, seed=63, flat=0.4, stroke=(0.05, 0.02))
    c.mark(ov(0.040, -0.001, 0.0125, 0.0165), (1.0, 0.96, 0.90))                       # eye: white, dark, one light
    c.mark(ov(0.044, 0.000, 0.0085, 0.0140), (0.09, 0.05, 0.10))
    c.mark(ov(0.047, -0.006, 0.0032, 0.0040), (1.0, 0.98, 0.92))
    c.mark(rod((0.020, -0.023), (0.064, -0.020), 0.0065, 0.0045), HAIR * 0.55)
    c.mark(ov(0.026, 0.028, 0.018, 0.011, False), rgb("#d9705c"), 0.55, soft=0.012)
    c.paint(ov(-0.020, 0.006, 0.018, 0.024), SKIN, seed=64, flat=0.3, stroke=(0.03, 0.012))
    for a, b, r in (((-0.050, -0.030), (-0.082, 0.050), 0.026), ((-0.022, -0.038), (-0.042, 0.040), 0.019)):
        c.paint(rod(a, b, r, 0.006), HAIR, seed=65, stroke=(0.07, 0.008))
    c.paint(rod((0.068, 0.036), (0.020, 0.058), 0.015, 0.005), HAIR * 1.05, seed=66, stroke=(0.04, 0.007))   # moustache
    brim = [at(-0.150, -0.034), at(-0.105, -0.068), at(-0.062, -0.084), at(0.080, -0.080), at(0.142, -0.058), at(0.162, -0.036),
            at(0.085, -0.047), at(-0.050, -0.044)]
    crown = [at(-0.080, -0.062), at(-0.076, -0.118), at(-0.054, -0.152), at(-0.004, -0.170), at(0.040, -0.160),
             at(0.068, -0.122), at(0.078, -0.062)]
    c.paint(c.cloth(crown, at(-0.01, -0.20), at(0.0, -0.05), folds=0.1), HAT, seed=70, stroke=(0.07, 0.018))
    c.paint(rod((-0.074, -0.082), (0.072, -0.080), 0.014, 0.014), SCARF * 0.92, seed=71)
    c.paint(c.cloth(brim, at(-0.01, -0.13), at(0.0, 0.0)), HAT * 1.08, seed=72, stroke=(0.09, 0.016), gloss=0.35)
    c.paint(c.limb(neck + (-0.036, 0.002), neck + (0.034, 0.016), 0.031, 0.029), SCARF, seed=73)
    c.paint(c.limb(neck + (-0.020, 0.024), neck + (0.030, 0.034), 0.018, 0.015), SCARF * 0.92, seed=74)
    if not behind:
        cup = near_arm()
    return {"tip": cup, "lamp": mid_l, "near": np.array([p["nx"], p["ny"]]), "far": np.array([p["fx"], p["fy"]])}
