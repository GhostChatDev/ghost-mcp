extends RefCounted
## Builds the demo figure, a small clockwork gardener with a sprout on his head, and saves him as a real .glb:
## one mesh on 17 bones, 6 materials, 3 clips. Your game brings its own .glb, from Blender for example.
## glTF and Godot agree: 1 unit = 1 m, y is up, the figure stands on y = 0 and looks along +z.

const COLOURS: Dictionary = {                       # colour, metal, rough
	"enamel": ["2f8f8a", 0.1, 0.35], "cream": ["f2e2c0", 0.0, 0.55], "copper": ["d9824a", 0.6, 0.35],
	"dark": ["2b2d3f", 0.2, 0.5], "leaf": ["7fc25a", 0.0, 0.7], "eye": ["ffc23d", 0.0, 0.4]}
const BONES: Array = [["hips", "", 0, 0.60, 0], ["spine", "hips", 0, 0.70, 0], ["head", "spine", 0, 1.08, 0], ["sprout", "head", 0, 1.43, 0], ["tip", "sprout", 0, 1.53, 0],
	["arm_l", "spine", 0.28, 0.98, 0], ["fore_l", "arm_l", 0.31, 0.78, 0], ["hand_l", "fore_l", 0.31, 0.58, 0], ["thigh_l", "hips", 0.12, 0.60, 0], ["shin_l", "thigh_l", 0.12, 0.34, 0], ["foot_l", "shin_l", 0.12, 0.08, 0],
	["arm_r", "spine", -0.28, 0.98, 0], ["fore_r", "arm_r", -0.31, 0.78, 0], ["hand_r", "fore_r", -0.31, 0.58, 0], ["thigh_r", "hips", -0.12, 0.60, 0], ["shin_r", "thigh_r", -0.12, 0.34, 0], ["foot_r", "shin_r", -0.12, 0.08, 0]]
const LEG: float = 0.26

var _skeleton: Skeleton3D
var _heaps: Dictionary = {}                         # colour -> arrays that grow


func save(path: String) -> Error:
	var root := Node3D.new()
	root.name = "Gardener"
	_skeleton = Skeleton3D.new()
	_skeleton.name = "Skeleton3D"
	root.add_child(_skeleton)
	_skeleton.owner = root
	for b: Array in BONES:
		var i := _skeleton.add_bone(b[0])
		var at := Vector3(b[2], b[3], b[4])
		if b[1] != "":
			var up := _skeleton.find_bone(b[1])
			_skeleton.set_bone_parent(i, up)
			at -= _skeleton.get_bone_global_rest(up).origin
		_skeleton.set_bone_rest(i, Transform3D(Basis.IDENTITY, at))
	_skeleton.reset_bone_poses()
	_parts()
	var skin := MeshInstance3D.new()
	skin.name = "Body"
	skin.mesh = _mesh()
	skin.skin = _skeleton.create_skin_from_rest_transforms()
	_skeleton.add_child(skin)
	skin.owner = root
	skin.skeleton = NodePath("..")
	var player := AnimationPlayer.new()
	player.name = "AnimationPlayer"
	root.add_child(player)
	player.owner = root
	var book := AnimationLibrary.new()
	for clip: Array in [["idle", 2.4, _idle], ["run", 0.56, _run], ["roll", 0.6, _roll]]:
		book.add_animation(clip[0], _clip(clip[1], clip[2]))
	player.add_animation_library("", book)
	var state := GLTFState.new()
	var doc := GLTFDocument.new()
	var err := doc.append_from_scene(root, state)
	if err == OK:
		err = doc.write_to_filesystem(state, path)
	root.free()
	return err


# --- the body: simple solids, each fixed to one bone ---

func _parts() -> void:
	_ball("spine", "enamel", Vector3(0, 0.86, 0), Vector3(0.27, 0.29, 0.24))
	_ball("spine", "cream", Vector3(0, 0.84, 0.07), Vector3(0.18, 0.2, 0.19))
	_ring("spine", "copper", Vector3(0, 0.66, 0), 0.17, 0.05)
	_ring("spine", "copper", Vector3(0, 1.1, 0), 0.13, 0.045)
	_rod("spine", "copper", Vector3(0, 0.74, -0.27), Vector3(0, 1.02, -0.27), 0.12)
	_ring("spine", "dark", Vector3(0, 0.88, -0.27), 0.115, 0.02)
	_ball("head", "cream", Vector3(0, 1.26, 0), Vector3(0.25, 0.2, 0.22))
	_ball("head", "dark", Vector3(0, 1.255, 0.07), Vector3(0.2, 0.135, 0.17))
	for s: float in [-1.0, 1.0]:
		_ball("head", "eye", Vector3(s * 0.085, 1.265, 0.215), Vector3(0.038, 0.058, 0.025))
		_rod("head", "copper", Vector3(s * 0.22, 1.26, 0), Vector3(s * 0.27, 1.26, 0), 0.07)
	_rod("sprout", "leaf", Vector3(0, 1.43, 0), Vector3(0, 1.55, 0), 0.018)
	for s: float in [-1.0, 1.0]:
		_ball("tip", "leaf", Vector3(s * 0.085, 1.585, 0), Vector3(0.105, 0.022, 0.05), Vector3(0, 0, s * 0.45))
	for side: String in ["_l", "_r"]:
		var x := 1.0 if side == "_l" else -1.0
		_ball("arm" + side, "copper", Vector3(x * 0.27, 0.98, 0), Vector3.ONE * 0.075)
		_rod("arm" + side, "dark", Vector3(x * 0.28, 0.96, 0), Vector3(x * 0.31, 0.8, 0), 0.042)
		_rod("fore" + side, "enamel", Vector3(x * 0.31, 0.76, 0), Vector3(x * 0.31, 0.64, 0), 0.066)
		_ball("hand" + side, "cream", Vector3(x * 0.31, 0.545, 0), Vector3.ONE * 0.07)
		_rod("thigh" + side, "dark", Vector3(x * 0.12, 0.58, 0), Vector3(x * 0.12, 0.36, 0), 0.05)
		_rod("shin" + side, "enamel", Vector3(x * 0.12, 0.33, 0), Vector3(x * 0.12, 0.16, 0), 0.07)
		_ball("foot" + side, "copper", Vector3(x * 0.12, 0.07, 0.04), Vector3(0.09, 0.07, 0.15))


