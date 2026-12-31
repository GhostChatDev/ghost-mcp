extends SceneTree
## Does Godot find the moves of a model by name, and does it know which ones go round and round? Copy this into the game, then:
##   godot --headless --path MY_GAME --import
##   godot --headless --path MY_GAME -s check_moves.gd -- res://ranger.glb idle:loop walk:loop attack:once
## Says PASS or FAIL. In Blender the names end in "-loop"; the import takes the ending away and sets the loop.

func _init() -> void:
	var words := OS.get_cmdline_user_args()
	if words.size() < 2:
		print("FAIL: say the model and its moves, see the top of this file")
		quit(1)
		return
	var bad: Array[String] = []
	var scene := load(words[0]) as PackedScene
	var model: Node = scene.instantiate() if scene else null
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false).pop_front() if model else null
	var bones: Skeleton3D = model.find_children("*", "Skeleton3D", true, false).pop_front() if model else null
	if player == null or bones == null:
		bad.append("no AnimationPlayer or no Skeleton3D in %s (imported?)" % words[0])
	else:
		print("moves: ", ", ".join(player.get_animation_list()), "; bones: ", bones.get_bone_count())
		for i in range(1, words.size()):
			var want := words[i].split(":")
			if not player.has_animation(want[0]):
				bad.append("no move called %s" % want[0])
				continue
			var move := player.get_animation(want[0])
			var goes_round := move.loop_mode != Animation.LOOP_NONE
			if want.size() > 1 and goes_round != (want[1] == "loop"):
				bad.append("%s: loop is %s" % [want[0], goes_round])
			print("  %s: %.2f s, loop %s, %d tracks" % [want[0], move.length, goes_round, move.get_track_count()])
	if model:
		model.free()
	print("PASS" if bad.is_empty() else "FAIL: " + "; ".join(bad))
	quit(0 if bad.is_empty() else 1)
