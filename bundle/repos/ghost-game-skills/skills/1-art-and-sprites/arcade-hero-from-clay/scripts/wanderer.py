"""The Wanderer, a sword hero in the look of 90s arcade games, in eight steps. Copy this file for your own hero and change it step by step.
Metres; x is his left (right in the picture), y backwards, z up. He is 1.85 m tall. `R` is his right side, the sword's."""
import math
import numpy as np
from arcade import ball, bone, box, carve, lock, melt, noise, project, ridges, shell, stamp, unit, way

V = np.array
NORMAL, HIGH = ((0.06, 0, 1.005), 2.13), ((0.06, 0, 1.40), 2.94)
FRAME, WIDE = NORMAL, 0.92      # the middle of the picture and how many metres it is high; how wide to high

# --- the skeleton: everything hangs on these points ----------------------------------------------------------------------------------
STAND = dict(shR=[-0.205, -0.030, 1.488], elR=[-0.335, 0.010, 1.235], wrR=[-0.400, -0.125, 1.020], fiR=[-0.415, -0.170, 0.950],   # shoulder, elbow, wrist, fist
             shL=[0.205, 0.050, 1.500], elL=[0.395, 0.085, 1.275], wrL=[0.345, -0.150, 1.205], fiL=[0.318, -0.225, 1.225],
             hiR=[-0.092, 0, 0.985], knR=[-0.235, -0.085, 0.530], anR=[-0.300, 0.035, 0.105], toR=[-0.375, -0.135, 0.045],         # hip, knee, ankle, toe
             hiL=[0.092, 0, 0.985], knL=[0.205, -0.110, 0.535], anL=[0.275, -0.005, 0.105], toL=[0.360, -0.165, 0.045],
             gripR=[-0.50, -0.28, -0.82], gripL=[0.30, 0.15, 0.94])                                                              # which way a rod in the fist points
POSES = {"stand": {},
         "raise": dict(shR=[-0.200, -0.050, 1.500], elR=[-0.420, -0.110, 1.600], wrR=[-0.400, -0.200, 1.840], fiR=[-0.385, -0.215, 1.915], gripR=[0.45, 0.30, 0.84]),
         "point": dict(elR=[-0.430, -0.150, 1.440], wrR=[-0.600, -0.330, 1.400], fiR=[-0.655, -0.390, 1.395], gripR=[-0.80, -0.50, 0.12])}
J, MARKS = {}, {}


def pose(name):
    J.clear()
    J.update({k: V(v, float) for k, v in {**STAND, **POSES[name]}.items()})
    J["gripR"], J["gripL"] = unit(J["gripR"]), unit(J["gripL"])
    global FRAME
    FRAME = HIGH if name == "raise" else NORMAL
    MARKS.update(nose=out_of_head([0, 0.106, -0.034]), fistL=J["fiL"])


# --- 1 body: eggs and bones that melt into each other. m makes it thicker: clothes are the same body, a little bigger -----------------
def torso(q, m=0.0):
    d = ball(q, [0, 0.0, 1.385], [0.170 + m, 0.112 + m, 0.150 + m])                               # ribs
    d = melt(d, ball(q, [0, -0.005, 1.18], [0.128 + m, 0.090 + m, 0.150 + m]), 0.06)               # waist
    d = melt(d, ball(q, [0, 0.005, 1.00], [0.142 + m, 0.104 + m, 0.095 + m]), 0.05)                # hips
    for s in (-1, 1):
        d = melt(d, bone(q, [s * 0.03, 0.02, 1.550], [s * 0.19, 0.012, 1.482], 0.046 + m, 0.056 + m), 0.05)      # neck to shoulder
        d = melt(d, ball(q, [s * 0.072, -0.075, 1.405], [0.078 + m, 0.045 + m, 0.058 + m]), 0.03)                # chest muscle
    return d


def arm(q, s, m=0.0):
    return way(q, [J["sh" + s], J["el" + s], J["wr" + s]], [0.066 + m, 0.050 + m, 0.034 + m])


def leg(q, s, m=0.0):
    k, a = J["kn" + s], J["an" + s]
    calf = k * 0.62 + a * 0.38 + V([0, 0.030, 0])
    return melt(way(q, [J["hi" + s], k, a], [0.093 + m, 0.060 + m, 0.041 + m]), ball(q, calf, [0.056 + m, 0.060 + m, 0.105 + m]), 0.04)


def fist(q, s, big=1.0):
    """A closed hand round a rod: a small box, four fingers bent twice, the thumb over them."""
    c, g = J["fi" + s], J["grip" + s]
    d = c - J["wr" + s]
    d = unit(d - (d @ g) * g)
    t, p = np.cross(g, d), (q - c) / big
    e = box(np.stack([p @ g, p @ d, p @ t], -1) + [0, 0.012, 0], [0, 0, 0], [0.040, 0.036, 0.024], 0.016)
    for i in range(4):
        k, r = g * (0.031 - 0.0207 * i), 0.0128 - 0.0008 * abs(i - 1.2)
        e = melt(e, way(p, [k + d * 0.018 + t * 0.018, k + d * 0.040 + t * 0.006, k + d * 0.036 - t * 0.020, k + d * 0.012 - t * 0.030], [r, r * 1.05, r, r * 0.9]), 0.0035)
    return melt(e, way(p, [g * 0.040 - d * 0.030 - t * 0.010, g * 0.044 + d * 0.002 - t * 0.028, g * 0.016 + d * 0.018 - t * 0.040], [0.0150, 0.0135, 0.0115]), 0.004) * big


