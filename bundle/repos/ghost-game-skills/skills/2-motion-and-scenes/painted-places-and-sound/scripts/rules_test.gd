extends SceneTree
# godot --headless -s rules_test.gd      ends in PASS or FAIL
var bad := 0
var seen := 0

func ok(yes: bool, what: String) -> void:
	seen += 1
	if not yes:
		bad += 1
		print("  wrong: ", what)

func _init() -> void:
	var here: String = get_script().resource_path.get_base_dir()
	var R = load(here.path_join("rules.gd"))
	var rows: Array = R.table(here)
	ok(rows.size() == 8, "8 rows in the hour table")
	for r in rows:
		var s := Color(r.shade)
		ok(s.b > s.r and s.s > 0.2, "shade at %s is tinted blue or violet, never grey" % r.hour)
		ok(R.hour_row(rows, r.hour).haze.is_equal_approx(Color(r.haze)) or absf(R.hour_row(rows, r.hour).haze.r - Color(r.haze).r) < 0.01, "the row is itself at %s" % r.hour)
	var before: Dictionary = R.hour_row(rows, 23.99)
	var after: Dictionary = R.hour_row(rows, 0.0)
	ok(absf(before.key.get_luminance() - after.key.get_luminance()) < 0.01, "night wraps into morning")
	ok(R.hour_row(rows, 20.8).moon in [0.0, 1.0], "moon is 0 or 1")
	ok(R.weathered(R.hour_row(rows, 10), "storm").lamps >= 0.6, "a storm lights the lamps")
	ok(R.weathered(R.hour_row(rows, 10), "clear").lamps == 0.0, "a clear noon does not")

	var hero := {"jump": 1.55, "up_speed": 7.0, "run": 3.2, "fall_times": 1.6}
	var room := {"start": 1.0, "ground": [[0.0, 3.0, 0.0], [4.8, 9.0, 0.0]], "ledges": [[5.6, 7.0, 1.2]], "props": [[8.0, 0.0]]}
	ok(R.room_faults(room, hero).is_empty(), "the example room is playable: %s" % [R.room_faults(room, hero)])
	for broken in [["ground", [[0.0, 3.0, 0.0], [6.0, 9.0, 0.0]]], ["ground", [[0.0, 3.0, 0.0], [4.8, 9.0, 2.0]]],
			["ledges", [[5.6, 7.0, 3.0]]], ["props", [[8.0, 0.5]]], ["start", 4.0]]:
		var r2 := room.duplicate(true)
		r2[broken[0]] = broken[1]
		ok(not R.room_faults(r2, hero).is_empty(), "a broken room is refused: %s" % [broken])

	var t := {"push": 1.0, "speed": 0.0, "height": 0.0}
	for i in 90:
		R.tuft_step(t)
	ok(absf(t.push) < 0.02 and t.height > 0.05, "a tuft springs back and grows")

	for startup in [4, 8, 12, 24]:
		for peak in [0.02, 0.05, 0.12, 0.2]:
			var pitch: float = R.swing_pitch(startup)
			var start: float = R.swing_start(100, startup, peak, pitch)
			var heard := -1.0
			for now in range(100, 100 + startup + 1):
				var from: float = R.swing_offset(now, start, 0.5)
				if from >= 0.0:
					heard = now + (peak / pitch - from) * 60.0
					break
			var early: float = 100 + startup - heard
			if start >= 100 or peak / pitch * 60.0 <= startup - 2:
				ok(early >= 1.0 and early <= 3.0, "peak %.2f, startup %d: %.1f steps before the hit" % [peak, startup, early])
			else:
				ok(absf(early - 2.0) < 0.01 or early <= 2.0, "too short a wind-up is not late: %.1f" % early)

	ok(R.footsteps(0.0, 3.0, 2.0) == 3 and R.footsteps(1.2, 1.3, 2.0) == 0, "one step for each half stride")
	var m = R.Tunes.new()
	m.goes_on = {"village": true}
	m.want("village"); m.step(0.0)
	for i in 100:
		m.step(0.1)
	m.want("fight"); m.step(0.0)
	ok(m.now == "fight" and m.at == 0.0, "the fight cuts in at once")
	m.want("village"); m.step(1.0)
	ok(m.now == "fight", "after the last foe the fight tune lingers")
	m.want("fight")
	ok(m.wish == "", "a new wave drops the wish")
	m.want("village"); m.step(2.6)
	ok(m.now == "village" and absf(m.at - 10.0) < 0.2, "the room's tune goes on where it was (%.1f s)" % m.at)
	print("PASS: %d rules" % seen if bad == 0 and seen > 0 else "FAIL: %d of %d" % [bad, seen])
	quit(0 if bad == 0 else 1)
