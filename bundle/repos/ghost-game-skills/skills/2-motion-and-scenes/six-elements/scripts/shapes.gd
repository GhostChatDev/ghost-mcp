extends RefCounted
## Six builders, six outlines. ice = separate prisms, water = one smooth mass, fire = teeth that point up,
## earth = blocks, wind = thin and hollow, light = points and rays. Colours come from the element's row.
const Pen = preload("pen.gd")
const Swing = preload("swing.gd")


static func c(row: Dictionary, i: int, a := 1.0, book := "bright") -> Color:
	return Color(Color(row[book][i]), a)


static func line_of(row: Dictionary) -> Color:
	return Color(row.line)


static func _arc(path: Array, v0: float, v1: float, r: Callable, n := 24) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n + 1:
		var u := float(i) / n
		out.append(Swing.point(path, lerpf(v0, v1, u), r.call(u)))
	return out


# ---------------------------------------------------------------- the trail

static func trail(pen: Pen, row: Dictionary, path: Array) -> void:
	match row.trail:
		"prisms": _ice_trail(pen, row, path)
		"glossy_crescent": _water_trail(pen, row, path)
		"toothed_sweep": _fire_trail(pen, row, path)
		"slab_chain": _earth_trail(pen, row, path)
		"thin_crescents": _wind_trail(pen, row, path)
		"star_crescent": _light_trail(pen, row, path)


static func prism(pen: Pen, row: Dictionary, at: Vector2, dir: Vector2, length: float, width: float, pale: float) -> void:
	var n := dir.orthogonal()
	var tip := at + dir * length * 0.55
	var foot := at - dir * length * 0.45
	var a := at + dir * length * 0.22 + n * width * 0.5
	var b := at - dir * length * 0.28 + n * width * 0.36
	var d := at + dir * length * 0.12 - n * width * 0.5
	var e := at - dir * length * 0.30 - n * width * 0.40
	var light := c(row, 1).lerp(c(row, 2), pale)
	var shade := c(row, 0).lerp(c(row, 1), pale)
	var pts := PackedVector2Array([tip, a, b, foot, e, d])
	pen.fan(at, pts, shade)
	pen.tri(tip, a, b, light)
	pen.tri(tip, b, foot, light)
	pen.edge(PackedVector2Array([tip, foot]), c(row, 3), 1.4, false)
	pen.edge(pts, line_of(row), 1.8)


static func _ice_trail(pen: Pen, row: Dictionary, path: Array) -> void:
	pen.taper(_arc(path, 0.0, 1.0, func(_u): return 1.12), c(row, 0), func(u): return 0.4 + u)
	# Separate crystals with air between them, long side pointing out, largest at the blade.
	var places := [0.14, 0.27, 0.40, 0.53, 0.66, 0.79, 0.93]
	for i in places.size():
		var v: float = places[i]
		var p := Swing.at(path, v)
		var out: Vector2 = (p[1] - p[0]).normalized().rotated((Pen.rnd(i, 1) - 0.5) * 0.3)
		var long := lerpf(22.0, 62.0, v) * (0.88 + 0.24 * Pen.rnd(i, 2))
		prism(pen, row, Swing.point(path, v, 1.02) - out * long * 0.18, out, long, minf(long * 0.36, 19.0), 1.0 - v)


static func _water_trail(pen: Pen, row: Dictionary, path: Array) -> void:
	var broad := func(u): return 0.56 * pow(sin(PI * clampf(u * 0.62, 0.0, 1.0)), 0.8)
	var outer := _arc(path, 0.0, 1.0, func(_u): return 1.06, 40)
	var inner := _arc(path, 0.0, 1.0, func(u): return 1.06 - broad.call(u), 40)
	var mid := _arc(path, 0.0, 1.0, func(u): return 1.06 - broad.call(u) * 0.42, 40)
	pen.strip(outer, inner, c(row, 0))
	pen.strip(outer, mid, c(row, 1))
	pen.edge(inner, line_of(row), 2.5, false)
	pen.edge(outer, line_of(row), 6.0, false)
	pen.edge(outer, c(row, 3), 2.6, false)
	for k in [0.22, 0.62]:
		pen.taper(_arc(path, 0.3, 0.93, func(u): return 1.06 - broad.call(0.3 + u * 0.63) * k), c(row, 2), func(u): return 1.6 * sin(PI * u))
	for i in 12:
		var v := 0.34 + 0.66 * Pen.rnd(i, 3)
		var at := Swing.point(path, v, 1.13 + 0.16 * Pen.rnd(i, 4))
		var back := (Swing.point(path, v - 0.05, 1.0) - Swing.point(path, v, 1.0)).normalized()
		drop(pen, row, at, -back, 2.4 + 2.4 * Pen.rnd(i, 5))


