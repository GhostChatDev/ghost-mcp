#!/usr/bin/env python3
"""The whole way of a 3D figure: GODOT=/path/godot BLENDER_PATH=... python3.13 scripts/blender-to-godot-test.py
Our Blender skills build a figure and two things, Godot reads the files, by code and by the editor's import: size, moves by name, and the walking speed that Blender's script told."""
import json, os, re, shutil, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); art = os.path.join(root, "skills/1-art-and-sprites"); tool = os.path.join(root, "skills/2-motion-and-scenes/godot-3d-models-in-game/scripts")
godot = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("godot4"); place = os.environ.get("BLENDER_PATH") or os.path.expanduser("~/.local/share/remi-tools/blender-5.3.1")
if not godot or subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {place!r}); import bpy, PIL"], capture_output=True).returncode: print("NOT CHECKED: Godot 4 or Blender as a Python module is not on this computer"); sys.exit(0)
CODE = '''extends SceneTree
const Model := preload("res://model_check.gd")
func _initialize() -> void:
	var said := {}
	for m in ["ranger", "drake", "chest"]:
		var got := Model.load_glb("res://%s.glb" % m)
		said[m] = {"high": got.facts.height_m, "clips": got.facts.clips.keys(), "speed": got.facts.ground_speed.get("walk", 0.0), "faults": Array(got.faults)}
		got.node.free()
	var by_editor: AnimationPlayer = load("res://ranger.glb").instantiate().find_child("AnimationPlayer", true, false)
	said.editor = Array(by_editor.get_animation_list()).map(func(n): return str(n)); said.loops = by_editor.get_animation("walk").loop_mode == Animation.LOOP_LINEAR
	print("SAID", JSON.stringify(said)); quit()
'''
with tempfile.TemporaryDirectory(prefix="blender godot ") as tmp:
    make = lambda skill, script: subprocess.run([sys.executable, f"scripts/{script}", "demo", tmp], cwd=os.path.join(art, skill), capture_output=True, text=True, check=True).stdout
    make("blender-python-models", "make_model.py"); told = float(re.search(r"so ([\d.]+) m/s", make("blender-rig-and-moves", "rig_moves.py"))[1])
    for f in os.listdir(tool): shutil.copy(os.path.join(tool, f), tmp)
    open(os.path.join(tmp, "project.godot"), "w").write('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n'); open(os.path.join(tmp, "way.gd"), "w").write(CODE)
    env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp); run = lambda *a: subprocess.run([godot, "--headless", "--path", tmp, *a], capture_output=True, text=True, timeout=150, env=env)
    run("--import"); r = run("-s", "way.gd"); assert "SAID" in r.stdout and "SCRIPT ERROR" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-2000:]
    said = json.loads(r.stdout.split("SAID")[1].splitlines()[0])
    assert sorted(said["ranger"]["clips"]) == ["attack", "idle", "walk"] == sorted(x for x in said["editor"] if x != "RESET") and said["loops"], said
    assert abs(said["ranger"]["speed"] - told) < 0.03, (told, said); assert abs(said["ranger"]["high"] - 1.52) < 0.02 and abs(said["drake"]["high"] - 1) < 0.01 and not said["ranger"]["faults"] and not said["chest"]["faults"], said
print(f"PASS: figure and things go from Blender to Godot: right size, moves by name in both ways of loading, and the walk fits {told} m/s in both programs")
