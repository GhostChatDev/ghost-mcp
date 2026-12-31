# godot --headless --path <skill> -s scripts/check.gd            -> ends in PASS
# godot --headless --path <skill> -s scripts/check.gd -- --break=slide   (any name in BREAKS) -> ends in FAIL
extends SceneTree

const Motion = preload("motion.gd")
const Camera = preload("camera.gd")
const Figure3D = preload("figure3d.gd")
# most travel in one step, body heights: [quiet steps, strike and fall steps]
const CAP := {"hip": [0.10, 0.45], "hand_a": [0.20, 0.68], "hand_b": [0.20, 0.68], "foot_f": [0.25, 0.80],
	"foot_g": [0.25, 0.80], "tip": [0.45, 1.40], "head": [0.14, 0.45]}
const BREAKS := ["slide", "pop", "box", "settle", "smear", "freeze", "late", "squash", "tremble", "linear", "shove", "land", "flash"]
var broken := ""
var bad := 0

func say(name: String, ok: bool, note: String) -> void:
	print(("ok    " if ok else "BAD   ") + name + ": " + note)
	if not ok:
		bad += 1

# idle, run, stop, light (lands), idle, heavy (lands), idle, hurt, idle, drop and land
func play() -> Array:
	var m = Motion.new()
	m.broken = broken
	var out := []
	var plan := [["idle", 30], ["run", 70], ["idle", 30], ["light", 40], ["heavy", 70], ["hurt", 45], ["fall", 70]]
	for leg in plan:
		match leg[0]:
			"run", "idle":
				if m.move != leg[0]:
					m.start(leg[0])
			"light", "heavy":
				m.press(leg[0])
			"hurt":
				m.hurt()
			"fall":
				m.drop(0.6)
		for i in leg[1]:
			var f: Dictionary = m.step()
			f.frozen = m.freeze > 0 and m.s == f.s
			if m.is_blow(f.move):
				f.touch = m.touches(f)
				if f.s == m.contact_step() and f.touch and not m.landed:
					m.hit_landed()
			f.leg = leg[0]
			out.append(f)
	return out

