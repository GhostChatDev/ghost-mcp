extends "game.gd"
## The painted duel: the same rules, drawn with the figure of weight-in-every-move in the room of
## painted-places-and-sound, and the hero's strokes trailed by one element of six-elements. It only reads the
## rules; nothing here decides anything. Those three skill folders must stand beside this one. To see it:
##   godot --path . -s duel/play_painted.gd

const MOTION := "2-motion-and-scenes/weight-in-every-move/scripts/"
const ROOM_DIR := "2-motion-and-scenes/painted-places-and-sound/scripts/"
const ELEMENTS := "2-motion-and-scenes/six-elements/"
const ARENA := [0.6, 8.3]             # the room is one screen wide: 8.9 H
const HOUR := 19.4                    # evening

var Motion: GDScript
var Figure: GDScript
var Swing: GDScript
var Shapes: GDScript
var Pen: GDScript
var room: Node2D
var element: Dictionary
var trail_node: Node2D
var samples: Array = []               # the hero's blade, one (grip, tip) a step
var actors := {}                      # "hero", "duelist" or a foe id -> {m, f, frame, face, x, big}


## The folder of skills this one stands in, or "" when a neighbour is missing.
static func neighbours() -> String:
	var skills := ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir().get_base_dir()
	for need: String in [MOTION + "motion.gd", ROOM_DIR + "room_scene.gd", ELEMENTS + "scripts/shapes.gd"]:
		if not FileAccess.file_exists(skills.path_join(need)):
			return ""
	return skills


func _ready() -> void:
	var skills := neighbours()
	assert(skills != "", "painted duel needs weight-in-every-move, painted-places-and-sound and six-elements beside it")
	Motion = load(skills.path_join(MOTION + "motion.gd"))
	Figure = load(skills.path_join(MOTION + "figure2d.gd"))
	var here := skills.path_join(ELEMENTS + "scripts")
	Pen = load(here.path_join("pen.gd"))
	Swing = load(here.path_join("swing.gd"))
	Shapes = load(here.path_join("shapes.gd"))
	element = JSON.parse_string(FileAccess.get_file_as_string(skills.path_join(ELEMENTS + "elements.json")))[1]
	room = load(skills.path_join(ROOM_DIR + "room_scene.gd")).new()
	room.ROOM = {"start": 2.4, "ground": [[0.0, 8.9, 0.0]], "ledges": [], "props": [[8.0, 0.0], [1.0, 0.0]]}
	room.LAMP.x = 0.3 * room.BH       # the lamp stands at the edge, not behind the fighters
	room.show_behind_parent = true
	add_child(room)
	room.set_hour(HOUR)
	room.figure.visible = false
	trail_node = Node2D.new()
	trail_node.show_behind_parent = true
	trail_node.draw.connect(_draw_trail)
	add_child(trail_node)
	H = room.BH
	floor_y = room.FLOOR
	super()


func restart() -> void:
	book.arena = ARENA
	super()
	if duel != null:
		duel.x = minf(duel.x, ARENA[1] - 0.6)
		sim.hero.x = duel.x - 3.0
	for a: Dictionary in actors.values():
		a.f.queue_free()
	actors.clear()
	samples.clear()


func sim_step(bits: int) -> void:
	var stopped: bool = sim.clock.stopped > 0
	super(bits)
	cam = 0.0
	stopped = stopped and sim.clock.stopped > 0      # a held picture is not stepped
	_act_hero(sim.hero, stopped)
	if duel != null:
		_act_duelist(stopped)
	else:
		var alive := {}
		for f: Dictionary in yard.standing():
			alive[f.id] = true
			_act_small(f, stopped)
		for k: Variant in actors.keys():
			if k is int and not alive.has(k):
				actors[k].f.queue_free()
				actors.erase(k)
	if not stopped:
		room.tick(1.0 / 60.0)
	trail_node.queue_redraw()


func _on(e: Dictionary) -> void:
	super(e)
	if not actors.has("hero"):
		return
	var hero: Dictionary = actors.hero
	var him: Variant = actors.get("duelist")
	match e.what:
		"struck", "final":
			hero.m.landed = true
			if him != null:
				_hurt(him)
		"hit":
			_hurt(hero)
			if him != null:
				him.m.landed = true


