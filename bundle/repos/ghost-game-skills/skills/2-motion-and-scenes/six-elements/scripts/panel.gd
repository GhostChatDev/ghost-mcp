extends Node2D
## One close-up: a place, a small hero, one foe, one element. 300 x 280.
const Pen = preload("res://scripts/pen.gd")
const Swing = preload("res://scripts/swing.gd")
const Shapes = preload("res://scripts/shapes.gd")
const SIZE := Vector2(300, 280)
const GROUND := 262.0
const HERO_H := 160.0
const FOE_FEET := Vector2(238, GROUND)
const FOE_W := 66.0
const FOE_H := 62.0
const PLACE_LIGHT := {"light": Color("#f0f6e0"), "middle": Color(0.90, 0.82, 0.74), "dark": Color(0.45, 0.52, 0.78)}

var row: Dictionary
var place := "light"
var layers := ["place", "foe", "trail", "hero", "weapon", "bits", "status"]
var black := false
var swing_u := 1.0
var t := 4.0            # steps since contact


static func rows() -> Array:
	return JSON.parse_string(FileAccess.get_file_as_string("res://elements.json"))


func _draw() -> void:
	var pen := Pen.new()
	pen.ci = self
	if "place" in layers:
		_place(pen)
	if "big" in layers:
		_hero(pen, Vector2(34, GROUND), 0.62, false)
		pen.night = place == "dark"
		pen.line = Color(row.line)
		pen.rim = Color(row.bright[2])
		pen.place = PLACE_LIGHT[place]
		pen.black = black
		Shapes.big(pen, row, Vector2(48, GROUND), HERO_H * 0.62, 230.0, t)
		return
	var path := Swing.record(swing_u)
	var now: Array = path[path.size() - 1]
	if "foe" in layers:
		_foe(pen)
	pen.night = place == "dark"
	pen.line = Color(row.line)
	pen.rim = Color(row.bright[2])
	pen.place = PLACE_LIGHT[place]
	pen.black = black
	if "trail" in layers:
		Shapes.trail(pen, row, path)
	if "hero" in layers:
		_hero(pen, Vector2(92, GROUND), 1.0, true)
	pen.night = place == "dark"
	if "weapon" in layers:
		Shapes.weapon(pen, row, now[0], now[1])
	pen.night = place == "dark"
	pen.place = PLACE_LIGHT[place]
	pen.black = black
	if "bits" in layers and t >= 0:
		Shapes.bits(pen, row, now[1], t)
	if "status" in layers and t >= 0:
		Shapes.status(pen, row, FOE_FEET, FOE_W, FOE_H, t)


func _poly(pen: Pen, pts: Array, col: Color) -> void:
	var p := PackedVector2Array(pts)
	var mid := Vector2.ZERO
	for q in p:
		mid += q / p.size()
	pen.fan(mid, p, col)


func _place(pen: Pen) -> void:
	pen.night = false
	pen.black = false
	pen.place = Color.WHITE
	var sky: Array = {"light": [Color("#cfeaff"), Color("#fdf6e6")], "middle": [Color("#c08a78"), Color("#d4ab86")], "dark": [Color("#070b18"), Color("#141c34")]}[place]
	for i in 10:
		draw_rect(Rect2(0, i * 27, 300, 28), pen.col(sky[0].lerp(sky[1], i / 9.0)))
	var far: Color = {"light": Color("#d5e4d8"), "middle": Color("#86685c"), "dark": Color("#0f1528")}[place]
	for i in 6:
		var x := i * 62.0 - 24
		_poly(pen, [Vector2(x, 236), Vector2(x + 44, 164 + 44 * Pen.rnd(i, 30)), Vector2(x + 96, 236)], far)
	var ground: Color = {"light": Color("#e9dcb4"), "middle": Color("#725245"), "dark": Color("#101019")}[place]
	draw_rect(Rect2(0, 232, 300, 48), far.lerp(ground, 0.5))
	draw_rect(Rect2(0, GROUND - 2, 300, 36), ground)
	for i in 34:   # grass and pebbles: the busy part a shape must beat
		var x := 300 * Pen.rnd(i, 31)
		var y := 236 + 42 * Pen.rnd(i, 32)
		var col := ground.lightened(0.18) if i % 2 == 0 else ground.darkened(0.22)
		_poly(pen, [Vector2(x - 4, y), Vector2(x + 1, y - 9 * Pen.rnd(i, 33) - 2), Vector2(x + 5, y)], col)
	if place == "dark":   # one small light source
		for i in 5:
			pen.dot(Vector2(268, 40), 34.0 - i * 6, Color("#ffa887", 0.07))
		pen.dot(Vector2(268, 40), 6, Color("#ffd0ae"))