static func drop(pen: Pen, row: Dictionary, at: Vector2, going: Vector2, r: float) -> void:
	var back := -going.normalized()
	var pts := PackedVector2Array([at + back * r * 3.0])
	for i in 9:
		pts.append(at + back.rotated(PI * 0.35 + PI * 1.3 * i / 8.0) * r)
	pen.inked(at, pts, c(row, 1), line_of(row), 1.4)
	pen.dot(at + Vector2(-0.3, -0.35) * r, r * 0.3, c(row, 3))


## A flame tongue: it always points UP, whatever way the weapon went.
static func tongue(pen: Pen, row: Dictionary, foot: Vector2, height: float, width: float, lean: float, line := 2.0) -> void:
	var shape := [Vector2(0, 0.08), Vector2(0.5, -0.14), Vector2(0.36, -0.46), Vector2(0.56, -0.66), Vector2(0.2, -0.60),
		Vector2(0.06, -1.0), Vector2(-0.16, -0.62), Vector2(-0.44, -0.70), Vector2(-0.36, -0.36), Vector2(-0.5, -0.12)]
	for layer in [[1.0, 0], [0.68, 1], [0.38, 2]]:
		var pts := PackedVector2Array()
		for q: Vector2 in shape:
			pts.append(foot + Vector2(q.x * width - q.y * lean * height, q.y * height) * layer[0])
		var mid: Vector2 = foot + Vector2(lean * 0.25 * height, -0.24 * height) * layer[0]
		if layer[1] == 0:
			pen.inked(mid, pts, c(row, 0), line_of(row), line)
		else:
			pen.fan(mid, pts, c(row, layer[1]))


static func _fire_trail(pen: Pen, row: Dictionary, path: Array) -> void:
	# The outline is the flames: tall, pointing UP, hard-edged. A soft see-through fire trail
	# turns to smoke on a bright place, and a smooth crescent reads as water.
	var broad := func(u): return 0.20 * smoothstep(0.0, 0.7, u)
	var outer := _arc(path, 0.0, 1.0, func(_u): return 0.96, 40)
	for i in 8:
		var v := 0.08 + i * 0.122
		var long := (34.0 + 42.0 * v) * (1.3 if i % 2 == 1 else 0.8)
		var foot := Swing.point(path, v, 0.90)
		tongue(pen, row, foot, minf(long, foot.y - 3.0), 17.0 + 13.0 * v, 0.14 * (Pen.rnd(i, 6) - 0.5) - 0.08)
	pen.strip(outer, _arc(path, 0.0, 1.0, func(u): return 0.96 - broad.call(u), 40), c(row, 0))
	pen.edge(_arc(path, 0.0, 1.0, func(u): return 0.96 - broad.call(u), 40), line_of(row), 2.0, false)
	pen.strip(outer, _arc(path, 0.0, 1.0, func(u): return 0.96 - broad.call(u) * 0.6, 40), c(row, 1))
	pen.strip(outer, _arc(path, 0.0, 1.0, func(u): return 0.96 - broad.call(u) * 0.24, 40), c(row, 2))


