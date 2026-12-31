extends SceneTree
## Plays one game with fixed inputs and writes every step to a file.
## godot --headless -s trial/record.gd -- res://trial/game.gd /tmp/before.json

## Fixed inputs, the same for every version of the game.
const JUMPS := {40: 20, 90: 20, 150: 3}
const HITS := [225, 285, 345]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var game: Node = load(args[0]).new()
	var out: Array = []
	var held := 0
	for n in 420:
		var inp := {"dir": 1.0 if game.pos.x < 440.0 else 0.0, "jump": JUMPS.has(n), "hit": HITS.has(n)}
		if JUMPS.has(n):
			held = JUMPS[n]
		inp["held"] = held > 0
		inp["released"] = held == 1
		held = maxi(held - 1, 0)
		game.step(inp)
		out.append({"x": game.pos.x, "y": game.pos.y, "swing": game.swing, "fx": game.foe_x, "hp": game.foe_hp, "freeze": game.freeze, "flash": game.flash, "push": game.foe_push, "sounds": game.sounds.size(), "press": JUMPS.has(n) or HITS.has(n)})
	var file := FileAccess.open(args[1], FileAccess.WRITE)
	file.store_string(JSON.stringify(out))
	file.close()
	print("recorded %d steps, foe hp %d" % [out.size(), game.foe_hp])
	game.free()
	quit()
