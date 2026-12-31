# Figure motion from pose data. No drawing here: 2D, 3D and the check use this one file.
# Units: body heights (H), x ahead, y up. One step is 1/60 second. The figure always faces +x: to face the
# other way, draw it mirrored and call turn() once, so its feet keep their place on the ground.
extends RefCounted

const HIT_STOP := {"light": 3, "heavy": 6, "finisher": 8}
const BUFFER := 6
const SAFE_AFTER_DAMAGE := 48
const POP := Vector2(1.2, 0.8)
const STRETCH := 1.4
const RUN_SPEED := 0.07   # H per step, full from the first step
const STRIDE := 1.6       # H gone in one run cycle (two steps)
const STANCE := 0.22      # share of the cycle one foot is down
const LEAD := {"feet": 2.4, "hips": 2.0, "chest": 1.2, "head": 1.0, "arms": 0.4, "tip": 0.0}
const PARTS := {"feet": ["fx", "fy", "gx", "gy"], "hips": ["hx", "hy", "lean"], "chest": ["bend", "twist"],
	"head": ["nod", "look"], "arms": ["ax", "ay", "bx", "by"], "tip": ["wa"]}
const THIGH := 0.23
const SHIN := 0.23
const UPPER := 0.17
const FORE := 0.17
const BLADE := 0.34
const HEAD_R := 0.12

var data: Dictionary
var broken := ""          # the check breaks one rule on purpose: see BREAKS in check.gd
var run_speed := RUN_SPEED
var blade := BLADE        # hand to tip, H
var driven := false       # true: another rule system moves the figure (call place() before step())
var gone := 0.0           # distance run, which turns the legs
var root := Vector2.ZERO  # ground point under the figure (y > 0 in the air)
var move := "idle"        # idle, run, fall, land, a blow of moves.json, or any other pose name (guard, jump, roll)
var s := 0                # step inside the move
var life := 0
var freeze := 0
var landed := false       # did this blow touch? Only then may it be cancelled
var safe := 0
var buffer := 0
var buffered := ""
var from := {}            # pose at the start of a blow
var pose := {}            # last pose, before pops and stretch
var melt_off := {}
var melt_left := 0
var melt_all := 1
var feet := []
var spring_t := -1.0
var spring_amp := 0.0
var squash := 1.0
var squash_v := 0.0
var lag := Vector2.ZERO
var lag_v := Vector2.ZERO
var chest_past := []
var fall_v := 0.0
var fall_steps := 0
var hard := 0.0
var trail := []           # the blade, shoulder to hand and tip, on the last steps: the smear is drawn from it
var last_x := 0.0

func _init(path := "") -> void:
	if path == "":
		path = (get_script() as Script).resource_path.get_base_dir() + "/moves.json"
	data = JSON.parse_string(FileAccess.get_file_as_string(path))
	pose = data.poses.idle.duplicate()
	for k in ["fx", "gx"]:
		feet.append({"pos": Vector2(pose[k], 0), "down": true, "t": -1, "from": Vector2.ZERO})

## A blow is any entry of moves.json "moves". "like" names whose wind, hit and end poses it uses.
func is_blow(name := "") -> bool:
	return data.moves.has(name if name != "" else move)

## A blow timed by another rule system, for example a long warning of a foe.
func add_move(name: String, startup: int, active: int, recover: int, like := "heavy") -> void:
	var base: Dictionary = data.moves.get(like, data.moves.heavy).duplicate(true)   # "like" may name poses only
	base.merge({"startup": maxi(startup, 1), "active": maxi(active, 1), "recover": maxi(recover, 1), "like": like}, true)
	base.hold = mini(int(base.hold), int(base.recover))
	data.moves[name] = base

## Put the figure where the rules say it is (x in H, already mirrored if it faces left; y = height).
func place(x: float, y := 0.0) -> void:
	driven = true
	root = Vector2(x, y)

