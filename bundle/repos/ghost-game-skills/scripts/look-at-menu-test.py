#!/usr/bin/env python3
"""Tests look_at_menu.gd and menu_motion.gd of the skill menus-with-taste in a real Godot:  GODOT=/path/godot python3 scripts/look-at-menu-test.py
A menu with planted faults, a sound one that uses menu_motion.gd, and one that opens a second screen."""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tool = os.path.join(root, "skills/5-design-and-feel/menus-with-taste/scripts")
godot = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("godot4"); screen = shutil.which("xvfb-run")
if not godot or not (screen or os.environ.get("DISPLAY") or sys.platform != "linux"): print("NOT CHECKED: Godot 4 or a screen (xvfb-run) is not on this computer"); sys.exit(0)

BAD = '''extends Control
func put(b: Control, at: Vector2, size: Vector2) -> Control:
	add_child(b); b.position = at; b.size = size; return b
func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	put(ColorRect.new(), Vector2.ZERO, Vector2(2000, 2000)).color = Color("102028")
	var dim := put(Label.new(), Vector2(20, 20), Vector2(300, 30)); dim.text = "hidden words"; dim.add_theme_color_override("font_color", Color("2a3a42"))
	var tiny := put(Label.new(), Vector2(20, 60), Vector2(300, 30)); tiny.text = "tiny words"; tiny.add_theme_font_size_override("font_size", 8)
	var cut := put(Label.new(), Vector2(20, 90), Vector2(60, 30)); cut.clip_text = true; cut.text = "words that are cut off"
	var small := put(Button.new(), Vector2(20, 130), Vector2(30, 20)); small.text = "Go"; small.add_theme_font_size_override("font_size", 13)
	var none := put(Button.new(), Vector2(20, 180), Vector2(60, 60))
	var under := put(Button.new(), Vector2(20, 260), Vector2(200, 60)); under.text = "Under"
	var glass := put(Control.new(), Vector2(0, 250), Vector2(300, 80)); glass.name = "Glass"
	var out := put(Button.new(), Vector2(260, 340), Vector2(2000, 60)); out.text = "Too wide"
	var alone := put(Button.new(), Vector2(20, 200), Vector2(90, 50)); alone.text = "Alone"
	for s in 4: alone.set_focus_neighbor(s, alone.get_path())
	for b in [small, none, under, out]:
		for s in 4: b.set_focus_neighbor(s, (under if b != under else small).get_path())
		if b == under: b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
'''
GOOD = '''extends Control
const Motion := preload("res://menu_motion.gd")
var panel: Control
func board(col: String, edge := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = Color(col); s.set_corner_radius_all(4); s.set_border_width_all(edge); s.border_color = Color("ffffff"); s.content_margin_left = 20; s.content_margin_right = 20; return s
func row(text: String, col: String, high: int, big: int) -> Button:
	var b := Button.new(); b.text = text; b.custom_minimum_size = Vector2(220, high); b.add_theme_font_size_override("font_size", big)
	for k in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(k, board(col))
	b.add_theme_stylebox_override("focus", board("00000000", 3))
	for k in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]: b.add_theme_color_override(k, Color("102028") if high > 60 else Color.WHITE)
	return b
func turn() -> void:
	var w := get_window(); w.content_scale_size = Vector2i(390, 844) if w.size.y > w.size.x else Vector2i(844, 390)
func _ready() -> void:
	get_window().size_changed.connect(turn); turn()
	set_anchors_preset(PRESET_FULL_RECT); var back := ColorRect.new(); back.color = Color("102028"); back.set_anchors_preset(PRESET_FULL_RECT); back.mouse_filter = MOUSE_FILTER_IGNORE; add_child(back)
	var rows := VBoxContainer.new(); rows.name = "Rows"; rows.position = Vector2(50, 40); rows.add_theme_constant_override("separation", 12); add_child(rows)
	rows.add_child(row("Continue", "ffcf6b", 72, 26)); rows.add_child(row("Settings", "24404c", 52, 20)); rows.add_child(row("Quit", "24404c", 48, 20))
	var lamp := ColorRect.new(); lamp.name = "Lamp"; lamp.size = Vector2(14, 14); lamp.color = Color("ffcf6b"); lamp.mouse_filter = MOUSE_FILTER_IGNORE; add_child(lamp)
	add_child(Motion.over(rows, lamp))
	rows.get_child(1).pressed.connect(func():
		panel = VBoxContainer.new(); panel.position = Vector2(50, 40); rows.hide(); lamp.hide(); var t := Label.new(); t.text = "Settings are open"; t.add_theme_font_size_override("font_size", 26); panel.add_child(t); panel.add_child(row("Back", "ffcf6b", 72, 26)); add_child(panel); panel.get_child(1).grab_focus())
'''
DRAWN = '''extends Control
func _draw() -> void: draw_string(ThemeDB.fallback_font, Vector2(20, 60), "by hand")
'''
MOVES = '''extends SceneTree
func _initialize() -> void:
	var m: Control = load("res://good.tscn").instantiate(); root.add_child(m); await create_timer(0.3).timeout
	var rows: Container = m.get_node("Rows"); var lamp: Control = m.get_node("Lamp"); var a: Button = rows.get_child(0); var b: Button = rows.get_child(1); var ok := {}
	ok.first = root.gui_get_focus_owner() == a; ok.at_first = absf(lamp.position.y + 7 - a.global_position.y - a.size.y / 2) < 1.0
	b.grab_focus(); await create_timer(0.03).timeout; var half := lamp.position.y; await create_timer(0.15).timeout; var full := lamp.position.y
	ok.slides = half < full and absf(full + 7 - b.global_position.y - b.size.y / 2) < 1.0
	b.button_down.emit(); await create_timer(0.06).timeout; ok.squeezes = b.offset_transform_scale.x < 0.98; b.button_up.emit(); await create_timer(0.2).timeout; ok.back = absf(b.offset_transform_scale.x - 1.0) < 0.001
	rows.hide(); await process_frame; rows.show(); await create_timer(0.1).timeout; ok.remembers = root.gui_get_focus_owner() == b
	load("res://menu_motion.gd").calm = true; a.grab_focus(); await process_frame; await process_frame; ok.calm = absf(lamp.position.y + 7 - a.global_position.y - a.size.y / 2) < 1.0
	print("MOVES", JSON.stringify(ok)); quit()
'''
with tempfile.TemporaryDirectory(prefix="look menu ") as tmp:
    write = lambda n, t: open(os.path.join(tmp, n), "w").write(t)
    write("project.godot", 'config_version=5\n[application]\nconfig/name="t"\n[display]\nwindow/size/viewport_width=844\nwindow/size/viewport_height=390\nwindow/stretch/mode="canvas_items"\nwindow/stretch/aspect="expand"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
    for n, code in (("bad", BAD), ("good", GOOD), ("drawn", DRAWN)): write(n + ".gd", code); write(n + ".tscn", f'[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://{n}.gd" id="1"]\n[node name="Menu" type="Control"]\nscript = ExtResource("1")\n')
    write("moves.gd", MOVES); shutil.copy(os.path.join(tool, "menu_motion.gd"), tmp); shutil.copy(os.path.join(tool, "look_at_menu.gd"), tmp)
    env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp)
    def run(script, *args):
        r = subprocess.run([*([screen, "-a", "-s", "-screen 0 2000x2000x24"] if screen else []), godot, "--path", tmp, *(["--fixed-fps", "60"] if script == "moves.gd" else []), "-s", script, "--rendering-driver", "opengl3", "--audio-driver", "Dummy", "--", *args], capture_output=True, text=True, timeout=170, env=env)
        said = r.stdout + r.stderr; assert "SCRIPT ERROR" not in said, said[-3000:]; return r.returncode, said
    look = lambda *a: run("look_at_menu.gd", *a); o = lambda n: os.path.join(tmp, "out", n)
    with ThreadPoolExecutor(3) as pool:
        bad, good, opened, lost, moves = pool.map(lambda j: j(), [lambda: look("res://bad.tscn", o("bad"), "sizes=844x390,1280x720"), lambda: look("res://good.tscn", o("good")), lambda: look("res://good.tscn", o("open"), "press=settings", "sizes=844x390"), lambda: look("res://good.tscn", o("lost"), "press=nowhere", "sizes=844x390"), lambda: run("moves.gd")])
    drawn = look("res://drawn.tscn", o("drawn"), "sizes=390x844"); assert "NOTHING WAS MEASURED" in drawn[1], drawn[1]
    for want in ('"hidden words" is hard to read', '"tiny words" is', '"words that are cut off" is cut off', '"Go" is 30 x', "has no words", 'Glass lies over "Under"', '"Too wide" hangs over the edge', "nothing is chosen when the screen opens", '"Alone" cannot be reached with a gamepad', '"Under" does not show that it is chosen', "Godot's own grey look", "Godot's own letters"): assert want in bad[1], (want, bad[1])
    assert bad[0] == 1; assert good[0] == 0 and "MEND" not in good[1], good[1]; assert os.path.getsize(o("good/sheet.png")) > 5000
    assert opened[0] == 0 and "MEND" not in opened[1], opened[1]; assert 'nothing called "nowhere" can be pressed' in lost[1] and lost[0] == 1, lost[1]
    ok = json.loads(moves[1].split("MOVES")[1].splitlines()[0]); assert all(ok.values()) and len(ok) == 7, ok
print("PASS: twelve planted faults of a Godot menu are found, a sound one is left in peace, and menu_motion.gd slides, squeezes, remembers and rests")
