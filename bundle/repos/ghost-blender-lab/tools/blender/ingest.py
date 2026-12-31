"""Import an outside model (an AI generator such as Scenario, another tool, an artist) and make it game-ready.

The idea comes from Scenario for Blender's mesh application (real-world size, a face limit, placement that fits a
target size); here it is free, local and deterministic, and no code was copied from that project.

asset.json for an import:
{
  "kind": "import",
  "name": "SM_LumpyRock",
  "output": "assets/lumpy-rock.glb",
  "source": {"file": "source.glb", "sha256": "...", "made_with": "...", "licence": "...", "author": "..."},
  "fit": {"axis": "z", "meters": 0.9},        # scale uniformly so this dimension has this size (x, y, z or "largest")
  "decimate": true,                           # over the triangle budget: reduce to it (false: fail instead)
  "budget": {"tris": 1500, "materials": 1, "textures": 0, "kb": 120}
}
Steps: import, refuse rigs and animation (static models only), keep meshes, bake every transform, join into one
object, merge duplicate vertices and make normals consistent, add box UVs when there are none, scale to fit,
put the origin at the bottom centre, then reduce triangles to the budget.
"""
import hashlib
import os

import bpy  # first: with the PyPI bpy module, bmesh and mathutils exist only after bpy
import bmesh  # noqa: E402
from mathutils import Matrix, Vector

import shapes

FORMATS = (".glb", ".gltf", ".fbx", ".obj")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def check_record(spec, folder):
    """The source must be recorded: where it came from and under which licence. Returns [(check, result, detail)]."""
    src = spec.get("source") or {}
    out = []
    missing = [k for k in ("file", "made_with", "licence") if not str(src.get(k, "")).strip()]
    out.append(("source recorded", "failed" if missing else "passed",
                f"asset.json source is missing {missing}" if missing
                else f"{src['file']}: made with {src['made_with']}; licence {src['licence']}"))
    path = os.path.join(folder, src.get("file", ""))
    if not src.get("file") or not os.path.isfile(path):
        out.append(("source file", "failed", f"{src.get('file')!r} not found in {os.path.basename(folder)}/"))
        return out
    if os.path.splitext(path)[1].lower() not in FORMATS:
        out.append(("source file", "failed", f"{os.path.basename(path)}: only {FORMATS} are imported"))
        return out
    digest = sha256(path)
    if src.get("sha256") and src["sha256"] != digest:
        out.append(("source file", "failed", f"{src['file']} changed: sha256 {digest[:12]}..., asset.json pins {src['sha256'][:12]}..."))
    else:
        out.append(("source file", "passed" if src.get("sha256") else "failed",
                    f"{src['file']} sha256 {digest[:12]}..." + ("" if src.get("sha256") else f": pin it in asset.json as \"sha256\": \"{digest}\"")))
    return out


def _import(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path)


