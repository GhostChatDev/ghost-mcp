extends RefCounted
const DuelHero = preload("hero.gd")
const DuelRules = preload("rules.gd")
## One hero against one duelist. step(bits) once a physics step; read `events` afterwards and clear it.

const TURNS_UNTIL := 9        # it turns to the hero only until this many steps before contact
const STEPS_IN := 7           # in the last steps it closes in, at most `comes` H
const ROOM := 0.95            # blades need room

var book: Dictionary
var f: Dictionary             # the duelist's page of moves.json
var hard: Dictionary
var clock := DuelRules.Clock.new()
var hero: DuelHero
var dice := RandomNumberGenerator.new()
var balance: DuelRules.Balance
var events: Array = []
var time := 0
var x := 8.0
var face := -1
var hp := 300.0
var seals := 2
var st := "walk"              # walk warn open ward kneel stumble rise done
var t := 0
var row: Array = []           # blows of the row that runs: {id, at, i, last, done}
var row_name := ""
var row_t := 0
var row_open := 40
var rest := 60
var rung := 0                 # repels in a row
var strokes := 0
var strokes_left := 0
var until := 2
var lets := 0
var last_rows: Array = []
var warned := false
var near_grab := false
var stay := 0


func _init(rules: Dictionary, which: String = "gatekeeper", way: String = "duel", seed_: int = 1, falls: int = 0) -> void:
	book = rules
	f = book.foes[which]
	hard = DuelRules.hardness(book.ways, way, falls)
	dice.seed = seed_
	hero = DuelHero.new(book, hard)
	balance = DuelRules.Balance.make(f.balance, hard.balance)
	hp = f.health
	seals = int(f.seals)
	until = _between("wards")


func over() -> String:
	return "won" if st == "done" else "lost" if hero.st == "down" else ""


func far() -> float:
	return absf(hero.x - x)


func say(what: String, more: Dictionary = {}) -> void:
	more.what = what
	events.append(more)


## The next blow that has not landed yet, as a watcher may know it: {kind, in, i, id, warn}. Empty: none comes.
func coming() -> Dictionary:
	if st != "warn":
		return {}
	for b: Dictionary in row:
		if not b.done and row_t <= b.at:
			return {"kind": f.blows[b.id].kind, "in": b.at - row_t, "i": b.i, "id": b, "seen": row_t - b.shown, "warn": b.at - b.shown}
	return {}


func step(bits: int) -> void:
	if st == "done":          # the ending still plays: the freeze, the slow steps, the hero finishing his stroke
		t += 1
		hero.reads(0)
		if clock.tick():
			hero.step(0, x)
		return
	if over() != "":
		return
	time += 1
	hero.reads(bits)
	if not clock.tick():
		return
	hero.step(bits, x)
	_foe()
	_hero_hits()


func _between(word: String) -> int:
	return dice.randi_range(int(f[word][0]), int(f[word][1]))


func _go(to: String) -> void:
	st = to
	t = 0


func _rests() -> void:
	rest = roundi(_between("rest") * hard.pace)
	_go("walk")


func _foe() -> void:
	t += 1
	strokes_left = maxi(strokes_left - 1, 0)
	if strokes_left == 0 and st != "ward":
		strokes = 0
	balance.step(hp / float(f.health), 1.0 if st in ["walk", "ward"] else 0.4)
	match st:
		"walk": _walks()
		"warn": _strikes()
		"open":
			if t >= row_open:
				_rests()
		"ward":
			if strokes >= until and t >= 3 and not f.answers.is_empty():
				_begin(f.answers[dice.randi() % f.answers.size()])
			elif t >= 13:
				rest = mini(rest, 24)
				_go("walk")
		"stumble":
			if t >= 54:
				_rests()
		"kneel":
			if stay > 0:
				stay -= 1
				if stay == 0:
					_stroke_lands()
			elif t >= int(f.kneels):
				balance.lost = balance.most * 0.5
				rest = 20
				_go("walk")
		"rise":
			if far() < 1.35 and t > 40:
				hero.x = clampf(hero.x + signf(hero.x - x) * 0.022, hero.lo, hero.hi)
			if t >= 92:
				_go("walk")
				rest = 20
	if st in ["walk", "warn", "open", "ward"] and far() < ROOM and hero.y == 0.0 and hero.st != "roll":
		var off := -signf(hero.x - x) if hero.x != x else 1.0
		var give := minf(ROOM - far(), 0.03)
		var want := x + off * give
		x = clampf(want, hero.lo + 0.3, hero.hi - 0.3)
		hero.x = clampf(hero.x - off * (give if want != x else 0.0), hero.lo, hero.hi)   # its back is at the wall


func _walks() -> void:
	face = 1 if hero.x > x else -1
	rest -= 1
	var want: float = f.keeps if rest <= 0 else f.waits_at
	if absf(far() - want) > 0.06:
		x = clampf(x + face * clampf((far() - want) * 5.0, -0.7, 1.0) * float(f.walk), hero.lo + 0.3, hero.hi - 0.3)
	if rest <= 0 and hero.st != "final":
		var next := DuelRules.choose_row(f.rows, f.blows, far(), last_rows, warned, dice)
		if not next.is_empty():
			_begin(next)


