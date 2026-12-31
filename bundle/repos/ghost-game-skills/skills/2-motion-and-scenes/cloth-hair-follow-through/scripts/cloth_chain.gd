class_name ClothChain
extends Node2D
## Hair, scarf, coat or tail that moves by itself: a chain of points, the same as chain.py. A child of the part it is fastened to.
##   var tail := ClothChain.new()
##   tail.kind = "ponytail"; tail.tall = 64.0; tail.at = Vector2(-6, 0)        # px from the parent, the hero looks to the right
##   tail.wearer = self; tail.body = [[Vector2(0, -56), Vector2(0, -56), 6.0], [Vector2(0, -46), Vector2(0, -32), 5.0]]    # head, chest: from, to, radius
##   add_child(tail); move_child(tail, 0)
## When the hero turns round: tail.side = -1.  Behind him: make it his first child.
## Test: godot --headless --path PROJECT -s cloth_test.gd

## Lengths in body heights, angles in degrees: 0 hangs down, 90 forward, -90 back. The words are explained in chain.py.
const KINDS: Dictionary = {
	"ponytail": {"long": 0.36, "links": 6, "out": -100.0, "swing": [80.0, 85.0], "stiff": 0.10, "curl": 0.0, "bend": 40.0, "pull": 26.0, "air": 4.5, "calm": 6.0, "wave": 0.10, "wide": [0.026, 0.044, 0.050, 0.047, 0.038, 0.024, 0.005], "colour": "7a2f3b"},
	"scarf": {"long": 0.50, "links": 7, "out": -80.0, "swing": [110.0, 110.0], "stiff": 0.03, "curl": 0.0, "bend": 45.0, "pull": 17.0, "air": 6.5, "calm": 4.0, "wave": 0.22, "wide": [0.026, 0.030, 0.033, 0.036, 0.038, 0.040, 0.041, 0.040], "colour": "d8453f"},
	"coat": {"long": 0.37, "links": 4, "out": -14.0, "swing": [75.0, 30.0], "stiff": 0.12, "curl": 0.0, "bend": 24.0, "pull": 30.0, "air": 4.0, "calm": 9.0, "wave": 0.06, "wide": [0.066, 0.080, 0.092, 0.100, 0.104], "colour": "e8a33d"},
	"tail": {"long": 0.62, "links": 8, "out": -62.0, "swing": [60.0, 60.0], "stiff": 0.30, "curl": -13.0, "bend": 32.0, "pull": 8.0, "air": 2.5, "calm": 11.0, "wave": 0.05, "wide": [0.030, 0.034, 0.037, 0.040, 0.042, 0.043, 0.040, 0.030, 0.008], "colour": "c96f3a"}}
const STEP := 1.0 / 120.0         # it always counts in these steps, whatever the picture rate is
const TURNS := 8

@export_enum("ponytail", "scarf", "coat", "tail") var kind := "ponytail"
@export var tall := 64.0          # height of the hero in px
@export var at := Vector2.ZERO    # where it is fastened, from the parent
@export var side := 1             # 1 looks right, -1 left
@export var wind := Vector2.ZERO  # px a second
@export var edge := Color("141a2b")
var wearer: Node2D
var body: Array = []              # [from, to, radius] in px of the wearer
var floor_y := INF                # global; ends that would sink into the ground lie on it
var p := PackedVector2Array()

var _k: Dictionary
var _old := PackedVector2Array()
var _link := 1.0
var _left := 0.0
var _time := 0.0
var _root: Vector2
var _turn := 0.0
var _body_was: Array = []
var _wind_was := Vector2.ZERO


func _process(delta: float) -> void:
	var parent := get_parent() as Node2D
	if parent == null:
		return
	var there: Array = []
	if wearer != null:
		for b: Array in body:
			there.append([wearer.global_transform * (b[0] as Vector2 * Vector2(side, 1)), wearer.global_transform * (b[1] as Vector2 * Vector2(side, 1)), b[2]])
	advance(delta, parent.global_transform * (at * Vector2(side, 1)), parent.global_rotation, there)
	queue_redraw()


## Put it down at once, hanging: at the start, after a door.
func reset(root: Vector2, turn := 0.0) -> void:
	_k = KINDS[kind]
	_link = _k.long * tall / _k.links
	p.resize(_k.links + 1)
	for i in p.size():
		p[i] = root + _way(_k.out).rotated(turn) * _link * i
	_old = p.duplicate()
	_root = root
	_turn = turn
	_body_was = []
	_wind_was = wind


## One picture further. root: global place, turn: angle of the parent in radians, there: body as global [from, to, radius].
func advance(delta: float, root: Vector2, turn := 0.0, there: Array = []) -> void:
	if p.is_empty() or root.distance_to(_root) > tall * 1.2:
		reset(root, turn)
	_left += minf(delta, 0.1)                              # after a hang it goes on, it does not catch up for seconds
	var n := int(_left / STEP + 0.000001)
	_left -= n * STEP
	if n == 0:
		return
	var was: Array = _body_was if _body_was.size() == there.size() else there
	var root_was := _root
	for i in range(1, n + 1):                              # root, body and wind go the way in between too
		var u := float(i) / n
		var mid: Array = []
		for j in there.size():
			mid.append([(was[j][0] as Vector2).lerp(there[j][0], u), (was[j][1] as Vector2).lerp(there[j][1], u), there[j][2]])
		_step(root_was.lerp(root, u), lerp_angle(_turn, turn, u), mid, _wind_was.lerp(wind, u))
	_root = root
	_turn = turn
	_body_was = there
	_wind_was = wind


