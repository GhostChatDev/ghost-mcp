#!/usr/bin/env python3
"""A figure with bones and three moves (idle, walk, attack) in one .glb, made without hands.
  python3.13 rig_moves.py demo OUT_FOLDER       ranger.glb, moves.png (8 pictures of every move), walk.gif, attack.gif, then the checks
The body is in figure.py, the moves are the three functions idle, walk and attack below: change numbers, run again, look.
Frames are game frames: 60 in a second. Needs bpy 5.3.1 in $BLENDER_PATH or ~/.local/share/remi-tools/blender-5.3.1 (see SKILL.md)."""
import contextlib, json, math, os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.expanduser(os.environ.get("BLENDER_PATH", "~/.local/share/remi-tools/blender-5.3.1")))
try:
    import bpy
except ImportError:
    sys.exit("Blender is not here as a Python module, or this is not python3.13. SKILL.md says how to get it.")
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw
from figure import BONES, build

FPS = 60
STEP, STANCE = 0.42, 0.6                                  # metres one foot travels on the ground; the part of a cycle it stands there
STRIDE = STEP / STANCE                                    # metres the body goes in one cycle: the game needs this number
LENGTH = {"idle-loop": 144, "walk-loop": 36, "attack": 38}
HIT = (13, 17)                                            # frames of the attack in which the blade cuts
HEEL, BALL = Vector((0, 0.075, -0.09)), Vector((0, -0.11, -0.09))   # two spots of the sole, seen from the ankle


@contextlib.contextmanager
def quiet():
    sys.stdout.flush(); old = os.dup(1); no = os.open(os.devnull, os.O_WRONLY); os.dup2(no, 1)
    try: yield
    finally: sys.stdout.flush(); os.dup2(old, 1); os.close(old); os.close(no)


# --- posing: angles in degrees in the axes of the model, the same for every bone -------------------------------------------------------
def turned(swing=0, lean=0, twist=0):
    """swing: what hangs goes forward, what stands goes back. lean: what stands tips to its left. twist: the front turns to its left."""
    return Matrix.Rotation(math.radians(twist), 3, "Z") @ Matrix.Rotation(math.radians(lean), 3, "Y") @ Matrix.Rotation(math.radians(-swing), 3, "X")


def pose(rig, frame, hips, angles, feet):
    """hips: (to its left, forward, up) in metres. feet: side -> (ankle to its left, forward, up, toes up in degrees, toes out)."""
    whole = {"Root": Matrix.Identity(3), "Hips": turned(*angles.get("Hips", ()))}                       # how far each bone is turned in the room
    middle = Vector(BONES["Hips"][0]) + Vector((hips[0], -hips[1], hips[2])); turns = {"Hips": whole["Hips"]}
    for side, (x, ahead, up, toes, out) in feet.items():
        thigh, shin, foot = side + "UpperLeg", side + "LowerLeg", side + "Foot"; s = 1 if side == "Left" else -1
        joint = middle + whole["Hips"] @ (Vector(BONES[thigh][0]) - Vector(BONES["Hips"][0])); ankle = Vector((x * s, -ahead, up))
        a, b = (Vector(BONES[n][1]) - Vector(BONES[n][0]) for n in (thigh, shin)); a, b = a.length, b.length
        way = ankle - joint; far = min(way.length, (a + b) * 0.998); way.normalize()                       # two bones and a target: the law of cosines
        bend = math.acos(max(-1, min(1, (a * a + far * far - b * b) / (2 * a * far))))
        down = Matrix.Rotation(-bend, 3, Vector((1, 0, 0))) @ way; knee = joint + down * a
        whole[thigh] = Vector((0, 0, -1)).rotation_difference(down).to_matrix(); whole[shin] = Vector((0, 0, -1)).rotation_difference((joint + way * far - knee).normalized()).to_matrix()
        whole[foot] = turned(toes, 0, out * s)
        turns[thigh], turns[shin], turns[foot] = whole["Hips"].inverted() @ whole[thigh], whole[thigh].inverted() @ whole[shin], whole[shin].inverted() @ whole[foot]
    for n, a in angles.items():
        if n != "Hips": turns[n] = turned(*a)
    for n, bone in rig.pose.bones.items():
        if n == "Root": continue
        rest = bone.bone.matrix_local.to_3x3(); q = (rest.inverted() @ turns.get(n, Matrix.Identity(3)) @ rest).to_quaternion()
        if frame > 0: q.make_compatible(bone.rotation_quaternion)
        bone.rotation_quaternion = q; bone.keyframe_insert("rotation_quaternion", frame=frame)
        if n == "Hips": bone.location = rest.inverted() @ (middle - Vector(BONES["Hips"][0])); bone.keyframe_insert("location", frame=frame)


def wave(t, late=0.0): return math.cos(2 * math.pi * (t - late))


