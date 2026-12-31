extends RefCounted
## Paints the little lamp keeper of the demo and packs her: hero.png and hero.json. Used by demo.gd only.
## Your own game brings its own sheet; look here if you want to see how a pose becomes pixels.

const CELL: Vector2i = Vector2i(112, 72)
const FEET: Vector2 = Vector2(52, 64)        # where the feet stand inside the drawing cell
const RAMPS: Dictionary = {                  # dark to light, shadows lean to blue, lights to yellow
	"cloak": ["17202f", "223a4c", "2f5f66", "4d8f83"], "cape": ["1a1a2e", "24304a", "2c4a62", "3f6f7d"],
	"skin": ["7a3f3c", "b56a50", "e8a878", "ffd9a8"], "boot": ["201823", "3a2a35", "5c4245", "86655a"],
	"scarf": ["5e1f2c", "a03a31", "de6a3a", "ffb057"], "steel": ["4b5a78", "8fa3b8", "d3e2e6", "ffffff"], "wood": ["2a1c20", "4b322c", "76513b", "a67c52"],
	"hair": ["2b1a24", "4f2b2c", "7f4632", "b06d3f"]}
const INK: Color = Color("0f1220")
const SMEAR: Array = ["fff6d8", "ffd27a", "e8893e"]

var _im: Image


