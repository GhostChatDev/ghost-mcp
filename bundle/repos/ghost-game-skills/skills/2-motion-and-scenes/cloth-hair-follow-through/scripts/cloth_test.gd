extends SceneTree
## Proves cloth_chain.gd. Both scripts lie in one folder with an (empty is enough) project.godot:
##   godot --headless --path FOLDER -s cloth_test.gd                                             says PASS or FAIL
##   xvfb-run -a godot --rendering-driver opengl3 --path FOLDER -s cloth_test.gd -- shot.png     the same, and a picture: standing, running, falling

const Chain = preload("cloth_chain.gd")
const TALL := 64.0
var bad: Array[String] = []


func _initialize() -> void:
	_run()


func says(ok: bool, words: String) -> void:
	print(("ok   " if ok else "bad  ") + words)
	if not ok:
		bad.append(words)


## Where the hero is after t seconds: stands, runs 4.2 body heights a second, jumps, lands, stands.
func hero(t: float) -> Vector2:
	var x := clampf(t - 0.5, 0.0, 2.0) * 4.2 * TALL
	var j := (t - 1.7) / 0.6
	return Vector2(x, -1.3 * TALL * 4.0 * j * (1.0 - j) if j > 0.0 and j < 1.0 else 0.0)


func body(at: Vector2) -> Array:
	return [[at + Vector2(0, -56), at + Vector2(0, -56), 5.6], [at + Vector2(0, -46), at + Vector2(0, -33), 4.4]]


func root_of(kind: String, at: Vector2) -> Vector2:
	return at + {"ponytail": Vector2(-6.3, -57), "scarf": Vector2(-4.6, -48), "coat": Vector2(-1, -34), "tail": Vector2(-4.6, -33)}[kind]


## Plays 5 seconds at so many pictures a second. Gives the points at every 1/15 s, and measures length and body on the way.
func film(kind: String, fps: int, seen: Dictionary = {}) -> Array:
	var c := Chain.new()
	c.kind = kind
	c.tall = TALL
	var out := []
	for i in range(-fps, fps * 5):
		var at := hero(maxf(i, 0) / fps)
		c.advance(1.0 / fps, root_of(kind, at), 0.0, body(at) if kind != "coat" else [])
		for n in range(1, c.p.size()):
			seen.length = maxf(seen.get("length", 0.0), absf(c.p[n].distance_to(c.p[n - 1]) / c._link - 1.0))
			if kind != "coat":
				seen.deep = maxf(seen.get("deep", 0.0), c.p[n].distance_to(Chain.push_out(c.p[n], body(at))) / TALL)
		if i >= 0 and i % (fps / 15) == 0:
			out.append(c.p.duplicate())
	c.free()
	return out


func _run() -> void:
	await process_frame
	for kind: String in Chain.KINDS:
		var seen := {}
		var all := film(kind, 60, seen)
		says(seen.length < 0.001, "%s: links keep their length (%.4f)" % [kind, seen.length])
		says(seen.get("deep", 0.0) < 0.006, "%s: outside head and chest (%.4f body heights)" % [kind, seen.get("deep", 0.0)])
		var late := 0.0
		for n in all[-1].size():
			late = maxf(late, all[-1][n].distance_to(all[-8][n]) / TALL)
		says(late < 0.004, "%s: at rest after 2.5 s (%.4f)" % [kind, late])
		for fps: int in [30, 120]:
			var other := film(kind, fps)
			var sum := 0.0
			var count := 0
			for i in all.size():
				for n in all[i].size():
					sum += all[i][n].distance_to(other[i][n]) / TALL
					count += 1
			says(sum / count < 0.015, "%s: %d and 60 pictures a second, mean %.3f body heights apart" % [kind, fps, sum / count])
	var c := Chain.new()
	c.kind = "scarf"
	c.advance(0.016, Vector2.ZERO)
	c.advance(3.0, Vector2(10, 0))
	c.advance(0.016, Vector2(5000, 0))
	says(c.p[-1].distance_to(Vector2(5000, 0)) < TALL and c.p[-1].is_finite(), "a hang of 3 s and a jump through the level break nothing")
	c.free()
	var man := Node2D.new()                                # as in a game: a child of the hero, who then turns round
	man.position = Vector2(300, 200)
	root.add_child(man)
	var hair := Chain.new()
	hair.kind = "tail"
	hair.at = root_of("tail", Vector2.ZERO)
	hair.wearer = man
	hair.body = body(Vector2.ZERO)
	man.add_child(hair)
	for i in 40:
		await process_frame
	var left := hair.p[-1].x
	hair.side = -1
	for i in 40:
		hair._process(1.0 / 60.0)
	says(left < 290.0 and hair.p[-1].x > 310.0, "in a scene: it hangs behind him, and changes the side when he turns")
	man.free()
	var args := OS.get_cmdline_user_args()
	if args.size() == 1 and DisplayServer.get_name() != "headless":
		await _shot(args[0])
	print("PASS" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)


func _shot(path: String) -> void:
	RenderingServer.set_default_clear_color(Color("2f3a52"))
	var times := [0.4, 1.6, 1.95, 2.25, 2.6]
	for i in times.size():
		for right in 2:
			var place := Node2D.new()
			place.scale = Vector2(2, 2)
			place.position = Vector2(110 + i * 200, 190 + right * 200)
			root.add_child(place)
			var at := hero(times[i])
			for kind: String in (["ponytail", "scarf"] if right == 0 else ["tail", "coat"]):
				var c := Chain.new()
				c.kind = kind
				place.add_child(c)
				c.set_process(false)
				for f in int(times[i] * 60) + 60:
					var now := hero(maxf(f - 60, 0) / 60.0)
					c.advance(1.0 / 60.0, root_of(kind, now), 0.0, body(now))
				for n in c.p.size():                       # moved to the place in the picture, twice as big
					c.p[n] = place.transform * (c.p[n] - at)
				c.tall = TALL * 2.0
				c.queue_redraw()
			for part: Array in [[Vector2(0, -33), Vector2(0, -6), 4.0, "4f7fa3"], [Vector2(0, -46), Vector2(0, -33), 4.4, "8f9bb5"], [Vector2(0, -56), Vector2(0, -56), 5.6, "f2bd93"]]:
				var l := Line2D.new()
				l.points = PackedVector2Array([part[0], part[1] + Vector2(0, 0.01)])
				l.width = part[2] * 2.0
				l.begin_cap_mode = Line2D.LINE_CAP_ROUND
				l.end_cap_mode = Line2D.LINE_CAP_ROUND
				l.default_color = Color(part[3])
				l.show_behind_parent = right == 1
				place.add_child(l)
				if right == 1:
					place.move_child(l, 0)
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
