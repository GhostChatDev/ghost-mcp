#!/usr/bin/env python3
"""Tests feel_probe_3d.gd of the skill feel-playtest in a real Godot:  GODOT=/path/godot python3 scripts/feel-3d-test.py
A hero in 3D whose numbers are known, seen from behind or through his own eyes, and the same one with one fault each."""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); probe = os.path.join(root, "skills/7-plan-test-publish/feel-playtest/scripts/feel_probe_3d.gd")
godot = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("godot4")
if not godot: print("NOT CHECKED: Godot 4 is not on this computer"); sys.exit(0)
STAND = '''extends Node3D
@export var early := 8
@export var late := 6
@export var lag := 0
@export var cut := true
@export var grip := 60.0          # m/s each second
@export var aslant := false
@export var turn := 14.0          # how fast the body turns
@export var eyes := false         # through his own eyes
@export var arm := true           # the camera comes nearer before a wall
@export var soft := false         # the camera follows in _process, he moves in _physics_process
@export var glide := false        # the engine smooths him between two steps, and the camera follows that
@export var tremble := 0.0
@export var swim := 0.0           # the mouse is smoothed
@export var lose := false         # only the last mouse message of a step counts
@export var touch := 7
@export var freeze := 5
@export var push := 4.0
@export var flash := true
@export var silent := false
@export var shake := 0.06
@export var forever := false
@export var stuck := 24
@export var keep := true
var hero := CharacterBody3D.new()
var body := Node3D.new()
var foe := CharacterBody3D.new()
var skin := MeshInstance3D.new()
var cam := Camera3D.new()
var stick := SpringArm3D.new()
var noise := AudioStreamPlayer3D.new()
var air := 0
var since := 99
var rose := false
var past: Array = []
var look := 0.0
var goal_look := 0.0
var last := 0.0
var blow := -1
var next := 0
var stop := 0
var shake_left := 0
var t := 0
func ball(n: Node3D, size: Vector3, at: Vector3) -> void:
	var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = size; c.position = at; n.add_child(c)
func block(size: Vector3, at: Vector3) -> void:
	var s := StaticBody3D.new(); s.position = at; ball(s, size, Vector3.ZERO); add_child(s)
func _ready() -> void:
	block(Vector3(12, 1, 60), Vector3(0, -0.5, 0)); block(Vector3(12, 6, 0.6), Vector3(0, 3, 9.0))      # a wall behind him, edges left and right
	hero.name = "Hero"; ball(hero, Vector3(0.6, 1.8, 0.6), Vector3(0, 0.9, 0)); add_child(hero); hero.add_child(body); body.name = "Body"; hero.position.y = 0.01
	foe.add_to_group("enemy"); foe.position = Vector3(4, 0, -20); ball(foe, Vector3(0.6, 1.8, 0.6), Vector3(0, 0.9, 0)); skin.mesh = BoxMesh.new(); foe.add_child(skin); add_child(foe)
	noise.stream = AudioStreamGenerator.new(); hero.add_child(noise)
	if eyes: hero.add_child(cam); cam.position.y = 1.6
	else: add_child(cam)
	if glide: get_tree().physics_interpolation = true; cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	place(1.0)
func _input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		if lose: goal_look = last - e.relative.x * 0.003
		else: goal_look -= e.relative.x * 0.003
func place(part: float) -> void:
	var off := Vector3(0, 0, 0)
	if shake_left > 0 or forever and t > 0 and blow == -2: off = Vector3(sin(t * 2.4), cos(t * 2.9), 0) * shake
	if eyes: hero.rotation.y = look; cam.h_offset = off.x; cam.v_offset = off.y; return
	var from := (hero.get_global_transform_interpolated().origin if glide and soft else hero.global_position) + Vector3.UP * 1.6
	var to := from + Vector3(0, 1.2, 4.5).rotated(Vector3.UP, look)
	if arm:
		var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 0xffffffff, [hero.get_rid(), foe.get_rid()]))
		if hit: to = hit.position + (from - to).normalized() * 0.3
	cam.global_position = cam.global_position.lerp(to, part); cam.look_at(from); cam.h_offset = off.x + (tremble if t % 2 else -tremble); cam.v_offset = off.y
func _process(d: float) -> void:
	if soft and stop == 0: place(1.0 - exp(-12.0 * d))
func _physics_process(d: float) -> void:
	last = goal_look; look = goal_look if swim == 0.0 else lerpf(look, goal_look, swim); t += 1; shake_left -= 1
	if stop > 0:
		stop -= 1; place(1.0); return
	past.append([Input.get_axis("move_left", "move_right"), Input.get_axis("move_forward", "move_back"), Input.is_action_pressed("jump")])
	var k: Array = past[maxi(0, past.size() - 1 - lag)]; var b: Array = past[maxi(0, past.size() - 2 - lag)]
	next -= 1
	if Input.is_action_just_pressed("strike"): next = 10 if keep or blow < 0 else 0
	if blow < 0 and next > 0: blow = 0; next = 0
	if blow >= 0:
		blow += 1; body.rotation.x = blow * 0.02
		if blow == touch and foe.global_position.distance_to(hero.global_position) < 2.0:
			foe.set_meta("hp", 1); foe.velocity = -Vector3.BACK.rotated(Vector3.UP, look) * push; foe.position.y += 0.0001; stop = freeze; shake_left = 14 + freeze
			if not silent: noise.play()
			if flash: skin.material_overlay = StandardMaterial3D.new()
		if blow >= stuck: blow = -2 if forever else -1; body.rotation.x = 0.0
	foe.velocity = foe.velocity.move_toward(Vector3.ZERO, 20.0 * d); foe.move_and_slide()
	var way := Vector3(k[0], 0, k[1]); if not aslant: way = way.limit_length()
	if blow >= 0: way = Vector3.ZERO
	way = way.rotated(Vector3.UP, look); var v := Vector3(hero.velocity.x, 0, hero.velocity.z).move_toward(way * 6.0, (60.0 if way else grip) * d)
	air = 0 if hero.is_on_floor() else air + 1; since = 0 if k[2] and not b[2] else since + 1
	if hero.is_on_floor(): rose = false
	hero.velocity = Vector3(v.x, hero.velocity.y - (30.0 if hero.velocity.y < 0 and cut else 20.0) * d, v.z)
	if since <= early and air <= late and not rose: hero.velocity.y = 7.0; rose = true; since = 99
	if cut and rose and not k[2] and hero.velocity.y > 2.5: hero.velocity.y = 2.5
	hero.move_and_slide()
	if way and not eyes: body.rotation.y = rotate_toward(body.rotation.y, atan2(-way.x, -way.z), turn * d)
	if not soft: place(1.0)
'''
hit = ("hit=strike", "foe=enemy")
FAULTS = {"behind": ("lag = 7", "moves after the key", "MEND"), "ice": ("grip = 6.0", "until he stands", "MEND"), "aslant": ("aslant = true", "two keys", "MEND"), "slow_body": ("turn = 3.0", "body looks", "MEND"), "nojump": ("early = 0\nlate = 0", "before landing", "MEND"), "same": ("cut = false", "short press", "MEND"),
    "wall": ("arm = false", "camera: inside|camera: a wall", "MEND"), "shaky": ("tremble = 0.02", "trembles in the picture in this share of the steps", "MEND"), "fast": ("soft = true", "144 Hz", "MEND"), "swim": ("eyes = true\nswim = 0.08", "nearly all the way", "MEND"), "lose": ("eyes = true\nlose = true", "ten messages", "MEND"),
    "air": ("freeze = 0", "hit stop", "MEND"), "stone": ("push = 0.0", "pushed away", "LOOK"), "dull": ("flash = false", "colour or light", "LOOK"), "silent": ("silent = true", "a sound on", "MEND"), "forever": ("forever = true", "quiet again", "MEND"), "stuck": ("stuck = 60", "walk away", "MEND"), "deaf": ("keep = false", "second press", "LOOK")}
