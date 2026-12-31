extends SceneTree
## godot --headless --path . -s scripts/check.gd     Rows, path and fall numbers. No display needed.
const Swing = preload("res://scripts/swing.gd")
const Shapes = preload("res://scripts/shapes.gd")
const Panel_ = preload("res://scripts/panel.gd")
var bad: Array = []
var checks := 0


func _need(ok: bool, words: String) -> void:
	checks += 1
	if not ok:
		bad.append(words)


func _off(p: Vector2, line: PackedVector2Array) -> float:
	var best := INF
	for i in line.size() - 1:
		best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, line[i], line[i + 1])))
	return best


func _init() -> void:
	var rows := Panel_.rows()
	_need(rows.size() == 6, "six rows")
	for key in ["name", "trail", "weapon", "bits", "status", "line"]:
		var seen := {}
		for r in rows:
			seen[str(r.get(key))] = true
		_need(seen.size() == 6, "%s: six rows must have six different values, got %d" % [key, seen.size()])
	var kinds := {}
	for r in rows:
		kinds[r.big.kind] = true
		_need(r.bright.size() == 4 and r.deep.size() == 4, "%s: four bright and four deep tones" % r.name)
		var dark := Color(r.line).get_luminance()
		_need(Color(r.bright[1]).get_luminance() - dark >= 0.25, "%s: the dark line is too close to the fill" % r.name)
		_need(r.sound.has("idea") and r.sound.has("noise_ms"), "%s: a sound idea" % r.name)
	_need(kinds.size() == 6, "six big forms")
	var by := {}
	for r in rows:
		by[r.name] = float(r.fall)
	_need(by.fire < 0 and by.wind < 0, "sparks rise and leaves do not drop fast")
	_need(by.light == 0.0, "stars hang")
	_need(by.ice > by.earth and by.earth > by.water and by.water > 1.0, "shards, stones, then drops fall hard")

	# The path: between two steps the blade turns. Compare with the real pose at the same time.
	var path := Swing.record(1.0)
	_need(path.size() == 1 + Swing.STEPS * (Swing.SUB + 1), "path samples: %d" % path.size())
	var real := PackedVector2Array()    # the point of the weapon, finely sampled
	for i in 801:
		real.append(Swing.pose(i / 800.0)[1])
	var chords := PackedVector2Array()  # what you get from the steps alone, joined by straight lines
	for i in Swing.STEPS + 1:
		chords.append(Swing.pose(float(i) / Swing.STEPS)[1])
	var worst := 0.0
	for p in path:
		worst = maxf(worst, _off(p[1], real))
	var cut := 0.0
	for p in real:
		cut = maxf(cut, _off(p, chords))
	print("path: the trail samples are %.1f px off the true path at worst; straight lines between steps would be %.1f px off" % [worst, cut])
	_need(worst <= 1.5 and worst < cut, "the trail leaves the true path")
	_need((path[path.size() - 1][1] as Vector2).distance_to(Swing.pose(1.0)[1]) < 0.01, "the head of the trail is the point of the weapon")
	var feet := Panel_.FOE_FEET
	var touch: Vector2 = Swing.pose(1.0)[1]
	_need(Rect2(feet.x - Panel_.FOE_W * 0.7, feet.y - Panel_.FOE_H * 1.3, Panel_.FOE_W * 1.4, Panel_.FOE_H * 1.3).has_point(touch), "the point reaches the foe at contact")
	# a game's own swing: another shoulder, half the height, facing left
	var there := Vector2(500, 300)
	var to := Swing.fit(there, 80.0, -1)
	var samples: Array = []
	for i in Swing.STEPS + 1:
		var p: Array = Swing.pose(float(i) / Swing.STEPS)
		samples.append([to * (p[0] as Vector2), to * (p[1] as Vector2)])
	var own := Swing.from_samples(samples, to)
	var apart := 0.0
	for i in own.size():
		apart = maxf(apart, (own[i][1] as Vector2).distance_to(path[i][1]))
	_need(own.size() == path.size() and apart < 0.01, "a swing recorded at another place and size must give the same trail: %.3f px" % apart)
	_need((samples[0][0] as Vector2).distance_to(there) < Swing.ARM and is_equal_approx(to.y.y, 0.5) and samples[-1][1].x < there.x, "fit: half size, mirrored, at your shoulder")
	_need(Panel_.HERO_H >= Panel_.SIZE.y * 0.5, "close up: the hero is at least half the panel")

	_need(absf(Shapes.pop(0.0)) < 0.01 and absf(Shapes.pop(11.0) - 1.0) < 0.01, "the big form grows from nothing to full in 11 steps")
	var over := 0.0
	for a in 12:
		over = maxf(over, Shapes.pop(a))
	_need(over > 1.03 and over < 1.2, "it goes a little past, then settles: %.2f" % over)
	print("%d checks" % checks)
	print("PASS" if bad.is_empty() and checks > 20 else "FAIL:\n  " + "\n  ".join(bad))
	quit(0 if bad.is_empty() and checks > 20 else 1)