def around(*names, m=0.12):
    """The box round some points of the skeleton, m metres bigger on every side."""
    p = np.stack([J[n] for n in names])
    return p.min(0) - m, p.max(0) + m


def body(M):
    def whole(q):
        d = melt(melt(torso(q), arm(q, "R"), 0.04), arm(q, "L"), 0.04)
        return melt(melt(d, melt(leg(q, "R"), leg(q, "L"), 0.03), 0.05), neck(q), 0.03)
    lo, hi = around("elR", "wrR", "elL", "wrL", "anR", "anL", "shL", "hiR", m=0.14)
    M.add("body", lo, np.maximum(hi, [0, 0.24, 1.70]), whole, "clay", 0.0075)
    for s in "RL":
        a, t = J["an" + s], J["to" + s]
        M.add("foot" + s, *around("an" + s, "to" + s, m=0.09), lambda q: bone(q, a + V([0, 0, -0.03]), t, 0.045, 0.032), "clay", 0.006)
        M.add("hand" + s, J["fi" + s] - 0.1, J["fi" + s] + 0.1, lambda q: fist(q, s, 1.05), "clay", 0.0045)
    M.add("skull", HC - 0.15, HC + 0.15, lambda q: head(in_head(q)), "clay", 0.0045)


# --- 2 trousers and boots: folds sit at knee, ankle and hip, nowhere else -------------------------------------------------------------
def legs(M):
    def trousers(q):
        d = np.maximum(torso(q, 0.012), q[..., 2] - 1.10)
        for s in "RL":
            k, a, hi = J["kn" + s], J["an" + s], J["hi" + s]
            e = leg(q, s, 0.022) - ridges(q, k + V([0, 0, 0.03]), a - hi, 0.10, 0.010, 2.2, 1.0) - ridges(q, k * 0.55 + a * 0.45, a - k, 0.10, 0.012, 2.6, 2.4)
            d = melt(d, e - ridges(q, hi * 0.65 + k * 0.35, k - hi, 0.13, 0.008, 2.0, 0.4) - 0.0035 * noise(q, 34, 3), 0.035)
        return np.maximum(d, 0.40 - q[..., 2])
    lo, hi = around("hiR", "hiL", "knR", "knL", "anR", "anL")
    M.add("trousers", [lo[0], lo[1] - 0.04, 0.38], [hi[0], hi[1] + 0.07, 1.12], trousers, "trousers", 0.0060)
    for s in "RL":
        k, a, t = J["kn" + s], J["an" + s], J["to" + s]
        n, f = unit(a - k), unit((t - a) * V([1, 1, 0]))

        def foot(q, m):
            heel = bone(q, a - f * 0.045 + V([0, 0, -0.045]), a + f * 0.075 + V([0, 0, -0.055]), 0.050 + m, 0.052 + m)
            return melt(heel, bone(q, a + f * 0.075 + V([0, 0, -0.055]), t + V([0, 0, 0.006]), 0.052 + m, 0.036 + m, [1, 1, 0.85]), 0.02)

        def boot(q):
            shaft = leg(q, s, 0.020) - ridges(q, a + V([0, 0, 0.055]), n, 0.055, 0.009, 1.8, 0.7) - 0.003 * noise(q, 40, 5)
            return np.maximum(melt(np.maximum(shaft, 0.115 - (q - k) @ n), foot(q, 0), 0.05), 0.022 - q[..., 2])
        lo, hi = around("kn" + s, "an" + s, "to" + s)
        lo[2], hi[2] = 0, hi[2] - 0.10
        M.add("boot" + s, lo, hi, boot, "leather_dark", 0.0055)
        M.add("sole" + s, lo - [0, 0, 0.01], [hi[0], hi[1], 0.08], lambda q: np.maximum(np.maximum(foot(q, 0.005), q[..., 2] - 0.030), -q[..., 2]), "black", 0.0050)
        M.add("cuff" + s, k - 0.14, k + 0.14, lambda q: np.maximum(shell(leg(q, s, 0.031), 0.008), np.abs((q - k) @ n - 0.118 - 0.02 * np.sin(np.arctan2(q[..., 1] - k[1], q[..., 0] - k[0]) * 2)) - 0.022), "leather", 0.0050)
        for j, z in enumerate((0.205, 0.275, 0.345)):                                              # three straps with buckles
            b = k + n * z + unit(V([-0.35, -1, 0])) * 0.098
            M.add(f"strap{s}{j}", a - [0.13, 0.13, 0], a + [0.13, 0.13, 0.42], lambda q: np.maximum(shell(leg(q, s, 0.029), 0.0055), np.abs((q - k) @ n - z + 0.05 * ((q - k) @ unit([1, 0.2, 0]))) - 0.0105), "leather", 0.0046)
            M.add(f"hardbuckle{s}{j}", b - 0.045, b + 0.045, lambda q: np.maximum(box(q, b, [0.017, 0.024, 0.017], 0.004), -box(q, b, [0.0095, 0.06, 0.0095], 0.002)), "steel", 0.0032)
        c = k + V([0, -0.052, 0.018])
        for j in range(3):                                                                        # knee plate: three layers that run out in points
            def plate(q):
                x, z = np.abs(q[..., 0] - c[0]), q[..., 2]
                skin = shell(ball(q, k + V([0, 0.01, 0.03 - 0.052 * j]), [0.092 + 0.004 * j, 0.098 + 0.004 * j, 0.090]), 0.0055)
                return np.maximum(np.maximum(skin, q[..., 1] - k[1] + 0.022), np.maximum(z - (c[2] + 0.075 - 0.052 * j) + x * (1.5 if j == 0 else 0.25), c[2] - 0.030 - 0.052 * j - z + 0.75 * x))
            M.add(f"hardknee{s}{j}", c - 0.13, c + 0.13, plate, "steel", 0.0042)