BLOWS = ("air", "stone", "dull", "silent", "forever", "stuck", "deaf")
tmp = tempfile.mkdtemp(prefix="feel-3d-"); write = lambda f, s: open(os.path.join(tmp, f), "w").write(s)
KEYS = "\n".join(f'{a}={{"deadzone": 0.5, "events": []}}' for a in ("move_left", "move_right", "move_forward", "move_back", "jump", "strike"))
write("project.godot", f'config_version=5\n[application]\nconfig/name="Three"\n[display]\nwindow/size/viewport_width=960\nwindow/size/viewport_height=540\n[input]\n{KEYS}\n'); write("stand.gd", STAND)
scene = lambda n, more="": write(n + ".tscn", f'[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://stand.gd" id="1"]\n[node name="Main" type="Node3D"]\nscript = ExtResource("1")\n{more}\n')
scene("sound"); scene("eyes", "eyes = true"); scene("glide", "glide = true\nsoft = true")
for n, (more, _, _) in FAULTS.items(): scene(n, more)
def run(name, *more):
    out = os.path.join(tmp, name + str(len(more)) + ".json"); r = subprocess.run([godot, "--headless", "--path", tmp, "--fixed-fps", "60", "-s", probe, "--", f"res://{name}.tscn", "player=Hero", f"json={out}", *more], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=170)
    if not os.path.exists(out): return {}, r.stdout[-1800:], out
    return {x["what"]: (x["kind"], x["got"]) for x in json.load(open(out))}, r.stdout, out
