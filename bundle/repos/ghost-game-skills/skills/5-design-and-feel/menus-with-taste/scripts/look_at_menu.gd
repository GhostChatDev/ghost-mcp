extends SceneTree
## Looks at a menu or HUD of a Godot game the way a stranger does, and measures what eyes miss. Needs a screen, or xvfb-run:
##   xvfb-run -a -s "-screen 0 2000x2000x24" godot --path GAME -s /full/path/look_at_menu.gd --rendering-driver opengl3 --audio-driver Dummy \
##     -- res://ui/title.tscn /full/path/OUT [press=Continue] [sizes=390x844,844x390,1280x720] [hud]
## Writes OUT/sheet.png (as it is, squinted, grey), one picture for each size, OUT/report.json. MEND = measured fault (exit 1), LOOK = for
## your eyes. press= presses a button first, by its words or its node's name. hud = nothing has to be chosen. Sizes are in points, as a phone counts.

const TEXTS: PackedStringArray = ["font_color", "font_pressed_color", "font_hover_color", "font_focus_color", "font_hover_pressed_color", "font_disabled_color", "default_color", "font_uneditable_color", "font_placeholder_color", "font_selected_color"]
var lines: Array[Dictionary] = []
var shots: Array[Image] = []
var scene_path := ""
var out := ""
var press := ""
var hud := false


func _initialize() -> void:
	var sizes := "390x844,844x390,1280x720"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("press="): press = a.substr(6)
		elif a.begins_with("sizes="): sizes = a.substr(6)
		elif a == "hud": hud = true
		elif scene_path == "": scene_path = a
		else: out = a
	if out == "" or not ResourceLoader.exists(scene_path):
		print("There is no scene %s. Use: -- res://ui/title.tscn /full/path/OUT [press=Continue] [sizes=390x844,1280x720] [hud]" % scene_path)
		quit(2)
		return
	if DisplayServer.get_name() == "headless":
		print("Needs a screen: leave --headless out, or put xvfb-run -a in front")
		quit(2)
		return
	DirAccess.make_dir_recursive_absolute(out)
	for s in sizes.split(","):
		await _one(Vector2i(int(s.get_slice("x", 0)), int(s.get_slice("x", 1))))
	_sheet()
	_report()


func _add(kind: String, at: String, text: String) -> void:
	for l in lines:
		if l.kind == kind and l.text == text: return
	lines.append({"kind": kind, "at": at, "text": text})


func _frames(n: int) -> void:
	for i in n: await process_frame


func _picture() -> Image:
	await RenderingServer.frame_post_draw
	var i := root.get_texture().get_image()
	i.convert(Image.FORMAT_RGB8)
	return i


func _words(c: Control) -> String:
	var t := ""
	if c is RichTextLabel: t = c.get_parsed_text()
	elif "text" in c: t = str(c.text)
	if t == "" and c is LineEdit: t = c.placeholder_text
	return c.atr(t).strip_edges().replace("\n", " ")


func _name(c: Control) -> String:
	var t := _words(c)
	if t == "": t = str(c.get("accessibility_name")) if c.get("accessibility_name") else c.tooltip_text
	return t.left(40)


## Where it is on the glass, in points
func _where(c: Control, per: float) -> Rect2:
	var r: Rect2 = root.get_final_transform() * (c.get_global_transform_with_canvas() * Rect2(Vector2.ZERO, c.size))
	return Rect2(r.position / per, r.size / per)


func _scrolls(c: Node) -> bool:
	while c != null:
		if c is ScrollContainer: return true
		c = c.get_parent()
	return false


func _shown(c: Control) -> bool:
	var a := 1.0
	var n: Node = c
	while n is CanvasItem:
		a *= n.modulate.a
		n = n.get_parent()
	return c.is_visible_in_tree() and a * c.self_modulate.a > 0.05 and c.size.x > 0 and c.size.y > 0


static func _lum(c: Color) -> float:
	var l := c.srgb_to_linear()
	return 0.2126 * l.r + 0.7152 * l.g + 0.0722 * l.b


static func _contrast(a: Color, b: Color) -> float:
	var x := _lum(a)
	var y := _lum(b)
	return (maxf(x, y) + 0.05) / (minf(x, y) + 0.05)


func _tap(c: Control) -> void:
	var at: Vector2 = root.get_final_transform() * (c.get_global_transform_with_canvas() * (c.size / 2))
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = at
		e.global_position = at
		root.push_input(e)
		await _frames(4)


