"""SM_SpinGem: an original low-poly gem pickup with a looping "Idle" animation (spin and bob), 2 s at 24 fps.

Object animation (keyframes on the object), not a rig: the glTF carries one clip named Idle that a game plays with
three.js AnimationMixer. Called by tools/blender/make_asset.py in an empty scene.
"""
import math

import bpy  # first: with the PyPI bpy module, bmesh exists only after bpy
import bmesh  # noqa: E402

NAME = "SM_SpinGem"
FPS = 24
LOOP_FRAMES = 48           # 2 s
HEIGHT = 0.6               # sets how long the point below the crown is; the gem is 0.48 m tall. It bobs up to 6 cm
COLOURS = {"top": "#7FE3F0", "bottom": "#2BA7C4"}


def srgb(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1.0,)


def material(name, hex_colour):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb(hex_colour)
    bsdf.inputs["Roughness"].default_value = 0.35
    m.diffuse_color = srgb(hex_colour)
    return m


def build():
    bm = bmesh.new()
    sides, r, crown = 8, 0.22, 0.12
    ring = [bm.verts.new((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), crown)) for i in range(sides)]
    table = [bm.verts.new((r * 0.55 * math.cos(2 * math.pi * (i + 0.5) / sides), r * 0.55 * math.sin(2 * math.pi * (i + 0.5) / sides), crown + 0.1)) for i in range(sides)]
    tip = bm.verts.new((0, 0, crown - (HEIGHT - 0.22)))  # the point at the bottom
    top = bm.verts.new((0, 0, crown + 0.1))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new([ring[i], ring[j], table[i]]).material_index = 0
        bm.faces.new([table[i], ring[j], table[j]]).material_index = 0
        bm.faces.new([table[i], table[j], top]).material_index = 0
        bm.faces.new([ring[j], ring[i], tip]).material_index = 1
    # Put the lowest point at z = 0 (the origin at the bottom), then the animation lifts it.
    low = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= low
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        a, b = [(1, 2), (0, 2), (0, 1)][max(range(3), key=lambda k: abs(n[k]))]
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co[a], loop.vert.co[b])
    mesh = bpy.data.meshes.new(NAME)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material("M_GemTop", COLOURS["top"]))
    mesh.materials.append(material("M_GemBottom", COLOURS["bottom"]))
    ob = bpy.data.objects.new(NAME, mesh)
    bpy.context.scene.collection.objects.link(ob)

    # The loop: a full turn and one bob up and down, ending exactly where it starts (it loops without a jump).
    scene = bpy.context.scene
    scene.render.fps = FPS
    # Linear keys: a constant spin, with no ease at the seam of the loop. Set before the keys are made, which works
    # with Blender 5's layered actions too (they have no action.fcurves to edit afterwards).
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    # Frames 0..48: glTF times a key at frame/fps, so starting at frame 1 made a 2.04 s clip with a one-frame hitch.
    scene.frame_start, scene.frame_end = 0, LOOP_FRAMES
    for f in range(0, 1 + LOOP_FRAMES, 6):
        u = f / LOOP_FRAMES
        ob.location = (0, 0, 0.03 * (1 - math.cos(2 * math.pi * u)))  # rests on the ground at the start
        ob.rotation_euler = (0, 0, 2 * math.pi * u)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", frame=f)
    ob.animation_data.action.name = "Idle"
    scene.frame_set(0)
    return [ob.name]
