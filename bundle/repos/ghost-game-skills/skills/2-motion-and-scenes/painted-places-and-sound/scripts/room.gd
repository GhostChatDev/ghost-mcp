extends SceneTree
# The painted room. Run with a screen (no screen: xvfb-run -a), Compatibility renderer:
#   godot --rendering-driver opengl3 -s room.gd -- check         measures every hour, ends in PASS or FAIL
#   godot --rendering-driver opengl3 -s room.gd -- shots OUT     OUT/example.png: morning, evening, night in 2D and 3D
#   godot --rendering-driver opengl3 -s room.gd -- play          left/right walk, space jumps, up/down hour, W weather

const HOURS := {"morning": 7.2, "evening": 19.4, "night": 23.0}
var here: String

func _initialize() -> void:
	here = get_script().resource_path.get_base_dir()
	_run()

func _view(node: Node, three: bool) -> SubViewport:
	var v := SubViewport.new()
	v.size = Vector2i(960, 540)
	v.own_world_3d = three
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	v.msaa_3d = Viewport.MSAA_4X
	v.add_child(node)
	root.add_child(v)
	return v

func _grab(v: SubViewport) -> Image:
	for i in 2:
		await process_frame
		RenderingServer.force_draw(false)   # a hidden window may never draw by itself
	var img := v.get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	return img

func _lum(c: Color) -> float:
	return 0.299 * c.r + 0.587 * c.g + 0.114 * c.b

# Screenshot with and without the figure: what changes is the figure. Compare it with the ring around it.
func stand_out(with_it: Image, without: Image) -> Dictionary:
	var w := with_it.get_width()
	var h := with_it.get_height()
	var mask := PackedByteArray()
	mask.resize(w * h)
	var spots: Array[Vector2i] = []
	for y in h:
		for x in w:
			var a := with_it.get_pixel(x, y)
			var b := without.get_pixel(x, y)
			if absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b) > 0.012:
				mask[y * w + x] = 1
				spots.append(Vector2i(x, y))
	var inside := 0.0
	var rim := 0.0
	var rim_n := 0
	var ring := {}
	for p in spots:
		inside += _lum(with_it.get_pixelv(p))
		var edge := false
		for o in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			for far in range(1, 9):
				var q: Vector2i = p + o * far
				if q.x < 0 or q.y < 0 or q.x >= w or q.y >= h or mask[q.y * w + q.x] == 1:
					continue
				ring[q] = true
				edge = edge or far <= 2
		if edge:
			rim += absf(_lum(with_it.get_pixelv(p)) - _lum(without.get_pixelv(p)))
			rim_n += 1
	var around := 0.0
	for q in ring:
		around += _lum(without.get_pixelv(q))
	if spots.size() < 200 or ring.is_empty():
		return {"score": 0.0, "body": 0.0, "pixels": spots.size()}
	var body := absf(inside / spots.size() - around / ring.size())
	return {"score": maxf(body, 0.8 * rim / maxi(rim_n, 1)), "body": body, "pixels": spots.size()}

func _measure(v: SubViewport, show: Callable) -> Array:
	show.call(true)
	var a: Image = await _grab(v)
	show.call(false)
	var b: Image = await _grab(v)
	show.call(true)
	return [stand_out(a, b), a]

