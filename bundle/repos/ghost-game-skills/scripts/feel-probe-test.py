#!/usr/bin/env python3
"""Tests feel_probe.gd and robot.gd of the skill feel-playtest in a real Godot:  GODOT=/path/godot python3 scripts/feel-probe-test.py
Two heroes whose numbers are known: the probe must measure exactly those."""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); probe = os.path.join(root, "skills/7-plan-test-publish/feel-playtest/scripts/feel_probe.gd")
godot = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("godot4")
if not godot: print("NOT CHECKED: Godot 4 is not on this computer"); sys.exit(0)
GAME = '''extends Node2D
## early, late: steps a press still counts; lag: steps before a key is read; cut: short press = low jump; slide: grip on the ground
@export var early := 8
@export var late := 6
@export var lag := 0
@export var cut := true
@export var slide := 1.0
@export var title := false
@export var boat := 0        # steps he drifts right in a boat before he can stand
var hero := CharacterBody2D.new()
var air := 0
var since := 99
var rose := false
var past: Array = []
func _ready() -> void:
	hero.name = "Hero"; hero.position = Vector2(100, 180); add_child(hero)
	var body := CollisionShape2D.new(); body.shape = RectangleShape2D.new(); body.shape.size = Vector2(16, 32); hero.add_child(body)
	var land := StaticBody2D.new(); land.position = Vector2(200, 220); add_child(land)
	var shape := CollisionShape2D.new(); shape.shape = RectangleShape2D.new(); shape.shape.size = Vector2(800, 40); land.add_child(shape)
	if boat: hero.position.y = 100
	if title: hero.process_mode = PROCESS_MODE_DISABLED
func _physics_process(_d: float) -> void:
	if title:
		if Input.is_action_just_pressed("ui_accept"): title = false; hero.process_mode = PROCESS_MODE_INHERIT
		return
	if boat > 0:
		if Input.is_action_pressed("go_right"): boat -= 1
		return
	past.append([Input.get_axis("go_left", "go_right"), Input.is_action_pressed("hop")])
	var now: Array = past[maxi(0, past.size() - 1 - lag)]; var before: Array = past[maxi(0, past.size() - 2 - lag)]
	since = 0 if now[1] and not before[1] else since + 1
	air = 0 if hero.is_on_floor() else air + 1
	if hero.is_on_floor(): rose = false
	hero.velocity.x = move_toward(hero.velocity.x, now[0] * 180.0, 180.0 / 6 if now[0] else 180.0 / 6 * slide)
	hero.velocity.y += (30.0 if hero.velocity.y > 0 and cut else 18.0)
	if since <= early and air <= late and not rose: hero.velocity.y = -400.0; rose = true; since = 99
	if cut and rose and not now[1] and hero.velocity.y < -120.0: hero.velocity.y = -120.0
	hero.move_and_slide()
'''
LEVEL = '''extends Node2D
signal won
@export var wide := 90.0     # the second hole
@export var raft := false    # a raft that goes to and fro over a hole of 260
@export var gift := false    # won without doing anything
var hero := CharacterBody2D.new()
var ferry := AnimatableBody2D.new()
var t := 0
func land(x: float, w: float, on: Node = null) -> void:
	var b := StaticBody2D.new() if on == null else on; b.position = Vector2(x + w / 2, 220); var s := CollisionShape2D.new(); s.shape = RectangleShape2D.new(); s.shape.size = Vector2(w, 40); b.add_child(s); add_child(b)
func _ready() -> void:
	hero.name = "Hero"; hero.position = Vector2(60, 180); hero.floor_snap_length = 4; var s := CollisionShape2D.new(); s.shape = RectangleShape2D.new(); s.shape.size = Vector2(16, 32); hero.add_child(s); add_child(hero)
	land(0, 300); land(380, 300)
	if raft: wide = 260; land(780, 70, ferry)
	land(680 + wide, 400)
	var g := Node2D.new(); g.name = "Goal"; g.position = Vector2(960 + wide, 184); add_child(g)
func _physics_process(_d: float) -> void:
	t += 1
	if raft: ferry.position.x = 810 + sin(t * 0.03) * 90
	if gift and t == 200: won.emit()
	hero.velocity.x = Input.get_axis("go_left", "go_right") * 180
	hero.velocity.y += 18
	if hero.is_on_floor() and Input.is_action_just_pressed("hop"): hero.velocity.y = -400
	hero.move_and_slide()
	if hero.position.y > 420: hero.position = Vector2(60, 180); hero.velocity = Vector2.ZERO
	if hero.position.x > 950 + wide: won.emit()
'''
TOWN = '''extends Node2D
@export var plain := false    # two keys are 1.41 times as fast
@export var sticky := false   # stops at every touch
@export var grip := 1.0
@export var shove := false    # a foe pushes him on, half a second long
var steps := 0
var hero := CharacterBody2D.new()
func block(x: float, y: float, w: float, h: float) -> void:
	var b := StaticBody2D.new(); b.position = Vector2(x, y); var s := CollisionShape2D.new(); s.shape = RectangleShape2D.new(); s.shape.size = Vector2(w, h); b.add_child(s); add_child(b)
func _ready() -> void:
	hero.name = "Hero"; hero.motion_mode = CharacterBody2D.MOTION_MODE_FLOATING; hero.position = Vector2(200, 200); var s := CollisionShape2D.new(); s.shape = CircleShape2D.new(); s.shape.radius = 8; hero.add_child(s); add_child(hero)
	block(0, 200, 20, 900); block(700, 200, 20, 900); block(300, -200, 900, 20); block(300, 600, 900, 20)
func _physics_process(d: float) -> void:
	var way := Vector2(Input.get_axis("go_left", "go_right"), Input.get_axis("go_up", "go_down")) if plain else Input.get_vector("go_left", "go_right", "go_up", "go_down")
	hero.velocity = hero.velocity.move_toward(way * 160.0, 160.0 / 5 * grip)
	steps += 1
	if shove and steps > 100 and steps < 125: hero.velocity = way * 340.0
	if sticky: hero.move_and_collide(hero.velocity * d)
	else: hero.move_and_slide()
'''
DOORS = '''extends "res://town.gd"
signal won
## Two doors behind a wall with a gap; the second takes him only after he was at the well
@export var closed := false
var ready_ := false
var doors: Array = []
func _ready() -> void:
	super(); block(400, 60, 20, 520); if closed: block(400, 460, 20, 280)
	for at in [Vector2(600, 0), Vector2(100, 500)]: var n := Node2D.new(); n.position = at; n.add_to_group("door"); add_child(n); doors.append(n)
	var well := Node2D.new(); well.name = "Well"; well.position = Vector2(600, 500); add_child(well)
func _physics_process(d: float) -> void:
	super(d)
	if hero.position.distance_to(Vector2(600, 500)) < 30: ready_ = true
	for n in doors.duplicate(): if hero.position.distance_to(n.position) < 20 and (n != doors[-1] or ready_ or doors.size() == 2 and n.position.x > 300): doors.erase(n); n.remove_from_group("door")
	if doors.is_empty(): won.emit()
'''
BLIND = '''extends Node2D
signal won
## No physics at all: walls are only numbers
const WALLS := [Rect2(390, -200, 20, 520), Rect2(390, 400, 20, 200)]
var hero := Node2D.new()
var door := Node2D.new()
func _ready() -> void: hero.name = "Hero"; hero.position = Vector2(200, 100); add_child(hero); door.position = Vector2(600, 100); door.add_to_group("door"); add_child(door)
func _physics_process(_d: float) -> void:
	var v := Input.get_vector("go_left", "go_right", "go_up", "go_down") * 3.0
	for a in [Vector2(v.x, 0), Vector2(0, v.y)]: if not WALLS.any(func(w): return w.grow(9).has_point(hero.position + a)): hero.position += a
	if hero.position.distance_to(door.position) < 20 and door.is_in_group("door"): door.remove_from_group("door"); won.emit()
'''
SCENE = '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://game.gd" id="1"]\n[node name="Game" type="Node2D"]\nscript = ExtResource("1")\n%s\n'
KEYS = "".join(f'{n}={{"deadzone": 0.5, "events": []}}\n' for n in ("go_left", "go_right", "go_up", "go_down", "hop", "ui_accept"))
with tempfile.TemporaryDirectory(prefix="feel probe ") as tmp:
    write = lambda n, t: open(os.path.join(tmp, n), "w").write(t)
    write("project.godot", 'config_version=5\n[application]\nconfig/name="t"\n[input]\n' + KEYS); write("game.gd", GAME)
    write("good.tscn", SCENE % ""); write("title.tscn", SCENE % "title = true"); write("stiff.tscn", SCENE % "early = 0\nlate = 0\ncut = false\nslide = 0.1"); write("behind.tscn", SCENE % "lag = 7")
    write("boat.tscn", SCENE % "boat = 200"); write("middle.tscn", SCENE % "early = 4\nlate = 3")
    def run(name, *more):
        out = os.path.join(tmp, name + ".json"); env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp)
        r = subprocess.run([godot, "--headless", "--path", tmp, "--fixed-fps", "60", "-s", probe, "--", f"res://{name}.tscn", "left=go_left", "right=go_right", "jump=hop", f"json={out}", *more], capture_output=True, text=True, timeout=120, env=env)
        said = r.stdout + r.stderr; assert "SCRIPT ERROR" not in said, said[-2500:]
        return r.returncode, said, {x["what"]: (x["kind"], x["got"]) for x in (json.load(open(out)) if os.path.exists(out) else [])}
    with ThreadPoolExecutor(3) as pool: good, stiff, behind, middle, title, boat, stuck, wrong = pool.map(lambda a: run(*a), [("good",), ("stiff",), ("behind",), ("middle",), ("title", "start=ui_accept"), ("boat",), ("title", "json="), ("good", "jump=fly")])
    write("town.gd", TOWN); high = ("above", "up=go_up", "down=go_down")
    for n, more in (("town", ""), ("aslant", "plain = true"), ("sticky", "sticky = true"), ("icy", "grip = 0.08"), ("shoved", "shove = true")): write(n + ".tscn", SCENE.replace("game.gd", "town.gd") % more)
    with ThreadPoolExecutor(3) as pool: town, aslant, sticky, icy, shoved = pool.map(lambda n: run(n, *high), ["town", "aslant", "sticky", "icy", "shoved"])
    write("doors.gd", DOORS); [write(n + ".tscn", SCENE.replace("game.gd", "doors.gd") % m) for n, m in (("doors", ""), ("shut", "closed = true"))]; write("blind.gd", BLIND); write("blind.tscn", SCENE.replace("game.gd", "blind.gd") % "")
    bad = lambda r: {k for k, v in r[2].items() if v[0] == "MEND"}
    assert town[0] == 0 and len(town[2]) == 6 and all(k == "OK" for k, _ in town[2].values()), town[1]
    assert shoved[0] == 0 and all(k == "OK" for k, _ in shoved[2].values()), shoved[1]
    assert bad(aslant) == {"speed with two keys against one"} and aslant[2]["speed with two keys against one"][1].startswith("1.41"), aslant[1]
    assert bad(sticky) == {"along a wall while pushing into it, part of full speed"}, sticky[1]
    assert {"until he stands after the key is let go", "turning round until he runs the other way"} <= bad(icy), icy[1]
    write("level.gd", LEVEL)
    for n, more in (("easy", ""), ("raft", "raft = true"), ("wall", "wide = 400.0"), ("gift", "gift = true")): write(n + ".tscn", SCENE.replace("game.gd", "level.gd") % more)
    def robot(name, *more):
        r = subprocess.run([godot, "--headless", "--path", tmp, "--fixed-fps", "60", "-s", probe.replace("feel_probe", "robot"), "--", f"res://{name}.tscn", "player=Hero", "goal=Goal", "left=go_left", "right=go_right", "jump=hop", *more], capture_output=True, text=True, timeout=120, env=dict(os.environ, HOME=tmp, XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp))
        said = r.stdout + r.stderr; assert "SCRIPT ERROR" not in said, said[-2500:]; return r.returncode, said
    with ThreadPoolExecutor(3) as pool: easy, raft, wall, gift, alone = pool.map(lambda a: robot(*a), [("easy",), ("raft",), ("wall", "seconds=60"), ("gift", "still"), ("easy", "still", "seconds=20")])
    assert easy[0] == 0 and "FINISHED after" in easy[1] and "NOT" not in easy[1] and "thrown back 0 times" in easy[1], easy[1]
    assert raft[0] == 0 and "NOT" not in raft[1], raft[1]
    assert wall[0] == 1 and "NOT FINISHED" in wall[1] and ("x 672" in wall[1] or "x 624" in wall[1]), wall[1]
    assert gift[0] == 1 and "WON BY STANDING STILL" in gift[1], gift[1]; assert alone[0] == 0 and "NOT FINISHED" in alone[1], alone[1]
    with ThreadPoolExecutor(4) as pool: doors, shut, blind, place = pool.map(lambda a: robot(*a), [("doors", "goal=door", "via=Well", *high), ("shut", "goal=door", "seconds=30", *high), ("blind", "goal=door", "seconds=120", *high), ("doors", "goal=door", "via=600,500", *high)]); assert place[0] == 0, place[1]
    assert doors[0] == 0 and "FINISHED" in doors[1] and "NOT" not in doors[1] and "Reached 2" in doors[1], doors[1]; assert shut[0] == 1 and "NOT FINISHED" in shut[1], shut[1]; assert blind[0] == 0 and "feel for the walls" in blind[1] and "NOT" not in blind[1].replace("NOTE", ""), blind[1]
    at = lambda r, w: next(v for k, v in r[2].items() if w in k)
    assert good[0] == 0 and all(k == "OK" for k, _ in good[2].values()), good[1]
    assert at(good, "before landing")[1].startswith("8") and at(good, "after the edge")[1].startswith("6"), good[1]
    assert at(middle, "before landing") [1].startswith("4") and at(middle, "after the edge")[1].startswith("3") and at(middle, "after the edge")[0] == "LOOK", middle[1]
    assert at(good, "moves after")[1].startswith("1"), good[1]; assert at(behind, "moves after") == ("MEND", "8.0 steps") and at(behind, "leaves the ground")[0] == "MEND", behind[1]
    for w in ("stands after", "short press", "before landing", "after the edge"): assert at(stiff, w)[0] == "MEND", (w, stiff[1])
    assert at(stiff, "falling")[0] != "OK", stiff[1]; assert title[2] == good[2], title[1]; low = lambda r: {k: v for k, v in r[2].items() if "height" not in k}; assert low(boat) == low(good) and "NOTE" in boat[1], boat[1]  # a pixel more or less from where he came down
    assert stuck[0] == 2 and "start=ACTION" in stuck[1], stuck[1]; assert wrong[0] == 2 and 'no action "fly"' in wrong[1] and "hop" in wrong[1], wrong[1]
print("PASS: feel_probe.gd measures the heroes' real numbers (8 early, 6 late, 7 behind), finds six planted faults, and gets past a title and out of a boat; robot.gd learns to cross a moving raft and names the hole nobody can jump; from above: too fast aslant, sticky walls and ice are found, a shove is not taken for his running, and the robot finds its way through a gap, fetches and brings, also where walls can only be felt")
