#!/usr/bin/env python3.13
"""Checks a 3D model before it goes into a game, and shows the faults in pictures.
  python3.13 check_model.py MODEL.glb OUT [--tall 1.8] [--kind prop|character|place] [--triangles 3000] [--closed] [--only scale,feet,...]
Reads .glb .gltf .blend .fbx .obj .stl. Writes OUT/<name>.png and OUT/<name>.json. MEND = a fault (exit 1), LOOK = you decide.
Checks: scale feet normals holes triangles flicker floating skin colours names. Needs Blender as a Python module (SKILL.md)."""
import contextlib, json, os, sys, warnings
from collections import Counter, defaultdict
sys.dont_write_bytecode = True; warnings.simplefilter("ignore", DeprecationWarning)
sys.path.insert(0, os.environ.get("BLENDER_PATH") or os.path.expanduser("~/.local/share/remi-tools/blender-5.3.1"))
try:
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from PIL import Image, ImageDraw
except ImportError as missing:
    sys.exit(f"{missing}. Blender is not here as a Python module, or this is not python3.13. SKILL.md says how to get it.")

ALL = "scale feet normals holes triangles flicker floating skin colours names".split()
KINDS = {"prop": ((0.02, 6), 3000), "character": ((0.3, 4), 8000), "place": ((1, 500), 60000)}  # height in metres, triangles for a phone


@contextlib.contextmanager
def quiet():
    """Blender talks a lot on the way."""
    sys.stdout.flush(); keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1)
    try: yield
    finally: sys.stdout.flush(); os.dup2(keep, 1); os.close(keep); os.close(null)


def load(path, merge=False):
    end = os.path.splitext(path)[1].lower(); path = os.path.abspath(path)
    with quiet():
        if end == ".blend": bpy.ops.wm.open_mainfile(filepath=path)
        else:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            if end in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path, merge_vertices=merge)
            elif end == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
            elif end == ".obj": bpy.ops.wm.obj_import(filepath=path)
            elif end == ".stl": bpy.ops.wm.stl_import(filepath=path)
            else: sys.exit(f"I cannot read {end} files")
    for o in bpy.data.objects:
        if o.type == "ARMATURE": o.data.pose_position = "REST"  # as it was built, not in the middle of a step
    bpy.context.view_layer.update()
    helpers = {b.custom_shape for o in bpy.data.objects if o.type == "ARMATURE" and o.pose for b in o.pose.bones if b.custom_shape}
    return [o for o in bpy.context.view_layer.objects if o.type == "MESH" and o not in helpers and not o.hide_render and o.visible_get()]


def gather(objects):
    """All triangles in the room, in metres, with equal points made one: files split points at every hard edge and seam."""
    points, tris, owner, slot = [], [], [], []; start = 0; graph = bpy.context.evaluated_depsgraph_get()
    for n, o in enumerate(objects):
        shown = o.evaluated_get(graph); mesh = shown.to_mesh(); mesh.calc_loop_triangles()
        p = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get("co", p); p = p.reshape(-1, 3)
        t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
        s = np.empty(len(t), int); mesh.loop_triangles.foreach_get("material_index", s)
        m = np.array(o.matrix_world); points.append(p @ m[:3, :3].T + m[:3, 3])
        tris.append((t[:, ::-1] if np.linalg.det(m[:3, :3]) < 0 else t) + start)  # mirrored: engines turn the faces back
        owner.append(np.full(len(t), n)); slot.append(s); start += len(p); shown.to_mesh_clear()
    if not start or not sum(map(len, tris)): sys.exit("There is no surface in this file")
    points, tris, owner, slot = np.concatenate(points), np.concatenate(tris), np.concatenate(owner), np.concatenate(slot)
    low, high = points[np.unique(tris)].min(0), points[np.unique(tris)].max(0); size = float(np.linalg.norm(high - low)) or 1.0
    of = np.zeros(len(points), int); of[tris] = owner[:, None]                          # only points of one object become one
    key = np.column_stack([np.round((points - low) / (size * 1e-5)).astype(np.int64), of])
    _, first, same = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return dict(p=points[first], t=same.reshape(-1)[tris], owner=owner, slot=slot, low=low, high=high, size=size)


