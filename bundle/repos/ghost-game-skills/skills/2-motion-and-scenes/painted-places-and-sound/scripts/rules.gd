extends RefCounted
# The rules of a painted place and of its sound timing. No pictures here, so a headless test can prove them.

const COLOURS := ["sky", "middle", "low", "glow", "key", "shade", "haze", "cloud", "cloud_shade", "rim", "people", "people_shade"]
const NUMBERS := ["key_power", "shade_power", "sun_height", "stars", "lamps", "moon"]

# ---- the hour table ------------------------------------------------------------------------------
static func table(folder: String) -> Array:
	return JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("hours.json")))

static func _lin(v: float) -> float:
	return v / 12.92 if v <= 0.04045 else pow((v + 0.055) / 1.055, 2.4)

static func _srgb(v: float) -> float:
	v = clampf(v, 0.0, 1.0)
	return v * 12.92 if v <= 0.0031308 else 1.055 * pow(v, 1.0 / 2.4) - 0.055

static func to_oklab(c: Color) -> Vector3:
	var r := _lin(c.r); var g := _lin(c.g); var b := _lin(c.b)
	var l := pow(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 1.0 / 3.0)
	var m := pow(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 1.0 / 3.0)
	var s := pow(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b, 1.0 / 3.0)
	return Vector3(0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
		1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
		0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)

