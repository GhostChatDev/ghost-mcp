extends SceneTree
const DuelBot = preload("bots.gd")
const Duel = preload("duel.gd")
const DuelRules = preload("rules.gd")
const Yard = preload("yard.gd")
## godot --headless --path . -s duel/test.gd      ends in PASS or FAIL

var bad: Array[String] = []
var checks := 0


func ok(yes: bool, what: String) -> void:
	checks += 1
	if not yes:
		bad.append(what)


func _init() -> void:
	var book := DuelRules.book()
	rules(book)
	crowd(book)
	teacher(book)
	duels(book)
	contacts(book)
	for line in bad:
		print("  wrong: ", line)
	print("PASS: %d checks" % checks if bad.is_empty() else "FAIL: %d of %d checks" % [bad.size(), checks])
	quit(0 if bad.is_empty() else 1)


func rules(book: Dictionary) -> void:
	var c := DuelRules.Clock.new()
	c.freeze(4)
	c.freeze(2)
	var ran := 0
	for i in 6:
		ran += int(c.tick())
	ok(ran == 2, "two stops must not add: 4 and 2 stop 4 steps")
	c.freeze(99)
	ok(c.stopped == 30, "a stop is at most 30")
	c = DuelRules.Clock.new()
	c.freeze(16)
	c.slow(26, 0.5)
	ran = 0
	for i in 42:
		ran += int(c.tick())
	ok(ran == 13, "16 stopped, then 26 at half speed")
	var p := DuelRules.Presses.new()
	p.read(DuelRules.ATTACK, 10, 9)
	for i in 30:
		p.read(0, 10, 9)       # stopped steps: read, never age
	ok(p.has(DuelRules.ATTACK), "hit stop must not eat a press")
	for i in 11:
		p.age()
	ok(not p.has(DuelRules.ATTACK), "a press dies after 10 running steps")
	var w: Array = book.hero.window
	ok(DuelRules.window(w, 0, 1.0) == 10 and DuelRules.window(w, 1, 1.0) == 7 and DuelRules.window(w, 2, 1.0) == 4 and DuelRules.window(w, 9, 2.4) == 0, "window 10 7 4 0")
	ok(DuelRules.window(w, 0, 1.6) == 16 and DuelRules.window(w, 0, 2.4) == 24, "window 16 and 24 on the easier ways")
	ok(DuelRules.stop_for(book.weights, "heavy", 3) == 6 and DuelRules.stop_for(book.weights, "heavy", 10) == 2 and DuelRules.stop_for(book.weights, "finisher", 10) == 5, "crowd stop cap")
	ok(is_equal_approx(DuelRules.hardness(book.ways, "duel", 9).balance, 0.5) and DuelRules.hardness(book.ways, "duel", 2).damage == 1.0 and is_equal_approx(DuelRules.hardness(book.ways, "duel", 20).damage, 0.45), "mercy floors")
	for h: float in [0.45, 0.55, 1.0]:
		var v := DuelRules.launch_speed(h)
		var y := 0.0
		var top := 0.0
		while v > 0.0 or y > 0.0:
			v -= 0.22 / 26.0
			y += v
			top = maxf(top, y)
		ok(absf(top - h) < 0.03, "launch speed for height %s reaches %.3f" % [h, top])
	ok(DuelRules.lift_height(0.55, 0.4, true, 3) < DuelRules.lift_height(0.55, 0.4, true, 0), "each juggle hit lifts less")
	ok(DuelRules.shake(1.0, Vector2(9, 0), 5).length() <= 4.001 and DuelRules.shake(0.0, Vector2.ZERO, 5) == Vector2.ZERO, "shake is capped and ends")
	for i in DuelRules.REPEL_HZ.size() - 1:
		ok(DuelRules.REPEL_HZ[i + 1] > DuelRules.REPEL_HZ[i], "repel notes climb")
	var sounds := ["thrust", "sweep", "grab"].map(func(k: String) -> PackedByteArray: return DuelRules.warning_sound(k))
	ok(sounds[0] != sounds[1] and sounds[1] != sounds[2] and sounds[0].size() != sounds[2].size(), "three warnings, three sounds")
	# moves as data: every row can happen and every chain ends
	for m: Dictionary in book.moves.values():
		ok(m.startup > 0 and m.active > 0 and m.recovery > 0 and m.reach > 0.0, "a move with no start, contact or end")
		ok(m.get("go_on", 99) == 99 or (m.go_on >= m.startup and m.go_on <= m.go_on_miss and book.moves.has(m.next)), "a chain that cannot go on, or sooner after a miss")
	for name_: String in book.foes:
		var f: Dictionary = book.foes[name_]
		for r: Dictionary in f.rows + f.answers:
			ok(r.blows.size() == r.beats.size() + 1, "%s: beats do not fit blows" % r.id)
			ok(r.warn >= 18 and r.beats.all(func(b: float) -> bool: return b >= 18), "%s: a blow sooner than 18 steps" % r.id)
			ok(r.blows.all(func(b: String) -> bool: return f.blows.has(b)), "%s: unknown blow" % r.id)
		var dice := RandomNumberGenerator.new()
		var last: Array = []
		var warned := false
		for i in 400:
			var r := DuelRules.choose_row(f.rows, f.blows, 1.05, last, warned, dice)
			if f.rows.size() > 1:
				ok(not (last.size() == 2 and last[0] == r.id and last[1] == r.id), "three of the same row")
				ok(not (warned and DuelRules.special(r, f.blows)), "two special rows in a row")
			warned = DuelRules.special(r, f.blows)
			last = (last + [r.id]).slice(-2)
	ok(book.crowd.biter.warn >= 15 and book.crowd.leaper.warn >= 15, "a small foe warns under 15 steps")
	# difficulty changes numbers, never what comes
	var seen := []
	for way: String in ["duel", "story"]:
		var d := Duel.new(book, "gatekeeper", way, 5)
		d._begin(book.foes.gatekeeper.rows[2])
		seen.append(d.row.map(func(b: Dictionary) -> String: return b.id))
		ok(d.row[0].at == (34 if way == "duel" else 46), "warning time on %s is %d" % [way, d.row[0].at])
	ok(seen[0] == seen[1], "a way must not change the blows")
	# it stops turning 9 steps before contact
	var d := Duel.new(book)
	d._begin(book.foes.gatekeeper.rows[0])
	for i in 24:
		d.step(0)
	d.hero.x = d.x + 1.0
	d.step(0)
	ok(d.face == -1, "it swerved 7 steps before contact")
	# a foe that stands and faces you wards the stroke: no health lost
	var g := Duel.new(book)
	g.hero.x = g.x - 1.0
	g.step(0)
	g.hero.swing("tip")
	for i in 8:
		g.step(0)
	ok(g.hp == 300.0 and g.st == "ward" and g.balance.lost > 0.0, "a stroke into a guard must cost no health")
	# guard answers a plain blow, never a thrust, sweep or grab
	var h := Duel.new(book).hero
	h.go("guard")
	ok(h.takes("plain", 1, 9.0, h.x + 1.0, false) == "block", "guard blocks a plain blow")
	for kind: String in ["thrust", "sweep", "grab"]:
		h.go("guard")
		ok(h.takes(kind, 2, 9.0, h.x + 1.0, false) == "hit", "guard must not stop a %s" % kind)