# --- 3 shirt, belts, pouch ------------------------------------------------------------------------------------------------------------
def chest(M):
    M.add("shirt", [-0.26, -0.17, 1.0], [0.26, 0.17, 1.62], lambda q: np.maximum(torso(q, 0.012) - 0.004 * noise(q, 40, 8) - ridges(q, [0, 0, 1.16], [0.1, 0, 1], 0.10, 0.008, 2.6, 0.5), 1.04 - q[..., 2]), "shirt", 0.0055)
    a, b = V([-0.17, -0.1, 1.50]), V([0.14, -0.1, 1.10])
    M.add("chest_strap", [-0.26, -0.20, 1.05], [0.26, 0.0, 1.58], lambda q: np.maximum(shell(torso(q, 0.026), 0.0065), np.abs((q - a) @ unit(np.cross(b - a, [0, 1, 0]))) - 0.021), "leather", 0.0046)
    o = V([-0.030, 0, 1.325])
    M.add("hardplate", [-0.10, -0.19, 1.27], [0.06, -0.08, 1.42], lambda q: np.maximum(np.maximum(shell(torso(q, 0.036), 0.005), np.abs((q - o) @ unit([0.79, 0, 0.61])) - 0.031), np.abs((q - o) @ unit([-0.61, 0, 0.79])) - 0.028), "steel", 0.0036)
    belt = lambda q, z, tilt, w, off: np.maximum(shell(torso(q, off), 0.0085), np.abs(q[..., 2] - z - tilt * q[..., 0]) - w)
    M.add("belt", [-0.24, -0.19, 1.0], [0.24, 0.19, 1.16], lambda q: belt(q, 1.075, 0.03, 0.026, 0.030), "leather", 0.0046)
    M.add("belt2", [-0.25, -0.20, 0.90], [0.25, 0.20, 1.16], lambda q: belt(q, 1.025, 0.26, 0.019, 0.036), "leather", 0.0046)
    M.add("hardbuckle", [-0.08, -0.19, 1.0], [0.08, -0.06, 1.14], lambda q: np.maximum(box(q, [0.0, -0.130, 1.075], [0.046, 0.020, 0.036], 0.008), -box(q, [0.0, -0.150, 1.075], [0.029, 0.016, 0.020], 0.004)), "gold", 0.0034)
    M.add("hardpin", [-0.05, -0.18, 1.05], [0.06, -0.09, 1.10], lambda q: box(q, [0.006, -0.143, 1.075], [0.030, 0.007, 0.0055], 0.002), "gold", 0.0030)
    M.add("pouch", [0.08, -0.24, 0.88], [0.26, -0.02, 1.10], lambda q: np.minimum(box(q, [0.158, -0.105, 0.985], [0.048, 0.036, 0.052], 0.018), box(q, [0.160, -0.120, 1.018], [0.053, 0.032, 0.026], 0.014)), "leather", 0.0046)
    M.add("hardpouch", [0.12, -0.22, 0.95], [0.20, -0.10, 1.03], lambda q: ball(q, [0.162, -0.153, 0.996], [0.011, 0.009, 0.011]), "gold", 0.0030)


# --- 4 coat: a shell round trunk and arms, open ahead, long tails that end in torn points ----------------------------------------------
_r = np.random.default_rng(11)
TEETH = np.cumsum(_r.uniform(0.07, 0.17, 60))                    # where round the body a torn point sits
TEETH = TEETH / TEETH[-1] * 2 * math.pi - math.pi
LONG = np.where(np.arange(60) % 2 == 0, _r.uniform(0.02, 0.10, 60), _r.uniform(-0.20, -0.05, 60))      # and how far it hangs
SHORT = np.where(np.arange(60) % 2 == 0, _r.uniform(0.0, 0.03, 60), _r.uniform(-0.085, -0.03, 60))
LONG[-1], SHORT[-1] = LONG[0], SHORT[0]


