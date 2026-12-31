extends SceneTree
## godot --headless --path A_PROJECT -s test_phone_life.gd      (phone_life.gd beside it)
var bad: Array[String] = []

func ok(what: String, yes: bool) -> void:
	print(("PASS " if yes else "FAIL ") + what)
	if not yes: bad.append(what)

func _initialize() -> void:
	var life: Node = load((get_script() as Script).resource_path.get_base_dir().path_join("phone_life.gd")).new()
	root.add_child(life)
	await process_frame
	var seen := {"stopped": 0, "numbers": [], "slow": 0}
	life.stopped.connect(func() -> void: seen.stopped += 1)
	life.counting.connect(func(n: int) -> void: seen.numbers.append(n))
	life.too_slow.connect(func(_ms: float) -> void: seen.slow += 1)
	life.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	life.notification(Node.NOTIFICATION_APPLICATION_PAUSED)          # a phone sends both
	ok("a call stops the game, and says so once", paused and seen.stopped == 1)
	ok("silent while away", AudioServer.is_bus_mute(0))
	life.go_on()
	ok("counts before it moves", paused and seen.numbers == [3])
	for i in 40: life._process(0.1)
	ok("goes on after 3, 2, 1", not paused and seen.numbers == [3, 2, 1] and not AudioServer.is_bus_mute(0))
	life.go_on()
	life._process(0.1)
	life.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	ok("a second call while it counts stops it again", paused and seen.stopped == 2)
	for i in 40: life._process(0.1)
	ok("and it does not start by itself", paused)
	for i in 310: life.judge(0.0165)
	ok("60 pictures a second are not called slow", seen.slow == 0)
	for i in 200: life.judge(0.030)
	ok("33 pictures a second are", seen.slow == 1)
	var dust := GPUParticles2D.new()
	dust.add_to_group(&"particles")
	root.add_child(dust)
	life.set_low(true)
	ok("low: half the particles", is_equal_approx(dust.amount_ratio, 0.5) and is_equal_approx(root.scaling_3d_scale, 0.7))
	print("PASS" if bad.is_empty() else "FAIL: %d" % bad.size())
	quit(0 if bad.is_empty() else 1)