func _hurt(a: Dictionary) -> void:
	a.m.safe = 0
	a.m.freeze = 0
	a.m.hurt()
	_show(a, a.m.step())


# ---- the figures -----------------------------------------------------------------------------------
func _actor(key: Variant, tall: float, blade: float, coat: Color, legs: Color, x: float, face: int) -> Dictionary:
	if actors.has(key):
		return actors[key]
	var f: Node2D = Figure.new()
	f.show_behind_parent = true
	f.px = H * tall
	f.coat = coat
	f.leg = legs
	f.key = room.row.people * room.row.key_power
	f.shade = room.row.people_shade * 1.5
	f.rim = room.row.rim
	if key is int:              # small foes: short jacket, cropped head
		f.coat_tail = 0.0
		f.mane = 0.0
	elif str(key) == "duelist":  # the long coat tells him from the hero in black shape alone
		f.coat_tail = 0.31
		f.mane = 0.0
		f.sash = coat.lightened(0.3)
	else:
		f.sash = Color("#10cbc4")
	f.position = Vector2(0, floor_y)
	add_child(f)
	move_child(trail_node, -1)
	var m: RefCounted = Motion.new()
	m.blade = blade
	m.data.poses.merge(_warnings(m.data.poses), true)
	m.root.x = x * face / tall
	for foot: Dictionary in m.feet:
		foot.pos.x += m.root.x
	var a := {"m": m, "f": f, "face": face, "x": x, "big": tall}
	actors[key] = a
	_show(a, m.step())
	return a


## Wind, hit and end of the three warnings, so each reads as its own shape on the body too.
func _warnings(p: Dictionary) -> Dictionary:
	var make := func(base: String, over: Dictionary) -> Dictionary:
		var out: Dictionary = p[base].duplicate()
		out.merge(over, true)
		return out
	return {
		"thrust_wind": make.call("heavy_wind", {"ax": -0.14, "ay": -0.02, "wa": 2.0, "lean": -6.0, "hy": 0.36}),
		"thrust_hit": make.call("heavy_hit", {"ax": 0.34, "ay": -0.02, "wa": 0.0}), "thrust_end": make.call("heavy_end", {"ax": 0.34, "ay": -0.05, "wa": -4.0}),
		"sweep_wind": make.call("heavy_wind", {"ax": -0.20, "ay": -0.16, "wa": 196.0, "lean": 24.0, "hy": 0.30}),
		"sweep_hit": make.call("heavy_hit", {"ax": 0.24, "ay": -0.22, "wa": -24.0, "hy": 0.26, "fx": 0.34}), "sweep_end": make.call("heavy_end", {"ax": 0.06, "ay": -0.24, "wa": -60.0, "hy": 0.27}),
		"grab_wind": make.call("heavy_wind", {"ax": 0.06, "ay": 0.20, "bx": 0.16, "by": 0.18, "wa": 110.0, "lean": 2.0}),
		"grab_hit": make.call("heavy_hit", {"ax": 0.33, "ay": 0.0, "bx": 0.33, "by": -0.06, "wa": 70.0}), "grab_end": make.call("heavy_end", {"ax": 0.24, "ay": -0.08, "bx": 0.26, "by": -0.12, "wa": 40.0})}


## Put a figure where the rules have it, turned the way they say.
func _put(a: Dictionary, x: float, y: float, face: int) -> void:
	if face != a.face:
		a.m.turn()
		a.face = face
	a.m.place(x * face / a.big, y / a.big)


func _show(a: Dictionary, frame: Dictionary) -> void:
	a.f.face = a.face
	a.f.frame = frame
	a.f.queue_redraw()


## A pose or a cycle by name; a blow at step t of the rules.
func _play_pose(a: Dictionary, name: String, t := -1, melt := 7) -> void:
	var m: RefCounted = a.m
	if m.move != name:
		m.start(name, melt)
	if t >= 0:
		m.s = t - 1


