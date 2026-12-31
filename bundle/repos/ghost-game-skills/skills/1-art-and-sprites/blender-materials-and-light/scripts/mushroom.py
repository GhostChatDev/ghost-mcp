"""The model of the demo of three_looks.py: a mushroom wanderer with a lamp, made of balls, turned shapes and tubes. Looks along -Y."""
import math
import bpy

COLOURS = {"cap": "#d8483e", "spots": "#fff0d8", "skin": "#f3cfa0", "gills": "#e0a878", "coat": "#3f7fae", "scarf": "#f0b03c",
           "boots": "#7a4a38", "wood": "#a86f45", "iron": "#5b6079", "flame": "#ffe07a", "eye": "#2a2140", "mouth": "#5a2c3c", "gleam": "#ffffff", "cheek": "#f0907c"}
mats, low = {}, False


def add(mesh, name, colour, at=(0, 0, 0), size=(1, 1, 1), turn=(0, 0, 0)):
    o = bpy.data.objects.new(name, mesh); o.location, o.scale, o.rotation_euler = at, size, [math.radians(a) for a in turn]
    bpy.context.scene.collection.objects.link(o)
    if hasattr(mesh, "polygons"): mesh.shade_smooth()
    mesh.materials.append(mats[colour]); return o


def ball(name, colour, at, size, turn=(0, 0, 0)):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=40 if not low else 8 if size[0] > 0.06 else 12, v_segments=24 if not low else 6, radius=1); m = bpy.data.meshes.new(name); b.to_mesh(m)
    return add(m, name, colour, at, size, turn)


def turned(name, colour, line, at=(0, 0, 0), size=(1, 1, 1), turn=(0, 0, 0)):
    """A shape from the potter's wheel: [radius, height] from the bottom to the top."""
    sides = 9 if low else 48
    dots = [(r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), z) for r, z in line for k in range(sides)]
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(line) - 1) for k in range(sides)]
    m = bpy.data.meshes.new(name); m.from_pydata(dots, [], faces); return add(m, name, colour, at, size, turn)


def curve(points, steps=8):
    """More points on a soft line through the given ones."""
    out, steps = [], 2 if low else steps
    for i in range(len(points) - 1):
        a, b, c, d = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        for s in range(steps):
            t = s / steps
            out.append([0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - u) * t * t + (3 * q - p - 3 * r + u) * t ** 3) for p, q, r, u in zip(a, b, c, d)])
    return out + [list(points[-1])]


def tube(name, colour, points):
    """[x, y, z, radius] along a line."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", 1, 1 if low else 6, True
    line = c.splines.new("POLY"); soft = curve(points); line.points.add(len(soft) - 1)
    for p, (x, y, z, r) in zip(line.points, soft): p.co, p.radius = (x, y, z, 1), r
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    return add(m, name, colour)


def build(linear, few_faces=False):
    global low
    low = few_faces
    for n, c in COLOURS.items():
        mats[n] = m = bpy.data.materials.new(n)
        if not m.node_tree: m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = linear(c) + (1,)
    turned("coat", "coat", curve([[0.0, 0.2], [0.27, 0.2], [0.29, 0.24], [0.25, 0.42], [0.18, 0.62], [0.13, 0.7], [0.0, 0.72]]))
    turned("hem", "scarf", curve([[0.275, 0.215], [0.3, 0.225], [0.3, 0.255], [0.27, 0.27]]))
    ball("face", "skin", (0, 0, 0.83), (0.215, 0.2, 0.2))
    cap = curve([[0.12, 0.93], [0.36, 0.89], [0.47, 0.9], [0.5, 0.955], [0.43, 1.1], [0.27, 1.25], [0.1, 1.32], [0.0, 1.33]])
    edge = 2 if low else 8
    turned("cap", "cap", cap[edge:], turn=(-7, 5, 0)); turned("gills", "gills", cap[:edge + 1], turn=(-7, 5, 0))
    for x, y, z, r in ((0.08, -0.33, 1.13, 0.1), (-0.27, -0.27, 1.08, 0.075), (0.33, -0.18, 1.08, 0.085), (-0.12, -0.12, 1.29, 0.08), (0.17, 0.05, 1.28, 0.07), (-0.37, 0.05, 1.1, 0.08)):
        flat = math.degrees(math.atan2(math.hypot(x, y), 0.32 * (z - 0.9) / 0.2)); ball("spot", "spots", (x, y, z + 0.005), (r, r, 0.035), (0, flat * 0.75, math.degrees(math.atan2(y, x))))
    tube("scarf", "scarf", [[0.17 * math.cos(a), 0.16 * math.sin(a), 0.675 + 0.015 * math.sin(a), 0.052] for a in [k * math.pi / 5 for k in range(11)]])
    tube("scarf end", "scarf", [[0.1, -0.15, 0.66, 0.04], [0.15, -0.21, 0.58, 0.05], [0.16, -0.27, 0.47, 0.055], [0.2, -0.29, 0.4, 0.035]])
    for s in (-1, 1):
        ball("eye", "eye", (0.078 * s, -0.182, 0.845), (0.027, 0.02, 0.044), (0, 0, 20 * s)); ball("gleam", "gleam", (0.07 * s - 0.004, -0.204, 0.862), (0.009, 0.007, 0.012))
        ball("cheek", "cheek", (0.128 * s, -0.152, 0.79), (0.03, 0.014, 0.018), (0, 0, 38 * s))
        ball("boot", "boots", (0.13 * s, -0.05, 0.075), (0.1, 0.15, 0.08)); tube("leg", "boots", [[0.12 * s, 0.0, 0.26, 0.07], [0.125 * s, 0.0, 0.1, 0.075]])
    tube("smile", "mouth", [[-0.035, -0.196, 0.785, 0.004], [0, -0.203, 0.772, 0.0075], [0.035, -0.196, 0.785, 0.004]])
    tube("arm", "coat", [[0.15, 0, 0.62, 0.05], [0.27, -0.04, 0.55, 0.062], [0.36, -0.14, 0.56, 0.066], [0.385, -0.17, 0.57, 0.066]]); ball("hand", "skin", (0.41, -0.2, 0.585), (0.055, 0.055, 0.055))
    tube("other arm", "coat", [[-0.15, 0, 0.62, 0.05], [-0.27, 0, 0.5, 0.062], [-0.3, -0.06, 0.38, 0.068]]); ball("other hand", "skin", (-0.305, -0.08, 0.32), (0.055, 0.055, 0.055))
    tube("staff", "wood", [[0.43, -0.23, 0.02, 0.022], [0.42, -0.21, 0.5, 0.025], [0.44, -0.22, 1.0, 0.024], [0.52, -0.24, 1.13, 0.022], [0.62, -0.26, 1.1, 0.018], [0.63, -0.26, 1.04, 0.012]])
    at = (0.63, -0.26, 0.86)
    turned("lamp top", "iron", [[0.0, 0.18], [0.02, 0.175], [0.03, 0.14], [0.085, 0.1], [0.088, 0.085], [0, 0.084]], at); turned("lamp foot", "iron", [[0, -0.09], [0.075, -0.088], [0.08, -0.06], [0.0, -0.055]], at)
    ball("flame", "flame", at, (0.062, 0.062, 0.085))
    for k in range(4): a = math.pi / 4 + k * math.pi / 2; x, y = at[0] + 0.068 * math.cos(a), at[1] + 0.068 * math.sin(a); tube("bar", "iron", [[x, y, 0.79, 0.008], [x, y, 0.95, 0.008]])
    bpy.context.view_layer.update()
    return [linear(c) for c in COLOURS.values()]
