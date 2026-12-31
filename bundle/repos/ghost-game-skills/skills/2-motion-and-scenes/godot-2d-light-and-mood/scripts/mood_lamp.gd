extends Node2D
## A hanging lamp: swings, flickers, lights the stones, throws shadows, and shows the dust in its light. Put it where the hook is.
##   var lamp := preload("res://mood_lamp.gd").new(); lamp.chain = 96.0; add_child(lamp); lamp.power = 2.6      # 0 = out

const Paint := preload("mood_paint.gd")

var chain: float = 90.0                            # px from the hook to the flame
var power: float = 2.6
var shadow: bool = true                            # may this lamp throw shadows at all?
var light := PointLight2D.new()
var dust := CPUParticles2D.new()
var arm := Node2D.new()
var halo := Sprite2D.new()
var _time: float = 0.0
var _flat: float = 1.0                             # without normal maps every stone faces the lamp and looks brighter


func _process(delta: float) -> void:
	_time += delta
	var own := position.x * 0.011                  # every lamp swings in its own time
	arm.rotation = 0.13 * sin(_time * 1.55 + own) + 0.03 * sin(_time * 3.7 + own * 2.0)       # two swings that never meet again
	var flame := 1.0 + 0.05 * sin(_time * 11.0 + own) * sin(_time * 7.3) + 0.03 * sin(_time * 23.0)
	light.visible = power > 0.05
	light.energy = power * flame * _flat
	halo.modulate.a = 0.42 * minf(power, 1.0) * flame


## 2: soft shadows, 60 grains of dust. 1: hard shadows, 24. 0: no shadows, 8.
func set_quality(level: int) -> void:
	_flat = 0.62 if level == 0 else 1.0
	light.shadow_enabled = shadow and level > 0
	light.shadow_filter = Light2D.SHADOW_FILTER_PCF13 if level == 2 else Light2D.SHADOW_FILTER_NONE
	dust.amount = [8, 24, 60][level]


func _ready() -> void:
	add_child(arm)                                 # turns around the hook; everything hangs on it
	var line := Line2D.new()
	line.points = PackedVector2Array([Vector2.ZERO, Vector2(0, chain - 14)])
	line.width = 2.0
	line.default_color = Color("2a2430")
	arm.add_child(line)
	var glass := Sprite2D.new()
	var iron := Color("3a3038")
	glass.texture = Paint.body(Vector2i(48, 64), [[Vector2(24, 8), Vector2(24, 14), 3.0, 8.0, iron], [Vector2(24, 20), Vector2(24, 42), 13.0, 15.0, Color("ffc873")],
		[Vector2(24, 26), Vector2(24, 40), 5.0, 8.0, Color("fff4d0")], [Vector2(10, 18), Vector2(38, 18), 3.0, 3.0, iron], [Vector2(9, 48), Vector2(39, 48), 4.0, 4.0, iron], [Vector2(24, 20), Vector2(24, 46), 1.0, 1.0, iron]]).diffuse_texture
	glass.scale = Vector2(0.6, 0.6)
	glass.position.y = chain
	glass.material = CanvasItemMaterial.new()
	glass.material.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	arm.add_child(glass)
	light.texture = Paint.glow(256, [1.0, 0.86, 0.6, 0.24, 0.0])
	light.texture_scale = 3.4                      # 256 px picture: reaches 435 px
	light.color = Color("ffb066")
	light.height = 90.0                            # px in front of the wall: 40 = every stone edge shows, 200 = flat
	light.shadow_filter = Light2D.SHADOW_FILTER_PCF13
	light.shadow_filter_smooth = 5.0
	light.shadow_color = Color(0.03, 0.03, 0.1, 0.55)
	light.position.y = chain
	arm.add_child(light)
	# The halo is the air around the flame: light alone does not show in empty air
	var round_glow := Paint.glow(256, [1.0, 0.62, 0.26, 0.06, 0.0])
	halo.texture = round_glow
	halo.scale = Vector2(0.9, 0.9)
	halo.modulate = Color(1.0, 0.68, 0.36, 0.4)
	halo.position.y = chain
	halo.material = CanvasItemMaterial.new()
	halo.material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	halo.material.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	arm.add_child(halo)
	# The dust is drawn only where light falls: that is the whole trick
	dust.texture = round_glow
	dust.material = CanvasItemMaterial.new()
	dust.material.light_mode = CanvasItemMaterial.LIGHT_MODE_LIGHT_ONLY
	dust.material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	dust.position = Vector2(0, chain + 50)
	dust.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	dust.emission_rect_extents = Vector2(170, 130)
	dust.amount = 60
	dust.lifetime = 9.0
	dust.preprocess = 9.0
	dust.gravity = Vector2(0, -1.5)
	dust.direction = Vector2(1, -0.3)
	dust.spread = 60.0
	dust.initial_velocity_min = 3.0
	dust.initial_velocity_max = 11.0
	dust.color = Color(1.0, 0.86, 0.66, 0.5)
	dust.scale_amount_min = 0.008                  # of 256 px: 2 to 5 px
	dust.scale_amount_max = 0.02
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.25, 0.75, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
	dust.color_ramp = fade
	add_child(dust)
	set_quality(2)
