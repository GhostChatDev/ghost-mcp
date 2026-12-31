extends SceneTree
## Plays a 3D Godot game like a referee and measures how it feels, in steps of 1/60 s and in metres. Seen from behind, from above or through his own eyes.
##   godot --headless --path GAME --fixed-fps 60 -s /full/path/feel_probe_3d.gd -- res://main.tscn [player=Hero] [jump=jump] [forward=move_forward]
##     [back=...] [left=...] [right=...] [start=ui_accept] [set=scene_property:value] [json=/full/path/OUT.json] [before=OLD.json]
##   ... feel_probe_3d.gd -- res://main.tscn hit=attack foe=enemy [reach=1.6]      how a blow or a shot feels, instead of running and jumping
## player: a node's name or its group; without it the group "player" or the only CharacterBody3D. Keys with usual names are found by themselves.
## It runs each way and measures where he goes, so it does not matter whether the keys follow the camera, the hero or the world.
## The camera: does he tremble in the picture (also on a 144 Hz screen: it starts itself once more for that), does a wall come between, does it end up in a wall.
## hit: it sets the nearest foe in front of him and plays the same moment twice with the same dice, once without the key: what differs, the blow did.
## Every try starts the scene anew. MEND = most players feel it (exit 1), LOOK = your taste. The mouse is only measured when the game turns without a
## captured mouse, or in a window (the same line without --headless).

const FAR := 12
const WAYS: PackedStringArray = ["forward", "back", "left", "right"]
const OTHER := {"forward": "back", "back": "forward", "left": "right", "right": "left"}
const USUAL := {"forward": "forward move_forward forwards move_forwards walk_forward player_forward move_up up ui_up", "back": "back move_back backward move_backward backwards move_backwards walk_back walk_backward player_back move_down down ui_down",
	"left": "left move_left strafe_left walk_left player_left ui_left", "right": "right move_right strafe_right walk_right player_right ui_right", "jump": "jump move_jump player_jump ui_accept"}
