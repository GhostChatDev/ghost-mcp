"""CH_Scout: an original blocky low-poly character, rigged (8 bones) with three looping clips: Idle (2 s),
Walk (1 s) and Run (2/3 s) at 24 fps. Faces -Y in Blender, which is +Z in glTF and three.js.

Every body part is a box bound to one bone (rigid skinning, one influence per vertex): simple, cheap, and it never
smears. The armature is left with no action assigned, so the rest pose is the bind pose; each clip is its own
action, kept with a fake user, and exported as its own glTF animation. Called by tools/blender/make_asset.py.
"""
import math

import bpy  # first: with the PyPI bpy module, bmesh exists only after bpy
import bmesh  # noqa: E402

NAME = "CH_Scout"
RIG = "RIG_Scout"
FPS = 24
COLOURS = {"body": "#2F6FDE", "skin": "#F2C9A0", "dark": "#1E2A3A"}

# Bones: name, head (x, y, z), tail, parent. Legs and arms point down, so a rotation about X swings them.
BONES = [
    ("hips", (0, 0, 0.50), (0, 0, 0.62), None),
    ("spine", (0, 0, 0.62), (0, 0, 0.96), "hips"),
    ("head", (0, 0, 0.96), (0, 0, 1.20), "spine"),
    ("arm.L", (0.22, 0, 0.92), (0.22, 0, 0.60), "spine"),
    ("arm.R", (-0.22, 0, 0.92), (-0.22, 0, 0.60), "spine"),
    ("leg.L", (0.09, 0, 0.52), (0.09, 0, 0.27), "hips"),
    ("shin.L", (0.09, 0, 0.27), (0.09, 0, 0.02), "leg.L"),
    ("leg.R", (-0.09, 0, 0.52), (-0.09, 0, 0.27), "hips"),
]
BONES.append(("shin.R", (-0.09, 0, 0.27), (-0.09, 0, 0.02), "leg.R"))
# Boxes: bone, centre, size, material index (0 body, 1 skin, 2 dark).
PARTS = [   # neighbouring boxes overlap a little: nothing floats, and no two faces sit back to back
    ("spine", (0, 0, 0.76), (0.36, 0.2, 0.42), 0),
    ("head", (0, 0, 1.08), (0.24, 0.24, 0.24), 1),
    ("head", (0, -0.125, 1.10), (0.16, 0.02, 0.05), 2),          # a visor, so you can see which way it faces
    ("arm.L", (0.22, 0, 0.77), (0.09, 0.09, 0.32), 0),
    ("arm.L", (0.22, 0, 0.59), (0.08, 0.08, 0.08), 1),
    ("arm.R", (-0.22, 0, 0.77), (0.09, 0.09, 0.32), 0),
    ("arm.R", (-0.22, 0, 0.59), (0.08, 0.08, 0.08), 1),
    ("leg.L", (0.09, 0, 0.42), (0.11, 0.11, 0.28), 2),
    ("shin.L", (0.09, -0.02, 0.145), (0.105, 0.15, 0.29), 2),
    ("leg.R", (-0.09, 0, 0.42), (0.11, 0.11, 0.28), 2),
    ("shin.R", (-0.09, -0.02, 0.145), (0.105, 0.15, 0.29), 2),
]
# Clips: name -> frames, and a pose(u) for u in [0, 1]: {bone: ((rx, ry, rz) degrees, (x, y, z) offset)}.
# pose(1) must equal pose(0) for a clean loop; the pipeline checks it.
def idle(u):
    s = math.sin(2 * math.pi * u)
    return {"hips": ((0, 0, 0), (0, 0, -0.006 * (1 - math.cos(2 * math.pi * u)))), "head": ((3 * s, 0, 0), (0, 0, 0)),
            "arm.L": ((2 * s, 0, 3), (0, 0, 0)), "arm.R": ((2 * s, 0, -3), (0, 0, 0))}


