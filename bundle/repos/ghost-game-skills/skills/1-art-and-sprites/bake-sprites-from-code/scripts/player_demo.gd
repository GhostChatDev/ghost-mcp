extends SceneTree
## Plays a packed sheet: godot -s player_demo.gd -- /path/hero.json          arrows walk, space = the one-shot blow
##   xvfb-run -a godot --rendering-driver opengl3 -s player_demo.gd -- /path/hero.json shot.png     one picture, then quit

const Player := preload("player.gd")
const Sits := preload("sits.gd")

var hero: Node2D


func _initialize() -> void:
	_go.call_deferred()


func _go() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(640, 360)
	var back := ColorRect.new()
	back.color = Color("#57508a")
	back.size = Vector2(640, 360)
	root.add_child(back)
	var floor_top := 300.0
	var ground := ColorRect.new()
	ground.color = Color("#4b4663")
	ground.position.y = floor_top
	ground.size = Vector2(640, 60)
	root.add_child(ground)
	hero = Player.new()
	hero.load_sheet(args[0])
	hero.position = Vector2(220, floor_top)
	root.add_child(hero)
	var others: Array = hero.data.clips.keys().filter(func(n): return n != "idle" and n != "walk")
	hero.finished.connect(func(_c): hero.play("idle"))
	print("on the floor: ", Sits.sits([[0, 640, floor_top, "stone"]], hero.position.x, floor_top), "  in the air: ",
		Sits.sits([[0, 640, floor_top, "stone"]], hero.position.x, floor_top - 80))
	if args.size() > 1:
		var one: String = others[0]
		hero.play(one)
		for i in int(hero.data.clips[one].hit[0]):
			hero.frame += 1
		hero.queue_redraw()
		for i in 3:
			await process_frame
		hero.play(one)
		hero.frame = int(hero.data.clips[one].hit[0])
		hero.queue_redraw()
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[1])
		print("saved ", args[1])
		quit()
		return
	while true:
		await physics_frame
		var way := Input.get_axis("ui_left", "ui_right")
		var walking: bool = way != 0 and hero.data.clips.has("walk") and hero.clip in ["idle", "walk"]
		if walking:
			if hero.clip != "walk":
				hero.play("walk")
			hero.face = int(signf(way))
			var step := float(hero.data.clips.walk.travel)          # pixels per tick, as baked
			hero.position.x = clampf(hero.position.x + step * hero.face, 40, 600)
			hero.walk(step)
		elif hero.clip == "walk":
			hero.play("idle")
		if Input.is_action_just_pressed("ui_accept") and not others.is_empty():
			hero.play(others[0])
