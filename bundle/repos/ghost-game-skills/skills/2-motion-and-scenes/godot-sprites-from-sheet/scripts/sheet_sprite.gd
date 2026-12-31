extends AnimatedSprite2D
## Plays a packed sprite sheet: one picture + one JSON. The node's own position is the pivot (the feet), in every frame.
##   const SheetSprite := preload("res://sheet_sprite.gd")
##   var hero := SheetSprite.new()
##   print(hero.open("res://art/hero.json"))     # [] = all fine, else what is wrong in plain words
##   add_child(hero); hero.play(&"run"); hero.face(-1.0)
##   hero.hit_started.connect(func(clip: StringName) -> void: blade.set_deferred("monitoring", true))
##   hero.hit_ended.connect(func(clip: StringName) -> void: blade.set_deferred("monitoring", false))
## JSON: {"image": "hero.png", "frames": [{"x","y","w","h","px","py","ms"}], "clips": {"slash": {"frames": [4,5,6], "loop": false, "hit": [1]}}}
##   px,py: the pivot inside the frame, in pixels. ms: how long the frame stands. "hit" (our own extra word, may be missing):
##   which places in the clip strike, counted from 0. No "hit" in the file? Set  hero.hits[&"slash"] = [1]  in code.

signal hit_started(clip: StringName)
signal hit_ended(clip: StringName)

const TICKS: float = 60.0                    # a clip runs at 60 per second, a frame lasts ms / 1000 * 60 of them

var hits: Dictionary = {}                    # clip name -> Array of places that strike
var _hitting: StringName = &""


func _init() -> void:
	centered = false
	frame_changed.connect(_look)
	animation_changed.connect(_look)
	animation_finished.connect(_close)


## Reads the JSON and fills sprite_frames, offset and hits. Returns the problems, empty when all is well.
func open(json_path: String) -> PackedStringArray:
	var got := read(json_path)
	if got.frames != null:
		sprite_frames = got.frames
		offset = got.offset
		hits = got.hits
	return got.problems


## 1 looks right, -1 looks left, 0 keeps the side. The canvas is even around the pivot, so the feet stay where they are.
func face(side: float) -> void:
	if side != 0.0:
		flip_h = side < 0.0


func _look() -> void:
	var strikes: bool = frame in hits.get(animation, [])
	if _hitting != &"" and (not strikes or _hitting != animation):
		_close()
	if strikes and _hitting == &"":
		_hitting = animation
		hit_started.emit(animation)


func _close() -> void:
	if _hitting != &"":
		var was := _hitting
		_hitting = &""
		hit_ended.emit(was)


## The same without a node: {"frames": SpriteFrames or null, "offset": Vector2, "hits": Dictionary, "problems": PackedStringArray}.
## Save "frames" with ResourceSaver to get a .tres for an AnimatedSprite2D in the editor (centered off, offset as given).
static func read(json_path: String) -> Dictionary:
	var out := {"frames": null, "offset": Vector2.ZERO, "hits": {}, "problems": PackedStringArray()}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(json_path))
	if not (data is Dictionary and data.get("frames") is Array and data.get("clips") is Dictionary):
		out.problems.append("%s: no JSON with \"image\", \"frames\" and \"clips\"" % json_path)
		return out
	var picture := json_path.get_base_dir().path_join(String(data.get("image", "")))
	var sheet := _picture(picture)
	if sheet == null:
		out.problems.append("%s: this picture cannot be read" % picture)
		return out
	# One canvas for all frames: as wide to the left of the pivot as to the right. Then flip_h turns around the feet.
	var half := 0.0
	var above := 0.0
	var below := 0.0
	var good := {}
	for i: int in data.frames.size():
		var f: Dictionary = data.frames[i]
		var box := Rect2(f.get("x", 0), f.get("y", 0), f.get("w", 0), f.get("h", 0))
		var pivot := Vector2(f.get("px", box.size.x / 2.0), f.get("py", box.size.y))
		if box.size.x < 1.0 or box.size.y < 1.0 or not Rect2(Vector2.ZERO, sheet.get_size()).encloses(box):
			out.problems.append("frame %d: %s does not lie inside the picture of %s" % [i, box, sheet.get_size()])
			continue
		if float(f.get("ms", 100)) <= 0.0:
			out.problems.append("frame %d: stands for %s ms, 100 is taken" % [i, f.ms])
		good[i] = {"box": box, "pivot": pivot, "ms": float(f.get("ms", 100)) if float(f.get("ms", 100)) > 0.0 else 100.0}
		half = maxf(half, maxf(pivot.x, box.size.x - pivot.x))
		above = maxf(above, pivot.y)
		below = maxf(below, box.size.y - pivot.y)
	var canvas := Vector2(half * 2.0, above + below)
	var pieces := {}
	for i: int in good:
		var piece := AtlasTexture.new()
		piece.atlas = sheet
		piece.region = good[i].box
		piece.margin = Rect2(Vector2(half, above) - good[i].pivot, canvas - good[i].box.size)
		piece.filter_clip = true             # painted art with a linear filter must not catch colour from its neighbour
		pieces[i] = piece
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	for clip: String in data.clips:
		var c: Dictionary = data.clips[clip]
		frames.add_animation(clip)
		frames.set_animation_speed(clip, TICKS)
		frames.set_animation_loop(clip, bool(c.get("loop", false)))
		for n: Variant in c.get("frames", []):
			if int(n) in pieces:
				frames.add_frame(clip, pieces[int(n)], good[int(n)].ms / 1000.0 * TICKS)
			else:
				out.problems.append("clip %s: there is no good frame %d" % [clip, int(n)])
		if frames.get_frame_count(clip) == 0:
			out.problems.append("clip %s: has no frames" % clip)
		if c.has("hit"):
			out.hits[StringName(clip)] = (c.hit as Array).map(func(n: Variant) -> int: return int(n))
	out.frames = frames
	out.offset = -Vector2(half, above)
	return out


static func _picture(path: String) -> Texture2D:
	if ResourceLoader.exists(path):          # imported by the editor: this is what an exported game has
		return load(path)
	if not FileAccess.file_exists(path):
		return null
	var image := Image.load_from_file(path)
	return null if image == null or image.is_empty() else ImageTexture.create_from_image(image)
