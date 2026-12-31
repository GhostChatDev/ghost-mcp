"""The moves of a hero as joint angles: idle, run, turn, crouch, jump, fall, land, roll. move.py draws and checks them.
Every move is a function of u, 0 to 1 through the move, and gives a pose for figure.py. Lengths are in body heights."""
import math
from figure import FORE, UPPER, add, joints, leg_to, way

STRIDE = 2.1       # how far one round of the run goes (two steps), in body heights
STAND = .285       # part of the round in which one foot stands on the ground
FRONT = .28        # the foot comes down this far before the hip

# The way of the ball of the foot through the air, seen from the hip: u after leaving the ground, x, y, foot angle
SWING = [(0, FRONT - STRIDE * STAND, 0, 52), (.20, -.47, .21, 88), (.45, -.17, .285, 70), (.70, .20, .20, 24), (.88, .37, .075, 0), (1, FRONT, 0, 0)]


def curve(points, u, i):
    """A smooth line through the points (their first number is the time)."""
    k = max(n for n in range(len(points) - 1) if points[n][0] <= u)
    a, b = points[k], points[k + 1]
    t, w = (u - a[0]) / (b[0] - a[0]), b[0] - a[0]
    slope = lambda n: (points[min(n + 1, len(points) - 1)][i] - points[max(n - 1, 0)][i]) / (points[min(n + 1, len(points) - 1)][0] - points[max(n - 1, 0)][0])
    p, q = slope(k) * w, slope(k + 1) * w
    return (2 * t**3 - 3 * t**2 + 1) * a[i] + (t**3 - 2 * t**2 + t) * p + (-2 * t**3 + 3 * t**2) * b[i] + (t**3 - t**2) * q


def foot(u):
    """Ball of the foot from the hip (x), its height, its angle. On the ground it goes back exactly as fast as the body goes forward."""
    u %= 1
    if u < STAND:
        return FRONT - STRIDE * u, 0, max(0, u / STAND - .55) * 60
    v = (u - STAND) / (1 - STAND)
    return tuple(curve(SWING, v, i) for i in (1, 2, 3))


def run(u):
    wave = math.cos(2 * math.pi * u)
    p = {"hip": (0, .448 + .026 * math.cos(4 * math.pi * (u - .40))), "lean": 15 + 2 * math.cos(4 * math.pi * (u - .15)), "head": 3}
    p["leg_n"], p["leg_f"] = leg_to(p, *foot(u)), leg_to(p, *foot(u + .5))
    p["arm_n"], p["arm_f"] = (0 - 50 * wave, 88 - 14 * wave), (0 + 50 * wave, 88 + 14 * wave)     # the arm goes against its leg
    return p


def idle(u):
    """Breathing: chest and arms, not the feet. In quickly, out slowly."""
    b = math.sin(math.pi * min(u / .42, 1) / 2) if u < .42 else math.cos(math.pi * (u - .42) / .58 / 2) ** 2
    p = {"hip": (0, .489 + .007 * b), "lean": 5 - 3 * b, "head": 1 + 2 * b}
    p["leg_n"], p["leg_f"] = leg_to(p, .035, 0, 0), leg_to(p, .165, 0, 0)
    p["arm_n"], p["arm_f"] = (-4 + 3 * b, 30 - 5 * b), (9 + 2 * b, 34 - 4 * b)
    return p


def pose(x, y, lean, head, near, far, arm_n, arm_f, scale=None):
    """near, far: ball of the foot x, y, angle."""
    p = {"hip": (x, y), "lean": lean, "head": head}
    p["leg_n"], p["leg_f"] = leg_to(p, *near), leg_to(p, *far)
    p["arm_n"], p["arm_f"] = arm_n, arm_f
    if scale:
        p["scale"] = scale
    return p


