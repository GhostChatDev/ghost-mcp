# The same pose numbers on a figure of simple 3D shapes. Not proven in a finished game.
extends Node3D

const F2 = preload("figure2d.gd")
const DEPTH := {"a": 0.13, "b": -0.13, "f": 0.07, "g": -0.07}   # body heights to each side
var parts := {}
var points := {}   # name -> Vector3, for the check

func _mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED   # one palette: the same colour from every side
	return m

func _part(key: String, mesh: Mesh, c: Color) -> MeshInstance3D:
	if not parts.has(key):
		var n := MeshInstance3D.new()
		n.mesh = mesh
		n.material_override = _mat(c)
		var edge := MeshInstance3D.new()     # ink line: the back faces of a slightly bigger copy
		edge.material_override = _mat(F2.INK)
		edge.material_override.cull_mode = BaseMaterial3D.CULL_FRONT
		edge.material_override.grow = true
		edge.material_override.grow_amount = 0.008
		n.add_child(edge)
		add_child(n)
		parts[key] = n
	parts[key].get_child(0).mesh = parts[key].mesh
	return parts[key]

func _rod(key: String, a: Vector3, b: Vector3, r: float, c: Color) -> void:
	var m := CapsuleMesh.new()
	var had := parts.has(key)
	if had:
		m = parts[key].mesh
	m.radius = r
	m.height = a.distance_to(b) + 2 * r
	var n := _part(key, m, c)
	var up := (b - a).normalized() if a.distance_to(b) > 0.001 else Vector3.UP
	n.transform = Transform3D(Basis(Quaternion(Vector3.UP, up)), (a + b) / 2)

func _ball(key: String, at: Vector3, r: float, c: Color) -> void:
	var m := SphereMesh.new()
	m.radius = r
	m.height = 2 * r
	_part(key, m, c).position = at

# x ahead, y up, z to the near side. Twist turns shoulders and arms round the upright axis.
func show_frame(frame: Dictionary) -> void:
	var j: Dictionary = frame.j
	var spin := Basis(Vector3.UP, deg_to_rad(frame.twist))
	var mid := Vector3(j.chest.x, 0, 0)
	var upper := func(name: String, z: float) -> Vector3:
		return mid + spin * (Vector3(j[name].x, j[name].y, z) - mid)
	for s in ["a", "b"]:
		points["shoulder_" + s] = upper.call("shoulder", DEPTH[s])
		points["elbow_" + s] = upper.call("elbow_" + s, DEPTH[s])
		points["hand_" + s] = upper.call("hand_" + s, DEPTH[s])
	points.tip = upper.call("tip", DEPTH.a)
	for s in ["f", "g"]:
		points["hip_" + s] = Vector3(j.hip.x, j.hip.y, DEPTH[s])
		points["knee_" + s] = Vector3(j["knee_" + s].x, j["knee_" + s].y, DEPTH[s])
		points["foot_" + s] = Vector3(j["foot_" + s].x, j["foot_" + s].y, DEPTH[s])
	var hip := Vector3(j.hip.x, j.hip.y, 0)
	var chest := Vector3(j.chest.x, j.chest.y, 0)
	_rod("trunk", hip, chest, 0.095, F2.COAT)
	for s in ["f", "g"]:
		var c: Color = F2.LEG if s == "f" else F2.LEG_FAR
		_rod("thigh" + s, points["hip_" + s], points["knee_" + s], 0.05, c)
		_rod("shin" + s, points["knee_" + s], points["foot_" + s], 0.04, c)
		_rod("shoe" + s, points["foot_" + s], points["foot_" + s] + Vector3(0.07, 0, 0), 0.04, F2.INK)
	for s in ["a", "b"]:
		_rod("upper" + s, points["shoulder_" + s], points["elbow_" + s], 0.038, F2.COAT if s == "a" else F2.COAT_FAR)
		_rod("fore" + s, points["elbow_" + s], points["hand_" + s], 0.03, F2.SKIN if s == "a" else F2.SKIN_FAR)
	_rod("blade", points.hand_a, points.tip, 0.02, F2.BLADE)
	var head := Vector3(j.head.x, j.head.y, 0)
	_ball("head", head, 0.12, F2.SKIN)
	for z in [-0.045, 0.045]:
		_ball("eye%d" % int(z > 0), head + Vector3(0.108, 0.02, z), 0.022, F2.INK)
