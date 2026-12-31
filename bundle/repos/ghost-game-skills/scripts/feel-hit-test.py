#!/usr/bin/env python3
"""Tests what feel_probe.gd says about a blow and about the camera, in a real Godot:  GODOT=/path/godot python3 scripts/feel-hit-test.py
A blow whose numbers are known, and the same blow with one fault each: the probe must measure exactly those and find each fault."""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); probe = os.path.join(root, "skills/7-plan-test-publish/feel-playtest/scripts/feel_probe.gd")
godot = os.environ.get("GODOT") or shutil.which("godot")
if not godot: print("NOT CHECKED: Godot 4 is not on this computer"); sys.exit(0)
GAME = '''extends Node2D
@export var wait := 0        # steps before he answers
@export var touch := 7       # steps from the key to the contact
@export var freeze := 5
@export var clock := false   # the freeze is Engine.time_scale and the wall clock
@export var push := 12.0
@export var flash := true
@export var late := 0        # steps the sound comes after the contact
@export var silent := false
@export var shake := 6.0
@export var forever := false # the shake does not end
@export var stuck := 24      # steps from the key until he may walk
@export var keep := true     # an early press is kept
@export var tremble := 0.0   # the camera goes to and fro
@export var behind := 0.0    # the camera hangs back
var hero := Node2D.new()
var foe := Node2D.new()
var eye := Camera2D.new()
var noise := AudioStreamPlayer.new()
var t := 0
var hold := 0
var step := -1
var next := false
var hp := 3
var rest := 0.0
var hit_at := -1
var wall := 0
var look := 1
class Body extends Node2D:
	var step := -1
	var breath := 0      # he breathes all the time, but for the freeze
func _ready() -> void:
	hero.free(); hero = Body.new(); hero.name = "Hero"; hero.position = Vector2(400, 200); hero.add_to_group("player"); add_child(hero)
	foe.name = "Foe"; foe.position = Vector2(700, 200); foe.add_to_group("enemy"); add_child(foe)
	eye.position = hero.position; add_child(eye); eye.make_current(); eye.process_callback = Camera2D.CAMERA2D_PROCESS_PHYSICS
	var s := AudioStreamWAV.new(); s.format = AudioStreamWAV.FORMAT_16_BITS; s.mix_rate = 22050; var d := PackedByteArray(); d.resize(22050); s.data = d; noise.stream = s; add_child(noise)
func _process(_d: float) -> void:
	if wall and Time.get_ticks_usec() > wall: Engine.time_scale = 1.0; wall = 0
func _physics_process(_d: float) -> void:
	t += 1
	if Input.is_action_just_pressed("strike"):
		if step < 0: step = 0
		elif keep and step > stuck - 12: next = true
	if hit_at >= 0:
		var since := t - hit_at
		if since == late and not silent: noise.play()
		foe.modulate = Color(3, 3, 3) if flash and since < 4 else Color.WHITE
		var left := 1.0 if forever else maxf(0.0, 1.0 - since / 12.0)
		eye.offset = Vector2(sin(since * 2.1), cos(since * 1.7)) * shake * left
	if hold > 0: hold -= 1; return
	(hero as Body).breath += 1
	foe.position.x = 700 + rest; rest = move_toward(rest, 0.0, 1.0)
	if step >= 0:
		step += 1; (hero as Body).step = maxi(-1, step - wait - 1)
		if step == touch and absf(foe.position.x - hero.position.x) < 70:
			hp -= 1; foe.set_meta("hp", hp); foe.position.x += 0.1; rest = push; hit_at = t
			if not silent and late == 0: noise.play()
			foe.modulate = Color(3, 3, 3) if flash else Color.WHITE
			if clock: Engine.time_scale = 0.05; wall = Time.get_ticks_usec() + int(freeze * 16667.0)
			else: hold = freeze
		if step >= stuck: step = 0 if next else -1; next = false; (hero as Body).step = step
	var way := Input.get_axis("go_left", "go_right")
	if step < 0 and way: look = int(way); hero.position.x += way * 4.0
	eye.position = hero.position + Vector2(-behind * (1 if way > 0 else 0) + (tremble if t % 2 else -tremble), 0)
'''
SOUND = {}
FAULTS = {"slow": ("wait = 6\ntouch = 14", "he answers the key", "MEND"), "air": ("freeze = 0", "hit stop", "MEND"), "hangs": ("freeze = 36\nstuck = 30", "hit stop", "MEND"), "stone": ("push = 0.0", "pushed away", "LOOK"), "dull": ("flash = false", "colour or light", "LOOK"),
    "silent": ("silent = true", "a sound on the contact", "MEND"), "late": ("late = 9", "sound comes after", "MEND"), "forever": ("forever = true", "quiet again", "MEND"), "stuck": ("stuck = 60", "walk away", "MEND"), "deaf": ("keep = false", "second press", "LOOK")}
