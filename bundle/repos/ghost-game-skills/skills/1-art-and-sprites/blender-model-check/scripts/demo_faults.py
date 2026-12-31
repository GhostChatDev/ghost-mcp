#!/usr/bin/env python3.13
"""Builds a small lantern post twice, sound.glb and spoiled.glb with eight planted faults:  python3.13 demo_faults.py OUT"""
import os, sys
from check_model import bpy, quiet
import bmesh
from mathutils import Matrix, Vector


def part(name, colour, build, at=(0, 0, 0), smooth=False):
    b = bmesh.new(); build(b); mesh = bpy.data.meshes.new(name); b.to_mesh(mesh); b.free(); o = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(o); o.location = at
    if colour:
        m = bpy.data.materials.get(str(colour)) or bpy.data.materials.new(str(colour)); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (*colour, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8; mesh.materials.append(m)
    if smooth: mesh.shade_smooth(); mesh.set_sharp_from_angle(angle=0.6)
    return o


def box(x, y, z, up=0): return lambda b: (bmesh.ops.create_cube(b, size=1), bmesh.ops.transform(b, matrix=Matrix.Translation((0, 0, up)) @ Matrix.Diagonal((x, y, z, 1)), verts=b.verts))
def cone(r1, r2, h, n=10, caps=True): return lambda b: (bmesh.ops.create_cone(b, cap_ends=caps, segments=n, radius1=r1, radius2=r2, depth=h), bmesh.ops.translate(b, vec=(0, 0, h / 2), verts=b.verts))


def build(path, spoiled):
    with quiet(): bpy.ops.wm.read_factory_settings(use_empty=True)
    wood, iron, glow, green = (0.42, 0.2, 0.08), (0.12, 0.14, 0.2), (1, 0.6, 0.12), (0.15, 0.4, 0.16)
    part("Stone", (0.4, 0.42, 0.46), cone(0.3, 0.22, 0.25, 8)); post = part("Post", wood, box(0.13, 0.13, 1.7, 0.85), (0, 0, 0.12)); arm = part("Arm", wood, box(0.62, 0.09, 0.09), (0.24, 0, 1.68))
    part("Hook", iron, box(0.025, 0.025, 0.16), (0.46, 0, 1.58)); lamp = part("Lamp", glow, cone(0.1, 0.12, 0.24, 8), (0.46, 0, 1.28), True); part("Hat", iron, cone(0.17, 0.02, 0.12, 8), (0.46, 0, 1.51)); part("Foot", iron, cone(0.13, 0.13, 0.03, 8), (0.46, 0, 1.26))
    part("Bush", green, lambda b: bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.2), (-0.2, -0.12, 0.2), True); sign = part("Sign", wood, box(0.42, 0.04, 0.2), (0.1, -0.08, 1.2))
    if spoiled:
        bird = part("Bird", None, lambda b: bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.08), (0.05, 0, 1.95))                    # floats, no material
        plate = part("Plate.001", (0.85, 0.8, 0.6), box(0.3, 0.02, 0.12), (0.1, -0.09, 1.2))                                              # its front lies in the sign's front
        hat = bpy.data.objects["Hat"]; hat.data.flip_normals()                                                                             # inside out
        b = bmesh.new(); b.from_mesh(lamp.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[max(b.faces, key=lambda f: f.calc_center_median().x)], context="FACES_ONLY"); b.to_mesh(lamp.data); b.free()  # a pane is missing
        arm.scale = (-1, 1, 1); post.scale = (1, 1, 1); bush = bpy.data.objects["Bush"]; bush.data.transform(Matrix.Diagonal((0.5, 0.5, 0.5, 1))); bush.scale = (2, 2, 2)  # mirrored, and a size left on
        top = bpy.data.objects.new("Room", None); bpy.context.scene.collection.objects.link(top)
        for o in list(bpy.context.scene.objects):
            if o is not top: o.location = o.location + Vector((0, 0, 0.3))                                                                 # stands in the air
        for o in list(bpy.context.scene.objects):
            if o is not top: o.location *= 100; o.data.transform(Matrix.Scale(100, 4))                                                     # made in centimetres
        bpy.data.objects.remove(top)
    with quiet(): bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format="GLB", export_yup=True)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) == 2 else sys.exit(__doc__); os.makedirs(out, exist_ok=True)
    for n in ("sound", "spoiled"): build(os.path.join(out, n + ".glb"), n == "spoiled"); print(os.path.join(out, n + ".glb"))
