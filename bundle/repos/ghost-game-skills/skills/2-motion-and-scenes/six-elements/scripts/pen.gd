extends RefCounted
## Small drawing helpers. Everything is triangles, so a bent shape never fails to triangulate.
var ci: CanvasItem
var black := false          # flat black shapes, for the shape test
var place := Color.WHITE    # the light of the place; effects take 28% of it
var night := false          # in a dark place the dark line turns into a pale rim
var line := Color.BLACK
var rim := Color.WHITE


func col(c: Color) -> Color:
	if black:
		return Color(0, 0, 0, 1) if c.a >= 0.5 else Color(0, 0, 0, 0)
	if night and c == line:
		c = rim
	var lit := Color(c.r * place.r, c.g * place.g, c.b * place.b, c.a)
	return lit.lerp(c, 0.72)


func tri(a: Vector2, b: Vector2, c: Vector2, k: Color) -> void:
	if absf((b - a).cross(c - a)) < 0.05:
		return
	var q := col(k)
	ci.draw_primitive(PackedVector2Array([a, b, c]), PackedColorArray([q, q, q]), PackedVector2Array())


## A shape that can be seen whole from its middle point.
func fan(mid: Vector2, pts: PackedVector2Array, k: Color) -> void:
	for i in pts.size():
		tri(mid, pts[i], pts[(i + 1) % pts.size()], k)


func strip(a: PackedVector2Array, b: PackedVector2Array, k: Color) -> void:
	for i in a.size() - 1:
		tri(a[i], a[i + 1], b[i + 1], k)
		tri(a[i], b[i + 1], b[i], k)


func edge(pts: PackedVector2Array, k: Color, w: float, closed := true) -> void:
	var p := pts.duplicate()
	if closed:
		p.append(pts[0])
	ci.draw_polyline(p, col(k), w)
	for q in p:
		dot(q, w * 0.5, k)


## Filled shape with its dark line.
func inked(mid: Vector2, pts: PackedVector2Array, fill: Color, line: Color, w := 2.0) -> void:
	fan(mid, pts, fill)
	edge(pts, line, w)


func dot(at: Vector2, r: float, k: Color) -> void:
	if r > 0.2:
		ci.draw_circle(at, r, col(k))


## A line that is thick in the middle or at one end. widths(u) gives the half width.
func taper(pts: PackedVector2Array, k: Color, widths: Callable, grow := 0.0) -> void:
	var a := PackedVector2Array()
	var b := PackedVector2Array()
	for i in pts.size():
		var d := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized().orthogonal()
		var w: float = widths.call(float(i) / (pts.size() - 1)) + grow
		a.append(pts[i] + d * w)
		b.append(pts[i] - d * w)
	strip(a, b, k)


## The same, with a dark line under it, so a pale shape still shows on a pale place.
func ribbon(pts: PackedVector2Array, fill: Color, line: Color, widths: Callable, w := 2.0) -> void:
	taper(pts, line, widths, w)
	taper(pts, fill, widths)


static func rnd(i: int, k := 0) -> float:
	return fposmod(sin(i * 12.9898 + k * 78.233) * 43758.5453, 1.0)


static func star_points(at: Vector2, r: float, points: int, waist: float, turn := 0.0) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in points * 2:
		out.append(at + Vector2.from_angle(turn - PI / 2 + i * PI / points) * (r if i % 2 == 0 else r * waist))
	return out


static func arc_points(at: Vector2, rx: float, ry: float, from: float, sweep: float, n := 24) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n + 1:
		var a := from + sweep * i / n
		out.append(at + Vector2(cos(a) * rx, sin(a) * ry))
	return out