def _tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def build(spec, folder):
    """Import and clean the source in the current (empty) scene. Returns (names, notes, checks)."""
    checks, notes = [], {}
    path = os.path.join(folder, spec["source"]["file"])
    _import(path)
    objs = list(bpy.context.scene.objects)
    rigs = [o.name for o in objs if o.type == "ARMATURE"]
    anims = [a.name for a in bpy.data.actions]
    checks.append(("static model", "failed" if rigs or anims else "passed",
                   f"rigs {rigs}, animations {anims}: only static models are imported for now" if rigs or anims
                   else f"{len(objs)} imported object(s), no rig, no animation"))
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        raise ValueError(f"{os.path.basename(path)} has no mesh")
    dropped = sorted(o.name for o in objs if o.type != "MESH")
    # Bake every transform (parents included) into the vertices, then drop everything that is not a mesh.
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()  # shared mesh data must not be transformed twice
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    for o in objs:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    # Join into one object with bmesh (no operator context needed), keeping every material slot.
    target = meshes[0]
    bm = bmesh.new()
    slots = []
    for o in meshes:
        offset = len(slots)
        slots += list(o.data.materials)
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        for f in tmp.faces:
            f.material_index += offset
        uv_names = [l.name for l in o.data.uv_layers]
        tmp.to_mesh(o.data)
        tmp.free()
        bm.from_mesh(o.data)
        notes.setdefault("uv_layers", uv_names)
    for o in meshes[1:]:
        bpy.data.objects.remove(o, do_unlink=True)
    before_v = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    notes["merged_vertices"] = before_v - len(bm.verts)
    if not bm.loops.layers.uv:
        shapes.box_uv(bm)
        notes["uv"] = "the source had none: box-projected UVs added"
    mesh = bpy.data.meshes.new(spec["name"])
    bm.to_mesh(mesh)
    bm.free()
    unique = []
    for m in slots:
        if m is not None and m not in unique:
            unique.append(m)
    for m in unique:
        mesh.materials.append(m)
    # Remap material indices from the per-object slot list to the de-duplicated list.
    remap = [unique.index(m) if m in unique else 0 for m in slots] or [0]
    for poly in mesh.polygons:
        poly.material_index = remap[poly.material_index] if poly.material_index < len(remap) else 0
    target.data = mesh
    target.name = spec["name"]

    # Fit: one uniform scale so the chosen dimension has the brief's size; origin at the bottom centre.
    co = [v.co.copy() for v in mesh.vertices]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    size = hi - lo
    fit = spec.get("fit", {"axis": "largest", "meters": 1.0})
    axis = fit.get("axis", "largest")
    current = max(size) if axis == "largest" else size["xyz".index(axis)]
    scale = fit["meters"] / current if current > 0 else 1.0
    centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    mesh.transform(Matrix.Scale(scale, 4) @ Matrix.Translation(-centre))
    notes["source_size_m"] = [round(v, 4) for v in size]
    notes["scale"] = round(scale, 6)
    notes["moved_by_m"] = [round(-v, 4) for v in centre]

    # Face limit: reduce to the budget with a Decimate (collapse) modifier, applied through the evaluated mesh.
    tris = _tris(target)
    notes["source_tris"] = tris
    budget = spec["budget"]["tris"]
    if tris > budget and spec.get("decimate", True):
        mod = target.modifiers.new("FaceLimit", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = budget * 0.97 / tris
        deps = bpy.context.evaluated_depsgraph_get()
        reduced = bpy.data.meshes.new_from_object(target.evaluated_get(deps))
        target.modifiers.clear()
        old = target.data
        target.data = reduced
        reduced.name = spec["name"]
        bpy.data.meshes.remove(old)
        notes["decimated_to"] = _tris(target)
        # Reducing moves vertices a little: fit and ground again so size and origin stay exact.
        co = [v.co.copy() for v in target.data.vertices]
        lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        now = max(hi - lo) if axis == "largest" else (hi - lo)["xyz".index(axis)]
        target.data.transform(Matrix.Scale(fit["meters"] / now, 4)
                              @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    checks.append(("fitted", "passed",
                   f"source {notes['source_size_m']} m, scaled x{notes['scale']} so {axis} = {fit['meters']} m, origin moved by {notes['moved_by_m']} m; "
                   "orientation kept as the source has it (check the review images)"
                   + (f"; dropped non-mesh objects {dropped}" if dropped else "")
                   + (f"; {notes['uv']}" if "uv" in notes else "")
                   + (f"; merged {notes['merged_vertices']} duplicate vertices" if notes["merged_vertices"] else "")))
    if "decimated_to" in notes:
        checks.append(("face limit", "passed", f"{tris} -> {notes['decimated_to']} triangles (budget {budget})"))
    elif tris > budget:
        checks.append(("face limit", "failed", f"{tris} triangles, budget {budget}, and decimate is off"))
    return [target.name], notes, checks