## The figure turns round: mirror what is stored in the world, then melt over at least 8 steps.
func turn() -> void:
	root.x = -root.x
	last_x = -last_x
	for f in feet:
		f.pos.x = -f.pos.x
		f.from.x = -f.from.x
	lag = Vector2.ZERO
	chest_past.clear()
	trail.clear()
	melt_off = {}
	for k in pose:
		melt_off[k] = 0.0
	for pair in [["fx", "gx"], ["fy", "gy"]]:   # the legs swap which one is ahead
		melt_off[pair[0]] = 0.0
	melt_left = 8
	melt_all = 8

func info() -> Dictionary:
	return data.moves.get(move, {})

func contact_step() -> int:   # first step that can hit; steps 0..startup-1 cannot
	return int(info().get("startup", -1))

func total_steps() -> int:
	var m := info()
	return int(m.startup + m.active + m.recover)

func can_act() -> bool:
	if move in ["idle", "run"]:
		return true
	if is_blow():   # cancel only on hit, after the active steps
		return landed and s >= contact_step() + int(info().active)
	return move == "land" and s >= 4

func press(what: String) -> void:
	buffered = what
	buffer = BUFFER

func start(new_move: String, melt := 9) -> void:
	if new_move == "run" and move != "run":
		gone = 0.0
	if is_blow(new_move):
		from = pose.duplicate()   # a blow starts from where the body is: no melt
		melt_left = 0
		landed = false
	else:
		melt_off = {}
		for k in pose:
			melt_off[k] = pose[k] - _goal_of(new_move, k)
		melt_left = melt
		melt_all = max(melt, 1)
	move = new_move
	s = -1

func _goal_of(m: String, k: String) -> float:
	return data.poses[m if data.poses.has(m) else "idle"][k]

func hurt() -> bool:
	if safe > 0:
		return false
	safe = SAFE_AFTER_DAMAGE
	start("hurt", 3)
	for k in ["lean", "bend", "hx", "hy", "nod"]:   # 65 % of the fold is there at once: the freeze picture
		melt_off[k] *= 0.35
	return true

func hit_landed() -> void:
	landed = true
	freeze = 0 if broken == "freeze" else int(HIT_STOP.get(info().weight, 4))

func drop(height: float) -> void:
	root.y = height
	fall_v = 0.0
	fall_steps = 0
	start("fall")
	for f in feet:
		f.down = false
		f.t = -1
		f.pos.y = height

# ---- pose of a blow ----

func _mix(a: Dictionary, b: Dictionary, k: String, t: float) -> float:
	return a[k] + (b[k] - a[k]) * t

# wind-up: quick into the pose, then creep past it, never quite still
func _wound(t: float, boundary: float) -> float:
	var u := clampf((t + 1.0) / (boundary + 1.0), 0.0, 1.0)
	if broken == "linear":
		return 1.07 * u
	return 1.0 - pow(1.0 - minf(u / 0.75, 1.0), 1.7) + 0.07 * maxf(u - 0.75, 0.0) / 0.25

func _blow(step_i: int) -> Dictionary:
	var m := info()
	var c := int(m.startup)
	var a := int(m.active)
	var hold := int(m.hold)
	var like: String = m.get("like", move)
	var wind: Dictionary = data.poses[like + "_wind"]
	var hit: Dictionary = data.poses[like + "_hit"]
	var end: Dictionary = data.poses[like + "_end"]
	var idle: Dictionary = data.poses.idle
	var strike := clampf(c * 0.36, 1.1, 4.0)
	var boundary := c - strike
	var out := {}
	for part in PARTS:
		for k in PARTS[part]:
			if step_i < c:
				if step_i <= boundary:   # eyes and hands are one step ahead of the body
					var ahead := 1.0 if part == "arms" or k == "look" else 0.0
					out[k] = _mix(from, wind, k, _wound(minf(step_i + ahead, boundary), boundary))
				else:                    # snap: feet, hips, chest, arms, tip
					var p := pow(clampf((step_i + LEAD[part] - boundary) / strike, 0.0, 1.0), 1.35)
					var top: float = _mix(from, wind, k, 1.07)
					out[k] = top + (hit[k] - top) * p
					if k in ["fy", "gy"]:
						out[k] = maxf(out[k], 0.0)
			elif step_i < c + a:
				out[k] = _mix(hit, end, k, 1.0 - pow(1.0 - float(step_i - c) / a, 2.4))
			elif step_i < c + a + hold:
				out[k] = end[k]
			else:
				var r := float(step_i - c - a - hold + 1) / (int(m.recover) - hold + 2)
				out[k] = _mix(end, idle, k, smoothstep(0.0, 1.0, r))
	var shake_n := 8 if c > 24 else 3        # a long warning trembles longer
	if c >= 8 and step_i < boundary and step_i >= boundary - shake_n and broken != "tremble":   # before release
		out.ay += sin(2.3 * step_i) * 0.011
		out.lean += sin(1.9 * step_i) * 1.6
	return out

