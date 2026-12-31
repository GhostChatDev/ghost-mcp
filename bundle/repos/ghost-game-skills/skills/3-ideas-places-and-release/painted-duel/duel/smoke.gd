extends SceneTree
const DuelBot = preload("bots.gd")
const DuelRules = preload("rules.gd")
## godot --headless --path . -s duel/smoke.gd    the gray box runs in all modes with a bot on its buttons

func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var game: Node2D = load("res://duel/game.tscn").instantiate()
	root.add_child(game)
	game.frozen = true
	var seen := {}
	for mode: String in ["duel", "teacher", "crowd"]:
		game.mode = mode
		game.restart()
		var bot: DuelBot = DuelBot.new(game.duel, "watch", 1) if game.duel != null else null
		for i in 1500:
			game.sim_step(bot.bits() if bot != null else (DuelRules.ATTACK if i % 20 < 2 else 0))
			if i % 10 == 0:
				await process_frame
		seen[mode] = game.clock
	# the real keys reach the buttons
	var keys := true
	for pair: Array in [[KEY_A, DuelRules.LEFT], [KEY_D, DuelRules.RIGHT], [KEY_SPACE, DuelRules.UP], [KEY_J, DuelRules.ATTACK], [KEY_K, DuelRules.GUARD], [KEY_L, DuelRules.ROLL]]:
		var e := InputEventKey.new()
		e.physical_keycode = pair[0]
		e.pressed = true
		Input.parse_input_event(e)
		Input.flush_buffered_events()
		keys = keys and game._keys() == pair[1]
		e = e.duplicate()
		e.pressed = false
		Input.parse_input_event(e)
		Input.flush_buffered_events()
	if not keys:
		seen.clear()
	# the painted duel runs too, when its three neighbour skills are here
	var painted: GDScript = load("res://duel/painted.gd")
	if painted.neighbours() == "":
		print("painted: skipped, the neighbour skills are not beside this one")
	else:
		game.queue_free()
		var art: Node2D = painted.new()
		root.add_child(art)
		art.frozen = true
		for mode: String in ["duel", "crowd"]:
			art.mode = mode
			art.restart()
			var bot: DuelBot = DuelBot.new(art.duel, "watch", 1) if art.duel != null else null
			for i in 1500:
				art.sim_step(bot.bits() if bot != null else (DuelRules.ATTACK if i % 20 < 2 else 0))
				if i % 10 == 0:
					await process_frame
		var placed: bool = art.actors.size() > 1 and art.actors.has("hero") \
			and absf(art.actors.hero.f.frame.j.foot_f.x * art.actors.hero.face - art.sim.hero.x) < 0.8
		print("painted: %d figures, hero where the rules have him: %s" % [art.actors.size(), placed])
		if not placed:
			seen.clear()
	print("PASS: ran %s" % [seen.keys()] if seen.size() == 3 else "FAIL")
	quit(0 if seen.size() == 3 else 1)
