extends CanvasLayer
## Tune how a game feels while it is played: sliders for the numbers of the hero, the camera and whatever you put in the group "tune".
## In the game's first script:   add_child(preload("res://feel/feel_panel.gd").new())      (or as an autoload; take it out before the release)
##   F2 or three fingers: open and shut. The game goes on behind it: move a slider, jump, feel it.
##   F3 or "Before": the old numbers for as long as you like, again: yours. The only fair way to tell whether it is better.
##   "Keep" remembers them for the next start (user://feel.json). "Write into the scripts" changes the numbers in the .gd files, from the project only.
## It finds numbers and yes/no of scripts: `var` and `@export var`. A `const` cannot be changed while the game runs: it says which ones there are.

const FILE := "user://feel.json"
const INK := Color("171a26ee")
const GOLD := Color("ffcf6b")
var knobs: Array[Dictionary] = []           # {node, name, old, now, lo, hi, step, slider, label, script}
var before := false
var box := PanelContainer.new()
var list := VBoxContainer.new()
var told := Label.new()
var fingers := {}
var fixed: PackedStringArray = []


func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS       # also while the game is paused or frozen
	box.visible = false
	_dress()
	await get_tree().process_frame                # first let the scene make its nodes
	collect()
	_load()


## Everything worth turning: the group "tune", else the player, the cameras and the main scene.
func collect() -> void:
	knobs.clear()
	fixed.clear()
	for c in list.get_children(): c.free()
	var who: Array = get_tree().get_nodes_in_group("tune")
	if who.is_empty():
		who = get_tree().get_nodes_in_group("player")
		var scene := get_tree().current_scene if get_tree().current_scene else get_parent()
		if who.is_empty(): who = (scene.find_children("*", "CharacterBody2D", true, false) + scene.find_children("*", "CharacterBody3D", true, false)).slice(0, 1)
		for kind in ["Camera2D", "Camera3D", "SpringArm3D"]:      # in 3D the script often sits on what carries the camera
			for c: Node in scene.find_children("*", kind, true, false).slice(0, 1):
				while c and c != scene and c.get_script() == null: c = c.get_parent()
				if c and c != scene and not c in who: who.append(c)
		who.append(scene)
	for n: Node in who:
		if n == self or n.get_script() == null: continue
		var rows: Array[Dictionary] = []
		for v in n.get_property_list():
			if not v.usage & PROPERTY_USAGE_SCRIPT_VARIABLE or not typeof(n.get(v.name)) in [TYPE_FLOAT, TYPE_INT, TYPE_BOOL] or str(v.name).begins_with("_"): continue
			if v.hint == PROPERTY_HINT_ENUM: continue
			var shown: bool = v.usage & PROPERTY_USAGE_EDITOR
			var at := _line(n.get_script(), v.name)
			if not shown and (at.is_empty() or is_zero_approx(float(at.value))): continue       # counters and states begin at zero: no number to turn
			rows.append(_knob(n, v, shown))
		rows.sort_custom(func(a, b): return a.shown and not b.shown)
		for name: String in n.get_script().get_script_constant_map():
			if n.get_script().get_script_constant_map()[name] is float or n.get_script().get_script_constant_map()[name] is int: fixed.append("%s: %s" % [n.name, name])
		if rows.is_empty(): continue
		_words(str(n.name), 17, GOLD)
		for r in rows: _show(r)
	if not fixed.is_empty(): _words("Fixed as const, so not to be turned here. Write @export var instead:\n" + ", ".join(fixed.slice(0, 12)), 13, Color("aab0c4"))
	if knobs.is_empty(): _words("No numbers found. Put the nodes to be tuned into the group \"tune\".", 14, Color.WHITE)


func _knob(n: Node, v: Dictionary, shown: bool) -> Dictionary:
	var x: Variant = n.get(v.name)
	var hi := maxf(absf(float(x)) * 3.0, 1.0)
	var k := {"node": n, "name": str(v.name), "old": x, "now": x, "lo": -hi if float(x) < 0 else 0.0, "hi": hi if float(x) >= 0 else 0.0, "step": 1.0 if x is int else hi / 300.0, "shown": shown, "bool": x is bool}
	if v.hint == PROPERTY_HINT_RANGE:                                 # @export_range(0, 900, 10) says it itself
		var r: PackedStringArray = str(v.hint_string).split(",")
		k.lo = float(r[0])
		k.hi = float(r[1])
		if r.size() > 2 and r[2].is_valid_float(): k.step = float(r[2])
	return k