def coat(M):
    def top(q):
        z = q[..., 2]
        d = torso(q, 0.034) - ridges(q, [0, 0, 1.16], [0.2, 0, 1], 0.10, 0.010, 2.4, 1.5) - 0.004 * noise(q, 30, 2)
        for s in "RL":
            h, e, w = J["sh" + s], J["el" + s], J["wr" + s]
            n = unit(w - e)
            a = arm(q, s, 0.026) - ridges(q, e, w - h, 0.085, 0.014, 2.6, 0.8 if s == "R" else 2.0) - ridges(q, e * 0.35 + w * 0.65, w - e, 0.06, 0.010, 2.2, 1.4) - ridges(q, h * 0.6 + e * 0.4, e - h, 0.09, 0.007, 2.0, 0.4)
            d = melt(d, np.where((q - w) @ n > -0.06, np.maximum(a, (q - w) @ n + 0.050), a), 0.035)
        d = np.maximum(d, -torso(q, 0.018))
        gap = 0.045 + np.clip(z - 1.10, 0, 1) * 0.13 + np.clip(1.10 - z, 0, 1) * 0.6
        return np.maximum(np.maximum(np.where(q[..., 1] < 0.01, np.maximum(d, gap - np.abs(q[..., 0] - 0.004)), d), 1.03 - z), z - 1.60 - (0.30 if J["elR"][2] > 1.5 else 0) * (q[..., 0] < -0.2))

    def tails(q, thick, inner):
        z = q[..., 2]
        t = np.clip((1.10 - z) / 0.92, 0, 1)                                                       # 0 at the belt, 1 at the hem
        wx, wy = 0.178 + 0.225 * t ** 1.15, 0.135 + 0.150 * t ** 1.1                                # it gets wider downwards
        x, y = q[..., 0] / wx, (q[..., 1] - 0.035 * t) / wy
        a = np.arctan2(x, y)
        fold = 1 + (0.02 + 0.115 * t) * np.sin(a * 7 + 1.0 + 1.2 * t) + (0.02 + 0.05 * t) * np.sin(a * 13 + 2.0 - t) - inner     # seven big folds, thirteen small
        d = (np.abs(np.hypot(x, y) - fold) * np.minimum(wx, wy) - thick) * 0.62
        d = np.maximum(np.maximum(d, z - 1.105), (np.abs(a) - math.pi + 0.38 + 0.62 * t ** 0.8) * 0.10)                         # open ahead
        d = np.maximum(d, (0.235 + np.interp(a, TEETH, LONG) + 0.05 * np.cos(a) - z) * 0.5)                                     # torn hem
        for c, high in ((-1.9, 0.62), (-0.7, 0.50), (0.55, 0.66), (1.75, 0.55)):                                               # four long rips
            d = np.where(z < high, np.maximum(d, ((high - z) * 0.16 - np.abs(a - c - 0.12 * (high - z))) * 0.16), d)
        return d

    def collar(q):
        x, y, z = q[..., 0], q[..., 1], q[..., 2]
        d = shell(np.hypot(x / 1.10, (y - 0.012) / 0.95) - (0.092 + 0.30 * np.clip(z - 1.56, 0, 1)), 0.0075) * 0.85
        return np.maximum(np.maximum(d, 1.525 - z), np.maximum(z - 1.685 - 0.05 * np.cos(np.arctan2(x, y)), np.where(y < 0, 0.052 + 0.35 * np.clip(z - 1.56, 0, 1) - np.abs(x), -1)))
    lo, hi = around("elR", "wrR", "elL", "wrL", "shL", m=0.10)
    M.add("coat", [lo[0], min(lo[1], -0.30), 1.0], [hi[0], max(hi[1], 0.20), max(hi[2], 1.63)], top, "coat", 0.0058)
    M.add("tails", [-0.52, -0.36, 0.02], [0.52, 0.36, 1.12], lambda q: tails(q, 0.0075, 0.0), "coat", 0.0062, 2)
    M.add("lining", [-0.52, -0.36, 0.04], [0.52, 0.36, 1.10], lambda q: tails(q, 0.0060, 0.055), "lining", 0.0064, 2)
    M.add("collar", [-0.17, -0.17, 1.50], [0.17, 0.16, 1.74], collar, "coat", 0.0048)
    for i, z in enumerate((1.345, 1.255, 1.165)):
        for s in (-1, 1):
            b = V([0.004 + s * (0.100 + 0.13 * max(z - 1.10, 0)), -0.17, z])
            M.add(f"hardbutton{i}{s}", b - [0.03, 0.09, 0.03], b + [0.03, 0.12, 0.03], lambda q: np.maximum(np.maximum(shell(torso(q, 0.050), 0.008), np.hypot(q[..., 0] - b[0], q[..., 2] - b[2]) - 0.0125), q[..., 1]), "gold", 0.0034)