func crowd(book: Dictionary) -> void:
	var y := Yard.new(book, "duel", 4)
	var most := 0
	var starts: Array[int] = []
	var had := {}
	for i in 3600:
		y.hero.hp = 100.0
		var before := y.foes.filter(func(f: Dictionary) -> bool: return f.turn == 0).size()
		y.step(0)
		var turns := y.foes.filter(func(f: Dictionary) -> bool: return f.turn >= 0)
		most = maxi(most, turns.size())
		for f: Dictionary in turns:
			had[f.id] = true
			if f.turn == 1 and before == 0:
				starts.append(i)
		y.events.clear()
	var gap := 9999
	for i in starts.size() - 1:
		gap = mini(gap, starts[i + 1] - starts[i])
	ok(most == 2, "at most 2 attack, saw %d" % most)
	ok(gap >= 24, "turns %d steps apart" % gap)
	ok(had.size() == 6, "only %d of 6 ever got a turn" % had.size())
	var dice := RandomNumberGenerator.new()
	ok(DuelRules.give_turn([{"id": 0, "far": 1.0, "waited": 999, "turn": -1, "on_screen": false}], 2, 24, 99, dice) == -1, "no attack from off screen")
	print("crowd: most at once %d, least gap %d steps, %d of 6 attacked" % [most, gap, had.size()])


