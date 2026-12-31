#!/usr/bin/env python3
"""Tests feel_panel.gd of the skill feel-tricks in a real Godot:  GODOT=/path/godot python3 scripts/feel-panel-test.py [PICTURE.png]"""
import os, shutil, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); godot = os.environ.get("GODOT") or shutil.which("godot")
if not godot: print("NOT CHECKED: Godot 4 is not on this computer"); sys.exit(0)
tmp = tempfile.mkdtemp(prefix="feel-panel-"); write = lambda f, s: open(os.path.join(tmp, f), "w").write(s)
HERO = '''extends CharacterBody2D
@export_range(0, 900, 10) var speed := 200.0     # px a second
@export var gravity: float = 1200.0
@export var freeze := 4
@export var double_jump := false
@export var heavy := 1.0 + 1.0
@export var from_scene := 50.0
var grip = 0.25
var coins := 0
const JUMP := -420.0
func _ready() -> void: add_to_group("player")
'''
write("project.godot", 'config_version=5\n[display]\nwindow/size/viewport_width=960\nwindow/size/viewport_height=540\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n'); write("hero.gd", HERO); os.makedirs(tmp + "/feel"); shutil.copy(os.path.join(root, "skills/2-motion-and-scenes/feel-tricks/scripts/feel_panel.gd"), tmp + "/feel/")
write("main.tscn", '[gd_scene format=3]\n[ext_resource type="Script" path="res://hero.gd" id="1"]\n[node name="Main" type="Node2D"]\n[node name="Hero" type="CharacterBody2D" parent="."]\nscript = ExtResource("1")\nfrom_scene = 70.0\n')
write("try.gd", '''extends SceneTree
var ok := {}
func key(k: Key) -> void:
	var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = true; root.push_input(e); await process_frame
func open() -> Array:
	var g: Node = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g; var p = load("res://feel/feel_panel.gd").new(); g.add_child(p); await process_frame; await process_frame; await process_frame
	return [g, p, g.get_node("Hero")]
func knob(p, n: String) -> Dictionary: return p.knobs.filter(func(k): return k.name == n)[0]
func _initialize() -> void:
	DirAccess.remove_absolute("user://feel.json")
	var all := await open(); var p = all[1]; var hero = all[2]; var names: Array = p.knobs.map(func(k): return k.name)
	ok.finds = names.has("speed") and names.has("grip") and names.has("double_jump") and names.has("freeze") and not names.has("coins")
	ok.fixed = "Hero: JUMP" in p.fixed; ok.range = knob(p, "speed").hi == 900.0 and knob(p, "gravity").hi == 3600.0
	ok.shut = not p.box.visible; await key(KEY_F2); ok.opens = p.box.visible
	knob(p, "speed").slider.value = 260.0; ok.live = hero.speed == 260.0; knob(p, "freeze").slider.value = 6; ok.whole = hero.freeze is int and hero.freeze == 6; knob(p, "double_jump").slider.button_pressed = true; ok.yes_no = hero.double_jump == true
	await key(KEY_F3); ok.before = hero.speed == 200.0 and hero.freeze == 4; await key(KEY_F3); ok.after = hero.speed == 260.0
	if OS.get_cmdline_user_args().size(): for i in 6: await process_frame
	if OS.get_cmdline_user_args().size(): await RenderingServer.frame_post_draw; root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	p.keep(); all[0].free(); all = await open(); p = all[1]; hero = all[2]; ok.kept = hero.speed == 260.0 and hero.freeze == 6
	knob(p, "grip").slider.value = 0.5; knob(p, "gravity").slider.value = 1500.0; knob(p, "heavy").slider.value = 3.0; knob(p, "from_scene").slider.value = 90.0; p.write_scripts(); ok.says = "from_scene" in p.told.text and "heavy" in p.told.text
	var three := func(down: bool): for i in 3: var e := InputEventScreenTouch.new(); e.index = i; e.pressed = down; root.push_input(e)
	var was: bool = p.box.visible; three.call(true); three.call(false); await process_frame; ok.fingers = p.box.visible != was
	print("RESULT ", JSON.stringify(ok)); quit()
''')
env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=tmp); picture = sys.argv[1:2]; screen = ["xvfb-run", "-a", "-s", "-screen 0 960x540x24"] if picture else []
subprocess.run([godot, "--headless", "--path", tmp, "--import"], env=env, capture_output=True, timeout=60)
r = subprocess.run([*screen, godot, *([] if picture else ["--headless"]), "--path", tmp, "--fixed-fps", "60", "--quit-after", "600", "--audio-driver", "Dummy", *(["--rendering-driver", "opengl3"] if picture else []), "-s", "try.gd", "--", *map(os.path.abspath, picture)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100)
now = open(tmp + "/hero.gd").read(); bad = []
if "RESULT" not in r.stdout or "ERROR" in r.stdout.replace("ERRORS", ""): bad.append(r.stdout[-1500:])
bad += [f"{w}" for w in __import__("re").findall(r'"(\w+)":false', r.stdout)]
for want in ("@export_range(0, 900, 10) var speed := 260.0     # px a second", "@export var gravity: float = 1500.0", "@export var freeze := 6", "@export var double_jump := true", "var grip = 0.5", "@export var heavy := 1.0 + 1.0", "@export var from_scene := 50.0", "const JUMP := -420.0"):
    if want + "\n" not in now: bad.append(f"the script should hold: {want}\n{now}")
shutil.rmtree(tmp, ignore_errors=True); print("\n".join(bad)); print("FAIL" if bad else "PASS: feel_panel.gd finds the numbers, turns them in the running game, before and after with a key, keeps them, and writes only plain numbers into the script"); sys.exit(1 if bad else 0)
