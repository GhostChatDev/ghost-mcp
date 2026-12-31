extends SceneTree
## The same six as real 3D meshes, built by code from a 3D weapon path. Godot 4, needs a display:
##   godot --path . -s scripts/picture3d.gd -- OUT_FOLDER
## NOT PROVEN IN A FINISHED GAME: the source game is 2D. This is a start to judge in your own camera.
const W := 300
const MAX_SAME := 0.45
const HUB := Vector3(-0.35, 0.95, 0.0)

var rows: Array
var vp: SubViewport
var holder: Node3D
var hero: Node3D
var bad: Array = []


func _init() -> void:
	_run.call_deferred()


## Where the point of the weapon is: an arc round the shoulder, leaning 0.5 rad toward the camera.
static func tip(v: float, r := 1.0) -> Vector3:
	var a := deg_to_rad(lerpf(150.0, -20.0, v))
	return HUB + Vector3(cos(a), sin(a), 0.0) * 1.15 * r + Vector3(0, 0, sin(v * PI) * 0.35 * r)


static func radial(v: float) -> Vector3:
	return (tip(v) - HUB).normalized()


func _mat(lit: bool) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if not lit:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m


## triangles: [a, b, c, colour] ... ; flat = one normal per face (stone and ice), else smooth.
func _mesh(tris: Array, lit: bool, flat := true) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1 if flat else 0)
	for t in tris:
		for i in 3:
			st.set_color(t[3])
			st.add_vertex(t[i])
	st.generate_normals()
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.material_override = _mat(lit)
	holder.add_child(node)
	return node


static func quad(out: Array, a: Vector3, b: Vector3, c: Vector3, d: Vector3, col: Color) -> void:
	out.append([a, b, c, col])
	out.append([a, c, d, col])


## A strip along the path between radius r0(v) and r1(v).
static func ribbon(out: Array, v0: float, v1: float, r0: Callable, r1: Callable, col: Color, z := 0.0) -> void:
	for i in 32:
		var a := lerpf(v0, v1, i / 32.0)
		var b := lerpf(v0, v1, (i + 1) / 32.0)
		var off := Vector3(0, 0, z)
		quad(out, tip(a, r0.call(a)) + off, tip(b, r0.call(b)) + off, tip(b, r1.call(b)) + off, tip(a, r1.call(a)) + off, col)


## A two-ended crystal: n sides, long along "axis".
static func crystal(out: Array, at: Vector3, axis: Vector3, long: float, wide: float, n: int, a: Color, b: Color) -> void:
	var side := axis.cross(Vector3(0, 0, 1)).normalized()
	var other := axis.cross(side).normalized()
	for i in n:
		var p := at + (side * cos(TAU * i / n) + other * sin(TAU * i / n)) * wide
		var q := at + (side * cos(TAU * (i + 1) / n) + other * sin(TAU * (i + 1) / n)) * wide
		out.append([p, q, at + axis * long * 0.6, a if i % 2 == 0 else b])
		out.append([q, p, at - axis * long * 0.4, b])


static func stone(out: Array, at: Vector3, r: float, seed_: int, cols: Array) -> void:
	var g := 1.618
	var base := [Vector3(-1, g, 0), Vector3(1, g, 0), Vector3(-1, -g, 0), Vector3(1, -g, 0), Vector3(0, -1, g), Vector3(0, 1, g),
		Vector3(0, -1, -g), Vector3(0, 1, -g), Vector3(g, 0, -1), Vector3(g, 0, 1), Vector3(-g, 0, -1), Vector3(-g, 0, 1)]
	var faces := [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
		3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1]
	var pts := []
	for i in 12:
		pts.append(at + (base[i] as Vector3).normalized() * r * (0.7 + 0.6 * fposmod(sin(seed_ * 7.1 + i * 3.3) * 999.0, 1.0)))
	for i in 20:
		out.append([pts[faces[i * 3]], pts[faces[i * 3 + 1]], pts[faces[i * 3 + 2]], cols[1] if i % 3 else cols[2]])