tmp = tempfile.mkdtemp(prefix="feel-hit-"); write = lambda f, s: open(os.path.join(tmp, f), "w").write(s)
KEYS = "\n".join(f'{a}={{"deadzone": 0.5, "events": []}}' for a in ("go_left", "go_right", "go_up", "go_down", "strike"))
write("project.godot", f'config_version=5\n[application]\nconfig/name="Hit"\n[display]\nwindow/size/viewport_width=640\nwindow/size/viewport_height=360\n[input]\n{KEYS}\n'); write("game.gd", GAME)
scene = lambda n, more="": write(n + ".tscn", f'[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://game.gd" id="1"]\n[node name="Main" type="Node2D"]\nscript = ExtResource("1")\n{more}\n')
scene("sound"); scene("clock", "clock = true\nfreeze = 6"); scene("shaky", "tremble = 2.0"); scene("blind", "behind = 210.0")
for n, (more, _, _) in FAULTS.items(): scene(n, more)
def run(name, *more):
    out = os.path.join(tmp, name + "".join(more).replace("/", "")[-20:] + ".json"); r = subprocess.run([godot, "--headless", "--path", tmp, "--fixed-fps", "60", "-s", probe, "--", f"res://{name}.tscn", "left=go_left", "right=go_right", f"json={out}", *more], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=150)
    assert os.path.exists(out), r.stdout[-1500:]; return {x["what"]: (x["kind"], x["got"]) for x in json.load(open(out))}, r.stdout, out
get = lambda rows, word: next((v for k, v in rows.items() if word in k), ("?", "?"))
hit = ("hit=strike", "foe=enemy")
with ThreadPoolExecutor(3) as pool:
    all_ = dict(zip(["sound", "clock", *FAULTS], pool.map(lambda n: run(n, *hit), ["sound", "clock", *FAULTS])))
    from_above = dict(zip(["sound", "shaky", "blind"], pool.map(lambda n: run(n, "above", "up=go_up", "down=go_down"), ["sound", "shaky", "blind"])))
good, said, saved = all_["sound"]; bad = []
for word, want in (("answers the key", "1.0"), ("touches after", "7.0"), ("hit stop", "5.0"), ("sound comes after", "0.0"), ("walk away", "")):
    if get(good, word)[0] != "OK" or not get(good, word)[1].startswith(want): bad.append(f"the sound blow, {word}: {get(good, word)}, wanted {want}")
if any(k == "MEND" for k, _ in good.values()): bad.append("FALSE ALARM on a sound blow:\n" + said)
f = float(get(all_["clock"][0], "hit stop")[1].split()[0])
if not 4 <= f <= 9: bad.append(f"a freeze of 6 by the wall clock is measured as {f}")
for n, (_, word, kind) in FAULTS.items():
    if get(all_[n][0], word)[0] != kind: bad.append(f"{n}: {word} is {get(all_[n][0], word)}, wanted {kind}")
if get(from_above["sound"][0], "trembles")[0] != "OK" or get(from_above["sound"][0], "ahead")[0] != "OK": bad.append("camera, sound: " + from_above["sound"][1])
if get(from_above["shaky"][0], "trembles")[0] != "MEND": bad.append("camera, trembling: " + from_above["shaky"][1])
if get(from_above["blind"][0], "ahead")[0] != "MEND": bad.append("camera, hangs back... " + from_above["blind"][1])
_, now, _ = run("sound", *hit, "before=" + all_["air"][2])
if "before: 0.0 steps, now better" not in now: bad.append("before and after: " + now)
shutil.rmtree(tmp, ignore_errors=True); print("\n".join(bad)); print("FAIL" if bad else f"PASS: a blow is measured exactly (key, contact, freeze by steps and by clock, sound, stuck), {len(FAULTS)} faults of a blow and 2 of a camera are found, a sound one is left in peace, before and after are compared"); sys.exit(1 if bad else 0)
