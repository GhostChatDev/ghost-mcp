"""Small mesh helpers shared by the blockout builder and the import step. Units: metres, Blender Z-up."""
import math

import bpy  # first: with the PyPI bpy module, bmesh and mathutils exist only after bpy
import bmesh  # noqa: E402


def box(bm, x0, x1, y0, y1, z0, z1, mat=0):
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for idx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in idx]).material_index = mat


def ramp(bm, x0, x1, y0, y1, z0, z1, mat=0):
    """A wedge rising along +Y: height z0 at y0, z1 at y1."""
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x1, y1, z1), (x0, y1, z1)]]
    for idx in [(0, 3, 2, 1), (0, 1, 4, 5), (2, 3, 5, 4), (1, 2, 4), (0, 5, 3)]:
        bm.faces.new([v[i] for i in idx]).material_index = mat


def cylinder(bm, cx, cy, radius, z0, z1, segments=12, mat=0):
    bottom = [bm.verts.new((cx + radius * math.cos(2 * math.pi * i / segments),
                            cy + radius * math.sin(2 * math.pi * i / segments), z0)) for i in range(segments)]
    top = [bm.verts.new((v.co.x, v.co.y, z1)) for v in bottom]
    bm.faces.new(list(reversed(bottom))).material_index = mat
    bm.faces.new(top).material_index = mat
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new([bottom[i], bottom[j], top[j], top[i]]).material_index = mat


def box_uv(bm, name="UVMap"):
    """Box-projected UVs, 1 UV unit = 1 m. Enough for flat colours and for adding a tiling texture later."""
    uv = bm.loops.layers.uv.get(name) or bm.loops.layers.uv.new(name)
    bm.normal_update()
    for face in bm.faces:
        n = face.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][axis]
        for loop in face.loops:
            loop[uv].uv = (loop.vert.co[a], loop.vert.co[b])


def srgb_to_linear(hex_colour):
    c = [int(hex_colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4  # noqa: E731
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def flat_material(name, hex_colour, roughness=0.9):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = srgb_to_linear(hex_colour)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    m.diffuse_color = rgba
    return m


def mesh_object(name, bm, materials):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    box_uv(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob
