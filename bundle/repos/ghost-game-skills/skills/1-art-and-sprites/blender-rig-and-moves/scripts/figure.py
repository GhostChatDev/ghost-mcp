"""The body and the bones for rig_moves.py: a young ranger, 1.5 m, with a sword. Metres, Z up, looks along -Y, left hand on +X.
Bones carry the names of Godot's humanoid profile, so moves can be shared with other people later."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

def chain_bones(name, parent, points):
    """Scarf1 hangs on the body, Scarf2 on Scarf1 and so on: one bone between every two points."""
    return {f"{name}{i + 1}": (points[i], points[i + 1], f"{name}{i}" if i else parent) for i in range(len(points) - 1)}


# name: (head, tail, parent). Left side only for arms and legs: the right side is made from it.
HALF = {
    "Root": ((0, 0, 0), (0, 0, 0.1), None), "Hips": ((0, 0, 0.6), (0, 0, 0.7), "Root"), "Spine": ((0, 0, 0.7), (0, 0, 0.82), "Hips"),
    "Chest": ((0, 0, 0.82), (0, 0, 1.0), "Spine"), "Head": ((0, 0, 1.04), (0, 0, 1.3), "Chest"),
    **chain_bones("Scarf", "Chest", [(0, 0.11, 1.0), (0, 0.16, 0.92), (0, 0.2, 0.84), (0, 0.23, 0.74), (0, 0.25, 0.64)]),
    "LeftUpperArm": ((0.17, 0, 0.95), (0.27, 0, 0.78), "Chest"), "LeftLowerArm": ((0.27, 0, 0.78), (0.34, -0.02, 0.62), "LeftUpperArm"),
    "LeftHand": ((0.34, -0.02, 0.62), (0.37, -0.03, 0.54), "LeftLowerArm"),
    "LeftUpperLeg": ((0.1, 0, 0.6), (0.1, 0, 0.34), "Hips"), "LeftLowerLeg": ((0.1, 0, 0.34), (0.1, 0, 0.09), "LeftUpperLeg"),
    "LeftFoot": ((0.1, 0, 0.09), (0.1, -0.13, 0.03), "LeftLowerLeg"),
}
BONES = dict(HALF)
for n, (a, b, p) in HALF.items():
    if n.startswith("Left"): BONES[n.replace("Left", "Right")] = ((-a[0],) + a[1:], (-b[0],) + b[1:], p.replace("Left", "Right"))
BONES["Weapon"] = ((-0.365, -0.03, 0.56), (-0.365, -0.23, 0.56), "RightHand")

COLOURS = {"skin": ("#e0a27c", "#ffd9b0"), "hair": ("#8c3a24", "#e8783a"), "coat": ("#1f5a63", "#43a89a"), "trousers": ("#463a5c", "#6d5c8a"), "leather": ("#5a3626", "#96603c"),
           "scarf": ("#d99a2b", "#ffdc6e"), "dark": ("#1e1a33", "#2c2748"), "white": ("#f4f6ff", "#ffffff"), "blade": ("#8fa6c8", "#f2f9ff"), "gold": ("#c98a28", "#ffe08a")}
pile = []                                                 # every part waits here: (bmesh, colour, weights of a point)


def only(bone): return lambda p: {bone: 1.0}


def along(*chain):
    """Weights for a limb: chain = bone, joint, half width of the bend, next bone, joint, ... Softly from one bone to the next."""
    def weights(p):
        w, left = {}, 1.0
        for i in range(0, len(chain) - 1, 3):
            joint = Vector(BONES[chain[i + 3]][0]); way = (Vector(BONES[chain[i + 3]][1]) - Vector(BONES[chain[i]][0])).normalized()
            t = min(1, max(0, (p - joint).dot(way) / (2 * chain[i + 2]) + 0.5)); t = t * t * (3 - 2 * t)
            w[chain[i]] = left * (1 - t); left *= t
        w[chain[-1]] = left; return w
    return weights


def hanging(parent, name, count, soft=0.03):
    """Weights for a chain: `along`, but every bend looks along its own link. With short links the way from the parent's start points wrong, and the root stays glued on."""
    def weights(p):
        w, left, before = {}, 1.0, parent
        for n in (f"{name}{i + 1}" for i in range(count)):
            head, tail = (Vector(v) for v in BONES[n][:2])
            t = min(1, max(0, (p - head).dot((tail - head).normalized()) / (2 * soft) + 0.5)); t = t * t * (3 - 2 * t)
            w[before] = left * (1 - t); left *= t; before = n
        w[before] = left; return w
    return weights


def coat(p):
    """The body of the coat bends with the back; its hem goes along with the legs, or the trousers come through it at every step."""
    w = along("Hips", 0, 0.05, "Spine", 0, 0.05, "Chest")(p); t = min(1, max(0, (0.6 - p.z) / 0.1)) * 0.5
    if t:
        side = min(1, max(0, p.x / 0.16 + 0.5)); w = {n: v * (1 - t) for n, v in w.items()}
        w["LeftUpperLeg"], w["RightUpperLeg"] = t * side, t * (1 - side)
    return w