func _act_hero(h: DuelHero, stopped: bool) -> void:
	var a := _actor("hero", 1.0, 0.72, Color("#d98a2b"), Color("#34415e"), h.x, h.face)
	if stopped:
		return
	var walked := absf(h.x - float(a.x)) > 0.005
	a.x = h.x
	_put(a, h.x, h.y, h.face)
	match h.st:
		"attack":
			var move: Dictionary = h.moves[h.move]
			var like := "heavy" if move.weight in ["heavy", "finisher"] else "light"
			a.m.add_move(h.move, int(move.startup), int(move.active), int(move.recovery), like)
			_play_pose(a, h.move, h.t)
		"final":
			a.m.add_move("last", 13, 3, 28, "heavy")
			_play_pose(a, "last", h.t)
		"guard", "repel", "blocked": _play_pose(a, "guard", -1, 3)
		"roll": _play_pose(a, "roll", -1, 5)
		"sit", "down": _play_pose(a, "kneel")
		"hurt": _play_pose(a, "hurt", -1, 3)
		_: _play_pose(a, "jump" if h.y > 0.0 else "run" if walked else "idle")
	_show(a, a.m.step())
	_record(a)


func _act_duelist(stopped: bool) -> void:
	var d := duel
	var a := _actor("duelist", 1.3, 0.66, Color("#6b3552"), Color("#2e3040"), d.x, d.face)
	if stopped:
		return
	var walked := absf(d.x - float(a.x)) > 0.004
	a.x = d.x
	_put(a, d.x, 0.0, d.face)
	var coming := d.coming()
	match d.st:
		"warn":
			if not coming.is_empty():
				var blow: Dictionary = d.f.blows[coming.id.id]
				a.m.add_move("row", int(coming.warn), int(blow.active), 18, "heavy" if blow.kind == "plain" else blow.kind)
				_play_pose(a, "row", int(coming.seen))
		"walk": _play_pose(a, "run" if walked else "idle")
		"ward": _play_pose(a, "guard", -1, 3)
		"kneel", "done": _play_pose(a, "kneel")
		"stumble": _play_pose(a, "hurt")
		"open":
			if not a.m.is_blow():
				_play_pose(a, "idle")
		_: _play_pose(a, "idle")
	_show(a, a.m.step())


func _act_small(f: Dictionary, stopped: bool) -> void:
	var face := 1 if sim.hero.x > f.x else -1
	var a := _actor(f.id, 0.66, 0.4, Color("#6f7d5c") if f.kind == "biter" else Color("#8a5c6f"), Color("#3a3f30"), f.x, face)
	if stopped:
		return
	var walked := absf(f.x - float(a.x)) > 0.004
	a.x = f.x
	_put(a, f.x, 0.0, face)
	if f.kneel > 0:
		_play_pose(a, "kneel")
	elif f.stun > 0:
		_play_pose(a, "hurt")
	elif f.warn >= 0:
		_play_pose(a, "light_wind")
	else:
		_play_pose(a, "run" if walked else "idle")
	_show(a, a.m.step())


# ---- the element on the hero's blade ---------------------------------------------------------------
func _world(a: Dictionary, v: Vector2) -> Vector2:   # a point of the figure, on the screen
	return a.f.position + a.f.at(v)


func _record(a: Dictionary) -> void:
	var frame: Dictionary = a.f.frame
	if not a.m.is_blow() or a.m.s > a.m.contact_step() + int(a.m.info().active) or a.m.s < a.m.contact_step() - 3:
		samples.clear()
		return
	samples.append([_world(a, frame.j.hand_a), _world(a, frame.j.tip)])
	if samples.size() > 6:
		samples.pop_front()


func _draw_trail() -> void:
	if samples.size() < 2 or not actors.has("hero"):
		return
	var a: Dictionary = actors.hero
	# fit() wants the shoulder and the height the shapes are sized for
	var to: Transform2D = Swing.fit(_world(a, a.f.frame.j.shoulder), H, a.face)
	var pen: RefCounted = Pen.new()
	pen.ci = trail_node
	pen.line = Color(element.line)
	pen.rim = Color(element.bright[2])
	pen.place = Color(0.90, 0.82, 0.74)
	trail_node.draw_set_transform_matrix(to)
	Shapes.trail(pen, element, Swing.from_samples(samples, to))


# ---- what game.gd draws as gray boxes is drawn by the nodes above ----------------------------------
func _draw_back() -> void:
	pass


func _draw_hero(_h: DuelHero) -> void:
	pass


func _draw_duelist() -> void:
	pass


func _draw_small(_f: Dictionary) -> void:
	pass
