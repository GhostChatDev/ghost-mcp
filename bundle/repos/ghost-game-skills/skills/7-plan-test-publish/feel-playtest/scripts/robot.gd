extends SceneTree
## A robot that plays a Godot level, from left to right or seen from above, and learns like a person: where it falls, it tries another timing.
##   godot --headless --path GAME --fixed-fps 60 -s /full/path/robot.gd -- res://main.tscn [player=player] [goal=goal] [foes=gull] [act=swing]
##     [won=won] [start=ui_accept] [left=.. right=.. jump=..] [seconds=300] [seed=1] [still] [json=/full/path/OUT.json]
## above [up=ui_up down=ui_down] [via=NODE or via=X,Y]: seen from above. It finds its way round walls to the nearest thing of the goal group, one after the other, until none
## is left. via: a node or a place where it has to go first when a goal does not take it (fetch a key, a new loaf).
## player, goal, foes: a node's name or a group. won: a signal of the scene's root. act: the key against foes that come near. still: it only
## stands there; a level that is won or a hero that is never hurt that way has no danger. Says where it was thrown back and how often.

var say := {"player": "player", "goal": "goal", "foes": "", "act": "", "won": "won", "start": "", "left": "left", "right": "right", "jump": "jump", "up": "up", "down": "down", "via": "", "seconds": "300", "seed": "1", "json": ""}
var scene_path := ""
var still := false
var bumped := {}                                            # seen from above: places where it ran into something
var walls := {}                                            # what the scout found
var above := false
var won := false
var game: Node
var ways := {}                                              # place -> which way of crossing it is tried there
var falls := {}                                             # place -> how often it went wrong

