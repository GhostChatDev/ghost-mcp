#!/usr/bin/env python3
"""Builds a game model from a list of parts and writes a .glb that any engine opens. No hands, no window.
  python3.13 make_model.py demo OUT_FOLDER             builds drake.json and chest.json from this folder, with pictures and checks
  python3.13 make_model.py make LIST.json OUT.glb      builds yours, writes OUT.png (four sides) beside it and checks the file
The shape of the list is told in SKILL.md. Units are metres, Z is up, the model looks along -Y (that is +Z in the .glb),
its left hand is on +X. Needs Blender as a Python module: bpy 5.3.1 in $BLENDER_PATH or ~/.local/share/remi-tools/blender-5.3.1."""
import contextlib, json, math, os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.expanduser(os.environ.get("BLENDER_PATH", "~/.local/share/remi-tools/blender-5.3.1")))
try:
    import bpy, bmesh
except ImportError:
    sys.exit("Blender is not here as a Python module, or this is not python3.13. SKILL.md says how to get it.")
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw


@contextlib.contextmanager
def quiet():
    """Blender talks a lot: its lines go away, ours stay."""
    sys.stdout.flush(); old = os.dup(1); no = os.open(os.devnull, os.O_WRONLY); os.dup2(no, 1)
    try: yield
    finally: sys.stdout.flush(); os.dup2(old, 1); os.close(old); os.close(no)


# --- shapes: each gives a bmesh round its own zero point ------------------------------------------------------------------------
def tube(p):
    """A body, leg, horn or tail: rings [x, y, z, half width, half depth] with a smooth curve through them."""
    give = np.array([r if len(r) == 5 else r + [r[3]] for r in p["rings"]], float)
    steps, sides, at = p.get("steps", 3), p.get("sides", 10), []
    for i in range(len(give) - 1):                                                   # Catmull-Rom: passes through every ring
        a, b, c, d = give[max(i - 1, 0)], give[i], give[i + 1], give[min(i + 2, len(give) - 1)]
        for t in np.arange(steps) / steps:
            at.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    at = np.array(at + [give[-1]]); at[:, 3:] = np.maximum(at[:, 3:], 0.001)
    bm, rows, side = bmesh.new(), [], None
    way = np.gradient(at[:, :3], axis=0)
    for (x, y, z, wide, deep), w in zip(at, way):
        w = Vector(w).normalized()
        side = ((side or Vector((1, 0, 0) if abs(w.x) < 0.9 else (0, 1, 0))) - w * w.dot(side or Vector((1, 0, 0) if abs(w.x) < 0.9 else (0, 1, 0)))).normalized()
        up = w.cross(side)
        turn = [2 * math.pi * (k + 0.5) / sides for k in range(sides)]
        rows.append([bm.verts.new(Vector((x, y, z)) + side * wide * math.cos(a) + up * deep * math.sin(a)) for a in turn])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    return bm


def ball(p):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=p.get("sides", 12), v_segments=p.get("rows", 8), radius=0.5)
    bmesh.ops.scale(bm, vec=p["size"], verts=bm.verts)
    return bm


