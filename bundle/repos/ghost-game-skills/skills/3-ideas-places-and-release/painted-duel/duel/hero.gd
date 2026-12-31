extends RefCounted
const DuelRules = preload("rules.gd")
## The hero: forgiving input, chains, guard and repel, roll, jump. Shared by the duel and the crowd yard.

const JUMP_V := 0.111
const GRAVITY := 0.00617
const ROLL_STEPS := 22
const ROLL_SPEED := 0.09
const PAUSE := 12             # steps of waiting after which the next press gives the other blow
const ROW_LIVES := 26

var n: Dictionary
var moves: Dictionary
var way: Dictionary
var presses := DuelRules.Presses.new()
var balance: DuelRules.Balance
var hp := 100.0
var lo := 0.3                 # the ends of the floor, from moves.json
var hi := 11.7
var x := 4.0
var y := 0.0
var vy := 0.0
var face := 1
var st := "free"              # free attack guard repel blocked hurt sit roll final down
var t := 0
var len_ := 0
var move := ""
var done := false             # this blow has hit its one target
var connected := false
var chain := 0                # repels in a row
var chain_left := 0
var open := 0                 # steps in which a repel still catches
var many := 0
var since := 9999
var coyote := 0
var row_next := ""
var row_wait := ""
var row_left := 0
var waited := 0
var roll_dir := 1


func _init(book: Dictionary, hard: Dictionary) -> void:
	n = book.hero
	moves = book.moves
	way = hard
	hp = n.health
	lo = book.arena[0]
	hi = book.arena[1]
	balance = DuelRules.Balance.make(n.balance)


func go(to: String, steps: int = 0) -> void:
	st = to
	t = 0
	len_ = steps


func reads(bits: int) -> void:
	var before := presses.before
	presses.read(bits, int(n.keep.attack), int(n.keep.other))
	if bits & DuelRules.GUARD and not before & DuelRules.GUARD:
		many = many + 1 if since < int(n.whole_after) else 0
		since = 0
		open = DuelRules.window(n.window, many, way.window)


func step(bits: int, foe_x: float) -> void:
	t += 1
	since += 1
	chain_left = maxi(chain_left - 1, 0)
	if chain_left == 0:
		chain = 0
	balance.step(hp / float(n.health), 1.6 if st == "guard" else 1.0)
	var dir := (1 if bits & DuelRules.RIGHT else 0) - (1 if bits & DuelRules.LEFT else 0)
	var near := signi(int(signf(foe_x - x)))
	if y > 0.0 or vy > 0.0:
		y = maxf(y + vy, 0.0)
		vy = vy - GRAVITY if y > 0.0 else 0.0
	coyote = int(n.coyote) if y == 0.0 else maxi(coyote - 1, 0)
	match st:
		"free":
			x += dir * float(n.walk)
			if dir != 0:
				face = dir
			_row_waits()
			_starts(bits, dir, near)
		"attack":
			_attacks(bits, dir, near, foe_x)
		"guard":
			if not bits & DuelRules.GUARD:
				go("free")
			_starts(bits, dir, near)
		"repel":
			if t >= len_:
				go("guard" if bits & DuelRules.GUARD else "free")
			_starts(bits, dir, near)
		"roll":
			x += roll_dir * ROLL_SPEED
			if t >= ROLL_STEPS:
				go("free")
		"blocked", "hurt", "sit":
			if t >= len_:
				go("free")
		"final":
			if t >= len_:
				go("free")
	x = clampf(x, lo, hi)
	open = maxi(open - 1, 0)
	presses.age()


func _row_waits() -> void:
	if row_left > 0:
		row_left -= 1
		waited += 1
		if row_left == 0:
			row_next = ""
			row_wait = ""


