"""Used by rig_moves.py: reads the finished .glb again, checks it, and takes pictures of every move out of that file."""
import json, math, os, struct
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

SOLE = {"heel": Vector((0, 0.075, -0.09)), "ball": Vector((0, -0.11, -0.09))}


def open_again(path):
    """The file as another program would open it. Gives the skeleton and its moves by name."""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
    bpy.ops.import_scene.gltf(filepath=path, disable_bone_shape=True)
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE"); data = rig.animation_data
    for t in list(data.nla_tracks): data.nla_tracks.remove(t)
    return rig, {a.name: a for a in bpy.data.actions}


def play(rig, action, frame):
    rig.animation_data.action = action
    if rig.animation_data.action_slot is None: rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(frame), subframe=float(frame % 1)); bpy.context.view_layer.update()


def soles(rig):
    """Where heel and ball of both feet are now."""
    out = {}
    for side in ("Left", "Right"):
        b = rig.pose.bones[side + "Foot"]; turn = b.matrix @ b.bone.matrix_local.inverted()                # from the place at rest to the place now
        for n, v in SOLE.items(): out[side, n] = rig.matrix_world @ turn @ (b.bone.head_local + v)
    return out


def check(path, length, fps, bones, stride):
    raw = open(path, "rb").read(); doc = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]]); bad = []
    have = {a["name"]: max(doc["accessors"][s["input"]]["max"][0] for s in a["samplers"]) for a in doc.get("animations", [])}
    if set(have) != set(length): bad.append(f"moves in the file: {sorted(have)}, wanted: {sorted(length)}")
    for n in set(have) & set(length):
        if abs(have[n] - length[n] / fps) > 0.002: bad.append(f"{n} lasts {have[n]:.3f} s, wanted {length[n] / fps:.3f}")
    joints = {doc["nodes"][j]["name"] for j in doc["skins"][0]["joints"]}
    if joints != bones: bad.append(f"bones differ: {sorted(joints ^ bones)}")
    tris = sum(doc["accessors"][p["indices"]]["count"] // 3 for m in doc["meshes"] for p in m["primitives"])
    import rig_moves
    with rig_moves.quiet(): rig, moves = open_again(path)
    many = length["walk-loop"]; ground = stride / many; worst = deepest = 0; stands = 0
    play(rig, moves["walk-loop"], 0); old = first = soles(rig)
    for f in range(1, many + 1):
        play(rig, moves["walk-loop"], f); now = soles(rig)
        for side in ("Left", "Right"):
            n = min(("heel", "ball"), key=lambda n: old[side, n].z + now[side, n].z)                   # the lower spot of the sole carries
            deepest = min(deepest, now[side, n].z)
            if old[side, n].z < 0.004 and now[side, n].z < 0.004: stands += 1; worst = max(worst, abs((now[side, n].y - old[side, n].y) - ground))
        old = now
    jump = max((old[k] - first[k]).length for k in old)
    if worst > 0.002: bad.append(f"a standing foot slides {worst * 1000:.1f} mm in one frame")
    if stands < many * 1.1: bad.append(f"feet stand in only {stands} of {many * 2} pictures")
    if deepest < -0.012: bad.append(f"a foot goes {-deepest * 1000:.0f} mm into the floor")
    if jump > 0.001: bad.append(f"the walk jumps {jump * 1000:.1f} mm where it starts again")
    print(f"{'BAD ' if bad else 'OK  '} {os.path.basename(path)}: " + ", ".join(f"{n} {have[n]:.2f} s" for n in sorted(have)) + f"; {len(joints)} bones, {tris} triangles, {len(raw) // 1024} kB")
    print(f"     a standing foot slides at most {worst * 1000:.2f} mm in a frame, deepest {-deepest * 1000:.1f} mm, seam {jump * 1000:.2f} mm")
    for b in bad: print("     " + b)
    return not bad


def film(path, out, length, hit, stride, wide=250, high=230, tall=2.15, many=8):
    rig, moves = open_again(path); scene = bpy.context.scene; r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "CYCLES", wide, high, True
    r.threads_mode, r.threads, r.use_persistent_data = "FIXED", 2, True
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 10, False, 2; scene.view_settings.view_transform = "Standard"
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye")); eye.data.type, eye.data.ortho_scale = "ORTHO", tall * max(wide, high) / high; scene.collection.objects.link(eye); scene.camera = eye
    a, b = math.radians(-66), math.radians(8); eye.rotation_euler = (math.pi / 2 - b, 0, a)                 # from its right side: it looks to the right of the picture
    eye.location = Vector((0, -0.12, 0.95)) + Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * 8
    scene.world = bpy.data.worlds.new("w")
    if not scene.world.node_tree: scene.world.use_nodes = True
    s = scene.world.node_tree.nodes["Background"].inputs; s[0].default_value, s[1].default_value = (0.72, 0.8, 1, 1), 0.6
    for turn, power in (((-45, -35, 0), 3.0), ((-15, 150, 0), 1.6)):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy, sun.data.angle = power, 0.1
        sun.rotation_euler = [math.radians(v) for v in turn]; sun.parent = eye; scene.collection.objects.link(sun)
    sheet = Image.new("RGB", (wide * many, high * len(length)), "#3a4050"); pen = ImageDraw.Draw(sheet); unit = high / tall; ahead = unit * abs(math.sin(a))
    floor = high / 2 + unit * 0.95 * math.cos(b)
    for row, (name, last) in enumerate(length.items()):
        frames = [last * i / many for i in range(many)] if name != "attack" else [0, 6, 10, hit[0], (hit[0] + hit[1]) // 2, hit[1], 23, 31]; pics = []
        for i, f in enumerate(frames):
            play(rig, moves[name], f); r.filepath = os.path.join(out, "one.png"); bpy.ops.render.render(write_still=True); shot = Image.open(r.filepath).convert("RGBA")
            pic = Image.new("RGB", (wide, high), "#3a4050"); p = ImageDraw.Draw(pic); p.rectangle((0, floor, wide, high), fill="#2c313e")
            gone = stride * f / last if name == "walk-loop" else 0                                     # the marks run back as the floor does: a foot must stay on its mark
            for k in range(-4, 12): x = wide / 2 + (k * stride / 4 - gone - 0.12) * ahead; p.polygon(((x, floor + 4), (x + 5, floor + 12), (x - 5, floor + 12)), fill="#e9b949" if k % 4 == 0 else "#667088")
            pic.paste(shot, (0, 0), shot); p.text((6, 5), f"{name}  {f:.0f}", fill="#ff8a70" if name == "attack" and hit[0] <= f <= hit[1] else "#aeb8cc"); pics.append(pic); sheet.paste(pic, (i * wide, row * high))
        if name != "idle-loop":
            times = [round(last / many * 1000 / 60)] * many if name != "attack" else [100, 70, 60, 30, 30, 90, 130, 120]
            pics[0].save(os.path.join(out, name.split("-")[0] + ".gif"), save_all=True, append_images=pics[1:], duration=times, loop=0)
    os.remove(os.path.join(out, "one.png")); sheet.save(os.path.join(out, "moves.png"))
