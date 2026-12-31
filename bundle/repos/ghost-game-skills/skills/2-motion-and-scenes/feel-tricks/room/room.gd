extends Node2D
## Test room: arrows move, Space jump, X hit, C dash, F shoot. Trick keys turn a card off and on.
## step() is the whole game, one call = 1/60 s, so a test can play it without a screen.

const Jump = preload("res://scripts/tricks_jump.gd")
const Hit = preload("res://scripts/tricks_hit.gd")
const Fair = preload("res://scripts/tricks_fair.gd")
const World = preload("res://scripts/tricks_world.gd")

const KEYS := {KEY_1: 1, KEY_2: 2, KEY_3: 3, KEY_4: 5, KEY_5: 6, KEY_6: 7, KEY_7: 8, KEY_8: 9, KEY_9: 10, KEY_0: 11, KEY_Q: 12, KEY_W: 13, KEY_E: 14, KEY_R: 15, KEY_T: 16, KEY_Y: 17, KEY_U: 18, KEY_I: 19, KEY_O: 20}
const NAMES := {1: "coyote", 2: "buffer", 3: "hit stop", 5: "fast fall", 6: "jump height", 7: "look ahead", 8: "cancel", 9: "warning", 10: "safe time", 11: "aim help", 12: "last chance", 13: "pale bar", 14: "attack turns", 15: "offscreen wait", 16: "coin pull", 17: "one dash", 18: "layered sound", 19: "quick retry", 20: "teach first"}
const HURT := 2

var on := {}
var pos := Vector2(40, 220)
var vel := Vector2.ZERO
var face := 1.0
var floored := true
var air := 0          # steps since the floor
var since_press := 999
var swing := -1       # step of the blow, -1 = none
var touched := false
var freeze := 0
var has_dash := true
var dash := 0
var hp := 5
var pale := 5.0
var since_hit := 999
var mercy_used := false
var cam := 0.0
var lead := 0.0
var furthest := 40.0
var clears := 0
var passed := false
var clock := 0
var coins: Array = []
var foes: Array = []
var shots: Array = []   # {p, v, mine}
var attackers: Array = []
var sounds: Array[String] = []   # layers started by the last hit
var players := {}


func _init() -> void:
	for n: int in NAMES:
		on[n] = true
	reset()


func reset() -> void:
	hp = 5; pale = 5.0; mercy_used = false; vel = Vector2.ZERO; shots = []; attackers = []; swing = -1; dash = 0; passed = false
	pos = Vector2(World.checkpoint_x([200.0, 330.0], furthest, 40.0) if on[19] else 40.0, 0)
	pos.y = ground(pos.x)
	floored = true; air = 0; since_press = 999; freeze = 0   # stands again, nothing left from the fall
	coins = []
	for i in 5:
		coins.append(Vector2(330 + i * 28, 262))
	foes = []
	for i in 3:
		foes.append({"id": i, "p": Vector2([520.0, 600.0, 980.0][i], 300), "hp": 3, "t": -1, "push": 0.0})


func toggle(card: int) -> void:
	on[card] = not on[card]


func ground(x: float) -> float:
	if x < 240.0:
		return 220.0          # the ledge
	return 300.0 if x > 300.0 or teaching() else 999.0   # the pit, filled while teaching


func teaching() -> bool:   # card 20: the first room has no way to die
	return on[20] and World.room_stage(clears) == "teach"


func block() -> Rect2:
	var stage := World.room_stage(clears) if on[20] else "twist"
	var x := 440.0 + (sin(clock / 25.0) * 40.0 if stage == "twist" else 0.0)
	var h := 20.0 if stage == "teach" else 36.0
	return Rect2(x, 300 - h, 24, h)