func _init() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--break="):
			broken = a.substr(8)
			if not broken in BREAKS:
				print("FAIL: no such break: ", broken)
				quit(1)
				return
	var frames := play()
	var moves: Dictionary = Motion.new().data.moves

	# 1 planted feet do not move, in 2D and on the 3D figure
	var slide := 0.0
	var slide3 := 0.0
	var fig = Figure3D.new()
	var was := {}
	for i in frames.size():
		var f: Dictionary = frames[i]
		fig.show_frame(f)
		var now := {"foot_f": fig.points.foot_f, "foot_g": fig.points.foot_g}
		for n in 2:
			var key: String = ["foot_f", "foot_g"][n]
			if i > 0 and f.down[n] and frames[i - 1].down[n]:
				if absf(f.j[key].x - frames[i - 1].j[key].x) > 0.01:
					print("    slides: ", f.move, " ", f.s, " ", key, " ", f.j[key].x - frames[i - 1].j[key].x)
				slide = maxf(slide, absf(f.j[key].x - frames[i - 1].j[key].x))
				slide3 = maxf(slide3, Vector2(now[key].x - was[key].x, now[key].z - was[key].z).length())
		was = now
	say("foot slide", slide <= 0.01 and slide3 <= 0.01, "2D %.4f H, 3D %.4f H, limit 0.01" % [slide, slide3])

	# 2 no pops (measured against the figure's own ground point, so running itself is not counted)
	var worst := {}
	var pops := []
	for i in range(1, frames.size()):
		var f: Dictionary = frames[i]
		var g: Dictionary = frames[i - 1]
		var fast: int = int(f.fast or g.fast or f.pop or g.pop or f.smear or g.smear or f.move == "hurt")
		for k in CAP:
			var d: float = ((f.j[k] - f.root) - (g.j[k] - g.root)).length()
			if fast == 0:
				worst[k] = maxf(worst.get(k, 0.0), d)
			if d > CAP[k][fast]:
				pops.append("%s step %d %s %.2f" % [f.move, f.s, k, d])
	say("no pops", pops.is_empty(), "%d over the cap %s; most in quiet steps: hand %.3f, tip %.3f H" %
		[pops.size(), str(pops.slice(0, 3)), worst.hand_a, worst.tip])

	for name in ["light", "heavy"]:
		var m: Dictionary = moves[name]
		var c := int(m.startup)
		var one := frames.filter(func(f): return f.leg == name and f.move == name and not f.frozen)
		var seen := {}
		var blow := []   # the move's own steps, frozen repeats left out
		for f in one:
			if not seen.has(f.s):
				seen[f.s] = true
				blow.append(f)
		# 3 the picture touches on the step the rules hit, not before
		var first := -1
		for f in blow:
			if f.touch:
				first = f.s
				break
		say(name + " contact", first == c, "first touch on step %d, hit box opens on step %d" % [first, c])
		# 4 exactly one smear step, and it is the fastest step of the tip, limbs 1.4 long there
		var smears: Array = blow.filter(func(f): return f.smear).map(func(f): return f.s)
		var fastest := 0
		var most := 0.0
		var longest := 0.0
		for i in range(1, blow.size()):
			var d: float = blow[i].j.tip.distance_to(blow[i - 1].j.tip)
			if d > most:
				most = d
				fastest = blow[i].s
			longest = maxf(longest, blow[i].j.hand_a.distance_to(blow[i].j.elbow_a) / Motion.FORE / (1.2 if blow[i].pop else 1.0))
		say(name + " smear", smears == [c] and fastest == c and absf(longest - 1.4) < 0.01,
			"smear steps %s, fastest tip step %d (%.2f H), longest limb %.2f x" % [str(smears), fastest, most, longest])
		# 5 held pose: one pop step, then still
		var h := int(m.hold)
		var at := c + int(m.active)
		var held: Array = blow.filter(func(f): return f.s > at and f.s < at + h)
		var still := 0.0
		for i in range(1, held.size()):
			still = maxf(still, held[i].j.tip.distance_to(held[i - 1].j.tip))
		var popped: Array = blow.filter(func(f): return f.pop).map(func(f): return f.s)
		say(name + " held pose", popped == [at] and h >= 2 and h <= 4 and still < 0.02,
			"%d steps, pop on %s, then moves %.3f H" % [h, str(popped), still])
		# 6 the weapon hand is outside the head on the wind-up and on contact, so the shape reads
		var hidden: Array = blow.filter(func(f): return (f.s == c or f.s == int(c * 0.6)) and f.j.hand_a.distance_to(f.j.head) < Motion.HEAD_R)
		say(name + " readable", hidden.is_empty(), "weapon hand clear of the head on wind-up and contact")

	# 7 order of the snap in the heavy blow: the step each part has done 90 % of its way
	var hm = Motion.new()
	hm.press("heavy")
	var poses := []
	for i in int(moves.heavy.startup) + 1:
		hm.step()
		poses.append(hm.pose.duplicate())
	var arrive := []
	var c_h := int(moves.heavy.startup)
	var from_i := int(floor(c_h - clampf(c_h * 0.36, 1.1, 4.0)))
	for key in ["fx", "hx", "bend", "ax", "wa"]:
		var a: float = poses[from_i][key]
		var b: float = poses[c_h][key]
		for i in range(from_i, c_h + 1):
			if absf(poses[i][key] - a) >= 0.9 * absf(b - a):
				arrive.append(i)
				break
	var sorted := arrive.duplicate()
	sorted.sort()
	say("feet, hips, chest, arms, tip", arrive == sorted and arrive[0] < arrive[4], "arrive on steps %s" % str(arrive))

	# 8 the settle: after the held pose the lean overshoots once and is at rest 14 steps after the move ends
	for name in ["light", "heavy"]:
		var m: Dictionary = moves[name]
		var from_step := int(m.startup + m.active + m.hold)
		var start := -1
		for i in frames.size():
			if frames[i].leg == name and frames[i].move == name and frames[i].s == from_step:
				start = i
				break
		var rest: float = Motion.new().data.poses.idle.lean
		var late := 0.0
		var signs := []
		var n := int(m.recover - m.hold) + 14
		for i in range(start, start + n + 6):
			var e: float = frames[i].lean - rest
			if i >= start + n:
				late = maxf(late, absf(e))
			if absf(e) > 0.3 and (signs.is_empty() or signs[-1] != signf(e)):
				signs.append(signf(e))
		say(name + " settle", start >= 0 and late < 0.5 and signs.size() >= 2 and signs.size() <= 3,
			"lean changes side %d times, %.2f degrees left at the end" % [signs.size() - 1, late])

	# 9 the house numbers and rules
	var l: Dictionary = moves.light
	var hv: Dictionary = moves.heavy
	say("light 3-4 / 2 / 5", l.startup >= 3 and l.startup <= 4 and l.active == 2 and l.recover == 5, "%d / %d / %d" % [l.startup, l.active, l.recover])
	say("heavy 9-12 / 3 / 16-20", hv.startup >= 9 and hv.startup <= 12 and hv.active == 3 and hv.recover >= 16 and hv.recover <= 20,
		"%d / %d / %d" % [hv.startup, hv.active, hv.recover])
	say("hit stop 3 / 6 / 8", Motion.HIT_STOP.values() == [3, 6, 8], str(Motion.HIT_STOP))
	var r = Motion.new()
	r.press("heavy")
	for i in 14:
		r.step()
	var miss: bool = r.can_act()
	r.landed = true
	say("cancel only on hit", not miss and r.can_act(), "step %d: after a miss %s, after a hit %s" % [r.s, miss, r.can_act()])
	var results := []   # the light blow is free again on step 13; freeze steps must not eat the buffer
	for after in [7, 6]:
		var q = Motion.new()
		q.press("light")
		for i in after:
			q.step()
		q.press("heavy")
		q.freeze = 8
		for i in 20:
			q.step()
		results.append(q.move == "heavy")
	say("buffer 6", results == [true, false], "pressed 6 steps before it is free: %s, 7 steps: %s" % results)
	var d = Motion.new()
	d.hurt()
	var n := 0
	while not d.hurt() and n < 100:
		d.step()
		n += 1
	say("safe after damage", n == 48, "%d steps" % n)
	var run = Motion.new()
	run.start("run")
	run.step()
	say("full speed on step 1", is_equal_approx(run.root.x, Motion.RUN_SPEED), "%.3f H moved" % run.root.x)

	# 10 the camera is still when nothing happens, and comes back after a heavy hit
	var cam = Camera.new()
	var quiet := 0.0
	for i in 60:
		quiet = maxf(quiet, cam.step(0, false).length())
	cam.hit("heavy", Vector2.RIGHT)
	var peak := 0.0
	var last := 0.0
	for i in 40:
		var v: float = cam.step(0, false).length()
		peak = maxf(peak, v)
		if v > 0.05:
			last = i
	say("camera", quiet == 0.0 and peak <= 4.0 and peak > 1.0 and last <= 24, "still %.2f px, heavy hit %.2f px, gone after step %d" % [quiet, peak, last])

	behaviour(frames)
	fig.free()
	print("PASS" if bad == 0 else "FAIL (%d)" % bad)
	quit(0 if bad == 0 else 1)

