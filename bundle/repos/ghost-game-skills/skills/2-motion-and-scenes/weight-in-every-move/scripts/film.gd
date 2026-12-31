# Pictures: xvfb-run -a godot --path <skill> --rendering-driver opengl3 -s scripts/film.gd -- out.png
# Top: films of the light and the heavy blow, step numbers, the hit box in red where it is open, black shapes.
# Bottom: the same pose numbers on the 3D figure: front, side, back and the contact step, one scale, one baseline.
extends SceneTree

const Motion = preload("motion.gd")
const Figure2D = preload("figure2d.gd")
const Figure3D = preload("figure3d.gd")
const W := 1200
var out := "example.png"

func label(parent: Node, text: String, pos: Vector2, c := Color("1c1a22")) -> void:
	var l := Label.new()
	l.text = text
	l.position = pos
	l.add_theme_color_override("font_color", c)
	l.add_theme_font_size_override("font_size", 15)
	parent.add_child(l)

func bar(parent: Node, r: Rect2, c: Color) -> void:
	var b := ColorRect.new()
	b.position = r.position
	b.size = r.size
	b.color = c
	parent.add_child(b)

func frames_of(name: String, show: Array) -> Array:
	var m = Motion.new()
	m.press(name)
	var got := {}
	for i in 60:
		var f: Dictionary = m.step()
		if f.move != name:
			continue
		if not got.has(f.s):
			got[f.s] = f
			if f.s == m.contact_step() and m.touches(f):
				m.hit_landed()
	return show.map(func(s): return got[s])

func _init() -> void:
	if OS.get_cmdline_user_args().size() > 0:
		out = OS.get_cmdline_user_args()[0]
	DisplayServer.window_set_size(Vector2i(W, 800))
	root.size = Vector2i(W, 800)
	var page := Node2D.new()
	root.add_child(page)
	bar(page, Rect2(0, 0, W, 800), Color("cfd8d2"))
	var rows := [["light 4 / 2 / 5", "light", [0, 2, 3, 4, 5, 6, 8, 10]], ["heavy 10 / 3 / 18", "heavy", [1, 6, 8, 9, 10, 13, 21, 30]]]
	for r in 2:
		var base := 172.0 + r * 190
		bar(page, Rect2(0, base + 4, W, 2), Color("5d6b63"))
		label(page, rows[r][0], Vector2(8, 6 + r * 190))
		var list := frames_of(rows[r][1], rows[r][2])
		for i in list.size():
			var f: Dictionary = list[i]
			var fig = Figure2D.new()
			fig.frame = f
			fig.px = 105.0
			fig.position = Vector2(62 + i * 145, base)
			var m = Motion.new()
			m.move = rows[r][1]
			var c := int(m.info().startup)
			if f.s >= c and f.s < c + int(m.info().active):
				var b: Array = m.data.moves[rows[r][1]].box
				fig.show_box = Rect2(b[0], b[1], b[2], b[3])
			page.add_child(fig)
			var note: String = "  smear" if f.smear else ("  pop" if f.pop else "")
			label(page, "step %d%s" % [f.s, note], Vector2(30 + i * 145, base + 8))
	# black shapes of the heavy key poses
	label(page, "shapes", Vector2(8, 392))
	var keys := frames_of("heavy", [0, 6, 10, 15])
	for i in keys.size():
		var fig = Figure2D.new()
		fig.frame = keys[i]
		fig.px = 80.0
		fig.flat = true
		fig.position = Vector2(150 + i * 170, 492)
		page.add_child(fig)
	# 3D: front, side, back of the idle pose and the side of the contact step
	var idle = Motion.new()
	var f0: Dictionary = idle.step()
	var hit: Dictionary = frames_of("heavy", [10])[0]
	var views := [["front", f0, -90.0], ["side", f0, 0.0], ["back", f0, 90.0], ["heavy, contact", hit, 0.0], ["same, turned", hit, -35.0]]
	bar(page, Rect2(0, 510, W, 290), Color("e7e2d3"))
	for i in views.size():
		var box := SubViewport.new()
		box.size = Vector2i(240, 260)
		box.own_world_3d = true
		box.transparent_bg = true
		box.msaa_3d = Viewport.MSAA_4X
		box.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(box)
		var turn := Node3D.new()
		box.add_child(turn)
		turn.rotation_degrees.y = views[i][2]
		var fig = Figure3D.new()
		turn.add_child(fig)
		fig.show_frame(views[i][1])
		var cam := Camera3D.new()
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = 1.5
		cam.position = Vector3(0.1 if i < 3 else 0.32, 0.6, 3)   # same size, same height
		box.add_child(cam)
		var pic := TextureRect.new()
		pic.texture = box.get_texture()
		pic.position = Vector2(i * 240, 525)
		page.add_child(pic)
		label(page, views[i][0], Vector2(i * 240 + 90, 516))
	var ground := 525 + 130 + 0.6 * 260 / 1.5 + 6   # world y 0 in every view
	bar(page, Rect2(0, ground, W, 2), Color("8a8574"))
	for i in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(out)
	print("wrote ", out, " ", img.get_size())
	quit()
