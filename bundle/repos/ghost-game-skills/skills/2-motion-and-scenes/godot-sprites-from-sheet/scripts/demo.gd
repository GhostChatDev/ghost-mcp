extends SceneTree
## Tests sheet_sprite.gd and shows it. Prints PASS or FAIL, exit code 0 or 1. Works from any folder, needs no project.
##   godot --headless -s scripts/demo.gd -- demo OUT                                        tests, hero.png, hero.json, a small project
##   xvfb-run -a godot --rendering-driver opengl3 -s scripts/demo.gd -- demo OUT             the same + film/0000.png ... and look.png
##   godot --headless --path MY_GAME -s /full/path/demo.gd -- check res://art/hero.json       only says what is wrong with your sheet
##   godot --headless --path MY_GAME -s /full/path/demo.gd -- bake res://art/hero.json        writes hero.tres beside it for the editor

const FRAMES: int = 250

var bad: PackedStringArray = []
var here: String = (get_script() as Script).resource_path.get_base_dir()


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	if words.size() < 2:
		print("say: demo OUT, check SHEET.json or bake SHEET.json")
		quit(2)
		return
	if words[0] == "demo":
		var out := words[1] if words[1].is_absolute_path() else ProjectSettings.globalize_path("res://").path_join(words[1])
		quit(_project(out))
		return
	if words[0] == "play":                                   # the second start, inside the new project
		_demo.call_deferred("res://")
		return
	var got: Dictionary = load(here.path_join("sheet_sprite.gd")).read(words[1])
	print("\n".join(got.problems) if not got.problems.is_empty() else "%s: fine. offset %s" % [words[1], got.offset])
	if words[0] == "bake" and got.frames != null:
		var to := words[1].get_basename() + ".tres"
		print("%s: %s" % [to, error_string(ResourceSaver.save(got.frames, to))])
	quit(0 if got.problems.is_empty() else 1)


func check(right: bool, what: String) -> void:
	print("  %s  %s" % ["ok  " if right else "BAD ", what])
	if not right:
		bad.append(what)


## Writes a small project into OUT and starts Godot again inside it. (Without a project Godot would show its project list behind the hero.)
func _project(out: String) -> int:
	DirAccess.make_dir_recursive_absolute(out.path_join("film"))
	_write(out.path_join("film/.gdignore"), "")               # the editor must not import 250 film pictures
	load(here.path_join("demo_hero.gd")).new().pack(out)
	for file: String in ["sheet_sprite.gd", "stage.gd", "demo.gd"]:
		DirAccess.copy_absolute(here.path_join(file), out.path_join(file))
	_write(out.path_join("project.godot"), """config_version=5
[application]
config/name="Sheet demo"
run/main_scene="res://stage.tscn"
[display]
window/size/viewport_width=320
window/size/viewport_height=180
window/size/window_width_override=960
window/size/window_height_override=540
window/stretch/mode="viewport"
window/stretch/scale_mode="integer"
[rendering]
textures/canvas_textures/default_texture_filter=0
renderer/rendering_method="gl_compatibility"
2d/snap/snap_2d_transforms_to_pixel=true
""")
	_write(out.path_join("stage.tscn"), "[gd_scene load_steps=2 format=3]\n\n[ext_resource type=\"Script\" path=\"res://stage.gd\" id=\"1\"]\n\n[node name=\"Stage\" type=\"Node2D\"]\nscript = ExtResource(\"1\")\n")
	var words: PackedStringArray = ["--headless"] if DisplayServer.get_name() == "headless" else ["--rendering-driver", "opengl3", "--audio-driver", "Dummy"]
	words.append_array(["--fixed-fps", "60", "--path", out, "-s", "res://demo.gd", "--", "play", "it"])
	var said: Array = []
	var code := OS.execute(OS.get_executable_path(), words, said, true)
	print("\n".join(said))
	return code


func _demo(out: String) -> void:
	create_timer(40.0).timeout.connect(quit.bind(1))         # never hang: a script error stops _demo without a word
	_broken(out)
	var stage: Node2D = load("res://stage.gd").new()
	stage.by_hand = false
	root.add_child(stage)
	await _play(stage, out)
	print("PASS" if bad.is_empty() else "FAIL: %d" % bad.size())
	quit(0 if bad.is_empty() else 1)


