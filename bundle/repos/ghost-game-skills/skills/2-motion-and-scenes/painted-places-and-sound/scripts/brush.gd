extends RefCounted
# Paint colour and light apart: `paint` holds the gray-day colour, `light` holds R = 0 shade .. 1 sun, G = 1 on the line.
# The hour is added later by paint.gdshader, so one picture serves every hour.

const TO_LIGHT := Vector2(-0.68, -0.73)     # upper left; mirror x for a light from the right

var w: int
var h: int
var paint: Image
var light: Image
var grain := FastNoiseLite.new()

func _init(width: int, height: int, seed_value: int) -> void:
	w = width; h = height
	paint = Image.create(w, h, false, Image.FORMAT_RGBA8)
	light = Image.create(w, h, false, Image.FORMAT_RGBA8)
	grain.seed = seed_value
	grain.frequency = 0.09

func dot(x: int, y: int, colour: Color, l: float) -> void:
	if x < 0 or y < 0 or x >= w or y >= h:
		return
	var n := grain.get_noise_2d(x * 0.6, y * 1.7)          # a flat brush: longer than high
	var c := colour * (1.0 + 0.16 * n)
	c.a = 1.0
	paint.set_pixel(x, y, c)
	light.set_pixel(x, y, Color(clampf(l + 0.22 * n, 0.0, 1.0), 0.0, 0.0, 1.0))

# A round form: its light comes from its own shape.
func blob(centre: Vector2, radius: Vector2, colour: Color) -> void:
	for y in range(int(centre.y - radius.y) - 1, int(centre.y + radius.y) + 2):
		for x in range(int(centre.x - radius.x) - 1, int(centre.x + radius.x) + 2):
			var u := (Vector2(x, y) - centre) / radius
			if u.length_squared() <= 1.0:
				dot(x, y, colour, 0.5 + 0.62 * u.dot(TO_LIGHT))

# A flat shape: light falls from `top` at its upper edge to `bottom`, a little more on the side to the light.
func poly(points: PackedVector2Array, colour: Color, top := 0.8, bottom := 0.25) -> void:
	var box := Rect2(points[0], Vector2.ZERO)
	for p in points:
		box = box.expand(p)
	for y in range(int(box.position.y), int(box.end.y) + 1):
		var xs: Array[float] = []
		for i in points.size():
			var a := points[i]
			var b := points[(i + 1) % points.size()]
			if (a.y <= y + 0.5) != (b.y <= y + 0.5):
				xs.append(a.x + (y + 0.5 - a.y) / (b.y - a.y) * (b.x - a.x))
		xs.sort()
		var down := (y - box.position.y) / maxf(box.size.y, 1.0)
		for i in range(0, xs.size() - 1, 2):
			for x in range(int(roundf(xs[i])), int(roundf(xs[i + 1]))):
				var across := (x - xs[i]) / maxf(xs[i + 1] - xs[i], 1.0)
				dot(x, y, colour, lerpf(top, bottom, down) + 0.18 * (0.5 - across))

func box(r: Rect2, colour: Color, top := 0.8, bottom := 0.25) -> void:
	poly(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]), colour, top, bottom)

# One line for the whole game: near-black round every shape, a broken white line just inside it on the lit side.
func ink(black: float, white: float, opacity := 1.0) -> void:
	var solid := PackedByteArray()
	solid.resize(w * h)
	for y in h:
		for x in w:
			solid[y * w + x] = 1 if paint.get_pixel(x, y).a > 0.5 else 0
	var reach := int(ceil(black))
	var near: Array[Vector2i] = []
	for dy in range(-reach, reach + 1):
		for dx in range(-reach, reach + 1):
			if (dx != 0 or dy != 0) and Vector2(dx, dy).length() <= black + 0.01:
				near.append(Vector2i(dx, dy))
	var shift := Vector2i((TO_LIGHT * (white + 0.5)).round())
	var dark := Color(0.045, 0.045, 0.070, 0.94 * opacity)
	var on_line := Color(0.3, 1.0, 0.0, 1.0)
	var lined := PackedByteArray()
	lined.resize(w * h)
	for y in h:
		for x in w:
			var i := y * w + x
			if solid[i] == 0:
				continue
			if x > 0 and y > 0 and x < w - 1 and y < h - 1 and solid[i - 1] == 1 and solid[i + 1] == 1 and solid[i - w] == 1 and solid[i + w] == 1:
				pass          # not on the outline: nothing to draw round it
			else:
				for o in near:
					var nx := x + o.x
					var ny := y + o.y
					if nx >= 0 and ny >= 0 and nx < w and ny < h and solid[ny * w + nx] == 0 and lined[ny * w + nx] == 0:
						lined[ny * w + nx] = 1
						paint.set_pixel(nx, ny, dark)
						light.set_pixel(nx, ny, on_line)
			if white > 0.0:
				var sx := x + shift.x
				var sy := y + shift.y
				if sx >= 0 and sy >= 0 and sx < w and sy < h and solid[sy * w + sx] == 0 and grain.get_noise_2d(x * 2.3, y * 2.3) > -0.12:
					paint.set_pixel(x, y, paint.get_pixel(x, y).lerp(Color(0.975, 0.99, 0.955), 0.86 * opacity))
					light.set_pixel(x, y, Color(1.0, 1.0, 0.0, 1.0))
