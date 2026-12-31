extends Node2D
const Duel = preload("duel.gd")
const DuelHero = preload("hero.gd")
const DuelRules = preload("rules.gd")
const Yard = preload("yard.gd")
## The gray box. Everything that is decided lives in duel.gd and yard.gd; this only reads keys, draws and plays.

const FLOOR := 410.0
var H := 130.0                        # pixels for one body height
var floor_y := FLOOR
const LEFT_EDGE := -300.0             # where x = 0 stands before the camera
const COL := {"plain": Color("#eaf4df"), "thrust": Color("#f73975"), "sweep": Color("#4ad8c1"), "grab": Color("#e9e64a")}
const KIND_WORD := {"plain": "K: repel at the last moment", "thrust": "L toward him: stand on the weapon", "sweep": "SPACE, then SPACE again", "grab": "get away (walk back, L)"}

var book: Dictionary
var duel: Duel
var yard: Yard
var mode := "duel"                    # duel, teacher, crowd
var way := "duel"
var falls := 0
var calm := false
var sim: Variant                      # duel or yard
var cam := 0.0
var trauma := 0.0
var kick := Vector2.ZERO
var kick_v := Vector2.ZERO
var clock := 0
var flash := 0
var star := {}                        # {at, t, size}
var number := {}                      # {value, size, t, at}
var warn := {}                        # {kind, steps, left}
var quiet := 0                        # steps without anything happening, for the hint
var note := ""
var players := {}
var sounds := {}
var hud := true                        # picture.gd takes close-ups without it
var frozen := false                   # picture.gd steps it by hand


func _ready() -> void:
	book = DuelRules.book()
	for k: String in ["thrust", "sweep", "grab"]:
		sounds[k] = _wav(DuelRules.warning_sound(k))
	for i in DuelRules.REPEL_HZ.size():
		sounds["repel%d" % i] = _wav(_tone(DuelRules.REPEL_HZ[i], 0.25, 0.0))
	sounds.block = _wav(_tone(110.0, 0.12, 0.0))
	sounds.hit = _wav(_tone(70.0, 0.18, 0.7))
	sounds.struck = _wav(_tone(150.0, 0.09, 0.6))
	for i in 3:
		var p := AudioStreamPlayer.new()
		add_child(p)
		players[i] = p
	restart()


func _wav(data: PackedByteArray) -> AudioStreamWAV:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = 22050
	w.data = data
	return w


func _tone(hz: float, long: float, noise: float) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(int(long * 22050) * 2)
	for i in out.size() / 2:
		var t := i / 22050.0
		var v := sin(TAU * hz * t) + 0.4 * sin(TAU * hz * 2.0 * t) + (randf() * 2.0 - 1.0) * noise * exp(-t * 60.0)
		out.encode_s16(i * 2, int(clampf(v * 0.6, -1.0, 1.0) * 9000.0 * exp(-t * 12.0)))
	return out


func _play(which: String) -> void:
	for i in players:
		if not players[i].playing:        # at most three sounds at once
			players[i].stream = sounds[which]
			players[i].play()
			return


func restart() -> void:
	duel = null
	yard = null
	if mode == "crowd":
		yard = Yard.new(book, way, 4)
		sim = yard
	else:
		duel = Duel.new(book, "teacher" if mode == "teacher" else "gatekeeper", way, randi(), falls)
		sim = duel
	warn = {}
	star = {}
	number = {}
	quiet = 0
	note = ""


func _keys() -> int:
	var b := 0
	for pair: Array in [[DuelRules.LEFT, [KEY_A, KEY_LEFT]], [DuelRules.RIGHT, [KEY_D, KEY_RIGHT]], [DuelRules.UP, [KEY_SPACE, KEY_W, KEY_UP]],
			[DuelRules.ATTACK, [KEY_J]], [DuelRules.GUARD, [KEY_K]], [DuelRules.ROLL, [KEY_L, KEY_SHIFT]]]:
		for k: Key in pair[1]:
			if Input.is_physical_key_pressed(k):
				b |= pair[0]
	return b


func _unhandled_key_input(e: InputEvent) -> void:
	if not e.pressed or e.echo:
		return
	match e.physical_keycode:
		KEY_1: way = "duel"
		KEY_2: way = "journey"
		KEY_3: way = "story"
		KEY_T: mode = "duel" if mode == "teacher" else "teacher"
		KEY_C: mode = "duel" if mode == "crowd" else "crowd"
		KEY_M:
			calm = not calm
			return
		KEY_R:
			if sim.hero.st == "down":
				falls += 1
		_: return
	restart()


func _physics_process(_delta: float) -> void:
	if not frozen:
		sim_step(_keys())


