extends SceneTree
const DuelBot = preload("bots.gd")
const DuelRules = preload("rules.gd")
## Makes example.png from the game itself, painted when the neighbour skills are there (add "-- gray" for boxes).
## Needs a screen:
## xvfb-run -a godot --path . -s duel/picture.gd --rendering-driver opengl3 --audio-driver Dummy

const TITLES := ["thrust: arrow, crimson, a rising tone", "sweep: sickle, teal, three falling taps", "grab: claws, lime, a low growl", "repel: the star and the chain", "balance full: the last stroke, a seal breaks", "crowd: two at a time, upright or crossed"]


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	seed(12)
	var Painted: GDScript = load("res://duel/painted.gd")
	var gray: bool = "gray" in OS.get_cmdline_user_args() or Painted.neighbours() == ""
	var game: Node2D = load("res://duel/game.tscn").instantiate() if gray else Painted.new()
	root.add_child(game)
	game.frozen = true
	var sheet := Image.create(960, 810, false, Image.FORMAT_RGBA8)
	var font_on := Label.new()
	root.add_child(font_on)
	font_on.position = Vector2(14, 422)
	font_on.add_theme_font_size_override("font_size", 30)
	for i in 6:
		game.mode = "crowd" if i == 5 else "duel"
		game.restart()
		game.falls = 0
		var bot: DuelBot = null
		if i < 5:
			game.duel.dice.seed = 3
			bot = DuelBot.new(game.duel, "watch", 3)
			bot.slips = 0.0
		var reached := false
		var after := -1
		for step in 20000:
			if bot != null and game.duel.over() != "":
				break
			game.sim_step(bot.bits() if bot != null else (DuelRules.GUARD if game.yard.hero.hp < 100.0 else 0))
			if i < 3:
				var kind: String = ["thrust", "sweep", "grab"][i]
				var c: Dictionary = game.duel.coming()
				reached = not c.is_empty() and c.kind == kind and c["in"] == 14
				if step % 200 == 90 and game.duel.st != "kneel":      # make him show this one
					game.duel._begin(game.book.foes.gatekeeper.rows[[5, 3, 6][i]])
			elif i == 3:
				reached = game.sim.hero.st == "repel" and game.sim.hero.chain >= 2 and game.sim.hero.t >= 1
			elif i == 4:
				if game.duel.st == "kneel" and after < 0:
					after = 30
				after -= 1
				reached = after == 0
			else:
				var marks: Array = game.yard.foes.filter(func(f: Dictionary) -> bool: return f.warn >= 0 and f.warn < 25)
				reached = marks.size() == 2 or (step > 900 and marks.size() == 1)
			if reached:
				break
		print(TITLES[i], " reached: ", reached)
		if not reached:
			print("FAIL")
			quit(1)
			return
		# a close-up of the fighters: 560 x 315 of the 960 x 540 screen
		var xs: Array = [game.sim.hero.x * game.H - game.cam]
		if game.duel != null:
			xs.append(game.duel.x * game.H - game.cam)
		var mid: float = (xs.min() + xs.max()) / 2.0
		var view := Rect2i(int(clampf(mid - 280.0, 0, 400)), int(game.floor_y) - 250, 560, 315) if not gray else Rect2i(0, 0, 960, 540)
		if i == 5 and not gray:
			view = Rect2i(40, int(game.floor_y) - 385, 880, 495)
		game.hud = gray
		game.queue_redraw()
		font_on.position = Vector2(view.position) + Vector2(12, view.size.y - 40)
		font_on.add_theme_font_size_override("font_size", int(view.size.x / 34))
		font_on.text = TITLES[i]
		for k in 3:
			await process_frame
		var shot := root.get_texture().get_image()
		shot.convert(Image.FORMAT_RGBA8)
		shot = shot.get_region(view)
		shot.resize(480, 270, Image.INTERPOLATE_LANCZOS)
		sheet.blit_rect(shot, Rect2i(0, 0, 480, 270), Vector2i((i % 2) * 480, (i / 2) * 270))
	sheet.convert(Image.FORMAT_RGB8)
	var bytes := sheet.get_data()      # 32 tones a channel: the paint stays, the file stays small
	for b in bytes.size():
		bytes[b] = (bytes[b] & 0xF8) | (bytes[b] >> 5)
	sheet = Image.create_from_data(sheet.get_width(), sheet.get_height(), false, Image.FORMAT_RGB8, bytes)
	sheet.save_png("res://example.png")
	print("PASS: example.png")
	quit()