func _one(size: Vector2i) -> void:
	var at := "%dx%d" % [size.x, size.y]
	var phone := mini(size.x, size.y) < 500
	var per := 2.0 if phone else 1.0                       # two pixels for one point on a phone
	root.mode = Window.MODE_WINDOWED
	var glass := Vector2i(size * per)
	for i in 40:                                            # a window needs a moment before it takes a size
		if i % 10 == 0: root.size = glass
		await create_timer(0.03).timeout
		if root.size == glass and i > 2 and root.get_texture().get_size() == Vector2(glass): break
	if root.size != glass: _add("LOOK", at, "the window became %s instead: give xvfb-run a bigger screen" % root.size)
	var scene: Node = load(scene_path).instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(1.6).timeout
	if press != "":
		var hit := false
		for b: BaseButton in _all().filter(func(c): return c is BaseButton and _shown(c)):
			if press.to_lower() in _name(b).to_lower() or press.to_lower() == str(b.name).to_lower():
				await _tap(b)
				hit = true
				break
		if not hit: _add("MEND", at, "nothing called \"%s\" can be pressed" % press)
		await create_timer(1.3).timeout
	var chosen := root.gui_get_focus_owner()
	Engine.time_scale = 0.0                                  # everything holds still for the two pictures
	await _frames(2)
	var all := _all().filter(_shown)
	var with_words := await _picture()
	with_words.save_png(out.path_join(at + ".png"))
	shots.append(with_words)
	if not all.any(func(c): return _words(c) != "" or c is BaseButton):
		_add("LOOK", at, "NOTHING WAS MEASURED: no words or buttons are nodes here, the scene draws them by hand. Only the pictures count")
	if _bars(with_words, glass) < 0.8 and root.content_scale_aspect == Window.CONTENT_SCALE_ASPECT_KEEP: _add("LOOK", at, "%d percent of this screen stay black: stretch aspect \"expand\" and an own arrangement would use them" % roundi((1.0 - _bars(with_words, glass)) * 100))
	_measure(all, at, phone, per, size, with_words, await _without_words(all))
	Engine.time_scale = 1.0
	if not phone: await _keys(all, at, per, chosen)
	await _covered(all, at)
	current_scene = null
	for n in root.get_children():
		if n == scene: n.free()
	await _frames(2)


func _bars(picture: Image, glass: Vector2i) -> float:
	var shape := picture.get_width() / float(picture.get_height())
	return minf(shape / (glass.x / float(glass.y)), (glass.x / float(glass.y)) / shape)


func _all() -> Array:
	return root.find_children("*", "Control", true, false)


## The same picture, only the letters' own colour gone: outlines and shadows stay, they are part of the ground
func _without_words(all: Array) -> Image:
	var back: Array = []
	for c: Control in all:
		if _words(c) == "": continue
		for t in TEXTS:
			if not c.has_theme_color(t): continue
			back.append([c, t, c.has_theme_color_override(t), c.get_theme_color(t)])
			c.add_theme_color_override(t, Color(c.get_theme_color(t), 0.0))
	await _frames(2)
	var i := await _picture()
	for b in back:
		if b[2]: b[0].add_theme_color_override(b[1], b[3])
		else: b[0].remove_theme_color_override(b[1])
	await _frames(2)
	return i


