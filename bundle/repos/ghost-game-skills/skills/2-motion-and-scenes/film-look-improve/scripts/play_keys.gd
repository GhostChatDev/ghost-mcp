extends SceneTree
## Plays a scene of your game with keys pressed at set frames, and stops: together with Godot's movie writer this is a film with sound.
##   xvfb-run -a godot --rendering-driver opengl3 --path MY_GAME --write-movie OUT/f.png --fixed-fps 60 \
##       -s /full/path/play_keys.gd -- res://main.tscn 180 ui_right:30-117 jump:60-70 attack:118-121
## Gives OUT/f00000000.png ... and OUT/f.wav. Words after "--": the scene, how many frames, then ACTION:FROM-TO as often as you like.
## (OUT must exist and be a full path. On a computer with a screen leave "xvfb-run -a" and the driver away.)
## Self-check, makes its own little scene:   godot --headless --fixed-fps 60 -s play_keys.gd -- demo

var keys: Array = []                         # [action, from, to]
var frames: int = 180
var now: int = 0
var demo: Node = null
var held: int = 0


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	if words.size() == 1 and words[0] == "demo":
		demo = Node.new()
		words = PackedStringArray(["", "30", "ui_right:5-14"])
	if words.size() < 2:
		print("say: SCENE FRAMES ACTION:FROM-TO ...")
		quit(2)
		return
	frames = int(words[1])
	for w: String in words.slice(2):
		var action := w.get_slice(":", 0)
		var span := w.get_slice(":", 1).split("-")
		if not InputMap.has_action(action):
			print("this game has no action called %s. It has: %s" % [action, ", ".join(InputMap.get_actions().filter(func(a: StringName) -> bool: return not a.begins_with("ui_")))])
			quit(2)
			return
		keys.append([action, int(span[0]), int(span[-1])])
	if demo != null:
		root.add_child(demo)
	elif change_scene_to_file(words[0]) != OK:
		print("cannot open %s" % words[0])
		quit(2)


func _process(_delta: float) -> bool:
	if demo != null and Input.is_action_pressed("ui_right"):
		held += 1
	for k: Array in keys:
		if now == k[1]:
			_press(k[0], true)
		if now == k[2] + 1:
			_press(k[0], false)
	now += 1
	if now <= frames:
		return false
	if demo != null:
		print("PASS" if held == 10 else "FAIL: the key was down for %d frames, not 10" % held)
		quit(0 if held == 10 else 1)
	return true                              # true ends the program


func _press(action: String, down: bool) -> void:
	var e := InputEventAction.new()          # goes the way of a real key: also _input() and _unhandled_input() hear it
	e.action = action
	e.pressed = down
	Input.parse_input_event(e)