static func from_oklab(v: Vector3) -> Color:
	var l := pow(v.x + 0.3963377774 * v.y + 0.2158037573 * v.z, 3.0)
	var m := pow(v.x - 0.1055613458 * v.y - 0.0638541728 * v.z, 3.0)
	var s := pow(v.x - 0.0894841775 * v.y - 1.2914855480 * v.z, 3.0)
	return Color(_srgb(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
		_srgb(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
		_srgb(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s))

# Colours blend in OKLab (no mud between orange and blue), numbers in a straight line, moon is 0 or 1.
static func hour_row(rows: Array, hour: float) -> Dictionary:
	hour = fposmod(hour, 24.0)
	var a: Dictionary = rows[rows.size() - 1]
	var b: Dictionary = rows[0]
	var from := float(a.hour) - 24.0
	var to := float(b.hour)
	for i in rows.size():
		if float(rows[i].hour) <= hour:
			a = rows[i]; from = float(a.hour)
			b = rows[(i + 1) % rows.size()]
			to = float(b.hour) if i + 1 < rows.size() else float(b.hour) + 24.0
	var t := clampf((hour - from) / maxf(to - from, 0.001), 0.0, 1.0)
	var out := {"hour": hour}
	for k in COLOURS:
		out[k] = from_oklab(to_oklab(Color(a[k])).lerp(to_oklab(Color(b[k])), t))
	for k in NUMBERS:
		out[k] = lerpf(float(a[k]), float(b[k]), t)
	out.moon = roundf(out.moon)
	return out

# ---- weather by one word ----------------------------------------------------------------------------
# haze added, sky closed 0..1, wind added, what falls, and the colour the light is pulled to.
const WEATHERS := {
	"clear": {"haze": 0.0, "closed": 0.0, "wind": 0.0, "falls": "", "pull": ""},
	"haze": {"haze": 0.18, "closed": 0.1, "wind": 0.0, "falls": "", "pull": ""},
	"fog": {"haze": 0.42, "closed": 0.35, "wind": 0.0, "falls": "", "pull": ""},
	"pollen": {"haze": 0.0, "closed": 0.0, "wind": 0.0, "falls": "pollen", "pull": ""},
	"leaves": {"haze": 0.0, "closed": 0.0, "wind": 0.15, "falls": "leaves", "pull": ""},
	"fireflies": {"haze": 0.0, "closed": 0.0, "wind": 0.0, "falls": "fireflies", "pull": ""},
	"rain": {"haze": 0.16, "closed": 0.85, "wind": 0.1, "falls": "rain", "pull": "6ea1ae"},
	"storm": {"haze": 0.20, "closed": 1.0, "wind": 0.45, "falls": "rain", "pull": "6ea1ae"},
	"snow": {"haze": 0.1, "closed": 0.6, "wind": 0.0, "falls": "snow", "pull": "d7d3f0"},
}

static func weathered(row: Dictionary, word: String) -> Dictionary:
	if not WEATHERS.has(word):
		push_warning("unknown weather '%s', using clear" % word)
		word = "clear"
	var w: Dictionary = WEATHERS[word]
	var out := row.duplicate()
	out.closed = w.closed; out.haze_more = w.haze; out.wind = 0.3 + w.wind; out.falls = w.falls
	if w.pull != "":
		var to := Color(w.pull)
		for k in ["key", "shade", "haze", "people", "people_shade"]:
			var c: Color = out[k]
			var dim: float = c.get_luminance() / maxf(to.get_luminance(), 0.01)
			out[k] = c.lerp(Color(to.r * dim, to.g * dim, to.b * dim), 0.6 * w.closed)
		out.key_power *= 1.0 - 0.3 * w.closed
		out.stars *= 1.0 - w.closed
	out.lamps = maxf(out.lamps, 0.62 * w.closed)
	return out

# One gust function for grass, cloth, leaves and hanging things, so the picture has one air.
static func gust(x: float, t: float) -> float:
	return (sin(0.0021 * x - 1.3 * t) + 0.6 * sin(0.0047 * x - 2.1 * t + 1.7) + 0.35 * sin(0.0113 * x - 3.4 * t + 0.6)) * 0.52

# ---- a room from the hero's jump -----------------------------------------------------------------
# All in body heights (H = the hero's). ground = [[from_x, to_x, height]], ledges the same, props = [[x, foot_height]].
static func jump_reach(hero: Dictionary) -> float:
	var up_time: float = 2.0 * hero.jump / hero.up_speed          # even slowing on the way up
	var down_time: float = up_time / sqrt(hero.fall_times)  # falls harder than it rises
	return hero.run * (up_time + down_time)

static func room_faults(room: Dictionary, hero: Dictionary) -> Array:
	var faults := []
	var ground: Array = room.ground
	var max_hole := minf(2.6, 0.85 * jump_reach(hero))   # also what the run speed really carries
	var max_wall: float = hero.jump * 0.97
	var started := false
	for g in ground:
		if room.start >= g[0] and room.start <= g[1]:
			started = true
	if not started:
		faults.append("the hero starts over a hole")
	for i in range(1, ground.size()):
		var gap: float = ground[i][0] - ground[i - 1][1]
		if gap > max_hole:
			faults.append("hole of %.2f H, at most %.2f" % [gap, max_hole])
		elif gap > 0.001 and gap < 40.0 / 240.0:
			faults.append("crack of %.2f H, close it" % gap)
		var wall: float = absf(ground[i][2] - ground[i - 1][2])
		if wall > max_wall:
			faults.append("wall of %.2f H, at most %.2f" % [wall, max_wall])
	for l in room.ledges:
		var reachable := false
		for under in ground + room.ledges:
			var aside: float = maxf(under[0] - l[1], l[0] - under[1])
			if under != l and aside <= 300.0 / 240.0 and l[2] - under[2] <= max_wall and l[2] - under[2] > -4.0:
				reachable = true
		if not reachable:
			faults.append("ledge at x %.1f cannot be reached" % l[0])
	for p in room.props:
		var held := false
		for g in ground + room.ledges:
			if p[0] >= g[0] and p[0] <= g[1] and absf(p[1] - g[2]) <= 26.0 / 240.0:
				held = true
		if not held:
			faults.append("prop at x %.1f floats" % p[0])
	return faults

# ---- ground that answers -----------------------------------------------------------------------
# One step of one tuft. push is -1..1, a walker sets it, the spring brings it back. Height grows again.
static func tuft_step(t: Dictionary) -> void:
	t.speed = (t.speed - t.push * 0.10) * 0.86
	t.push += t.speed
	t.height = minf(1.0, t.height + 0.0009)

# ---- sound that is tied to the picture -------------------------------------------------------------
const STEP := 1.0 / 60.0

# Where a swing sound must start, in steps (may be before now: then start partway in).
static func swing_start(now: int, startup: int, peak_seconds: float, pitch: float, late := 0.0) -> float:
	return now + startup + late - 2.0 - peak_seconds / pitch / STEP

static func swing_pitch(startup: int) -> float:
	return clampf(pow(8.0 / maxf(startup, 1.0), 0.15), 0.85, 1.2)

# What to do on this step with a waiting sound: -1 = not yet or over, else the second to start from.
static func swing_offset(now: int, start: float, length: float) -> float:
	if now < ceili(start):
		return -1.0
	var from := (now - start) * STEP
	return from if from < length else -1.0

# Footsteps from distance really walked: one for each half stride, the feet take turns.
static func footsteps(walked_before: float, walked_after: float, stride: float) -> int:
	return int(walked_after / (stride / 2.0)) - int(walked_before / (stride / 2.0))

# Music that follows: a tune that "goes on" resumes where it was; after a fight it waits 2.5 s first.
class Tunes:
	var kept := {}
	var now := ""
	var at := 0.0
	var wish := ""
	var wait := 0.0
	var goes_on := {}
	var lengths := {}
	func want(tune: String) -> void:
		if tune == now:
			wish = ""
			return
		wish = tune
		wait = 2.5 if now == "fight" and goes_on.get(tune, false) else 0.0
	func step(delta: float) -> void:
		at = fposmod(at + delta, lengths.get(now, 3600.0))
		if wish == "":
			return
		wait -= delta
		if wait <= 0.0:
			kept[now] = at
			now = wish
			at = kept.get(now, 0.0) if goes_on.get(now, false) else 0.0
			wish = ""
