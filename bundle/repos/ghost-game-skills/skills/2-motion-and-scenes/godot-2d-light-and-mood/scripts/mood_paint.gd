extends RefCounted
## Paints the pictures of the mood scene, so that the demo needs no files. In your game these are your own drawings.
## Pictures with a normal map come back as CanvasTexture: the lamps then see bricks and round bodies, not flat paper.


static func _grain(size: Vector2i, freq: float, number: int) -> Image:
	var n := FastNoiseLite.new()
	n.seed = number
	n.frequency = freq
	return n.get_seamless_image(size.x, size.y)


static func noise() -> ImageTexture:
	return ImageTexture.create_from_image(_grain(Vector2i(256, 256), 0.012, 5))


## A round glow, white in the middle and black at the edge. falls: brightness at 0, 15, 35, 65 and 100 % of the way out.
static func glow(size: int, falls: Array) -> GradientTexture2D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.15, 0.35, 0.65, 1.0])
	g.colors = PackedColorArray(falls.map(func(v: float) -> Color: return Color(v, v, v)))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = size
	t.height = size
	return t


static func _with_normals(diffuse: Image, height: PackedFloat32Array, deep: float) -> CanvasTexture:
	var w := diffuse.get_width()
	var h := diffuse.get_height()
	var n := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	for y: int in h:
		for x: int in w:
			var dx := height[y * w + mini(x + 1, w - 1)] - height[y * w + maxi(x - 1, 0)]
			var dy := height[mini(y + 1, h - 1) * w + x] - height[maxi(y - 1, 0) * w + x]
			var v := Vector3(-dx * deep, dy * deep, 1.0).normalized()             # green points up, as Godot wants it
			n.set_pixel(x, y, Color(v.x * 0.5 + 0.5, v.y * 0.5 + 0.5, v.z * 0.5 + 0.5))
	var t := CanvasTexture.new()
	t.diffuse_texture = ImageTexture.create_from_image(diffuse)
	t.normal_texture = ImageTexture.create_from_image(n)
	return t


## One bay of an arcade: half a pillar, an arch, half a pillar. Tiles sideways. hole: how wide the opening is.
static func bay(size: Vector2i, hole: float, spring: float) -> CanvasTexture:
	var im := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var high := PackedFloat32Array()
	high.resize(size.x * size.y)
	var fine := _grain(size, 0.09, 3)
	var big := _grain(size, 0.012, 8)
	var mid := Vector2(size.x * 0.5, spring)
	for y: int in size.y:
		for x: int in size.x:
			var v := Vector2(x + 0.5, y + 0.5) - mid
			var out := v.length() - hole * 0.5 if v.y < 0.0 else absf(v.x) - hole * 0.5     # px outside the opening
			if out < 0.0:
				continue
			var g := fine.get_pixel(x, y).r
			var brick := Vector2.ZERO                                        # px inside the stone: along, across
			var stone := Vector2.ZERO
			var one := 0.0                                                   # a number for each stone
			if out < 13.0:                                                   # the inner side of the arch, turned to the light
				var along := (v.angle() + PI) * hole * 0.5 if v.y < 0.0 else v.y + 1000.0
				stone = Vector2(26, 13)
				brick = Vector2(fposmod(along, 26.0), out)
				one = floorf(along / 26.0) * 7.3 + 1.0
			elif v.y < 0.0 and out < 40.0:                                   # the wedge stones
				var along := (v.angle() + PI) / PI * 13.0
				stone = Vector2(hole * PI * 0.5 / 13.0 * 1.15, 27)
				brick = Vector2(fposmod(along, 1.0) * stone.x, out - 13.0)
				one = floorf(along) * 3.7 + 50.0
			else:
				var row := floorf(y / 24.0)
				stone = Vector2(size.x / 7.0, 24)
				var along := x + (row as int % 2) * stone.x * 0.5
				brick = Vector2(fposmod(along, stone.x), fposmod(y, 24.0))
				one = fposmod(floorf(along / stone.x), 7.0) * 5.1 + row * 11.7
			var edge := minf(minf(brick.x, stone.x - brick.x), minf(brick.y, stone.y - brick.y))
			var rise := smoothstep(0.4, 4.5, edge + (g - 0.5) * 3.0)
			var own := fposmod(sin(one * 12.99) * 437.58, 1.0)
			var c := Color("6f6a78").lerp(Color("8f8478"), own) * (0.72 + 0.5 * g) * (0.45 + 0.55 * rise)
			var moss := smoothstep(0.5, 0.8, big.get_pixel(x, y).r + (y / float(size.y)) * 0.22 + (1.0 - rise) * 0.08)
			c = c.lerp(Color("55704a") * (0.6 + 0.6 * g), moss * 0.75)
			if out < 13.0:
				c = c * 0.72
			c.a = clampf(out + 0.2, 0.0, 1.0)
			im.set_pixel(x, y, c)
			high[y * size.x + x] = rise * (2.4 + own * 0.8) + g * 1.3 + (minf(out, 13.0) * 0.55 if out < 13.0 else 7.0)
	return _with_normals(im, high, 0.32)