## A tube along points, radius(u) from 0..1: smooth, for water and for wire outlines.
static func tube(out: Array, pts: Array, radius: Callable, col: Color, sides := 10) -> void:
	var rings := []
	for i in pts.size():
		var d: Vector3 = (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var s := d.cross(Vector3(0, 0, 1)).normalized()
		var o := d.cross(s).normalized()
		var r: float = radius.call(float(i) / (pts.size() - 1))
		var ring := []
		for k in sides:
			ring.append(pts[i] + (s * cos(TAU * k / sides) + o * sin(TAU * k / sides) * 0.45) * r)
		rings.append(ring)
	for i in pts.size() - 1:
		for k in sides:
			quad(out, rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k], col)


static func flame(out: Array, foot: Vector3, h: float, w: float, tones: Array) -> void:
	var shape := [Vector2(0, 0.08), Vector2(0.5, -0.14), Vector2(0.36, -0.46), Vector2(0.56, -0.66), Vector2(0.2, -0.60),
		Vector2(0.06, -1.0), Vector2(-0.16, -0.62), Vector2(-0.44, -0.70), Vector2(-0.36, -0.36), Vector2(-0.5, -0.12)]
	for layer in [[1.0, 0], [0.66, 1], [0.36, 2]]:
		var mid := foot + Vector3(0, h * 0.24 * layer[0], 0.01 * layer[1])
		for i in shape.size():
			var a: Vector2 = shape[i]
			var b: Vector2 = shape[(i + 1) % shape.size()]
			out.append([mid, foot + Vector3(a.x * w, -a.y * h, 0.01 * layer[1]) * Vector3(layer[0], layer[0], 1), foot + Vector3(b.x * w, -b.y * h, 0.01 * layer[1]) * Vector3(layer[0], layer[0], 1), tones[layer[1]]])


static func star(out: Array, at: Vector3, r: float, col: Color) -> void:
	for i in 8:
		var a := Vector2.from_angle(i * PI / 4) * r * (1.0 if i % 2 == 0 else 0.22)
		var b := Vector2.from_angle((i + 1) * PI / 4) * r * (0.22 if i % 2 == 0 else 1.0)
		out.append([at, at + Vector3(a.x, a.y, 0), at + Vector3(b.x, b.y, 0), col])


