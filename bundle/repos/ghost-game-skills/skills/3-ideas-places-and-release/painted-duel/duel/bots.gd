extends RefCounted
const Duel = preload("duel.gd")
const DuelRules = preload("rules.gd")
## Players made of rules. They see only what a player sees (duel.coming()) and only press buttons.
## "strokes", "blocks", "wild", "watch"; extra traps: "turtle" (guard, strike when open), "rolls".

var d: Duel
var way: String
var dice := RandomNumberGenerator.new()
var sees := 13          # steps from the first picture of a wind-up until he knows it (5 inside a row)
var aims := 4.5         # steps before contact he wants to press
var shakes := 2.0       # spread of his hand
var slips := 0.15       # so often he errs: nothing, too late, or far too early
var now := 0
var left := 0
var plan := {}
var of: Variant = null
var strike := 0
var in_row := 0
var n := 0


func _init(duel: Duel, how: String, seed_: int) -> void:
	d = duel
	way = how
	dice.seed = seed_ * 7919 + how.hash() % 1000


func toward(yes: bool = true) -> int:
	return DuelRules.RIGHT if (d.x > d.hero.x) == yes else DuelRules.LEFT


func turned() -> bool:
	return d.hero.face == (1 if d.x > d.hero.x else -1)


func bits() -> int:
	n += 1
	match way:
		"strokes": return (toward() if d.far() > 0.95 else 0) | (DuelRules.ATTACK if n % 7 < 2 and d.far() < 1.5 else 0)
		"blocks": return DuelRules.GUARD | (toward() if not turned() and n % 12 < 2 else 0)
		"wild": return _wild()
		"rolls": return (DuelRules.ROLL | toward() if n % 30 < 2 else 0) | (DuelRules.ATTACK if n % 30 >= 24 and n % 30 < 26 else 0)
		"turtle":
			if d.st in ["open", "stumble", "kneel"]:
				return (toward() if d.far() > 1.2 else 0) | (DuelRules.ATTACK if n % 9 < 2 else 0)
			return DuelRules.GUARD | (toward() if not turned() and n % 12 < 2 else 0)
		_: return _watches()


func _wild() -> int:
	left -= 1
	if left > 0:
		return now
	left = dice.randi_range(3, 5)
	if now & (DuelRules.ATTACK | DuelRules.GUARD | DuelRules.UP | DuelRules.ROLL):
		now &= DuelRules.LEFT | DuelRules.RIGHT
		return now
	var one := dice.randf()
	now = DuelRules.ATTACK if one < 0.5 else DuelRules.GUARD if one < 0.82 else DuelRules.UP if one < 0.9 else DuelRules.ROLL
	var walk := dice.randf()
	now |= toward() if walk < 0.4 or d.far() > 1.4 else toward(false) if walk < 0.5 else 0
	return now


func _press(what: int, steps: int) -> int:
	now = what
	left = steps
	if what & DuelRules.ATTACK:
		strike = steps + 2
	return now


func _due(in_: int, at: float) -> bool:
	if in_ > at or plan.has("pressed"):
		return false
	plan.pressed = true
	return true


func _watches() -> int:
	left -= 1
	if left > 0:
		return now
	now = 0
	strike = maxi(strike - 1, 0)
	var comes := d.coming()
	if not comes.is_empty() and (comes.seen >= (sees if comes.i == 0 else 5) or of == comes.id):
		if not is_same(of, comes.id):
			of = comes.id
			plan = {"at": aims + dice.randfn(0.0, shakes), "does": comes.kind}
			if dice.randf() < slips:
				match dice.randi() % 3:
					0: plan.does = "nothing"
					1: plan.at = -3.0
					_:
						plan.at = 16.0 + dice.randf() * 6.0
						plan.does = "plain"
		return _acts(comes["in"])
	if d.st == "kneel":
		return _press(DuelRules.ATTACK, 2) if d.far() < 1.6 and strike == 0 else toward() if d.far() >= 1.6 else 0
	if d.hero.st in ["hurt", "sit", "final"]:
		return 0
	# nothing threatens: close in, stroke up to three times, wait to see
	if d.far() > 1.15:
		return toward()
	if strike > 0 or d.st == "rise":
		return 0
	if not turned():
		return _press(toward(), 2)
	in_row += 1
	var out := _press(DuelRules.ATTACK, 2)
	strike = 10 + dice.randi_range(0, 4)
	if in_row >= 3:
		in_row = 0
		strike = 26 + dice.randi_range(0, 14)
	return out


func _acts(in_: int) -> int:
	match plan.does:
		"plain": return _press(DuelRules.GUARD | (0 if turned() else toward()), 4) if _due(in_, plan.at) else 0
		"thrust": return _press(DuelRules.ROLL | toward(), 3) if _due(in_, plan.at + 4.0) else 0
		"sweep":
			if d.hero.y == 0.0:
				return _press(DuelRules.UP, 8) if _due(in_, plan.at + 9.0) else 0
			return _press(DuelRules.UP, 2) if in_ <= 1 else 0
		"grab": return toward(false) | (DuelRules.ROLL if _due(in_, plan.at + 8.0) else 0)
	return 0


## Fight one duel to its end. Gives {"result", "seconds", "health", "taken" (blows that landed)}.
static func fight(rules: Dictionary, how: String, seed_: int, mode: String = "duel", child: bool = false, cut: int = 7200) -> Dictionary:
	var duel := Duel.new(rules, "gatekeeper", mode, seed_)
	var bot := new(duel, "watch" if how == "child" else how, seed_)
	if child:
		bot.shakes = 4.5
		bot.slips = 0.35
	var count := {}
	while duel.over() == "" and duel.time < cut:
		duel.step(bot.bits())
		for e: Dictionary in duel.events:
			count[e.what] = count.get(e.what, 0) + 1
		duel.events.clear()
	var result := duel.over()
	return {"result": result if result != "" else "time", "seconds": duel.time / 60.0, "health": duel.hero.hp, "count": count}