func sim_step(bits: int) -> void:
	clock += 1
	sim.step(bits)
	quiet += 1
	for e: Dictionary in sim.events:
		_on(e)
	sim.events.clear()
	var stopped: bool = sim.clock.stopped > 0
	if not stopped:
		if not warn.is_empty():
			warn.left -= 1
			if warn.left < -10:
				warn = {}
		for d: Dictionary in [star, number]:
			if not d.is_empty():
				d.t -= 1
				if d.t <= 0:
					d.clear()
	flash = maxi(flash - 1, -9)
	trauma = maxf(trauma - 0.05, 0.0)
	kick_v = (kick_v - kick * 0.25) * 0.7        # the kick springs back a little past the middle
	kick += kick_v
	var focus: float = (sim.hero.x + duel.x) / 2.0 if duel != null else sim.hero.x
	cam += (focus * H - 480.0 - cam) * 0.1
	queue_redraw()


func _px(x: float, y: float = 0.0) -> Vector2:
	return Vector2(x * H - cam, floor_y - y * H)


func _hit_fx(weight: String, at: Vector2, dir: int, size: float) -> void:
	star = {"at": at, "t": 6, "size": size}
	if not calm:
		var w: Dictionary = book.weights[weight]
		trauma = minf(trauma + float(w.trauma), 1.0)
		kick = (kick + Vector2(dir, -0.4).normalized() * float(w.kick)).limit_length(4.0)


func _on(e: Dictionary) -> void:
	var hero: DuelHero = sim.hero
	var clash := _px(hero.x + hero.face * 0.45, hero.y + 0.6)
	match e.what:
		"warn":
			warn = {"kind": e.kind, "steps": e.steps, "left": e.steps, "id": e.get("id", -1)}
			if sounds.has(e.kind):
				_play(e.kind)
			return
		"repel":
			_play("repel%d" % clampi(e.chain - 1, 0, 5))
			_hit_fx(e.weight, clash, hero.face, 0.34 + 0.05 * mini(e.chain, 5))
		"block":
			_play("block")
			_hit_fx("light", clash, -hero.face, 0.16)
		"hit":
			_play("hit")
			_hit_fx(e.weight, _px(hero.x, 0.55), -hero.face, 0.27)
		"struck":
			_play("struck")
			if flash <= -9:
				flash = 3
			_hit_fx(e.weight, clash, hero.face, 0.4 if e.weight in ["heavy", "finisher"] else 0.27)
			var add: int = number.value if not number.is_empty() and e.weight != "finisher" else 0
			number = {"value": add + int(e.damage), "size": 22 + 4 * DuelRules.weight_no(e.weight), "t": 48, "at": _px(hero.x + hero.face * 1.2, 0.9)}       # beyond the foe: never over a face or a warning
		"ward":
			_play("block")
			note = "bright: his answer comes" if e.bright else ""
		"kneel": note = "he kneels: J"
		"final":
			_hit_fx("finisher", _px(hero.x + hero.face * 0.6, 0.6), hero.face, 0.8)
			note = "a seal breaks"
		"taught": note = "three in a row. Lesson done. T: the real duel"
		"answered": note = "answered"
		_: return
	quiet = 0


func _draw() -> void:
	var shake := DuelRules.shake(trauma, kick, clock) * 3.0 if not calm else Vector2.ZERO
	draw_set_transform(shake)
	_draw_back()
	_draw_hero(sim.hero)
	if duel != null:
		_draw_duelist()
		if not warn.is_empty():
			_warning(warn.kind, _px(duel.x, 1.75), duel.x, duel.face, clampf(1.0 - float(warn.left) / warn.steps, 0.0, 1.0))
	else:
		for f: Dictionary in yard.standing():
			_draw_small(f)
			_marks(f)
	if not star.is_empty():
		var u: float = star.t / 6.0
		var r: float = star.size * H * (1.25 - 0.45 * u)
		for i in 4:
			var a := i * PI / 2.0 + 0.4
			var side := Vector2.from_angle(a + PI / 2.0) * r * 0.1
			draw_colored_polygon(PackedVector2Array([star.at + side, star.at + Vector2.from_angle(a) * r * (1.0 if i % 2 == 0 else 0.62), star.at - side]), Color("#f6fee5", 0.95 * u))
		draw_circle(star.at, r * 0.2 * u, Color("#e3ea6f"))
	if not number.is_empty():
		draw_string(ThemeDB.fallback_font, number.at - Vector2(0, (48 - number.t) * 0.2), str(number.value), HORIZONTAL_ALIGNMENT_LEFT, -1, number.size, Color("#eaf4df"))
	draw_set_transform(Vector2.ZERO)
	if hud:
		_draw_hud()


