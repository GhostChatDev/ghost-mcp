extends SceneTree
## Proves the four feel-tricks scripts. Put all five .gd files in one folder with an (empty is enough) project.godot:
##   godot --headless --path FOLDER -s tricks_test.gd

const Jump = preload("tricks_jump.gd")
const Hit = preload("tricks_hit.gd")
const Fair = preload("tricks_fair.gd")
const World = preload("tricks_world.gd")

var bad: Array[String] = []


func _initialize() -> void:
	_run()


func says(ok: bool, words: String) -> void:
	print(("ok   " if ok else "bad  ") + words)
	if not ok:
		bad.append(words)


func near(a: float, b: float, eps: float = 0.0001) -> bool:
	return absf(a - b) <= eps


func _run() -> void:
	# Jump: boundaries 6 (coyote) and 8 (buffer)
	says(Jump.coyote_can_jump(false, 0) and Jump.coyote_can_jump(false, 6), "coyote: 0 and 6 steps after edge still work")
	says(not Jump.coyote_can_jump(false, 7) and not Jump.coyote_can_jump(false, -1), "coyote: 7 steps and negative age fail")
	says(Jump.coyote_can_jump(false, 100, 0) == false and Jump.coyote_can_jump(true, 999), "coyote: on_floor always true, 0 grace only while grounded")
	says(Jump.buffered_press(0) and Jump.buffered_press(8), "buffer: 0 and 8 steps ago count")
	says(not Jump.buffered_press(9) and not Jump.buffered_press(-1), "buffer: 9 steps ago and negative age do not count")
	says(Jump.can_jump(false, 6, 8) and not Jump.can_jump(false, 7, 8) and not Jump.can_jump(true, 0, 9), "can_jump combines coyote 6 and buffer 8")
	says(near(Jump.release_jump_speed(-400.0, true), -200.0), "jump release cuts rising speed by half")
	says(near(Jump.release_jump_speed(-400.0, false), -400.0) and near(Jump.release_jump_speed(120.0, true), 120.0), "holding or falling never cuts jump speed")
	says(near(Jump.release_jump_speed(-400.0, true, 2.0), -400.0) and near(Jump.release_jump_speed(-400.0, true, -1.0), 0.0), "jump cut clamped to 0..1")
	says(near(Jump.gravity_for_step(-400.0, 1000.0), 1000.0) and near(Jump.gravity_for_step(-20.0, 1000.0), 600.0) and near(Jump.gravity_for_step(20.0, 1000.0), 600.0) and near(Jump.gravity_for_step(300.0, 1000.0), 1500.0), "gravity: rise, apex band, fall")
	says(near(Jump.corner_nudge(10.0), 4.0) and near(Jump.corner_nudge(-10.0), -4.0) and near(Jump.corner_nudge(2.0), 2.0) and near(Jump.corner_nudge(5.0, 0.0), 0.0), "corner nudge never passes max_px")

	# Hit: overkill damage and hp already 1
	says(Hit.hitstop_steps("light") == 2 and Hit.hitstop_steps("light", true) == 8 and Hit.hitstop_steps("middle", true) == 10 and Hit.hitstop_steps("heavy") == 6 and Hit.hitstop_steps("finisher", true) == 16, "hitstop matches MOTION crowd and duel weights")
	says(Hit.hitstop_steps("unknown", true) == 10 and Hit.hitstop_steps("light") <= 30, "hitstop fallback and cap")
	says(Hit.applied_damage(10, 25) == 10 and Hit.applied_damage(10, -5) == 0 and Hit.applied_damage(-3, 5) == 0, "applied damage is capped by hp and never negative")
	says(Hit.overkill_damage(10, 25) == 15 and Hit.overkill_damage(10, 10) == 0 and Hit.overkill_damage(10, 4) == 0 and Hit.overkill_damage(0, 7) == 7, "overkill damage: excess past 0 hp only")
	says(Hit.mercy_hp(10, 25) == 1 and Hit.mercy_hp(10, 10) == 1, "mercy: lethal damage and overkill leave 1 hp first time")
	says(Hit.mercy_hp(1, 5) == 0 and Hit.mercy_hp(10, 25, true) == 0 and Hit.mercy_hp(10, 4) == 6, "mercy: hp already 1 or mercy already used takes normal damage; non-lethal unchanged")
	var kb: Vector2 = Hit.knockback_velocity(Vector2(10, 0), Vector2(0, 0), 2000.0, 500.0)
	var kb_same: Vector2 = Hit.knockback_velocity(Vector2(5, 5), Vector2(5, 5), 100.0)
	says(kb.is_equal_approx(Vector2(500, 0)) and kb_same.is_finite() and near(kb_same.length(), 100.0), "knockback capped and safe at coincident positions")
	says(Hit.shake_offset(0, 8, 6.0) != Vector2.ZERO and Hit.shake_offset(8, 8, 6.0) == Vector2.ZERO and Hit.shake_offset(-1, 8, 6.0) == Vector2.ZERO and Hit.shake_offset(0, 0, 6.0) == Vector2.ZERO, "shake offset active then zero outside duration")
	var s0: Vector2 = Hit.shake_offset(0, 8, 6.0)
	var shake_pure: bool = Hit.shake_offset(3, 8, 6.0) == Hit.shake_offset(3, 8, 6.0)
	says(shake_pure and absf(s0.x) <= 6.0 and absf(s0.y) <= 6.0, "shake is pure, deterministic and inside strength")

	# Fair: boundary 45 warning, slot limit, aim assist bounds, parry, i-frames
	says(not Fair.warning_over(44) and Fair.warning_over(45), "warning boundary: 44 not fair, 45 fair")
	says(Fair.warning_over(0, 0) and not Fair.warning_over(-1, 0), "warning custom 0 passes immediately, negative steps never")
	says(Fair.has_attack_slot([1, 2], 3, 2) == false and Fair.has_attack_slot([1, 2], 1, 2) == true, "slot limit: full crowd refuses new attacker, holder keeps its slot")
	says(Fair.has_attack_slot([1, 2], 3, 3) and not Fair.has_attack_slot([], 1, 0), "slot limit: 3rd slot allowed at limit 3, limit 0 allows none")
	var claimed: Array = Fair.claim_attack_slot([1, 2], 3, 2)
	var held: Array = [1]
	var same: Array = Fair.claim_attack_slot(held, 1, 2)
	says(claimed == [1, 2] and held == [1] and same == [1], "claim_attack_slot never mutates or duplicates the input array")
	var fresh: Array = Fair.claim_attack_slot([1], 2, 2)
	says(fresh == [1, 2] and Fair.claim_attack_slot([], 1, 0).is_empty(), "claim_attack_slot appends below limit and respects limit 0")
	var near_rad: float = deg_to_rad(20.0)
	var a_in: float = Fair.assist_aim(0.0, deg_to_rad(20.0), 20.0, 6.0)
	says(Fair.assist_aim(0.0, deg_to_rad(45.0), 20.0, 6.0) == 0.0 and Fair.assist_aim(0.5, 2.5, 20.0, 6.0) == 0.5, "aim beyond near_deg unchanged (incl. negative aim)")
	says(Fair.assist_aim(0.0, deg_to_rad(-20.0), 20.0, 6.0) > -deg_to_rad(6.001), "aim correction never over max_deg (negative side)")
	says(near(absf(a_in), deg_to_rad(6.0)) and a_in < near_rad, "aim within near_deg turns by at most max_deg toward target")
	says(near(Fair.assist_aim(0.0, deg_to_rad(2.0), 20.0, 6.0), deg_to_rad(2.0)) and Fair.assist_aim(0.0, deg_to_rad(30.0), 20.0, 0.0) == 0.0, "aim assist never overshoots close target and max_deg 0 leaves aim alone")
	says(Fair.parry_window_steps(0) == 10 and Fair.parry_window_steps(1) == 7 and Fair.parry_window_steps(2) == 4 and Fair.parry_window_steps(3) == 0 and Fair.parry_window_steps(9) == 0 and Fair.parry_window_steps(-1) == 10, "parry windows 10, 7, 4, 0 and clamps")
	says(Fair.parry_catches(9, 0) and not Fair.parry_catches(10, 0) and not Fair.parry_catches(-1, 0) and not Fair.parry_catches(0, 3), "parry_catches respects window edges and repeat penalty")
	says(Fair.in_iframes(0, 60) and Fair.in_iframes(59, 60) and not Fair.in_iframes(60, 60) and not Fair.in_iframes(-1, 60) and not Fair.in_iframes(0, 0), "i-frames window [0, 60) and zero window")

	# World
	says(World.drop_through_window(9, 10) and not World.drop_through_window(10, 10) and not World.drop_through_window(-1, 10) and not World.drop_through_window(0, 0), "drop-through grace window [0, 10)")
	says(World.platform_carry(Vector2(5, 0), true) == Vector2(5, 0) and World.platform_carry(Vector2(5, 0), false) == Vector2.ZERO and near(World.platform_carry(Vector2(100, 0), true, 30.0).length(), 30.0), "platform carry clamps and needs rider on platform")
	says(near(World.land_squash(100.0), 0.0) and near(World.land_squash(900.0), 0.25) and near(World.land_squash(1200.0), 0.25) and near(World.land_squash(600.0), 0.125), "land squash 0 below min, linear, capped at max")
	says(near(World.camera_lookahead(10.0, 48.0, 5.0, 20.0), 0.0) and near(World.camera_lookahead(200.0, 48.0, 5.0, 20.0), 40.0) and near(World.camera_lookahead(-500.0, 48.0, 5.0, 20.0), -48.0), "camera look-ahead deadzone and cap")

	# Functions the cards name
	says(Jump.dash_after(false, false, true) and not Jump.dash_after(true, true, true) and not Jump.dash_after(false, false, false), "dash: landing refills, using spends")
	says(Hit.can_cancel(10, true) and not Hit.can_cancel(9, true) and not Hit.can_cancel(10, false) and not Hit.can_cancel(26, true), "cancel: only after contact, steps 10 to 25")
	says(Hit.ghost_bar(5, 3, 29) == 5.0 and near(Hit.ghost_bar(5, 3, 30), 4.95) and Hit.ghost_bar(3, 3, 99) == 3.0, "pale bar waits 30 steps then drains")
	var view := Rect2(0, 0, 100, 100)
	says(Fair.may_attack(Vector2(50, 50), view) and not Fair.may_attack(Vector2(150, 50), view) and not Fair.may_attack(Vector2(5, 50), view, 10), "only foes in view attack")
	says(Fair.pull_coin(Vector2(30, 0), Vector2.ZERO) == Vector2(24, 0) and Fair.pull_coin(Vector2(80, 0), Vector2.ZERO) == Vector2(80, 0), "coin pulled inside 64 px only")
	says(World.checkpoint_x([100.0, 300.0], 250.0, 20.0) == 100.0 and World.checkpoint_x([100.0], 50.0, 20.0) == 20.0, "retry at the furthest passed marker")
	says(World.room_stage(0) == "teach" and World.room_stage(1) == "test" and World.room_stage(9) == "twist", "teach, test, twist")

	print("PASS" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)