def chain(name, count, t, hang, sway, first=0.2, late=0.08, rounds=1):
    """hang: degrees the whole chain is blown back (minus) or forward; sway: degrees its end swings. rounds: whole swings in a cycle."""
    share = [0.6] + [0.4 / (count - 1)] * (count - 1)                        # the first link lifts it, the others only bend it
    grow = [2 * (i + 1) / (count * (count + 1)) for i in range(count)]       # little at the body, much at the end
    return {f"{name}{i + 1}": (hang * share[i] + sway * grow[i] * wave(rounds * t, first + late * i), 0, 0) for i in range(count)}


def sword_arm(upper, lower, blade, lean=0):
    """The hand turns so that the blade points where you say: 0 ahead, 90 up, -30 a little down, whatever the arm does."""
    return {"RightUpperArm": (upper, lean, 0), "RightLowerArm": (lower, 0, 0), "RightHand": (blade - upper - lower, 0, 0)}


def idle(f):
    """Breathing: down in 1.2 s, up in 1.2 s. Chest first, then arms, then head and scarf, each a little later. The feet do not move at all."""
    t = f / LENGTH["idle-loop"]; b = wave(t)
    return (0.012 * wave(t, 0.1), 0, -0.035 + 0.009 * b), {
        "Hips": (0, 0, -14), "Spine": (-3 + 1.2 * b, 0, 4), "Chest": (-2 + 2.0 * wave(t, 0.04), 0, 4), "Head": (4 - 2.0 * wave(t, 0.12), 0, 8 + 2 * wave(t, 0.2)),
        "LeftUpperArm": (-6 + 2 * wave(t, 0.1), -4 + 2.5 * wave(t, 0.06), 0), "LeftLowerArm": (32 + 4 * wave(t, 0.12), 0, 0), **sword_arm(4 + 2 * wave(t, 0.1), 38 + 5 * wave(t, 0.14), -14 + 3 * wave(t, 0.18), 4 - 2.5 * wave(t, 0.06)),
        **chain("Scarf", 4, t, 0, 10),
    }, {"Left": (0.12, 0.09, 0.09, 0, 14), "Right": (0.125, -0.09, 0.09, 0, 28)}


def foot_of_walk(p):
    """One foot over one cycle. On the ground it goes back at one speed: heel first, flat, then over the ball. In the air it swings to the front."""
    def standing(p):
        toes = 24 * max(0, 1 - p / 0.1) - 46 * max(0, (p - 0.36) / (STANCE - 0.36)) ** 1.6
        spot = HEEL if toes > 0 else BALL; flat = Vector((0, -(STEP / 2 - STEP * p / STANCE), 0.09))
        return flat + spot - turned(toes) @ spot, toes                                                  # it rolls over one spot, and that spot stays on the ground
    if p < STANCE: at, toes = standing(p); return -at.y, at.z, toes
    q = (p - STANCE) / (1 - STANCE); (a, down), (b, up) = standing(STANCE), standing(0)
    speed = -STEP / STANCE * (1 - STANCE); h = (2 * q ** 3 - 3 * q * q + 1, q ** 3 - 2 * q * q + q, -2 * q ** 3 + 3 * q * q, q ** 3 - q * q)
    soft = q * q * (3 - 2 * q)
    return h[0] * -a.y + h[1] * speed + h[2] * -b.y + h[3] * speed, a.z + (b.z - a.z) * soft + 0.055 * math.sin(math.pi * q) ** 1.3, down + (up - down) * soft


def walk(f):
    t = f / LENGTH["walk-loop"]; go = wave(t); feet = {}                                                  # go = 1: left foot in front, right arm in front
    for side, late in (("Left", 0), ("Right", 0.5)): ahead, up, toes = foot_of_walk((t + late) % 1); feet[side] = (0.085, ahead, up, toes, 4)
    return (0.022 * wave(t, 0.3), 0, -0.042 - 0.02 * wave(2 * t, 0.1)), {
        "Hips": (0, -3 * wave(t, 0.3), -8 * go), "Spine": (-5, 2 * wave(t, 0.3), 8 * go), "Chest": (-3, 1.5 * wave(t, 0.3), 11 * go), "Head": (6 + 2 * wave(2 * t, 0.2), 0, -10 * go),
        "LeftUpperArm": (-34 * go, 0, 0), "LeftLowerArm": (34 - 14 * wave(t, 0.06), 0, 0), **sword_arm(22 * go - 4, 34 + 10 * wave(t, 0.06), -14 + 7 * wave(t, 0.12), 3),
        **chain("Scarf", 4, t, -40, 26, 0.35, 0.12, rounds=2),
    }, feet


