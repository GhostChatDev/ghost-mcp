extends Node2D
## The trial game, fixed by a fresh judge: same level, same foe, same step(inp), same variable names.
## Tricks used, from scripts/ (feel-tricks cards 1, 2, 3, 5, 6):
##   can_jump (coyote + buffer), gravity_for_step (faster falling), release_jump_speed (tap = hop),
##   hitstop_steps (the world stops on contact), knockback_velocity + shake_offset (the foe is bent away).
## inp: dir, jump, held, released, hit. A step is 1/60 s.

const FLOOR := 300.0
const WALK := 130.0
const JUMP_V := -260.0
const GRAVITY := 420.0
const REACH := 30.0

# Blow table, 1/60 s steps (MOTION.md middle blow: 7, 3, 4, 12). The blade touches on the first strike step.
const READY := 7
const STRIKE := 3
const FOLLOW := 4
const RECOVER := 12
const SWING_END := READY + STRIKE + FOLLOW + RECOVER

const SHAKE_STEPS := 8
const SHAKE_PX := 6.0

const TricksJump := preload("res://scripts/tricks_jump.gd")
const TricksHit := preload("res://scripts/tricks_hit.gd")

var pos := Vector2(60, FLOOR)
var vel_y := 0.0
var floored := true
var swing := -1
var foe_x := 470.0
var foe_hp := 3
var foe_push := 0.0
var freeze := 0
var flash := 0
var sounds: Array[String] = []

# New: what the judge needed to remember between steps.
var steps_since_floor := 0
var jump_press_age := -1
var hit_press_age := -1
var contacted := false
var shake_step := 99
var facing := 1.0


func ground(x: float) -> float:
	if x > 200.0 and x < 330.0:
		return 250.0
	return FLOOR


func step(inp: Dictionary) -> void:
	var dir: float = float(inp.get("dir", 0.0))
	var jump_now: bool = bool(inp.get("jump", false))
	var held: bool = bool(inp.get("held", false))
	var released: bool = bool(inp.get("released", false))
	var hit_now: bool = bool(inp.get("hit", false))

	if absf(dir) > 0.01:
		facing = signf(dir)
	if flash > 0:
		flash -= 1
	shake_step += 1

	# Card 2: an early press is remembered, 8 steps for a jump, 8 for a blow.
	if jump_now:
		jump_press_age = 0
	elif jump_press_age >= 0:
		jump_press_age += 1
	if hit_now:
		hit_press_age = 0
	elif hit_press_age >= 0:
		hit_press_age += 1

	# Card 3: the world stops on the contact picture, then lets go.
	if freeze > 0:
		freeze -= 1
		return

	if floored:
		steps_since_floor = 0
	else:
		steps_since_floor += 1

	# Cards 1 and 2: jump now if on the floor, or up to 6 steps after leaving it, from a press up to 8 steps old.
	if TricksJump.can_jump(floored, steps_since_floor, jump_press_age):
		vel_y = JUMP_V
		floored = false
		steps_since_floor = 999
		jump_press_age = -1
		sounds.append("jump")
		# Card 6: a stored press may fire after the button is already up, so cut it once on the jump step.
		if not held:
			vel_y = TricksJump.release_jump_speed(vel_y, true)

	# Card 5: fall faster than you rise, softer at the top. Card 6: letting go on the way up cuts the climb once.
	vel_y += TricksJump.gravity_for_step(vel_y, GRAVITY) / 60.0
	if released and vel_y < 0.0:
		vel_y = TricksJump.release_jump_speed(vel_y, true)

	var x: float = pos.x + dir * WALK / 60.0
	if ground(x) >= pos.y - 0.1:
		pos.x = x
	pos.y += vel_y / 60.0
	floored = vel_y >= 0.0 and pos.y >= ground(pos.x)
	if floored:
		pos.y = ground(pos.x)
		vel_y = 0.0

	foe_push = move_toward(foe_push, 0.0, 10.0)

	# The blow, on its table.
	var started := false
	if swing < 0 and TricksJump.buffered_press(hit_press_age):
		swing = 0
		hit_press_age = -1
		contacted = false
		started = true
	if swing >= 0 and not started:
		swing += 1
	if swing == READY and not contacted and absf(foe_x - pos.x - 30.0) < REACH and foe_hp > 0:
		# Contact on the first strike step: the foe is bent away and the world holds still.
		contacted = true
		foe_hp -= TricksHit.applied_damage(foe_hp, 1)
		freeze = TricksHit.hitstop_steps("middle", false)
		flash = 6
		shake_step = 0
		foe_push = TricksHit.knockback_velocity(Vector2(foe_x, FLOOR - 16.0), Vector2(pos.x, pos.y - 18.0), 120.0, 200.0).x
		sounds.append("hit")
	if swing > SWING_END:
		swing = -1


func _draw() -> void:
	var off: Vector2 = TricksHit.shake_offset(shake_step, SHAKE_STEPS, SHAKE_PX)
	draw_set_transform(off, 0.0, Vector2.ONE)
	draw_rect(Rect2(-12, -12, 664, 384), Color("#FCFBF7"))
	draw_rect(Rect2(-12, FLOOR, 664, 72), Color("#0A0A0A"))
	draw_rect(Rect2(200, 250, 130, 50), Color("#C9CDF0"))
	draw_rect(Rect2(pos.x - 8, pos.y - 36, 16, 36), Color("#2445F5"))
	_draw_blade(off)
	if foe_hp > 0:
		# The one who is hit sells the blow: the foe slides back and flashes on the hit picture.
		var lean: float = clampf(foe_push / 10.0, -14.0, 14.0)
		var body: Color = Color("#FFFFFF") if flash >= 4 else Color("#555555")
		draw_set_transform(off + Vector2(lean, 0.0), 0.0, Vector2.ONE)
		draw_rect(Rect2(foe_x - 10, FLOOR - 32, 20, 32), body)
		draw_set_transform(off, 0.0, Vector2.ONE)
		# Health pips so the player sees how much is left.
		for i: int in foe_hp:
			draw_rect(Rect2(foe_x - 16 + i * 12, FLOOR - 46, 8, 4), Color("#2445F5"))


func _draw_blade(off: Vector2) -> void:
	if swing < 0 or swing >= READY + STRIKE + FOLLOW + 8:
		return
	draw_set_transform(off, 0.0, Vector2.ONE)
	var shoulder: Vector2 = pos + Vector2(0, -22)
	if swing < READY:
		# Wind-up: nearly still, blade pulled back.
		draw_line(shoulder, pos + Vector2(-facing * 20.0, -34), Color("#0A0A0A"), 6)
	elif swing < READY + STRIKE:
		# Strike: one big arc, blade at the foe. Held still by the freeze.
		var a0: float = PI * 0.9 if facing > 0.0 else PI * 0.1
		var a1: float = PI * 0.2 if facing > 0.0 else PI * 0.8
		draw_arc(shoulder, 42.0, a0, a1, 12, Color("#0A0A0A"), 9.0)
		draw_line(shoulder, pos + Vector2(facing * 44.0, -18), Color("#0A0A0A"), 6)
	elif swing < READY + STRIKE + FOLLOW:
		# Follow: the blade carries past.
		draw_line(shoulder, pos + Vector2(facing * 36.0, -6), Color("#0A0A0A"), 5)
	else:
		# Recover: back to idle.
		draw_line(shoulder, pos + Vector2(facing * 14.0, -30), Color("#0A0A0A"), 4)