func _build(row: Dictionary) -> int:
	var c := []
	for h in row.bright:
		c.append(Color(h))
	var t := []          # solid, lit
	var u := []          # flat colour, not lit
	var smooth := []     # water only
	var grip := HUB + (tip(1.0) - HUB) * 0.3
	var end: Vector3 = tip(1.0)
	var along := (end - grip).normalized()
	var across := along.cross(Vector3(0, 0, 1)).normalized()
	match row.name:
		"ice":
			for i in 7:
				var v := 0.1 + 0.14 * i
				crystal(t, tip(v, 1.0), radial(v), 0.2 + 0.36 * v, 0.04 + 0.06 * v, 5, c[2], c[1])
			ribbon(u, 0.0, 1.0, func(_v): return 1.07, func(_v): return 1.05, c[0])
			crystal(t, grip.lerp(end, 0.4), along, grip.distance_to(end), 0.085, 6, c[2], c[1])
			for i in 3:
				crystal(t, grip, (across.rotated(Vector3(0, 0, 1), i * 2.1)), 0.22, 0.06, 5, c[3], c[1])
		"water":
			var pts := []
			for i in 33:
				pts.append(tip(i / 32.0, 0.92))
			tube(smooth, pts, func(v): return 0.19 * pow(sin(PI * clampf(v * 0.72, 0.0, 1.0)), 0.8), c[1])
			ribbon(u, 0.02, 1.0, func(_v): return 1.09, func(_v): return 1.05, c[3], 0.02)
			for i in 14:
				var v := 0.4 + 0.6 * fposmod(i * 0.618, 1.0)
				tube(smooth, [tip(v, 1.14 + 0.02 * (i % 5)), tip(v + 0.02, 1.18 + 0.02 * (i % 5)), tip(v + 0.05, 1.20 + 0.02 * (i % 5))], func(x): return 0.05 * sin(PI * (0.25 + 0.75 * x)), c[2])
			tube(smooth, [grip, grip.lerp(end, 0.33) + across * 0.07, grip.lerp(end, 0.66) - across * 0.04, end], func(x): return 0.10 * (1.0 - x) + 0.008, c[2])
			tube(smooth, [grip - along * 0.12, grip, grip + along * 0.12], func(x): return 0.04 + 0.10 * sin(PI * x), c[1])
		"fire":
			ribbon(u, 0.0, 1.0, func(v): return 0.95, func(v): return 0.95 - 0.20 * v, c[1])
			for i in 8:
				var v := 0.08 + 0.125 * i
				flame(u, tip(v, 0.90), (0.30 + 0.36 * v) * (1.2 if i % 2 else 0.8), 0.16 + 0.1 * v, [c[0], c[1], c[2]])
			for i in 4:
				flame(u, grip.lerp(end, 0.15 + 0.24 * i) - Vector3(0, 0.05, 0), 0.30 - 0.04 * i, 0.20, [c[0], c[1], c[2]])
			tube(u, [grip, end], func(x): return 0.055 * (1.0 - x) + 0.005, c[2], 6)
		"earth":
			var v := 0.04
			var i := 0
			while v < 0.97:
				var r := lerpf(0.05, 0.16, v)
				stone(t, tip(v, 1.0 + (0.03 if i % 2 else -0.03)), r, i, c)
				v += r * 1.35 / 3.4
				i += 1
			tube(t, [grip, end], func(_x): return 0.04, c[0], 5)
			for k in 3:
				stone(t, grip.lerp(end, 0.45 + 0.27 * k), 0.09 + 0.025 * k, 40 + k, c)
			stone(t, grip, 0.17, 50, c)
		"wind":
			for band in [[1.05, 0.14, 1.0, 0.10], [0.78, 0.32, 0.96, 0.075], [0.52, 0.50, 0.92, 0.055]]:
				var mid: float = band[0]
				var half: float = band[3]
				var v0: float = band[1]
				var v1: float = band[2]
				ribbon(u, v0, v1, func(v): return mid + half * 0.5 * sin(PI * (v - v0) / (v1 - v0)), func(v): return mid - half * 0.5 * sin(PI * (v - v0) / (v1 - v0)), c[2])
			for side in [1.0, -0.6]:
				tube(u, [grip, grip.lerp(end, 0.4) + across * 0.16 * side, end], func(_x): return 0.016, c[1], 6)
			for k in 3:
				var at := grip.lerp(end, 0.25 + 0.2 * k)
				tube(u, [at + across * 0.09 - along * 0.07, at + along * 0.06, at - across * 0.07 - along * 0.07], func(_x): return 0.013, c[3], 6)
		"light":
			ribbon(u, 0.0, 1.0, func(_v): return 1.04, func(v): return 1.04 - 0.13 * smoothstep(0.0, 0.8, v), c[1])
			ribbon(u, 0.0, 1.0, func(_v): return 1.04, func(v): return 1.04 - 0.05 * smoothstep(0.0, 0.8, v), c[3], 0.01)
			for i in 5:
				star(u, tip([0.08, 0.30, 0.52, 0.74, 0.95][i], [1.0, 0.68, 1.30, 0.66, 1.28][i]), [0.18, 0.13, 0.22, 0.12, 0.20][i], c[1 + i % 2])
			tube(u, [grip, end + along * 0.1], func(x): return 0.04 * (1.0 - x * x) + 0.004, c[3], 8)
			tube(u, [grip.lerp(end, 0.12) + across * 0.16, grip.lerp(end, 0.12) - across * 0.16], func(_x): return 0.028, c[1], 8)
			star(u, grip, 0.2, c[2])
	var count := 0
	for part in [[t, true, true], [u, false, true], [smooth, true, false]]:
		if not (part[0] as Array).is_empty():
			_mesh(part[0], part[1], part[2])
			count += part[0].size()
	return count