func _ball(bone: String, colour: String, at: Vector3, size: Vector3, turn: Vector3 = Vector3.ZERO) -> void:
	var m := SphereMesh.new()
	m.radius = 1.0
	m.height = 2.0
	m.radial_segments = 20
	m.rings = 10
	_add(m, Transform3D(Basis.from_euler(turn) * Basis.from_scale(size), at), bone, colour)


func _ring(bone: String, colour: String, at: Vector3, radius: float, thick: float) -> void:
	var m := TorusMesh.new()
	m.inner_radius = radius - thick * 0.5
	m.outer_radius = radius + thick * 0.5
	m.rings = 24
	m.ring_segments = 8
	_add(m, Transform3D(Basis.IDENTITY, at), bone, colour)


func _rod(bone: String, colour: String, from: Vector3, to: Vector3, radius: float) -> void:
	var m := CapsuleMesh.new()
	m.radius = radius
	m.height = from.distance_to(to) + radius * 2.0
	m.radial_segments = 14
	m.rings = 4
	_add(m, Transform3D(Basis(Quaternion(Vector3.UP, (to - from).normalized())), (from + to) * 0.5), bone, colour)


func _add(m: PrimitiveMesh, place: Transform3D, bone: String, colour: String) -> void:
	var a := m.get_mesh_arrays()
	if not _heaps.has(colour):
		_heaps[colour] = [PackedVector3Array(), PackedVector3Array(), PackedInt32Array(), PackedFloat32Array(), PackedInt32Array()]
	var h: Array = _heaps[colour]
	var first: int = h[0].size()
	h[0].append_array(place * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array))
	var turn := place.basis.inverse().transposed()          # normals of a squeezed ball need the inverse
	var i := _skeleton.find_bone(bone)
	for n: Vector3 in a[Mesh.ARRAY_NORMAL]:
		h[1].append((turn * n).normalized())
		h[2].append_array(PackedInt32Array([i, 0, 0, 0]))
		h[3].append_array(PackedFloat32Array([1, 0, 0, 0]))
	for k: int in a[Mesh.ARRAY_INDEX]:
		h[4].append(first + k)


func _mesh() -> ArrayMesh:
	var mesh := ArrayMesh.new()
	for colour: String in _heaps:
		var h: Array = _heaps[colour]
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = h[0]
		a[Mesh.ARRAY_NORMAL] = h[1]
		a[Mesh.ARRAY_BONES] = h[2]
		a[Mesh.ARRAY_WEIGHTS] = h[3]
		a[Mesh.ARRAY_INDEX] = h[4]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var m := StandardMaterial3D.new()
		m.resource_name = colour
		m.albedo_color = Color(COLOURS[colour][0])
		m.metallic = COLOURS[colour][1]
		m.roughness = COLOURS[colour][2]
		if colour == "eye":
			m.emission_enabled = true
			m.emission = m.albedo_color
			m.emission_energy_multiplier = 0.45
		mesh.surface_set_material(mesh.get_surface_count() - 1, m)
	return mesh


# --- the clips: a pose for every 1/30 s. "hips" is a place, all others are turns (radians, x = nod forward) ---

func _clip(long: float, pose: Callable) -> Animation:
	var out := Animation.new()
	out.length = long
	var steps := roundi(long * 30.0)
	var tracks := {}
	for s: int in steps + 1:
		var p: Dictionary = pose.call(s / float(steps))
		for bone: String in p:
			if not tracks.has(bone):
				tracks[bone] = out.add_track(Animation.TYPE_POSITION_3D if bone == "place" else Animation.TYPE_ROTATION_3D)
				out.track_set_path(tracks[bone], "Skeleton3D:%s" % ("hips" if bone == "place" else bone))
			if bone == "place":
				out.position_track_insert_key(tracks[bone], long * s / steps, Vector3(0, 0.6, 0) + p[bone])
			else:
				out.rotation_track_insert_key(tracks[bone], long * s / steps, Quaternion.from_euler(p[bone]))
	return out


