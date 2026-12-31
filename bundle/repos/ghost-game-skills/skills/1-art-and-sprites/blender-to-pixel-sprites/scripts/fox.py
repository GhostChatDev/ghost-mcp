"""The body for the demo of pixel_sprites.py: a fox runner made of balls and tubes. stand(t) builds it anew at the place t (0 to 1) of its run.
No bones: for one move it is enough to say where hands, feet, back and tail are. f = forward, z = up, x = to its left, in metres."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector

STRIDE = 1.44                                             # metres in one cycle of two steps
COLOURS = {"fur": "#f08a2c", "white": "#fff3dc", "coat": "#2f74c4", "coat far": "#24528f", "boot": "#7c4630", "boot far": "#573349", "legs": "#4a4a78", "legs far": "#38365c",
           "dark": "#231a33", "scarf": "#e8455a", "fur far": "#c0622a", "gold": "#ffd45e", "bag": "#a86a3a"}
# One foot: place in the cycle -> forward, up, toes up (degrees). On the ground (first three) it goes back 0.18 m each time, as fast as the floor.
FOOT = [(0.22, 0.08, 14), (0.04, 0.07, 0), (-0.14, 0.085, -14), (-0.30, 0.17, -58), (-0.34, 0.36, -88), (-0.12, 0.37, -58), (0.16, 0.31, -14), (0.29, 0.18, 14)]
mats = {}


def key(rows, t):
    """A soft closed line through the rows, t from 0 to 1."""
    n = len(rows); i = int(t * n) % n; s = t * n - int(t * n); a, b, c, d = (np.array(rows[(i + k) % n], float) for k in (-1, 0, 1, 2))
    return 0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3)


def P(x, f, z): return Vector((x, -f, z))


def put(bm, colour):
    m = bpy.data.meshes.new("part"); bm.to_mesh(m); bm.free(); m.shade_smooth(); m.materials.append(mats[colour])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("part", m))


def ball(colour, at, size, tip=0.0):
    """size: half width (x), half length (f), half height. tip: turned so many degrees with the front upwards."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1); c, s = math.cos(math.radians(tip)), math.sin(math.radians(tip))
    for v in bm.verts: x, y, z = v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]; v.co = Vector(at) + Vector((x, y * c + z * s, z * c - y * s))
    put(bm, colour)


def tube(colour, dots, sides=12):
    """dots: (place, half thickness[, half width along x]). Round ends."""
    at = [np.array([*d[0], d[1], d[2] if len(d) > 2 else d[1]]) for d in dots]; line = []
    for i in range(len(at) - 1):
        a, b, c, d = at[max(i - 1, 0)], at[i], at[i + 1], at[min(i + 2, len(at) - 1)]
        for s in (0, 0.2, 0.4, 0.6, 0.8): line.append(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3))
    line.append(at[-1]); ways = np.gradient(np.array(line)[:, :3], axis=0); bm, rows = bmesh.new(), []
    ends = [(line[0], ways[0], -k, math.sqrt(1 - k * k)) for k in (0.97, 0.75, 0.4)], [(line[-1], ways[-1], k, math.sqrt(1 - k * k)) for k in (0.4, 0.75, 0.97)]
    for p, w, out, wide in ends[0] + [(p, w, 0, 1) for p, w in zip(line, ways)] + ends[1]:
        w = Vector(w).normalized(); side = Vector((1, 0, 0)); side = (side - w * w.dot(side)).normalized(); up = w.cross(side); mid = Vector(p[:3]) + w * out * p[3]
        rows.append([bm.verts.new(mid + side * p[4] * wide * math.cos(a) + up * p[3] * wide * math.sin(a)) for a in [2 * math.pi * k / sides for k in range(sides)]])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides): bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); put(bm, colour)


def bend(a, b, one, two, forward):
    """The knee or elbow between a and b: two bones of given length."""
    way = b - a; far = min(way.length, (one + two) * 0.995); way.normalize(); c = (one * one + far * far - two * two) / (2 * far)
    side = Vector((1, 0, 0)).cross(way) * (-1 if forward else 1); return a + way * c + side * math.sqrt(max(0, one * one - c * c)), a + way * far