func step(inp: Dictionary) -> void:
	clock += 1
	if freeze <= 0:   # a press does not grow old while the world stands still
		since_press += 1
	if inp.get("jump", false):
		since_press = 0
	if freeze > 0:
		freeze -= 1
		return
	since_hit += 1
	var dir: float = inp.get("dir", 0.0)
	if dir != 0.0:
		face = signf(dir)
	# hit, cancel, dash
	if swing >= 0:
		swing += 1
		if swing >= 26:
			swing = -1
	if inp.get("hit", false) and swing < 0:
		swing = 0; touched = false
	var free: bool = swing < 0 or (on[8] and Hit.can_cancel(swing, touched))
	if inp.get("dash", false) and free and (has_dash or not on[17]):
		swing = -1; dash = 10
		has_dash = Jump.dash_after(has_dash, true, floored)
	# jump
	var buffered := Jump.buffered_press(since_press, 8 if on[2] else 0)
	if buffered and Jump.coyote_can_jump(floored, air, 6 if on[1] else 0):
		vel.y = -330.0
		since_press = 999; air = 99; floored = false
		if on[6] and not inp.get("held", false):
			vel.y = Jump.release_jump_speed(vel.y, true)
	elif on[6] and inp.get("released", false):
		vel.y = Jump.release_jump_speed(vel.y, true)
	# move
	var g := Jump.gravity_for_step(vel.y, 900.0) if on[5] else 900.0
	vel.y += g / 60.0
	vel.x = face * 420.0 if dash > 0 else (dir * 150.0 if swing < 0 else 0.0)
	if dash > 0:
		dash -= 1; vel.y = 0.0
	var old := pos
	pos += vel / 60.0
	pos.x = maxf(pos.x, 10.0)
	if block().has_point(pos - Vector2(0, 1)):
		pos.x = old.x
	var floor_y := ground(pos.x)
	floored = vel.y >= 0.0 and old.y <= floor_y and pos.y >= floor_y
	if floored:
		pos.y = floor_y; vel.y = 0.0; air = 0
		has_dash = Jump.dash_after(has_dash, false, true)
	else:
		air += 1
	furthest = maxf(furthest, pos.x)
	if pos.x > 490.0 and not passed:
		passed = true; clears += 1
	fight()
	for i in range(coins.size() - 1, -1, -1):
		if on[16]:
			coins[i] = Fair.pull_coin(coins[i], pos - Vector2(0, 20))
		if coins[i].distance_to(pos - Vector2(0, 20)) < 22.0:
			coins.remove_at(i)
	if inp.get("shoot", false):
		shoot()
	pale = Hit.ghost_bar(pale, hp, since_hit) if on[13] else float(hp)
	lead = lerpf(lead, World.camera_lookahead(vel.x) if on[7] else 0.0, 0.1)
	cam = maxf(pos.x + lead - 320.0, 0.0)
	if pos.y > 380.0 or hp <= 0:
		reset()


func shoot() -> void:
	var from := pos - Vector2(0, 30)
	var angle := 0.0 if face > 0 else PI
	if on[11] and not foes.is_empty():
		angle = Fair.assist_aim(angle, from.angle_to_point(foes[0].p - Vector2(0, 16)))
	shots.append({"p": from, "v": Vector2.from_angle(angle) * 8.0, "mine": true})


func fight() -> void:
	var view := Rect2(cam, 0, 640, 360)
	for i in range(foes.size() - 1, -1, -1):
		var f: Dictionary = foes[i]
		f.p.x += f.push; f.push *= 0.8
		if swing == 7 and not touched and absf(f.p.x - pos.x - face * 30) < 28 and absf(f.p.y - pos.y) < 40:
			touched = true
			strike(f)
		if f.t < 0 and clock % 100 == i * 5 and (not on[15] or Fair.may_attack(f.p, view)):
			if not on[14] or Fair.has_attack_slot(attackers, f.id):
				if on[14]:
					attackers = Fair.claim_attack_slot(attackers, f.id)
				f.t = 0
		elif f.t >= 0:
			f.t += 1
			if Fair.warning_over(f.t, 45 if on[9] else 4):
				shots.append({"p": f.p - Vector2(0, 16), "v": (pos - Vector2(0, 16) - f.p + Vector2(0, 16)).normalized() * 5.0, "mine": false})
				f.t = -1
				attackers.erase(f.id)
		if f.hp <= 0:
			attackers.erase(f.id); foes.remove_at(i)
	for i in range(shots.size() - 1, -1, -1):
		var s: Dictionary = shots[i]
		s.p += s.v
		var gone: bool = s.p.x < cam - 500 or s.p.x > cam + 1100 or s.p.y > 400 or s.p.y < 0
		if s.mine:
			for f: Dictionary in foes:
				if not gone and s.p.distance_to(f.p - Vector2(0, 16)) < 16:
					strike(f); gone = true
		elif s.p.distance_to(pos - Vector2(0, 16)) < 14:
			gone = true
			if not teaching():
				hurt(HURT)
		if gone:
			shots.remove_at(i)