def groups(count, pairs):
    parent = list(range(count))
    def top(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for a, b in pairs:
        a, b = top(a), top(b)
        if a != b: parent[a] = b
    names = {}
    return np.array([names.setdefault(top(i), len(names)) for i in range(count)], int)


def study(g):
    """Everything that can be measured on the triangles alone."""
    p, t = g["p"], g["t"]; a, b, c = (p[t[:, i]] for i in range(3)); n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1) / 2
    g["thin"] = np.flatnonzero(area < (g["size"] * 1e-6) ** 2 + 1e-14); g["n"] = n / np.maximum(area * 2, 1e-30)[:, None]
    good = np.setdiff1d(np.arange(len(t)), g["thin"]); seen = {}; twice = []
    for i in good:                                                                        # the same triangle again
        k = tuple(sorted(t[i])); twice.append(i) if k in seen else seen.setdefault(k, i)
    g["twice"] = twice; use = np.array([i for i in good if i not in set(twice)], int); g["use"] = use
    piece = groups(len(p), [(x, y) for q in t[use] for x, y in ((q[0], q[1]), (q[1], q[2]))]); g["piece"] = piece[t[:, 0]]; g["point_piece"] = piece
    way = Counter(); faces = Counter()
    for q in t[use].tolist():
        for x, y in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0])): way[x, y] += 1; faces[min(x, y), max(x, y)] += 1
    g["open"] = [e for e, k in faces.items() if k == 1]; g["many"] = [e for e, k in faces.items() if k > 2]
    g["against"] = [e for e, k in way.items() if k > 1 and faces[min(e), max(e)] == 2]
    g["tree"] = BVHTree.FromPolygons([Vector(v) for v in p], [tuple(q) for q in t.tolist()], epsilon=0.0)
    leaky = {int(piece[x]) for x, _ in g["open"]}; g["inside_out"] = []
    for k in np.unique(g["piece"][use]):
        mine = use[g["piece"][use] == k]
        if k not in leaky:                                                                # closed: its volume has a sign
            o = p[t[mine[0], 0]]; volume = np.einsum("ij,ij->i", a[mine] - o, np.cross(b[mine] - o, c[mine] - o)).sum() / 6
            if volume < -(g["size"] ** 3) * 1e-12: g["inside_out"].append(int(k))
        else:                                                                             # open: which side sees the sky?
            some = mine[:: max(1, len(mine) // 60)]; out = back = 0; step = g["size"] * 1e-4
            for i in some:
                m, d = Vector((a[i] + b[i] + c[i]) / 3), Vector(g["n"][i])
                out += g["tree"].ray_cast(m + d * step, d)[0] is None; back += g["tree"].ray_cast(m - d * step, -d)[0] is None
            if back > 0.6 * len(some) and out < 0.25 * len(some): g["inside_out"].append(int(k))
    return g


def flicker(g, near):
    """Two surfaces in one place: the graphics card cannot choose. Returns (looking the same way, back to back)."""
    p, t, n, tree = g["p"], g["t"], g["n"], g["tree"]; same, back = set(g["twice"]), set()
    for i in g["use"].tolist():
        a, b, c = (Vector(p[k]) for k in t[i]); m = (a + b + c) / 3; me = set(t[i].tolist())
        for q in (m, m.lerp(a, 0.6), m.lerp(b, 0.6), m.lerp(c, 0.6)):
            for _, _, j, away in tree.find_nearest_range(q, near):
                if j == i or away > near or me & set(t[j].tolist()): continue
                facing = float(n[i] @ n[j])
                if abs(facing) < 0.999: continue
                x, y, z = (p[k] for k in t[j]); w = np.array(q); w = w - n[j] * ((w - x) @ n[j]); inside = [np.cross(v - u, w - u) @ n[j] for u, v in ((x, y), (y, z), (z, x))]
                if min(inside) > 1e-12: (same if facing > 0 else back).add(i)
    return sorted(same), sorted(back - same)


def in_sight(g, i):
    """Can this triangle be seen from outside, from any of nine directions?"""
    m, n = Vector(g["p"][g["t"][i]].mean(0)), Vector(g["n"][i]); u = n.orthogonal().normalized(); v = n.cross(u)
    return any(g["tree"].ray_cast(m + n * g["size"] * 5e-4, (n + (u * x + v * y) * 1.2).normalized())[0] is None for x in (-1, 0, 1) for y in (-1, 0, 1))


def loose_parts(g, near):
    """Pieces that touch hang together; what hangs on nothing floats."""
    p, t, tree, piece = g["p"], g["t"], g["tree"], g["piece"]; pairs = {(int(piece[i]), int(piece[j])) for i, j in tree.overlap(tree) if piece[i] != piece[j]}
    for k in np.unique(piece[g["use"]]):
        mine = np.unique(t[g["use"]][piece[g["use"]] == k])
        for v in mine[:: max(1, len(mine) // 200)]:
            pairs |= {(int(k), int(piece[j])) for _, _, j, _ in tree.find_nearest_range(Vector(p[v]), near) if piece[j] != k}
    hang = groups(int(piece.max()) + 1, pairs); weight = defaultdict(float)
    corners = p[t]; reach = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    for i in g["use"]: weight[int(hang[piece[i]])] += reach[i]
    main = max(weight, key=weight.get); found = []
    for h in weight:
        if h == main: continue
        mine = [i for i in g["use"].tolist() if hang[piece[i]] == h]; middle = Vector(p[np.unique(t[mine])].mean(0)); spot, way, hits = middle.copy(), Vector((0.137, 0.271, 0.953)).normalized(), 0
        for _ in range(64):
            at, _, j, _ = tree.ray_cast(spot, way)
            if at is None: break
            hits += hang[piece[j]] != h; spot = at + way * g["size"] * 1e-5
        gap = min((tree_far(g, hang, h, Vector(v)) for v in p[np.unique(t[mine])][::max(1, len(mine) // 60)]), default=0)
        found.append(dict(tris=mine, middle=middle, hidden=hits % 2 == 1, gap=gap))
    return found


def tree_far(g, hang, h, v):
    if "others" not in g: g["others"] = {}
    if h not in g["others"]: g["others"][h] = BVHTree.FromPolygons([Vector(x) for x in g["p"]], [tuple(q) for q in g["t"][[i for i in g["use"] if hang[g["piece"][i]] != h]].tolist()])
    return g["others"][h].find_nearest(v)[3] or 0.0


def long_(m): return f"{m * 1000:.0f} mm" if m < 0.02 else f"{m * 100:.0f} cm" if m < 0.995 else f"{m:.2f} m"
def where(g, at):
    q = (np.array(at) - g["low"]) / np.maximum(g["high"] - g["low"], 1e-9); words = ["bottom" if q[2] < 0.33 else "top" if q[2] > 0.67 else "middle"]
    if q[1] < 0.33: words.append("front")
    elif q[1] > 0.67: words.append("back")
    if q[0] < 0.33: words.append("its right")
    elif q[0] > 0.67: words.append("its left")
    return ", ".join(words)


def check(objects, name, kind="prop", tall=None, triangles=None, closed=False, only=None, bare=False):
    only = only or ALL; lines = []; marks = defaultdict(list); g = study(gather(objects)); size, height = g["size"], g["high"][2] - g["low"][2]
    add = lambda what, bad, text: only and what in only and lines.append(("MEND" if bad else "LOOK", what, text))
    names = lambda some: ", ".join(k for k, _ in Counter(objects[g["owner"][i]].name for i in some).most_common(4))
    first = {}
    for i in g["use"].tolist(): first.setdefault(int(g["piece"][i]), i)
    (small, large), budget = KINDS[kind]; budget = triangles or budget; count = len(g["t"]); by = Counter(objects[i].name for i in g["owner"])

    if tall and abs(height - tall) > tall * 0.05: add("scale", True, f"it is {long_(height)} high, wanted {long_(tall)}: make it {tall / max(height, 1e-9):.3g} times as large")
    elif not tall and not small <= height <= large: add("scale", True, f"it is {long_(height)} high, a {kind} is {long_(small)} to {long_(large)}{': made in centimetres?' if height > large else ''}")
    for o in objects:
        s = o.matrix_world.to_scale()
        if o.matrix_world.determinant() < 0: add("scale", True, f"{o.name} is mirrored by a size below 0: normals turn round in some engines")
        elif max(abs(x - 1) for x in s) > 1e-3: add("scale", True, f"{o.name} carries a size of {s.x:.3g} {s.y:.3g} {s.z:.3g}: things you hang on it get that size too")
    low, middle = g["low"][2], (g["low"] + g["high"]) / 2
    if abs(low) > max(0.002, height * 0.01): add("feet", True, f"its lowest point is {long_(abs(low))} {'above' if low > 0 else 'below'} zero: it {'floats over' if low > 0 else 'sinks into'} the ground")
    side = max(abs(middle[0]), abs(middle[1])); wide = max(g["high"][0] - g["low"][0], g["high"][1] - g["low"][1])
    if side > wide * 0.5: add("feet", True, f"it stands {long_(side)} beside its zero point: it swings round when it turns")
    elif side > wide * 0.2: add("feet", False, f"its middle is {long_(side)} beside zero (a tail or a sword may be the reason)")
    marks["inside out"] = [i for i in g["use"].tolist() if g["piece"][i] in g["inside_out"]]
    if g["inside_out"]: add("normals", True, f"{len(g['inside_out'])} parts are inside out, one sees through them: {names(first[k] for k in g['inside_out'])}")
    if g["against"]: add("normals", True, f"{len(g['against'])} edges where neighbours look opposite ways, dark spots or holes: {where(g, g['p'][list(g['against'][0])].mean(0))}")
    if g["open"]:
        ring = groups(len(g["p"]), g["open"]); holes = defaultdict(list)
        for e in g["open"]: holes[int(ring[e[0]])].append(e)
        for es in sorted(holes.values(), key=lambda es: -np.ptp(g["p"][np.unique(es)], axis=0).max())[:4]:
            q = g["p"][np.unique(es)]; add("holes", closed, f"open edge, {long_(float(np.ptp(q, axis=0).max()))} wide, {len(es)} edges: {where(g, q.mean(0))}")
        if len(holes) > 4: add("holes", closed, f"and {len(holes) - 4} more open edges")
    if g["many"]: add("holes", closed, f"{len(g['many'])} edges with more than two faces, often a wall inside: {where(g, g['p'][list(g['many'][0])].mean(0))}")
    most = ", ".join(f"{k} {v}" for k, v in by.most_common(4))
    if count > budget: add("triangles", True, f"{count} triangles, the limit is {budget}: {most}")
    if len(g["thin"]): add("triangles", False, f"{len(g['thin'])} triangles without any area")
    tiny = 0 if count < 200 else int((np.linalg.norm(np.cross(g["p"][g["t"][:, 1]] - g["p"][g["t"][:, 0]], g["p"][g["t"][:, 2]] - g["p"][g["t"][:, 0]]), axis=1) / 2 < (size * 0.004) ** 2 / 2).sum())
    if tiny > count * 0.4 and count > budget * 0.3: add("triangles", False, f"{tiny * 100 // count} percent of the triangles are smaller than a pixel at normal distance")
    if count <= 150000:
        if "flicker" in only:
            double, back = flicker(g, size * 2e-4); marks["twice"] = [i for i in double if in_sight(g, i)]; back += [i for i in double if i not in marks["twice"]]
            if marks["twice"]: add("flicker", True, f"{len(marks['twice'])} triangles lie in the same place as others and will flicker: {names(marks['twice'])}, {where(g, g['p'][g['t'][marks['twice'][0]]].mean(0))}")
            if len(back) > 3: add("flicker", False, f"{len(back)} triangles lie hidden against others inside the model: harmless, but work for nothing")
        if "floating" in only:
            for part in sorted(loose_parts(g, size * 0.003), key=lambda x: -len(x["tris"]))[:6]:
                marks["floating"] += [] if part["hidden"] else part["tris"]
                add("floating", not part["hidden"], f"a part of {names(part['tris'])} {'is hidden inside, nobody sees it' if part['hidden'] else 'touches nothing, gap ' + long_(part['gap'])}: {where(g, part['middle'])}")
    else: add("flicker", False, "too many triangles, flicker and floating parts were not checked")
    for o in objects:
        bones = next((m.object for m in o.modifiers if m.type == "ARMATURE" and m.object), None)
        if bones:
            real = {x.index for x in o.vertex_groups if x.name in {b.name for b in bones.data.bones if b.use_deform}}; held = [sum(w.group in real and w.weight > 1e-4 for w in v.groups) for v in o.data.vertices]
            if held.count(0): add("skin", True, f"{o.name}: {held.count(0)} points hang on no bone and stay behind")
            if any(k > 4 for k in held): add("skin", True, f"{o.name}: {sum(k > 4 for k in held)} points hang on more than 4 bones, engines cut the rest")
    materials, pictures = set(), {}
    for n, o in enumerate(objects):
        used = np.unique(g["slot"][g["owner"] == n]); have = [s.material for s in o.material_slots]
        if any(i >= len(have) or have[i] is None for i in used): add("colours", not bare, f"{o.name} has faces without a material: grey or pink in the game")
        for m in (have[i] for i in used if i < len(have) and have[i]):
            materials.add(m.name)
            for node in m.node_tree.nodes if m.node_tree else []:
                if node.type == "TEX_IMAGE" and node.image: pictures[node.image.name] = node.image; o.data.uv_layers or add("colours", True, f"{o.name} has a picture but no UV map: one flat colour")
    for image in pictures.values():
        w, h = image.size
        if not w: add("colours", True, f"the picture {image.name} is missing")
        elif max(w, h) > 2048: add("colours", True, f"the picture {image.name} is {w} x {h}: 2048 is enough, for a phone 1024")
        elif w & (w - 1) or h & (h - 1): add("colours", False, f"the picture {image.name} is {w} x {h}, engines like 256, 512, 1024")
    if len(materials) > (12 if kind == "place" else 3): add("colours", False, f"{len(materials)} materials, each one is a draw call")
    for o in objects:
        if any(x in o.name for x in "./:@"): add("names", False, f"the name {o.name} changes in Godot: no dots, slashes or colons")
    lines = list(dict.fromkeys(lines)); lines.sort(key=lambda x: (x[0] != "MEND", ALL.index(x[1])))
    facts = dict(name=name, height=round(float(height), 4), size=[round(float(x), 4) for x in g["high"] - g["low"]], triangles=count, parts=len(objects), materials=len(materials), pictures=len(pictures), open_edges=len(g["open"]))
    return lines, facts, g, marks


def pictures(g, marks, out, title, cell=380):
    """Row 1: the model as it is, a person of 1.75 m beside it. Row 2: clay, with the faults in colour."""
    s = bpy.context.scene; r = s.render; r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", cell, cell, 100
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, r.film_transparent, r.use_compositing, r.use_sequencer = 12, False, 1, True, False, False
    r.image_settings.file_format, r.image_settings.color_mode, s.view_settings.view_transform = "PNG", "RGBA", "Standard"
    s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; sky = s.world.node_tree.nodes["Background"].inputs; sky[0].default_value, sky[1].default_value = (0.8, 0.86, 1, 1), 0.8
    old = [o for o in s.objects if o.type == "LIGHT"]; real = [o for o in s.objects if o.type not in ("LIGHT", "CAMERA")]
    for o in old: o.hide_render = True
    def paint(name, rgb, behind=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); out_ = t.nodes.new("ShaderNodeOutputMaterial")
        if behind is None: x = t.nodes.new("ShaderNodeEmission"); x.inputs[0].default_value = (*rgb, 1); t.links.new(x.outputs[0], out_.inputs[0]); return m
        front, red, mix, side = (t.nodes.new(k) for k in ("ShaderNodeBsdfDiffuse", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeNewGeometry"))
        front.inputs[0].default_value, red.inputs[0].default_value = (*rgb, 1), (*behind, 1)
        for x, y in ((side.outputs["Backfacing"], mix.inputs[0]), (front.outputs[0], mix.inputs[1]), (red.outputs[0], mix.inputs[2]), (mix.outputs[0], out_.inputs[0])): t.links.new(x, y)
        return m
    red = (0.9, 0.03, 0.03); clay = bpy.data.meshes.new("clay"); clay.from_pydata(g["p"].tolist(), [], g["t"][g["use"]].tolist())
    for m in (paint("clay", (0.55, 0.56, 0.6), red), paint("twice", (0.85, 0.05, 0.85)), paint("floating", (0.0, 0.6, 0.9))): clay.materials.append(m)
    colour = np.zeros(len(g["t"]), int); colour[marks["twice"]] = 1; colour[marks["floating"]] = 2; clay.polygons.foreach_set("material_index", colour[g["use"]])
    clay = bpy.data.objects.new("clay", clay); s.collection.objects.link(clay); extra = [clay]
    if g["open"]:
        line = bpy.data.curves.new("open", "CURVE"); line.dimensions, line.bevel_depth, line.bevel_resolution = "3D", g["size"] * 0.004, 0
        for x, y in g["open"][:20000]: k = line.splines.new("POLY"); k.points.add(1); k.points[0].co, k.points[1].co = (*g["p"][x], 1), (*g["p"][y], 1)
        line.materials.append(paint("yellow", (1, 0.75, 0))); line = bpy.data.objects.new("open", line); s.collection.objects.link(line); extra.append(line)
    middle, reach = Vector((g["low"] + g["high"]) / 2), g["size"]; eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye")); eye.data.type, eye.data.ortho_scale = "ORTHO", reach * 1.04; eye.data.clip_start, eye.data.clip_end = reach * 0.01, reach * 12
    s.collection.objects.link(eye); s.camera = eye; sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy, sun.parent, sun.rotation_euler = 3, eye, (-0.7, -0.6, 0); s.collection.objects.link(sun)
    views = [("front", (0, -1, 0.12)), ("its left", (1, 0, 0.12)), ("back", (0, 1, 0.12)), ("above", (0.7, -0.9, 0.8)), ("below", (0.5, -0.7, -1))]
    sheet = Image.new("RGB", (cell * len(views), cell * 2 + 100), (38, 42, 54)); pen = ImageDraw.Draw(sheet)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for row in (0, 1):
            for o in real: o.hide_render = row == 1 or o.hide_render
            for o in extra: o.hide_render = row == 0
            for i, (word, d) in enumerate(views):
                d = Vector(d).normalized(); eye.location = middle + d * reach * 4; eye.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); r.filepath = os.path.join(tmp, "x.png")
                bpy.ops.render.render(write_still=True); shot = Image.open(r.filepath).convert("RGBA"); sheet.paste(shot, (i * cell, row * cell), shot); pen.text((i * cell + 8, row * cell + 6), word, fill=(200, 208, 220), font_size=15)
    # How large is it really? The model's height beside a person's, drawn small in the corner
    tall = float(g["high"][2] - g["low"][2]); unit = 78 / max(tall, 1.75); x, y = sheet.width - 60, sheet.height - 10; m = max(2, 1.75 * unit); w = max(1, m * 0.13)
    pen.ellipse((x - w * 0.75, y - m, x + w * 0.75, y - m * 0.86), fill=(150, 160, 180)); pen.rounded_rectangle((x - w, y - m * 0.84, x + w, y), max(1, int(w * 0.7)), fill=(150, 160, 180))
    pen.rectangle((x + 20, y - max(1, tall * unit), x + 30, y), fill=(255, 209, 102)); pen.text((x - 190, y - 20), f"a person beside {long_(tall)}", fill=(200, 208, 220), font_size=15)
    x = 10
    for word, c in (("seen from behind", (243, 47, 47)), ("open edge", (255, 225, 0)), ("two in one place", (237, 63, 237)), ("touches nothing", (0, 203, 243))): pen.rectangle((x, cell * 2 + 9, x + 14, cell * 2 + 23), fill=c); pen.text((x + 20, cell * 2 + 7), word, fill=(200, 208, 220), font_size=15); x += 175
    pen.text((10, cell * 2 + 32), title, fill=(255, 255, 255), font_size=16); sheet.save(out)


def options(argv):
    o = dict(kind="prop", tall=None, triangles=None, closed=False, only=None); rest = []; it = iter(argv)
    for a in it:
        if a == "--closed": o["closed"] = True
        elif a in ("--tall", "--triangles", "--kind", "--only"):
            v = next(it, None) or sys.exit(f"{a} needs a value"); o[a[2:]] = float(v) if a == "--tall" else int(v) if a == "--triangles" else v.split(",") if a == "--only" else v
        elif a.startswith("--"): sys.exit(f"I do not know {a}\n\n{__doc__}")
        else: rest.append(a)
    if o["kind"] not in KINDS: sys.exit(f"--kind is one of {', '.join(KINDS)}")
    if o["only"] and set(o["only"]) - set(ALL): sys.exit(f"--only knows {', '.join(ALL)}")
    return rest, o


def report(path, out, o):
    if not os.path.isfile(path): sys.exit(f"There is no file {path}")
    name = os.path.splitext(os.path.basename(path))[0]; objects = load(path)
    if not objects: sys.exit("There is no visible model in this file")
    lines, facts, g, marks = check(objects, name, **o, bare=path.lower().endswith(".stl")); faults = sum(k == "MEND" for k, _, _ in lines); os.makedirs(out, exist_ok=True)
    title = f"{name}: {long_(facts['height'])} high, {facts['triangles']} triangles, {facts['parts']} parts, {facts['materials']} materials. {faults} to mend."
    with quiet(): pictures(g, marks, os.path.join(out, name + ".png"), title)
    json.dump(dict(facts, lines=[dict(kind=k, check=w, text=t) for k, w, t in lines]), open(os.path.join(out, name + ".json"), "w"), indent=1)
    print(title); [print(f"{k} {w}: {t}") for k, w, t in lines]; print(f"Now open {os.path.join(out, name + '.png')}")
    return faults


if __name__ == "__main__":
    rest, o = options(sys.argv[1:])
    if len(rest) != 2: sys.exit(__doc__)
    sys.exit(1 if report(*rest, o) else 0)