def tube(colour, weights, rings, sides=12, steps=3):
    """Rings [x, y, z, half width, half depth]; a soft line runs through them."""
    give, at = np.array([r if len(r) == 5 else r + [r[3]] for r in rings], float), []
    for i in range(len(give) - 1):
        a, b, c, d = give[max(i - 1, 0)], give[i], give[i + 1], give[min(i + 2, len(give) - 1)]
        for t in np.arange(steps) / steps: at.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    at = np.array(at + [give[-1]]); bm, rows = bmesh.new(), []
    for r, w in zip(at, np.gradient(at[:, :3], axis=0)):
        w = Vector(w).normalized(); side = Vector((1, 0, 0)); side = (side - w * w.dot(side)).normalized(); up = w.cross(side)
        rows.append([bm.verts.new(Vector(r[:3]) + side * max(r[3], 0.002) * math.cos(k) + up * max(r[4], 0.002) * math.sin(k)) for k in [2 * math.pi * (j + 0.5) / sides for j in range(sides)]])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides): bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); pile.append((bm, colour, weights))


def ball(colour, weights, at, size, turn=(0, 0, 0), sides=14, rows=9):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=sides, v_segments=rows, radius=1)
    m = Matrix.Translation(at)
    for axis, a in zip("ZYX", turn[::-1]): m = m @ Matrix.Rotation(math.radians(a), 4, axis)
    bm.transform(m @ Matrix.Diagonal((*size, 1))); pile.append((bm, colour, weights))