## The nearest place outside the body.
static func push_out(q: Vector2, there: Array, more := 0.0) -> Vector2:
	for b: Array in there:
		var c := Geometry2D.get_closest_point_to_segment(q, b[0], b[1])
		var far := q.distance_to(c)
		if far < b[2] + more:
			q = c + (q - c if far > 0.0001 else Vector2.LEFT * 0.0001).normalized() * (b[2] + more)
	return q


func _way(angle: float) -> Vector2:
	return Vector2(sin(deg_to_rad(angle)) * side, cos(deg_to_rad(angle)))


func _step(root: Vector2, turn: float, there: Array, air: Vector2) -> void:
	_time += STEP
	var goes := (root - _old[0]) / STEP
	p[0] = root
	_old[0] = root
	for i in range(1, p.size()):
		var v := (p[i] - _old[i]) / STEP
		var felt := air - v                                # the air as this point feels it
		var wave: float = _k.wave * sin(_time * 21.0 - i * 1.25) * i / p.size()
		var a: Vector2 = _k.air * (felt + felt.orthogonal() * wave) + _k.calm * (goes - v) + Vector2(0, _k.pull * tall)
		_old[i] = p[i]
		p[i] += (v + a * STEP) * STEP
	var out := _way(_k.out).rotated(turn)
	for i in range(1, p.size()):                           # stiff at the root, soft at the end
		var way := out if i == 1 else ((p[i - 1] - p[i - 2]) / _link).rotated(deg_to_rad(-_k.curl * side))
		p[i] = p[i].lerp(p[i - 1] + way * _link, _k.stiff * pow(1.0 - float(i - 1) / p.size(), 2))
	for t in TURNS:
		for i in range(1, p.size()):
			var d := p[i] - p[i - 1]
			var wrong := d * (1.0 - _link / maxf(d.length(), 0.0001))
			p[i] -= wrong * (1.0 if i == 1 else 0.5)
			p[i - 1] += wrong * (0.0 if i == 1 else 0.5)
			p[i] = push_out(p[i], there)
	for i in range(1, p.size()):                           # last: no sharp bend, beside the body, every link exactly as long as it is
		var before := out.angle() if i == 1 else (p[i - 1] - p[i - 2]).angle()
		var lo: float = _k.bend if i > 1 else _k.swing[1 if side > 0 else 0]
		var hi: float = _k.bend if i > 1 else _k.swing[0 if side > 0 else 1]
		var a := before + clampf(angle_difference(before, (p[i] - p[i - 1]).angle()), -deg_to_rad(lo), deg_to_rad(hi))
		var q := Vector2.ZERO
		for t in 12:
			q = p[i - 1] + Vector2.from_angle(a) * _link
			var free := push_out(q, there, 0.001 * tall)
			free.y = minf(free.y, floor_y)
			if q.distance_to(free) < 0.0005 * tall:
				break
			a = (free - p[i - 1]).angle()
		p[i] = q


func _draw() -> void:
	if p.is_empty():
		return
	draw_set_transform_matrix(global_transform.affine_inverse())    # the points are global: the hero moves away from them, they follow
	var c := Curve2D.new()                                 # a smooth line through all points
	for i in p.size():
		var bend := (p[mini(i + 1, p.size() - 1)] - p[maxi(i - 1, 0)]) / 6.0
		c.add_point(p[i], -bend, bend)
	var line := PackedVector2Array()
	var wide := PackedFloat32Array()
	for i in p.size() - 1:
		for t in 5:
			line.append(c.sample(i, t / 5.0))
			wide.append(lerpf(_k.wide[i], _k.wide[i + 1], t / 5.0) * tall)
	line.append(p[-1])
	wide.append(_k.wide[-1] * tall)
	var across := PackedVector2Array()                     # to the side at each place, always the same side, so the band never twists
	for i in line.size():
		across.append((line[mini(i + 1, line.size() - 1)] - line[maxi(i - 1, 0)]).normalized().orthogonal())
	var ring := PackedVector2Array()                       # once round: the dark edge
	for i in line.size():
		ring.append(line[i] + across[i] * wide[i])
	for i in range(line.size() - 1, -1, -1):
		ring.append(line[i] - across[i] * wide[i])
	ring.append(ring[0])
	draw_polyline(ring, edge, 0.03 * tall, true)
	var main := Color(_k.colour as String)
	var up := 1.0 if across[line.size() / 2].y < 0.0 else -1.0
	_band(line, wide, across, -1.0, 1.0, main.darkened(0.2))
	_band(line, wide, across, -0.35 * up, 0.75 * up, main)  # light from above


func _band(line: PackedVector2Array, wide: PackedFloat32Array, across: PackedVector2Array, lo: float, hi: float, colour: Color) -> void:
	for i in line.size() - 1:
		draw_primitive(PackedVector2Array([line[i] + across[i] * wide[i] * lo, line[i + 1] + across[i + 1] * wide[i + 1] * lo,
			line[i + 1] + across[i + 1] * wide[i + 1] * hi, line[i] + across[i] * wide[i] * hi]), PackedColorArray([colour]), PackedVector2Array())