const WINDOW := 80
const CLOCKS := "freeze|hitstop|hit_stop|stop|shake|trauma|flash|pause|buffer"        # counters of the effects themselves: they run while the picture stands
var scene_path := ""
var say := {"player": "", "forward": "", "back": "", "left": "", "right": "", "jump": "", "start": "", "json": "", "set": "", "hit": "", "foe": "enemy", "reach": "", "before": "", "fast": ""}
var game: Node
var hero: Node3D
var rows: Array[Dictionary] = []
var picture := Vector2i(1152, 648)
var pace := 0.1                              # metres he runs in one step: small things are measured by it


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a and say.has(a.get_slice("=", 0)): say[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
		elif scene_path == "": scene_path = a
	if not ResourceLoader.exists(scene_path): return _stop("There is no scene \"%s\". First word after -- : res://main.tscn" % scene_path)
	for k: String in USUAL:
		if say[k] != "": continue
		for name: String in USUAL[k].split(" "):
			if InputMap.has_action(name) and say[k] == "": say[k] = name
	for k in _used():
		if k == "jump" and say.jump == "": continue
		if not InputMap.has_action(say[k]): return _stop("The game has no action \"%s\" for %s. It has: %s. Say it with %s=..." % [say[k], k, ", ".join(InputMap.get_actions().filter(func(x): return not str(x).begins_with("ui_")).map(func(x): return str(x))), k])
	if ProjectSettings.get_setting("physics/common/physics_ticks_per_second") != 60: print("NOTE: this game counts %d steps a second, not 60" % ProjectSettings.get_setting("physics/common/physics_ticks_per_second"))
	picture = Vector2i(ProjectSettings.get_setting("display/window/size/viewport_width"), ProjectSettings.get_setting("display/window/size/viewport_height"))
	await process_frame
	if DisplayServer.get_name() == "headless": root.size = picture              # without a screen the picture is only 64 wide
	if say.fast != "": await _measure_fast()
	elif say.hit != "": await _measure_hit()
	else: await _measure()


func _stop(why: String) -> void:
	print(why)
	quit(2)


func _used() -> Array: return Array(WAYS) + (["hit"] if say.hit != "" else ["jump"])


func _keys(down: Array) -> void:
	for k in _used():
		var a: String = say[k]
		if a == "": continue
		if k in down and not Input.is_action_pressed(a): _press(a, true)
		elif not k in down and Input.is_action_pressed(a): _press(a, false)


func _press(action: String, down: bool) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = down
	e.strength = 1.0 if down else 0.0
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _find() -> Node3D:
	if say.player != "":
		var n := game if str(game.name) == say.player else game.find_child(say.player, true, false)
		if n is Node3D: return n
		for m in get_nodes_in_group(say.player): if m is Node3D: return m
		return null
	for m in get_nodes_in_group("player"): if m is Node3D: return m
	var all := game.find_children("*", "CharacterBody3D", true, false)
	return all[0] if all.size() == 1 else null


## Starts the scene anew and lets the hero come to rest on the ground
func _fresh() -> bool:
	_keys([])
	if is_instance_valid(game): game.free()
	paused = false
	Engine.time_scale = 1.0
	seed(7)
	game = load(scene_path).instantiate()
	root.add_child(game)
	current_scene = game
	if say.set != "":
		for s in say.set.split(","): game.set(s.get_slice(":", 0), str_to_var(s.get_slice(":", 1)))
	await physics_frame
	if say.start != "":
		_press(say.start, true)
		await physics_frame
		await physics_frame
		_press(say.start, false)
	var still := 0
	var was := Vector3.INF
	for i in 900:
		await physics_frame
		hero = _find()
		if hero == null: continue
		still = still + 1 if _down() and hero.global_position.distance_to(was) < 0.002 else 0
		was = hero.global_position
		if still > 12: return true
	return false


func _down() -> bool:
	if hero.has_method("is_on_floor"): return hero.is_on_floor()
	for name in ["on_floor", "grounded", "is_grounded", "on_ground"]:
		if hero.get(name) is bool: return hero.get(name)
	return true


func _cam() -> Camera3D: return hero.get_viewport().get_camera_3d()
func _own_eyes(c: Camera3D) -> bool: return c != null and _flat(c.global_position - hero.global_position).length() < 0.6 and absf(c.global_position.y - hero.global_position.y) < 2.6
func _flat(v: Vector3) -> Vector3: return Vector3(v.x, 0, v.z)


## Where he is in the picture, counted in its pixels. INF: behind the camera.
func _on_screen(c: Camera3D, p: Vector3) -> Vector2: return Vector2.INF if c == null or c.is_position_behind(p) else c.unproject_position(p)


## Plays keys step by step: what(step) gives the keys held. Returns what was seen after every step; the first is before the first key.
func _play(steps: int, what: Callable, see := false) -> Array:
	var seen: Array = []
	if not await _fresh(): return seen
	seen.append(_seen(see))
	for i in steps:
		_keys(what.call(i))
		await physics_frame
		if not is_instance_valid(hero) or not is_instance_valid(game): break
		seen.append(_seen(see))
	_keys([])
	return seen


func _seen(see: bool) -> Dictionary:
	var s := {"at": hero.global_position, "down": _down(), "yaw": _yaws()}
	var c := _cam()
	if not see or c == null: return s
	var middle := hero.global_position + Vector3.UP * 0.9
	s.eyes = _own_eyes(c)
	s.near = c.global_position.distance_to(middle) < 1.8      # pulled in before a wall: then he fills the picture
	s.px = _on_screen(c, middle)
	s.inside = _solid_at(c)
	s.hidden = _between(c, middle)
	return s


## Something that never moves stands between the camera and his head as well as his middle
func _between(c: Camera3D, middle: Vector3) -> bool:
	for to: Vector3 in [middle, middle + Vector3.UP * 0.6]:
		var ray := PhysicsRayQueryParameters3D.create(c.global_position, to)
		if hero is CollisionObject3D: ray.exclude = [hero.get_rid()]
		var hit := hero.get_world_3d().direct_space_state.intersect_ray(ray)
		if hit.is_empty() or not _fixed(hit.collider): return false
	return true


func _solid_at(c: Camera3D) -> bool:
	var spot := PhysicsPointQueryParameters3D.new()
	spot.position = c.global_position
	return hero.get_world_3d().direct_space_state.intersect_point(spot).any(func(h): return _fixed(h.collider))


func _fixed(o: Object) -> bool: return o is Node and not hero.is_ancestor_of(o) and not o is CharacterBody3D and not o is RigidBody3D and not o is Area3D


## Which way he and each part of him looks; the camera and what carries it are left out
func _yaws() -> Dictionary:
	var out := {}
	var c := _cam()
	for n: Node in ([hero] + hero.find_children("*", "Node3D", true, false)).slice(0, 40):
		if n is Node3D and not n is Camera3D and not n is SpringArm3D and (c == null or not n.is_ancestor_of(c) or n == hero): out[n.get_path()] = atan2(n.global_basis.z.x, n.global_basis.z.z)
	return out


## The speed he has most of the time while he moves
func _steady(speed: Array) -> float:
	var most: float = speed.max()
	var moving := speed.filter(func(v): return v > most * 0.25)
	moving.sort()
	return moving[moving.size() / 2] if moving else 0.0


func _speeds(run: Array) -> Array: return range(1, run.size()).map(func(i): return _flat(run[i].at - run[i - 1].at).length())


func _measure() -> void:
	# First each way for four seconds: where is room, where an edge, where a wall, and what does the camera do
	var walks := {}
	var room := {}
	for w in WAYS:
		var way: String = w
		var walk := await _play(240, func(_i): return [way], true)
		if walk.size() < 30: return _stop("I cannot find the hero, or he never stands on the ground. Say player=NAME, and start=ACTION when a title comes first.")
		walks[w] = walk
		var far := 0
		while far + 1 < walk.size() and walk[far + 1].down: far += 1                  # until he falls off something
		room[w] = _flat(walk[mini(80, far)].at - walk[0].at).length()
	var best: String = "forward"
	for w in WAYS: if room[w] > room[best] * 1.1: best = w
	if room[best] < 0.2: return _stop("The hero does not move when \"%s\" is held. Are the actions right, does a title come first (start=ACTION)?" % say.forward)
	pace = _steady(_speeds(walks[best].slice(0, 80)))
	var speed := _speeds(walks[best])
	var first: int = speed.find_custom(func(v): return v > pace * 0.02) + 1
	_grade("he moves after the key", first, first <= 3, first > 6, "steps", "more than 3 steps feels like mud: read the keys in _physics_process and move in the same step")
	var full: int = speed.find_custom(func(v): return v > pace * 0.9) + 1
	_grade("until nearly full speed", full, full <= 15, false, "steps", "over 15 is heavy or ice")
	_row("OK", "he runs", "%.1f m a second" % (pace * Engine.physics_ticks_per_second), "")
	var steps := clampi(full + 12, 24, 60)
	var run := await _play(steps + 60, func(i): return [best] if i < steps else [])
	var stop: int = _speeds(run).slice(steps).find_custom(func(v): return v < pace * 0.05) + 1
	if stop < 1: _row("MEND", "until he stands after the key is let go", "more than 60 steps", "he slides: more friction")
	else: _grade("until he stands after the key is let go", stop, stop <= 15, stop > 30, "steps", "he slides on: more friction on the ground")

	# The other way at full speed: when does he run there, when does his body look there
	var turn := await _play(steps + 70, func(i): return [best] if i < steps else [OTHER[best]])
	var dir := _flat(turn[steps].at - turn[steps - 8].at).normalized()
	var back := -1
	for i in range(steps + 1, turn.size()):
		if _flat(turn[i].at - turn[i - 1].at).dot(dir) < -pace * 0.7:
			back = i - steps
			break
	_grade("turning round until he runs the other way", back if back > 0 else 70, back > 0 and back <= 12, back < 0 or back > 24, "steps", "turning must be quicker than starting: brake harder when the key points the other way")
	var parts: Dictionary = turn[steps].yaw
	for part: NodePath in parts:                                                      # the first part of him that turns round is the one one sees
		if not turn[-1].yaw.has(part) or absf(angle_difference(parts[part], turn[-1].yaw[part])) < 2.2: continue
		var there := turn.size()
		for i in range(turn.size() - 1, steps, -1):
			if absf(angle_difference(turn[i].yaw.get(part, 9.0), turn[-1].yaw[part])) > 0.35: break
			there = i
		_grade("his body looks the way he runs after", there - steps, there - steps <= 14, there - steps > 32, "steps", "he runs sideways or backwards that long: turn the body faster, with rotate_toward or lerp_angle")
		break

	# Two keys at once
	var side: String = ("left" if room.left >= room.right else "right") if best in ["forward", "back"] else ("forward" if room.forward >= room.back else "back")
	if room[side] > pace * 20:
		var both := await _play(steps + 20, func(_i): return [best, side])
		var fast := _steady(_speeds(both)) / pace
		_grade("speed with two keys against one", fast, fast < 1.08 and fast > 0.9, fast > 1.2, "", "running aslant is too fast: use Input.get_vector() or normalized()" if fast > 1 else "running aslant is slower")
	else: _row("LOOK", "speed with two keys against one", "not measured", "no room at the start")
	await _camera(walks, best)
	if say.jump != "": await _jumping(walks)
	await _mouse()
	_report()


func _camera(walks: Dictionary, best: String) -> void:
	if not walks[best][0].has("px"): return print("NOTE: no Camera3D is in use, so the camera is not measured")
	if walks[best][0].eyes: print("NOTE: seen through his own eyes, so he is not looked for in the picture")
	var all := 0
	var hidden := 0
	var inside := 0
	var out := 0
	for w: String in walks:
		for s: Dictionary in walks[w]:
			if not s.has("px") or not s.down: continue
			all += 1
			inside += int(s.inside)
			hidden += int(not s.eyes and s.hidden)
			out += int(not s.eyes and not s.near and (s.px == Vector2.INF or not Rect2(Vector2.ZERO, picture).has_point(s.px)))
	_grade("camera: inside a wall or the ground in this share of the steps", float(inside) / maxi(1, all), inside == 0, inside > 3, "", "one sees through the world: a SpringArm3D with a small ball as its shape, or keep a head's distance to walls (camera-systems)")
	if walks[best][0].eyes: return
	_grade("camera: a wall stands between it and him in this share of the steps", float(hidden) / maxi(1, all), hidden == 0, hidden > all * 0.08, "", "one loses him: a SpringArm3D that pulls the camera in, or make the wall see-through (camera-systems)")
	if out > 3: _row("MEND", "camera: he stays in the picture", "no, he runs out of it", "follow faster, or look at him (camera-systems)")
	var here := _tremble(walks[best].map(func(s): return s.px), walks[best].map(func(s): return s.at))
	if here.steps > 10: _grade("camera: he trembles in the picture in this share of the steps", here.share, here.share < 0.05, here.share > 0.25, "(up to %.1f px)" % here.most, "move camera and hero in the same step: both in _physics_process (camera-systems)")
	# The same on a fast screen. This script starts itself once more, for one more picture rate
	var file := OS.get_cache_dir().path_join("feel_fast_%d.json" % OS.get_process_id())
	var me := ProjectSettings.globalize_path((get_script() as Script).resource_path)
	var line := OS.get_cmdline_args()
	for i in line.size() - 1: if line[i] in ["-s", "--script"]: me = line[i + 1]
	var words: PackedStringArray = []
	for a in OS.get_cmdline_user_args(): if not a.begins_with("json=") and not a.begins_with("before="): words.append(a)
	OS.execute(OS.get_executable_path(), PackedStringArray((["--headless"] if DisplayServer.get_name() == "headless" else []) + ["--path", ProjectSettings.globalize_path("res://"), "--fixed-fps", "144", "-s", me, "--"]) + words + PackedStringArray(["fast=" + best, "json=" + file]))
	var told: Variant = JSON.parse_string(FileAccess.get_file_as_string(file)) if FileAccess.file_exists(file) else null
	if FileAccess.file_exists(file): DirAccess.remove_absolute(file)
	if not told is Dictionary or told.steps < 20: return _row("LOOK", "camera: on a screen with 144 pictures a second", "not measured", "")
	_grade("camera: on a 144 Hz screen he trembles in this share of the pictures", told.share, told.share < 0.05, told.share > 0.25, "(up to %.1f px)" % told.most, "he moves 60 times a second, the camera 144 times: turn on physics/common/physics_interpolation, or move both in _physics_process")


## To and fro from picture to picture while he runs evenly: that is trembling, not a soft follow
func _tremble(px: Array, at: Array) -> Dictionary:
	var steps := 0
	var jerks := 0
	var most := 0.0
	for i in range(3, px.size()):
		if [px[i], px[i - 1], px[i - 2], px[i - 3]].has(Vector2.INF): continue
		if say.fast == "" and _flat(at[i] - at[i - 1]).length() < pace * 0.9: continue
		var a: Vector2 = (px[i] - px[i - 1]) - (px[i - 1] - px[i - 2])
		var b: Vector2 = (px[i - 1] - px[i - 2]) - (px[i - 2] - px[i - 3])
		steps += 1
		if a.dot(b) < 0 and minf(a.length(), b.length()) > 0.5:
			jerks += 1
			most = maxf(most, a.length())
	return {"steps": steps, "share": float(jerks) / maxi(1, steps), "most": most}


## Only for the second start with 144 pictures a second: where he is in every picture, as it is drawn (with the engine's own smoothing, when that is on)
func _measure_fast() -> void:
	var px: Array = []
	var at: Array = []
	if await _fresh():
		_keys([say.fast])
		for i in 260:
			await process_frame
			if not is_instance_valid(hero): break
			var c := _cam()
			if c == null or i < 100 or not _down(): continue                                 # first until he runs evenly
			var soft := is_physics_interpolation_enabled()
			var p := (hero.get_global_transform_interpolated() if soft else hero.global_transform).origin + Vector3.UP * 0.9
			if soft: p = c.global_transform * (c.get_global_transform_interpolated().affine_inverse() * p)
			px.append(_on_screen(c, p))
			at.append(p)
	var f := FileAccess.open(say.json, FileAccess.WRITE)
	f.store_string(JSON.stringify(_tremble(px, at)))
	f.close()
	quit()


func _jumping(walks: Dictionary) -> void:
	var hold := await _play(150, func(i): return ["jump"] if i < 50 else [])
	var tap := await _play(150, func(i): return ["jump"] if i < 2 else [])
	var high := _jump(hold, 0)
	var low := _jump(tap, 0)
	if high.is_empty(): return _row("LOOK", "jump", "none", "\"%s\" does not lift him: say jump=ACTION, or he has no jump" % say.jump)
	_grade("he leaves the ground after the key", high.first, high.first <= 4, high.first > 7, "steps", "a crouch before the jump may take 2 or 3 steps, not more")
	_row("OK", "jump: height", "%.2f m, %d steps up, %d down" % [high.height, high.up, high.fall], "")
	_grade("falling takes this much of the rising time", float(high.fall) / maxf(1, high.up), high.fall < high.up * 0.95, high.fall > high.up * 1.1, "", "he floats: more gravity on the way down (feel-tricks 5)")
	if not low.is_empty():
		_grade("a short press jumps this much of a long one", low.height / high.height, low.height < high.height * 0.8, low.height > high.height * 0.97, "", "every jump is the same height: cut the rise when the key is let go (feel-tricks 6)")
		var early := 0
		for n in range(1, FAR + 1):                # the second press comes n steps before the first jump lands
			var seen := await _play(low.land + 40, func(i): return ["jump"] if i < 2 or (i >= low.land - n and i < low.land - n + 2) else [])
			if _jump(seen, low.land + 1).is_empty(): break
			early = n
		_grade("a jump pressed before landing still counts", early, early >= 5, early < 3, "steps early%s" % (" or more" if early == FAR else ""), "keep the press for 8 steps (feel-tricks 2)")
	for w: String in walks:                                                             # an edge: he lost the ground without a jump
		var walk: Array = walks[w]
		var edge := -1
		for i in range(4, walk.size() - 3):
			if not walk[i].down and not walk[i + 1].down and not walk[i + 2].down and walk[i + 2].at.y < walk[i].at.y and _flat(walk[i].at - walk[i - 1].at).length() < pace * 3:
				edge = i
				break
		if edge < 0: continue
		var late := 0
		for n in range(0, FAR):                     # the step after he lost the ground is 1 late
			var seen := await _play(edge + n + 14, func(i): return [w, "jump"] if i >= edge + n and i < edge + n + 12 else [w])
			var up := false
			for i in range(edge + n + 1, seen.size()): up = up or (seen[i].at.y > seen[i - 1].at.y + 0.01 and i <= edge + n + 9 and not seen[i - 1].down)
			if not up: break
			late = n + 1
		return _grade("a jump pressed after the edge still counts", late, late >= 4, late < 2, "steps late%s" % (" or more" if late == FAR else ""), "let him jump for 6 steps after he left the ground (feel-tricks 1)")
	_row("LOOK", "a jump pressed after the edge", "not measured", "running each way for four seconds he never came to an edge")


## The first jump that starts at or after a step: how high, how long up and down, where it lands. Empty: there was none.
func _jump(seen: Array, from: int) -> Dictionary:
	var off := -1
	for i in range(maxi(from, 1), seen.size()):
		if seen[i].at.y > seen[i - 1].at.y + 0.01 and not seen[i].down:
			off = i
			break
	if off < 0: return {}
	var ground: float = seen[off - 1].at.y
	var peak := off
	for i in range(off, seen.size()):
		if seen[i].at.y > seen[peak].at.y: peak = i
		if seen[i].down and i > off + 1: return {"first": off, "height": seen[peak].at.y - ground, "up": peak - off + 1, "fall": i - peak, "land": i}
	return {"first": off, "height": seen[peak].at.y - ground, "up": peak - off + 1, "fall": seen.size() - peak, "land": seen.size()}


## The mouse: 200 dots to the right in one step, once as one message, once as ten. How soon and how far does the picture turn?
func _mouse() -> void:
	var turned := []
	for parts in [1, 10]:
		if not await _fresh() or _cam() == null: return
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		Input.use_accumulated_input = false
		await physics_frame
		var from := -_cam().global_basis.z
		for i in parts:
			var e := InputEventMouseMotion.new()
			e.relative = Vector2(200.0 / parts, 0)
			e.screen_relative = e.relative
			e.position = Vector2(picture) / 2
			Input.parse_input_event(e)
		var way := []
		for i in 45:
			await physics_frame
			way.append(rad_to_deg(from.angle_to(-_cam().global_basis.z)))
		turned.append(way)
	Input.use_accumulated_input = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var one: Array = turned[0]
	var end: float = one[-1]
	if end < 0.2: return print("NOTE: the mouse does not turn the picture here. If the game does turn with it, it waits for a captured mouse: run this line without --headless, or it needs a button held")
	var first: int = one.find_custom(func(v): return v > end * 0.02) + 1
	var there: int = one.find_custom(func(v): return v > end * 0.9) + 1
	_grade("mouse: the picture turns after", first, first <= 2, first > 4, "steps", "turn in _input or _unhandled_input at once, not later in a timer")
	_grade("mouse: until it has turned nearly all the way", there, there <= 6, there > 14, "steps", "smoothing makes aiming swim: none for aiming, a little for a camera behind him")
	var kept: float = turned[1][-1] / end
	_grade("mouse: a quick move in ten messages turns this much of one message", kept, kept > 0.95 and kept < 1.05, kept < 0.8 or kept > 1.2, "", "messages get lost: add them up (look += event.relative), do not overwrite, and never multiply them by delta")


# ---- a blow -----------------------------------------------------------------------------------------------------------------------------
## What a node and all below it look like and know, as numbers that can be compared between two tries
func _state(n: Node, clocks: RegEx) -> Array:
	var all: Array = []
	for m: Node in [n] + n.find_children("*", "", true, false):
		if m is Node3D: all.append_array([m.transform, m.visible])
		if m is AnimationPlayer and m.is_playing(): all.append_array([m.current_animation, snappedf(m.current_animation_position, 0.001)])
		if m is AnimationTree and m.get("parameters/playback") is AnimationNodeStateMachinePlayback: all.append_array([m.get("parameters/playback").get_current_node(), snappedf(m.get("parameters/playback").get_current_play_position(), 0.001)])
		for v in m.get_property_list():
			if not v.usage & PROPERTY_USAGE_SCRIPT_VARIABLE or clocks.search(str(v.name).to_lower()): continue
			var x: Variant = m.get(v.name)
			if typeof(x) in [TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING, TYPE_STRING_NAME, TYPE_VECTOR2, TYPE_VECTOR3, TYPE_COLOR]: all.append(x)
			elif x is Array: all.append(x.size())
	return all


## How it is coloured and lit: what a flash changes
func _look(n: Node) -> Array:
	var all: Array = []
	for m: Node in [n] + n.find_children("*", "", true, false):
		if m is Light3D: all.append_array([m.light_energy, m.light_color, m.visible])
		if m is SpriteBase3D: all.append(m.modulate)
		if not m is GeometryInstance3D: continue
		all.append_array([m.transparency, m.visible])
		var paints: Array = [m.material_override, m.material_overlay]
		if m is MeshInstance3D and m.mesh: for i in m.mesh.get_surface_count(): paints.append(m.get_active_material(i))
		for p: Variant in paints:
			if p is BaseMaterial3D: all.append_array([p.albedo_color, p.emission_enabled, p.emission, p.emission_energy_multiplier])
			elif p is ShaderMaterial and p.shader:
				for u in p.shader.get_shader_uniform_list(): all.append(str(p.get_shader_parameter(u.name)))
				if m is GeometryInstance3D: for u in p.shader.get_shader_uniform_list(): all.append(str(m.get_instance_shader_parameter(u.name)))
			else: all.append(p == null)
	return all


func _foe() -> Node3D:
	var best: Node3D = null
	var all: Array = get_nodes_in_group(say.foe)
	if all.is_empty() and game.find_child(say.foe, true, false): all = [game.find_child(say.foe, true, false)]
	for f in all:
		if f is Node3D and f.is_visible_in_tree() and (best == null or f.global_position.distance_to(hero.global_position) < best.global_position.distance_to(hero.global_position)): best = f
	return best


func _ground(at: Vector3, not_him: Node3D) -> float:
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 1.0, at + Vector3.DOWN * 6.0)
	for n: Node in [not_him, hero] + not_him.find_children("*", "CollisionObject3D", true, false): if n is CollisionObject3D: ray.exclude = ray.exclude + [n.get_rid()]
	var hit := hero.get_world_3d().direct_space_state.intersect_ray(ray)
	return hit.position.y if hit else NAN


