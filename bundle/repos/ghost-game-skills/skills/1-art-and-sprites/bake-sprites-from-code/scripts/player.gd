extends Node2D
## A tiny player for a baked sheet (the hero.png + hero.json that sprite-sheet-packer writes).
## The node's position is the FOOT point. play("idle"); walk(distance_moved); face = -1 mirrors round the feet.
##   var hero = load("res://player.gd").new(); hero.load_sheet("res://art/hero.json"); add_child(hero)

signal hit(clip: String, frame: int)
signal finished(clip: String)

var data := {}
var sheet: Texture2D
var clip := "idle"
var frame := 0                 # inside the clip
var face := 1
var speed := 1.0
var _ticks := 0.0
var _gone := 0.0


func load_sheet(json_path: String) -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string(json_path))
	var img := Image.load_from_file(json_path.get_base_dir().path_join(data.image))
	img.fix_alpha_edges()                       # soft painted edges + linear filter: no dark seam
	sheet = ImageTexture.create_from_image(img)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	play("idle" if data.clips.has("idle") else data.clips.keys()[0])


func play(name: String) -> void:
	clip = name
	frame = 0
	_ticks = 0.0
	_gone = 0.0
	queue_redraw()


func _record(i: int) -> Dictionary:
	return data.frames[int(data.clips[clip].frames[i])]


## One-shots and idle run by time; a clip with a "cycle" (a walk) runs only through walk().
func _physics_process(delta: float) -> void:
	if data.is_empty() or data.clips[clip].has("cycle"):
		return
	_ticks += delta * 60.0 * speed
	var c: Dictionary = data.clips[clip]
	while _ticks >= float(_record(frame).ticks):
		_ticks -= float(_record(frame).ticks)
		if frame + 1 == c.frames.size() and not c.loop:
			_ticks = 0.0
			finished.emit(clip)
			return
		frame = (frame + 1) % int(c.frames.size())
		if c.has("hit") and c.hit.has(float(frame)):
			hit.emit(clip, frame)
		queue_redraw()


## Call with the pixels the figure moved this tick: the frame follows the ground, so the feet never slide.
func walk(distance: float) -> void:
	var c: Dictionary = data.clips[clip]
	_gone += absf(distance)
	var n: int = c.frames.size()
	frame = int(_gone / (float(c.cycle) / n)) % n
	queue_redraw()


## A named point of this frame (hand, tool tip) in the parent's coordinates.
func point(name: String) -> Vector2:
	var p: Array = data.clips[clip].points[frame][name]
	return position + Vector2(p[0] * face, p[1]) * scale


func _draw() -> void:
	if data.is_empty():
		return
	var f := _record(frame)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(face, 1))
	draw_texture_rect_region(sheet, Rect2(-f.px, -f.py, f.w, f.h), Rect2(f.x, f.y, f.w, f.h))
