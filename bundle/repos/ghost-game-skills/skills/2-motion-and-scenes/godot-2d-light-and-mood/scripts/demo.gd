extends SceneTree
## Builds the mood scene, tests it, and takes pictures. Prints PASS or FAIL, exit code 0 or 1. Works from any folder, needs no project.
##   godot --headless -s scripts/demo.gd -- demo OUT                                    tests, and a small project to open in Godot
##   xvfb-run -a godot --rendering-driver opengl3 -s scripts/demo.gd -- demo OUT        the same + hours.png and quality.png
##   ... -- demo OUT film                                                               and film/0000.png ... of a walk into the night
## In the project: left and right = walk along, up and down = the hour, 1 2 3 = quality.

const SHOTS: Array = [7.0, 12.0, 17.0, 19.0, 20.5, 22.0]
const FRAMES: int = 90                          # at 20 a second

var bad: PackedStringArray = []


func _initialize() -> void:
	var words := OS.get_cmdline_user_args()
	if words.size() >= 2 and words[0] == "demo":
		quit(_project(words[1] if words[1].is_absolute_path() else ProjectSettings.globalize_path("res://").path_join(words[1]), "film" in words))
	elif words.size() == 2 and words[0] == "play":
		_demo.call_deferred()
	else:
		print("say: demo OUT")
		quit(2)


## Writes a small project into OUT and starts Godot again inside it.
func _project(out: String, film: bool) -> int:
	var here: String = (get_script() as Script).resource_path.get_base_dir()
	DirAccess.make_dir_recursive_absolute(out.path_join("film"))
	_write(out.path_join("film/.gdignore"), "")
	for file: String in ["demo.gd", "mood_scene.gd", "mood_paint.gd", "mood_hours.gd", "mood_lamp.gd", "mood_sky.gdshader", "mood_layer.gdshader", "mood_mist.gdshader", "mood_water.gdshader", "mood_water_low.gdshader"]:
		DirAccess.copy_absolute(here.path_join(file), out.path_join(file))
	_write(out.path_join("project.godot"), "config_version=5\n[application]\nconfig/name=\"Mood demo\"\nrun/main_scene=\"res://main.tscn\"\n[display]\nwindow/size/viewport_width=960\nwindow/size/viewport_height=540\nwindow/stretch/mode=\"canvas_items\"\n[rendering]\nrenderer/rendering_method=\"gl_compatibility\"\n")
	_write(out.path_join("main.gd"), """extends "res://mood_scene.gd"
var hour: float = 20.0
func _process(delta: float) -> void:
	super(delta)
	camera.position.x = clampf(camera.position.x + Input.get_axis("ui_left", "ui_right") * 220.0 * delta, 480.0, 1560.0)
	hour += Input.get_axis("ui_down", "ui_up") * 2.0 * delta
	set_hour(hour)
func _unhandled_key_input(e: InputEvent) -> void:
	if e.keycode in [KEY_1, KEY_2, KEY_3]:
		set_quality(e.keycode - KEY_1)
""")
	_write(out.path_join("main.tscn"), "[gd_scene load_steps=2 format=3]\n[ext_resource type=\"Script\" path=\"res://main.gd\" id=\"1\"]\n[node name=\"Main\" type=\"Node2D\"]\nscript = ExtResource(\"1\")\n")
	var words: PackedStringArray = ["--headless"] if DisplayServer.get_name() == "headless" else ["--rendering-driver", "opengl3", "--audio-driver", "Dummy"]
	words.append_array(["--fixed-fps", "20", "--path", out, "-s", "res://demo.gd", "--", "play", "film" if film else "no"])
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
	create_timer(120.0).timeout.connect(quit.bind(1))         # never hang: a script error stops _demo without a word
	var start := Time.get_ticks_msec()
	var place: Node2D = load("res://mood_scene.gd").new()
	root.add_child(place)
	print("  built in %d ms" % (Time.get_ticks_msec() - start))
	await process_frame
	place.set_hour(12.0)
	check(place._lamps[0].power < 0.05 and place._room.color.get_luminance() > 0.9, "at noon the lamps are out and the room is bright")
	place.set_hour(23.0)
	check(place._lamps[0].power > 1.0 and place._room.color.b > place._room.color.r, "at night the lamps burn and the shade is blue, not grey")
	var one: Color = place._room.color
	place.set_hour(0.0)
	check(absf(one.b - place._room.color.b) < 0.05, "no jump at midnight")
	place.set_quality(0)
	check(not place._lamps[0].light.shadow_enabled and place._water.material == place._water.get_meta("low") and place.hero.texture is ImageTexture, "quality 0 has no shadows, no mirror, no normal maps")
	place.set_quality(2)
	check(place._lamps[0].light.shadow_enabled and place.hero.texture is CanvasTexture, "quality 2 has all of it again")
	if DisplayServer.get_name() != "headless":
		await _pictures(place)
	print("PASS" if bad.is_empty() else "FAIL: %d" % bad.size())
	quit(0 if bad.is_empty() else 1)


func _shot() -> Image:
	for i: int in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	im.convert(Image.FORMAT_RGBA8)
	return im


func _pictures(place: Node2D) -> void:
	var page := Image.create_empty(960 * 2, 540 * 3, false, Image.FORMAT_RGBA8)
	for i: int in SHOTS.size():
		place.set_hour(SHOTS[i])
		page.blit_rect(await _shot(), Rect2i(0, 0, 960, 540), Vector2i(i % 2 * 960, i / 2 * 540))
	page.save_png("res://hours.png")
	page = Image.create_empty(960 * 3, 540, false, Image.FORMAT_RGBA8)
	place.set_hour(21.0)
	for level: int in 3:
		place.set_quality(level)
		var im: Image = await _shot()
		page.blit_rect(im, Rect2i(0, 0, 960, 540), Vector2i(level * 960, 0))
		var from := Time.get_ticks_usec()
		for i: int in 10:
			await process_frame
			root.get_texture().get_image()                       # waits until the picture is really finished
		print("  quality %d: %.1f ms a frame on this machine" % [level, (Time.get_ticks_usec() - from) / 10000.0])
		if level == 2:
			check(im.get_pixel(420, 380) != page.get_pixel(420, 380), "the mirror changes the picture")
	page.save_png("res://quality.png")
	for i: int in FRAMES if "film" in OS.get_cmdline_user_args() else 0:                                      # a walk through the evening
		var t := i / float(FRAMES - 1)
		place.set_hour(lerpf(18.2, 22.0, smoothstep(0.0, 1.0, t)))
		place.camera.position.x = lerpf(500, 900, smoothstep(0.0, 1.0, t))
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://film/%04d.png" % i)