## One try: he takes some steps forward, the foe is set down in front of him, then `what(i)` gives the keys at each picture. {} when there is no foe.
func _strike(reach: float, what: Callable) -> Dictionary:
	if not await _fresh(): return {}
	var foe := _foe()
	if foe == null: return {}
	var from := hero.global_position
	for i in 24:
		_keys(["forward"] if i < 14 else [])
		await physics_frame
	var c := _cam()
	var dir := _flat(-c.global_basis.z).normalized() if c and _own_eyes(c) else _flat(hero.global_position - from).normalized()
	if dir.length() < 0.5: dir = _flat(-hero.global_basis.z).normalized()
	var spot := hero.global_position + dir * reach
	var stood := foe.global_position.y - _ground(foe.global_position, foe)
	var floor_ := _ground(spot, foe)
	spot.y = floor_ + stood if not is_nan(stood) and not is_nan(floor_) and absf(stood) < 3.0 else foe.global_position.y
	foe.global_position = spot
	if foe is RigidBody3D: PhysicsServer3D.body_set_state(foe.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, foe.global_transform)
	for i in 6: await process_frame
	if not is_instance_valid(foe) or not is_instance_valid(hero): return {}
	var clocks := RegEx.create_from_string(CLOCKS)
	from = foe.global_position
	var out := {"dir": dir, "seen": []}
	var due := Time.get_ticks_usec()
	for i in WINDOW:
		_keys(what.call(i))
		await process_frame
		if not is_instance_valid(hero) or not is_instance_valid(game): break
		var here := is_instance_valid(foe) and foe.is_inside_tree() and not foe.is_queued_for_deletion()
		var sounds := 0
		var bits := 0
		for n: Node in root.find_children("*", "", true, false):
			if (n is AudioStreamPlayer or n is AudioStreamPlayer2D or n is AudioStreamPlayer3D) and n.playing: sounds += 1
			elif (n is GPUParticles3D or n is CPUParticles3D or n is GPUParticles2D or n is CPUParticles2D) and n.emitting: bits += 1
		out.seen.append({"hero": _state(hero, clocks), "at": hero.global_position, "foe": _state(foe, clocks) if here else ["gone"], "foe_at": foe.global_position if here else from, "look": _look(foe) if here else ["gone"], "here": here,
			"eye": _on_screen(_cam(), from + dir * 2.0 + Vector3.UP), "sounds": sounds, "bits": bits, "nodes": get_node_count(), "slow": paused or Engine.time_scale < 0.5})
		due += 16667                                             # in real time: a freeze may be counted by the wall clock
		OS.delay_usec(maxi(0, due - Time.get_ticks_usec()))
	_keys([])
	paused = false
	Engine.time_scale = 1.0
	return out