func _begin(r: Dictionary) -> void:
	row.clear()
	row_name = r.id
	var at := roundi(r.warn * hard.pace)
	for i in r.blows.size():
		if i > 0:
			at += roundi(r.beats[i - 1] * hard.pace)
		row.append({"id": r.blows[i], "at": at, "i": i, "last": i == r.blows.size() - 1, "done": false, "shown": 0})
	row_t = 0
	row_open = int(r.open)
	lets = 0
	strokes = 0
	until = _between("wards")
	warned = DuelRules.special(r, f.blows)
	last_rows.append(r.id)
	if last_rows.size() > 2:
		last_rows.pop_front()
	face = 1 if hero.x > x else -1
	_go("warn")
	_shows(row[0])


func _shows(b: Dictionary) -> void:
	b.shown = row_t
	near_grab = far() < 1.8
	say("warn", {"kind": f.blows[b.id].kind, "steps": b.at - row_t})


func _strikes() -> void:
	row_t += 1
	var i := 0
	while i < row.size() and row[i].done:
		i += 1
	if i == row.size():
		_go("open")
		return
	var b: Dictionary = row[i]
	var blow: Dictionary = f.blows[b.id]
	var before: int = b.at - row_t
	if before > TURNS_UNTIL:
		face = 1 if hero.x > x else -1
	if before > 0 and before <= STEPS_IN:
		var room: float = (hero.x - x) * face - float(blow.reach) * 0.72
		var most: float = float(blow.get("comes", 0.4)) / STEPS_IN
		x = clampf(x + face * clampf(room / before, -0.4 * most, most), hero.lo + 0.3, hero.hi - 0.3)
	if before > 0:
		return
	var front := (hero.x - x) * face
	var in_box := front >= -0.4 and front <= float(blow.reach)
	var got := ""
	if blow.kind == "thrust" and hero.st == "roll" and hero.t <= 15 and hero.roll_dir == -face and front < 2.8:
		b.done = true
		_answered("thrust")
		return
	if in_box:
		got = hero.takes(blow.kind, DuelRules.weight_no(blow.weight), blow.damage, x, f.get("teacher", false))
	if got != "" and got != "dodge" and got != "air":
		b.done = true
		_contact(b, blow, got)
		if st != "warn":
			return
	elif before <= -int(blow.active) + 1:
		b.done = true
		if blow.kind == "grab" and near_grab and not in_box:
			_answered("grab")
			return
		if blow.kind == "sweep" and got == "air" and hero.presses.has(DuelRules.UP):
			hero.presses.take(DuelRules.UP)
			hero.vy = DuelHero.JUMP_V * 0.62
			_answered("sweep")
			return
	if b.done:
		if b.i + 1 < row.size():
			_shows(row[b.i + 1])
		else:
			_go("open")


func _contact(b: Dictionary, blow: Dictionary, got: String) -> void:
	if got == "repel":
		rung += 1
		var last: bool = b.last and hero.chain >= 2
		clock.freeze(8 if last else 5)
		say("repel", {"chain": hero.chain, "last": last, "weight": blow.weight})
		if f.get("teacher", false) and rung >= int(f.teaches):
			_breaks()
			say("taught")
		elif balance.add(f.takes.repel[DuelRules.weight_no(blow.weight)]):
			_breaks()
	else:
		rung = 0
		clock.freeze(mini(int(book.weights[blow.weight].stop), 3) if got == "block" else int(book.weights[blow.weight].stop))
		say(got, {"weight": blow.weight, "kind": blow.kind})


## The right answer to a warning: on the weapon of a thrust, off the head after a sweep, away from a grab.
func _answered(what: String) -> void:
	clock.freeze(8)
	say("answered", {"kind": what})
	if balance.add(f.takes[what]):
		_breaks()
	else:
		_go("stumble")


func _breaks() -> void:
	row.clear()
	_go("kneel")
	stay = 0
	clock.freeze(8)
	say("kneel")


func _hero_hits() -> void:
	var m := hero.live()
	if st == "kneel":
		if stay == 0 and hero.st in ["free", "attack"] and (hero.presses.has(DuelRules.ATTACK) or not m.is_empty()) and far() <= 1.7:
			hero.presses.take(DuelRules.ATTACK)
			hero.face = 1 if x > hero.x else -1
			hero.x = x - hero.face * 0.62
			hero.go("final", 44)
			stay = 14
		return
	if m.is_empty() or st in ["rise", "done"]:
		return
	var front := (x - hero.x) * hero.face
	if front < -0.05 or front > float(m.reach) + 0.25 or hero.y > 1.0:
		return
	hero.done = true
	hero.connected = true
	var in_front := face == (1 if hero.x > x else -1)
	if st in ["walk", "ward"] and in_front:
		strokes += 1
		strokes_left = 46
		clock.freeze(mini(int(book.weights[m.weight].stop), 3))
		say("ward", {"bright": strokes >= until})
		_go("ward")
		if balance.add(float(m.damage) * f.takes.ward):
			_breaks()
		return
	hp = maxf(hp - float(m.damage), 1.0)       # health never ends a duel
	clock.freeze(int(book.weights[m.weight].stop))
	say("struck", {"weight": m.weight, "damage": m.damage})
	if balance.add(float(m.damage) * f.takes.hit):
		_breaks()
	elif st in ["open", "stumble"]:
		lets += 1
		if lets >= int(f.lets):
			rest = 16
			_go("walk")


func _stroke_lands() -> void:
	seals -= 1
	clock.freeze(16)
	clock.slow(26, 0.5)
	say("final", {"left": seals})
	if seals <= 0:
		_go("done")
		return
	hp = f.health
	balance.lost = 0.0
	last_rows.clear()
	_go("rise")
