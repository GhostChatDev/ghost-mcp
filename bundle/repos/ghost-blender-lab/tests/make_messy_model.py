"""Write a deliberately messy outside model, the way AI generators and downloads often arrive:
wrong scale (centimetres), far from the origin, rotated under a parent, two loose parts, too many triangles,
no UVs, plus a camera and a light that a game does not want.

    python tests/make_messy_model.py OUT.glb [--seed 3]

The shape follows the seed, but the file bytes can differ between runs, so a committed copy is pinned by
SHA-256 in its asset.json. It made assets-src/blender/lumpy-rock/source.glb, and tests/run_tests.py uses it.
"""
import math
import sys

import bpy  # first: with the PyPI bpy module, bmesh and mathutils exist only after bpy
import bmesh  # noqa: E402
from mathutils import Vector, noise  # noqa: E402


def lumpy(name, radius, seed, segments):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=radius, calc_uvs=False)
    for v in bm.verts:
        n = noise.noise(v.co * 1.3 + Vector((seed, seed * 2, seed * 3)))
        v.co *= 1.0 + 0.28 * n
        v.co.z *= 0.75
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main(out, seed=3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = bpy.data.materials.new("RockMat")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.32, 0.30, 0.28, 1)
    bsdf.inputs["Roughness"].default_value = 0.95
    parent = bpy.data.objects.new("GeneratedRoot", None)
    bpy.context.scene.collection.objects.link(parent)
    parent.location = (12, -7, 30)            # far from the origin
    parent.rotation_euler = (math.pi / 2, 0, 0.4)  # lying on its side, turned
    parent.scale = (37, 37, 37)               # centimetre-sized numbers
    rock = lumpy("Rock", 1.0, seed, 72)
    chip = lumpy("Chip", 0.32, seed + 5, 24)
    chip.location = (0.95, 0.2, -0.35)
    for ob in (rock, chip):
        ob.data.materials.append(mat)
        ob.parent = parent
    cam = bpy.data.objects.new("PreviewCamera", bpy.data.cameras.new("PreviewCamera"))
    light = bpy.data.objects.new("PreviewLight", bpy.data.lights.new("PreviewLight", "SUN"))
    for ob in (cam, light):
        bpy.context.scene.collection.objects.link(ob)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_cameras=True, export_lights=True,
                              export_yup=True, export_apply=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if bpy.app.binary_path and "--" in sys.argv else sys.argv[1:]
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 3
    main(args[0], seed)
