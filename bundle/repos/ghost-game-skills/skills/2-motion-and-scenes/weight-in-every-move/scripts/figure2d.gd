# A figure of flat parts. Put motion.step() into .frame and call queue_redraw().
extends Node2D

const INK := Color("1c1a22")
const COAT := Color("3f7d8c")
const COAT_FAR := Color("28505c")
const LEG := Color("7a4b6e")
const LEG_FAR := Color("4d3047")
const SKIN := Color("e9b08a")
const SKIN_FAR := Color("a87a62")
const BLADE := Color("f2ead2")

var frame := {}
var px := 120.0          # pixels per body height
var flat := false        # black silhouette, to judge the shape
var flash := 0.0         # set from frame.flash: 0.88, 0.62, 0.30 on the three steps after a hit
var face := 1            # -1 draws the figure mirrored (see motion.turn)
var coat := COAT
var leg := LEG
var skin := SKIN
var hair := Color("3a2a30")
var key := Color.WHITE   # the hour's light on the lit side
var shade := Color(0.72, 0.70, 0.84)   # the other side: tinted, never black
var rim := Color(0, 0, 0, 0)           # a back light; alpha 0 = none
var coat_tail := 0.19    # body heights of coat below the hip; 0 = a short jacket
var mane := 0.20         # length of the tied hair behind the head; 0 = short hair
var sash := Color("#da534f")  # the belt and its loose end, the one accent
var show_box := Rect2()  # body heights

func at(v: Vector2) -> Vector2:
	return Vector2(v.x * face, -v.y) * px

# ink outline, the shade side, the lit side toward the upper left, then the back light on the other edge
func limb(a: Vector2, b: Vector2, w: float, c: Color, edge := true) -> void:
	var r := w * px / 2.0
	var toward := Vector2(-0.5, -0.87)
	var lit: Color = (c * key).lerp(Color("fbe8d8"), flash)
	var layers := [[INK, r + 2.0 if edge else r, Vector2.ZERO], [c * shade, r, Vector2.ZERO], [lit, r * 0.80, toward * r * 0.20]]
	if flat:
		layers = [[INK, r + 2.0, Vector2.ZERO]]
	for l in layers:
		var col: Color = l[0]
		col.a = 1.0
		draw_line(at(a) + l[2], at(b) + l[2], col, l[1] * 2.0, true)
		draw_circle(at(a) + l[2], l[1], col)
		draw_circle(at(b) + l[2], l[1], col)
	if rim.a > 0.0 and not flat and r > 3.0:
		var back := Vector2(face * -1.0, -0.3).normalized() * r * 0.78
		draw_line(at(a) + back, at(b) + back, rim, maxf(r * 0.24, 1.2), true)

# a flat piece of cloth or hair: an inked shape that never goes under the floor
func flap(points: Array, c: Color) -> void:
	var pts := PackedVector2Array()
	for p: Vector2 in points:
		pts.append(at(Vector2(p.x, maxf(p.y, 0.012))))
	if Geometry2D.triangulate_polygon(pts).size() == 0:
		return
	var lit: Color = (c * key).lerp(Color("fbe8d8"), flash)
	lit.a = 1.0
	draw_colored_polygon(pts, INK if flat else lit)
	pts.append(pts[0])
	draw_polyline(pts, INK, 2.0, true)