func pack(folder: String) -> void:
	var clips := {"idle": {"frames": [], "loop": true}, "run": {"frames": [], "loop": true}, "slash": {"frames": [], "loop": false, "hit": [2, 3]}}
	var pictures: Array = []
	for clip: String in clips:
		for pose: Dictionary in call("_" + clip):
			clips[clip].frames.append(pictures.size())
			pictures.append({"im": paint(pose), "ms": pose.ms})
	# Pack: cut each picture to what is drawn, lay them in rows with 2 px between, remember where the feet are.
	var at := Vector2i(2, 2)
	var row := 0
	var frames: Array = []
	var sheet := Image.create_empty(512, 512, false, Image.FORMAT_RGBA8)
	for p: Dictionary in pictures:
		var box: Rect2i = p.im.get_used_rect()
		if at.x + box.size.x + 2 > sheet.get_width():
			at = Vector2i(2, at.y + row + 2)
			row = 0
		sheet.blit_rect(p.im, box, at)
		frames.append({"x": at.x, "y": at.y, "w": box.size.x, "h": box.size.y, "px": int(FEET.x) - box.position.x, "py": int(FEET.y) - box.position.y, "ms": p.ms})
		at.x += box.size.x + 2
		row = maxi(row, box.size.y)
	sheet.crop(512, at.y + row + 2)
	sheet.save_png(folder.path_join("hero.png"))
	var file := FileAccess.open(folder.path_join("hero.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify({"image": "hero.png", "frames": frames, "clips": clips}, "  "))


# --- poses: all in pixels from the feet, y up is minus ---

func _idle() -> Array:
	var out: Array = []
	for i: int in 6:
		var b := sin(i / 6.0 * TAU)
		out.append({"ms": 133, "hip": Vector2(0, -15 + b * 0.5), "lean": 0.04, "head": Vector2(0.5, b * 0.9), "feet": [Vector2(5, 0), Vector2(-5, 0)],
			"hand": Vector2(10, -18 + b), "blade": 0.6, "back": Vector2(-6, -16 + b), "cape": [Vector2(-9, -14), Vector2(-11 - b, -5)], "tail": Vector2(-11 - b, -21 + b), "blink": i == 5})
	return out


func _run() -> Array:
	var out: Array = []
	for i: int in 8:
		var a := i / 8.0
		var feet: Array = []
		for side: float in [0.0, 0.5]:
			var t := fposmod(a + side, 1.0)
			if t < 0.4:                                      # on the ground: moves straight back, always the same way per frame
				feet.append(Vector2(lerpf(12, -11, t / 0.4), 0))
			else:                                            # in the air: up behind, knee through, reach forward
				var u := (t - 0.4) / 0.6
				feet.append(Vector2(lerpf(-11, 12, smoothstep(0.1, 1.0, u)) - sin(u * PI) * 3.0, -sin(pow(u, 0.75) * PI) * 11.0))
		var swing := cos(a * TAU)
		var bob := -absf(sin((a - 0.12) * TAU)) * 3.0 + 1.0   # low when a foot has just come down, high in between
		out.append({"ms": 75, "hip": Vector2(0, -15 + bob), "lean": 0.34, "head": Vector2(2, bob * 0.3), "feet": feet, "hand": Vector2(5 - swing * 8, -18 + bob - absf(swing) * 2),
			"blade": 2.75 - swing * 0.2, "back": Vector2(1 + swing * 9, -18 + bob), "cape": [Vector2(-13, -19 + bob * 0.5 + sin(a * 2 * TAU - 1.0) * 1.5), Vector2(-22, -16 + sin(a * 2 * TAU - 2.2) * 3.0)],
			"tail": Vector2(-17, -27 + sin(a * 2 * TAU - 1.8) * 2.5), "blink": false})
	return out


func _slash() -> Array:
	var feet := [Vector2(6, 0), Vector2(-7, 0)]
	var wide := [Vector2(15, 0), Vector2(-11, 0)]
	var rest := {"ms": 50, "hip": Vector2(-1, -14), "lean": 0.0, "head": Vector2(0, 0), "feet": feet, "hand": Vector2(4, -22), "blade": -0.9, "back": Vector2(-6, -17), "cape": [Vector2(-9, -14), Vector2(-10, -5)], "tail": Vector2(-10, -20), "blink": false}
	var wind := rest.merged({"ms": 133, "hip": Vector2(-4, -12), "lean": -0.24, "hand": Vector2(-12, -31), "blade": -2.5, "back": Vector2(6, -21), "cape": [Vector2(-8, -12), Vector2(-7, -3)], "tail": Vector2(-7, -18)}, true)
	var cut := rest.merged({"ms": 33, "hip": Vector2(5, -12), "lean": 0.42, "feet": wide, "hand": Vector2(17, -21), "blade": 0.1, "back": Vector2(-8, -19), "cape": [Vector2(-10, -18), Vector2(-20, -17)], "tail": Vector2(-14, -28), "smear": [-2.2, 0.1]}, true)
	var land := cut.merged({"ms": 117, "hip": Vector2(6, -11), "lean": 0.46, "hand": Vector2(18, -13), "blade": 0.36, "cape": [Vector2(-9, -17), Vector2(-20, -21)], "tail": Vector2(-14, -29), "smear": [-0.75, 0.42]}, true)
	var after := land.merged({"ms": 83, "hip": Vector2(4, -12), "lean": 0.3, "hand": Vector2(15, -12), "blade": 0.42, "cape": [Vector2(-5, -15), Vector2(-13, -12)], "tail": Vector2(-10, -20), "smear": null}, true)
	var back := rest.merged({"ms": 100, "lean": 0.08, "hand": Vector2(11, -16), "blade": 0.52, "cape": [Vector2(-7, -13), Vector2(-6, -4)], "tail": Vector2(-7, -17)}, true)
	return [rest, wind, cut, land, after, back]


# --- paint: round limbs with four tones, a dark line where one part lies over another ---

func paint(p: Dictionary) -> Image:
	_im = Image.create_empty(CELL.x, CELL.y, false, Image.FORMAT_RGBA8)
	var hip: Vector2 = p.hip
	var up := Vector2.UP.rotated(p.lean)
	var neck := hip + up * 13.0
	var head: Vector2 = neck + up * 7.0 + p.head
	var c: Array = p.cape
	_limb(p.tail, neck + Vector2(-2, -1), 1.2, 2.4, "scarf")
	_limb(neck + Vector2(-3, 2), c[0], 4.5, 5.5, "cape")
	_limb(c[0], c[1], 5.5, 1.6, "cape")
	_arm(neck + Vector2(0, 3), p.back, "cape")
	_leg(hip, p.feet[1])
	_leg(hip, p.feet[0])
	_limb(hip + Vector2(0, 2), neck + up * -2.0, 6.0, 5.0, "cloak")
	_limb(hip + Vector2(-2, 5), hip + Vector2(3, 5), 4.0, 3.5, "cloak")
	_limb(hip + Vector2(-5, 1), hip + Vector2(5, 0) + up, 1.2, 1.2, "wood")
	_limb(head + Vector2(-2, -1), head + Vector2(-1, -1), 8.5, 8.0, "hair")
	_limb(head + Vector2(2.5, 1), head + Vector2(3.5, 1.5), 5.8, 5.2, "skin")
	_limb(head + Vector2(-3, -5), head + Vector2(6, -5), 4.0, 2.6, "hair")
	_limb(neck + Vector2(-4, 0), neck + Vector2(4, 0), 2.6, 2.6, "scarf")
	for e: float in [3.0, 7.0]:
		var q := (FEET + head + Vector2(e, 0)).floor()
		for y: int in ([1] if p.blink else [0, 1, 2]):
			_im.set_pixelv(Vector2i(q) + Vector2i(0, y), INK)
	if p.get("smear") != null:
		_smear(neck + Vector2(2, 2), p.smear[0], p.smear[1], 35.0)
	var tip: Vector2 = p.hand + Vector2.from_angle(p.blade) * 25.0
	_limb(p.hand + Vector2.from_angle(p.blade) * 4.0, tip, 2.0, 0.9, "steel")
	_limb(p.hand - Vector2.from_angle(p.blade) * 4.0, p.hand + Vector2.from_angle(p.blade) * 3.0, 1.2, 1.2, "wood")
	_arm(neck + Vector2(0, 3), p.hand, "cloak")
	_limb(p.hand, p.hand + Vector2(0.1, 0), 2.6, 2.6, "skin")
	var seen := _im.duplicate() as Image                     # the outline around everything
	for y: int in range(1, CELL.y - 1):
		for x: int in range(1, CELL.x - 1):
			if seen.get_pixel(x, y).a == 0.0 and (seen.get_pixel(x - 1, y).a + seen.get_pixel(x + 1, y).a + seen.get_pixel(x, y - 1).a + seen.get_pixel(x, y + 1).a) > 0.0:
				_im.set_pixel(x, y, INK)
	return _im


func _bend(a: Vector2, b: Vector2, high: float, low: float, side: float) -> Vector2:
	var d := clampf(a.distance_to(b), 0.1, high + low - 0.1)
	return a + (b - a).normalized().rotated(side * acos(clampf((high * high + d * d - low * low) / (2.0 * high * d), -1.0, 1.0))) * high


func _leg(hip: Vector2, foot: Vector2) -> void:
	var ankle := foot + Vector2(0, -3)
	var knee := _bend(hip, ankle, 7.5, 7.5, -1.0)
	_limb(hip, knee, 3.6, 3.0, "boot")
	_limb(knee, ankle, 3.0, 2.4, "boot")
	_limb(ankle + Vector2(0, 0.6), ankle + Vector2(4, 0.8), 2.4, 1.9, "boot")


func _arm(shoulder: Vector2, hand: Vector2, ramp: String) -> void:
	var elbow := _bend(shoulder, hand, 8.0, 8.0, 1.0)
	_limb(shoulder, elbow, 3.2, 2.7, ramp)
	_limb(elbow, hand, 2.7, 2.2, ramp)


func _limb(a: Vector2, b: Vector2, ra: float, rb: float, ramp: String) -> void:
	a += FEET
	b += FEET
	var big := maxf(ra, rb) + 2.0
	var box := Rect2(a, Vector2.ZERO).expand(b).grow(big)
	for y: int in range(maxi(0, int(box.position.y)), mini(CELL.y, int(box.end.y) + 1)):
		for x: int in range(maxi(0, int(box.position.x)), mini(CELL.x, int(box.end.x) + 1)):
			var q := Vector2(x + 0.5, y + 0.5)
			var t := clampf((q - a).dot(b - a) / maxf((b - a).length_squared(), 0.001), 0.0, 1.0)
			var from := (q - a.lerp(b, t)) / lerpf(ra, rb, t)
			var d := from.length()
			if d <= 1.0:
				var light := from.dot(Vector2(-0.5, -0.75)) + sqrt(1.0 - d * d) * 0.42
				_im.set_pixel(x, y, Color(RAMPS[ramp][0 if light < -0.22 else (1 if light < 0.22 else (2 if light < 0.72 else 3))]))
			elif (d - 1.0) * lerpf(ra, rb, t) < 0.9 and ramp != "steel" and _im.get_pixel(x, y).a > 0.0 and big > 4.0:
				_im.set_pixel(x, y, Color(RAMPS[ramp][0]).lerp(INK, 0.5))


func _smear(mid: Vector2, from: float, to: float, reach: float) -> void:      # a crescent: thick where the blade is now, thin behind it
	for y: int in CELL.y:
		for x: int in CELL.x:
			var v := Vector2(x + 0.5, y + 0.5) - FEET - mid
			var t := inverse_lerp(from, to, v.angle())
			var thick := 12.0 * pow(clampf(t, 0.0, 1.0), 1.4)
			var inside := reach - v.length()
			if t >= 0.0 and t <= 1.0 and inside >= 0.0 and inside < thick:
				_im.set_pixel(x, y, Color(SMEAR[2 if inside < 1.6 else (0 if inside < thick * 0.7 else 1)]))