def box(p):
    """size [x, y, z], bevel in metres, top: how wide the upper end is (0.8 = narrower)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        if v.co.z > 0: v.co.x *= p.get("top", 1); v.co.y *= p.get("top", 1)
    bmesh.ops.scale(bm, vec=p["size"], verts=bm.verts)
    return bm


def plate(p):
    """A flat outline [[x, z], ...] made `thick` metres thick: ears, wings, leaves, blades, signs."""
    bm, half = bmesh.new(), p["thick"] / 2
    front, back = ([bm.verts.new((x, y, z)) for x, z in p["outline"]] for y in (-half, half))
    n = len(front)
    bm.faces.new(front); bm.faces.new(back[::-1])
    for k in range(n): bm.faces.new((front[(k + 1) % n], front[k], back[k], back[(k + 1) % n]))
    return bm


SHAPES = {"tube": tube, "ball": ball, "box": box, "plate": plate}


# --- the model --------------------------------------------------------------------------------------------------------------------
def rgb(text): return [int(text[i:i + 2], 16) for i in (1, 3, 5)]


def skin(name, palette):
    """One picture for the whole model: a column per colour, from its dark tone (bottom) to its light tone (top). One material, one draw call."""
    pic = np.ones((64, 8 * len(palette), 4), np.float32)
    for i, (low, high) in enumerate(palette.values()):
        t = np.linspace(0, 1, 64)[:, None]
        pic[:, i * 8:i * 8 + 8, :3] = ((np.array(rgb(low)) * (1 - t) + np.array(rgb(high)) * t) / 255)[:, None]
    img = bpy.data.images.new(name + "_colours", pic.shape[1], 64); img.pixels.foreach_set(pic.ravel()); img.pack()
    m = bpy.data.materials.new(name + "_skin")
    if not m.node_tree: m.use_nodes = True
    body = m.node_tree.nodes["Principled BSDF"]; body.inputs["Roughness"].default_value = 0.8
    tex = m.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = img
    m.node_tree.links.new(tex.outputs[0], body.inputs["Base Color"])
    return m


def build(spec):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette, joints = spec["palette"], spec["joints"]
    other = lambda p: p[:-1] + "R" if p and p.endswith("L") and (p in joints) else p                        # HandL hangs on ArmL, so HandR on ArmR
    for n in [n for n in joints if n.endswith("L") and n[:-1] + "R" not in joints]:                    # ArmL also makes ArmR
        x, y, z = joints[n]["at"]; joints[n[:-1] + "R"] = {"at": [-x, y, z], "in": other(joints[n].get("in"))}
    piles = {n: [] for n in joints}
    for p in spec["parts"]:
        bm = SHAPES[p["shape"]](p)
        if p.get("bevel"):
            hard = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
            bmesh.ops.bevel(bm, geom=hard, offset=p["bevel"], segments=p.get("bevel_steps", 1), profile=0.5, affect="EDGES", clamp_overlap=True)
        rx, ry, rz = (math.radians(a) for a in p.get("turn", [0, 0, 0]))
        bm.transform(Matrix.Translation(p.get("at", [0, 0, 0])) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X"))
        uv, z = bm.loops.layers.uv.new("UVMap"), [v.co.z for v in bm.verts]
        low, tall, u = min(z), max(max(z) - min(z), 1e-6), (list(palette).index(p["colour"]) + 0.5) / len(palette)
        for f in bm.faces:
            f.smooth = True
            for l in f.loops: l[uv].uv = (u, 0.03 + 0.94 * (l.vert.co.z - low) / tall)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for flip in ((1, -1) if p.get("mirror") else (1,)):
            b = bm.copy()
            if flip < 0:                                                             # the other half: same numbers, faces turned round again
                b.transform(Matrix.Scale(-1, 4, (1, 0, 0))); bmesh.ops.reverse_faces(b, faces=b.faces)
            home = p["in"][:-1] + "R" if flip < 0 and p["in"].endswith("L") else p["in"]
            piles[home].append(b)
    mat, made = skin(spec["name"], palette), {}
    for name, pile in piles.items():
        mesh, all_ = bpy.data.meshes.new(name), bmesh.new()
        for b in pile:
            part = bpy.data.meshes.new("part"); b.to_mesh(part); all_.from_mesh(part); bpy.data.meshes.remove(part)
        all_.transform(Matrix.Translation(-Vector(joints[name]["at"])))              # the joint becomes the zero point of the part: it turns there
        all_.to_mesh(mesh); mesh.materials.append(mat)
        mesh.set_sharp_from_angle(angle=math.radians(spec.get("sharp_from", 50)))
        made[name] = o = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(o)
        w = o.modifiers.new("flat faces stay flat", "WEIGHTED_NORMAL"); w.keep_sharp = True
    for name, o in made.items():
        to = joints[name].get("in")
        if to: o.parent = made[to]
        o.location = Vector(joints[name]["at"]) - (Vector(joints[to]["at"]) if to else Vector())
    bpy.context.view_layer.update()


# --- pictures ----------------------------------------------------------------------------------------------------------------------
def four_sides(path, title, cell=360):
    scene = bpy.context.scene; r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "CYCLES", cell, cell, True
    r.threads_mode, r.threads, r.use_persistent_data = "FIXED", 2, True
    scene.view_settings.view_transform = "Standard"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 24, False, 3
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye")); eye.data.type = "ORTHO"
    scene.collection.objects.link(eye); scene.camera = eye
    scene.world = bpy.data.worlds.new("w")
    if not scene.world.node_tree: scene.world.use_nodes = True
    back = scene.world.node_tree.nodes["Background"].inputs; back[0].default_value, back[1].default_value = (0.72, 0.8, 1, 1), 0.55
    for turn, power, colour in (((-48, -38, 0), 3.2, (1, 0.94, 0.85)), ((-15, 150, 0), 2.0, (0.75, 0.88, 1))):   # both hang on the camera
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy, sun.data.color, sun.data.angle = power, colour, 0.2
        sun.rotation_euler = [math.radians(a) for a in turn]; sun.parent = eye; scene.collection.objects.link(sun)
    dots = np.array([o.matrix_world @ v.co for o in scene.objects if o.type == "MESH" for v in o.data.vertices])
    mid = Vector((dots.min(0) + dots.max(0)) / 2); reach = float(np.linalg.norm(dots - np.array(mid), axis=1).max())
    eye.data.ortho_scale, eye.data.clip_end = reach * 2.05, reach * 10
    sheet = Image.new("RGB", (cell * 4, cell), (58, 64, 78)); pen = ImageDraw.Draw(sheet)
    for i, (word, turn, tilt) in enumerate((("front", 0, 5), ("side", 90, 5), ("back", 180, 5), ("three quarters", 38, 22))):
        a, b = math.radians(turn), math.radians(tilt)
        to = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        eye.location = mid + to * reach * 4; eye.rotation_euler = (math.pi / 2 - b, 0, a)
        r.filepath = path; bpy.ops.render.render(write_still=True)
        shot = Image.open(path).convert("RGBA"); sheet.paste(shot, (i * cell, 0), shot); pen.text((i * cell + 10, 8), word, fill=(200, 208, 220))
    pen.text((10, cell - 20), title, fill=(200, 208, 220)); sheet.save(path)


# --- reading the finished file back ------------------------------------------------------------------------------------------------
def check(path, spec):
    """Reads the .glb itself, not the scene it came from."""
    raw = open(path, "rb").read(); long_ = struct.unpack("<I", raw[12:16])[0]
    doc, data = json.loads(raw[20:20 + long_]), raw[28 + long_:]
    def numbers(i):
        a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]; n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        return np.frombuffer(data, kind, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    nodes, bad, tris, dots, volume, many = doc["nodes"], [], 0, [], {}, {}
    def walk(i, base):
        nonlocal tris
        n = nodes[i]; at = base + np.array(n.get("translation", [0, 0, 0]))
        if "rotation" in n or "scale" in n: bad.append(f"{n['name']} still has a turn or a size of its own")
        if "mesh" in n:
            for prim in doc["meshes"][n["mesh"]]["primitives"]:
                p, k = numbers(prim["attributes"]["POSITION"]).astype(float), numbers(prim["indices"]).reshape(-1, 3)
                a, b, c = p[k[:, 0]], p[k[:, 1]], p[k[:, 2]]
                tris += len(k); dots.append(p + at); volume[n["name"]] = float((a * np.cross(b, c)).sum() / 6); many[n["name"]] = len(k)
        for j in n.get("children", []): walk(j, at)
    for i in doc["scenes"][0]["nodes"]: walk(i, np.zeros(3))
    dots = np.concatenate(dots); low, high = dots.min(0), dots.max(0); want = spec["height"]
    have = {n["name"] for n in nodes}
    if have != set(spec["joints"]): bad.append(f"names differ: {sorted(have ^ set(spec['joints']))}")
    if tris > spec["budget"]: bad.append(f"{tris} triangles, only {spec['budget']} allowed")
    if abs(low[1]) > 0.01: bad.append(f"the lowest point is at {low[1]:.3f} m, not on the floor")
    if abs(high[1] - want) > want * 0.05: bad.append(f"{high[1]:.2f} m high, wanted {want}")
    if abs(low[0] + high[0]) > 0.02: bad.append("left and right are not the same")
    if len(doc["materials"]) != 1: bad.append(f"{len(doc['materials'])} materials, wanted 1")
    for n, v in volume.items():
        if v <= 0: bad.append(f"{n}: its faces look inwards")
    print(f"{'BAD ' if bad else 'OK  '} {os.path.basename(path)}: {tris} of {spec['budget']} triangles, {high[1]:.2f} m high, {len(volume)} parts, 1 file of {len(raw) // 1024} kB")
    print("     triangles by part: " + ", ".join(f"{n} {many[n]}" for n in sorted(many, key=many.get, reverse=True)))
    for b in bad: print("     " + b)
    return not bad


def make(list_, out):
    spec = json.load(open(list_, encoding="utf-8")); build(spec)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with quiet(): bpy.ops.export_scene.gltf(filepath=os.path.abspath(out), export_format="GLB", export_apply=True, export_yup=True, export_animations=False)
    good = check(out, spec)
    with quiet(): four_sides(os.path.abspath(out)[:-4] + ".png", f"{spec['name']}, {spec['height']} m")
    return good


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    here = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        fine = [make(os.path.join(here, n + ".json"), os.path.join(sys.argv[2], n + ".glb")) for n in ("drake", "chest")]
    elif len(sys.argv) == 4 and sys.argv[1] == "make": fine = [make(sys.argv[2], sys.argv[3])]
    else: sys.exit(__doc__)
    sys.exit(0 if all(fine) else 1)