func _write(path: String, text: String) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_string(text)


func _broken(out: String) -> void:                           # a wrong sheet must be named, not shown
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(out.path_join("hero.json")))
	data.frames[3].x = 5000
	data.clips.run.frames.append(99)
	_write(out.path_join("broken.json"), JSON.stringify(data))
	var said: PackedStringArray = load(here.path_join("sheet_sprite.gd")).read(out.path_join("broken.json")).problems
	check(said.size() == 3, "a broken sheet gives 3 complaints: %s" % " / ".join(said))
	DirAccess.remove_absolute(out.path_join("broken.json"))


func _play(stage: Node2D, out: String) -> void:
	var hero: AnimatedSprite2D = stage.hero
	var filmed := DisplayServer.get_name() != "headless"
	var shots: Array[Image] = []
	var events: Array = []
	var now := [0]
	var feet: Array[int] = []
	var longest := 0.0
	hero.hit_started.connect(func(c: StringName) -> void: events.append(["start", c, now[0], hero.frame]))
	hero.hit_ended.connect(func(c: StringName) -> void: events.append(["end", c, now[0], hero.frame]))
	check(stage.problems.is_empty(), "the sheet opens without complaints %s" % stage.problems)
	for i: int in hero.sprite_frames.get_frame_count(&"slash"):
		longest += hero.sprite_frames.get_frame_duration(&"slash", i) / hero.sprite_frames.get_animation_speed(&"slash")
	check(absf(longest - 0.516) < 0.001, "slash lasts %.3f s, as the ms in the JSON say" % longest)
	for i: int in FRAMES:
		now[0] = i
		stage.walk = 1.0 if i > 30 and i < 118 else (-1.0 if i > 172 and i < 225 else 0.0)
		stage.strike = i in [118, 225]
		await process_frame
		if filmed:
			await RenderingServer.frame_post_draw
			var im := root.get_texture().get_image()
			im.save_png(out.path_join("film/%04d.png" % i))
			if i in [10, 40, 45, 50, 55, 121, 130, 133, 142, 190, 235, 244]:
				shots.append(im)
	check(events.size() == 4 and events[0][3] == 2 and events[1][3] == 4, "each slash says start at place 2 and end at place 4: %s" % [events])
	check(hero.flip_h, "the hero looks left after walking back")
	for f: int in hero.sprite_frames.get_frame_count(&"run"):              # the lowest drawn pixel, both sides, must stay at the feet
		var piece: AtlasTexture = hero.sprite_frames.get_frame_texture(&"run", f)
		feet.append(int(piece.margin.position.y + piece.region.size.y + hero.offset.y))
	check(feet.max() - feet.min() <= 4 and feet.max() <= 2, "the feet stay near the line in every run frame: %s" % [feet])
	if filmed:
		await _flip_test(stage, hero)
		var page := Image.create_empty(320 * 4, 180 * 3, false, Image.FORMAT_RGBA8)
		for i: int in shots.size():
			var im := shots[i]
			im.convert(Image.FORMAT_RGBA8)
			page.blit_rect(im, Rect2i(0, 0, 320, 180), Vector2i(i % 4 * 320, i / 4 * 180))
		page.save_png(out.path_join("look.png"))


func _flip_test(stage: Node2D, hero: AnimatedSprite2D) -> void:            # the same picture, mirrored around the feet, pixel by pixel
	stage.set_physics_process(false)
	stage.get_child(0).hide()
	stage.post.hide()
	hero.position = Vector2(160, 150)
	hero.play(&"slash")
	hero.speed_scale = 0.0
	hero.frame = 3
	var two: Array[Image] = []
	for side: bool in [false, true]:
		hero.flip_h = side
		await process_frame
		await RenderingServer.frame_post_draw
		two.append(root.get_texture().get_image())
	two[1].flip_x()
	var used := 0
	var wrong := 0
	for y: int in 180:
		for x: int in 320:
			used += int(two[0].get_pixel(x, y) != two[0].get_pixel(1, 1))
			wrong += int(two[0].get_pixel(x, y) != two[1].get_pixel(x, y))
	check(used > 300 and wrong == 0, "turned around, the picture is the same mirrored at the feet: %d pixels, %d wrong" % [used, wrong])