# --- 5 cape and scarf: the big shape of the shoulders, the one loud colour, the wind ---------------------------------------------------
def scarf(M):
    def cape(q, off=0.044, low=1.345):
        z, a = q[..., 2], np.arctan2(q[..., 0], q[..., 1])
        d = torso(q)
        for s in "RL":
            d = melt(d, bone(q, J["sh" + s], J["sh" + s] * 0.45 + J["el" + s] * 0.55, 0.062, 0.066), 0.07)
        d = shell(d - off - 0.012 * np.sin(a * 9 + 2) * np.clip((1.52 - z) * 7, 0, 1) - 0.007 * np.sin(a * 17 + z * 30) * np.clip((1.50 - z) * 8, 0, 1) - 0.006 * noise(q, 26, 9) - 0.10 * np.clip(1.50 - z, 0, 1), 0.0075)
        d = np.maximum(d * 0.8, low + np.interp(a, TEETH, SHORT) - 0.05 * np.cos(a) - z)
        return np.maximum(d, np.maximum(z - 1.66 - (0.10 if J["elR"][2] > 1.5 else 0), np.where(q[..., 1] < 0, 0.020 + 0.75 * np.clip(1.57 - z, 0, 1) - np.abs(q[..., 0] + 0.02), -1)))

    def roll(q):
        c = q - V([0, -0.004, 1.600])
        a, r = np.arctan2(c[..., 1], c[..., 0]), np.hypot(c[..., 0] / 1.02, c[..., 1])
        z = c[..., 2] - 0.030 * np.sin(a) * 0.9
        w = np.arctan2(z, r - 0.090)
        return np.hypot(r - 0.090, z / 1.25) - 0.041 - 0.0065 * np.sin(3 * w + 2 * a) - 0.004 * np.sin(7 * w + 5 * a + 1)
    lo, hi = around("shR", "elR", "shL", "elL", m=0.02)
    M.add("cape", [min(lo[0] - 0.05, -0.40), -0.25, 1.18], [max(hi[0], 0.42), 0.27, max(hi[2] + 0.12, 1.68)], cape, "mantle", 0.0056, 2)
    M.add("scarf", [-0.17, -0.18, 1.51], [0.17, 0.16, 1.70], roll, "scarf", 0.0046)
    ends = (([[0.06, 0.09, 1.60], [0.18, 0.16, 1.640], [0.32, 0.19, 1.605], [0.46, 0.20, 1.655], [0.60, 0.20, 1.620], [0.74, 0.22, 1.690]], [0.05, 0.085, 0.115, 0.125, 0.105, 0.012]),
            ([[0.05, 0.10, 1.58], [0.19, 0.19, 1.575], [0.33, 0.23, 1.500], [0.47, 0.24, 1.515], [0.60, 0.26, 1.440]], [0.05, 0.08, 0.10, 0.085, 0.004]))
    for i, (path, wide) in enumerate(ends, 1):                                                      # two long ends blown to one side
        p, f = lock(path, wide, [0.020, 0.016, 0.014, 0.012, 0.004], [0.35, 4.0, 1.3], turns=40)
        M.raw(f"scarf_end{i}", p + 0.010 * np.sin(p[:, :1] * 38 + i) * V([0, 0.5, 1]), f, "scarf")


# --- 6 steel and gloves: only on ONE shoulder, so that left and right are different ----------------------------------------------------
PLATES = {"R": 2, "L": 1}          # steel on the forearms: a short forearm has room for one


def steel(M):
    c = J["shL"] + V([0.022, 0.0, 0.028])
    for j in range(3):
        M.add(f"hardshoulder{j}", c - 0.17, c + 0.17, lambda q: np.maximum(np.maximum(shell(ball(q, c + V([0.020 * j, 0, -0.042 * j]), [0.112 + 0.004 * j, 0.116, 0.100]), 0.0065), c[2] - 0.020 - 0.046 * j - q[..., 2] - 0.10 * (q[..., 0] - c[0])), -(q[..., 0] - c[0]) - 0.075), "steel", 0.0046)
    M.add("hardspike", c - [0.05, 0.08, 0.0], c + [0.17, 0.08, 0.24], lambda q: bone(q, c + V([0.045, 0, 0.075]), c + V([0.095, 0, 0.205]), 0.032, 0.002, [1, 0.8, 1]), "steel", 0.0044)
    for s in "RL":
        e, w = J["el" + s], J["wr" + s]
        n, (lo, hi) = unit(w - e), around("el" + s, "wr" + s, m=0.11)
        M.add("glove" + s, J["fi" + s] - 0.10, J["fi" + s] + 0.10, lambda q: fist(q, s, 1.12), "glove", 0.0038)
        M.add("wrap" + s, lo, hi, lambda q: np.maximum(arm(q, s, 0.014) - 0.0035 * np.sin(((q - w) @ n) * 190 + 1.5 * np.sin(np.arctan2(q[..., 0] - w[0], q[..., 2] - w[2]))), np.maximum(-((q - w) @ n) - 0.075, (q - w) @ n - 0.030)), "wrap", 0.0042)
        for j in range(PLATES[s]):
            M.add(f"hardarm{s}{j}", lo, hi, lambda q: np.maximum(np.maximum(shell(arm(q, s, 0.034 + 0.004 * j), 0.0060), np.abs((q - w) @ n + 0.075 + 0.066 * j) - 0.036), (q - w) @ unit([0.1, 1, -0.1]) - 0.012), "steel", 0.0042)