## What a press may start now.
func _starts(bits: int, dir: int, near: int) -> void:
	if presses.has(DuelRules.GUARD) and y == 0.0:
		presses.take(DuelRules.GUARD)
		if dir == 0 and near != 0:
			face = near            # with no stick held, the guard turns to the attacker
		go("guard")
	elif st == "free" and bits & DuelRules.GUARD and y == 0.0:
		go("guard")
	elif presses.has(DuelRules.ROLL) and y == 0.0:
		presses.take(DuelRules.ROLL)
		roll_dir = dir if dir != 0 else face
		face = roll_dir
		go("roll")
	elif presses.has(DuelRules.UP) and coyote > 0:
		presses.take(DuelRules.UP)
		vy = JUMP_V
		y = maxf(y, 0.001)
		coyote = 0
		go("free")
	elif presses.has(DuelRules.ATTACK):
		presses.take(DuelRules.ATTACK)
		if dir != 0:
			face = dir
		var pick := "tip"
		if row_left > 0:
			pick = row_wait if waited >= PAUSE and row_wait != "" else row_next
		swing(pick if pick != "" else "tip")


func swing(which: String) -> void:
	move = which
	done = false
	connected = false
	var m: Dictionary = moves[which]
	row_next = m.get("next", "")
	row_wait = m.get("wait", "")
	row_left = 0
	waited = 0
	go("attack", int(m.startup + m.active + m.recovery))


func _attacks(bits: int, dir: int, near: int, foe_x: float) -> void:
	var m: Dictionary = moves[move]
	var start := int(m.startup)
	var spread := mini(4, start)
	if t > start - spread and t <= start:
		var room := (foe_x - x) * face - 0.35       # stop short of the foe
		x += face * clampf(float(m.steps_in) / spread, 0.0, maxf(room, 0.0))
	if t >= start + int(m.active):
		waited += 1
	var cut := t < start or t >= start + mini(int(m.active), 4)
	var go_on := t >= int(m.get("go_on" if connected else "go_on_miss", len_))
	if t >= len_:
		go("free")
		row_left = ROW_LIVES
	elif cut and presses.has(DuelRules.GUARD) and y == 0.0:
		row_next = ""
		_starts(bits, dir, near)
	elif presses.has(DuelRules.ROLL) and t >= int(m.get("roll", len_)):
		_starts(bits, dir, near)
	elif presses.has(DuelRules.UP) and connected and t >= int(m.get("jump", len_)):
		_starts(bits, dir, near)
	elif presses.has(DuelRules.ATTACK) and go_on and row_next != "":
		presses.take(DuelRules.ATTACK)
		swing(row_wait if waited >= PAUSE and row_wait != "" else row_next)


## The blow that is live in this step, or {}.
func live() -> Dictionary:
	if st != "attack" or done:
		return {}
	var m: Dictionary = moves[move]
	return m if t >= int(m.startup) and t < int(m.startup + m.active) else {}


## A blow arrives. kind: plain thrust sweep grab. Gives "repel", "block", "dodge", "air" or "hit".
func takes(kind: String, weight: int, damage: float, from_x: float, spares: bool) -> String:
	var toward := signi(int(signf(from_x - x)))
	if st == "final" or st == "down":
		return "dodge"
	if st == "roll" and t <= 15:
		return "dodge"
	if kind == "sweep" and y > 0.3:
		return "air"
	var meets := face == toward or toward == 0
	if open > 0 and meets and kind != "sweep" and kind != "grab" and st in ["guard", "repel", "free"]:
		chain += 1
		chain_left = 80
		many = 0
		since = 9999
		open = 0
		balance.add(minf(float(n.takes.repel), balance.most - 1.0 - balance.lost))
		x -= face * 0.07
		go("repel", 14)
		return "repel"
	var held := st == "guard" or st == "repel"
	if held and meets and kind == "plain":
		hp = maxf(hp - maxf(ceilf(damage * way.damage * float(n.through)), 1.0), 1.0)
		x -= face * 0.22
		if balance.add(n.takes.block[weight]):
			balance.lost = 0.0
			go("sit", int(n.sits))
		else:
			go("blocked", 14)
		return "block"
	chain = 0
	hp = maxf(hp - damage * way.damage, 1.0 if spares else 0.0)
	balance.add(minf(float(n.takes.hit[weight]), balance.most - 1.0 - balance.lost))
	x -= toward * 0.25
	row_left = 0
	go("down" if hp <= 0.0 else "hurt", 16)
	return "hit"