def stride(swing, knee, arms, bob, lean):
    def pose(u):
        s, b = math.sin(2 * math.pi * u), 0.5 * (1 - math.cos(4 * math.pi * u))
        return {"hips": ((0, 0, 0), (0, 0, bob * b)), "spine": ((-lean, 0, 0), (0, 0, 0)),
                "leg.L": ((swing * s, 0, 0), (0, 0, 0)), "leg.R": ((-swing * s, 0, 0), (0, 0, 0)),
                "shin.L": ((knee * max(0, -s), 0, 0), (0, 0, 0)), "shin.R": ((knee * max(0, s), 0, 0), (0, 0, 0)),
                "arm.L": ((-arms * s, 0, 4), (0, 0, 0)), "arm.R": ((arms * s, 0, -4), (0, 0, 0))}
    return pose


CLIPS = [("Idle", 48, idle), ("Walk", 24, stride(28, 35, 22, 0.02, 4)), ("Run", 16, stride(48, 70, 45, 0.04, 14))]


def srgb(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1.0,)


def material(name, hex_colour):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb(hex_colour)
    bsdf.inputs["Roughness"].default_value = 0.6
    m.diffuse_color = srgb(hex_colour)
    return m


def build():
    scene = bpy.context.scene
    scene.render.fps = FPS
    # Armature.
    arm = bpy.data.armatures.new(RIG)
    rig = bpy.data.objects.new(RIG, arm)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, tail, parent in BONES:
        b = arm.edit_bones.new(name)
        b.head, b.tail, b.roll = head, tail, 0
        if parent:
            b.parent = arm.edit_bones[parent]
            b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")

    # Mesh: one box per part, each vertex in its bone's group with weight 1.
    bm = bmesh.new()
    owner = []
    for bone, (cx, cy, cz), (sx, sy, sz), mat in PARTS:
        made = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in made:
            v.co.x, v.co.y, v.co.z = cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz
        faces = {f for v in made for f in v.link_faces}
        for f in faces:
            f.material_index = mat
        owner += [(v, bone) for v in made]
    bm.verts.index_update()
    index_of = {v: v.index for v, _ in owner}
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        a, b = [(1, 2), (0, 2), (0, 1)][max(range(3), key=lambda k: abs(n[k]))]
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co[a], loop.vert.co[b])
    mesh = bpy.data.meshes.new(NAME)
    bm.to_mesh(mesh)
    bm.free()
    for key in ("body", "skin", "dark"):
        mesh.materials.append(material(f"M_Scout_{key.title()}", COLOURS[key]))
    ob = bpy.data.objects.new(NAME, mesh)
    scene.collection.objects.link(ob)
    groups = {name: ob.vertex_groups.new(name=name) for name, *_ in BONES}
    for v, bone in owner:
        groups[bone].add([index_of[v]], 1.0, "REPLACE")
    # Bound by the Armature modifier only, not parented: glTF wants a skinned mesh at the root of the scene.
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = rig

    # Clips: linear keys every 2 frames from frame 0 to the last frame (= the first pose again).
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    rig.animation_data_create()
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    for clip, frames, pose in CLIPS:
        act = bpy.data.actions.new(clip)
        act.use_fake_user = True
        rig.animation_data.action = act
        for f in list(range(0, frames, 2)) + [frames]:
            p = pose(f / frames)              # u = 1 at the last key: a good cycle is back where it started
            for pb in rig.pose.bones:
                rot, off = p.get(pb.name, ((0, 0, 0), (0, 0, 0)))
                pb.rotation_euler = tuple(math.radians(d) for d in rot)
                pb.location = off_in_bone(pb, off)
                pb.keyframe_insert("rotation_euler", frame=f)
                pb.keyframe_insert("location", frame=f)
    rig.animation_data.action = None          # rest pose = bind pose
    for pb in rig.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    scene.frame_start, scene.frame_end = 0, max(f for _, f, _ in CLIPS)
    scene.frame_set(0)
    return [RIG, NAME]


def off_in_bone(pb, off):
    # Pose-bone location is in the bone's own axes; turn an armature-space offset into them.
    m = pb.bone.matrix_local.to_3x3().inverted()
    from mathutils import Vector
    return m @ Vector(off)