func _show(k: Dictionary) -> void:
	knobs.append(k)
	var row := VBoxContainer.new()
	row.add_theme_constant_override("separation", 0)
	k.label = Label.new()
	k.label.add_theme_font_size_override("font_size", 14)
	row.add_child(k.label)
	if k.bool:
		k.slider = CheckButton.new()
		k.slider.toggled.connect(func(on): turn(k, on))
	else:
		k.slider = HSlider.new()
		k.slider.min_value = k.lo
		k.slider.max_value = k.hi
		k.slider.step = k.step
		k.slider.allow_greater = true
		k.slider.allow_lesser = true
		k.slider.value_changed.connect(func(x): turn(k, x))
	k.slider.custom_minimum_size = Vector2(0, 34)                     # a thumb has to hit it
	if not k.bool:                                                    # the track must be seen over any picture
		k.slider.add_theme_stylebox_override("slider", _flat(Color("59617c"), 3, 3))
		k.slider.add_theme_stylebox_override("grabber_area", _flat(GOLD, 3, 3))
		k.slider.add_theme_stylebox_override("grabber_area_highlight", _flat(GOLD, 3, 3))
	k.slider.focus_mode = Control.FOCUS_NONE                          # else the arrow keys turn sliders instead of moving the hero
	row.add_child(k.slider)
	list.add_child(row)
	_paint(k)


## Sets one number, at once, in the running game.
func turn(k: Dictionary, x: Variant) -> void:
	k.now = bool(x) if k.bool else roundi(x) if k.old is int else float(x)
	if before: swap()
	if is_instance_valid(k.node): k.node.set(k.name, k.now)
	_paint(k)


## Before and after, with one key.
func swap() -> void:
	before = not before
	for k in knobs: if is_instance_valid(k.node): k.node.set(k.name, k.old if before else k.now)
	say("BEFORE: the old numbers. F3 for yours" if before else "Yours")


func _paint(k: Dictionary) -> void:
	var changed: bool = k.now != k.old
	k.label.text = "%s   %s%s" % [k.name, _num(k.now), "   (was %s)" % _num(k.old) if changed else ""]
	k.label.modulate = GOLD if changed else Color.WHITE
	if k.bool: k.slider.set_pressed_no_signal(k.now)
	else: k.slider.set_value_no_signal(k.now)


func _num(x: Variant) -> String:
	return str(x) if not x is float else String.num(x, 0 if absf(x) >= 100 else 2 if absf(x) >= 1 else 3)


func changed() -> Array:
	return knobs.filter(func(k): return k.now != k.old)


func keep() -> void:
	var all := {}
	for k in changed(): all[_key(k)] = k.now
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify(all, " "))
	say("%d numbers kept for the next start" % all.size())


func _load() -> void:
	var all: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE)) if FileAccess.file_exists(FILE) else null
	if not all is Dictionary: return
	for k in knobs: if all.has(_key(k)): turn(k, all[_key(k)])


func _key(k: Dictionary) -> String: return "%s %s" % [str(k.node.get_script().resource_path), k.name]


## Where a number stands in its script: {"n": line, "value": "200.0", "text": the whole line}. Only a plain number, no sum.
func _line(s: Script, name: String) -> Dictionary:
	var lines := s.source_code.split("\n")
	var find := RegEx.create_from_string("^(@\\w+(\\([^)]*\\))?\\s+)*(static\\s+)?var\\s+%s\\s*(:\\s*\\w+\\s*)?:?=\\s*(-?[0-9][0-9_]*(?:\\.[0-9]*)?|true|false)(?=\\s*(?:#|:|$))" % name)
	for i in lines.size():
		var m := find.search(lines[i])
		if m: return {"n": i, "value": m.get_string(5), "text": lines[i], "from": m.get_start(5), "to": m.get_end(5)}
	return {}


