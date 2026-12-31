extends Node3D
## The example 3D figure for bake.gd: a baker with a tall hat, an apron and a bread peel, built from round meshes.
## Height 1.0, feet at the origin, looking to +x. Copy it, or give your own scene the four bake_ functions.

const STRIDE := 0.56
const STAY := 0.62
var parts := {}
var pose_now := {}
var tail := 0.0
var tail_speed := 0.0


func _paint(c: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load((get_script() as Script).resource_path.get_base_dir().path_join("painted.gdshader"))
	m.set_shader_parameter("paint", c)
	var line := ShaderMaterial.new()
	line.shader = load((get_script() as Script).resource_path.get_base_dir().path_join("outline.gdshader"))
	m.next_pass = line
	return m


func _mesh(name: String, mesh: Mesh, c: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _paint(c)
	add_child(mi)
	parts[name] = mi
	return mi


func _rod(name: String, r: float, c: Color, r2 := -1.0, long := 0.2) -> void:
	if r2 < 0:
		var cap := CapsuleMesh.new()
		cap.radius = r
		cap.height = long + 2 * r
		_mesh(name, cap, c)
	else:
		var cyl := CylinderMesh.new()
		cyl.bottom_radius = r
		cyl.top_radius = r2
		cyl.height = long
		_mesh(name, cyl, c)


func _ball(name: String, size: Vector3, c: Color) -> void:
	var s := SphereMesh.new()
	s.radius = 0.5
	s.height = 1.0
	s.radial_segments = 48
	var mi := _mesh(name, s, c)
	mi.scale = size
	mi.material_override.next_pass.set_shader_parameter("width", 0.013 / size.x)


func _ready() -> void:
	var shirt := Color("#4f7fa6")
	var trousers := Color("#5a4668")
	var boots := Color("#6d452f")
	var skin := Color("#e3a078")
	var white := Color("#efe4cf")
	for side in ["n", "f"]:
		var far := 0.62 if side == "f" else 1.0
		_rod("thigh" + side, 0.055, trousers * far, -1.0, 0.17)
		_rod("shin" + side, 0.045, trousers * far, -1.0, 0.17)
		_ball("boot" + side, Vector3(0.15, 0.075, 0.09), boots * far)
		_rod("upper" + side, 0.047, shirt * far, -1.0, 0.11)
		_rod("fore" + side, 0.040, shirt * far, -1.0, 0.10)
		_ball("hand" + side, Vector3(0.065, 0.065, 0.065), skin * far)
	_ball("belly", Vector3(0.30, 0.33, 0.27), shirt)
	_rod("apron", 0.165, white, 0.105, 0.30)
	_ball("head", Vector3(0.17, 0.175, 0.16), skin)
	_ball("nose", Vector3(0.055, 0.042, 0.04), skin * 0.94)
	_ball("eye", Vector3(0.022, 0.032, 0.02), Color("#171020"))
	_ball("moustache", Vector3(0.10, 0.035, 0.07), Color("#8a4b32"))
	_rod("hatband", 0.075, white, 0.082, 0.09)
	_ball("hattop", Vector3(0.23, 0.13, 0.20), white)
	_rod("tie", 0.022, Color("#c8503f"), -1.0, 0.09)
	_rod("peel", 0.012, Color("#a87443"), -1.0, 0.56)
	_ball("blade", Vector3(0.17, 0.045, 0.14), Color("#b98450"))
	_ball("loaf", Vector3(0.11, 0.075, 0.09), Color("#d88b34"))
	for n in ["eye"]:
		parts[n].material_override.next_pass = null


func bake_height() -> float:
	return 1.0


## Lays a part from a to b (a rod's own up axis runs from a to b).
func _span(name: String, a: Vector3, b: Vector3) -> void:
	var up := (b - a).normalized()
	var x := up.cross(Vector3(0, 0, 1)).normalized()
	parts[name].transform = Transform3D(Basis(x, up, x.cross(up)), (a + b) * 0.5)


func _at(name: String, p: Vector3, turn := 0.0) -> void:
	var s: Vector3 = parts[name].scale
	parts[name].transform = Transform3D(Basis(Vector3(0, 0, 1), turn) * Basis.from_scale(s), p)


static func _to(p: Vector3, degrees: float, length: float) -> Vector3:     # 0 = down, 90 = forward, 180 = up
	var a := deg_to_rad(degrees)
	return p + Vector3(sin(a), -cos(a), 0) * length


static func _knee(hip: Vector3, ankle: Vector3) -> Vector3:
	var d := ankle - hip
	var l := clampf(d.length(), 0.001, 0.339)
	var a := acos(clampf(l / 0.34, -1.0, 1.0))
	return hip + Vector3(d.x, d.y, 0).normalized().rotated(Vector3(0, 0, 1), a) * 0.17


func bake_apply(p: Dictionary, move: Vector2) -> void:
	pose_now = p
	# the apron strings and hat lag behind: one spring, simulated every tick
	var want: float = -move.x * 9.0 - p.lean * 0.004
	tail_speed = tail_speed * 0.86 + (want - tail) * 0.05
	tail += tail_speed
	var hip := Vector3(p.hx, p.hy, 0)
	var lean: float = deg_to_rad(p.lean)
	var spine := Vector3(sin(lean), cos(lean), 0)
	var belly := hip + spine * 0.11
	var chest := hip + spine * 0.21
	var head := hip + spine * 0.335
	_at("belly", belly, -lean)
	_span("apron", hip + Vector3(tail * 0.6, -0.16, 0.01), hip + spine * 0.14 + Vector3(0.014, 0, 0.01))
	_at("head", head)
	_at("nose", head + Vector3(0.088, -0.005, 0.02))
	_at("eye", head + Vector3(0.060, 0.022, 0.085))
	_at("moustache", head + Vector3(0.062, -0.036, 0.055), -0.25)
	_span("hatband", head + Vector3(-0.01, 0.065, 0), head + Vector3(-0.022 + tail * 0.2, 0.155, 0))
	_at("hattop", head + Vector3(-0.030 + tail * 0.45, 0.175, 0), 0.12)
	_span("tie", chest + Vector3(0.05, 0.055, 0.10), chest + Vector3(0.075 + tail, -0.04, 0.12))
	var hands := {}
	for side in ["n", "f"]:
		var z := 0.13 if side == "n" else -0.13
		var shoulder := chest + Vector3(-0.01, 0.015, z)
		var u: float = p["u" + side]
		var f: float = p["f" + side]
		var elbow := _to(shoulder, u, 0.125)
		var hand := _to(elbow, f, 0.115)
		_span("upper" + side, shoulder, elbow)
		_span("fore" + side, elbow, hand)
		_at("hand" + side, hand)
		hands[side] = hand
		var at := Vector3(p[side + "x"], p[side + "y"] + 0.062, z * 0.55)
		var h := hip + Vector3(0, 0, z * 0.55)
		var knee := _knee(h, at)
		_span("thigh" + side, h, knee)
		_span("shin" + side, knee, at)
		_at("boot" + side, at + Vector3(0.028, -0.018, 0), 0.0)
	var tool_from := _to(hands.n, p.tool, -0.12)
	var tool_to := _to(hands.n, p.tool, 0.40)
	_span("peel", tool_from, tool_to)
	_at("blade", tool_to, deg_to_rad(p.tool - 90.0))
	_at("loaf", _to(tool_to, p.tool + 90.0, 0.052), deg_to_rad(p.tool - 90.0))


func bake_points() -> Dictionary:
	return {"tool": parts.blade.position, "near": Vector3(pose_now.nx, pose_now.ny, 0), "far": Vector3(pose_now.fx, pose_now.fy, 0)}


func _guard() -> Dictionary:
	return {"hx": 0.0, "hy": 0.362, "lean": 3.0, "nx": 0.07, "ny": 0.0, "fx": -0.07, "fy": 0.0,
		"un": 20.0, "fn": 80.0, "uf": -18.0, "ff": 15.0, "tool": 100.0}


func _foot(t: float) -> Array:
	t = fposmod(t, 1.0)
	var front := 0.16
	if t < STAY:
		return [front - STRIDE * t, 0.0, true]
	var k := (t - STAY) / (1.0 - STAY)
	var back := front - STRIDE * STAY
	return [lerpf(back, front, k * k * (3 - 2 * k)), 0.065 * sin(PI * pow(k, 0.75)), false]


func bake_clips() -> Dictionary:
	var idle: Array = []
	var walk: Array = []
	var planted: Array = []
	for i in 6:
		var w := TAU * i / 6.0
		var p := _guard()
		p.hy += 0.008 * sin(w)
		p.lean += 2.0 * sin(w - 0.6)
		p.un += 3.0 * sin(w - 0.9)
		p.tool += 4.0 * sin(w - 1.1)
		idle.append(p)
	for i in 8:
		var t := i / 8.0
		var p := _guard()
		var near := _foot(t)
		var far := _foot(t + 0.5)
		p.nx = near[0]
		p.ny = near[1]
		p.fx = far[0]
		p.fy = far[1]
		p.hy = 0.358 + 0.012 * cos(2 * TAU * t - 2.2)
		p.lean = 6.0
		p.uf = 24.0 * cos(TAU * t)
		p.ff = 30.0 + 20.0 * cos(TAU * t)
		p.un = 18.0 - 6.0 * cos(TAU * t)
		walk.append(p)
		planted.append((["near"] if near[2] else []) + (["far"] if far[2] else []))
	var back := _guard()
	back.merge({"lean": -10.0, "un": -40.0, "fn": -5.0, "tool": -95.0, "uf": 50.0, "ff": 90.0, "nx": 0.11, "hy": 0.35}, true)
	var back2 := back.duplicate()
	back2.merge({"lean": -14.0, "un": -55.0, "tool": -108.0}, true)
	var strike := _guard()
	strike.merge({"lean": 24.0, "un": 72.0, "fn": 96.0, "tool": 92.0, "uf": -50.0, "ff": -20.0, "nx": 0.18, "fx": -0.11, "hy": 0.325}, true)
	var hold := strike.duplicate()
	hold.merge({"lean": 28.0, "un": 55.0, "fn": 78.0, "tool": 80.0}, true)
	var home := mix(hold, _guard(), 0.57)
	return {"idle": {"frames": idle, "ticks": [9, 9, 9, 9, 9, 9], "loop": true, "planted": [["near", "far"], ["near", "far"],
				["near", "far"], ["near", "far"], ["near", "far"], ["near", "far"]]},
		"walk": {"frames": walk, "ticks": [6, 6, 6, 6, 6, 6, 6, 6], "loop": true, "travel": STRIDE / 48.0, "from": "idle", "planted": planted},
		"swing": {"frames": [back, back2, strike, hold, hold, home], "ticks": [8, 9, 3, 3, 9, 6], "loop": false, "hit": [2], "from": "idle"}}


static func mix(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var out := {}
	for n in b:
		out[n] = lerpf(a[n], b[n], k)
	return out