func strike(f: Dictionary) -> void:
	f.hp -= 1
	f.push = Hit.knockback_velocity(f.p, pos, 500.0).x / 60.0
	if on[3]:
		freeze = Hit.hitstop_steps("middle", true)
	sounds = ["thump"]
	if on[18]:
		sounds = ["crack", "thump", "echo"]
	for n in sounds:
		if players.has(n):
			players[n].play()


func hurt(damage: int) -> void:
	if on[10] and Fair.in_iframes(since_hit):
		return
	var saved: bool = on[12] and not mercy_used and damage >= hp
	hp = Hit.mercy_hp(hp, damage, mercy_used or not on[12])
	mercy_used = mercy_used or saved
	since_hit = 0


# --- only with a screen ---

func _ready() -> void:
	for n in ["crack", "thump", "echo"]:
		var p := AudioStreamPlayer.new()
		p.stream = layer(n)
		add_child(p)
		players[n] = p


func layer(n: String) -> AudioStreamWAV:
	var data := PackedByteArray()
	var rate := 22050
	for i in int(rate * 0.5):
		var t := float(i) / rate
		var v := randf_range(-1, 1) * exp(-t * 90) * 0.5
		if n == "thump":
			v = sin(TAU * (90 - 40 * t) * t) * exp(-t * 14) * 0.45
		elif n == "echo":
			v = randf_range(-1, 1) * 0.12 * exp(-(t - 0.08) * 7) if t > 0.08 else 0.0
		data.resize(data.size() + 2)
		data.encode_s16(data.size() - 2, int(clampf(v, -0.95, 0.95) * 32767))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = rate
	w.data = data
	return w


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and KEYS.has(e.keycode):
		toggle(KEYS[e.keycode])


var was := {}


func _physics_process(_d: float) -> void:
	var now := {}
	for k: int in [KEY_SPACE, KEY_X, KEY_C, KEY_F]:
		now[k] = Input.is_physical_key_pressed(k)
	step({"dir": Input.get_axis("ui_left", "ui_right"), "jump": now[KEY_SPACE] and not was.get(KEY_SPACE, false), "held": now[KEY_SPACE], "released": was.get(KEY_SPACE, false) and not now[KEY_SPACE], "hit": now[KEY_X] and not was.get(KEY_X, false), "dash": now[KEY_C] and not was.get(KEY_C, false), "shoot": now[KEY_F] and not was.get(KEY_F, false)})
	was = now
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 360), Color("#FCFBF7"))
	var shake := Hit.shake_offset(since_hit)
	draw_set_transform(Vector2(-cam, 0) + shake)
	draw_rect(Rect2(0, 220, 240, 140), Color("#0A0A0A"))
	draw_rect(Rect2(300, 300, 900, 60), Color("#0A0A0A"))
	draw_rect(block(), Color("#C9CDF0"))
	for c: Vector2 in coins:
		draw_circle(c, 6, Color("#E0A100"))
	for f: Dictionary in foes:
		draw_rect(Rect2(f.p.x - 10, f.p.y - 32, 20, 32), Color("#B3261E") if f.t >= 0 else Color("#555555"))
	for s: Dictionary in shots:
		draw_circle(s.p, 4, Color("#2445F5") if s.mine else Color("#B3261E"))
	if not (on[10] and Fair.in_iframes(since_hit) and since_hit / 4 % 2 == 0):
		draw_rect(Rect2(pos.x - 8, pos.y - 36, 16, 36), Color("#2445F5") if has_dash else Color("#8A93C8"))
	if swing >= 7 and swing < 14:
		draw_line(pos - Vector2(0, 22), pos + Vector2(face * 40, -22), Color("#0A0A0A"), 6)
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(8, 8, pale * 30, 10), Color("#C9CDF0"))
	draw_rect(Rect2(8, 8, hp * 30, 10), Color("#2445F5"))
	var keys := "1234567890QWERTYUIO"
	var i := 0
	for n: int in NAMES:
		draw_string(ThemeDB.fallback_font, Vector2(8 + (i % 5) * 128, 34 + (i / 5) * 14), "%s %s %s" % [keys[i], NAMES[n], "ON" if on[n] else "off"], HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("#0A0A0A"))
		i += 1