## Puts your numbers into the .gd files. Never in an exported game. What a scene (.tscn) sets by itself wins over the script: it says so.
func write_scripts() -> void:
	if not OS.has_feature("editor") and not FileAccess.file_exists("res://project.godot"): return say("Only from the project, not in an exported game")
	var done := 0
	var not_done: PackedStringArray = []
	for k in changed():
		var s: Script = k.node.get_script()
		var at := _line(s, k.name)
		var stored: Variant = s.get_property_default_value(k.name)
		if at.is_empty() or not s.resource_path.ends_with(".gd"): not_done.append(k.name + " (no plain number)"); continue
		if stored != null and stored != k.old: not_done.append(k.name + " (set in the scene, change it there)"); continue
		var lines := s.source_code.split("\n")
		lines[at.n] = str(at.text).substr(0, at.from) + (str(k.now) if not k.now is float else String.num(k.now, 3) if "." in String.num(k.now, 3) else String.num(k.now, 3) + ".0") + str(at.text).substr(at.to)
		s.source_code = "\n".join(lines)
		var f := FileAccess.open(s.resource_path, FileAccess.WRITE)
		if f == null: not_done.append(k.name + " (cannot write)"); continue
		f.store_string(s.source_code)
		f.close()
		print("%s: %s %s -> %s" % [s.resource_path, k.name, _num(k.old), _num(k.now)])
		done += 1
		k.old = k.now
		_paint(k)
	if FileAccess.file_exists(FILE) and not_done.is_empty(): DirAccess.remove_absolute(FILE)      # it stands in the script now
	say("%d written into the scripts%s" % [done, ". Not: " + ", ".join(not_done) if not_done else ""])


func say(what: String) -> void:
	told.text = what
	told.visible = true


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.physical_keycode == KEY_F2 or e.keycode == KEY_F2: box.visible = not box.visible
		elif e.physical_keycode == KEY_F3 or e.keycode == KEY_F3: swap()
		if e.keycode == KEY_F2 or e.physical_keycode == KEY_F2: _mouse(box.visible)
	elif e is InputEventScreenTouch:
		if e.pressed: fingers[e.index] = true
		else: fingers.erase(e.index)
		if fingers.size() == 3 and e.pressed: box.visible = not box.visible


## A game that holds the mouse for looking round lets it go while the panel is open
var held := Input.MOUSE_MODE_VISIBLE
func _mouse(open: bool) -> void:
	if open:
		held = Input.mouse_mode
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else: Input.mouse_mode = held


func _words(t: String, size: int, color: Color) -> void:
	var l := Label.new()
	l.text = t
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	list.add_child(l)


func _flat(color: Color, round_: int, wide: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.set_corner_radius_all(round_)
	s.content_margin_left = wide
	s.content_margin_right = wide
	s.content_margin_top = minf(wide, 6)
	s.content_margin_bottom = minf(wide, 6)
	return s


func _dress() -> void:
	var look := StyleBoxFlat.new()
	look.bg_color = INK
	look.set_content_margin_all(12)
	look.corner_radius_top_left = 14
	look.corner_radius_bottom_left = 14
	box.add_theme_stylebox_override("panel", look)
	box.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	box.custom_minimum_size.x = 300
	box.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	add_child(box)
	var all := VBoxContainer.new()
	box.add_child(all)
	var bar := HFlowContainer.new()
	all.add_child(bar)
	for b: Array in [["Before (F3)", swap], ["Keep", keep], ["Write into the scripts", write_scripts], ["Shut (F2)", func(): box.visible = false; _mouse(false)]]:
		var button := Button.new()
		button.text = b[0]
		button.focus_mode = Control.FOCUS_NONE
		button.custom_minimum_size.y = 40
		button.add_theme_stylebox_override("normal", _flat(Color("4a526e"), 8, 10))
		button.add_theme_stylebox_override("hover", _flat(Color("626c90"), 8, 10))
		button.add_theme_stylebox_override("pressed", _flat(Color("8a6a24"), 8, 10))
		button.pressed.connect(b[1])
		bar.add_child(button)
	told.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	told.add_theme_font_size_override("font_size", 14)
	told.add_theme_color_override("font_color", GOLD)
	told.visible = false
	all.add_child(told)
	var roll := ScrollContainer.new()
	roll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	roll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	all.add_child(roll)
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	roll.add_child(list)
