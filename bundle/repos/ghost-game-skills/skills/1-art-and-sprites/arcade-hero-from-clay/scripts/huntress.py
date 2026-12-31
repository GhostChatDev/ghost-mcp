"""A second hero out of the Wanderer's parts: a slimmer body, a hood in place of the wild hair, a spear in place of the sword, no steel shoulder.
Shows how little a new hero needs: own numbers for the skeleton, two new parts, one new list of colours."""
import numpy as np
import wanderer as w
from arcade import ball, lock, ridges, shell, stamp, project, unit

V = np.array
FRAME, WIDE = ((0.02, 0, 1.13), 2.46), 0.92                        # higher: the spear stands over her head
w.STAND.update(shR=[-0.180, -0.020, 1.478], elR=[-0.330, -0.030, 1.270], wrR=[-0.420, -0.170, 1.300], fiR=[-0.445, -0.225, 1.330],
               shL=[0.180, 0.030, 1.482], elL=[0.300, 0.085, 1.255], wrL=[0.235, -0.080, 1.060], fiL=[0.215, -0.130, 1.010],
               knR=[-0.170, -0.100, 0.530], anR=[-0.200, 0.020, 0.105], toR=[-0.250, -0.150, 0.045], gripR=[-0.06, -0.04, 1.0], gripL=[0.2, -0.9, -0.3])
w.POSES = {"stand": {}}
pose, MARKS, POSES = w.pose, w.MARKS, w.POSES


def torso(q, m=0.0):                                              # narrower ribs, waist higher and slimmer
    d = w.melt(ball(q, [0, 0.0, 1.385], [0.142 + m, 0.100 + m, 0.140 + m]), ball(q, [0, -0.005, 1.19], [0.100 + m, 0.078 + m, 0.150 + m]), 0.06)
    d = w.melt(d, ball(q, [0, 0.005, 1.00], [0.140 + m, 0.104 + m, 0.100 + m]), 0.05)
    for s in (-1, 1):
        d = w.melt(d, w.bone(q, [s * 0.03, 0.02, 1.545], [s * 0.165, 0.012, 1.475], 0.040 + m, 0.050 + m), 0.05)
        d = w.melt(d, ball(q, [s * 0.062, -0.078, 1.385], [0.062 + m, 0.050 + m, 0.058 + m]), 0.03)
    return d


w.torso = torso                                                   # every piece of clothing follows by itself


def hood(M):
    """A shell round the head with a point behind, open where the face looks out, and a few strands before it."""
    w.skin_of_head(M)
    w.scalp(M)

    def cloth(q):
        p = w.in_head(q)
        d = w.melt(ball(p, [0, -0.020, 0.040], [0.108, 0.128, 0.128]), w.bone(p, [0, -0.080, 0.090], [0.0, -0.215, 0.045], 0.070, 0.010), 0.06)
        d = w.melt(d, ball(q, [0, 0.02, 1.60], [0.135, 0.125, 0.060]), 0.06) - ridges(p, [0, -0.02, -0.02], [0, 0.4, 1], 0.09, 0.008, 2.0, 1.0)
        window = ball(p, [0, 0.110, -0.005], [0.080, 0.115, 0.112])
        return np.maximum(np.maximum(shell(d, 0.008), -window), 1.545 - q[..., 2])
    M.add("hood", w.HC - [0.24, 0.24, 0.24], w.HC + [0.24, 0.30, 0.19], cloth, "mantle", 0.0050, 2)
    for a, x, z, wide in ((-0.55, -0.052, -0.020, 0.022), (-0.25, -0.022, 0.018, 0.022), (0.05, 0.012, 0.026, 0.020), (0.40, 0.052, -0.045, 0.024)):
        m = w.on_skull(a, 0.62, 0.018)
        w.strand(M, [w.on_skull(a * 0.8, 0.98, 0.004), m, V([x * 0.95, 0.092 - abs(x) * 0.35, (m[2] + z) / 2]), V([x, 0.090 - abs(x) * 0.45, z])], [0.014, wide * 1.2, wide, 0.0012], (0.006, 0.013, 0.010, 0.001))


def spear(M):
    w.rod("shaft", M, -1.24, 0.62, 0.0125, "leather", 0.0060)
    x = np.array([0.60, 0.66, 0.72, 0.80, 0.90, 0.99])
    wide = np.array([0.012, 0.016, 0.040, 0.034, 0.020, 0.001])
    w.outline(M, "hardpoint", np.concatenate([np.stack([x, wide], 1), np.stack([x, -wide], 1)[::-1]]), 0.012, "steel_blade")
    o = w.J["fiR"] + w.J["gripR"] * 0.60
    for i, end in enumerate(([0.16, 0.02, -0.10], [0.13, 0.05, -0.19])):                        # two ribbons in the scarf's wind
        p, f = lock([o, o + V(end) * 0.5 + [0, 0, 0.03], o + V(end), o + V(end) * 1.5 + [0, 0, 0.02]], [0.012, 0.030, 0.034, 0.003], [0.008, 0.007, 0.006, 0.002], o + [0, 3, 0], turns=20)
        M.raw(f"ribbon{i}", p, f, "scarf")


w.PLATES["R"] = 1


def gloves(M):
    w.steel(M)
    M.parts = [p for p in M.parts if not p[0].startswith(("hardshoulder", "hardspike"))]


STEPS = [("body", w.body), ("legs", w.legs), ("chest", w.chest), ("coat", w.coat), ("scarf", w.scarf), ("gloves", gloves), ("hood", hood), ("weapon", spear)]
PALETTES = {"moss": dict(
    w.NIGHT, coat=["#070b09", "#0f1a15", "#1a2c22", "#2a4433", "#446349", "#6f8c62"], mantle=["#0c0a06", "#1c1810", "#33291a", "#514128", "#77603a", "#a58a58"],
    lining=["#140c06", "#2c1a0c", "#4c2e14", "#73481f", "#9a6630"], scarf=["#2c1204", "#642a08", "#a04a10", "#d47820", "#f4a848", "#ffd890"],
    hair=["#1c1410", "#4a3428", "#8a6648", "#c49a6a", "#e8cc98", "#fff0cc"], trousers=["#0c0a0a", "#1a1716", "#2c2724", "#433c36", "#5f554b", "#80745f"])}
GAIN = dict(w.GAIN, hair=0.04, coat=-0.02, leather_dark=0.04, trousers=0.02)
INKS = dict(l="#1a0b10", w="#fff4e4", p="#12302a", i="#58b080", a="#ffdfb0", b="#f0bd84", c="#d8935c", e="#b0643f", o="#e8967a", r="#a03a38")
# The hood throws its shadow on the face, so all of it is set by hand: skin in three tones, light from the left, then eyes and mouth.
FACE = ["cbbbbbbbbcc.",
        "clllbbblllle",                                          # brow and lash in one: the darkest line
        "blwpibbwpile",                                          # w white, p pupil, i iris: both eyes look the same way
        "bbwiibbwiice",
        "bbbbbbbbbbce",
        "baabbacbbcce",                                          # a light on cheek and nose, c its shadow
        ".boabbcbocce",                                          # o blush
        ".bbbbbbbbce.",
        "..bbrrrbce..",                                          # the mouth: three pixels
        "...bbbbce...",
        "....bcce...."]


def face(im, g):
    if g["h"] >= 200:
        x, y = project(g, MARKS["nose"])
        stamp(im, FACE, (int(x) - 5, int(y) - 5), INKS)