# --- 7 head and hair: its own little room, turned to the enemy ------------------------------------------------------------------------
HC = V([-0.004, -0.022, 1.742])
_yaw, _pitch = math.radians(-30), math.radians(8)                 # looks past his sword, chin a little down
AHEAD = V([math.sin(_yaw) * math.cos(_pitch), -math.cos(_yaw) * math.cos(_pitch), -math.sin(_pitch)])
LEFT = -unit(np.cross(AHEAD, [0, 0, 1]))
TOP = -np.cross(LEFT, AHEAD)
TOP = TOP if TOP[2] > 0 else -TOP


def in_head(q):
    return np.stack([(q - HC) @ LEFT, (q - HC) @ AHEAD, (q - HC) @ TOP], -1)


def out_of_head(p):
    return HC + p[0] * LEFT + p[1] * AHEAD + p[2] * TOP


def head(p):
    """x left, y ahead, z up, from the middle of the head."""
    d = melt(ball(p, [0, -0.014, 0.048], [0.074, 0.092, 0.080]), ball(p, [0, 0.028, -0.008], [0.0575, 0.056, 0.078]), 0.03)          # skull, face
    for s in (-1, 1):
        d = melt(d, bone(p, [s * 0.056, -0.004, -0.040], [s * 0.019, 0.060, -0.095], 0.0195, 0.0150), 0.022)                       # jaw
        d = melt(d, ball(p, [s * 0.043, 0.050, -0.016], [0.021, 0.020, 0.0135]), 0.014)                                            # cheek bone
    d = melt(d, ball(p, [0, 0.066, -0.100], [0.021, 0.017, 0.0155]), 0.014)                                                        # chin
    d = melt(d, bone(p, [-0.040, 0.066, 0.021], [0.040, 0.066, 0.021], 0.0115, 0.0115), 0.012)                                     # brow
    for s in (-1, 1):
        d = carve(d, ball(p, [s * 0.030, 0.090, 0.003], [0.0185, 0.0165, 0.0100]), 0.008)                                          # eye hollows
    d = melt(d, bone(p, [0, 0.078, 0.012], [0, 0.100, -0.031], 0.0060, 0.0090), 0.007)                                             # nose
    d = melt(d, bone(p, [-0.011, 0.086, -0.035], [0.011, 0.086, -0.035], 0.0062, 0.0062), 0.005)
    d = melt(d, ball(p, [0, 0.0800, -0.0600], [0.0205, 0.0085, 0.0044]), 0.004)                                                    # lips
    return melt(d, ball(p, [0, 0.0790, -0.0695], [0.0160, 0.0085, 0.0050]), 0.004)


def neck(q):
    return bone(q, [0, 0.018, 1.52], HC + V([0, 0.030, -0.06]), 0.060, 0.052)


def on_skull(a, u, k=0.0):
    """A point on the skull: a round it (0 = ahead), u up (0 = ears, 1.5 = crown), k metres outside."""
    return V([math.sin(a) * math.cos(u) * (0.080 + k), -0.016 + math.cos(a) * math.cos(u) * (0.098 + k), 0.050 + math.sin(u) * (0.086 + k)])


def strand(M, path, wide, deep=(0.010, 0.024, 0.018, 0.0015), lean=0.0):
    p, f = lock([out_of_head(v) for v in path], wide, deep, out_of_head([0, -0.01, 0.03]), turns=20, lean=lean)
    M.raw(f"hair{len(M.parts)}", p, f, "hair")


def skin_of_head(M):
    M.add("face", HC - 0.15, HC + 0.15, lambda q: head(in_head(q)), "skin", 0.0034, 2)
    M.add("neck", [-0.09, -0.09, 1.50], [0.09, 0.11, 1.72], neck, "skin", 0.0050)
    M.add("ears", HC - 0.15, HC + 0.15, lambda q: np.minimum(*(carve(ball(in_head(q), [s * 0.075, -0.006, -0.004], [0.0105, 0.019, 0.029]), ball(in_head(q), [s * 0.086, 0.000, -0.002], [0.010, 0.012, 0.019]), 0.003) for s in (-1, 1))), "skin", 0.0034)


def scalp(M):
    def cap(q):
        p = in_head(q)
        return np.maximum(ball(p, [0, -0.016, 0.050], [0.080, 0.098, 0.086]), np.maximum(-0.050 - p[..., 2], np.where(p[..., 1] > 0.02, 0.066 - p[..., 2] + 0.25 * np.abs(p[..., 0]), -1)))
    M.add("scalp", HC - 0.15, HC + 0.15, cap, "hair", 0.0046)