static func rock(pen: Pen, row: Dictionary, at: Vector2, r: float, seed_: int, turn := 0.0) -> void:
	var pts := PackedVector2Array()
	for i in 6:
		pts.append(at + Vector2.from_angle(turn + i * TAU / 6 + (Pen.rnd(seed_, i) - 0.5) * 0.5) * r * (0.78 + 0.5 * Pen.rnd(seed_, i + 7)))
	pen.fan(at, pts, c(row, 1))
	var top := at + Vector2(-0.15, -0.2) * r
	for i in 6:
		var a := pts[i]
		var b := pts[(i + 1) % 6]
		var up := ((a + b) * 0.5 - at).normalized().dot(Vector2(-0.45, -0.89))
		pen.tri(top, a, b, c(row, 2) if up > 0.45 else (c(row, 1) if up > -0.3 else c(row, 0)))
	pen.edge(pts, line_of(row), 2.8)
	pen.edge(PackedVector2Array([pts[3], top, pts[5]]), c(row, 3), 1.2, false)


static func _earth_trail(pen: Pen, row: Dictionary, path: Array) -> void:
	# One heavy chain: square slabs that touch, corners and spikes outside, no smooth edge anywhere.
	# Walk the path and lay the next rock before the last one ends: a chain, never beads on a string.
	var v := 0.05
	var i := 0
	while v < 0.95:
		var p := Swing.at(path, v)
		var out: Vector2 = (p[1] - p[0]).normalized()
		var along := out.orthogonal()
		var r := lerpf(5.0, 17.0, v)
		var mid := Swing.point(path, v, 1.01) + out * (3.0 if i % 2 == 0 else -3.0)
		if i % 3 == 1:
			pen.inked(mid + out * r, PackedVector2Array([mid + along * r * 0.7 + out * r * 0.5, mid + out * r * 2.0, mid - along * r * 0.6 + out * r * 0.5]), c(row, 2), line_of(row), 2.2)
		var pts := PackedVector2Array()
		for k in 5:    # five uneven corners: a cut rock, never a neat square
			var a := out.angle() + k * TAU / 5 + (Pen.rnd(i, k) - 0.5) * 0.7
			pts.append(mid + Vector2.from_angle(a) * r * (0.85 + 0.5 * Pen.rnd(i, k + 4)))
		pen.fan(mid, pts, c(row, 1))
		for k in 5:
			var a := pts[k]
			var b := pts[(k + 1) % 5]
			var up := ((a + b) * 0.5 - mid).normalized().dot(Vector2(-0.45, -0.89))
			if absf(up) > 0.35:
				pen.tri(mid, a, b, c(row, 2) if up > 0 else c(row, 0))
		pen.edge(pts, line_of(row), 2.6)
		var next := v + 0.012
		while next < 0.95 and Swing.point(path, next, 1.01).distance_to(Swing.point(path, v, 1.01)) < r * 1.45:
			next += 0.012
		v = next
		i += 1
	for j in 3:
		rock(pen, row, Swing.point(path, 0.28 + 0.27 * j, 1.40), 5.0 + 1.5 * j, 70 + j, j)


static func _wind_trail(pen: Pen, row: Dictionary, path: Array) -> void:
	# Pale tones are lost on a bright sky, so each thin line lies on a wider dark green one.
	for band in [[1.05, 0.16, 1.0, 4.6], [0.78, 0.34, 0.97, 3.4], [0.52, 0.52, 0.93, 2.4]]:
		var pts := _arc(path, band[1], band[2], func(u): return band[0] + 0.07 * sin(PI * u), 30)
		var wide: float = band[3]
		pen.ribbon(pts, c(row, 2), line_of(row), func(u): return wide * sin(PI * pow(u, 1.5)), 1.7)
	for i in 2:
		var at := Swing.point(path, [0.38, 0.82][i], 1.24 - 0.06 * i)
		var pts := PackedVector2Array()
		for k in 22:
			var u := k / 21.0
			pts.append(at + Vector2.from_angle(2.4 - 4.8 * u + i) * lerpf(17.0, 4.0, u))
		pen.ribbon(pts, c(row, 2), line_of(row), func(u): return 2.0 * (1.0 - u) + 0.4, 1.4)
	for i in 4:
		leaf(pen, row, Swing.point(path, 0.25 + 0.2 * i, 1.22 + 0.1 * Pen.rnd(i, 8)), 7.0, Pen.rnd(i, 9) * TAU)


