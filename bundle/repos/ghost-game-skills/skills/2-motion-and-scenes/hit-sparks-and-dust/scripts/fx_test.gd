extends SceneTree
## Tests fx_player.gd with the sheet of sparks.py. Both scripts, fx.png and fx.json lie in one folder with an (empty is enough) project.godot:
##   godot --headless --path FOLDER -s fx_test.gd                                             says PASS or FAIL
##   xvfb-run -a godot --rendering-driver opengl3 --path FOLDER -s fx_test.gd -- shot.png     the same, and a picture of five kinds in motion

const Fx = preload("fx_player.gd")
var bad: Array[String] = []


func _initialize() -> void:
	_run()


func says(ok: bool, words: String) -> void:
	print(("ok   " if ok else "bad  ") + words)
	if not ok:
		bad.append(words)


func steps(n: int) -> void:
	for i in n:
		await physics_frame


func _run() -> void:
	var fx := Fx.new()
	fx.setup(ImageTexture.create_from_image(Image.load_from_file("res://fx.png")), "res://fx.json")
	root.add_child(fx)
	await steps(2)
	says(fx.play("spark_heavy", Vector2(100, 100)) == "spark_heavy", "the first hit is shown in full")
	says(fx.pictures() == 1 and fx.loose_count() == 14, "one picture and 14 loose sparks")
	says(fx.play("dust_land", Vector2(100, 100)) == "dust_land", "its dust too")
	fx.play("spark_heavy", Vector2(200, 100))
	says(fx.play("dust_land", Vector2(200, 100)) == "", "no dust for the second hit")
	fx.play("spark_heavy", Vector2(300, 100))
	says(fx.play("spark_heavy", Vector2(400, 100)) == "spark_light", "the fourth hit at once is only a small spark")
	for i in 40:
		fx.play("spark_heavy", Vector2(i * 10, 100))
	says(fx.loose_count() <= Fx.MOST_PARTICLES, "never more than %d loose particles (%d)" % [Fx.MOST_PARTICLES, fx.loose_count()])
	await steps(60)
	says(fx.pictures() == 0 and fx.loose_count() == 0 and fx.get_child_count() == 0, "after one second nothing is left")
	fx.calm = true
	fx.play("spark_heavy", Vector2(100, 100))
	says(fx.loose_count() == 0, "calm: no loose particles")
	fx.calm = false
	await steps(60)
	var args := OS.get_cmdline_user_args()
	if args.size() == 1 and DisplayServer.get_name() != "headless":
		await _shot(fx, args[0])
	print("PASS" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)


func _shot(fx: Node2D, path: String) -> void:
	RenderingServer.set_default_clear_color(Color("2b3550"))
	var kinds := ["spark_light", "spark_mid", "spark_heavy", "guard", "hurt", "dust_land"]
	var all := Image.create_empty(1000, 440, false, Image.FORMAT_RGBA8)
	for turn in 2:
		for i in kinds.size():
			await steps(12)                                # far enough apart that less() leaves them whole
		for i in kinds.size():
			fx._starts.clear()
			fx.play(kinds[i], Vector2(90 + i * 160, 110), Vector2.RIGHT)
		await steps(3 if turn == 0 else 7)
		await RenderingServer.frame_post_draw
		var im := root.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		all.blit_rect(im, Rect2i(0, 0, 1000, 220), Vector2i(0, turn * 220))
	all.save_png(path)