func teacher(book: Dictionary) -> void:
	var d := Duel.new(book, "teacher", "duel", 2)
	var bot := DuelBot.new(d, "watch", 2)
	bot.slips = 0.0
	bot.shakes = 0.0
	var repels := 0
	for i in 3600:
		var b := bot.bits()
		d.step(b if d.st == "warn" or d.st == "walk" else b & ~DuelRules.ATTACK)
		repels += d.events.filter(func(e: Dictionary) -> bool: return e.what == "repel").size()
		d.events.clear()
		if d.st == "kneel":
			break
	ok(d.st == "kneel" and repels == 3, "the teacher stops after 3 repels, saw %d in %s" % [repels, d.st])
	var still := Duel.new(book, "teacher")
	still.hero.hp = 1.0
	for i in 600:
		still.step(0)
	ok(still.over() == "", "a teacher never takes the last health")


func duels(book: Dictionary) -> void:
	print("player   duels  won  median  fastest  slowest   (seconds of the won ones, or of all)")
	for who: String in ["strokes", "blocks", "wild", "watch", "turtle", "rolls", "child"]:
		var count := 30 if who != "child" else 10
		var won := 0
		var times: Array = []
		var all: Array = []
		for i in count:
			var r := DuelBot.fight(book, who, i + 1, "story" if who == "child" else "duel", who == "child")
			all.append(r.seconds)
			if r.result == "won":
				won += 1
				times.append(r.seconds)
		var shown := times if not times.is_empty() else all
		shown.sort()
		var median: float = shown[shown.size() / 2]
		print("%-8s %5d %4d %7.1f %8.1f %8.1f" % [who, count, won, median, shown[0], shown[-1]])
		match who:
			"strokes", "blocks", "turtle", "rolls": ok(won == 0, "%s wins %d" % [who, won])
			"wild": ok(won < 3, "wild wins %d of 30" % won)
			"watch":
				ok(won >= 24, "watch wins only %d of 30" % won)
				ok(median >= 25.0 and median <= 60.0, "watch median %.1f s" % median)
				ok(shown[0] >= 18.0 and shown[-1] <= 80.0, "watch range %.1f to %.1f s" % [shown[0], shown[-1]])
			"child": ok(won >= 8, "child on story wins only %d of 10" % won)