func _black_share(img: Image) -> float:
	var n := 0
	for y in range(0, img.get_height(), 4):
		for x in range(0, img.get_width(), 4):
			if _lum(img.get_pixel(x, y)) < 0.03:
				n += 1
	return n / (img.get_width() * img.get_height() / 16.0)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0] if args.size() else "check"
	if DisplayServer.get_name() == "headless":
		print("FAIL: this needs a picture. Run it without --headless (no screen: xvfb-run -a godot --rendering-driver opengl3 ...)")
		quit(1)
		return
	var flat = load(here.path_join("room_scene.gd")).new()
	var deep = load(here.path_join("room3d.gd")).new()
	if mode == "play":
		root.add_child(flat)
		await process_frame
		flat.set_hour(HOURS.evening)
		_play(flat)
		return
	var v2 := _view(flat, false)
	var v3 := _view(deep, true)
	await process_frame
	if mode == "shots":
		var out: String = args[1] if args.size() > 1 else "."
		DirAccess.make_dir_recursive_absolute(out)
		var sheet := Image.create(1200, 450, false, Image.FORMAT_RGB8)
		var i := 0
		for name in HOURS:
			flat.set_hour(HOURS[name])
			deep.set_hour(HOURS[name])
			for pair in [[v2, 0], [v3, 225]]:
				var img: Image = await _grab(pair[0])
				img.resize(400, 225, Image.INTERPOLATE_LANCZOS)
				sheet.blit_rect(img, Rect2i(0, 0, 400, 225), Vector2i(i * 400, pair[1]))
			i += 1
		sheet.save_png(out.path_join("example.png"))
		print("wrote ", out.path_join("example.png"))
		quit(0)
		return
	var bad := 0
	var checks := 0
	var faults: Array = flat.R.room_faults(flat.ROOM, flat.HERO)
	checks += 1
	if not faults.is_empty():
		bad += 1
		print("  room: ", faults)
	var cases := [[0.0, "clear"], [4.6, "clear"], [6.6, "clear"], [10.0, "clear"], [15.0, "clear"], [18.6, "clear"], [20.0, "clear"],
		[21.6, "clear"], [7.2, "fog"], [13.0, "snow"], [19.4, "rain"], [23.0, "storm"]]
	for c in cases:
		for dim in ["2D", "3D"]:
			var got: Array
			if dim == "2D":
				flat.set_hour(c[0], c[1])
				got = await _measure(v2, func(on): flat.figure.visible = on)
			else:
				deep.set_hour(c[0], c[1])
				got = await _measure(v3, func(on): deep.figure.visible = on)
			var s: Dictionary = got[0]
			var black := _black_share(got[1])
			var good: bool = s.score >= 0.13 and black < 0.35
			checks += 1
			bad += 0 if good else 1
			print("  %s %4.1f %-6s stands out %.3f (body alone %.3f)  near-black %2.0f%%%s" % [dim, c[0], c[1], s.score, s.body, black * 100, "" if good else "   <- too weak"])
	# The check must be able to fail: a figure that is nearly see-through has to come out as lost.
	flat.set_hour(10.0)
	flat.figure.material.set_shader_parameter("ghost", 0.07)
	var lost: Array = await _measure(v2, func(on): flat.figure.visible = on)
	checks += 1
	if lost[0].score >= 0.085:
		bad += 1
	print("  control, a figure at 7%% opacity: %.3f (must be under .085)" % lost[0].score)
	print("PASS: %d checks" % checks if bad == 0 else "FAIL: %d of %d checks" % [bad, checks])
	quit(0 if bad == 0 else 1)

# Walk, jump and fall with the same numbers the room was checked with.
func _play(flat) -> void:
	var hour: float = HOURS.evening
	var words: Array = flat.R.WEATHERS.keys()
	var word := 0
	var was := false
	var bh: float = flat.BH
	var up := 0.0
	var speed := 0.0
	var pull: float = flat.HERO.up_speed * flat.HERO.up_speed / (2.0 * flat.HERO.jump)   # bh per second per second
	while true:
		await process_frame
		var dt := root.get_process_delta_time()
		var turn := Input.get_axis("ui_down", "ui_up")
		var next := Input.is_physical_key_pressed(KEY_W)
		if next and not was:
			word = (word + 1) % words.size()
		if turn != 0 or (next and not was):
			hour = fposmod(hour + turn * dt * 2.0, 24.0)
			flat.set_hour(hour, words[word])
		was = next
		var x: float = clampf(flat.walker_x + Input.get_axis("ui_left", "ui_right") * flat.HERO.run * bh * dt, 20, 940)
		var floor_up := -1000.0                      # the highest thing under the feet, in bh
		for g in flat.ROOM.ground + flat.ROOM.ledges:
			if x >= g[0] * bh and x <= g[1] * bh and g[2] <= up / bh + 0.05:
				floor_up = maxf(floor_up, g[2])
		if Input.is_action_just_pressed("ui_accept") and absf(up - floor_up * bh) < 1.0:
			speed = flat.HERO.up_speed
		speed -= pull * (flat.HERO.fall_times if speed < 0 else 1.0) * dt
		up += speed * bh * dt
		if up <= floor_up * bh and speed <= 0:
			up = floor_up * bh
			speed = 0.0
		if up < -1.2 * bh:                           # in the water: back to the start
			x = flat.ROOM.start * bh
			up = 0.0
			speed = 0.0
		flat.walk(x, up)
		flat.tick(dt)