# What the skill teaches, measured on the frames (not on the constants).
func behaviour(frames: Array) -> void:
	# hit stop: after the contact the same step is shown again and again
	for name in ["light", "heavy"]:
		var c := int(Motion.new().data.moves[name].startup)
		var shown := frames.filter(func(f): return f.leg == name and f.move == name and f.s == c).size()
		var want: int = Motion.HIT_STOP[name] + 1
		say(name + " hit stop applied", shown == want, "contact step shown %d times, want %d" % [shown, want])
	# the head arrives late, a little
	var lag := 0.0
	var low := 1.0
	var high := 1.0
	for f: Dictionary in frames:
		lag = maxf(lag, f.j.head.distance_to(f.j.neck) / (1.2 if f.pop else 1.0))
		low = minf(low, f.squash)
		high = maxf(high, f.squash)
	say("late head", lag > 0.01 and lag <= 0.042, "at most %.3f H behind" % lag)
	say("squash and stretch", low < 0.95 and high > 1.03 and low >= 0.78 and high <= 1.2, "trunk %.2f to %.2f" % [low, high])
	# tremble and creep, on the heavy wind-up and on a long warning
	for c in [10, 40]:
		var m = Motion.new()
		m.broken = broken
		m.add_move("warning", c, 3, 18)
		m.press("warning")
		var lean := []
		for i in c:
			m.step()
			lean.append(m.pose.lean)
		var boundary := int(c - 4 if c > 11 else c - c * 0.36)
		var shaking := 0   # steps before the release where the lean is jerked to and fro (third difference)
		for i in range(3, boundary + 1):
			if absf(lean[i] - 3 * lean[i - 1] + 3 * lean[i - 2] - lean[i - 3]) > 1.5:
				shaking += 1
		var need := 6 if c > 24 else 2
		say("tremble, %d step wind-up" % c, shaking >= need, "%d jerked steps before release, want %d" % [shaking, need])
		if c == 40:
			var idle: float = m.data.poses.idle.lean
			var full: float = m.data.poses.heavy_wind.lean - idle
			var half: float = (lean[18] - idle) / full
			var creeping: float = (lean[26] - lean[22]) / full      # both before the tremble
			say("wind up fast, then creep", half > 0.8 and creeping > 0.0 and creeping < 0.15, "%.0f %% there at half time, then %+.0f %% more" % [half * 100, creeping * 100])
	# the struck answer
	var hurt := frames.filter(func(f): return f.leg == "hurt" and f.move == "hurt")
	var shove: float = frames[frames.find(hurt[0]) - 1].root.x - hurt[0].root.x
	say("struck shove", shove > 0.06 and shove < 0.09, "%.3f H back on the first step" % shove)
	var flashes := hurt.slice(0, 4).map(func(f): return f.flash)
	say("warm flash", flashes == [0.88, 0.62, 0.3, 0.0], str(flashes))
	# the landing beat
	var landing := frames.filter(func(f): return f.move == "land")
	var dip := 0.0
	for f: Dictionary in landing:
		dip = maxf(dip, 0.42 - (f.j.hip.y - f.root.y))
	say("landing beat", not landing.is_empty() and dip > 0.04, "hips sink %.3f H" % dip)
	# another rule system drives the figure: any speed, any turn, the feet stay
	var d = Motion.new()
	d.broken = broken
	d.start("run")
	var x := 0.0
	var slid := 0.0
	var was := {}
	for i in 90:
		x += 0.045 if i < 50 else -0.045
		d.place(x)
		var f: Dictionary = d.step()
		if i > 12 and f.down[0] and was.down[0]:
			slid = maxf(slid, absf(f.j.foot_f.x - was.j.foot_f.x))
		was = f
	say("driven run, forward and back", slid <= 0.01, "planted foot slides %.4f H at 0.045 a step" % slid)
	var t = Motion.new()
	var before: Dictionary = t.step()
	t.turn()
	var after: Dictionary = t.step()
	say("turn keeps the feet", absf(before.j.foot_f.x + after.j.foot_f.x) < 0.001, "%.3f then %.3f, mirrored" % [before.j.foot_f.x, after.j.foot_f.x])
	var g = Motion.new()
	g.start("guard")
	for i in 12:
		g.step()
	say("other poses", absf(g.pose.wa - g.data.poses.guard.wa) < 0.5 and g.can_act() == false, "guard reached, not free while held")