def hair(M):
    skin_of_head(M)
    scalp(M)
    r = np.random.default_rng(4)
    wind = V([0.95, -0.55, 0.12])                                                                  # all blades go the scarf's way
    for row, (u, many, long, rise) in enumerate(((0.50, 10, 0.125, -0.05), (0.92, 9, 0.130, 0.10), (1.25, 7, 0.125, 0.16), (0.12, 9, 0.110, -0.35), (-0.32, 8, 0.100, -0.75))):
        for i in range(many):
            a = (i + 0.5 * (row % 2)) / (many - 1) * 4.7 - 2.35 if row < 3 else math.pi + (i / (many - 1) - 0.5) * 3.5
            b = on_skull(a, u, 0.004)
            out = unit(b - V([0, -0.016, 0.03]))
            go = unit(out * 0.42 + wind + [0, 0, rise])
            far = (long + r.uniform(-0.03, 0.03)) * (0.62 + 0.75 * max(0.0, math.sin(a) * 0.7 + 0.45))
            strand(M, [b - out * 0.010 - go * 0.020, b + out * 0.012, b + out * 0.018 + go * far * 0.5, b + out * 0.010 + go * far * 1.05 + V([0, 0, 0.018])], [0.024, 0.044, 0.036, 0.0012], lean=r.uniform(-0.2, 0.2))
    for a, x, z, w in ((-0.60, -0.058, 0.022, 0.018), (-0.35, -0.030, 0.012, 0.022), (-0.10, 0.004, 0.022, 0.018), (0.15, 0.034, 0.000, 0.022), (0.45, 0.064, -0.030, 0.022)):   # some fall over the brow
        m = on_skull(a, 0.62, 0.022)
        strand(M, [on_skull(a * 0.8, 0.98, 0.006), m, V([x * 0.95, 0.094 - abs(x) * 0.35, (m[2] + z) / 2 + 0.004]), V([x, 0.092 - abs(x) * 0.45, z])], [0.014, w * 1.2, w, 0.0012], (0.006, 0.013, 0.010, 0.001))
    for s in (-1, 1):
        strand(M, [on_skull(s * 1.25, 0.7, 0.004), on_skull(s * 1.30, 0.1, 0.010), V([s * 0.080, 0.018, -0.030]), V([s * 0.074, 0.026, -0.062])], [0.018, 0.026, 0.020, 0.0012], (0.006, 0.012, 0.010, 0.001))


# --- 8 the weapon: a flat outline made thick, thin at the edge --------------------------------------------------------------------------
def rod(name, M, a, b, thick, mat, step=0.0044, wound=0.0):
    """A shaft through the right fist from a to b metres along the grip."""
    o, d = J["fiR"], J["gripR"]
    p, r = V([o + d * a, o + d * b]), thick + 0.03
    M.add(name, p.min(0) - r, p.max(0) + r, lambda q: bone(q, p[0], p[1], thick, thick) - wound * np.abs(np.sin(((q - o) @ d) * 95)), mat, step)


def outline(M, name, points, deep, mat, bow=lambda x: 0 * x):
    """points: (along the grip, across it), once round. Thin at the edge, `deep` in the middle."""
    o, d = J["fiR"], J["gripR"]
    up = unit(np.cross(d, [-0.28, -0.95, 0.06]))                                                   # its flat side to us
    side, p = np.cross(d, up), V(points, float)
    n, c = len(p), bow(p[:, 0])
    inner = np.stack([p[:, 0], c + (p[:, 1] - c) * 0.25], 1)
    rows = [(inner, -deep), (p, -deep * 0.12), (p, deep * 0.12), (inner, deep)]
    spots = np.concatenate([o + u[:, :1] * d + u[:, 1:] * up + side * k for u, k in rows])
    faces = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(3) for i in range(n)]
    M.raw(name, spots, faces + [tuple(range(n))[::-1], tuple(3 * n + i for i in range(n))], mat)


def sword(M):
    o, d = J["fiR"], J["gripR"]
    up = unit(np.cross(d, [-0.28, -0.95, 0.06]))
    bow = lambda x: -0.105 * np.clip((x - 0.075) / 0.945, 0, 1) ** 2
    x = np.linspace(0.075, 1.02, 40)
    w = 0.0225 - 0.004 * (x - 0.075)
    w = np.where(x > 0.84, w * np.clip((1.02 - x) / 0.18, 0.02, 1) ** 0.75, w)
    outline(M, "hardblade", np.concatenate([np.stack([x, bow(x) + w * 0.55], 1), np.stack([x, bow(x) - w], 1)[::-1]]), 0.0085, "steel_blade", bow)
    rod("grip", M, -0.20, 0.055, 0.017, "wrap", wound=0.0028)
    g, k = o + d * 0.066, o - d * 0.21
    M.add("hardguard", g - 0.08, g + 0.08, lambda q: np.maximum(np.hypot((q - o) @ up, ((q - o) @ np.cross(d, up)) * 1.5) - 0.058, np.abs((q - g) @ d) - 0.0085), "gold", 0.0040)
    M.add("hardknob", k - 0.05, k + 0.05, lambda q: ball(q, k, [0.024] * 3), "gold", 0.0036)


STEPS = [("body", body), ("legs", legs), ("chest", chest), ("coat", coat), ("scarf", scarf), ("steel", steel), ("hair", hair), ("weapon", sword)]