func _figure() -> void:
	hero = Node3D.new()
	vp.add_child(hero)
	for part in [[CapsuleMesh.new(), Vector3(-0.42, 0.62, -0.05), Vector3(0.34, 0.42, 0.34), Color("#7a3f5c")],
			[SphereMesh.new(), Vector3(-0.38, 1.25, -0.05), Vector3(0.34, 0.34, 0.34), Color("#e8cfa8")],
			[CylinderMesh.new(), Vector3(-0.44, 1.5, -0.05), Vector3(0.3, 0.16, 0.3), Color("#2e5a66")]]:
		var node := MeshInstance3D.new()
		node.mesh = part[0]
		if part[0] is CylinderMesh:
			part[0].top_radius = 0.02
		node.position = part[1]
		node.scale = part[2]
		var m := StandardMaterial3D.new()
		m.albedo_color = part[3]
		node.material_override = m
		hero.add_child(node)


func _shot() -> Image:
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	img.resize(W, W, Image.INTERPOLATE_BILINEAR)
	return img


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0] if args.size() > 0 else "user://picture"
	DirAccess.make_dir_recursive_absolute(out)
	rows = JSON.parse_string(FileAccess.get_file_as_string("res://elements.json"))
	vp = SubViewport.new()
	vp.size = Vector2i(W * 2, W * 2)
	vp.transparent_bg = true
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 3.3
	cam.position = Vector3(0, 1.1, 5)
	vp.add_child(cam)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, -35, 0)
	vp.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.55, 0.55, 0.62)
	vp.add_child(env)
	_figure()
	var sheet := Image.create(W * 6, W * 2, false, Image.FORMAT_RGBA8)
	var masks: Array = []
	for i in rows.size():
		holder = Node3D.new()
		vp.add_child(holder)
		var count := _build(rows[i])
		hero.visible = true
		var colour := await _shot()
		var back := Image.create(W, W, false, Image.FORMAT_RGBA8)
		back.fill(Color("#5d6478"))
		back.blend_rect(colour, Rect2i(0, 0, W, W), Vector2i.ZERO)
		sheet.blit_rect(back, Rect2i(0, 0, W, W), Vector2i(i * W, 0))
		hero.visible = false
		var alone := await _shot()
		var mask := PackedByteArray()
		var black := Image.create(W, W, false, Image.FORMAT_RGBA8)
		black.fill(Color.WHITE)
		var size := 0
		for y in W:
			for x in W:
				var on := alone.get_pixel(x, y).a > 0.5
				mask.append(1 if on else 0)
				if on:
					size += 1
					black.set_pixel(x, y, Color.BLACK)
		masks.append(mask)
		sheet.blit_rect(black, Rect2i(0, 0, W, W), Vector2i(i * W, W))
		print("%-6s %4d triangles, %5d pixels" % [rows[i].name, count, size])
		if count < 20 or size < 1500:
			bad.append("%s: too little to see (%d triangles, %d pixels)" % [rows[i].name, count, size])
		holder.free()
	var worst := 0.0
	var which := ""
	for a in 6:
		for b in range(a + 1, 6):
			var both := 0
			var one := 0
			for k in W * W:
				both += masks[a][k] & masks[b][k]
				one += masks[a][k] | masks[b][k]
			if float(both) / maxi(one, 1) > worst:
				worst = float(both) / maxi(one, 1)
				which = "%s and %s" % [rows[a].name, rows[b].name]
	print("3D black shapes most alike: %s %.2f (limit %.2f)" % [which, worst, MAX_SAME])
	if worst > MAX_SAME:
		bad.append("%s look alike %.2f" % [which, worst])
	sheet.save_png(out.path_join("three-d.png"))
	print("PASS" if bad.is_empty() else "FAIL:\n  " + "\n  ".join(bad))
	quit(0 if bad.is_empty() else 1)
