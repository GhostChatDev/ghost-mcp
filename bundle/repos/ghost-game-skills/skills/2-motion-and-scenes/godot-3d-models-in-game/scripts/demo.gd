extends SceneTree
## Tests the scripts and shows them. Prints PASS or FAIL, exit code 0 or 1. Works from any folder, needs no project.
##   godot --headless -s scripts/demo.gd -- check HERO.glb                          facts and faults of your own file
##   godot --headless -s scripts/demo.gd -- demo OUT                                tests, gardener.glb, a small project to open
##   xvfb-run -a godot --rendering-driver opengl3 -s scripts/demo.gd -- demo OUT    the same + look.png and film/0000.png ...
## In the project: left and right = run, Space = roll.

const FRAMES: int = 84                          # at 30 a second

var bad: PackedStringArray = []
var here: String = (get_script() as Script).resource_path.get_base_dir()


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	if words.size() < 2:
		print("say: demo OUT or check HERO.glb")
		quit(2)
		return
	var path := words[1] if words[1].is_absolute_path() else ProjectSettings.globalize_path("res://").path_join(words[1])
	match words[0]:
		"check":
			var got: Dictionary = load(here.path_join("model_check.gd")).load_glb(path)
			for fact: String in got.facts:
				print("%s: %s" % [fact, got.facts[fact]])
			print("\n".join(got.faults) if not got.faults.is_empty() else "no faults")
			if got.node != null:
				got.node.free()
			quit(0 if got.faults.is_empty() else 1)
		"demo":
			quit(_project(path))
		"play":
			_demo.call_deferred()


## Writes a small project into OUT and starts Godot again inside it.
func _project(out: String) -> int:
	DirAccess.make_dir_recursive_absolute(out.path_join("film"))
	_write(out.path_join("film/.gdignore"), "")
	for file: String in ["demo.gd", "stage.gd", "figure_2d.gd", "model_check.gd", "demo_model.gd"]:
		DirAccess.copy_absolute(here.path_join(file), out.path_join(file))
	_write(out.path_join("project.godot"), "config_version=5\n[application]\nconfig/name=\"3D figure in 2D\"\nrun/main_scene=\"res://stage.tscn\"\n[display]\nwindow/size/viewport_width=960\nwindow/size/viewport_height=540\nwindow/stretch/mode=\"canvas_items\"\n[rendering]\nrenderer/rendering_method=\"gl_compatibility\"\n")
	_write(out.path_join("stage.tscn"), "[gd_scene load_steps=2 format=3]\n[ext_resource type=\"Script\" path=\"res://stage.gd\" id=\"1\"]\n[node name=\"Stage\" type=\"Node2D\"]\nscript = ExtResource(\"1\")\n")
	var words: PackedStringArray = ["--headless"] if DisplayServer.get_name() == "headless" else ["--rendering-driver", "opengl3", "--audio-driver", "Dummy"]
	words.append_array(["--fixed-fps", "30", "--path", out, "-s", "res://demo.gd", "--", "play", "it"])
	var said: Array = []
	var code := OS.execute(OS.get_executable_path(), words, said, true)
	print("\n".join(said))
	return code


func _write(path: String, text: String) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_string(text)


func check(right: bool, what: String) -> void:
	print("  %s  %s" % ["ok  " if right else "BAD ", what])
	if not right:
		bad.append(what)


func _demo() -> void:
	create_timer(90.0).timeout.connect(quit.bind(1))         # never hang: a script error stops _demo without a word
	var Model: Script = load("res://model_check.gd")
	check(load("res://demo_model.gd").new().save("res://gardener.glb") == OK, "gardener.glb is written")
	var got: Dictionary = Model.load_glb("res://gardener.glb")
	print("  %s" % got.facts)
	check(got.faults.is_empty() and got.facts.clips.size() == 3 and absf(got.facts.height_m - 1.63) < 0.03, "it comes back 1.63 m tall with 3 clips and no faults %s" % got.faults)
	check(absf(got.facts.ground_speed.get("run", 0.0) - 2.14) < 0.12, "the feet of the run fit %.2f m a second (built for 2.14)" % got.facts.ground_speed.get("run", 0.0))
	# the same figure 100 times too big and beside its origin: must be named
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var wrong := Node3D.new()
	got.node.scale = Vector3.ONE * 100.0
	got.node.position.y = 40.0
	wrong.add_child(got.node)
	for n: Node in [got.node] + got.node.find_children("*", "", true, false):
		n.owner = wrong
	doc.append_from_scene(wrong, state)
	doc.write_to_filesystem(state, "res://wrong.glb")
	var said: Dictionary = Model.load_glb("res://wrong.glb")
	check(said.faults.size() >= 2 and "cm" in said.faults[0], "a wrong file is named: %s" % " / ".join(said.faults))
	DirAccess.remove_absolute("res://wrong.glb")
	said.node.free()
	wrong.free()
	var body: CharacterBody3D = Model.as_character(Model.load_glb("res://gardener.glb").node, got.facts)
	check(absf((body.get_child(0) as CollisionShape3D).position.y * 2.0 - got.facts.height_m) < 0.01, "his capsule stands on the ground and is as tall as he is")
	body.free()
	var stage: Node2D = load("res://stage.gd").new()
	stage.by_hand = false
	root.add_child(stage)
	await _blend(stage.hero)
	if DisplayServer.get_name() != "headless":
		await _pictures(stage)
	print("PASS" if bad.is_empty() else "FAIL: %d" % bad.size())
	quit(0 if bad.is_empty() else 1)


func _blend(hero: Node2D) -> void:                           # half way through a blend the back must stand between both clips
	var k: Skeleton3D = hero.model.find_child("Skeleton3D", true, false)
	var bone := k.find_bone("spine")
	var angle := func() -> float: return k.get_bone_pose_rotation(bone).get_euler().x
	hero.player.play("idle", 0.0)
	hero.player.advance(0.1)
	var one: float = angle.call()
	hero.player.play("run", 0.3)
	for i: int in 9:                                         # in steps, as a game does: half of 0.3 s at 60 a second
		hero.player.advance(1.0 / 60.0)
	var half: float = angle.call()
	for i: int in 12:
		hero.player.advance(1.0 / 60.0)
	var two: float = angle.call()
	check(half > one + 0.03 and half < two - 0.03, "idle to run goes over softly: back leans %.2f, %.2f, %.2f" % [one, half, two])
	await process_frame


func _pictures(stage: Node2D) -> void:
	var page := Image.create_empty(960 * 2, 540 * 2, false, Image.FORMAT_RGBA8)
	var k := 0
	for i: int in FRAMES:                                    # stands, runs, rolls, runs back
		stage.walk = 0.0 if i < 8 else (1.0 if i < 60 else -1.0)
		stage.roll = i == 34
		await process_frame
		await RenderingServer.frame_post_draw
		var im := root.get_texture().get_image()
		im.save_png("res://film/%04d.png" % i)
		if i in [6, 24, 41, 62]:
			im.convert(Image.FORMAT_RGBA8)
			page.blit_rect(im, Rect2i(0, 0, 960, 540), Vector2i(k % 2 * 960, k / 2 * 540))
			k += 1
	page.save_png("res://look.png")
