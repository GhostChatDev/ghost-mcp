class_name FxPlayer
extends Node2D
## Plays the pictures of fx.png and a few loose particles with them, and shows less when much happens at once.
## In the game:  var fx := FxPlayer.new(); fx.setup("res://art/fx.png", "res://art/fx.json"); level.add_child(fx)
##               fx.play("spark_mid", contact_point, push_direction)          points are global, the direction is the way of the blow
## Test:         godot --headless --path PROJECT -s fx_test.gd

## Loose particles: amount, life in s, speed in body heights a second, half angle of the spray, size in body heights, pull down in body heights / s2.
const LOOSE: Dictionary = {
	"spark_light": {"amount": 4, "life": 0.18, "speed": 7.0, "spread": 40.0, "size": 0.14, "pull": 6.0, "colour": "you hit"},
	"spark_mid": {"amount": 8, "life": 0.24, "speed": 9.0, "spread": 45.0, "size": 0.18, "pull": 8.0, "colour": "you hit"},
	"spark_heavy": {"amount": 14, "life": 0.32, "speed": 11.0, "spread": 55.0, "size": 0.23, "pull": 10.0, "colour": "you hit"},
	"guard": {"amount": 5, "life": 0.16, "speed": 6.0, "spread": 25.0, "size": 0.13, "pull": 4.0, "colour": "blocked", "back": true},
	"hurt": {"amount": 8, "life": 0.26, "speed": 7.0, "spread": 60.0, "size": 0.17, "pull": 10.0, "colour": "you are hurt"},
	"dust_land": {"amount": 6, "life": 0.35, "speed": 2.2, "spread": 80.0, "size": 0.08, "pull": 7.0, "colour": "ground", "up": true}}
const COLOURS: Dictionary = {"you hit": ["fffdf0", "ffc83d", "e8622a"], "you are hurt": ["fff0f0", "ff5a6b", "a3123f"],
	"blocked": ["f4fbff", "8ecbff", "3b6fc4"], "ground": ["e9dcc3", "c4ae8c", "86705a"]}
const BUSY_STEPS := 10            # effects that begin within so many steps count as "at once"
const MOST_PARTICLES := 60        # loose ones on the screen; above that only the pictures are shown

var calm := false                 # a switch in the settings: half the size, no loose particles
var tall := 64.0                  # height of the hero in px, from fx.json
var _sheet: Texture2D
var _data: Dictionary = {}
var _running: Array[Dictionary] = []   # {node, row, steps, at}: pictures on the screen
var _starts: Array[float] = []
var _loose: Dictionary = {}       # node -> until when
var _now := 0.0                   # steps of 1/60 s
var _shard: ImageTexture


func setup(sheet: Variant, data: Variant) -> void:
	_sheet = load(sheet) if sheet is String else sheet
	_data = JSON.parse_string(FileAccess.get_file_as_string(data)) if data is String else data
	tall = _data.tall
	_shard = _make_shard()


## Gives the name that was really shown, or "" if there was too much already.
func play(kind: String, at: Vector2, way := Vector2.RIGHT) -> String:
	if not _data.kinds.has(kind):
		push_error("FxPlayer: no effect called " + kind)
		return ""
	_starts = _starts.filter(func(t: float) -> bool: return _now - t < BUSY_STEPS)
	var with_a_blow := kind.begins_with("dust") or kind.begins_with("ring")    # belongs to the blow that has just begun
	var show := less(kind, maxi(_starts.size() - 1, 0) if with_a_blow else _starts.size())
	if show.is_empty():
		return ""
	if not with_a_blow:
		_starts.append(_now)
	var row: Dictionary = _data.kinds[show[0]]
	var size: float = show[1] * (0.6 if calm else 1.0)
	var s := Sprite2D.new()
	s.texture = _sheet
	s.region_enabled = true
	s.region_rect = Rect2(0, row.row * _data.cell, _data.cell, _data.cell)
	s.scale = Vector2(-size if way.x < 0.0 else size, size)
	add_child(s)
	s.global_position = at + Vector2(row.offset[0] * signf(s.scale.x), row.offset[1]) * size    # dust stands on the ground, a flash begins at the muzzle
	_running.append({"node": s, "steps": row.steps, "row": int(row.row), "began": _now})
	if LOOSE.has(show[0]) and not calm and loose_count() + int(LOOSE[show[0]].amount) <= MOST_PARTICLES:
		_spray(LOOSE[show[0]], at, way, size)
	return show[0]