## Puts the ankle where it should be: z forward, y up, seen from the hip in rest. Fills thigh, shin and foot.
func _leg(p: Dictionary, side: String, ankle: Vector2, toe: float) -> void:
	var d: Vector2 = ankle - Vector2(p.place.z, 0.6 + p.place.y)
	var c := clampf(d.length(), 0.12, LEG * 2.0 - 0.002)
	var line := atan2(d.x, -d.y)
	var knee := acos(clampf(c / (2.0 * LEG), -1.0, 1.0))
	p["thigh" + side] = Vector3(-(line + knee), 0, 0)
	p["shin" + side] = Vector3(knee * 2.0, 0, 0)
	p["foot" + side] = Vector3(line - knee + toe, 0, 0)


func _idle(t: float) -> Dictionary:
	var b := sin(t * TAU)
	var p := {"place": Vector3(0, -0.03 + b * 0.008, 0), "spine": Vector3(0.02 + b * 0.015, 0, 0), "head": Vector3(-0.03 * sin(t * TAU - 0.7), 0.16 * sin(t * TAU), 0.03 * b),
		"sprout": Vector3(0.05 * sin(t * TAU - 1.2), 0, 0.09 * sin(t * TAU - 1.0)), "tip": Vector3(0, 0, 0.14 * sin(t * TAU - 1.8))}
	for side: String in ["_l", "_r"]:
		var x := 1.0 if side == "_l" else -1.0
		p["arm" + side] = Vector3(-0.06 - 0.03 * b, 0, x * (0.16 + b * 0.02))
		p["fore" + side] = Vector3(-0.35 - 0.04 * b, 0, 0)
		_leg(p, side, Vector2(0.03 * x, 0.08), 0.0)
	return p


func _run(t: float) -> Dictionary:
	var up := absf(sin((t - 0.1) * TAU))                      # high between the steps, low just after a foot came down
	var p := {"place": Vector3(0, -0.085 + up * 0.075, 0), "spine": Vector3(0.26, 0.16 * cos(t * TAU), 0), "head": Vector3(-0.14 + 0.05 * up, -0.14 * cos(t * TAU), 0),
		"sprout": Vector3(-0.45 + 0.22 * sin(t * 2.0 * TAU - 1.4), 0, 0), "tip": Vector3(-0.3 + 0.3 * sin(t * 2.0 * TAU - 2.3), 0, 0)}
	for side: String in ["_l", "_r"]:
		var a := fposmod(t + (0.0 if side == "_l" else 0.5), 1.0)
		if a < 0.4:                                           # on the ground: straight back, the same way in every frame
			var s := a / 0.4
			_leg(p, side, Vector2(lerpf(0.22, -0.26, s), 0.08 + 0.05 * smoothstep(0.7, 1.0, s)), 0.5 * smoothstep(0.65, 1.0, s) - 0.2 * (1.0 - smoothstep(0.0, 0.2, s)))
		else:
			var s := (a - 0.4) / 0.6
			_leg(p, side, Vector2(lerpf(-0.26, 0.22, smoothstep(0.05, 0.95, s)), 0.08 + 0.05 * (1.0 - s) + 0.26 * sin(pow(s, 0.7) * PI)), lerpf(0.9, -0.2, smoothstep(0.1, 0.9, s)))
		var swing := cos(a * TAU)                             # the arm goes against its leg
		p["arm" + side] = Vector3(0.75 * swing + 0.1, 0, 0.14 if side == "_l" else -0.14)
		p["fore" + side] = Vector3(-1.45 + 0.3 * swing, 0, 0)
	return p


func _roll(t: float) -> Dictionary:                           # forward over the shoulder: crouch, ball, out of it
	var ball := smoothstep(0.0, 0.22, t) * smoothstep(1.0, 0.76, t)
	var turn := TAU * smoothstep(0.08, 0.86, t)
	# he turns around the middle of the ball, 0.24 m above and 0.2 m before his hips: around the hips his head goes through the floor
	var round_way := Vector3(0, 0.42 - 0.6 - 0.13 * smoothstep(PI * 0.9, PI * 1.3, turn), 0.12) - Vector3(0, 0.24, 0.2).rotated(Vector3.RIGHT, turn)
	var p := {"place": Vector3(0, -0.04, 0).lerp(round_way, ball), "hips": Vector3(turn, 0, 0), "spine": Vector3(1.05 * ball, 0, 0), "head": Vector3(0.85 * ball, 0, 0),
		"sprout": Vector3(-1.2 * ball, 0, 0), "tip": Vector3(-0.9 * ball, 0, 0)}
	for side: String in ["_l", "_r"]:
		_leg(p, side, Vector2(p.place.z * ball, 0.08).lerp(Vector2(0.24, 0.45) + Vector2(p.place.z, p.place.y), ball), 0.3 * ball)
		p["arm" + side] = Vector3(-1.1 * ball, 0, 0.12 if side == "_l" else -0.12)
		p["fore" + side] = Vector3(-0.35 - 1.2 * ball, 0, 0)
	return p