func _measure(all: Array, at: String, phone: bool, per: float, size: Vector2i, with_words: Image, without: Image) -> void:
	var grey := 0
	var plain := 0
	var kinds := {}
	var looks := {}
	var glass := Rect2(Vector2.ZERO, Vector2(size)).grow(1.0)
	for c: Control in all:
		var r := _where(c, per)
		var words := _words(c).left(40)
		var scale := r.size.x / c.size.x
		if words != "":
			var key := "normal_font_size" if c is RichTextLabel else "font_size"
			var points := c.get_theme_font_size(key) * scale
			if c is Label and c.label_settings: points = c.label_settings.font_size * scale
			kinds[roundi(points)] = true
			if points < (13.0 if phone else 12.0): _add("MEND", at, "\"%s\" is %.0f points, too small to read" % [words, points])
			var font: Font = c.label_settings.font if c is Label and c.label_settings and c.label_settings.font else c.get_theme_font("normal_font" if c is RichTextLabel else "font")
			if font == ThemeDB.fallback_font: plain += 1
			if _cut(c, font): _add("MEND", at, "\"%s\" is cut off" % words)
			if not (c is BaseButton and c.disabled):
				var got := _readable(Rect2i(Rect2(r.position * per, r.size * per)), with_words, without)
				var need := 3.0 if points >= 24.0 else 4.5
				if got > 0.0 and got < need: _add("MEND", at, "\"%s\" is hard to read: contrast %.1f, needs %.1f" % [words, got, need])
		if c is BaseButton or c is Slider or c is LineEdit or c is TextEdit:
			if c is BaseButton or c is LineEdit or c is TextEdit:
				var box: StyleBox = c.get_theme_stylebox("normal") if c.has_theme_stylebox("normal") else null
				if box and box == ThemeDB.get_default_theme().get_stylebox("normal", "Button" if c is BaseButton else "LineEdit") and not c.get("flat"): grey += 1
				if c is BaseButton: looks["%d %s %s %d" % [roundi(r.size.y), box, c.get_theme_color("font_color") if c.has_theme_color("font_color") else "", c.get_theme_font_size("font_size")]] = looks.get("%d %s %s %d" % [roundi(r.size.y), box, c.get_theme_color("font_color") if c.has_theme_color("font_color") else "", c.get_theme_font_size("font_size")], 0) + 1
			if _name(c) == "": _add("MEND", at, "%s has no words: give it a tooltip_text or accessibility_name" % c.name)
			var least := Vector2(44, 24) if c is HSlider else Vector2(44, 44)
			if phone and (r.size.x < least.x or r.size.y < least.y): _add("MEND", at, "\"%s\" is %.0f x %.0f points, a finger needs %d x %d" % [_name(c) if _name(c) else str(c.name), r.size.x, r.size.y, least.x, least.y])
		if (words != "" or c is BaseButton or c is Slider) and not glass.encloses(r) and not _scrolls(c):
			_add("MEND", at, "\"%s\" hangs over the edge of the screen" % (words if words else str(c.name)))
	if grey: _add("LOOK", at, "%d controls still wear Godot's own grey look" % grey)
	if plain: _add("LOOK", at, "%d texts in Godot's own letters: get some with get_font.mjs" % plain)
	if kinds.size() > 6:
		var list := kinds.keys()
		list.sort()
		_add("LOOK", at, "%d letter sizes (%s): 4 or 5 are enough" % [kinds.size(), ", ".join(list.map(func(k): return str(k)))])
	if looks.size() == 1 and looks.values()[0] >= 3: _add("LOOK", at, "all %d buttons look the same: which one comes first?" % looks.values()[0])


func _cut(c: Control, font: Font) -> bool:
	if c is RichTextLabel: return not c.fit_content and not c.scroll_active and c.get_content_height() > c.size.y + 2
	if c is Label:
		if c.get_line_count() > c.get_visible_line_count(): return true
		return c.autowrap_mode == TextServer.AUTOWRAP_OFF and (c.clip_text or c.text_overrun_behavior != TextServer.OVERRUN_NO_TRIMMING) and font.get_multiline_string_size(c.atr(c.text), HORIZONTAL_ALIGNMENT_LEFT, -1, c.get_theme_font_size("font_size")).x > c.size.x + 2
	if c is Button: return (c.clip_text or c.text_overrun_behavior != TextServer.OVERRUN_NO_TRIMMING) and font.get_string_size(c.atr(c.text), HORIZONTAL_ALIGNMENT_LEFT, -1, c.get_theme_font_size("font_size")).x > c.size.x + 2
	return false


## Letters are where the two pictures differ. A tenth of them may be worse than the answer. 0 = no letters seen.
func _readable(box: Rect2i, a: Image, b: Image) -> float:
	box = box.intersection(Rect2i(Vector2i.ZERO, a.get_size()))
	var strong := 0.0
	var found: Array = []
	var step := maxi(1, int(sqrt(box.get_area() / 12000.0)))
	for y in range(box.position.y, box.end.y, step):
		for x in range(box.position.x, box.end.x, step):
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			var d := absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b)
			if d > 0.02:
				strong = maxf(strong, d)
				found.append([d, p, q])
	var values: Array = []
	for f in found:
		if f[0] > strong * 0.6: values.append(_contrast(f[1], f[2]))     # the soft rims of letters do not count
	if values.size() < 6: return 0.0
	values.sort()
	return values[values.size() / 10]