## The rule for much at once: the first in full, the next two small, the rest a small light spark; dust and rings only for the first.
static func less(kind: String, nth: int) -> Array:
	if nth == 0:
		return [kind, 1.0]
	if kind.begins_with("dust") or kind.begins_with("ring"):
		return []
	if nth < 3:
		return [kind, 0.7]
	return ["spark_light", 0.8] if kind.begins_with("spark") else []


func pictures() -> int:
	return _running.size()


func loose_count() -> int:
	var n := 0
	for p: CPUParticles2D in _loose:
		n += p.amount
	return n


func _physics_process(delta: float) -> void:
	_now += delta * 60.0
	for r in _running.duplicate():
		var age: float = _now - r.began
		var i := 0
		while i < r.steps.size() and age >= r.steps[i]:
			age -= r.steps[i]
			i += 1
		if i == r.steps.size():
			r.node.queue_free()
			_running.erase(r)
		else:
			r.node.region_rect = Rect2(i * _data.cell, r.row * _data.cell, _data.cell, _data.cell)
	for p: CPUParticles2D in _loose.keys():
		if _now > _loose[p]:
			_loose.erase(p)
			p.queue_free()


func _spray(what: Dictionary, at: Vector2, way: Vector2, size: float) -> void:
	var p := CPUParticles2D.new()
	p.texture = _shard
	p.amount = what.amount
	p.lifetime = what.life
	p.one_shot = true
	p.explosiveness = 1.0                                   # all at once: a blow, not a fountain
	p.lifetime_randomness = 0.4
	p.local_coords = false
	p.particle_flag_align_y = true                         # splinters point where they fly
	p.direction = Vector2.UP if what.get("up", false) else (-way if what.get("back", false) else way)
	p.spread = what.spread
	p.gravity = Vector2(0, what.pull * tall)
	p.initial_velocity_min = what.speed * tall * 0.45 * size
	p.initial_velocity_max = what.speed * tall * size
	p.damping_min = what.speed * tall * 1.5                # fast at first, then the air holds them
	p.damping_max = what.speed * tall * 2.5
	p.scale_amount_min = what.size * tall / _shard.get_height() * 0.6
	p.scale_amount_max = what.size * tall / _shard.get_height() * 1.4
	var thin := Curve.new()                                # they get smaller, they do not fade: clear edges until the end
	thin.add_point(Vector2(0, 1))
	thin.add_point(Vector2(1, 0.1))
	p.scale_amount_curve = thin
	var ramp := Gradient.new()
	var c: Array = COLOURS[what.colour]
	ramp.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
	ramp.colors = PackedColorArray([Color(c[0]), Color(c[1]), Color(c[2])])
	p.color_ramp = ramp
	add_child(p)
	p.global_position = at
	p.emitting = true
	_loose[p] = _now + what.life * 60.0 + 4.0


## A white splinter, 8 x 24 px, thick in the middle. Made by code, so no file is needed.
static func _make_shard() -> ImageTexture:
	var im := Image.create_empty(8, 24, false, Image.FORMAT_RGBA8)
	for y in 24:
		for x in 8:
			var wide := 3.6 * (1.0 - absf(y - 11.5) / 12.0)
			im.set_pixel(x, y, Color(1, 1, 1, clampf(wide - absf(x - 3.5) + 0.5, 0.0, 1.0)))
	return ImageTexture.create_from_image(im)
