extends Node2D
## One small place with mood, built by script: sky, three far layers, mist, an arcade of stone, swinging lamps with shadows, dust, water.
##   var place := preload("res://mood_scene.gd").new()
##   add_child(place); place.set_hour(21.5); place.set_quality(1)      # 0 weak phone, 1 phone, 2 all
## Take over the parts you like: every part is one function. Order of the calls in _ready() = back to front.

const Paint := preload("mood_paint.gd")
const Hours := preload("mood_hours.gd")
const Lamp := preload("mood_lamp.gd")
const VIEW: Vector2 = Vector2(960, 540)
const BAY: Vector2i = Vector2i(340, 410)
const BAYS: int = 6
const FLOOR: float = 402.0
const WATER: float = 436.0
var camera := Camera2D.new()
var hero := Sprite2D.new()
var quality: int = 2
var _time: float = 0.0
var _noise: ImageTexture
var _sky := ColorRect.new()
var _room := CanvasModulate.new()
var _moon := DirectionalLight2D.new()
var _water := ColorRect.new()
var _layers: Array[ShaderMaterial] = []
var _mist: Array[ColorRect] = []
var _lamps: Array[Lamp] = []
var _stone: Array = []                             # [node, CanvasTexture]: changes to the flat picture on quality 0


func _ready() -> void:
	_noise = Paint.noise()
	add_child(_room)                               # tints everything of this canvas that is not unshaded
	_moon.height = 0.35
	_moon.rotation = 0.7
	_moon.color = Color("9db8ff")
	add_child(_moon)
	_build_sky()
	_far("mountains", 0.08, Vector2i(960, 290), 100.0, 11, 0.95, 0.35)
	_far("village", 0.2, Vector2i(960, 250), 158.0, 4, 0.8, 0.12)
	_fog(Rect2(0, 270, BAY.x * BAYS, 130), 10.0, 0.8)
	_far("firs", 0.42, Vector2i(960, 240), 178.0, 7, 0.5, 0.0)
	_fog(Rect2(0, 300, BAY.x * BAYS, 110), 18.0, 0.7)
	_build_stone()
	for hook: Vector3 in [Vector3(1.5, 56, 96), Vector3(3.5, 56, 80), Vector3(5.5, 56, 110)]:       # bay, height, length of the chain
		var lamp := Lamp.new()
		lamp.position = Vector2(hook.x * BAY.x, hook.y)
		lamp.chain = hook.z
		add_child(lamp)
		_lamps.append(lamp)
	_people()
	_build_water()
	_fog(Rect2(0, 372, BAY.x * BAYS, 90), 26.0, 0.55)
	_near()
	camera.limit_left = 0
	camera.limit_right = BAY.x * BAYS
	camera.position = Vector2(500, VIEW.y / 2.0)
	add_child(camera)
	set_hour(22.0)
	set_quality(2)


func _process(delta: float) -> void:
	_time += delta
	hero.scale.y = 0.5 * (1.0 + 0.012 * sin(_time * 2.1))


## 0 to 24. Everything changes together.
func set_hour(hour: float) -> void:
	var now := Hours.at(hour)
	var sky: ShaderMaterial = _sky.material
	for word: String in ["top", "low", "orb", "stars"]:
		sky.set_shader_parameter(word, now[word])
	sky.set_shader_parameter("orb_at", Vector2(now.orb_x, now.orb_y))
	sky.set_shader_parameter("orb_size", now.size)
	for i: int in _layers.size():
		_layers[i].set_shader_parameter("tint", now.tint.lerp(now.haze, [0.45, 0.2, 0.0][i]))
		_layers[i].set_shader_parameter("haze", now.haze)
		_layers[i].set_shader_parameter("windows", now.lamp)
	_room.color = now.room
	_moon.energy = now.moon
	for m: ColorRect in _mist:
		m.color = now.haze.lightened(0.25)
		(m.material as ShaderMaterial).set_shader_parameter("amount", now.mist * m.get_meta("much"))
	for l: Lamp in _lamps:
		l.power = now.lamp * 2.6
	for m: ShaderMaterial in [_water.material, _water.get_meta("low"), _water.get_meta("full")]:
		m.set_shader_parameter("deep", now.top.darkened(0.45).lerp(Color("0d2a33"), 0.35))
		m.set_shader_parameter("glint", now.low.lerp(now.orb, 0.5))