func _first(a: Array, b: Array, what: String, from := 0) -> int:
	for i in range(from, mini(a.size(), b.size())):
		if a[i][what] != b[i][what]: return i
	return -1


func _measure_hit() -> void:
	var blow := {}
	var calm := {}
	var contact := -1
	var at := 0.0
	for reach: float in ([float(say.reach)] if say.reach != "" else [1.6, 1.1, 2.2, 0.8, 3.0]):
		calm = await _strike(reach, func(_i): return [])
		blow = await _strike(reach, func(i): return ["hit"] if i < 4 else [])
		if blow.is_empty() or calm.is_empty(): return _stop("I find no hero or no foe called or grouped \"%s\" at the start of the scene. Say player=NAME foe=NAME" % say.foe)
		contact = _first(blow.seen, calm.seen, "foe")
		at = reach
		if contact >= 0: break
	var a: Array = blow.seen
	var b: Array = calm.seen
	var answer := _first(a, b, "hero")
	if answer < 0 and contact < 0: return _stop("\"%s\" changes neither the hero nor the foe. Is that the key of the blow?" % say.hit)
	if answer >= 0: _grade("blow: he answers the key", answer + 1, answer < 3, answer > 5, "steps", "the first picture of the blow comes at once, the wind-up is part of it")
	if contact < 0:
		_row("LOOK", "blow: it touches the foe", "never", "tried from 0.8 to 3 m in front of him: say reach=METRES, or it is hard to hit with it")
		return _report()
	_grade("blow: it touches after the key", contact + 1, contact < 14, contact > 26, "steps", "a light blow touches after 4 to 10 steps, a heavy one after 12 to 20")
	# The freeze: from the contact on, neither of them moves
	var held := 0
	for i in range(contact + 1, a.size()):
		if a[i].slow or (a[i].hero == a[i - 1].hero and a[i].foe_at == a[i - 1].foe_at): held += 1
		elif i <= contact + 2 and held == 0: continue            # some freeze one step after the touch
		else: break
	var acts := false
	for i in range(answer + 1, mini(contact + 1, a.size())): acts = acts or a[i].hero != a[i - 1].hero
	if not acts and held >= 20 or contact == 0 and held >= a.size() - 2: _row("LOOK", "blow: hit stop", "not measured", "nothing about him changes during the blow that a script can see: film it")
	else: _grade("blow: hit stop, both stand still", held, held >= 2 and held <= 14, held < 1 or held > 30, "steps", "hits feel like air: freeze 2 to 6 steps, for a shot 1 or 2 (feel-tricks 3)" if held < 2 else "the game seems to hang: over 14 only for the last blow")
	var push := 0.0
	for i in range(contact, mini(a.size(), b.size())): push = maxf(push, (a[i].foe_at - b[i].foe_at).dot(blow.dir))
	_grade("blow: the foe is pushed away", push, push >= 0.15, false, "m" if a[contact].here else "m (he is gone at once)", "the foe sells the blow: 0.3 to 1 m and back to rest (feel-tricks 3)")
	var shown := _first(a, b, "look", contact)
	if shown < 0: _row("LOOK" if a[contact].here else "OK", "blow: colour or light of the foe changes after", "never", "a white flash of 2 or 3 steps on the contact picture: material_overlay is the easy way (game-feel)")
	else: _grade("blow: colour or light of the foe changes after", shown - contact, shown - contact <= 1, false, "steps", "on the contact picture itself, not later")
	var loud := -1
	for i in range(maxi(0, contact - 2), mini(a.size(), b.size())):
		if a[i].sounds > b[i].sounds:
			loud = i
			break
	if loud < 0: _row("MEND", "blow: a sound on the contact", "none", "half of the weight is sound: a crack, a thump and an echo (feel-tricks 18)")
	else: _grade("blow: the sound comes after the contact", maxi(0, loud - contact), loud - contact <= 1, loud - contact > 4, "steps", "sound and picture must be one: start it in the step of the hit")
	var bits := 0
	for i in range(contact, mini(contact + 8, mini(a.size(), b.size()))): bits = maxi(bits, a[i].bits + a[i].nodes - b[i].bits - b[i].nodes)
	_grade("blow: new things on the contact (sparks, dust, numbers)", bits, bits > 0, false, "", "none seen: sparks at the point of contact, away from the blow (hit-sparks-and-dust)")
	_shake(a, b, contact)
	# How long he is stuck, and whether a press in that time is kept
	var go := await _strike(at, func(i): return ["hit"] if i < 4 else ["back"])
	var free := -1
	for i in range(5, go.seen.size() - 1):
		if _flat(go.seen[i].at - go.seen[i - 1].at).length() > 0.02 and _flat(go.seen[i + 1].at - go.seen[i].at).length() > 0.02 and (go.seen[i + 1].at - go.seen[i - 1].at).dot(blow.dir) < 0:
			free = i
			break
	if free < 0: _row("MEND", "blow: he can walk away after", "more than %d steps" % WINDOW, "stuck in the blow: let the end of a blow that hit be cut short (feel-tricks 8)")
	else:
		_grade("blow: he can walk away after", free, free <= 30, free > 45, "steps", "stuck in the blow: let the end of a blow that hit be cut short (feel-tricks 8)")
		if free > 8:                                              # who walks while he strikes or shoots is never stuck: then this says nothing
			var press := maxi(6, free - 8)
			var again := await _strike(at, func(i): return ["hit"] if i < 4 or (i >= press and i < press + 4) else [])
			var kept := not again.is_empty() and _first(again.seen, a, "hero", press) >= 0
			_row("OK" if kept else "LOOK", "blow: a second press 8 steps too early", "counts" if kept else "is lost", "" if kept else "keep it for 8 steps, or a chain of blows feels deaf (feel-tricks 2)")
	_report()