static func quay(size: Vector2i) -> CanvasTexture:                 # the floor stones, with grass hanging over the edge
	var im := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var high := PackedFloat32Array()
	high.resize(size.x * size.y)
	var fine := _grain(size, 0.08, 21)
	for y: int in size.y:
		for x: int in size.x:
			var row := 0 if y < 12 else 1
			var wide := size.x / (5.0 if row == 0 else 4.0)
			var along := fposmod(x + row * 31.0, wide)
			var up := (y - row * 12.0)
			var tall := 12.0 if row == 0 else size.y - 12.0
			var edge := minf(minf(along, wide - along), minf(up, tall - up))
			var g := fine.get_pixel(x, y).r
			var rise := smoothstep(0.3, 3.5, edge + (g - 0.5) * 2.0)
			var c := (Color("8a8078") if row == 0 else Color("5f5a68")) * (0.7 + 0.5 * g) * (0.5 + 0.5 * rise)
			var blade := 5.0 + 9.0 * absf(sin(x * 0.7) * sin(x * 0.173 + 2.0))      # grass
			if y < blade * smoothstep(0.35, 0.65, fine.get_pixel(x, 3).r):
				c = Color("5f7f4c").lerp(Color("8aa05a"), g)
			c.a = 1.0
			im.set_pixel(x, y, c)
			high[y * size.x + x] = rise * 3.0 + g * 1.5
	return _with_normals(im, high, 0.3)


## A body from round limbs: [from, to, radius, radius, colour] in px of the picture. Soft edge, own normal map.
static func body(size: Vector2i, limbs: Array) -> CanvasTexture:
	var im := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var n := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	n.fill(Color(0.5, 0.5, 1.0))
	for l: Array in limbs:
		var a: Vector2 = l[0]
		var b: Vector2 = l[1]
		var box := Rect2(a, Vector2.ZERO).expand(b).grow(maxf(l[2], l[3]) + 1.0).intersection(Rect2(Vector2.ZERO, size - Vector2i.ONE))
		for y: int in range(int(box.position.y), int(box.end.y) + 1):
			for x: int in range(int(box.position.x), int(box.end.x) + 1):
				var q := Vector2(x + 0.5, y + 0.5)
				var t := clampf((q - a).dot(b - a) / maxf((b - a).length_squared(), 0.001), 0.0, 1.0)
				var r := lerpf(l[2], l[3], t)
				var v := (q - a.lerp(b, t)) / r
				var cover := clampf((1.0 - v.length()) * r + 0.5, 0.0, 1.0)
				if cover > 0.0:
					var z := sqrt(maxf(0.0, 1.0 - v.length_squared()))
					var c: Color = l[4] * (0.62 + 0.38 * z - 0.12 * v.y)
					c.a = 1.0
					var was := im.get_pixel(x, y)
					var new := was.lerp(c, cover) if was.a > 0.0 else c
					new.a = maxf(was.a, cover)
					im.set_pixel(x, y, new)
					if cover > 0.5:
						n.set_pixel(x, y, Color(v.x * 0.45 + 0.5, -v.y * 0.45 + 0.5, z * 0.45 + 0.5))
	var t := CanvasTexture.new()
	t.diffuse_texture = ImageTexture.create_from_image(im)
	t.normal_texture = ImageTexture.create_from_image(n)
	return t