static func leaf(pen: Pen, row: Dictionary, at: Vector2, r: float, turn: float) -> void:
	var a := Vector2.from_angle(turn) * r
	var n := a.orthogonal() * 0.45
	pen.inked(at, PackedVector2Array([at + a, at + n, at - a, at - n]), c(row, 0), line_of(row), 1.3)
	pen.edge(PackedVector2Array([at - a, at + a]), c(row, 2), 1.0, false)


static func star(pen: Pen, row: Dictionary, at: Vector2, r: float, turn := 0.0) -> void:
	var pts := Pen.star_points(at, r, 4, 0.24, turn)
	pen.inked(at, pts, c(row, 1), line_of(row), 1.6)
	pen.fan(at, Pen.star_points(at, r * 0.55, 4, 0.3, turn), c(row, 3))


static func _light_trail(pen: Pen, row: Dictionary, path: Array) -> void:
	# No additive blend and a narrow body: a bright sweep must not hide who it hits.
	var broad := func(u): return 0.17 * smoothstep(0.0, 0.8, u)
	var outer := _arc(path, 0.0, 1.0, func(_u): return 1.04, 40)
	var inner := _arc(path, 0.0, 1.0, func(u): return 1.04 - broad.call(u), 40)
	pen.strip(outer, _arc(path, 0.0, 1.0, func(u): return 1.04 - broad.call(u) * 2.0, 40), c(row, 2, 0.25))
	pen.strip(outer, inner, c(row, 1))
	pen.strip(outer, _arc(path, 0.0, 1.0, func(u): return 1.04 - broad.call(u) * 0.45, 40), c(row, 3))
	pen.edge(outer, line_of(row), 2.2, false)
	pen.edge(inner, line_of(row), 1.6, false)
	for i in 7:    # rays leaving the rim, straight out
		var v := 0.16 + i * 0.125
		var a := Swing.point(path, v, 1.11)
		var b := Swing.point(path, v, 1.11 + 0.12 + 0.20 * (i % 2))
		pen.ribbon(PackedVector2Array([a, b]), c(row, 1), line_of(row), func(u): return 2.2 * (1.0 - u) + 0.3, 1.2)
	for i in 5:    # big stars that hang where they were made: they are the outline
		var at := Swing.point(path, [0.08, 0.30, 0.52, 0.74, 0.96][i], [1.0, 0.56, 1.36, 0.52, 1.36][i])
		star(pen, row, at.max(Vector2(14, 14)), [15.0, 11.0, 19.0, 10.0, 17.0][i])


# ---------------------------------------------------------------- hand and weapon