## The trembling alone: how far a fixed place in the world moves in the picture, without the calm way of the camera (the middle of seven pictures)
func _shake(a: Array, b: Array, contact: int) -> void:
	var moved: Array = []
	for i in mini(a.size(), b.size()): moved.append(a[i].eye - b[i].eye if a[i].eye != Vector2.INF and b[i].eye != Vector2.INF else Vector2.ZERO)
	var shake := 0.0
	var ends := 0
	for i in range(contact, moved.size()):
		var mid := Vector2.ZERO
		var part := moved.slice(maxi(0, i - 3), i + 4)
		for m: Vector2 in part: mid += m / part.size()
		var off: float = (moved[i] - mid).length()
		shake = maxf(shake, off)
		if off > 0.6: ends = i - contact
	if shake <= 0.6: return _row("LOOK", "blow: the picture shakes", "no", "nothing for a light blow, 3 to 8 px for a heavy one (game-feel)")
	_grade("blow: the picture shakes", shake, shake <= 16.0, shake > 40.0, "px", "too much: one loses the hero")
	_grade("blow: and is quiet again after", ends, ends <= 24, ends >= moved.size() - contact - 5, "steps", "it does not end: count it down, and set the offset to zero at the end")


func _row(kind: String, what: String, got: String, tip: String) -> void:
	rows.append({"kind": kind, "what": what, "got": got, "tip": tip})