const WAYS := [                                             # [steps to wait at the edge, steps before the edge to jump, steps to hold jump]
	[0, 0, 26], [0, 0, 12], [0, 6, 26], [25, 0, 26], [50, 0, 26], [75, 0, 26], [100, 0, 26], [0, 0, 5], [40, 0, 12], [130, 0, 26], [90, 0, 12], [0, 12, 26]]


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a == "still": still = true
		elif a == "above": above = true
		elif "=" in a and say.has(a.get_slice("=", 0)): say[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
		elif scene_path == "": scene_path = a
	if not ResourceLoader.exists(scene_path): return _stop("There is no scene \"%s\". First word after -- : res://main.tscn" % scene_path)
	for k in ["left", "right", "act"] + (["up", "down"] if above else ["jump"]):
		if say[k] != "" and not InputMap.has_action(say[k]): return _stop("The game has no action \"%s\". Say it with %s=..." % [say[k], k])
	await process_frame
	_open()
	if above: await _walk()
	else: await _play()


func _open() -> void:
	seed(int(say.seed))
	won = false
	game = load(scene_path).instantiate()
	root.add_child(game)
	current_scene = game
	if game.has_signal(say.won): game.connect(say.won, func(_a = null, _b = null): won = true)


func _begin() -> void:
	for i in 30: await physics_frame
	if say.start != "":
		_tap(say.start, true)
		for i in 3: await physics_frame
		_tap(say.start, false)
	for i in 60: await physics_frame


## The game counts its walls by itself. So before the real play the hero is set down on every spot once, a step to the side held:
## where it is pushed away or cannot stir there is a wall. Then the game starts anew.
func _scout(hero: Node2D, goals: Array) -> void:
	const GAP := 24.0
	for n in [game] + game.find_children("*", "", true, false):  # this copy is thrown away: without drawing it is fifty times as fast
		if n is CanvasItem or n is CanvasLayer: n.visible = false
		if n != hero: n.set_process(false)
	var box := Rect2(hero.global_position, Vector2.ZERO)
	for g in goals: box = box.expand(g)
	box = box.grow(360)
	box.position = (box.position / GAP).floor() * GAP
	for y in int(box.size.y / GAP):
		for x in int(box.size.x / GAP):
			var spot := box.position + Vector2(x, y) * GAP
			if goals.any(func(g): return spot.distance_to(g) < 80): continue
			var free := false
			for key in [say.right, say.left]:                # beside a wall one of the two ways is shut
				_tap(key, true)
				hero.global_position = spot
				await physics_frame
				await physics_frame
				_tap(key, false)
				if not is_instance_valid(hero): return
				var gone := hero.global_position - spot
				if gone.length() > 0.05 and gone.length() < 16 and absf(gone.y) < 2.0 and gone.x * (1 if key == say.right else -1) > 0:
					free = true
					break
			if not free: walls[Vector2i(x, y) + Vector2i((box.position / GAP).round())] = true
	if walls.size() > 0.95 * int(box.size.x / GAP) * int(box.size.y / GAP): walls = {}    # it stirs nowhere: nothing was learnt


func _stop(why: String) -> void:
	print(why)
	quit(2)


func _tap(action: String, down: bool) -> void:
	if action == "" or Input.is_action_pressed(action) == down: return
	var e := InputEventAction.new()
	e.action = action
	e.pressed = down
	e.strength = float(down)
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _one(what: String) -> Node2D:
	for m in get_nodes_in_group(what): if m is Node2D: return m
	var n := root.find_child(what, true, false)
	return n if n is Node2D else null


func _ground(hero: Node2D, dx: float) -> bool:
	var q := PhysicsRayQueryParameters2D.create(hero.global_position + Vector2(dx, -24), hero.global_position + Vector2(dx, 140))
	if hero is CollisionObject2D: q.exclude = [hero.get_rid()]
	return not hero.get_world_2d().direct_space_state.intersect_ray(q).is_empty()


func _play() -> void:
	for i in 30: await physics_frame
	if say.start != "":
		_tap(say.start, true)
		for i in 3: await physics_frame
		_tap(say.start, false)
	var last := Vector2.INF
	var stood := Vector2.ZERO                                # the last place he stood on, where a fall began
	var jump := 0
	var wait := -1
	var stuck := 0
	var rest := 0
	var back := 0
	var step := 0
	var limit := int(float(say.seconds) * 60)
	var goal := _one(say.goal)
	if goal == null and not game.has_signal(say.won): return _stop("How do I know that the level is won? Give goal=NODE or won=SIGNAL")
	while step < limit and not won:
		await physics_frame
		step += 1
		var hero := _one(say.player)
		if hero == null or not hero.is_inside_tree(): continue
		var at := hero.global_position
		if last != Vector2.INF and at.distance_to(last) > 100:   # thrown back: this place gets another way next time
			back += 1
			var place := roundi(stood.x / 48.0)
			falls[place] = falls.get(place, 0) + 1
			for p in [place - 1, place, place + 1]: ways[p] = ways.get(p, 0) + 1
			jump = 0
			wait = -1
			_tap(say.jump, false)
		stuck = stuck + 1 if last != Vector2.INF and absf(at.x - last.x) < 0.3 and wait <= 0 else 0
		last = at
		goal = _one(say.goal)
		if goal and not game.has_signal(say.won) and goal.global_position.distance_to(at) < 48: won = true
		if still: continue
		var floored: bool = hero.is_on_floor() if hero.has_method("is_on_floor") else true
		if floored: stood = at
		var way: Array = WAYS[ways.get(roundi(at.x / 48.0), 0) % WAYS.size()]
		var hole := not _ground(hero, 22 + way[1] * 3)
		if floored and jump <= 0 and (hole or stuck > 8):
			if wait < 0: wait = way[0] if hole else 0
			if wait == 0:
				jump = way[2]
				wait = -1
			else: wait -= 1
		elif floored and not hole: wait = -1
		_tap(say.right, wait <= 0)
		_tap(say.jump, jump > 2)
		jump -= 1
		if say.foes != "" and say.act != "":
			var near := INF
			for f in get_nodes_in_group(say.foes): if f is Node2D and f.is_visible_in_tree(): near = minf(near, f.global_position.distance_to(at))
			rest -= 1
			if near < 120 and rest <= 0:
				_tap(say.act, true)
				rest = 24
			elif rest == 20: _tap(say.act, false)
	_report(step, back, last, goal)


## Seen from above: a net of free places, the shortest way through it, keys held towards the next place
func _walk() -> void:
	const CELL := 12.0
	await _begin()
	var hero := _one(say.player)
	if hero == null: return _stop("I cannot find the hero. Say player=NAME")
	if _one(say.goal) == null: return _stop("There is nothing called or grouped \"%s\"" % say.goal)
	var shape: Shape2D = null
	var set_off := Vector2.ZERO
	for c in hero.find_children("*", "CollisionShape2D", true, false):
		if c.get_parent() == hero and c.shape and not c.disabled:
			shape = c.shape
			set_off = c.position
			break
	if not hero is CollisionObject2D or shape == null:       # the game counts its walls by itself: learn them by bumping into them
		shape = null
		print("NOTE: the hero has no body of Godot's, so I feel for the walls first, then start anew")
		await _scout(hero, get_nodes_in_group(say.goal).filter(func(n): return n is Node2D).map(func(n): return n.global_position))
		game.free()
		_open()
		await _begin()
		hero = _one(say.player)
	var last := hero.global_position
	var step := 0
	var limit := int(float(say.seconds) * 60)
	var back := 0
	var rest := 0
	var served := 0
	var times: Array = []
	var path: Array = []
	var waited := 0
	var fetch := false
	var stuck := 0
	var slow := 0                                             # steps since it last reached the next point of its way
	var nearest := INF
	var heading := Vector2.ZERO
	var before := get_nodes_in_group(say.goal).size()
	while step < limit and not won:
		await physics_frame
		step += 1
		hero = _one(say.player)
		if hero == null or not hero.is_inside_tree(): continue
		var at := hero.global_position
		if at.distance_to(last) > 100:
			back += 1
			var place := roundi(last.x / 48.0)
			falls[place] = falls.get(place, 0) + 1
			path = []
		stuck = stuck + 1 if at.distance_to(last) < 0.3 else 0
		last = at
		if path:                                             # sliding to and fro along a wall is no progress either
			slow = 0 if at.distance_to(path[0]) < nearest - 1.0 else slow + 1
			nearest = minf(nearest, at.distance_to(path[0]))
		if (stuck > 7 or slow > 24) and heading != Vector2.ZERO:            # keys held and nothing moves: something is there
			for turn in [-0.6, 0.0, 0.6]: bumped[Vector2i(((at + heading.rotated(turn) * CELL * 1.3) / CELL).round())] = true
			path = []
			slow = 0
		if still: continue
		var left := get_nodes_in_group(say.goal)
		if left.size() < before:
			served += before - left.size()
			times.append(roundi(step / 60.0))
			path = []
			fetch = false
		before = left.size()
		if left.is_empty() and _one(say.goal) == null:
			for k in ["left", "right", "up", "down"]: _tap(say[k], false)
			for i in 120:
				await physics_frame
				if won: break
			won = won or not game.has_signal(say.won)
			break
		if path.is_empty() or stuck > 30:
			stuck = 0
			var aims: Array = left.filter(func(n): return n is Node2D).map(func(n): return n.global_position)
			if fetch and say.via != "":
				var there := _one(say.via)
				if there: aims = [there.global_position]
				elif say.via.count(",") == 1: aims = [Vector2(float(say.via.get_slice(",", 0)), float(say.via.get_slice(",", 1)))]
				else: return _stop("There is no node or place \"%s\" (via=NODE or via=X,Y)" % say.via)
			path = _path(hero, shape, set_off, aims, CELL)
			nearest = INF
			if path.is_empty() and walls:                    # shut in by what the scout believed: go by bumping alone
				walls = {}
				continue
			if path.is_empty(): path = [at + Vector2.from_angle(randf() * TAU) * 60]
		while path.size() > 1 and at.distance_to(path[0]) < CELL * 0.8:
			path.pop_front()
			nearest = INF
		var way: Vector2 = path[0] - at
		if path.size() == 1 and way.length() < CELL:         # there: is it taken? else fetch first
			way = Vector2.ZERO
			stuck = 0
			slow = 0
			waited += 1
			if waited > 45:
				waited = 0
				path = []
				fetch = not fetch
		heading = way.normalized()
		_tap(say.left, way.x < -3)
		_tap(say.right, way.x > 3)
		_tap(say.up, way.y < -3)
		_tap(say.down, way.y > 3)
		if say.foes != "" and say.act != "":
			var near := INF
			for f in get_nodes_in_group(say.foes): if f is Node2D and f.is_visible_in_tree(): near = minf(near, f.global_position.distance_to(at))
			rest -= 1
			if near < 110 and rest <= 0:
				_tap(say.act, true)
				rest = 24
			elif rest == 20: _tap(say.act, false)
	print("Reached %d of the goals%s" % [served, ", after " + ", ".join(times.map(func(x): return "%d s" % x)) if times else ""])
	_report(step, back, last, _one(say.goal))


func _path(hero: Node2D, shape: Shape2D, set_off: Vector2, aims: Array, cell: float) -> Array:
	if aims.is_empty(): return []
	var box := Rect2(hero.global_position, Vector2.ZERO)
	for a: Vector2 in aims: box = box.expand(a)
	box = box.grow(360)
	box.position = (box.position / cell).floor() * cell
	var net := AStarGrid2D.new()
	net.region = Rect2i(Vector2i.ZERO, Vector2i(box.size / cell))
	net.cell_size = Vector2.ONE * cell
	net.offset = box.position
	net.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	net.update()
	var q := PhysicsShapeQueryParameters2D.new()
	if shape:
		q.shape = shape
		q.collision_mask = hero.collision_mask
	var not_these: Array[RID] = []
	if hero is CollisionObject2D: not_these.append(hero.get_rid())
	if say.foes != "": for f in get_nodes_in_group(say.foes): if f is CollisionObject2D: not_these.append(f.get_rid())
	q.exclude = not_these
	var space := hero.get_world_2d().direct_space_state
	for y in net.region.size.y:
		for x in net.region.size.x:
			var spot := box.position + Vector2(x, y) * cell
			if bumped.has(Vector2i((spot / cell).round())) or walls.has(Vector2i((spot / 24.0).round())): net.set_point_solid(Vector2i(x, y), true)
			elif shape:
				q.transform = Transform2D(0, spot + set_off)
				net.set_point_solid(Vector2i(x, y), not space.intersect_shape(q, 1).is_empty())
	var from := Vector2i(((hero.global_position - box.position) / cell).round())
	net.set_point_solid(from, false)
	var best: Array = []
	for a: Vector2 in aims:                                   # a door is in a wall: as near to it as one can stand
		var way := Array(net.get_point_path(from, Vector2i(((a - box.position) / cell).round()).clamp(Vector2i.ZERO, net.region.size - Vector2i.ONE), true))
		if way.is_empty() or way[-1].distance_to(a) > 90: continue
		if best.is_empty() or way.size() < best.size(): best = way
	return best


func _report(step: int, back: int, last: Vector2, goal: Node2D) -> void:
	var hard: Array = falls.keys()
	hard.sort_custom(func(a, b): return falls[a] > falls[b])
	var where := ", ".join(hard.slice(0, 4).map(func(p): return "x %d (%d times)" % [p * 48, falls[p]]))
	print("%s after %.0f s of play, thrown back %d times%s" % ["FINISHED" if won else "NOT FINISHED", step / 60.0, back, ", mostly at " + where if where else ""])
	if not won and last != Vector2.INF: print("It stood at x %d%s when the time was over" % [last.x, ", the goal is at x %d" % goal.global_position.x if goal else ""])
	if still: print("It only stood still." + (" WON BY STANDING STILL: nothing asks for the player here" if won else ""))
	elif not won: print("A robot that fails proves nothing alone: it knows only %s and one key. Look at that place yourself." % ("walking" if above else "running, jumping, waiting"))
	if say.json != "":
		var f := FileAccess.open(say.json, FileAccess.WRITE)
		f.store_string(JSON.stringify({"finished": won, "seconds": step / 60.0, "thrown_back": back, "places": hard.map(func(p): return [p * 48, falls[p]])}))
		f.close()
	quit(0 if won != still else 1)
