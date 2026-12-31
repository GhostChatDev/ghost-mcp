extends RefCounted
## The rules that are only numbers: no nodes, no input, no pictures. Every one is used by duel.gd or yard.gd, or checked by test.gd.

const UP := 1
const LEFT := 2
const RIGHT := 4
const ATTACK := 8
const GUARD := 16
const ROLL := 32
const STOP_MOST := 30
const COMBO_AT := 10        # from this many hits in a chain the stop is capped
const REPEL_HZ: Array[float] = [587.3, 659.3, 784.0, 880.0, 1046.5, 1174.7]   # D E G A C D: use your music's own scale


static func book(path: String = "res://duel/moves.json") -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


static func weight_no(weight: String) -> int:
	return ["light", "mid", "heavy", "finisher"].find(weight)


## One clock for everybody. Two stops never add: the longer one wins. Slow motion counts only steps that are not stopped.
class Clock extends RefCounted:
	var stopped := 0
	var slowed := 0
	var speed := 1.0
	var _part := 0.0

	func freeze(n: int) -> void:
		stopped = maxi(stopped, mini(n, STOP_MOST))

	func slow(n: int, to: float) -> void:
		slowed = n
		speed = to

	## True: the world runs in this step.
	func tick() -> bool:
		if stopped > 0:
			stopped -= 1
			return false
		if slowed <= 0:
			return true
		slowed -= 1
		_part += speed
		if _part < 1.0:
			return false
		_part -= 1.0
		return true


## A press is kept for a while. It only ages while the world runs, so hit stop never eats it.
class Presses extends RefCounted:
	var left := {}
	var before := 0

	func read(bits: int, keep_attack: int, keep_other: int) -> void:
		for bit: int in [UP, ATTACK, GUARD, ROLL]:
			if bits & bit and not before & bit:
				left[bit] = (keep_attack if bit == ATTACK else keep_other) + 1
		before = bits

	func age() -> void:
		for bit: int in left:
			left[bit] = maxi(left[bit] - 1, 0)

	func has(bit: int) -> bool:
		return left.get(bit, 0) > 0

	func take(bit: int) -> void:
		left[bit] = 0


## Balance is counted as points LOST. Full means broken.
class Balance extends RefCounted:
	var most := 100.0
	var back := 10.0       # points a second that come back
	var waits := 60        # quiet steps before they begin to
	var low := 0.5         # part of `back` that is left with no health
	var lost := 0.0
	var _wait := 0

	static func make(n: Dictionary, scale: float = 1.0) -> Balance:
		var b := Balance.new()
		b.most = n.most * scale
		b.back = n.back
		b.waits = int(n.waits)
		b.low = n.low
		return b

	func add(much: float) -> bool:
		if much <= 0.0:
			return false
		lost = minf(lost + much, most)
		_wait = waits
		return lost >= most

	func step(health_part: float, rate: float) -> void:
		if _wait > 0:
			_wait -= 1
		else:
			lost = maxf(lost - back / 60.0 * lerpf(low, 1.0, health_part) * rate, 0.0)


## The repel window of a press that is number `again` in a hurry (0 is the first).
static func window(windows: Array, again: int, way_window: float) -> int:
	return roundi(float(windows[mini(again, windows.size() - 1)]) * way_window)


## Stop of a contact. In a long chain it is capped so that crowds stay fluid.
static func stop_for(weights: Dictionary, weight: String, combo: int) -> int:
	var n := int(weights[weight].stop)
	return mini(n, 5 if weight == "finisher" else 2) if combo >= COMBO_AT else n


## One table for how hard it is. Falls are the only hidden help: the foe's balance shrinks, later the damage too.
static func hardness(ways: Dictionary, way: String, falls: int) -> Dictionary:
	var h: Dictionary = ways[way].duplicate()
	h.balance = maxf(1.0 - 0.14 * falls, 0.5) * (0.6 if way == "story" else 1.0)
	h.damage = float(h.damage) * maxf(1.0 - 0.12 * maxi(falls - 2, 0), 0.45)
	return h


