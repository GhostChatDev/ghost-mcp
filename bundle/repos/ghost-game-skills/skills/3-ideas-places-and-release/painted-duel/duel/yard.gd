extends RefCounted
const DuelHero = preload("hero.gd")
const DuelRules = preload("rules.gd")
## A crowd of small foes held back by a referee. Same hero, same clock. step(bits) once a physics step.

var book: Dictionary
var c: Dictionary
var clock := DuelRules.Clock.new()
var hero: DuelHero
var dice := RandomNumberGenerator.new()
var foes: Array = []
var events: Array = []
var since_turn := 999
var combo := 0
var combo_left := 0


func _init(rules: Dictionary, way: String = "duel", seed_: int = 1, how_many: int = 6) -> void:
	book = rules
	c = book.crowd
	dice.seed = seed_
	hero = DuelHero.new(book, DuelRules.hardness(book.ways, way, 0))
	hero.x = 6.0
	for i in how_many:
		foes.append({"id": i, "kind": "leaper" if i % 3 == 2 else "biter", "x": 1.0 + i * 2.0 + (0.8 if i > 2 else 0.0), "hp": float(c.small.health),
			"turn": -1, "waited": 0, "warn": -1, "stun": 0, "kneel": 0, "bal": null})


func standing() -> Array:
	return foes.filter(func(f: Dictionary) -> bool: return f.hp > 0.0)


func step(bits: int) -> void:
	hero.reads(bits)
	if hero.st == "down" or not clock.tick():
		return
	var near_x := hero.x + hero.face
	var best := 99.0
	for f: Dictionary in standing():
		if absf(f.x - hero.x) < best:
			best = absf(f.x - hero.x)
			near_x = f.x
	hero.step(bits, near_x)
	combo_left = maxi(combo_left - 1, 0)
	if combo_left == 0:
		combo = 0
	since_turn += 1
	var list: Array = standing().map(func(f: Dictionary) -> Dictionary:
		return {"id": f.id, "far": absf(f.x - hero.x), "waited": f.waited, "turn": f.turn, "on_screen": f.x > 0.0 and f.x < 12.0})
	var id := DuelRules.give_turn(list, int(c.most), int(c.gap), since_turn, dice)
	if id >= 0:
		foes[id].turn = 0
		foes[id].waited = 0
		since_turn = 0
	for f: Dictionary in standing():
		_one(f)
		_room(f)
	_hits()


func _one(f: Dictionary) -> void:
	var kind: Dictionary = c[f.kind]
	if f.bal != null:
		f.bal.step(f.hp / float(c.small.health), 1.0)
	f.waited += 1
	if f.turn >= 0:
		f.turn += 1
		if f.turn > int(c.expires):
			f.turn = -1
	if f.stun > 0 or f.kneel > 0:
		f.stun = maxi(f.stun - 1, 0)
		f.kneel = maxi(f.kneel - 1, 0)
		return
	var side := signf(f.x - hero.x) if f.x != hero.x else 1.0
	if f.warn >= 0:
		f.warn -= 1
		if f.warn == 0:
			f.warn = -1
			f.turn = -1
			if absf(f.x - hero.x) <= float(kind.reach) + 0.1:
				var got := hero.takes(kind.kind, DuelRules.weight_no(kind.weight), kind.damage, f.x, false)
				if got == "repel":
					clock.freeze(5)
					if f.bal == null:
						f.bal = DuelRules.Balance.make(c.small.balance)   # a small foe shows balance from your first repel on
					f.stun = int(c.small.reels)
					_wears(f, float(c.small.repel) * (1.0 + 0.25 * (DuelRules.weight_no(kind.weight) - 1)))
				elif got == "hit" or got == "block":
					combo = 0
				events.append({"what": got, "weight": kind.weight, "chain": hero.chain})
		return
	var want: float = 0.8 if f.turn >= 0 else 2.2 + 0.3 * (f.id % 3)
	var to: float = hero.x + side * want
	for other: Dictionary in standing():
		if other.id != f.id and absf(other.x - f.x) < float(c.apart):
			to = f.x + (signf(f.x - other.x) if f.x != other.x else 1.0)
	f.x = clampf(move_toward(f.x, to, 0.03), hero.lo, hero.hi)
	if f.turn >= 0 and absf(f.x - hero.x) <= 0.9:
		f.warn = roundi(kind.warn * hero.way.pace)
		events.append({"what": "warn", "kind": kind.kind, "steps": f.warn, "id": f.id})


## Bodies do not stand in each other, whatever the foe is doing.
func _room(f: Dictionary) -> void:
	var body := float(c.body)
	if hero.st == "roll" or hero.y > 0.0 or absf(f.x - hero.x) >= body:
		return
	var off := signf(f.x - hero.x) if f.x != hero.x else 1.0
	if hero.x + off * body < hero.lo or hero.x + off * body > hero.hi:
		off = -off
	f.x = move_toward(f.x, hero.x + off * body, 0.08)


func _wears(f: Dictionary, much: float) -> void:
	if f.bal != null and f.bal.add(much):
		f.kneel = int(c.small.kneels)
		f.stun = 0
		f.warn = -1
		f.turn = -1
		clock.freeze(6)


func _hits() -> void:
	var m := hero.live()
	if m.is_empty():
		return
	for f: Dictionary in standing():
		var front: float = (f.x - hero.x) * hero.face
		if front >= -0.05 and front <= float(m.reach) + 0.2:
			hero.done = true
			hero.connected = true
			combo += 1
			combo_left = 60
			clock.freeze(DuelRules.stop_for(book.weights, m.weight, combo))
			f.hp = 0.0 if f.kneel > 0 else f.hp - float(m.damage)     # the final stroke takes all
			f.stun = 20
			f.warn = -1
			f.turn = -1
			f.x = clampf(f.x + hero.face * 0.3, hero.lo, hero.hi)
			_wears(f, float(m.damage) * float(c.small.hit))
			events.append({"what": "struck", "weight": m.weight, "damage": m.damage})
			return
