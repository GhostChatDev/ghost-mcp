extends SceneTree
## godot --headless --path skills/2-motion-and-scenes/feel-tricks -s room/room_test.gd

const Room = preload("res://room/room.gd")
var bad: Array[String] = []


func says(ok: bool, words: String) -> void:
	print(("ok   " if ok else "bad  ") + words)
	if not ok:
		bad.append(words)


func room(card: int, value: bool) -> Node:
	var r: Node = Room.new()
	r.on[card] = value
	r.reset()
	return r


## Run the same play with the card off and on; the two results must differ as said.
func both(card: int, words: String, play: Callable, want_off: Variant, want_on: Variant) -> void:
	var got: Array = []
	for v in [false, true]:
		var r := room(card, v)
		got.append(play.call(r))
		r.free()
	says(got[0] == want_off and got[1] == want_on, "%d %s (off %s, on %s)" % [card, words, got[0], got[1]])


func _initialize() -> void:
	says(Room.KEYS.size() == 19 and Room.KEYS.values() == Room.NAMES.keys(), "19 keys, one per card")
	var r: Node = Room.new()
	for card: int in Room.NAMES:
		r.toggle(card)
	says(r.on.values().count(false) == 19, "every key turns its card off")
	r.free()
	both(1, "late press past the edge jumps", card1, false, true)
	both(2, "early press is kept", card2, false, true)
	both(3, "the world stops on a hit", card3, 0, 10)
	both(5, "falls faster", card5, 215, 222)
	both(6, "letting go gives a small hop", card6, false, true)
	both(7, "view leads", card7, false, true)
	both(8, "dash out of a touching blow", card8, false, true)
	both(9, "foe waits before the shot", card9, false, true)
	both(10, "two hits close together", card10, 3, 4)
	both(11, "shot bends to a foe", card11, false, true)
	both(12, "a killing blow leaves 1", card12, 0, 1)
	both(13, "pale bar lags", card13, 3.0, 5.0)
	both(14, "only two foes wind up", card14, 3, 2)
	both(15, "a foe off the view waits", card15, true, false)
	both(16, "coins fly in", card16, false, true)
	both(17, "one dash in the air", card17, true, false)
	both(18, "three layers", card18, 1, 3)
	both(19, "retry near the pit", card19, 40.0, 200.0)
	both(20, "first block is low", card20, 36.0, 20.0)
	var a := room(1, true)
	a.floored = false
	a.air = 99
	a.reset()
	a.step({"jump": true, "held": true})
	says(a.vel.y < 0, "jump works right after a reset")
	a.free()
	var b := room(2, true)
	b.freeze = 20
	b.step({"jump": true, "held": true})
	for i in 20:
		b.step({"held": true})
	says(b.vel.y < 0, "a press during hit stop is kept")
	b.free()
	var t := room(20, true)
	t.pos = Vector2(270, 290)
	t.floored = false
	for i in 40:
		t.step({})
	says(t.pos.x == 270.0, "no pit death while teaching")
	t.shots = [{"p": t.pos - Vector2(0, 16), "v": Vector2.ZERO, "mine": false}]
	t.fight()
	says(t.hp == 5, "no shot damage while teaching")
	t.free()
	print("PASS" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)


func card1(g: Node) -> Variant:
	g.floored = false
	g.air = 4
	g.pos = Vector2(250, 222)
	g.step({"jump": true, "held": true})
	return g.vel.y < 0


func card2(g: Node) -> Variant:
	g.floored = false
	g.air = 50
	g.pos = Vector2(100, 216)
	var up := false
	g.step({"jump": true, "held": true})
	for i in 12:
		g.step({"held": true})
		up = up or g.vel.y < -200
	return up

func card3(g: Node) -> Variant:
	g.strike(g.foes[0])
	return g.freeze


func card5(g: Node) -> Variant:
	g.floored = false
	g.air = 50
	g.pos = Vector2(100, 0)
	g.vel.y = 200
	g.step({})
	return int(g.vel.y)


func card6(g: Node) -> Variant:
	g.step({"jump": true, "held": true})
	g.step({"released": true})
	return g.vel.y > -200


func card7(g: Node) -> Variant:
	for i in 30:
		g.step({"dir": 1.0})
	return g.lead > 5


func card8(g: Node) -> Variant:
	g.swing = 11
	g.touched = true
	g.step({"dash": true})
	return g.dash > 0


func card9(g: Node) -> Variant:
	g.foes[0].t = 0
	g.clock = 1
	for i in 10:
		g.fight()
	return g.foes[0].t >= 0

func card10(g: Node) -> Variant:
	g.hurt(1)
	g.hurt(1)
	return g.hp


func card11(g: Node) -> Variant:
	g.pos = Vector2(400, 300)
	g.foes[0].p.y = 270
	g.shoot()
	return g.shots[0].v.y < 0

func card12(g: Node) -> Variant:
	g.hp = 2
	g.hurt(2)
	return g.hp


func card13(g: Node) -> Variant:
	g.hurt(2)
	g.step({})
	return g.pale


func card14(g: Node) -> Variant:
	g.cam = 500
	g.clock = -1
	for i in 12:
		g.clock += 1
		g.fight()
	return g.foes.filter(func(f): return f.t >= 0).size()

func card15(g: Node) -> Variant:
	g.on[14] = false
	for i in 12:
		g.clock += 1
		g.fight()
	return g.foes[2].t >= 0

func card16(g: Node) -> Variant:
	g.pos = Vector2(330, 300)
	g.step({})
	return g.coins[0].x < 358

func card17(g: Node) -> Variant:
	g.floored = false
	g.pos = Vector2(100, 0)
	g.step({"dash": true})
	g.dash = 0
	g.step({"dash": true})
	return g.dash > 0


func card18(g: Node) -> Variant:
	g.strike(g.foes[0])
	return g.sounds.size()


func card19(g: Node) -> Variant:
	g.furthest = 250.0
	g.reset()
	return g.pos.x


func card20(g: Node) -> Variant:
	return g.block().size.y