static func weapon(pen: Pen, row: Dictionary, grip: Vector2, tip: Vector2) -> void:
	var d := (tip - grip).normalized()
	var n := d.orthogonal()
	var L := grip.distance_to(tip)
	var q := func(x: float, y: float) -> Vector2: return grip + d * x * L + n * y
	var shape := func(a: Array) -> PackedVector2Array:
		var out := PackedVector2Array()
		for p in a:
			out.append(q.call(p[0], p[1]))
		return out
	match row.weapon:
		"crystal_spike":
			var pts: PackedVector2Array = shape.call([[0, 7], [0.18, 9], [0.24, 17], [0.32, 8], [1.0, 0], [0.55, -7], [0.40, -16], [0.34, -8], [0, -7]])
			pen.fan(q.call(0.3, 0), pts, c(row, 1))
			pen.tri(q.call(0, 0), q.call(1.0, 0), q.call(0.3, 8), c(row, 2))
			pen.edge(pts, line_of(row), 2.0)
			pen.edge(shape.call([[0.05, 0], [0.95, 0]]), c(row, 3), 1.6, false)
			var lump: PackedVector2Array = shape.call([[0.14, 0], [0.04, 13], [-0.10, 9], [-0.13, -5], [-0.02, -14], [0.08, -9]])
			pen.inked(grip, lump, c(row, 1), line_of(row))
			pen.tri(grip, lump[1], lump[2], c(row, 2))
		"smooth_blade":
			var spine := PackedVector2Array()
			for i in 16:
				var u := i / 15.0
				spine.append(q.call(u, 7.0 * sin(u * PI * 1.4)))
			pen.ribbon(spine, c(row, 1), line_of(row), func(u): return 7.5 * sin(PI * (0.18 + 0.82 * u)), 2.0)
			pen.taper(spine, c(row, 3), func(u): return 1.6 * sin(PI * u))
			pen.dot(grip, 13.0, line_of(row))
			pen.dot(grip, 11.0, c(row, 1))
			pen.dot(grip + Vector2(-4, -4), 3.0, c(row, 3))
		"saw_flame":
			var a: Array = [[0, 5]]
			for i in 4:
				a += [[0.12 + 0.2 * i, 8.0], [0.28 + 0.2 * i, 15.0 - 2.0 * i]]
			a += [[0.9, 3.0], [1.05, 0.0], [0.5, -6.0], [0.0, -5.0]]
			var pts: PackedVector2Array = shape.call(a)
			pen.strip(shape.call([[0, 0], [0.5, 0], [1.05, 0]]), shape.call([[0, -6], [0.5, -6], [1.05, 0]]), c(row, 1))
			for i in 4:
				pen.tri(q.call(0.05 + 0.2 * i, 0), q.call(0.28 + 0.2 * i, 15.0 - 2.0 * i), q.call(0.32 + 0.2 * i, 0), c(row, 1))
			pen.edge(pts, line_of(row), 1.8)
			pen.edge(shape.call([[0.05, 0], [0.95, 0]]), c(row, 2), 3.0, false)
			for i in 3:
				tongue(pen, row, grip + Vector2((i - 1) * 8.0, 7), 24.0 - absi(i - 1) * 6.0, 13.0, 0.08 * (i - 1), 1.6)
		"knuckle_rod":
			pen.ribbon(shape.call([[0, 0], [1.0, 0]]), c(row, 0), line_of(row), func(_u): return 4.0, 2.0)
			for i in 3:
				rock(pen, row, q.call(0.45 + 0.24 * i, 0), 7.0 + 2.2 * i, 20 + i, d.angle())
			rock(pen, row, grip, 13.0, 31, d.angle())
		"hollow_blade":
			var outer: PackedVector2Array = shape.call([[0.1, 3], [0.35, 11], [0.7, 10], [1.0, 0], [0.7, -5], [0.35, -7], [0.1, -3]])
			pen.edge(outer, line_of(row), 4.6)
			pen.edge(outer, c(row, 2), 1.8)
			for i in 3:
				var v: PackedVector2Array = shape.call([[0.28 + 0.2 * i, 5.0], [0.40 + 0.2 * i, 0.5], [0.28 + 0.2 * i, -3.0]])
				pen.edge(v, line_of(row), 3.6, false)
				pen.edge(v, c(row, 2), 1.4, false)
			for r in [12.0, 7.0]:
				var ring := Pen.arc_points(grip, r, r, 0, TAU, 20)
				pen.edge(ring, line_of(row), 3.8, false)
				pen.edge(ring, c(row, 2), 1.4, false)
		"beam":
			pen.tri(q.call(0, 9), q.call(0, -9), q.call(1.12, 0), c(row, 2, 0.35))
			var pts: PackedVector2Array = shape.call([[0, 4], [0.85, 3], [1.08, 0], [0.85, -3], [0, -4]])
			pen.inked(q.call(0.5, 0), pts, c(row, 3), line_of(row), 1.6)
			pen.edge(shape.call([[0.14, 14], [0.14, -14]]), line_of(row), 6.0, false)
			pen.edge(shape.call([[0.14, 13], [0.14, -13]]), c(row, 1), 3.0, false)
			star(pen, row, grip, 15.0, d.angle())


# ---------------------------------------------------------------- bits at the contact

