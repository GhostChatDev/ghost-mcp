extends SceneTree
## godot --path . -s duel/play_painted.gd     the painted duel, with keys (see game.gd)
const Painted = preload("painted.gd")

func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	if Painted.neighbours() == "":
		print("FAIL: weight-in-every-move, painted-places-and-sound and six-elements must stand beside this skill")
		quit(1)
		return
	root.add_child(Painted.new())
