extends Node2D
# One painted room, all by code, drawn at 960 x 540. Call set_hour(hour, weather) after adding it.

const W := 960
const H := 540
const BH := 108.0                 # hero body height in px: every size of the room hangs on it
const FLOOR := 420.0              # 0.78 of the height, so the band below still has something to do

const HERO := {"jump": 1.55, "up_speed": 7.0, "run": 3.2, "fall_times": 1.6}
var ROOM := {"start": 2.4,      # replace it before add_child() for your own room
	 "ground": [[0.0, 3.7, 0.0], [5.1, 8.9, 0.0]],
	"ledges": [[5.9, 7.3, 1.15]], "props": [[8.0, 0.0], [1.0, 0.0]]}
var LAMP := Vector2(8.0 * BH, FLOOR - 1.55 * BH)    # may be moved before add_child()
const HOUSES := [[190.0, 96.0, 74.0], [770.0, 120.0, 88.0]]   # x, width, height: walls, panes and lamps read this

var R
var Brush
var rows: Array
var row: Dictionary
var time := 0.0
var walker_x := 2.4 * BH
var veil_amount := 1.4
var parts: Array = []             # [sprite, kind]
var figure: Sprite2D
var tufts: Array = []
var sky: ColorRect
var veil: ColorRect
var water: ColorRect
var shadow: Node2D
var back_grass: Node2D
var front_grass: Node2D
var air: Node2D
var glass: Node2D
var panes: Node2D

func _ready() -> void:
	var here: String = get_script().resource_path.get_base_dir()
	R = load(here.path_join("rules.gd"))
	Brush = load(here.path_join("brush.gd"))
	rows = R.table(here)
	sky = _rect(Rect2(0, 0, W, H), here.path_join("sky.gdshader"))
	sky.material.set_shader_parameter("clouds", ImageTexture.create_from_image(_cloud_picture()))
	_layer(_hills(), "hills", 0.10, 0.46)
	_layer(_wood(), "wood", 0.40, 0.20)
	_layer(_houses(), "houses", 0.66, 0.08)
	panes = _drawer(_draw_panes)
	veil = _rect(Rect2(0, 0, W, H), here.path_join("veil.gdshader"))
	veil.material.set_shader_parameter("floor_y", FLOOR)
	_layer(_props(), "props", 1.0, 0.0)
	back_grass = _drawer(_draw_grass, [false])
	_layer(_ground(), "ground", 1.0, 0.0)
	water = _rect(Rect2(3.7 * BH, FLOOR + 14, 1.4 * BH, H - FLOOR - 14), here.path_join("water.gdshader"))
	water.visible = ROOM.ground.size() > 1
	var copy := BackBufferCopy.new()
	copy.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	add_child(copy)
	move_child(copy, water.get_index())
	shadow = _drawer(_draw_shadow)
	figure = _layer(_hero(), "figure", 1.0, 0.0)
	front_grass = _drawer(_draw_grass, [true])
	_layer(_front(), "front", 1.0, 0.0)
	glass = _drawer(_draw_glass)
	air = _drawer(_draw_air)
	_plant()

# ---- the pictures ----------------------------------------------------------------------------------
func _cloud_picture() -> Image:
	var img := Image.create(256, 144, false, Image.FORMAT_RGBA8)
	var shape := FastNoiseLite.new(); shape.seed = 11; shape.frequency = 0.022
	var tone := FastNoiseLite.new(); tone.seed = 12; tone.frequency = 0.05
	for y in 144:
		for x in 256:
			img.set_pixel(x, y, Color(0.5 + 0.75 * shape.get_noise_2d(x, y * 2.2), 0.5 + 0.6 * tone.get_noise_2d(x, y), 0, 1))
	return img

func _hills():
	var b = Brush.new(W, H, 3)
	for range_i in 2:
		var pts := PackedVector2Array()
		for x in range(0, W + 1, 16):     # whole waves across W, so the strip tiles without a seam
			var a := TAU * x / W
			pts.append(Vector2(x, 262.0 + range_i * 46 + 34 * sin(a * (2 + range_i) + range_i * 2.0) + 12 * sin(a * 7 + 1.0)))
		pts.append(Vector2(W, H)); pts.append(Vector2(0, H))
		b.poly(pts, Color("8ba0a0") if range_i == 0 else Color("6f8a78"), 0.75, 0.45)
	return b