## A row that fits the distance. Never the same one three times running, never two special rows in a row.
static func choose_row(rows: Array, blows: Dictionary, far: float, last: Array, warned: bool, dice: RandomNumberGenerator) -> Dictionary:
	var fit: Array = []
	var all := 0.0
	for r: Dictionary in rows:
		if far < float(r.get("from", 0.0)) or far > float(r.get("to", 1.35)):
			continue
		if rows.size() > 1 and last.size() >= 2 and last[-1] == r.id and last[-2] == r.id:
			continue
		if warned and special(r, blows):
			continue
		fit.append(r)
		all += float(r.often)
	var at := dice.randf() * all
	for r: Dictionary in fit:
		at -= float(r.often)
		if at <= 0.0:
			return r
	return {} if fit.is_empty() else fit[-1]


static func special(row: Dictionary, blows: Dictionary) -> bool:
	return row.blows.any(func(b: String) -> bool: return blows[b].kind != "plain")


## The referee of a crowd. foes: [{id, far, waited (steps), on_screen, turn (steps it has had it, -1 none)}].
## since_last: steps since the last turn was given. Gives the id that gets a turn now, or -1.
static func give_turn(foes: Array, most: int, gap: int, since_last: int, dice: RandomNumberGenerator) -> int:
	var busy := foes.filter(func(f: Dictionary) -> bool: return f.turn >= 0).size()
	if busy >= most or since_last < gap:
		return -1
	var best := -1
	var best_score := -INF
	for f: Dictionary in foes:
		if f.turn >= 0 or not f.on_screen:
			continue
		var score: float = f.waited / 60.0 - f.far + dice.randf() * 0.5
		if score > best_score:
			best = f.id
			best_score = score
	return best


## Juggle: give the height you want, get the launch speed (H a step). g is in H a step, each step.
static func launch_speed(height: float, g: float = 0.22 / 26.0) -> float:
	return g * (1.0 + sqrt(1.0 + 8.0 * height / g)) / 2.0


## The lift of the next juggle hit: each air point already used takes 8 %.
static func lift_height(lifts: float, pop: float, flying: bool, used: int, weight_factor: float = 1.0) -> float:
	return (maxf(pop, lifts / 2.0) if flying else lifts) * pow(0.92, used) * weight_factor


## Camera shake in pixels of a 180-line picture. trauma 0..1, kick is the sprung push along the blow, most 4 px.
static func shake(trauma: float, kick: Vector2, clock: int, most: float = 4.0) -> Vector2:
	var power := most * trauma * (0.4 + 0.6 * trauma) * (1.0 - minf(kick.length() / most, 1.0))
	var wave := func(a: float) -> float: return 0.6 * sin(clock * 0.61 + a * 2.4) + 0.4 * sin(clock * 1.07 + a * 4.1)
	return (kick + Vector2(wave.call(0.0), wave.call(1.0)) * power).limit_length(most)


## Three warnings by ear: thrust rises, sweep is three falling taps, grab is a low falling growl. 16-bit mono.
static func warning_sound(kind: String, rate: int = 22050) -> PackedByteArray:
	var long := 0.62 if kind == "thrust" else 0.8 if kind == "grab" else 0.45
	var out := PackedByteArray()
	out.resize(int(long * rate) * 2)
	var phase := 0.0
	for i in out.size() / 2:
		var t := float(i) / rate
		var u := t / long
		var hz: float = lerpf(98.0, 196.0, u) if kind == "thrust" else lerpf(73.0, 55.0, u) if kind == "grab" else [660.0, 520.0, 400.0][mini(int(u * 3.0), 2)]
		phase += hz / rate
		var saw := 2.0 * fposmod(phase, 1.0) - 1.0
		var v := saw * minf(u * 8.0, 1.0) if kind == "thrust" else signf(saw) * 0.5 + sin(t * 190.0) * 0.4 if kind == "grab" else sin(phase * TAU) * exp(-fposmod(u * 3.0, 1.0) * 5.0)
		out.encode_s16(i * 2, int(clampf(v, -1.0, 1.0) * 9000.0 * (1.0 - u * u * u)))
	return out