## The claims of the skill, each one as a small staged contact.
func contacts(book: Dictionary) -> void:
	# a stroke that lands stops the clock, and the world holds still for that long
	var d := Duel.new(book)
	d.hero.x = d.x - 1.0
	d._go("open")
	d.row_open = 999
	d.hero.swing("tip")
	for i in 20:
		d.step(0)
		if d.events.any(func(e: Dictionary) -> bool: return e.what == "struck"):
			break
	var stop: int = book.weights.mid.stop
	ok(d.clock.stopped == stop, "a landed mid blow stops %d steps, got %d" % [stop, d.clock.stopped])
	var held := d.hero.t
	for i in stop:
		d.step(0)
	ok(d.hero.t == held, "the hero moved during hit stop")
	d.step(0)
	ok(d.hero.t == held + 1, "the world did not start again after hit stop")
	# so do a block and a repel
	for how: Array in [["block", 3], ["repel", 5]]:
		var b := Duel.new(book)
		b.hero.x = b.x - 1.0
		b.hero.face = 1
		b._begin(book.foes.gatekeeper.rows[0])
		var got := false
		for i in 80:
			var bits := DuelRules.GUARD if how[0] == "block" or b.row_t >= b.row[0].at - 3 else 0
			b.step(bits)
			if b.events.any(func(e: Dictionary) -> bool: return e.what == how[0]):
				got = true
				break
		ok(got and b.clock.stopped == how[1], "%s: stop of %d, got %d" % [how[0], how[1], b.clock.stopped])
		if how[0] == "block":
			ok(b.hero.hp < 100.0 and b.hero.balance.lost > 0.0, "a block must cost health %s and balance %s" % [b.hero.hp, b.hero.balance.lost])
		else:
			ok(b.hero.hp == 100.0, "a repel costs no health")
	# the Nth warded stroke is answered
	var w := Duel.new(book)
	w.hero.x = w.x - 1.0
	var rows: Array[String] = []
	var warded := 0
	for i in 90:
		if w.hero.st == "free" and w.st in ["walk", "ward"] and i % 4 == 0:
			w.hero.x = w.x - 1.0
			w.hero.face = 1
			w.hero.swing("tip")
		w.rest = 99
		w.step(0)
		warded += w.events.filter(func(e: Dictionary) -> bool: return e.what == "ward").size()
		w.events.clear()
		if w.st == "warn":
			rows.append(w.row_name)
			break
	ok(rows.size() == 1 and rows[0].begins_with("answer") and warded >= 2 and warded <= 3, "2 or 3 warded strokes must bring an answer, got %s after %d" % [rows, warded])
	# blades need room: he steps back from a hero standing in him
	var r := Duel.new(book)
	r.hero.x = r.x - 0.2
	r._go("open")          # standing, not walking: only the room rule moves them
	r.row_open = 999
	for i in 40:
		r.step(0)
	ok(r.far() >= 0.9, "no room between the duelists: %.2f H" % r.far())
	# a grab that closes on air makes him stumble
	var g := Duel.new(book)
	g.hero.x = g.x - 1.0
	g._begin(book.foes.gatekeeper.rows[6])
	for i in 90:
		g.hero.x = g.x - 2.6 if i > 20 else g.hero.x
		g.step(0)
		if g.st == "stumble":
			break
	ok(g.st == "stumble", "a dodged grab must make him stumble, he is %s" % g.st)
	# the ending plays out: the last freeze runs down and the hero finishes his stroke
	var e := Duel.new(book)
	e.hero.x = e.x - 1.0
	e.seals = 1
	e._breaks()
	for i in 200:
		e.step(DuelRules.ATTACK if i % 10 == 0 and e.st != "done" else 0)
		if e.st == "done":
			break
	var at_end := e.time
	ok(e.over() == "won" and e.clock.stopped > 0, "the last stroke ends on a freeze")
	for i in 90:
		e.step(0)
	ok(e.clock.stopped == 0 and e.clock.slowed == 0 and e.hero.st == "free" and e.time == at_end, "the ending must play: stopped %d, hero %s" % [e.clock.stopped, e.hero.st])
	# small foes do not stand inside the hero
	var y := Yard.new(book, "duel", 4)
	y.hero.x = y.foes[2].x
	for i in 30:
		y.hero.hp = 100.0
		y.step(0)
	var near: float = y.standing().map(func(f: Dictionary) -> float: return absf(f.x - y.hero.x)).min()
	ok(near >= float(book.crowd.body) - 0.02, "a small foe stands inside the hero: %.2f H" % near)