def stand(t):
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]: bpy.data.meshes.remove(o.data)
    if not mats:
        for n, c in COLOURS.items():
            rgb = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]; m = bpy.data.materials.new(n); mats[n] = m
            if not m.node_tree: m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb] + [1]
    wave = lambda late=0.0, fast=2: math.cos(2 * math.pi * fast * (t - late))                          # fast 2: once per step
    up = -0.04 * wave(0.15); hips = P(0, 0, 0.5 + up); lean = math.radians(17 + 3 * wave(0.2)); back = P(0, math.sin(lean), math.cos(lean)); chest = hips + back * 0.33
    for s, far in ((1, " far"), (-1, "")):                                                              # its left side is the far one: darker, or both legs become one
        f, z, toes = key(FOOT, (t + (0 if s < 0 else 0.5)) % 1); hip = hips + P(0.085 * s, 0, -0.02); knee, ankle = bend(hip, P(0.075 * s, f, z), 0.24, 0.235, True)
        tube("legs" + far, [(hip, 0.088), ((hip + knee) / 2, 0.082), (knee, 0.066)]); tube("boot" + far, [(knee * 0.6 + ankle * 0.4, 0.07), (ankle, 0.056)])
        a = math.radians(toes); d = P(0, math.cos(a), math.sin(a)); e = P(0, math.sin(a), -math.cos(a)); tube("boot" + far, [(ankle - d * 0.03 + e * 0.02, 0.055, 0.06), (ankle + d * 0.115 + e * 0.028, 0.046, 0.06)])
        go = math.cos(2 * math.pi * (t + (0.5 if s < 0 else 0) - 0.02)); a = math.radians(58 * go - 14); b = a + math.radians(84 + 18 * go); arm = chest + P(0.15 * s, 0, -0.03)
        elbow = arm + P(0.03 * s, math.sin(a), -math.cos(a)) * 0.18; hand = elbow + P(-0.12 * s, math.sin(b), -math.cos(b)) * 0.17
        tube("coat" + far, [(arm, 0.066), (elbow, 0.06), (elbow * 0.35 + hand * 0.65, 0.064)]); ball("white" if s < 0 else "fur far", hand, (0.052, 0.052, 0.052))
    tube("coat", [(hips - back * 0.07, 0.15, 0.17), (hips + back * 0.08, 0.128, 0.145), (hips + back * 0.24, 0.132, 0.15), (chest + back * 0.02, 0.09, 0.11)], 16)
    ball("bag", hips + P(-0.17, -0.06, 0.05 - 0.025 * wave(0.3)), (0.045, 0.1, 0.08), 12); ball("gold", hips + P(-0.215, -0.05, 0.045 - 0.025 * wave(0.3)), (0.02, 0.024, 0.024))
    head = chest + P(0, 0.075, 0.245 + 0.012 * wave(0.25)); nod = 4 * wave(0.3)
    tube("scarf", [(chest + P(0, 0.09, 0.055), 0.05, 0.1), (chest + P(0, -0.07, 0.085), 0.05, 0.1)])
    w = [0.05 * wave(0.1 + 0.09 * k, 1) + 0.035 * wave(0.1 + 0.08 * k) for k in range(4)]
    tube("scarf", [(chest + P(-0.05, -0.09, 0.08), 0.035, 0.045), (chest + P(-0.06, -0.22, 0.08 + w[1]), 0.036, 0.05), (chest + P(-0.05, -0.35, 0.05 + 1.6 * w[2]), 0.04, 0.055), (chest + P(-0.04, -0.45, 0.02 + 2.2 * w[3]), 0.028, 0.05)])
    ball("fur", head, (0.2, 0.2, 0.178), nod); ball("white", head + P(-0.03, 0.075, -0.065), (0.165, 0.15, 0.11), nod)
    tube("fur", [(head + P(-0.02, 0.1, -0.012), 0.105, 0.11), (head + P(-0.02, 0.2, -0.032), 0.068, 0.07), (head + P(-0.02, 0.285, -0.036), 0.034, 0.036)]); tube("white", [(head + P(-0.02, 0.13, -0.075), 0.06, 0.09), (head + P(-0.02, 0.255, -0.062), 0.026, 0.035)])
    ball("dark", head + P(-0.02, 0.318, -0.018), (0.034, 0.03, 0.028)); ball("dark", head + P(-0.158, 0.105, 0.03), (0.034, 0.034, 0.058), nod)
    for s, far in ((1, " far"), (-1, "")):
        a = math.radians(24 + 8 * wave(0.36)); d = P(0.16 * s, -math.sin(a), math.cos(a)); root = head + P(0.105 * s, 0.045 * s - 0.05, 0.115)
        tube("fur" + far, [(root, 0.075, 0.05), (root + d * 0.12, 0.05, 0.036), (root + d * 0.24, 0.012, 0.01)]); tube("dark", [(root + d * 0.2, 0.032, 0.03), (root + d * 0.27, 0.012, 0.01)])
    q = [0.05 * wave(0.12 + 0.07 * k) * (0.3 + 0.5 * k) for k in range(5)]                                # the tail: each piece a little later than the one before
    tail = [hips + P(0, -0.1 - 0.13 * k, z + q[k]) for k, z in enumerate((-0.03, -0.05, 0.0, 0.07, 0.13))]
    tube("fur", [(tail[0], 0.05), (tail[1], 0.088), (tail[2], 0.12), (tail[3], 0.112), (tail[3] * 0.8 + tail[4] * 0.2, 0.1)]); way = (tail[4] - tail[3]).normalized(); tube("white", [(tail[3] + way * 0.03, 0.118), (tail[3] + way * 0.11, 0.1), (tail[3] + way * 0.2, 0.05), (tail[3] + way * 0.26, 0.014)])
    bpy.context.view_layer.update()