## 2: all. 1: harder shadows, one lamp with shadow, less dust. 0: no shadows, no normal maps, no mirror, one band of mist.
func set_quality(level: int) -> void:
	quality = level
	for i: int in _lamps.size():
		_lamps[i].shadow = i < level               # shadows cost most: one lamp on 1, two on 2
		_lamps[i].set_quality(level)
	for i: int in _mist.size():
		_mist[i].visible = level > 0 or i == 1
	for s: Array in _stone:
		s[0].texture = s[1] if level > 0 else s[1].diffuse_texture
	_moon.visible = level > 0
	_water.material = _water.get_meta("full" if level > 0 else "low")


func _shader(file: String, values: Dictionary = {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load((get_script() as Script).resource_path.get_base_dir().path_join(file))
	for word: String in values:
		m.set_shader_parameter(word, values[word])
	return m


func _build_sky() -> void:
	var behind := CanvasLayer.new()                # an own canvas: it neither scrolls nor takes the room's tint
	behind.layer = -10
	_sky.size = VIEW
	_sky.material = _shader("mood_sky.gdshader", {"noise": _noise})
	behind.add_child(_sky)
	add_child(behind)


func _far(kind: String, scroll: float, size: Vector2i, y: float, number: int, low: float, high: float) -> void:
	var slide := Parallax2D.new()
	slide.scroll_scale = Vector2(scroll, 1.0)      # 0 = stands with the sky, 1 = goes with the ground
	slide.repeat_size = Vector2(size.x, 0)
	slide.repeat_times = 3
	var s := Sprite2D.new()
	s.texture = Paint.layer(size, kind, number)
	s.centered = false
	s.position.y = y
	s.material = _shader("mood_layer.gdshader", {"haze_low": low, "haze_high": high})
	slide.add_child(s)
	add_child(slide)
	_layers.append(s.material)


func _fog(place: Rect2, speed: float, much: float) -> void:
	var m := ColorRect.new()
	m.position = place.position
	m.size = place.size
	m.set_meta("much", much)
	m.material = _shader("mood_mist.gdshader", {"noise": _noise, "speed": speed})
	add_child(m)
	_mist.append(m)


func _build_stone() -> void:
	var wall := Paint.bay(BAY, 250.0, 196.0)
	var ground := Paint.quay(Vector2i(BAY.x, 44))
	for i: int in BAYS:
		_sprite(wall, Vector2(i * BAY.x, -10))
		_block(PackedVector2Array([Vector2(-5, 190), Vector2(5, 190), Vector2(5, 400), Vector2(-5, 400)]), Vector2(i * BAY.x, 0))
	for i: int in BAYS:
		_sprite(ground, Vector2(i * BAY.x, FLOOR - 8.0))


func _sprite(texture: CanvasTexture, at: Vector2) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = texture
	s.centered = false
	s.position = at
	add_child(s)
	_stone.append([s, texture])
	return s


## What throws a shadow. Only the edges turned away from the lamp block it (cull mode), so the thing itself stays lit.
func _block(shape: PackedVector2Array, at: Vector2, on: Node = self) -> void:
	var o := LightOccluder2D.new()
	o.occluder = OccluderPolygon2D.new()
	o.occluder.cull_mode = OccluderPolygon2D.CULL_COUNTER_CLOCKWISE
	o.occluder.polygon = shape
	o.position = at
	on.add_child(o)


func _people() -> void:                            # painted twice as large and shown at half size: smooth edges
	var cloth := Color("e0a850")
	var red := Color("d8674a")
	var look := Paint.body(Vector2i(120, 180), [[Vector2(46, 168), Vector2(54, 169), 7.0, 5.0, Color("3c2f3a")], [Vector2(70, 168), Vector2(78, 169), 7.0, 5.0, Color("3c2f3a")],
		[Vector2(36, 80), Vector2(22, 118), 6.0, 8.0, red.darkened(0.25)], [Vector2(60, 84), Vector2(60, 142), 17.0, 27.0, cloth], [Vector2(44, 90), Vector2(38, 146), 9.0, 12.0, cloth.darkened(0.12)],
		[Vector2(76, 92), Vector2(84, 122), 8.0, 7.0, cloth.lightened(0.08)], [Vector2(85, 126), Vector2(86, 127), 6.0, 6.0, Color("e8b48c")],
		[Vector2(56, 44), Vector2(60, 46), 27.0, 26.0, cloth.lightened(0.05)], [Vector2(48, 30), Vector2(14, 50), 17.0, 3.0, cloth], [Vector2(70, 50), Vector2(72, 52), 17.0, 16.0, Color("efbd94")],
		[Vector2(56, 36), Vector2(84, 36), 7.0, 5.0, Color("5b3a32")], [Vector2(71, 48), Vector2(71, 54), 2.6, 2.6, Color("20202c")], [Vector2(83, 48), Vector2(83, 54), 2.6, 2.6, Color("20202c")],
		[Vector2(42, 76), Vector2(78, 78), 9.0, 9.0, red]])
	hero.texture = look
	hero.offset = Vector2(0, -84)
	hero.scale = Vector2(0.5, 0.5)
	hero.position = Vector2(556, FLOOR + 4.0)
	_block(PackedVector2Array([Vector2(-20, -160), Vector2(22, -160), Vector2(26, -8), Vector2(-26, -8)]), Vector2.ZERO, hero)
	var pot := Paint.body(Vector2i(100, 100), [[Vector2(50, 56), Vector2(50, 64), 32.0, 30.0, Color("a8694a")], [Vector2(50, 22), Vector2(50, 30), 15.0, 17.0, Color("8a5140")], [Vector2(34, 18), Vector2(66, 18), 6.0, 6.0, Color("b87a58")]])
	for at: Vector2 in [Vector2(398, 0), Vector2(424, 5), Vector2(1080, 2), Vector2(1310, 0), Vector2(1334, 5), Vector2(1760, 0)]:
		var s := _sprite(pot, at + Vector2(-25, FLOOR - 43.0))
		s.scale = Vector2(0.5, 0.5)
		_block(PackedVector2Array([Vector2(30, 24), Vector2(70, 24), Vector2(76, 88), Vector2(24, 88)]), Vector2.ZERO, s)
	add_child(hero)
	_stone.append([hero, look])


func _build_water() -> void:
	_water.position = Vector2(0, WATER)
	_water.size = Vector2(BAY.x * BAYS, VIEW.y - WATER)
	_water.set_meta("full", _shader("mood_water.gdshader", {"noise": _noise}))
	_water.set_meta("low", _shader("mood_water_low.gdshader", {"noise": _noise}))
	_water.material = _water.get_meta("full")
	add_child(_water)


func _near() -> void:                              # reeds close to the eye move faster than the ground
	var slide := Parallax2D.new()
	slide.scroll_scale = Vector2(1.35, 1.0)
	slide.repeat_size = Vector2(1100, 0)
	slide.repeat_times = 3
	var s := Sprite2D.new()
	s.texture = Paint.reeds(Vector2i(1100, 190), 6)
	s.modulate = Color(0.05, 0.06, 0.11)
	s.material = CanvasItemMaterial.new()          # so near that no lamp reaches them: a dark frame at every hour
	s.material.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	s.centered = false
	s.position.y = VIEW.y - 180.0
	slide.add_child(s)
	add_child(slide)