func _wood():
	var b = Brush.new(W, H, 4)
	var rng := RandomNumberGenerator.new(); rng.seed = 5
	for i in 34:
		var x := rng.randf_range(-20, W + 20)
		var y := rng.randf_range(336, 372)
		var r := rng.randf_range(14, 30)
		b.box(Rect2(x - 3, y, 6, 50), Color("54463a"), 0.4, 0.2)
		b.blob(Vector2(x, y - r * 0.6), Vector2(r, r * 1.25), Color("4f6e52"))
		b.blob(Vector2(x + r * 0.5, y - r * 0.1), Vector2(r * 0.7, r * 0.7), Color("466348"))
	b.box(Rect2(0, 380, W, 60), Color("4a6448"), 0.55, 0.2)
	b.ink(1.0, 0.0, 0.35)
	return b

func _houses():
	var b = Brush.new(W, H, 6)
	for h in HOUSES:
		var x: float = h[0]
		var wide: float = h[1]
		var tall: float = h[2]
		b.box(Rect2(x, FLOOR - tall, wide, tall), Color("a9998a"), 0.7, 0.35)
		b.poly(PackedVector2Array([Vector2(x - 14, FLOOR - tall), Vector2(x + wide * 0.5, FLOOR - tall - 46), Vector2(x + wide + 14, FLOOR - tall)]), Color("7b5560"), 0.9, 0.4)
		b.box(Rect2(x + wide * 0.62, FLOOR - tall + 20, 17, 21), Color("4a3b36"), 0.3, 0.3)
		b.box(Rect2(x + wide * 0.18, FLOOR - 36, 20, 36), Color("5c4436"), 0.45, 0.2)
	b.ink(1.0, 0.0, 0.55)
	return b

func _ground():
	var b = Brush.new(W, H, 7)
	var rng := RandomNumberGenerator.new(); rng.seed = 8
	for g in ROOM.ground:
		var x0: float = g[0] * BH - 4
		var x1: float = g[1] * BH + (4 if g[1] < 8.8 else 20)
		b.box(Rect2(x0, FLOOR, x1 - x0, H - FLOOR + 8), Color("7a5c48"), 0.55, 0.12)
		b.box(Rect2(x0, FLOOR - 2, x1 - x0, 17), Color("76914e"), 1.0, 0.55)
		for i in int((x1 - x0) / 14):
			b.blob(Vector2(rng.randf_range(x0 + 10, x1 - 10), rng.randf_range(FLOOR + 30, H - 8)),
				Vector2(rng.randf_range(4, 13), rng.randf_range(3, 8)), Color("93836f"))
	for l in ROOM.ledges:
		var r := Rect2(l[0] * BH, FLOOR - l[2] * BH, (l[1] - l[0]) * BH, 15)
		b.box(r, Color("9a7048"), 0.95, 0.4)
		for x in [r.position.x + 12, r.end.x - 19]:
			b.box(Rect2(x, r.end.y, 7, l[2] * BH - 15), Color("6b4c34"), 0.5, 0.2)
	b.ink(2.1, 1.2)
	return b

func _props():
	var b = Brush.new(W, H, 9)
	b.box(Rect2(LAMP.x - 4, LAMP.y, 8, FLOOR - LAMP.y), Color("5b4636"), 0.6, 0.3)
	b.box(Rect2(LAMP.x - 14, LAMP.y - 6, 28, 6), Color("4d3b30"), 0.9, 0.5)
	b.box(Rect2(0.8 * BH, FLOOR - 40, 44, 40), Color("a0784c"), 0.85, 0.35)
	b.box(Rect2(0.8 * BH + 4, FLOOR - 24, 36, 6), Color("6b4c34"), 0.6, 0.4)
	b.ink(1.7, 1.0, 0.85)
	return b

func _front():
	var b = Brush.new(W, H, 10)
	var rng := RandomNumberGenerator.new(); rng.seed = 13
	for clump in [30.0, 925.0]:          # only at the sides, never over the play
		for i in 16:
			var x: float = clump + rng.randf_range(-44, 44)
			var top := Vector2(x + rng.randf_range(-22, 22), rng.randf_range(H - 112, H - 62))
			b.poly(PackedVector2Array([Vector2(x - 4, H), top, Vector2(x + 5, H)]), Color("31452f"), 0.55, 0.05)
	return b