func _draw_hud() -> void:
	var hero: DuelHero = sim.hero
	_meter(Vector2(60, 60), hero.hp / 100.0, hero.balance.lost / hero.balance.most, "you")
	var font := ThemeDB.fallback_font
	if duel != null:
		_meter(Vector2(900, 60), duel.hp / float(duel.f.health), duel.balance.lost / duel.balance.most, duel.f.name)
		for i in int(duel.f.seals):
			draw_circle(Vector2(908 - i * 18, 134), 6, Color("#e3ea6f") if i < duel.seals else Color("#222226"))
	draw_string(font, Vector2(20, 500), "A D walk   SPACE jump   J strike   K guard / repel   L roll   |   1 2 3 way: %s   T teacher   C crowd   M calm: %s   R again" % [way, "on" if calm else "off"], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#c9c9d0"))
	var line := note
	if sim.hero.st == "down":
		line = "you fell. R: again"
	elif duel != null and duel.st == "done":
		line = "won in %.0f s. R: again" % (duel.time / 60.0)
	elif mode == "teacher" and not warn.is_empty():
		line = KIND_WORD[warn.kind]
	elif quiet > 1200 and (quiet - 1200) % 1440 < 300:       # a hint only after 20 s with nothing happening, then every 24 s
		line = "walk to him and press J"
	draw_string(font, Vector2(0, 40), line, HORIZONTAL_ALIGNMENT_CENTER, 960, 22, Color.WHITE)


func _meter(at: Vector2, health: float, lost: float, name_: String) -> void:
	draw_arc(at, 34, -PI / 2, -PI / 2 + TAU * clampf(health, 0.0, 1.0), 48, Color("#e8584a"), 7)
	if lost > 0.0:
		draw_arc(at, 22, -PI / 2, -PI / 2 + TAU * lost, 48, Color("#fe8a50") if lost > 0.75 else Color("#e9d27a"), 7)
	draw_string(ThemeDB.fallback_font, at + Vector2(-60, 56), name_, HORIZONTAL_ALIGNMENT_CENTER, 120, 14, Color.WHITE)


func _draw_back() -> void:
	draw_rect(Rect2(-20, -20, 1000, 580), Color("#4a4a50"))
	draw_rect(Rect2(-20, floor_y, 1000, 160), Color("#2f2f34"))
	for i in 13:
		draw_line(_px(i), _px(i) + Vector2(0, 10), Color("#77777f"), 2)


## A body of two boxes, a face side and a stick. lean and arm are the pose; time only stretches it.
func _body(x: float, y: float, tall: float, face: int, col: Color, arm: float, arm_len: float, squash: float, low: bool = false) -> void:
	var feet := _px(x, y)
	var h := tall * H * (0.6 if low else 1.0) * (1.0 - 0.13 * squash)
	var w := tall * H * 0.3 * (1.0 + 0.17 * squash)
	draw_rect(Rect2(feet.x - w / 2, feet.y - h * 0.72, w, h * 0.72), col)
	draw_rect(Rect2(feet.x - w * 0.4 + face * 4, feet.y - h, w * 0.8, h * 0.26), col.lightened(0.15))
	draw_circle(feet + Vector2(face * w * 0.3, -h * 0.88), 3, Color("#1c1c20"))
	var hand := feet + Vector2(face * w * 0.45, -h * 0.55)
	draw_line(hand, hand + Vector2(face * cos(arm), -sin(arm)) * arm_len * H, Color("#e4e4ea"), 6)


func _draw_hero(h: DuelHero) -> void:
	var arm := -0.9
	var reach := 0.55
	var col := Color("#b9bcc6")
	match h.st:
		"attack":
			var m: Dictionary = h.moves[h.move]
			var s := float(m.startup)
			arm = lerpf(-0.9, 2.4, h.t / s) if h.t < s else -0.05 if h.t < s + m.active else -0.5
			reach = 0.55 if h.t < s else float(m.reach) - 0.25
		"guard":
			arm = 1.25
		"repel":
			arm = 0.5
			col = Color("#e0fefb")
		"hurt", "down", "sit":
			col = Color("#8d6b6b")
		"final":
			arm = 0.1
			reach = 1.0
	_body(h.x, h.y, 1.0, h.face, col, arm, reach, 1.0 if h.st == "hurt" and h.t < 6 else 0.0, h.st in ["sit", "down", "roll"])


func _draw_duelist() -> void:
	var d := duel
	var arm := -0.7
	var reach := 0.9
	var col := Color("#7d6f5c")
	var coming := d.coming()
	if d.st == "warn" and not coming.is_empty():
		var u := clampf(1.0 - float(coming["in"]) / maxf(coming.warn, 1), 0.0, 1.0)
		var kind: String = coming.kind
		var up: float = {"plain": 2.3, "thrust": 3.14, "sweep": 3.9, "grab": 1.2}[kind]
		arm = lerpf(-0.7, up, minf(u * 1.4, 1.0)) + (sin(clock * 2.0) * 0.06 if coming["in"] < 9 else 0.0)
		if coming["in"] <= 3:
			arm = -0.1
			reach = 1.3
	elif d.st == "ward":
		arm = 1.3
		col = Color("#f2ffb4") if d.strokes >= d.until else col
	elif d.st == "open":
		arm = -1.2
	if flash > 0:
		col = col.lerp(Color("#effbe3"), [0.3, 0.6, 0.85][flash - 1])
	_body(d.x, 0.0, 1.3, d.face, col, arm, reach, 1.0 if flash > 0 else 0.0, d.st == "kneel")


## Three shapes, three colours, three sounds. The ring closes on the moment of contact; the sketch shows where not to be.
func _warning(kind: String, at: Vector2, x: float, face: int, u: float) -> void:
	var col: Color = COL[kind]
	var r := 0.17 * H * lerpf(1.45, 1.0, clampf(u * 4.0, 0.0, 1.0))
	draw_circle(at, r, Color("#051f2f"))
	draw_arc(at, r * (1.32 + 0.75 * (1.0 - u)), 0, TAU, 48, col, 3)
	match kind:
		"thrust":     # arrow
			draw_line(at - Vector2(face, 0) * r * 0.6, at + Vector2(face, 0) * r * 0.6, col, 6)
			draw_colored_polygon(PackedVector2Array([at + Vector2(face * r * 0.95, 0), at + Vector2(face * r * 0.3, -r * 0.45), at + Vector2(face * r * 0.3, r * 0.45)]), col)
		"sweep":      # sickle
			draw_arc(at - Vector2(0, r * 0.25), r * 0.65, 0.2, PI - 0.2, 20, col, 7)
		"grab":       # two claws closing
			for s: int in [-1, 1]:
				draw_polyline(PackedVector2Array([at + Vector2(s * r * 0.15, -r * 0.6), at + Vector2(s * r * 0.65, -r * 0.3), at + Vector2(s * r * 0.65, r * 0.3), at + Vector2(s * r * 0.15, r * 0.6)]), col, 5)
		"plain":      # upright stroke and dot
			draw_line(at - Vector2(0, r * 0.6), at + Vector2(0, r * 0.15), col, 6)
			draw_circle(at + Vector2(0, r * 0.55), 4, col)
	var ink := Color(col, 0.35 + 0.65 * u)
	var from := _px(x + face * 0.75, 0.52)
	match kind:
		"thrust":
			var to := from + Vector2(face * 1.05 * H * u, 0)
			draw_line(from, to, ink, 5)
			draw_polyline(PackedVector2Array([to + Vector2(-face * 14, -10), to, to + Vector2(-face * 14, 10)]), ink, 5)
		"sweep":
			draw_set_transform(_px(x + face * 0.35, 0.08), 0.0, Vector2(1.0, 0.13))
			draw_arc(Vector2.ZERO, 1.05 * H, 0, TAU * u, 40, ink, 30)
			draw_set_transform(Vector2.ZERO)
		"grab":
			var mid := _px(sim.hero.x, 0.5)
			var wide := lerpf(0.62, 0.40, u) * H
			for s: int in [-1, 1]:
				draw_polyline(PackedVector2Array([mid + Vector2(s * wide * 0.7, -30), mid + Vector2(s * wide, -30), mid + Vector2(s * wide, 30), mid + Vector2(s * wide * 0.7, 30)]), ink, 4)


func _draw_small(f: Dictionary) -> void:
	var face := 1 if sim.hero.x > f.x else -1
	var kind: Dictionary = yard.c[f.kind]
	_body(f.x, 0.0, 0.6, face, Color("#6f7d5c") if f.kind == "biter" else Color("#8a5c6f"), 2.2 if f.warn >= 0 else -0.6, 0.4, 0.0, f.kneel > 0)


## Balance ring and warning mark of a small foe.
func _marks(f: Dictionary) -> void:
	var kind: Dictionary = yard.c[f.kind]
	if f.bal != null:
		draw_arc(_px(f.x, 0.3), 24, -PI / 2, -PI / 2 + TAU * f.bal.lost / f.bal.most, 24, Color("#e9d27a"), 4)
	if f.warn >= 0:
		var at := _px(f.x, 0.95)
		if kind.kind == "plain":       # one upright stroke: guard answers it
			draw_line(at - Vector2(0, 22), at, Color("#051f2f"), 9)
			draw_line(at - Vector2(0, 21), at - Vector2(0, 2), Color("#f36957"), 4)
			draw_circle(at + Vector2(0, 10), 5, Color("#f36957"))
		else:                          # two crossed strokes: guard will not help
			for s: int in [-1, 1]:
				draw_line(at + Vector2(-13 * s, -20), at + Vector2(13 * s, 6), Color("#c72c53"), 7)