## age in steps since contact. Each element has ITS brush and ITS fall.
static func bits(pen: Pen, row: Dictionary, at: Vector2, age: float, n := 7) -> void:
	for i in n:
		var dir := Vector2.from_angle(-PI * 0.95 + PI * 1.3 * Pen.rnd(i, 11))
		var speed := 2.0 + 3.0 * Pen.rnd(i, 12)
		var p := at + dir * (8.0 + speed * age) + Vector2(0, 0.5 * 0.26 * row.fall * age * age)
		var vel := dir * speed + Vector2(0, 0.26 * row.fall * age)
		var r := 3.2 + 3.0 * Pen.rnd(i, 13)
		match row.bits:
			"shard": prism(pen, row, p, dir.rotated(age * 0.2), r * 3.2, r * 1.1, Pen.rnd(i, 14))
			"drop": drop(pen, row, p, vel, r * 0.8)
			"spark":
				pen.ribbon(PackedVector2Array([p, p - vel.normalized() * r * 2.2]), c(row, 2), line_of(row), func(u): return r * 0.45 * (1.0 - u), 1.2)
			"stone": rock(pen, row, p, r, i + 40, age * 0.1)
			"leaf": leaf(pen, row, p, r * 1.5, dir.angle() + i)
			"star": star(pen, row, p, r * 1.6, i * 0.3)


# ---------------------------------------------------------------- what stays on a foe

## feet = the middle of the foe's feet, w and h = its box. t = steps since the hit.
static func status(pen: Pen, row: Dictionary, feet: Vector2, w: float, h: float, t: float) -> void:
	var box := func(x: float, y: float) -> Vector2: return feet + Vector2((x - 0.5) * w, (y - 1.0) * h)
	match row.status:
		"body_flames":
			var spots := [[0.55, 0.30], [0.14, 0.62], [0.88, 0.60], [0.02, 1.0], [0.98, 1.0]]
			for k in spots.size():
				var hh: float = [0.62, 0.46, 0.50, 0.36, 0.32][k] * h * (1.0 + 0.1 * sin(0.23 * t + 2 * k))
				tongue(pen, row, box.call(spots[k][0], spots[k][1]), hh, hh * 0.6, (spots[k][0] - 0.5) * 0.3, 1.6)
		"drips_rings":
			for k in 5:
				var u := fposmod(0.020 * t + 0.29 * k, 1.0)
				drop(pen, row, box.call(0.08 + 0.21 * k, 0.12 + 0.82 * u * u), Vector2.DOWN, 2.6 + 1.6 * u)
			for k in 2:
				var u := fposmod(0.012 * t + 0.5 * k, 1.0)
				var ring := Pen.arc_points(feet, w * (0.45 + 0.5 * u), h * 0.08 * (0.6 + u), 0, TAU, 28)
				pen.edge(ring, line_of(row), 4.0, false)
				pen.edge(ring, c(row, 2), 1.6, false)
		"frost_stars":
			var spots := [[0.2, 0.2], [0.8, 0.36], [0.48, 0.62], [0.9, 0.88], [0.12, 0.8]]
			for k in spots.size():
				var at: Vector2 = box.call(spots[k][0], spots[k][1])
				var r := h * (0.11 + 0.04 * sin(0.2 * t + k))
				for a in 3:
					var v := Vector2.from_angle(a * PI / 3 + 0.25) * r
					pen.edge(PackedVector2Array([at - v, at + v]), line_of(row), 3.8, false)
				for a in 3:
					var v := Vector2.from_angle(a * PI / 3 + 0.25) * r
					pen.edge(PackedVector2Array([at - v, at + v]), c(row, 3), 1.6, false)
			for k in 4:   # a rime coat: a row of small spikes along the feet
				var at: Vector2 = box.call(0.08 + 0.28 * k, 1.0)
				pen.inked(at + Vector2(0, -3), PackedVector2Array([at + Vector2(-7, 1), at + Vector2(1, -13 - 3 * (k % 2)), at + Vector2(6, 1)]), c(row, 2), line_of(row), 1.6)
		"hopping_rocks":
			for k in 3:
				var u := fposmod(0.016 * t + 0.33 * k, 1.0)
				pen.dot(feet + Vector2((0.1 + 0.4 * k - 0.5) * w, -h * 0.12 * u), h * lerpf(0.10, 0.17, u), c(row, 2, 0.8))
			for k in 4:
				var u := fposmod(0.026 * t + 0.31 * k, 1.0)
				rock(pen, row, feet + Vector2((0.05 + 0.30 * k - 0.5) * w, -0.30 * h * sin(PI * u) - 6), h * (0.10 + 0.03 * sin(1.7 * k)), k + 50, 0.05 * t * (1 if k % 2 == 0 else -1))
		"circling_bands":
			for k in 3:
				var at := feet + Vector2(0, -h * [0.18, 0.5, 0.84][k])
				var pts := Pen.arc_points(at, w * (0.72 - 0.08 * k), h * 0.11, 0.18 * t + 2.1 * k, 4.0, 26)
				pen.ribbon(pts, c(row, 2), line_of(row), func(u): return 0.055 * h * sin(PI * u), 1.5)
		"orbit_stars":
			var ring := Pen.arc_points(feet + Vector2(0, -h * 1.2), w * 0.58, h * 0.12, 0, TAU, 28)
			pen.edge(ring, line_of(row), 3.4, false)
			pen.edge(ring, c(row, 1), 1.4, false)
			for k in 5:
				var a := 0.05 * t + k * TAU / 5
				star(pen, row, feet + Vector2(cos(a) * w * 0.58, -h * 1.2 + sin(a) * h * 0.12), h * 0.13 * (0.7 + 0.3 * Pen.rnd(k, 15)))