func _hero():
	var b = Brush.new(72, 124, 14)          # feet at y = 118, height 108
	var line := clampf(1.90 / BH, 0.0060, 0.0130) * BH * 1.12
	b.poly(PackedVector2Array([Vector2(26, 80), Vector2(35, 80), Vector2(32, 117), Vector2(22, 117)]), Color("34415e"), 0.7, 0.3)
	b.poly(PackedVector2Array([Vector2(38, 80), Vector2(47, 80), Vector2(52, 117), Vector2(42, 117)]), Color("2c3652"), 0.6, 0.2)
	b.poly(PackedVector2Array([Vector2(27, 42), Vector2(46, 42), Vector2(54, 88), Vector2(20, 88)]), Color("d98a2b"), 0.95, 0.35)
	b.poly(PackedVector2Array([Vector2(28, 46), Vector2(16, 72), Vector2(23, 75), Vector2(33, 56)]), Color("c2701f"), 0.8, 0.4)
	b.blob(Vector2(37, 27), Vector2(16, 17), Color("e8b48a"))
	b.poly(PackedVector2Array([Vector2(20, 26), Vector2(24, 11), Vector2(40, 8), Vector2(53, 17), Vector2(46, 22), Vector2(30, 22), Vector2(25, 34)]), Color("3a2a30"), 0.8, 0.4)
	b.poly(PackedVector2Array([Vector2(27, 40), Vector2(48, 40), Vector2(46, 49), Vector2(30, 49), Vector2(10, 60), Vector2(13, 49)]), Color("b8303c"), 0.9, 0.45)
	b.blob(Vector2(45, 28), Vector2(2, 3), Color("20161c"))
	b.ink(line, 1.1)
	return b