# The attack is five poses. Frame, way to get there ("out": starts fast and lands softly, "in": starts softly, "line"), hips, angles, feet.
STAND = idle(0)
KEYS = [
    (0, "line", *STAND),
    (10, "out", (-0.03, -0.06, -0.07), {"Hips": (0, 0, -24), "Spine": (4, -4, -6), "Chest": (8, -5, -10), "Head": (-6, 5, 32), **sword_arm(148, 48, 152, -14),
        "LeftUpperArm": (58, 6, -10), "LeftLowerArm": (30, 0, 0), "Scarf1": (14, 0, 0), "Scarf2": (6, 0, 0), "Scarf3": (6, 0, 0), "Scarf4": (6, 0, 0)}, {"Left": (0.11, 0.16, 0.17, 12, 6), "Right": (0.125, -0.09, 0.09, 0, 28)}),
    (13, "in", (0.0, 0.10, -0.10), {"Hips": (0, 0, -6), "Spine": (-6, 0, 0), "Chest": (-6, 0, 2), "Head": (4, 0, 6), **sword_arm(118, 24, 88, -4),
        "LeftUpperArm": (0, 12, 0), "LeftLowerArm": (40, 0, 0), "Scarf1": (-30, 0, 0), "Scarf2": (-3, 0, 0), "Scarf3": (-3, 0, 0), "Scarf4": (-3, 0, 0)}, {"Left": (0.11, 0.33, 0.09, 0, 6), "Right": (0.125, -0.09, 0.09, 0, 28)}),
    (17, "line", (0.02, 0.17, -0.135), {"Hips": (0, 0, 20), "Spine": (-14, 4, 12), "Chest": (-12, 5, 20), "Head": (18, -4, -40), **sword_arm(48, 6, -10, 24),
        "LeftUpperArm": (-46, 14, 0), "LeftLowerArm": (30, 0, 0), "Scarf1": (-46, 0, 0), "Scarf2": (-11, 0, 0), "Scarf3": (-11, 0, 0), "Scarf4": (-11, 0, 0)}, {"Left": (0.11, 0.33, 0.09, 0, 6), "Right": (0.125, -0.07, 0.125, -34, 28)}),
    (23, "out", (0.02, 0.18, -0.145), {"Hips": (0, 0, 25), "Spine": (-15, 4, 14), "Chest": (-13, 5, 23), "Head": (20, -4, -48), **sword_arm(36, 10, -17, 30),
        "LeftUpperArm": (-52, 14, 0), "LeftLowerArm": (32, 0, 0), "Scarf1": (-8, 0, 0), "Scarf2": (5, 0, 0), "Scarf3": (5, 0, 0), "Scarf4": (5, 0, 0)}, {"Left": (0.11, 0.33, 0.09, 0, 6), "Right": (0.125, -0.07, 0.125, -34, 28)}),
    (31, "both", (0.0, 0.05, -0.06), {"Hips": (0, 0, 0), "Spine": (-6, 0, 6), "Chest": (-5, 0, 8), "Head": (8, 0, -12), **sword_arm(14, 34, -18, 12),
        "LeftUpperArm": (-18, 2, 0), "LeftLowerArm": (34, 0, 0), "Scarf1": (10, 0, 0), "Scarf2": (3, 0, 0), "Scarf3": (3, 0, 0), "Scarf4": (3, 0, 0)}, {"Left": (0.12, 0.19, 0.14, 8, 10), "Right": (0.125, -0.09, 0.09, 0, 28)}),
    (38, "out", *STAND),
]
EASE = {"line": lambda t: t, "in": lambda t: t ** 1.7, "out": lambda t: 1 - (1 - t) ** 2.4, "both": lambda t: t * t * (3 - 2 * t)}


def attack(f):
    b = next(i for i, k in enumerate(KEYS) if k[0] >= f and i); one, two = KEYS[b - 1], KEYS[b]; t = EASE[two[1]]((f - one[0]) / (two[0] - one[0]))
    mix = lambda p, q: tuple(x + (y - x) * t for x, y in zip(p, q))
    return mix(one[2], two[2]), {n: mix(one[3].get(n, (0, 0, 0)), two[3].get(n, (0, 0, 0))) for n in {**one[3], **two[3]}}, {s: mix(one[4][s], two[4][s]) for s in one[4]}


def make_moves(rig):
    for b in rig.pose.bones: b.rotation_mode = "QUATERNION"
    data = rig.animation_data_create()
    for name, how in (("idle-loop", idle), ("walk-loop", walk), ("attack", attack)):
        data.action = bpy.data.actions.new(name); data.action.use_fake_user = True
        for f in range(LENGTH[name] + 1): pose(rig, f, *how(f))
        track = data.nla_tracks.new(); track.name = name; track.strips.new(name, 0, data.action); track.mute = True; data.action = None    # the export takes every track
    return rig


# --- looking and checking: a second file, picture.py, so that this one stays about moves ---------------------------------------------------
if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    import picture
    out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True); glb = os.path.join(out, "ranger.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS
    make_moves(build())
    with quiet(): bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True, export_def_bones=False)
    fine = picture.check(glb, LENGTH, FPS, set(BONES), STRIDE)
    with quiet(): picture.film(glb, out, LENGTH, HIT, STRIDE)
    print(f"     for the game: walk goes {STRIDE:.2f} m per cycle of {LENGTH['walk-loop'] / FPS:.2f} s, so {STRIDE * FPS / LENGTH['walk-loop']:.2f} m/s; the attack hits in frames {HIT[0]} to {HIT[1]} of {LENGTH['attack']}")
    sys.exit(0 if fine else 1)