# ---- one step ----

func step() -> Dictionary:
	if freeze > 0:                  # the world is frozen: the buffer does not count down
		freeze -= 1
		return _frame(false, false, false)
	life += 1
	safe = max(safe - 1, 0)
	if buffer > 0:
		if can_act():
			start(buffered)
			buffer = 0
		else:
			buffer -= 1
	s += 1
	var fast := false
	var squash_goal := 1.0
	var idle: Dictionary = data.poses.idle
	if is_blow() and s >= total_steps():
		start("idle", 9)   # free to act; the drawing is still easing home
		s = 0
	if move == "hurt" and s >= 18:
		start("idle")
		s = 0
	var p: Dictionary
	var kind := "blow" if is_blow() else move
	match kind:
		"blow":
			p = _blow(s)
			fast = s <= contact_step() + int(info().active)
			if s == total_steps() - 1:   # settle once, as the body gets home
				spring_t = 0.0
				spring_amp = float(info().spring) / 0.695
		"run":
			p = data.poses.run.duplicate()
			if driven:
				gone += root.x - last_x     # backwards runs the cycle backwards
			else:
				gone += run_speed
				root.x += run_speed
			var phase := gone / STRIDE + 0.035
			if broken == "slide":
				phase *= 0.5   # legs on their own clock: the feet skate
			for side in 2:
				var v := fposmod(phase + side * 0.5, 1.0)
				var front := STRIDE * STANCE / 2.0
				var k: String = "f" if side == 0 else "g"
				if v < STANCE:
					p[k + "x"] = front - STRIDE * v
					p[k + "y"] = 0.0
				else:
					var u := (v - STANCE) / (1.0 - STANCE)
					p[k + "x"] = lerpf(-front, front, u * u * (3 - 2 * u)) - sin(PI * u) * 0.06
					p[k + "y"] = 0.2 * pow(sin(PI * pow(u, 0.72)), 1.25) + 0.002
			var swing := cos(phase * TAU)
			p.ax += 0.05 * swing
			p.bx -= 0.10 * swing
			p.hy -= 0.02 * cos(phase * TAU * 2)
		"fall":
			p = data.poses.fall.duplicate()
			fall_v += 0.0065
			fall_steps += 1
			root.y = maxf(root.y - fall_v, 0.0)
			fast = true
			squash_goal = 1.0 + 0.09 * minf(fall_steps / 14.0, 1.0)
			if root.y == 0.0:
				hard = clampf(0.42 + fall_steps / 24.0 * 0.58, 0.42, 1.0)
				start("land", 2)
				s = 0
				p = idle.duplicate()
		_:
			p = data.poses[move].duplicate() if data.poses.has(move) else idle.duplicate()
	if move == "land":
		var hold_n := roundi(5 * hard)
		var up := roundi(8 + 6 * hard)
		var beat := 0.0 if broken == "land" else _beat(s, hold_n, up)
		var late := _beat(s - 3, hold_n, up)   # arms and head follow 3 steps late
		p.hy -= 0.10 * hard * beat
		p.lean += 10 * hard * beat
		p.ay -= 0.08 * hard * late
		p.wa -= 22 * hard * late
		p.nod += 10 * hard * late
		if s < 7:
			squash_goal = 1.0 - 0.10 * hard
		if s >= 3 + hold_n + up + 3:
			move = "idle"
			s = 0
	if move == "idle":
		var k := 0.5 - 0.5 * cos(TAU * life / 170.0)
		p.hy += 0.004 * k
		p.ay += 0.008 * k
		p.nod -= 1.6 * k
	if melt_left > 0:                # old difference fades over the new goal; feet have their own rule
		var w := float(melt_left - 1) / melt_all
		w = w * w * (3 - 2 * w)
		for key in melt_off:
			if not key in PARTS.feet:
				p[key] += melt_off[key] * w
		melt_left -= 1
	pose = p
	squash_v = (squash_v + (squash_goal - squash) * 0.34) * 0.66
	squash = 1.0 if broken == "squash" else clampf(squash + squash_v, 0.78, 1.20)
	_feet_step(p)
	last_x = root.x
	var smear := is_blow() and (s == contact_step() or (broken == "smear" and s == contact_step() - 1))
	var pop := is_blow() and landed and s == contact_step() + int(info().active)
	return _frame(smear, pop, fast, true)

