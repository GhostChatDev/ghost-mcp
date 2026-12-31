extends SceneTree
## Plays a Godot game like a referee and measures how it feels, in steps of 1/60 s. No screen needed, some seconds long:
##   godot --headless --path GAME --fixed-fps 60 -s /full/path/feel_probe.gd -- res://main.tscn [player=Hero] [jump=ui_accept] [left=ui_left]
##     [right=ui_right] [above up=ui_up down=ui_down] [start=ui_accept] [set=room_property:value] [json=/full/path/OUT.json] [before=OLD.json]
##   ... feel_probe.gd -- res://main.tscn hit=attack foe=enemy [reach=60]      how a blow feels, instead of running and jumping
## player: a node's name or its group; without it the only CharacterBody2D or the group "player". start: pressed first, to get past a title.
## above: the game is seen from above and has no jump. Then it measures running, the diagonal, turning round and walls.
## hit: the key of the blow, foe: a name or group. He walks to the nearest foe and strikes; the same moment is played once more without the blow,
## with the same dice: what differs, the blow did. before: the json of an earlier run, to see what your change did to each number.
## Every try starts the scene anew with the same dice, so two tries differ only in the keys. MEND = most players feel it (exit 1), LOOK = your taste.

const FAR := 12
var scene_path := ""
var say := {"player": "", "left": "left", "right": "right", "jump": "jump", "up": "up", "down": "down", "start": "", "json": "", "set": "", "hit": "", "foe": "enemy", "reach": "", "before": ""}
var game: Node
var hero: Node2D
var rows: Array[Dictionary] = []
var walked := false
var above := false


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a == "above": above = true
		elif "=" in a and say.has(a.get_slice("=", 0)): say[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
		elif scene_path == "": scene_path = a
	if not ResourceLoader.exists(scene_path): return _stop("There is no scene \"%s\". First word after -- : res://main.tscn" % scene_path)
	for k in _used():
		if not InputMap.has_action(say[k]): return _stop("The game has no action \"%s\". It has: %s. Say it with %s=..." % [say[k], ", ".join(InputMap.get_actions().filter(func(x): return not str(x).begins_with("ui_")).map(func(x): return str(x))), k])
	if ProjectSettings.get_setting("physics/common/physics_ticks_per_second") != 60: print("NOTE: this game counts %d steps a second, not 60" % ProjectSettings.get_setting("physics/common/physics_ticks_per_second"))
	await process_frame
	if say.hit != "": await _measure_hit()
	elif above: await _measure_above()
	else: await _measure()


func _stop(why: String) -> void:
	print(why)
	quit(2)


func _used() -> Array:
	if say.hit != "": return ["left", "right", "hit"] + (["up", "down"] if above else [])
	return ["left", "right", "up", "down"] if above else ["left", "right", "jump"]


func _keys(down: Array) -> void:
	for k in _used():
		var a: String = say[k]
		if k in down and not Input.is_action_pressed(a): _press(a, true)
		elif not k in down and Input.is_action_pressed(a): _press(a, false)


func _press(action: String, down: bool) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = down
	e.strength = 1.0 if down else 0.0
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _find() -> Node2D:
	if say.player != "":
		var n := game if str(game.name) == say.player else game.find_child(say.player, true, false)
		if n is Node2D: return n
		for m in get_nodes_in_group(say.player): if m is Node2D: return m
		return null
	for m in get_nodes_in_group("player"): if m is Node2D: return m
	var all := game.find_children("*", "CharacterBody2D", true, false)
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
	var was := Vector2.INF
	for i in 3000:                                          # some games begin in a boat, a lift, a fall: after 4 s he walks right until he stands
		await physics_frame
		hero = _find()
		if hero == null:
			if i > 400: return false
			continue
		still = still + 1 if _down() and hero.global_position.distance_to(was) < 0.05 else 0
		was = hero.global_position
		if still > 12: return true
		if i > 240 and i % 4 == 0: _keys([] if _down() else ["right"])
		if i == 241 and not _down() and not walked:
			walked = true
			print("NOTE: he does not stand when the scene starts, so he goes right until he does")
	return false


func _down() -> bool:
	if above: return true
	if hero.has_method("is_on_floor"): return hero.is_on_floor()
	if say.hit != "" and hero.get("on_floor") == null and hero.get("grounded") == null: return true      # for a blow he need not know the ground
	return hero.get("on_floor") == true or hero.get("grounded") == true


## Plays keys step by step: what(step) gives the keys held. Returns where he was after every step, and whether he stood.
func _play(steps: int, what: Callable) -> Array:
	var seen: Array = []
	if not await _fresh(): return seen
	seen.append([hero.global_position, true, _on_screen(), _eye()])
	for i in steps:
		_keys(what.call(i))
		await physics_frame
		if not is_instance_valid(hero) or not is_instance_valid(game): break
		seen.append([hero.global_position, _down(), _on_screen(), _eye()])
	_keys([])
	return seen


func _on_screen() -> Vector2: return hero.get_global_transform_with_canvas().origin
func _eye() -> Vector2: return hero.get_viewport().canvas_transform.origin


## The camera while he runs: does the picture tremble, does he stay in it, how much of it lies ahead of him?
func _camera(run: Array, way: Vector2, top: float) -> void:
	if run.size() < 60 or run[0][3].distance_to(run[-1][3]) < 40.0: return print("NOTE: the camera did not move while he ran, so it is not measured (one fixed picture, or drawn without a Camera2D)")
	var wide: Vector2 = hero.get_viewport_rect().size
	var jerks := 0
	var most := 0.0
	var steps := 0
	var gone := false
	var last := Vector2.INF
	for i in range(3, run.size()):
		var p: Vector2 = run[i][2]
		var goes: bool = absf((run[i][3] - run[i - 1][3]).dot(way)) > top * 0.4            # at the edge of the map it has to stop: that is no fault
		if goes and i > 45: last = p
		gone = gone or goes and run[i][1] and (absf(way.x) > 0 and (p.x < 0 or p.x > wide.x) or absf(way.y) > 0 and (p.y < 0 or p.y > wide.y))
		if run[i][0].distance_to(run[i - 1][0]) < top * 0.9: continue                    # only while he runs evenly
		var a: float = (run[i][2] - run[i - 1][2]).dot(way)
		var b: float = (run[i - 1][2] - run[i - 2][2]).dot(way)
		var c: float = (run[i - 2][2] - run[i - 3][2]).dot(way)
		steps += 1
		if (a - b) * (b - c) < 0 and minf(absf(a - b), absf(b - c)) > 0.4:               # to and fro, step by step: that is trembling, not a soft follow
			jerks += 1
			most = maxf(most, absf(a - b))
	if gone: _row("MEND", "camera: he stays in the picture", "no, he runs out of it", "follow faster, or set limits (camera-systems)")
	if steps > 10: _grade("camera: he trembles in the picture in this share of the steps", float(jerks) / steps, jerks < steps * 0.05, jerks > steps * 0.25, "(up to %.1f px)" % most, "move camera and hero in the same step: both in _physics_process, round neither or both (camera-systems)")
	if last == Vector2.INF: return
	var ahead := (wide.x - last.x) / wide.x if way.x > 0 else last.x / wide.x if way.x < 0 else (wide.y - last.y) / wide.y if way.y > 0 else last.y / wide.y
	_grade("camera: this much of the picture lies ahead of him", ahead, ahead >= 0.5, ahead < 0.35, "", "he runs into what he cannot see: look ahead (feel-tricks 7)")


# ---- a blow -----------------------------------------------------------------------------------------------------------------------------
const WINDOW := 80
const CLOCKS := "freeze|hitstop|hit_stop|stop|shake|trauma|flash|pause|buffer"        # counters of the effects themselves: they run while the picture stands


## What a node and all below it look like and know, as numbers that can be compared between two tries
func _state(n: Node, clocks: RegEx) -> Array:
	var all: Array = []
	for m: Node in [n] + n.find_children("*", "", true, false):
		if m is CanvasItem: all.append_array([m.transform if m is Node2D else m.position, m.visible])
		if m is AnimatedSprite2D: all.append_array([m.animation, m.frame, snappedf(m.frame_progress, 0.001)])
		elif m is Sprite2D: all.append(m.frame)
		if m is AnimationPlayer and m.is_playing(): all.append_array([m.current_animation, snappedf(m.current_animation_position, 0.001)])
		for v in m.get_property_list():
			if not v.usage & PROPERTY_USAGE_SCRIPT_VARIABLE or clocks.search(str(v.name).to_lower()): continue
			var x: Variant = m.get(v.name)
			if typeof(x) in [TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING, TYPE_STRING_NAME, TYPE_VECTOR2, TYPE_VECTOR2I, TYPE_COLOR]: all.append(x)
			elif x is Array: all.append(x.size())
	return all


## How it is coloured and lit: what a flash changes
func _look(n: Node) -> Array:
	var all: Array = []
	for m: Node in [n] + n.find_children("*", "CanvasItem", true, false):
		if not m is CanvasItem: continue
		all.append_array([m.modulate, m.self_modulate])
		if m.material is ShaderMaterial and m.material.shader:
			for u in m.material.shader.get_shader_uniform_list(): all.append(str(m.material.get_shader_parameter(u.name)))
	return all


func _foe() -> Node2D:
	var best: Node2D = null
	var all: Array = get_nodes_in_group(say.foe)
	if all.is_empty() and game.find_child(say.foe, true, false): all = [game.find_child(say.foe, true, false)]
	for f in all:
		if f is Node2D and f.is_visible_in_tree() and (best == null or f.global_position.distance_to(hero.global_position) < best.global_position.distance_to(hero.global_position)): best = f
	return best


func _toward(f: Node2D, reach: float) -> Array:
	var d := f.global_position - hero.global_position
	var keys: Array = []
	if absf(d.x) > (reach if not above else 6.0 if absf(d.y) > absf(d.x) else reach): keys.append("right" if d.x > 0 else "left")
	if above and absf(d.y) > (6.0 if absf(d.x) >= absf(d.y) else reach): keys.append("down" if d.y > 0 else "up")
	return keys


## One try: to the foe, then `what(i)` gives the keys at each picture. {} when he never gets there.
func _strike(reach: float, what: Callable) -> Dictionary:
	if not await _fresh(): return {}
	var foe := _foe()
	if foe == null: return {}
	for i in 600:
		if not is_instance_valid(foe) or not is_instance_valid(hero): return {}
		var keys := _toward(foe, reach)
		if keys.is_empty(): break
		if i == 599:                                             # a wall between them, or he runs away: then the foe comes to him, in both tries alike
			if not placed: print("NOTE: he does not reach the foe by walking, so I set the foe down beside him")
			placed = true
			foe.global_position = hero.global_position + Vector2(reach, 0)
			_keys(["right"])                                     # he looks at the foe
			await physics_frame
			break
		_keys(keys)
		await physics_frame
	_keys([])
	for i in 6: await process_frame                              # lets the run end, he still looks at the foe
	var clocks := RegEx.create_from_string(CLOCKS)
	var away := "left" if foe.global_position.x > hero.global_position.x else "right"
	var from := foe.global_position
	var out := {"away": away, "way": signf(from.x - hero.global_position.x), "seen": []}
	var due := Time.get_ticks_usec()
	for i in WINDOW:
		_keys(what.call(i, away))
		await process_frame
		if not is_instance_valid(hero) or not is_instance_valid(game): break
		var here := is_instance_valid(foe) and foe.is_inside_tree() and not foe.is_queued_for_deletion()
		var sounds := 0
		var bits := 0
		for n: Node in root.find_children("*", "", true, false):
			if (n is AudioStreamPlayer or n is AudioStreamPlayer2D) and n.playing: sounds += 1
			elif (n is GPUParticles2D or n is CPUParticles2D) and n.emitting: bits += 1
		out.seen.append({"hero": _state(hero, clocks), "at": hero.global_position, "foe": _state(foe, clocks) if here else ["gone"], "foe_at": foe.global_position if here else from, "look": _look(foe) if here else ["gone"], "here": here,
			"eye": _eye() + game.position if game is Node2D else _eye(), "sounds": sounds, "bits": bits, "nodes": get_node_count(), "slow": paused or Engine.time_scale < 0.5})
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
	for reach: float in ([float(say.reach)] if say.reach != "" else [60.0, 44.0, 30.0, 80.0, 110.0]):
		calm = await _strike(reach, func(_i, _a): return [])
		blow = await _strike(reach, func(i, _a): return ["hit"] if i < 4 else [])
		if blow.is_empty() or calm.is_empty(): return _stop("I find no foe called or grouped \"%s\" at the start of the scene. Say foe=NAME" % say.foe)
		contact = _first(blow.seen, calm.seen, "foe")
		if contact >= 0: break
	var a: Array = blow.seen
	var b: Array = calm.seen
	var answer := _first(a, b, "hero")
	if answer < 0 and contact < 0: return _stop("\"%s\" changes neither the hero nor the foe. Is that the key of the blow?" % say.hit)
	if answer >= 0: _grade("blow: he answers the key", answer + 1, answer < 3, answer > 5, "steps", "the first picture of the blow comes at once, the wind-up is part of it")
	if contact < 0:
		_row("LOOK", "blow: it touches the foe", "never", "tried from several distances: say reach=PIXELS, or it is hard to hit with it")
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
	if not acts and held >= 20: _row("LOOK", "blow: hit stop", "not measured", "nothing about him changes during the blow that a script can see: film it")
	else: _grade("blow: hit stop, both stand still", held, held >= 2 and held <= 14, held < 1 or held > 30, "steps", "hits feel like air: freeze 2 to 6 steps, in a duel 8 to 12 (feel-tricks 3)" if held < 2 else "the game seems to hang: over 14 only for the last blow")
	var push := 0.0
	for i in range(contact, a.size()): push = maxf(push, (a[i].foe_at - b[i].foe_at).x * blow.way) if not above else maxf(push, a[i].foe_at.distance_to(b[i].foe_at))
	var unit := "px" if a[contact].here else "px (he is gone at once)"
	_grade("blow: the foe is pushed away", push, push >= 4.0, false, unit, "the foe sells the blow: 8 to 20 px and back to rest (feel-tricks 3)")
	var shown := _first(a, b, "look", contact)
	_grade("blow: colour or light of the foe changes after", shown - contact if shown >= 0 else 99, shown >= 0 and shown - contact <= 1, shown < 0, "steps", "a white flash of 2 or 3 steps on the contact picture (game-feel); drawn by hand in _draw I cannot see it")
	if rows[-1].got.begins_with("99"): rows[-1].got = "never"; rows[-1].kind = "LOOK" if a[contact].here else "OK"
	var loud := -1
	for i in range(maxi(0, contact - 2), a.size()):
		if a[i].sounds > b[i].sounds:
			loud = i
			break
	if loud < 0: _row("MEND", "blow: a sound on the contact", "none", "half of the weight is sound: a crack, a thump and an echo (feel-tricks 18)")
	else: _grade("blow: the sound comes after the contact", maxi(0, loud - contact), loud - contact <= 1, loud - contact > 4, "steps", "sound and picture must be one: start it in the step of the hit")
	var bits := 0
	for i in range(contact, mini(contact + 8, a.size())): bits = maxi(bits, a[i].bits + a[i].nodes - b[i].bits - b[i].nodes)
	_grade("blow: new things on the contact (sparks, dust, numbers)", bits, bits > 0, false, "", "none seen: sparks at the point of contact, away from the blow (hit-sparks-and-dust)")
	var shake := 0.0
	var ends := 0
	var moved: Array = []
	for i in a.size(): moved.append(a[i].eye - b[mini(i, b.size() - 1)].eye)
	for i in range(contact, a.size()):                           # the trembling alone: what is left when the calm way of the camera (the middle of seven pictures) is taken away
		var calm_way := Vector2.ZERO
		var many := 0
		for k in range(maxi(0, i - 3), mini(a.size(), i + 4)):
			calm_way += moved[k]
			many += 1
		var off: float = (moved[i] - calm_way / many).length()
		shake = maxf(shake, off)
		if off > 0.6: ends = i - contact
	if shake <= 0.6: _row("LOOK", "blow: the picture shakes", "no", "nothing for a light blow, 3 to 8 px for a heavy one (game-feel)")
	else:
		_grade("blow: the picture shakes", shake, shake <= 16.0, shake > 40.0, "px", "too much: one loses the hero")
		_grade("blow: and is quiet again after", ends, ends <= 24, ends >= a.size() - contact - 5, "steps", "it does not end: count it down, and set the offset to zero at the end")
	# How long he is stuck, and whether a press in that time is kept
	var walk := await _strike_free(blow)
	if walk > 0:
		_grade("blow: he can walk away after", walk, walk <= 30, walk > 45, "steps", "stuck in the blow: let the end of a blow that hit be cut short (feel-tricks 8)")
		var press := maxi(6, walk - 8)
		var again := await _strike(_reach(blow), func(i, _a): return ["hit"] if i < 4 or (i >= press and i < press + 4) else [])
		var kept := not again.is_empty() and _first(again.seen, a, "hero", press) >= 0
		_row("OK" if kept else "LOOK", "blow: a second press 8 steps too early", "counts" if kept else "is lost", "" if kept else "keep it for 8 steps, or a chain of blows feels deaf (feel-tricks 2)")
	_report()


var reached := 60.0
var placed := false
func _reach(_b: Dictionary) -> float: return reached


func _strike_free(blow: Dictionary) -> int:
	var d: float = absf(blow.seen[0].at.x - blow.seen[0].foe_at.x) if not above else blow.seen[0].at.distance_to(blow.seen[0].foe_at)
	reached = d + 0.5 if say.reach == "" else float(say.reach)
	for reach: float in [60.0, 44.0, 30.0, 80.0, 110.0]:
		if say.reach == "" and d <= reach and d > reach - 12.0:
			reached = reach
			break
	var go := await _strike(reached, func(i, away): return ["hit"] if i < 4 else [away])
	if go.is_empty(): return -1
	for i in range(5, go.seen.size() - 1):
		var a: float = go.seen[i].at.x - go.seen[i - 1].at.x
		var b: float = go.seen[i + 1].at.x - go.seen[i].at.x
		if a * go.way < -0.5 and b * go.way < -0.5: return i
	return -1


func _row(kind: String, what: String, got: String, tip: String) -> void:
	rows.append({"kind": kind, "what": what, "got": got, "tip": tip})


func _grade(what: String, value: float, good: bool, bad: bool, unit: String, tip: String) -> void:
	_row("MEND" if bad else "OK" if good else "LOOK", what, "%s %s" % [String.num(value, 2), unit], "" if good and not bad else tip)


## Seen from above. Everything is measured where there is room: first he runs each way to find free ground and a wall.
func _measure_above() -> void:
	const WAYS := {"right": Vector2.RIGHT, "left": Vector2.LEFT, "down": Vector2.DOWN, "up": Vector2.UP}
	var room := {}
	var walls := {}
	var walks := {}
	for w: String in WAYS:
		var walk := await _play(240, func(_i): return [w])
		if walk.size() < 30: return _stop("I cannot find the hero. Say player=NAME, and start=ACTION when a title comes first.")
		walks[w] = walk
		room[w] = (walk[mini(80, walk.size() - 1)][0] - walk[0][0]).dot(WAYS[w])
		for i in range(12, walk.size()):
			if walk[i][0].distance_to(walk[i - 1][0]) < 0.05 and walk[i][0].distance_to(walk[i - 6][0]) < 0.3:
				if walk[i][0].distance_to(walk[0][0]) > 4: walls[w] = i
				break
	var best: String = room.keys().reduce(func(a, b): return a if room[a] >= room[b] else b)
	if room[best] < 4.0: return _stop("The hero does not move when a key is held. Is it seen from above, are the actions right?")
	var speed: Array = []
	for i in range(1, walks[best].size()): speed.append(walks[best][i][0].distance_to(walks[best][i - 1][0]))
	var top := _steady(speed)
	var first := speed.find_custom(func(v): return v > maxf(0.05, top * 0.02)) + 1
	var full := speed.find_custom(func(v): return v > top * 0.9) + 1
	_grade("he moves after the key", first, first <= 3, first > 6, "steps", "more than 3 steps feels like mud: read the keys in _physics_process and move in the same step")
	_grade("until nearly full speed", full, full <= 12, false, "steps", "over 12 is heavy or ice")
	var steps := maxi(24, full + 6)
	speed = []
	var run := await _play(steps + 60, func(i): return [best] if i < steps else [])
	for i in range(1, run.size()): speed.append(run[i][0].distance_to(run[i - 1][0]))
	var stop := speed.slice(steps).find_custom(func(v): return v < top * 0.05) + 1
	if stop < 1: _row("MEND", "until he stands after the key is let go", "more than 60 steps", "he slides: more friction")
	else: _grade("until he stands after the key is let go", stop, stop <= 12, stop > 25, "steps", "he slides on: he misses doors and corners")
	# The other way at full speed
	var back: String = {"right": "left", "left": "right", "up": "down", "down": "up"}[best]
	var turn := await _play(steps + 60, func(i): return [best] if i < steps else [back])
	var round_ := -1
	for i in range(steps + 1, turn.size()):
		if (turn[i][0] - turn[i - 1][0]).dot(WAYS[back]) > top * 0.7:
			round_ = i - steps
			break
	_grade("turning round until he runs the other way", round_ if round_ > 0 else 60, round_ > 0 and round_ <= 12, round_ < 0 or round_ > 24, "steps", "turning must be quicker than starting: brake harder when the key points the other way")
	# Two keys at once
	var side: String = ["up", "down"].reduce(func(a, b): return a if room[a] >= room[b] else b) if best in ["left", "right"] else ["left", "right"].reduce(func(a, b): return a if room[a] >= room[b] else b)
	var both := await _play(steps + 20, func(_i): return [best, side])
	speed = []
	for i in range(1, both.size()): speed.append(both[i][0].distance_to(both[i - 1][0]))
	var fast := _steady(speed)
	if room[side] > 4.0: _grade("speed with two keys against one", fast / top, fast < top * 1.08 and fast > top * 0.9, fast > top * 1.2, "", "running aslant is too fast: use Input.get_vector() or normalized()" if fast > top else "running aslant is slower")
	else: _row("LOOK", "speed with two keys against one", "not measured", "no room at the start")
	# Along a wall, pushing into it
	var along := -1.0
	for w: String in walls:
		for s in (["up", "down"] if w in ["left", "right"] else ["left", "right"]):
			var slide := await _play(walls[w] + 26, func(i): return [w] if i < walls[w] else [w, s])
			if slide.size() < walls[w] + 26: continue
			along = maxf(along, (slide[-1][0] - slide[walls[w] + 6][0]).dot(WAYS[s]) / 20.0 / top)
	if along < 0.0: _row("LOOK", "along a wall while pushing into it", "not measured", "he met no wall within 4 seconds")
	else: _grade("along a wall while pushing into it, part of full speed", along, along > 0.6, along < 0.3, "", "he sticks to walls: move_and_slide() with motion_mode Floating, and round his collision shape")
	_camera(walks[best], WAYS[best], top)
	_report()


## The speed he has most of the time while he moves: a foe's shove is faster, but it is not his running.
func _steady(speed: Array) -> float:
	var most: float = speed.max()
	var moving := speed.filter(func(v): return v > most * 0.25)
	moving.sort()
	return moving[moving.size() / 2] if moving else 0.0


func _measure() -> void:
	# Running: does he answer, how long until he is fast, how long until he stands
	var run := await _play(110, func(i): return ["right"] if i < 60 else [])
	if run.size() < 60: return _stop("I cannot find the hero, or he never stands on the ground. Say player=NAME, and start=ACTION when a title comes first." if run.is_empty() else "The hero was gone after %d steps of running" % run.size())
	var speed: Array = []
	for i in range(1, run.size()): speed.append(absf(run[i][0].x - run[i - 1][0].x))
	var top: float = speed.slice(20, 60).max()
	if top < 0.05: return _stop("The hero does not run when \"%s\" is held" % say.right)
	var first := speed.find_custom(func(v): return v > maxf(0.05, top * 0.02)) + 1
	_grade("he moves after the key", first, first <= 3, first > 6, "steps", "more than 3 steps feels like mud: read the keys in _physics_process and move in the same step")
	_grade("until nearly full speed", speed.find_custom(func(v): return v > top * 0.9) + 1, speed.find_custom(func(v): return v > top * 0.9) < 15, false, "steps", "over 15 is heavy or ice")
	var stop := -1
	for i in range(60, speed.size()):
		if speed[i] < top * 0.05:
			stop = i - 59
			break
	if stop < 0: _row("MEND", "until he stands after the key is let go", "more than 50 steps", "he slides: more friction")
	else: _grade("until he stands after the key is let go", stop, stop <= 15, stop > 30, "steps", "he slides on: more friction on the ground")

	_camera(await _play(150, func(_i): return ["right"]), Vector2.RIGHT, top)

	# Jumping
	var hold := await _play(150, func(i): return ["jump"] if i < 50 else [])
	var tap := await _play(150, func(i): return ["jump"] if i < 2 else [])
	var high := _jump(hold, 0)
	var low := _jump(tap, 0)
	if high.is_empty():
		_row("MEND", "jump", "nothing", "\"%s\" does not lift him from the ground" % say.jump)
		return _report()
	_grade("he leaves the ground after the key", high.first, high.first <= 4, high.first > 7, "steps", "a crouch before the jump may take 2 or 3 steps, not more")
	_row("OK", "jump: height", "%d pixels, %d steps up, %d down" % [roundi(high.height), high.up, high.fall], "")
	_grade("falling takes this much of the rising time", float(high.fall) / maxf(1, high.up), high.fall < high.up * 0.95, high.fall > high.up * 1.1, "", "he floats: more gravity on the way down (feel-tricks 5)")
	if not low.is_empty(): _grade("a short press jumps this much of a long one", low.height / high.height, low.height < high.height * 0.8, low.height > high.height * 0.97, "", "every jump is the same height: cut the rise when the key is let go (feel-tricks 6)")

	# A press before landing: the second press comes n steps before the first jump lands
	if not low.is_empty():
		var early := 0
		for n in range(1, FAR + 1):
			var seen := await _play(low.land + 40, func(i): return ["jump"] if i < 2 or (i >= low.land - n and i < low.land - n + 2) else [])
			if _jump(seen, low.land + 1).is_empty(): break
			early = n
		_grade("a jump pressed before landing still counts", early, early >= 5, early < 3, "steps early%s" % (" or more" if early == FAR else ""), "keep the press for 8 steps (feel-tricks 2)")

	# A press after the edge: first find an edge by running on, both ways
	for way in ["right", "left"]:
		var walk := await _play(900, func(_i): return [way])
		var edge := -1
		for i in range(4, walk.size() - 3):
			if not walk[i][1] and not walk[i + 1][1] and not walk[i + 2][1] and walk[i + 2][0].y > walk[i][0].y and walk[i][0].distance_to(walk[i - 1][0]) < top * 4 + 8:
				edge = i
				break
		if edge < 0: continue
		var late := 0
		for n in range(0, FAR):                     # the step after he lost the ground is 1 late
			var seen := await _play(edge + n + 30, func(i): return [way, "jump"] if i >= edge + n and i < edge + n + 12 else [way])
			var up := false
			for i in range(edge + n + 1, seen.size()): up = up or (seen[i][0].y < seen[i - 1][0].y - 0.3 and i <= edge + n + 9 and not seen[i - 1][1])
			if not up: break
			late = n + 1
		_grade("a jump pressed after the edge still counts", late, late >= 4, late < 2, "steps late%s" % (" or more" if late == FAR else ""), "let him jump for 6 steps after he left the ground (feel-tricks 1)")
		return _report()
	_row("LOOK", "a jump pressed after the edge", "not measured", "running left and right without jumping he never came to an edge")
	_report()


## The first jump that starts at or after a step: how high, how long up and down, where it lands. Empty: there was none.
func _jump(seen: Array, from: int) -> Dictionary:
	var off := -1
	for i in range(maxi(from, 1), seen.size()):
		if seen[i][0].y < seen[i - 1][0].y - 0.3 and not seen[i][1]:
			off = i
			break
	if off < 0: return {}
	var ground: float = seen[off - 1][0].y
	var peak := off
	for i in range(off, seen.size()):
		if seen[i][0].y < seen[peak][0].y: peak = i
		if seen[i][1] and i > off + 1: return {"first": off, "height": ground - seen[peak][0].y, "up": peak - off + 1, "fall": i - peak, "land": i}
	return {"first": off, "height": ground - seen[peak][0].y, "up": peak - off + 1, "fall": seen.size() - peak, "land": seen.size()}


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