func _keys(all: Array, at: String, per: float, chosen: Control) -> void:
	var can := all.filter(func(c): return c.focus_mode == Control.FOCUS_ALL and not (c is BaseButton and c.disabled))
	if can.is_empty() or hud: return
	if chosen == null: _add("MEND", at, "nothing is chosen when the screen opens: call grab_focus(), a gamepad cannot start")
	var start: Control = chosen if chosen else can[0]
	var reached := {start: true}
	var todo: Array = [start]
	while todo:
		var c: Control = todo.pop_back()
		for s in 4:
			var n := c.find_valid_focus_neighbor(s)
			if n and not reached.has(n):
				reached[n] = true
				todo.append(n)
	for c: Control in can:
		if not reached.has(c) and _shown(c): _add("MEND", at, "\"%s\" cannot be reached with a gamepad" % (_name(c) if _name(c) else str(c.name)))
	# Does the chosen one look different? Two pictures: chosen, and another one chosen
	if can.size() < 2: return
	for i in mini(can.size(), 16):
		var c: Control = can[i]
		c.grab_focus()
		await create_timer(0.35).timeout
		var on := await _picture()
		can[(i + 1) % can.size()].grab_focus()
		await create_timer(0.35).timeout
		var off := await _picture()
		var r := Rect2i(_where(c, 1.0).grow(28)).intersection(Rect2i(Vector2i.ZERO, on.get_size()))
		var other := Rect2i(_where(can[(i + 1) % can.size()], 1.0).grow(4))
		var changed := 0
		for y in range(r.position.y, r.end.y, 2):
			for x in range(r.position.x, r.end.x, 2):
				if other.has_point(Vector2i(x, y)): continue
				var p := on.get_pixel(x, y)
				var q := off.get_pixel(x, y)
				if absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b) > 0.4: changed += 1     # a trace brighter is not seen
		if changed < 12: _add("MEND", at, "\"%s\" does not show that it is chosen" % (_name(c) if _name(c) else str(c.name)))
	if chosen: chosen.grab_focus()


## Something invisible on top swallows the finger
func _covered(all: Array, at: String) -> void:
	for c: Control in all:
		if not (c is BaseButton) or c.disabled or c.mouse_filter == Control.MOUSE_FILTER_IGNORE or not is_instance_valid(c): continue
		var e := InputEventMouseMotion.new()
		e.position = root.get_final_transform() * (c.get_global_transform_with_canvas() * (c.size / 2))
		e.global_position = e.position
		if not Rect2(Vector2.ZERO, root.size).has_point(e.position): continue
		root.push_input(e)
		await process_frame
		var top := root.gui_get_hovered_control()
		if top != c and not (top and c.is_ancestor_of(top)):
			_add("MEND", at, "%s lies over \"%s\" and swallows the press: set its mouse_filter to Ignore" % [str(top.name) if top else "something", _name(c) if _name(c) else str(c.name)])


func _sheet() -> void:
	const HIGH := 400
	var wide := 12
	for s in shots: wide += roundi(s.get_width() * float(HIGH) / s.get_height()) + 12
	var sheet := Image.create(wide, HIGH * 3 + 48, false, Image.FORMAT_RGB8)
	sheet.fill(Color(0.46, 0.46, 0.46))
	var x := 12
	for s in shots:
		var small: Image = s.duplicate()
		small.resize(roundi(s.get_width() * float(HIGH) / s.get_height()), HIGH, Image.INTERPOLATE_LANCZOS)
		var blur: Image = small.duplicate()
		blur.resize(maxi(2, small.get_width() / 22), HIGH / 22, Image.INTERPOLATE_LANCZOS)
		blur.resize(small.get_width(), HIGH, Image.INTERPOLATE_CUBIC)
		var dull: Image = small.duplicate()
		dull.adjust_bcs(1.0, 1.0, 0.0)
		for row in 3: sheet.blit_rect([small, blur, dull][row], Rect2i(Vector2i.ZERO, small.get_size()), Vector2i(x, 12 + row * (HIGH + 12)))
		x += small.get_width() + 12
	sheet.save_png(out.path_join("sheet.png"))


func _report() -> void:
	lines.sort_custom(func(a, b): return a.kind > b.kind)
	var file := FileAccess.open(out.path_join("report.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify({"scene": scene_path, "lines": lines}, " "))
	file.close()
	# The same fault in many places is one line with a count; report.json keeps them all
	var rx := RegEx.create_from_string("\"[^\"]*\"|@\\w+@\\d+|[\\d.]+")
	var kinds := {}
	for l in lines:
		var k: String = l.kind + rx.sub(l.text, "#", true)
		if not kinds.has(k): kinds[k] = []
		kinds[k].append(l)
	var mend := 0
	var all := 0
	for same: Array in kinds.values():
		for l in same.slice(0, 1 if same.size() > 3 else 3):
			all += 1
			mend += int(l.kind == "MEND")
			print("%s [%s] %s%s" % [l.kind, l.at, l.text, " (and %d more like this)" % (same.size() - 1) if same.size() > 3 else ""])
	print("%d to mend, %d to look at. Now open %s: as it is, squinted, grey. Numbers do not see beauty." % [mend, all - mend, out.path_join("sheet.png")])
	quit(1 if mend else 0)