# --- colours: a ramp per material, dark to light. Shadows run to blue or violet, lights to yellow --------------------------------------
NIGHT = dict(
    skin=["#3a1a1c", "#7a3c2c", "#b0643f", "#d8935c", "#f0bd84", "#ffdfb0"], hair=["#05060c", "#0b0f20", "#141c36", "#21315a", "#3a5688", "#7ea6cc"],
    trousers=["#08090f", "#11131e", "#1b1f2e", "#282d40", "#394058", "#525a74"], shirt=["#08080c", "#121219", "#1d1c27", "#2b2936", "#3e3b4a"],
    leather=["#120a0a", "#28160f", "#432616", "#653b20", "#8c5730", "#bd8450"], leather_dark=["#08080c", "#121118", "#1e1b24", "#302a34", "#443e4a", "#5f5866"], black=["#050508", "#0d0d13", "#181820"],
    steel=["#10131f", "#2a3146", "#4c5670", "#7c89a4", "#b2bfd2", "#eef4fa"], steel_blade=["#1a2032", "#3c4a66", "#6c7e9c", "#a4b6cc", "#dbe7f1", "#ffffff"],
    gold=["#2e1808", "#66380f", "#a06418", "#d49a34", "#f4cf6a", "#fff2b8"], glove=["#0a080b", "#19141a", "#2b232a", "#43373e", "#66565c"], wrap=["#2a201c", "#54443a", "#837060", "#b09c86", "#d8c8b0"],
    coat=["#05060d", "#0a0d1a", "#11162a", "#1a2240", "#2a3558", "#46557c"], mantle=["#05060c", "#0a0c18", "#101427", "#181f38", "#26304f", "#3e4c74"],
    lining=["#1a0509", "#380911", "#5c101c", "#841a28", "#ac2c36"], scarf=["#26040a", "#560a14", "#8c1420", "#bc2430", "#e24a48", "#ff8a78"])
CRIMSON = dict(
    NIGHT, coat=["#080405", "#14080a", "#260c10", "#421218", "#661c22", "#8e3230"], mantle=["#070305", "#100609", "#1e0a0e", "#340f15", "#50171d", "#742a2a"],
    lining=["#0b0d14", "#141824", "#202638", "#303a54", "#46546e"], scarf=["#1a160e", "#3c3220", "#6a5a38", "#9c8858", "#ccb884", "#f4e8bc"],
    hair=["#0a0708", "#1a1012", "#34191a", "#5c2822", "#923e2a", "#d07a48"], trousers=["#08080a", "#121216", "#1d1c22", "#2c2a32", "#403c46", "#5c5662"])
ASH = dict(
    NIGHT, coat=["#0c0e10", "#1a1e20", "#2c3234", "#464e4e", "#6a7470", "#98a09a"], mantle=["#0a0c0d", "#15191a", "#252a2b", "#3a4141", "#58615e", "#828b86"],
    lining=["#0a1210", "#10221e", "#183a32", "#22564a", "#347a68"], scarf=["#08201c", "#0e3c34", "#166054", "#249080", "#4cc0a8", "#a4f0d8"],
    hair=["#14161a", "#2c3036", "#50565e", "#7e868e", "#b0b8bc", "#eef2f0"], trousers=["#0a0a0c", "#16171a", "#24262a", "#363a3e", "#4e5458", "#6c7476"])
PALETTES = {"night": NIGHT, "crimson": CRIMSON, "ash": ASH}
# brighter (+) or darker (-) than the light says, per material: 0.1 is about half a tone
GAIN = dict(coat=-0.06, mantle=-0.05, lining=0.16, steel=-0.17, leather_dark=-0.08, hair=-0.16, scarf=-0.06, skin=0.06, glove=0.10, wrap=0.0)

# --- the face by hand: no rule makes a look. At 226 high; another size needs its own rows ------------------------------------------------
INKS = dict(l="#1a0b10", d="#5a2620", s="#8c4a34", m="#b8683f", w="#f4e8dc", i="#6fb0e0", p="#0c0a14", h="#ffd9a8", r="#7c2c28")
FACE = ["ll........llll",
        ".llll..mlllll.",     # l brow and lash
        ".lwpl..lpiwll.",     # w white, p pupil, i iris
        "..ddm..dsdddd.",
        ".....h.sd.....",     # h light on the nose, s d its shadow
        ".....hhsd.....",
        "....sddd......",
        "..............",
        "..m.......s...",
        "...ldddll.....",     # the mouth
        "....mhms......",
        ".............."]


def face(im, g):
    if g["h"] < 200:
        return
    x, y = project(g, MARKS["nose"])
    stamp(im, FACE, (int(x) - 5, int(y) - 7), INKS)
    x, y = (int(v) for v in project(g, MARKS["fistL"]))
    for row in (-3, 0, 3):                                                                         # knuckles: a light over a dark
        n = 3 if row == 0 else 2
        stamp(im, ["h" * n, "d" * n], (x - 3, y + row - 1), {"h": "#7c6a72", "d": "#0a080b"})