func _beat(t: int, hold_n: int, up: int) -> float:
	if t < 0:
		return 0.0
	if t < 3:
		return 1.0 - pow(1.0 - (t + 1) / 3.0, 1.6)
	if t < 3 + hold_n:
		return 1.0
	var u := clampf(float(t - 3 - hold_n) / up, 0.0, 1.0)
	return 1.0 - smoothstep(0.0, 1.0, u) - 0.07 * sin(PI * u) * u

# A foot on the ground keeps its place in the world. Too far from where the pose wants it: a 5-step step.
func _feet_step(p: Dictionary) -> void:
	for i in 2:
		var f: Dictionary = feet[i]
		var k: String = "f" if i == 0 else "g"
		var want := Vector2(root.x + p[k + "x"], root.y + maxf(p[k + "y"], 0.0))
		var on_ground: bool = want.y < 0.001
		if broken == "slide" and move != "run":
			f.pos = want
			f.down = on_ground
			continue
		if f.t >= 0:
			f.t += 1
			var u: float = f.t / 5.0
			f.pos = f.from.lerp(want, u) + Vector2(0, 0.045 * sin(PI * u))
			f.down = false
			if f.t >= 5:
				f.t = -1
				f.pos = want
				f.down = on_ground
		elif not on_ground:
			f.pos = want
			f.down = false
		elif f.down:
			var off: float = absf(want.x - f.pos.x)
			if move != "run" and off > 0.075 and (feet[1 - i].t < 0 or off > 0.2):
				f.t = 0
				f.from = f.pos
		elif f.pos.distance_to(want) > 0.12:
			f.t = 0
			f.from = f.pos
		else:
			f.pos = want
			f.down = true

static func _ik(a: Vector2, goal: Vector2, l1: float, l2: float, pole: Vector2) -> Array:
	var d := goal - a
	var r := clampf(d.length(), absf(l1 - l2) + 0.02, 0.995 * (l1 + l2))
	var dir := d.normalized() if d.length() > 0.0001 else Vector2.DOWN
	var x := (r * r + l1 * l1 - l2 * l2) / (2.0 * r)
	var y := sqrt(maxf(l1 * l1 - x * x, 0.0))
	var side := dir.orthogonal()
	if side.dot(pole) < 0:
		side = -side
	return [a + dir * x + side * y, a + dir * r]

static func _up(deg: float) -> Vector2:   # a direction measured from straight up, forward positive
	return Vector2(sin(deg_to_rad(deg)), cos(deg_to_rad(deg)))