# Single pictures. scale: wide, tall; the two multiplied stay 1, so he does not grow.
BRAKE = pose(0, .395, -17, 6, (.12, 0, 0), (.36, 0, 0), (50, 40), (75, 35))
SWAP = pose(0, .375, 10, 8, (-.16, 0, 30), (.17, 0, 0), (-25, 60), (35, 70))
PUSH = pose(0, .415, 24, 4, (-.30, 0, 45), (.20, .09, 10), (48, 80), (-50, 75))
CROUCH = pose(0, .315, 30, -4, (-.03, 0, 14), (.15, 0, 8), (-34, 26), (-24, 30), (1.07, .935))
TAKEOFF = pose(0, .515, 6, 10, (-.12, 0, 66), (.17, .19, 20), (150, 18), (40, 44), (.93, 1.075))
RISE = pose(0, .47, 8, 8, (-.19, -.01, 66), (.22, .21, 14), (152, 18), (-58, 30), (.95, 1.053))
APEX = pose(0, .47, 12, 2, (-.10, .13, 52), (.24, .23, 8), (74, 44), (102, 34))
FALL = pose(0, .47, 2, -10, (-.10, .035, 26), (.20, .045, -8), (194, 26), (108, 36), (.96, 1.042))
TOUCH = pose(0, .450, 10, -4, (.01, 0, 0), (.17, 0, 0), (112, 40), (92, 44))
LAND = pose(0, .275, 34, -10, (-.06, 0, 16), (.20, 0, 0), (28, 44), (48, 40), (1.12, .893))
UP = pose(0, .425, 15, 0, (0, 0, 4), (.17, 0, 0), (6, 44), (20, 44))
DIVE = pose(0, .350, 62, 34, (-.36, 0, 58), (-.12, 0, 34), (84, 16), (70, 22))
OUT = pose(0, .320, 36, 4, (-.10, 0, 30), (.20, 0, 0), (32, 60), (50, 50))


def ball(turn, middle=.235):
    """Rolled up, turned forward by so many degrees, its middle at this height."""
    p = {"hip": (0, 0), "lean": 48, "head": 112, "arm_n": (30, 58), "arm_f": (22, 58), "leg_n": (108, 142, 30), "leg_f": (96, 140, 30), "spin": turn}
    p["hip"] = (0, middle - way(180 - 48, .10)[1])
    low = min(q[1] for k, q in joints(p).items() if k[:4] in ("ball", "heel", "hand", "knee")) - .02
    p["hip"] = (0, p["hip"][1] - min(low, 0))            # no foot or hand in the ground
    return p


def roll(u):
    """In with the shoulder, once round, out onto the feet."""
    if u < .16:
        return mix(DIVE, ball(0), (u / .16) ** 2)
    if u < .80:
        return ball(360 * (u - .16) / .64 * .96)
    p = mix(dict(ball(345), spin=-15), OUT, 1 - (1 - (u - .80) / .20) ** 2)
    return p


def mix(a, b, u):
    """Blend by angles, so arms and legs keep their length. A foot that would sink into the ground lifts the body."""
    out = {}
    for k in ("hip", "arm_n", "arm_f", "leg_n", "leg_f"):
        out[k] = tuple(p + (q - p) * u for p, q in zip(a[k], b[k]))
    for k, none in (("lean", 0), ("head", 0), ("spin", 0)):
        out[k] = a.get(k, none) + (b.get(k, none) - a.get(k, none)) * u
    p, q = a.get("scale", (1, 1)), b.get("scale", (1, 1))
    wide = p[0] * (q[0] / p[0]) ** u
    out["scale"] = (wide, 1 / wide)
    j = joints(out)
    low = min(j[k][1] for k in ("ball_n", "ball_f", "heel_n", "heel_f"))
    if low < 0 and min(a["hip"][1], b["hip"][1]) < .6:
        out["hip"] = (out["hip"][0], out["hip"][1] - low)
    return out


# The set to draw first: name -> pictures as (pose, steps of 1/60 s). Steps 0: the picture follows the distance or stays while it lasts.
SET = {
    "idle": [(idle(u), n) for u, n in ((0, 14), (.21, 10), (.42, 14), (.71, 16))],
    "run": [(run(i / 8), 0) for i in range(8)],
    "turn": [(BRAKE, 4), (SWAP, 3), (PUSH, 3)],
    "jump": [(CROUCH, 2), (TAKEOFF, 3), (RISE, 0), (APEX, 8), (FALL, 0)],
    "land": [(TOUCH, 1), (LAND, 4), (UP, 5)],
    "roll": [(roll(u), 3) for u in (0, .16, .27, .39, .51, .63, .75, .94)]}