# ---------------------------------------------------------------- the big form

static func pop(age: float) -> float:
	var q := clampf(age / 11.0, 0.0, 1.0) - 1.0
	return 1.0 + 2.4 * q * q * q + 1.4 * q * q    # 0 at the start, 1 at step 11, a little over between


## from = the hero's feet, H = the hero's height, reach = how far ahead, t = steps since the cast.
static func big(pen: Pen, row: Dictionary, from: Vector2, H: float, reach: float, t: float) -> void:
	var b: Dictionary = row.big
	match b.kind:
		"marching_crystals", "flame_wall", "rock_teeth":
			var n := int(reach / H / b.every)
			for i in range(1, n + 1):
				var h: float = H * 0.62 * b.tall * (1.0 - 0.45 * i / (n + 1)) * (0.75 + 0.45 * Pen.rnd(i, 16)) * pop(t - i * 2.1)
				if h < 2.0:
					continue
				var foot := from + Vector2(H * b.every * i, 0)
				var lean: float = b.lean * (0.5 + Pen.rnd(i, 17))
				var wide: float = h * b.thin
				if b.kind == "flame_wall":
					tongue(pen, row, foot, h, wide, lean * 0.4)
				elif b.kind == "marching_crystals":
					prism(pen, row, foot + Vector2(lean * h * 0.4, -h * 0.4), Vector2(lean, -1).normalized(), h, wide * 0.75, 0.2)
				else:    # rock: stubby leaning blocks with flat broken tops, never a soft point
					pen.dot(foot + Vector2(-wide * 0.5, -4), h * 0.13, c(row, 2, 0.8))
					pen.dot(foot + Vector2(wide * 0.6, -2), h * 0.09, c(row, 2, 0.8))
					var top := foot + Vector2(lean * h * 0.9, -h * (0.55 + 0.25 * Pen.rnd(i, 20)))
					var pts := PackedVector2Array([foot + Vector2(-wide * 0.55, 0), top + Vector2(-wide * 0.30, h * 0.06), top + Vector2(wide * 0.20, -h * 0.14), top + Vector2(wide * 0.52, h * 0.10), foot + Vector2(wide * 0.62, 0)])
					pen.fan(foot + Vector2(lean * h * 0.3, -h * 0.25), pts, c(row, 1))
					pen.tri(pts[1], pts[2], pts[3], c(row, 2))
					pen.tri(pts[3], pts[4], foot + Vector2(0, -h * 0.25), c(row, 0))
					pen.edge(pts, line_of(row), 2.8)
					if i % 2 == 0:    # stones thrown up after the teeth, falling back
						var u := clampf((t - i * 2.1) / 30.0, 0.0, 1.0)
						rock(pen, row, foot + Vector2(10.0 * u, -h - 46.0 * sin(PI * u * 0.8)), 8.0, i + 60, u * 3.0)
			if b.kind == "flame_wall":    # embers above the wall
				for i in 14:
					var at := from + Vector2(18 + reach * 0.9 * Pen.rnd(i, 21), -H * (0.8 + 0.85 * Pen.rnd(i, 22)))
					var r := 2.5 + 3.0 * Pen.rnd(i, 23)
					pen.inked(at, PackedVector2Array([at + Vector2(0, -r * 2.2), at + Vector2(r, 0), at + Vector2(0, r), at + Vector2(-r, 0)]), c(row, 2), line_of(row), 1.2)
		"breakers":
			for k in [1, 0]:
				var h: float = H * [0.95, 0.72][k] * pop(t - k * 9)
				var x: float = from.x + lerpf(H * 0.35, reach - H * 0.55, clampf((t - k * 9) / 44.0, 0, 1)) - k * H * 0.42
				var foot := Vector2(x, from.y)
				var w := h * 1.1
				var spine := [Vector2(-0.60, 0), Vector2(-0.34, -0.38), Vector2(-0.10, -0.72), Vector2(0.16, -0.86), Vector2(0.42, -0.80),
					Vector2(0.54, -0.60), Vector2(0.42, -0.50), Vector2(0.28, -0.58), Vector2(0.16, -0.52), Vector2(0.14, -0.28), Vector2(0.34, 0)]
				var pts := PackedVector2Array()
				for p: Vector2 in spine:
					pts.append(foot + Vector2(p.x * w, p.y * h))
				pen.fan(foot + Vector2(-0.08 * w, -0.3 * h), pts, c(row, 1 - k))
				pen.edge(pts, line_of(row), 5.0)
				pen.edge(pts.slice(0, 7), c(row, 3), 2.4, false)
				for i in 7:
					drop(pen, row, foot + Vector2((0.3 + 0.45 * Pen.rnd(i, 18)) * w, -(0.35 + 0.7 * Pen.rnd(i, 19)) * h), Vector2(1, 0.6), 3.0)
		"funnel":
			var mid := from + Vector2(reach * 0.45, 0)
			for i in 7:
				var at := mid + Vector2(sin(i * 1.3 + t * 0.1) * 6.0, -H * (0.06 + 0.17 * i))
				var rx := reach * (0.07 + 0.038 * i) * minf(1.0, pop(t - i * 2))
				var pts := Pen.arc_points(at, rx, rx * 0.22, 0.24 * t + i * 1.7, 4.3, 30)
				pen.ribbon(pts, c(row, 2), line_of(row), func(u): return (1.5 + 0.7 * i) * sin(PI * u), 1.8)
			for i in 10:
				var a := i * 2.4 + t * 0.2
				leaf(pen, row, mid + Vector2(cos(a) * reach * 0.3, -H * (0.1 + 0.11 * i)), 6.0, a)
		"rays_rings":
			var mid := from + Vector2(reach * 0.5, -H * 0.75)
			var grow := pop(t)
			for i in 12:
				var d := Vector2.from_angle(i * TAU / 12 + 0.13)
				var len_ := H * (0.95 if i % 2 == 0 else 0.68) * grow
				pen.ribbon(PackedVector2Array([mid + d * H * 0.34, mid + d * len_]), c(row, 1), line_of(row), func(u): return 4.5 * (1.0 - u) + 0.4, 1.4)
			for r in [0.40, 0.55]:
				var ring := Pen.arc_points(mid, H * r * grow, H * r * grow, 0, TAU, 40)
				pen.edge(ring, line_of(row), 5.0, false)
				pen.edge(ring, c(row, 1), 2.2, false)
			star(pen, row, mid, H * 0.36 * grow)