func _grade(what: String, value: float, good: bool, bad: bool, unit: String, tip: String) -> void:
	_row("MEND" if bad else "OK" if good else "LOOK", what, ("%s %s" % [String.num(value, 2), unit]).strip_edges(), "" if good and not bad else tip)


func _report() -> void:
	var mend := 0
	var was := {}
	if say.before != "":
		var old: Variant = JSON.parse_string(FileAccess.get_file_as_string(say.before))
		if old is Array: for r in old: was[r.what] = r
		else: print("NOTE: before=%s is no json of this probe" % say.before)
	for r in rows:
		mend += int(r.kind == "MEND")
		var then: String = ""
		if was.has(r.what) and was[r.what].got != r.got: then = "   (before: %s%s)" % [was[r.what].got, ", now better" if was[r.what].kind != "OK" and r.kind == "OK" else ", NOW WORSE" if was[r.what].kind == "OK" and r.kind != "OK" else ""]
		print("%s %s: %s%s%s" % [r.kind.rpad(4), r.what, r.got, then, ". " + r.tip if r.tip else ""])
	if say.json != "":
		var f := FileAccess.open(say.json, FileAccess.WRITE)
		f.store_string(JSON.stringify(rows, " "))
		f.close()
	print("%d to mend. Numbers say that he answers, not that it is fun: film it and let somebody play." % mend)
	quit(1 if mend else 0)