get = lambda rows, word: next((v for w in word.split("|") for k, v in rows.items() if w in k and (v[0] != "OK" or "|" not in word)), ("?", "?"))
if "--say" in sys.argv: n = sys.argv[sys.argv.index("--say") + 1:]; print(run(*n)[1]); sys.exit(0)
jobs = {"sound": ("sound",), "glide": ("glide",), "eyes": ("eyes",), "blow": ("sound", *hit), "shot": ("eyes", *hit), **{n: (n, *hit) if n in BLOWS else (n,) for n in FAULTS}}
with ThreadPoolExecutor(4) as pool: all_ = dict(zip(jobs, pool.map(lambda a: run(*a), jobs.values())))
bad = []
def want(name, rows, *wants):
    for word, start in wants:
        got = get(rows, word)
        if got[0] != "OK" or not got[1].startswith(start): bad.append(f"{name}, {word}: {got}, wanted OK {start}")
want("the sound hero", all_["sound"][0], ("moves after the key", "1.0"), ("he runs", "6.0 m"), ("before landing", "8.0"), ("after the edge", "6.0"), ("two keys", "1.0"), ("body looks", ""), ("camera: inside", "0"), ("camera: a wall", "0"), ("share of the steps", ""), ("144 Hz", "0"), ("mouse: the picture", ""), ("ten messages", "1.0"))
want("his own eyes", all_["eyes"][0], ("before landing", "8.0"), ("nearly all the way", ""), ("ten messages", "1.0"))
for n in ("blow", "shot"): want(n, all_[n][0], ("answers the key", "1.0"), ("touches after", "7.0"), ("hit stop", "5.0"), ("pushed away", ""), ("colour or light", "0.0"), ("sound comes after", "0.0"), ("picture shakes", ""), ("quiet again", ""), ("walk away", ""), ("second press", "counts"))
want("smoothed by the engine", all_["glide"][0], ("144 Hz", "0"))
for n in ("sound", "glide", "eyes", "blow", "shot"):
    if any(k == "MEND" for k, _ in all_[n][0].values()) or not all_[n][0]: bad.append(f"FALSE ALARM, {n}:\n" + all_[n][1])
for n, (_, word, kind) in FAULTS.items():
    if get(all_[n][0], word)[0] != kind: bad.append(f"{n}: {word} is {get(all_[n][0], word)}, wanted {kind}\n" + all_[n][1][-900:])
_, now, _ = run("sound", *hit, "before=" + all_["air"][2])
if "before: 0.0 steps, now better" not in now: bad.append("before and after: " + now)
shutil.rmtree(tmp, ignore_errors=True); print("\n".join(bad)); print(f"FAIL: {len(bad)}" if bad else f"PASS: a hero in 3D is measured exactly, from behind and through his own eyes (8 early, 6 late, 6 m a second; a blow after 7 steps, 5 frozen), and {len(FAULTS)} planted faults are found"); sys.exit(1 if bad else 0)