func _draw() -> void:
	if frame.is_empty():
		return
	var j: Dictionary = frame.j
	flash = frame.get("flash", 0.0)
	if show_box.size.x > 0:
		draw_rect(Rect2(at(show_box.position + Vector2(0, show_box.size.y)), show_box.size * px), Color("d8432f"), false, 2.0)
	limb(j.shoulder, j.elbow_b, 0.07, coat.darkened(0.3))
	limb(j.elbow_b, j.hand_b, 0.055, skin.darkened(0.25))
	limb(j.hip, j.knee_g, 0.10, leg.darkened(0.3))
	limb(j.knee_g, j.foot_g, 0.075, leg.darkened(0.3))
	limb(j.foot_g, j.foot_g + Vector2(0.06, 0.0), 0.065, leg.darkened(0.5))
	var down: Vector2 = (j.hip - j.chest).normalized()
	var side := down.orthogonal() if down.orthogonal().x > 0.0 else -down.orthogonal()   # toward the front
	if coat_tail > 0.0:      # the back tail hangs behind the near leg and swings out as the body leans
		flap([j.hip - side * 0.07, j.hip + side * 0.02, j.hip + down * coat_tail * 0.75 + Vector2(-0.05, 0),
			j.hip + down * coat_tail + Vector2(-0.17, 0.01)], coat.darkened(0.22))
	limb(j.hip, j.chest, 0.17, coat)
	limb(j.hip, j.knee_f, 0.10, leg)
	limb(j.knee_f, j.foot_f, 0.075, leg)
	limb(j.foot_f, j.foot_f + Vector2(0.06, 0.0), 0.065, leg.darkened(0.35))
	if coat_tail > 0.0:
		flap([j.hip - down * 0.03 - side * 0.08, j.hip - down * 0.03 + side * 0.08,
			j.hip + down * coat_tail * 0.62 + side * 0.09, j.hip + down * coat_tail * 0.5 - side * 0.01], coat)
	flap([j.hip - down * 0.07 - side * 0.09, j.hip - down * 0.07 + side * 0.09, j.hip - down * 0.02 + side * 0.09,
		j.hip - down * 0.02 - side * 0.09], sash)
	flap([j.hip - down * 0.06 - side * 0.07, j.hip - down * 0.03 - side * 0.09, j.hip + down * 0.06 + Vector2(-0.22, 0.02),
		j.hip + down * 0.14 + Vector2(-0.17, 0)], sash)
	var up: Vector2 = (j.head - j.chest).normalized()
	if mane > 0.0:
		flap([j.head + up * 0.11 + Vector2(-0.04, 0), j.head + up * 0.02 + Vector2(-0.10, 0),
			j.head + Vector2(-0.11 - mane * 0.45, -mane * 0.25), j.head + Vector2(-0.06 - mane, -mane * 0.7),
			j.head + Vector2(-0.09 - mane * 0.55, -mane * 0.02), j.head + up * 0.10 + Vector2(-0.14, 0)], hair)
	limb(j.head, j.head, 0.23, skin)
	limb(j.head + up * 0.072 + Vector2(-0.04, 0), j.head + up * 0.092 + Vector2(0.01, 0), 0.085, hair)
	limb(j.head + Vector2(-0.06, 0.02), j.head + Vector2(-0.14, -0.02), 0.06, hair)
	if not flat:
		draw_circle(at(j.eye), 0.022 * px, INK)
	if frame.smear and frame.trail.size() > 1:   # the one smear: the way the blade really came, wide at the blade
		var pts := PackedVector2Array()
		var inner := PackedVector2Array()
		var was: Array = frame.trail
		for n in was.size() - 1:
			var from: Vector2 = was[n][1]
			var to: Vector2 = was[n + 1][1]
			for i in range(0 if n == 0 else 1, 9):
				var u := (n + i / 8.0) / (was.size() - 1)
				var d := Vector2.from_angle(lerp_angle(from.angle(), to.angle(), i / 8.0)) * lerpf(from.length(), to.length(), i / 8.0)
				pts.append(at(j.shoulder + d))
				inner.append(at(j.shoulder + d * (1.0 - 0.34 * u - 0.01)))
		inner.reverse()
		pts.append_array(inner)
		if Geometry2D.triangulate_polygon(pts).size() > 0:
			draw_colored_polygon(pts, INK if flat else BLADE)
	limb(j.hand_a, j.tip, 0.04, BLADE)
	limb(j.hand_a.lerp(j.tip, 0.06), j.hand_a.lerp(j.tip, 0.09), 0.085, hair)   # the guard of the blade
	limb(j.shoulder, j.elbow_a, 0.075, coat)
	limb(j.elbow_a, j.hand_a, 0.06, skin)
