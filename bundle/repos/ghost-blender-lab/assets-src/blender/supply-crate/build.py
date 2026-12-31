"""SM_SupplyCrate: an original low-poly supply crate, built from boxes so it can be remade exactly.

Called by tools/blender/make_asset.py, which gives it an empty scene. Units: metres, Blender Z-up.
The origin is the bottom centre, so the crate sits on the ground at height 0.
"""
import bmesh
import bpy

NAME = "SM_SupplyCrate"
WOOD = (0.725, 0.510, 0.294, 1.0)   # #B9824B, the planks (sRGB values; converted to linear below)
TRIM = (0.353, 0.231, 0.133, 1.0)   # #5A3B22, posts and rails


def _linear(c):
    # Blender colours are linear; the hex values in ASSET.md are sRGB.
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4  # noqa: E731
    return (f(c[0]), f(c[1]), f(c[2]), c[3])


def _material(name, rgba):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = _linear(rgba)
    bsdf.inputs["Roughness"].default_value = 0.85
    m.diffuse_color = _linear(rgba)  # the viewport / Workbench colour
    return m


def _box(bm, x0, x1, y0, y1, z0, z1, mat_index):
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for idx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in idx]).material_index = mat_index


def build():
    bm = bmesh.new()
    # Body: the planked box, slightly smaller than the frame so no faces are shared (no z-fighting).
    _box(bm, -0.38, 0.38, -0.38, 0.38, 0.02, 0.78, 0)
    # Four corner posts, full height, sticking out 3 cm past the body.
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = 0.36 * sx, 0.36 * sy
            _box(bm, cx - 0.05, cx + 0.05, cy - 0.05, cy + 0.05, 0.0, 0.8, 1)
    # Two rails on each side, standing 2.5 cm proud of the planks and ending 2 cm inside the posts
    # (embedded, never touching face to face).
    for z0, z1 in ((0.06, 0.16), (0.64, 0.74)):
        for s in (-1, 1):
            _box(bm, 0.39 * s - 0.015, 0.39 * s + 0.015, -0.33, 0.33, z0, z1, 1)   # +-X sides
            _box(bm, -0.33, 0.33, 0.39 * s - 0.015, 0.39 * s + 0.015, z0, z1, 1)   # +-Y sides
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Box-projected UVs (1 unit = 1 m of texture): flat colours need none, but a game asset always ships a UV map
    # so a texture can be added later without remodelling. Upstream qa_check fails a game asset without one.
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][axis]
        for loop in face.loops:
            loop[uv].uv = (loop.vert.co[a], loop.vert.co[b])
    mesh = bpy.data.meshes.new(NAME)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(_material("M_CrateWood", WOOD))
    mesh.materials.append(_material("M_CrateTrim", TRIM))
    ob = bpy.data.objects.new(NAME, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return [ob.name]
