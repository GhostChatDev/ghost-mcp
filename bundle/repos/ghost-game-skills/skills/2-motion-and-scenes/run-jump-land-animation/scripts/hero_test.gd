extends SceneTree
## Proves hero_pictures.gd: the run is picked by distance at every speed, and every move shows its own row. Says PASS or FAIL. Commands: see there.

const Pictures = preload("hero_pictures.gd")
var bad := 0


func _initialize() -> void:
	_run()


func says(ok: bool, words: String) -> void:
	print(("ok   " if ok else "bad  ") + words)
	bad += 0 if ok else 1


func _run() -> void:
	await process_frame
	var s := Pictures.new()
	root.add_child(s)
	var wide: float = s.sheet.cell[0]
	for speed: float in [120.0, 270.0, 400.0]:
		s.show_move(1.0 / 60.0, Vector2.ZERO, true)
		var walked := 0.0
		var fits := true
		for i in 120:
			s.show_move(1.0 / 60.0, Vector2(speed, 0), true)
			walked += speed / 60.0
			fits = fits and int(s.region_rect.position.x / wide) == int(walked / s.sheet.stride_px * 8.0) % 8
		says(fits, "run at %d px a second: the picture follows the distance" % int(speed))
	var seen: Array[int] = []
	for v: float in [-400.0, -350.0, -300.0, -250.0, -200.0, -20.0, 100.0, 300.0]:
		s.show_move(1.0 / 60.0, Vector2(0, v), false)
		var x := int(s.region_rect.position.x / wide)
		if seen.is_empty() or seen[-1] != x:
			seen.append(x)
	says(seen == [1, 2, 3, 4], "jump: take off, rise, top, fall (%s)" % str(seen))
	s.show_move(1.0 / 60.0, Vector2.ZERO, true)
	says(s.move == "land", "he lands")
	for i in 14:
		s.show_move(1.0 / 60.0, Vector2.ZERO, true)
	says(s.move == "idle", "and stands")
	s.show_move(1.0 / 60.0, Vector2(-270, 0), true)
	says(s.flip_h, "he looks where he goes")
	says(s.point("head").y < -40.0 and s.point("hair").x < s.point("head").x, "the sheet knows where head and hair are")
	print("PASS" if bad == 0 else "FAIL")
	quit(0 if bad == 0 else 1)