# ---- the nodes -------------------------------------------------------------------------------------
func _layer(b, kind: String, depth: float, mist: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.centered = false
	s.texture = ImageTexture.create_from_image(b.paint)
	var m := ShaderMaterial.new()
	m.shader = load(get_script().resource_path.get_base_dir().path_join("paint.gdshader"))
	m.set_shader_parameter("light_map", ImageTexture.create_from_image(b.light))
	m.set_shader_parameter("distant", 1.0 - depth)
	m.set_shader_parameter("figure", kind == "figure")
	s.material = m
	s.set_meta("mist", mist)
	add_child(s)
	parts.append([s, kind])
	return s

func _rect(r: Rect2, shader: String) -> ColorRect:
	var c := ColorRect.new()
	c.position = r.position
	c.size = r.size
	var m := ShaderMaterial.new()
	m.shader = load(shader)
	c.material = m
	add_child(c)
	return c

func _drawer(what: Callable, more: Array = []) -> Node2D:
	var n := Node2D.new()
	n.draw.connect(what.bindv([n] + more))
	add_child(n)
	return n

func _plant() -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = 15
	for front in [false, true]:
		for g in ROOM.ground:
			var x: float = g[0] * BH + 8
			while x < g[1] * BH - 8:
				var thick := 0.5 + 0.5 * sin(0.012 * x + 1.0) * sin(0.029 * x + 2.2)
				if rng.randf() < (0.35 if front else 0.55) + 0.45 * thick:
					var size := rng.randf_range(0.55, 0.95) if front else rng.randf_range(0.7, 1.25)
					tufts.append({"x": x, "front": front, "size": size * (0.55 + 0.65 * thick), "push": 0.0, "speed": 0.0, "height": 1.0})
				x += rng.randf_range(8, 23) * (1.7 if front else 1.0)

# ---- one hour --------------------------------------------------------------------------------------
func _v(c: Color, power := 1.0) -> Vector3:
	return Vector3(c.r, c.g, c.b) * power

func set_hour(hour: float, weather := "clear") -> void:
	row = R.weathered(R.hour_row(rows, hour), weather)
	var night: float = clampf(row.lamps, 0.0, 1.0)
	var closed: float = row.closed
	var moon: bool = row.moon > 0.5
	# One disc: sun from 5 to 20.2, moon the rest; it moves on a sine arc and swaps behind the hills.
	var day := fposmod(row.hour - 5.0, 24.0) / 15.2
	if moon:
		day = fposmod(row.hour - 20.2, 24.0) / 8.8
	var disc := Vector2(150, 360.0 - 295.0 * pow(maxf(sin(PI * clampf(day, 0.0, 1.0)), 0.0), 1.0 if moon else 1.2))
	for k in ["sky", "middle", "low", "glow", "cloud", "cloud_shade"]:
		sky.material.set_shader_parameter(k, _v(row[k]))
	sky.material.set_shader_parameter("overcast", _v(row.haze, 0.85))
	sky.material.set_shader_parameter("stars", row.stars)
	sky.material.set_shader_parameter("closed", closed)
	sky.material.set_shader_parameter("moon", row.moon)
	sky.material.set_shader_parameter("disc", disc)
	var lamps := [Vector4(LAMP.x, LAMP.y + 10, 2.0 * BH, row.lamps), _window(HOUSES[0]), _window(HOUSES[1]), Vector4.ZERO]
	for p in parts:
		var m: ShaderMaterial = p[0].material
		var is_figure: bool = p[1] == "figure"
		var lit: Color = row.people if is_figure else row.key
		var dark: Color = row.people_shade if is_figure else row.shade
		if is_figure:
			dark = dark.lerp(dark * Color("76914e") * 1.9, 0.25)   # the ground colours the shade a little
		m.set_shader_parameter("key", _v(lit, row.key_power * (1.24 if is_figure and moon else 1.0)))
		m.set_shader_parameter("shade", _v(dark, row.shade_power))
		m.set_shader_parameter("haze", _v(row.haze))
		m.set_shader_parameter("mist", minf(float(p[0].get_meta("mist")) + row.haze_more * (1.0 - 0.5 * float(p[1] in ["figure", "ground", "front"])), 0.75) if not is_figure else 0.0)
		m.set_shader_parameter("lamps", lamps)
		m.set_shader_parameter("dim", 0.62 if p[1] == "front" else 1.0)
		m.set_shader_parameter("prop_night", night if p[1] in ["props", "houses"] else 0.0)
		if is_figure:
			m.set_shader_parameter("rim", _v(row.rim, 1.25 if moon else 1.0))
	var dusk: float = clampf(1.0 - absf(row.hour - 19.5) / 1.5, 0.0, 1.0)
	var amount: float = lerpf(0.24 + 0.19 * dusk, 0.60 if moon else 0.47, night) * veil_amount + row.haze_more * 0.5
	veil.material.set_shader_parameter("colour", _v(row.haze.darkened(0.54 * night)))
	veil.material.set_shader_parameter("strength", minf(amount, 0.8))
	veil.material.set_shader_parameter("night", night)
	water.material.set_shader_parameter("deep", _v(row.sky.lerp(row.shade, 0.5).darkened(0.35)))
	water.material.set_shader_parameter("line_v", (FLOOR + 14) / H)
	walk(walker_x, 0.0)

# The light of a house's window: the middle of its pane.
func _window(h: Array) -> Vector4:
	return Vector4(h[0] + h[1] * 0.62 + 8, FLOOR - h[2] + 30, 0.9 * BH, row.lamps * 0.8)

# Move the figure (x in px, height above the floor in px) and let the ground answer.
func walk(x: float, up: float) -> void:
	walker_x = x
	figure.position = Vector2(x - 36, FLOOR - 118 - up)
	figure.set_meta("up", up)
	figure.material.set_shader_parameter("back", 1.0)
	queue_all()

func tick(delta: float) -> void:
	time += delta
	for t in tufts:
		if absf(t.x - walker_x) < 0.19 * BH + 10 and figure.get_meta("up") < 8:
			var d: float = (t.x - walker_x) / (0.19 * BH + 10)
			t.push = signf(d + 0.001) * (1.0 - d * d)
		else:
			R.tuft_step(t)
	water.material.set_shader_parameter("time", time)
	queue_all()

func queue_all() -> void:
	for n in [shadow, back_grass, front_grass, air, glass, panes]:
		n.queue_redraw()

# ---- drawn each frame ------------------------------------------------------------------------------
func _draw_grass(n: Node2D, front: bool) -> void:
	if row.is_empty():
		return
	for t in tufts:
		if t.front != front:
			continue
		var lean: float = row.wind * (0.10 + 0.30 * R.gust(t.x * 2.0, time) + 0.05 * sin(5.0 * time + t.x)) * (1.0 - absf(t.push)) + t.push * 0.95
		var base := Vector2(t.x, FLOOR + (6 if front else 0))
		for i in 3:
			var a := lean + (i - 1) * 0.42
			var tip: Vector2 = base + Vector2(sin(a), -cos(a)) * 17.0 * t.size * t.height
			var c: Color = Color("80a24c") * (row.key if i < 2 else row.shade) * (0.86 if front else 1.0)
			c.a = 1.0
			n.draw_colored_polygon(PackedVector2Array([base + Vector2(-2.2, 0), tip, base + Vector2(2.2, 0)]), c)

func _draw_shadow(n: Node2D) -> void:
	if row.is_empty():
		return
	var up: float = figure.get_meta("up")
	var fade := pow(maxf(1.0 - up / 210.0, 0.0), 1.5)
	var col: Color = row.shade * Color("76914e") * 0.2
	for g in ROOM.ground:
		if walker_x < g[0] * BH or walker_x > g[1] * BH:
			continue
		for s in [[0.19 * BH * 1.75, 6.0, 0.62], [0.19 * BH * 0.92, 3.0, 0.80]]:
			var pts := PackedVector2Array()
			for i in 24:
				var p := Vector2(walker_x + 4 + cos(TAU * i / 24.0) * s[0] * fade, FLOOR + 1 + sin(TAU * i / 24.0) * s[1] * fade)
				pts.append(Vector2(clampf(p.x, g[0] * BH, g[1] * BH), p.y))   # stops at the edge, never floats
			col.a = s[2] * fade
			if fade > 0.05:
				n.draw_colored_polygon(pts, col)

func _draw_glass(n: Node2D) -> void:
	if row.is_empty():
		return
	var warm := Color("61546f").lerp(Color("ffd583"), clampf(row.lamps * 1.3, 0.0, 1.0))
	var flicker := 1.0 + 0.07 * sin(time * 13.0) * sin(time * 7.3)
	if row.lamps > 0.01:
		for i in range(8, 0, -1):
			n.draw_circle(LAMP + Vector2(0, 9), i * 6.0, Color(1.0, 0.69, 0.43, 0.028 * row.lamps * flicker))
	n.draw_circle(LAMP + Vector2(0, 9), 9.0, warm)
	n.draw_arc(LAMP + Vector2(0, 9), 9.5, 0, TAU, 24, Color(0.045, 0.045, 0.07), 2.0)

func _draw_panes(n: Node2D) -> void:      # behind the veil and the people
	if row.is_empty() or row.lamps <= 0.01:
		return
	for h in HOUSES:
		n.draw_rect(Rect2(h[0] + h[1] * 0.62 + 3, FLOOR - h[2] + 23, 11, 15), Color("ffbd8b", row.lamps * 0.9))

func _draw_air(n: Node2D) -> void:
	if row.is_empty() or row.falls == "":
		return
	var rng := RandomNumberGenerator.new(); rng.seed = 16
	for i in 260 if row.falls in ["rain", "snow"] else 40:
		var p := Vector2(rng.randf() * W, rng.randf() * H)
		var near := rng.randf() > 0.62
		var drift: float = row.wind * 60.0 * time
		match row.falls:
			"rain":
				p.y = fposmod(p.y + time * (620 if near else 460), H)
				n.draw_line(p, p + Vector2(row.wind * 8, 33 if near else 15), Color(row.haze, 0.55 if near else 0.3), 1.4 if near else 0.8)
			"snow":
				p = Vector2(fposmod(p.x + drift, W), fposmod(p.y + time * 50, H))
				n.draw_circle(p, 1.0 + 1.6 * float(near), Color(0.93, 0.96, 1.0, 0.8))
			"fireflies":
				p.y = FLOOR - 120 * rng.randf()
				n.draw_circle(p, 1.6, Color(1.0, 0.9, 0.45, pow(maxf(sin(time * 2.0 + i), 0.0), 3.0)))
			_:
				p = Vector2(fposmod(p.x + drift + 14 * sin(time + i), W), fposmod(p.y + time * 24, H))
				n.draw_circle(p, 2.4 if row.falls == "leaves" else 1.0, Color("d45f53") if row.falls == "leaves" else Color("e5feb6", 0.7))