## A far layer that repeats every size.x px. kind: "mountains", "village" or "firs". Red = form, green = window, alpha = edge.
static func layer(size: Vector2i, kind: String, number: int) -> ImageTexture:
	var im := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var luck := RandomNumberGenerator.new()
	luck.seed = number
	var grain := _grain(size, 0.02, number)
	var ridge := PackedFloat32Array()
	var peaks: Array[Vector3] = []                                               # x, height, how steep
	for i: int in 9 if kind == "mountains" else 0:
		peaks.append(Vector3((i + luck.randf_range(-0.3, 0.3)) * size.x / 9.0, luck.randf_range(0.5, 0.96) * size.y, luck.randf_range(0.8, 1.25)))
	for x: int in size.x:
		var up := size.y * 0.4 + (sin(x * TAU / size.x * 2.0 + number) * 0.5 + sin(x * TAU / size.x * 5.0 + number * 2.1) * 0.28) * size.y * 0.1
		var rock := (grain.get_pixel(x, 40).r - 0.5) * 34.0 + (grain.get_pixel(x * 3 % size.x, 90).r - 0.5) * 9.0
		for p: Vector3 in peaks:
			var away := absf(wrapf(x - p.x, -size.x * 0.5, size.x * 0.5))
			up = maxf(up, p.y - away * p.z + rock)
		ridge.append(size.y - up)
	for x: int in size.x:
		for y: int in range(int(ridge[x]), size.y):
			var g := grain.get_pixel(x, y).r - 0.5
			var form := clampf(0.5 + g * 0.8, 0.0, 1.0)
			var best := -INF
			var second := -INF
			var deep := clampf((y - ridge[x]) / 50.0, 0.0, 1.0)                    # haze takes the form away further down
			for p: Vector3 in peaks:                                             # the side that looks to the sun is light, the crest wanders
				var off := wrapf(x - p.x, -size.x * 0.5, size.x * 0.5)
				var high := p.y - absf(off) * p.z
				second = maxf(second, minf(high, best))
				if high > best:
					best = high
					form = clampf(0.5 - clampf((off + g * 60.0) / 9.0, -1.0, 1.0) * 0.36 * (1.0 - deep) + g * 0.3, 0.0, 1.0)
			if kind == "mountains":
				form = lerpf(0.5 + g * 0.3, form, smoothstep(0.0, 26.0, best - second))      # soft where two mountains meet, no straight edge
			im.set_pixel(x, y, Color(form, 0, 0, clampf(y + 1.0 - ridge[x], 0.0, 1.0)))
	for i: int in {"mountains": 0, "village": 13, "firs": 46}[kind]:
		var at := luck.randi_range(0, size.x - 1) if kind == "firs" else 330 + i * 29 + luck.randi_range(-5, 5)
		var foot := ridge[at] + 6.0
		if kind == "firs":
			var tall := luck.randf_range(60, 130)
			for up: int in int(tall):
				var half := (tall - up) * 0.2 * (0.6 + 0.55 * fposmod(-up / 11.0, 1.0)) + 0.8
				for dx: int in range(-int(half) - 1, int(half) + 2):
					var a := clampf(half - absf(dx) + 0.5, 0.0, 1.0)
					_put(im, at + dx, int(foot) - up, Color(0.35 + 0.3 * float(dx > 0) + 0.2 * fposmod(up / 11.0, 1.0), 0, 0, a))
		else:
			var wide := luck.randi_range(15, 24)
			var tall := luck.randi_range(16, 34) if i != 7 else 78
			for y: int in range(-tall - wide, 12):
				var half := wide * 0.5 if y > -tall else (wide * 0.5 + 3.0) * (1.0 - (-tall - y) / float(wide))
				for dx: int in range(-int(half) - 1, int(half) + 2):
					var pane := y > -tall + 4 and posmod(y, 13) > 6 and posmod(dx + 40, 8) in [2, 3, 4] and absf(dx) < half - 2.0 and (posmod(dx + 40, 64) / 8 * 7 + posmod(y, 130) / 13 * 5 + i * 3) % 5 < 3
					_put(im, at + dx, int(foot) + y, Color((0.75 if dx < 0 else 0.45) if y > -tall else 0.2, 1.0 if pane else 0.0, 0, clampf(half - absf(dx) + 0.5, 0.0, 1.0)))
	return ImageTexture.create_from_image(im)


static func _put(im: Image, x: int, y: int, c: Color) -> void:
	x = posmod(x, im.get_width())
	if y < 0 or y >= im.get_height() or c.a <= 0.0:
		return
	var was := im.get_pixel(x, y)
	c.a = maxf(c.a, was.a) if was.a > 0.0 and c.a < 1.0 else c.a
	im.set_pixel(x, y, c)


## Dark blades close to the eye. Repeats sideways.
static func reeds(size: Vector2i, number: int) -> ImageTexture:
	var im := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var luck := RandomNumberGenerator.new()
	luck.seed = number
	for i: int in 60:
		var at := fposmod(luck.randfn(size.x * 0.22, size.x * 0.1) if i % 3 else luck.randfn(size.x * 0.8, size.x * 0.05), size.x)
		var tall := luck.randf_range(0.35, 0.98) * size.y
		var bend := luck.randf_range(-0.45, 0.45) * tall
		var thick := luck.randf_range(2.0, 4.2)
		for up: int in int(tall):
			var t := up / tall
			var mid := at + bend * t * t
			var half := thick * (1.0 - t) + 0.4
			if i % 7 == 0 and t > 0.72 and t < 0.93:                              # a bulrush
				half = 4.5
			for x: int in range(int(mid - half) - 1, int(mid + half) + 2):
				_put(im, x, size.y - 1 - up, Color(1, 1, 1, clampf(half - absf(x - mid) + 0.5, 0.0, 1.0)))
	return ImageTexture.create_from_image(im)