func _frame(smear: bool, pop: bool, fast: bool, fresh := false) -> Dictionary:
	var p := pose.duplicate()
	if fresh and spring_t >= 0:
		spring_t += 1.0
		if spring_t > 14:
			spring_t = -1.0
	if spring_t >= 0 and broken != "settle":
		var f := 0.75 * sqrt(1.0 - 0.55 * 0.55)
		var x := spring_amp * exp(-0.55 * 0.75 * spring_t) * sin(f * spring_t) / f
		p.lean -= x
		p.hx -= x * 0.003
	if broken == "settle" and move == "idle" and spring_t >= 0:
		p.lean += 6.0 * sin(life * 0.9)
	if broken == "pop" and move == "idle" and life % 20 == 0:
		p.ax -= 0.3
	var shove := 0.0
	if move == "hurt" and s < 10 and broken != "shove":
		var j := (10 - s) / 10.0
		shove = -0.075 * j * j
	var at := Vector2(root.x + shove, root.y)
	var hip := at + Vector2(p.hx, p.hy)
	var chest := hip + _up(p.lean + p.bend) * 0.20 * squash
	var shoulder := chest + Vector2(0, 0.01)
	if fresh:                                 # the head arrives late
		chest_past.append(chest)
		if chest_past.size() > 3:
			chest_past.pop_front()
		if chest_past.size() == 3:
			var push: Vector2 = chest_past[2] - 2.0 * chest_past[1] + chest_past[0]
			push = push.limit_length(0.05) if push.length() < 0.25 else Vector2.ZERO
			lag_v = (lag_v - lag * 0.26) * 0.60 - push * 0.8
			lag = (lag + lag_v).limit_length(0.034)
	var neck := chest + _up(p.lean + p.bend + p.nod) * 0.21 * squash   # where a head with no weight would be
	var head := neck + (Vector2.ZERO if broken == "late" else lag)
	var hand_a := chest + Vector2(p.ax, p.ay)
	var long := STRETCH if smear else 1.0
	var a := _ik(shoulder, hand_a, UPPER, FORE, Vector2(-0.4, -1))
	var elbow_a: Vector2 = shoulder + (a[0] - shoulder) * long
	hand_a = shoulder + (a[1] - shoulder) * long
	var b := _ik(shoulder, chest + Vector2(p.bx, p.by), UPPER, FORE, Vector2(-0.4, -1))
	var wa := deg_to_rad(p.wa)
	var out := {"hip": hip, "chest": chest, "head": head, "neck": neck, "eye": head + Vector2(0.06, 0.02).rotated(deg_to_rad(p.look)),
		"shoulder": shoulder, "elbow_a": elbow_a, "hand_a": hand_a, "elbow_b": b[0], "hand_b": b[1],
		"tip": hand_a + Vector2(cos(wa), sin(wa)) * blade}
	for i in 2:
		var k: String = "f" if i == 0 else "g"
		var leg := _ik(hip, feet[i].pos, THIGH, SHIN, Vector2(1, 0.15))
		out["knee_" + k] = leg[0]
		out["foot_" + k] = leg[1]
	if pop:                                   # one step: wide and low. Planted feet stay.
		for key in out.keys():
			if not key.begins_with("foot"):
				out[key] = at + (out[key] - at) * POP
	var now := [out.hand_a - out.shoulder, out.tip - out.shoulder]
	if fresh:
		trail.append(now)
		if trail.size() > 3:
			trail.pop_front()
	var flash: float = [0.88, 0.62, 0.30][s] if move == "hurt" and s >= 0 and s < 3 and broken != "flash" else 0.0
	return {"trail": trail.duplicate(), "flash": flash, "j": out, "smear": smear, "pop": pop, "fast": fast, "move": move, "s": s, "root": at,
		"twist": p.twist, "lean": p.lean, "squash": squash, "stretch": long,
		"down": [feet[0].down, feet[1].down], "safe": safe}

# does the blade (hand to tip) touch the hit box of the current blow, at this frame?
func touches(f: Dictionary) -> bool:
	var b: Array = data.moves[f.move].box
	var x: float = b[0] - (0.5 if broken == "box" else 0.0)
	var rect := Rect2(f.root.x + x, f.root.y + b[1], b[2], b[3])
	for i in 9:
		if rect.has_point(f.j.hand_a.lerp(f.j.tip, i / 8.0)):
			return true
	return false