func _hero(pen: Pen, feet: Vector2, k: float, arm: bool) -> void:
	# The hero of this test picture, plain flat shapes: a round hood with one tall tuft, a short cape.
	pen.night = false
	pen.black = false
	pen.place = Color.WHITE
	var dim: Color = {"light": Color.WHITE, "middle": Color(0.9, 0.85, 0.82), "dark": Color(0.55, 0.6, 0.85)}[place]
	var ink := Color("#140f1c")
	var at := func(x: float, y: float) -> Vector2: return feet + Vector2(x, y) * k
	var part := func(a: Array, col: Color) -> void:
		var p := PackedVector2Array()
		var mid := Vector2.ZERO
		for q in a:
			p.append(at.call(q[0], q[1]))
		for q in p:
			mid += q / p.size()
		pen.inked(mid, p, col * dim, ink, 2.6 * k)
	part.call([[-6, -52], [8, -52], [24, -2], [8, -2], [0, -30]], Color("#3b3350"))
	part.call([[-12, -52], [2, -50], [-12, -2], [-28, -2], [-18, -28]], Color("#4a4166"))
	part.call([[-16, -112], [14, -112], [20, -48], [-22, -46]], Color("#7a3f5c"))
	part.call([[-16, -112], [-46, -76], [-40, -62], [-18, -76]], Color("#a85a5a"))
	pen.dot(at.call(2, -128), 21 * k, ink)
	pen.dot(at.call(2, -128), 18.6 * k, Color("#e8cfa8") * dim)
	part.call([[-19, -128], [-16, -146], [0, -150], [-10, -172], [12, -150], [22, -138], [4, -140], [-4, -126], [-10, -112]], Color("#2e5a66"))
	pen.dot(at.call(12, -126), 3 * k, ink)
	if arm:
		var fist: Vector2 = Swing.pose(swing_u)[0]
		var pts := PackedVector2Array([at.call(6, -106), fist])
		pen.ribbon(pts, Color("#7a3f5c") * dim, ink, func(u): return 7.5 - 2.0 * u, 2.4)


func _foe(pen: Pen) -> void:
	pen.night = false
	pen.black = false
	pen.place = Color.WHITE
	var dim: Color = {"light": Color.WHITE, "middle": Color(0.9, 0.85, 0.82), "dark": Color(0.55, 0.6, 0.85)}[place]
	var ink := Color("#150c14")
	var mid := FOE_FEET + Vector2(0, -32)
	for x in [-22, -6, 14, 28]:
		pen.inked(FOE_FEET + Vector2(x, -6), PackedVector2Array([FOE_FEET + Vector2(x - 5, -12), FOE_FEET + Vector2(x + 5, -12), FOE_FEET + Vector2(x, 1)]), Color("#3d2436") * dim, ink, 2.0)
	var body := Pen.arc_points(mid, FOE_W * 0.5, 27, 0, TAU, 24)
	pen.inked(mid, body, Color("#6b3552") * dim, ink, 3.0)
	for s in [-1, 1]:
		pen.inked(mid + Vector2(s * 16, -27), PackedVector2Array([mid + Vector2(s * 8, -24), mid + Vector2(s * 29, -45), mid + Vector2(s * 24, -18)]), Color("#d8c3a0") * dim, ink, 2.0)
	pen.dot(mid + Vector2(-17, -6), 6, Color("#fff4d8") * dim)
	pen.dot(mid + Vector2(-19, -5), 2.6, ink)