def body():
    tube("coat", coat, [[0, 0, 0.455, 0.222, 0.172], [0, 0, 0.49, 0.22, 0.172], [0, 0, 0.58, 0.196, 0.155], [0, 0, 0.66, 0.15, 0.115], [0, -0.005, 0.84, 0.17, 0.125], [0, 0, 0.96, 0.15, 0.11], [0, 0, 1.04, 0.07, 0.065]], 16)
    tube("leather", only("Hips"), [[0, 0, 0.635, 0.165, 0.128], [0, 0, 0.642, 0.172, 0.136], [0, 0, 0.685, 0.166, 0.131], [0, 0, 0.692, 0.15, 0.12]], 16, 1)
    ball("gold", only("Hips"), (0, -0.136, 0.664), (0.032, 0.014, 0.028), sides=8, rows=6)
    ring = [[0.115 * math.cos(a), 0.1 * math.sin(a), 1.02 + 0.012 * math.sin(a), 0.045, 0.045] for a in [k * math.pi / 5 for k in range(11)]]
    for i in range(10): ball("scarf", only("Chest"), Vector(ring[i][:3]), (0.062, 0.05, 0.046), (0, 0, math.degrees(i * math.pi / 5) + 90), 8, 6)
    tube("scarf", hanging("Chest", "Scarf", 4), [[0, 0.09, 1.02, 0.045, 0.03], [0.01, 0.16, 0.94, 0.055, 0.018], [0, 0.21, 0.82, 0.07, 0.016], [0, 0.24, 0.7, 0.08, 0.016], [0, 0.25, 0.62, 0.085, 0.012]], 8)
    head = only("Head")
    ball("skin", head, (0, -0.01, 1.235), (0.195, 0.185, 0.185), sides=18, rows=12)
    ball("hair", head, (0, 0.035, 1.285), (0.212, 0.195, 0.19), (12, 0, 0), 16, 10)
    for x, y, z, tip in ((-0.13, -0.14, 1.36, (-0.17, -0.2, 1.255)), (-0.05, -0.16, 1.385, (-0.085, -0.225, 1.275)), (0.05, -0.16, 1.39, (0.02, -0.232, 1.29)), (0.13, -0.13, 1.37, (0.145, -0.205, 1.27)),
                         (0.12, 0.12, 1.4, (0.2, 0.24, 1.46)), (0.0, 0.12, 1.43, (0.02, 0.28, 1.5)), (-0.12, 0.13, 1.38, (-0.19, 0.27, 1.42)), (0.06, 0.18, 1.24, (0.1, 0.3, 1.2)), (-0.07, 0.18, 1.22, (-0.12, 0.29, 1.17))):
        mid = (Vector((x, y, z)) + Vector(tip)) / 2 + Vector((0, -0.012, 0.012)); tube("hair", head, [[x, y, z, 0.075], [*mid, 0.05], [*tip, 0.004]], 7, 2)
    ball("dark", head, (0, -0.187, 1.158), (0.032, 0.01, 0.011), sides=8, rows=5)
    for s in (-1, 1):
        ball("dark", head, (0.075 * s, -0.185, 1.225), (0.026, 0.014, 0.042), (0, 0, 20 * s), 10, 8); ball("white", head, (0.075 * s - 0.006, -0.199, 1.242), (0.009, 0.005, 0.012), sides=6, rows=5)
        ball("hair", head, (0.078 * s, -0.182, 1.292), (0.038, 0.012, 0.009), (0, 8 * s, 20 * s), 8, 5); ball("skin", head, (0.19 * s, 0.0, 1.22), (0.028, 0.03, 0.045), sides=8, rows=6)
        side = "Left" if s > 0 else "Right"; up, low, hand, thigh, shin, foot = (side + n for n in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot"))
        tube("coat", along("Chest", 0, 0.05, up, 0, 0.05, low), [[0.11 * s, 0, 0.97, 0.05], [0.18 * s, 0, 0.93, 0.066], [0.27 * s, 0, 0.78, 0.06], [0.315 * s, -0.012, 0.68, 0.068], [0.318 * s, -0.013, 0.672, 0.03]], 10)
        tube("leather", only(low), [[0.305 * s, -0.01, 0.7, 0.045], [0.335 * s, -0.02, 0.63, 0.048], [0.345 * s, -0.022, 0.61, 0.04]], 10, 2); ball("skin", only(hand), (0.358 * s, -0.028, 0.565), (0.052, 0.056, 0.058), sides=10, rows=8)
        tube("trousers", along("Hips", 0, 0.05, thigh, 0, 0.05, shin), [[0.075 * s, 0, 0.62, 0.05], [0.09 * s, 0, 0.56, 0.072], [0.1 * s, 0, 0.47, 0.084], [0.1 * s, 0, 0.34, 0.072], [0.1 * s, 0, 0.2, 0.06]], 12)
        tube("leather", along(shin, 0, 0.035, foot), [[0.1 * s, 0, 0.27, 0.08], [0.1 * s, 0, 0.24, 0.084], [0.1 * s, 0.005, 0.14, 0.068], [0.1 * s, 0.01, 0.06, 0.07], [0.1 * s, 0.01, 0.0, 0.066]], 12, 2)
        tube("leather", only(foot), [[0.1 * s, 0.075, 0.03, 0.03, 0.03], [0.1 * s, 0.03, 0.04, 0.066, 0.04], [0.1 * s, -0.08, 0.043, 0.074, 0.043], [0.1 * s, -0.15, 0.036, 0.05, 0.034], [0.1 * s, -0.17, 0.034, 0.02, 0.016]], 12, 2)
    x, z, w = -0.365, 0.56, only("Weapon")
    tube("leather", w, [[x, 0.09, z, 0.018], [x, -0.07, z, 0.018]], 8, 1); ball("gold", w, (x, 0.1, z), (0.028, 0.028, 0.028), sides=8, rows=6)
    tube("gold", w, [[x, -0.075, z - 0.1, 0.014, 0.02], [x, -0.085, z, 0.024, 0.028], [x, -0.075, z + 0.1, 0.014, 0.02]], 8, 2)
    tube("blade", w, [[x, -0.08, z, 0.012, 0.042], [x, -0.6, z, 0.012, 0.05], [x, -0.72, z, 0.009, 0.036], [x, -0.79, z, 0.002, 0.004]], 4, 1)


def build():
    """One mesh, one material with one small colour picture, one skeleton."""
    pile.clear(); body(); names = list(COLOURS)
    pic = np.ones((64, 8 * len(names), 4), np.float32)
    for i, two in enumerate(COLOURS.values()):
        low, high = (np.array([int(c[k:k + 2], 16) for k in (1, 3, 5)]) / 255 for c in two)
        pic[:, i * 8:i * 8 + 8, :3] = (low + (high - low) * np.linspace(0, 1, 64)[:, None])[:, None]
    img = bpy.data.images.new("ranger_colours", 8 * len(names), 64); img.pixels.foreach_set(pic.ravel()); img.pack()
    mat = bpy.data.materials.new("ranger_skin")
    if not mat.node_tree: mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = img; b = mat.node_tree.nodes["Principled BSDF"]
    mat.node_tree.links.new(tex.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    frame = bpy.data.armatures.new("Skeleton"); rig = bpy.data.objects.new("Ranger", frame); bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    for n, (head, tail, parent) in BONES.items():
        e = frame.edit_bones.new(n); e.head, e.tail = head, tail
        if parent: e.parent = frame.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    dots, faces, uvs, pull = [], [], [], []
    for bm, colour, weights in pile:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update(); z = [v.co.z for v in bm.verts]; low, tall, base = min(z), max(max(z) - min(z), 1e-6), len(dots)
        dots += [v.co.copy() for v in bm.verts]; pull += [weights(v.co) for v in bm.verts]
        for f in bm.faces: faces.append([base + v.index for v in f.verts]); uvs += [((names.index(colour) + 0.5) / len(names), 0.03 + 0.94 * (v.co.z - low) / tall) for v in f.verts]
    mesh = bpy.data.meshes.new("Body"); mesh.from_pydata(dots, [], faces); mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.array(uvs, np.float32).ravel())
    mesh.shade_smooth(); mesh.set_sharp_from_angle(angle=math.radians(60)); mesh.materials.append(mat)
    o = bpy.data.objects.new("Body", mesh); bpy.context.scene.collection.objects.link(o); o.parent = rig; o.modifiers.new("bones", "ARMATURE").object = rig
    groups = {n: o.vertex_groups.new(name=n) for n in BONES if n != "Root"}
    for i, w in enumerate(pull):
        for n, v in w.items():
            if v > 0.001: groups[n].add([i], v, "REPLACE")
    return rig
