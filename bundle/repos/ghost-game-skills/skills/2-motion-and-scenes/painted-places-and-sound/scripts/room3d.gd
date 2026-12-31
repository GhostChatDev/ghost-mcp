extends Node3D
# The same hour table driving a 3D scene: sun, sky, shade, fog and lamp. Not proven in a finished game.
# 1 unit = 1 body height. Call set_hour(hour, weather) after adding it.

var R
var rows: Array
var env: Environment
var sun: DirectionalLight3D
var lamp: OmniLight3D
var sky_mat: ProceduralSkyMaterial
var figure: Node3D
var glass: StandardMaterial3D
var line: StandardMaterial3D
var rims: Array[StandardMaterial3D] = []
var row: Dictionary

func _ready() -> void:
	var here: String = get_script().resource_path.get_base_dir()
	R = load(here.path_join("rules.gd"))
	rows = R.table(here)
	sky_mat = ProceduralSkyMaterial.new()
	sky_mat.sun_angle_max = 8.0
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH      # fog starts behind the fight, so the figure keeps its contrast
	env.fog_depth_begin = 8.0
	env.fog_depth_end = 40.0
	env.fog_sky_affect = 0.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 1.45, 6.2)
	cam.rotation_degrees.x = -4
	cam.fov = 40
	add_child(cam)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	add_child(sun)
	lamp = OmniLight3D.new()
	lamp.position = Vector3(1.9, 1.55, -0.6)
	lamp.omni_range = 4.0
	lamp.light_color = Color(1.0, 0.69, 0.43)
	add_child(lamp)
	_box(Vector3(90, 1, 46), Vector3(0, -0.5, -19), Color("76914e"))
	_box(Vector3(1.4, 0.1, 0.8), Vector3(1.0, 1.0, -1.6), Color("9a7048"))
	for x in [0.4, 1.6]:
		_box(Vector3(0.08, 1.0, 0.08), Vector3(x, 0.5, -1.6), Color("6b4c34"))
	_box(Vector3(0.08, 1.5, 0.08), Vector3(1.9, 0.75, -0.9), Color("5b4636"))
	_box(Vector3(0.45, 0.4, 0.45), Vector3(-2.1, 0.2, -0.6), Color("a0784c"))
	# Far layers are plain shapes, then fog does the distance.
	for h in [[-7.0, -20.0, 7.0, 3.0], [3.0, -24.0, 9.0, 4.2], [11.0, -18.0, 6.0, 2.6]]:
		_ball(h[2] * 0.5, h[3], Vector3(h[0], 0, h[1]), Color("6f8a78"))
	for i in 14:
		var x := -9.0 + i * 1.4 + 0.5 * sin(i * 2.3)
		var z := -7.0 - 2.0 * absf(sin(i * 1.7))
		_box(Vector3(0.14, 0.9, 0.14), Vector3(x, 0.45, z), Color("54463a"))
		_ball(0.55, 1.5, Vector3(x, 1.35, z), Color("4f6e52"))
	glass = StandardMaterial3D.new()
	glass.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var bulb := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 0.09; s.height = 0.18
	s.material = glass
	bulb.mesh = s
	bulb.position = lamp.position
	add_child(bulb)
	_figure()

func _mat(colour: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = colour
	m.roughness = 0.95
	m.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	return m

func _put(mesh: Mesh, at: Vector3, parent: Node3D = self) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = at
	parent.add_child(mi)
	return mi

func _box(size: Vector3, at: Vector3, colour: Color) -> void:
	var b := BoxMesh.new()
	b.size = size
	b.material = _mat(colour)
	_put(b, at)

func _ball(radius: float, tall: float, at: Vector3, colour: Color) -> void:
	var s := SphereMesh.new()
	s.radius = radius; s.height = tall
	s.material = _mat(colour)
	_put(s, at)

# Figure: toon paint, rim from the hour, and a near-black hull pushed out along the normals.
func _figure() -> void:
	figure = Node3D.new()
	figure.position = Vector3(-0.5, 0, 0)
	add_child(figure)
	line = StandardMaterial3D.new()
	line.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	line.albedo_color = Color(0.045, 0.045, 0.07)
	line.cull_mode = BaseMaterial3D.CULL_FRONT
	line.grow = true
	line.grow_amount = 0.014
	for part in [["capsule", 0.085, 0.45, Vector3(-0.09, 0.22, 0), "34415e"], ["capsule", 0.085, 0.45, Vector3(0.09, 0.22, 0), "2c3652"],
			["capsule", 0.19, 0.52, Vector3(0, 0.6, 0), "d98a2b"], ["ball", 0.15, 0.30, Vector3(0, 0.99, 0), "e8b48a"],
			["ball", 0.155, 0.19, Vector3(-0.02, 1.08, -0.02), "3a2a30"], ["capsule", 0.07, 0.34, Vector3(0, 0.83, 0.06), "b8303c"]]:
		var mesh: PrimitiveMesh
		if part[0] == "capsule":
			mesh = CapsuleMesh.new()
		else:
			mesh = SphereMesh.new()
		mesh.radius = part[1]; mesh.height = part[2]
		var m := _mat(Color(part[4]))
		m.rim_enabled = true
		m.rim = 0.7
		m.rim_tint = 0.3
		m.next_pass = line
		rims.append(m)
		mesh.material = m
		var mi := _put(mesh, part[3], figure)
		if part[3].y > 0.8 and part[1] == 0.07:
			mi.rotation_degrees.z = 90

func set_hour(hour: float, weather := "clear") -> void:
	row = R.weathered(R.hour_row(rows, hour), weather)
	var night: float = clampf(row.lamps, 0.0, 1.0)
	sky_mat.sky_top_color = row.sky
	sky_mat.sky_horizon_color = row.low.lerp(row.haze, row.closed)
	sky_mat.ground_horizon_color = row.low
	sky_mat.ground_bottom_color = row.shade
	sky_mat.sky_curve = 0.12
	sky_mat.energy_multiplier = 1.0
	# The one sun or moon: elevation from the table, from the front left so shade stays on one side.
	sun.light_color = row.key
	sun.light_energy = row.key_power * (1.0 - 0.5 * row.closed)
	sun.rotation_degrees = Vector3(-(10.0 + 55.0 * row.sun_height), -38.0, 0)
	env.ambient_light_color = row.shade
	env.ambient_light_energy = row.shade_power * 0.75
	env.fog_light_color = row.haze.darkened(0.45 * night)
	env.fog_density = clampf(0.55 + row.haze_more * 1.5, 0.0, 1.0)
	env.fog_depth_begin = 8.0 - 3.0 * clampf(row.haze_more * 2.5, 0.0, 1.0)
	lamp.light_energy = 2.2 * row.lamps
	glass.albedo_color = Color("61546f").lerp(Color("ffd583"), night)
	# Figures carry their own light at night: a little of their colour glows.
	for m in rims:
		m.emission_enabled = true
		m.emission = m.albedo_color * row.rim
		m.emission_energy_multiplier = 0.45 * night
