#!/usr/bin/env python3
"""Tests blender-model-check: python3.13 scripts/model-check-test.py
A sound model passes, eight planted faults are found, five are mended, a hinge and a figure's moves survive. Needs bpy (see the skill)."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); art = os.path.join(root, "skills/1-art-and-sprites"); tool = os.path.join(art, "blender-model-check/scripts")
place = os.environ.get("BLENDER_PATH") or os.path.expanduser("~/.local/share/remi-tools/blender-5.3.1")
if subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {place!r}); import bpy, PIL"], capture_output=True).returncode: print("NOT CHECKED: Blender as a Python module is not on this computer"); sys.exit(0)


def run(script, *args):
    r = subprocess.run([sys.executable, os.path.join(tool, script), *args], capture_output=True, text=True); assert "Traceback" not in r.stderr, r.stderr
    return r.returncode, r.stdout + r.stderr


FACTS = """
import sys; sys.path.insert(0, sys.argv[1]); from check_model import *; from mathutils import Matrix
objects = load(sys.argv[2]); g = gather(objects); moved = 0
for a in bpy.data.armatures: a.pose_position = "POSE"
for o in [o for o in bpy.data.objects if o.type == "ARMATURE" and o.animation_data]:
    for clip in bpy.data.actions:
        o.animation_data.action = clip; o.animation_data.action_slot = clip.slots[0]; spots = []
        for f in (2, 9): bpy.context.scene.frame_set(f); spots.append([b.matrix.translation.copy() for b in o.pose.bones])
        moved += max((x - y).length for x, y in zip(*spots)) > 0.02
print("FACTS" + json.dumps(dict(at={o.name: [round(v, 3) for v in o.matrix_world.translation] for o in bpy.data.objects}, high=round(float(g["high"][2]), 3), clips=len(bpy.data.actions), moved=moved)))
"""
def facts(path):
    r = subprocess.run([sys.executable, "-c", FACTS, tool, path], capture_output=True, text=True); assert "FACTS" in r.stdout, r.stderr
    return json.loads(r.stdout.split("FACTS")[1])


with tempfile.TemporaryDirectory(prefix="model check ") as tmp, ThreadPoolExecutor(3) as pool:
    make = lambda skill, script: subprocess.run([sys.executable, f"scripts/{script}", "demo", tmp], cwd=os.path.join(art, skill), capture_output=True, text=True, check=True)
    list(pool.map(lambda job: job(), [lambda: run("demo_faults.py", tmp), lambda: make("blender-python-models", "make_model.py"), lambda: make("blender-rig-and-moves", "rig_moves.py")]))
    p = lambda n: os.path.join(tmp, n)
    sound, spoiled, mended, chest, ranger, drake, small, none = pool.map(lambda job: run(*job), [
        ("check_model.py", p("sound.glb"), p("o"), "--tall", "1.82"), ("check_model.py", p("spoiled.glb"), p("o"), "--tall", "1.82", "--triangles", "300"),
        ("mend_model.py", p("spoiled.glb"), p("m/mended.glb"), "--tall", "1.82"), ("mend_model.py", p("chest.glb"), p("m/chest2.glb"), "--tall", "1.24"),
        ("mend_model.py", p("ranger.glb"), p("m/ranger2.glb"), "--kind", "character"), ("check_model.py", p("drake.glb"), p("o"), "--kind", "character", "--tall", "1"),
        ("check_model.py", p("spoiled.glb"), p("few"), "--only", "names"), ("check_model.py", p("nothing.glb"), p("o"))])
    assert sound[0] == 0 and "0 to mend" in sound[1], sound[1]
    for want in ("wanted 1.82 m", "Arm is mirrored", "Bush carries a size", "above zero", "inside out, one sees through them: Hat", "in the same place as others and will flicker: Plate.001, Sign", "a part of Bird touches nothing", "Bird has faces without a material", "open edge", "the limit is 300", "Plate.001 changes in Godot"): assert want in spoiled[1], (want, spoiled[1])
    assert spoiled[0] == 1 and os.path.getsize(p("o/spoiled.png")) > 50000
    assert "3 to mend" in mended[1] and "Faults: 8 before, 3 now" in mended[1], mended[1]
    for gone in ("MEND scale", "MEND feet", "MEND normals", "LOOK names"): assert gone not in mended[1], mended[1]
    assert facts(p("m/chest2.glb"))["at"]["Lid"] == [2 * x for x in facts(p("chest.glb"))["at"]["Lid"]], "the hinge moved"
    before, after = facts(p("ranger.glb")), facts(p("m/ranger2.glb")); assert after["clips"] == before["clips"] == 3 and after["moved"] == before["moved"] >= 2 and after["high"] == before["high"], (before, after)
    assert drake[0] == 0, drake[1]; assert "scale:" not in small[1] and "names:" in small[1], small[1]; assert none[0] == 1 and "There is no file" in none[1]
print("PASS: a sound model passes, all planted faults are found and shown, five are mended, the hinge and the figure's moves survive")
