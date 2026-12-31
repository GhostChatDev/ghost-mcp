extends Node2D
## A painted 2D garden with one 3D figure in it. Shows running at the speed of the feet, turning round, and a roll seen from another side.

const Figure := preload("figure_2d.gd")
const FLOOR: float = 440.0
const TALL: float = 150.0                          # px

var by_hand: bool = true
var walk: float = 0.0
var roll: bool = false
var hero: Figure
var _rolling: float = 0.0
var _way: float = 1.0


func _ready() -> void:
	if not FileAccess.file_exists("res://gardener.glb"):
		load("res://demo_model.gd").new().save("res://gardener.glb")
	var back := Sprite2D.new()
	back.texture = ImageTexture.create_from_image(_garden())
	back.scale = Vector2(2, 2)
	back.centered = false
	add_child(back)
	var shade := Sprite2D.new()                    # a soft spot under him: without it he floats
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color(0.1, 0.08, 0.2, 0.55), Color(0.1, 0.08, 0.2, 0.0)])
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	shade.texture = g
	shade.scale = Vector2(1.7, 0.32)
	shade.position.y = 2
	hero = Figure.new()
	add_child(hero)
	hero.add_child(shade)
	hero.position = Vector2(230, FLOOR)
	for fault: String in hero.open("res://gardener.glb", TALL):
		print(fault)
	hero.set_light(Color("fff0d6"), Color("ffb27a"), Color("8a86c4"))      # taken from the picture: sun low behind, violet shade
	hero.play(&"idle")


func _physics_process(delta: float) -> void:
	if by_hand:
		walk = Input.get_axis("ui_left", "ui_right")
		roll = Input.is_action_just_pressed("ui_accept")
	if roll and _rolling <= 0.0:
		_rolling = 0.6
		hero.play(&"roll", 0.05)
		hero.look_from(-48.0, 26.0, 0.75)          # the camera goes round him while he rolls
	if _rolling > 0.0:
		_rolling -= delta
		hero.position.x += _way * 330.0 * delta
	elif walk != 0.0:
		_way = signf(walk)
		hero.face(walk)
		hero.play(&"run")
		hero.position.x += walk * hero.ground_speed("run") * delta        # no other number: else the feet slide
	else:
		hero.play(&"idle")
	hero.position.x = clampf(hero.position.x, 80.0, 880.0)


func _garden() -> Image:                           # 480 x 270, shown at double size
	var im := Image.create_empty(480, 270, false, Image.FORMAT_RGBA8)
	var n := FastNoiseLite.new()
	n.frequency = 0.03
	for y: int in 270:
		for x: int in 480:
			var g := n.get_noise_2d(x, y)
			var cloud := n.get_noise_2d(x * 0.3, y * 1.9)                      # wide and flat
			var c := Color("6d78b4").lerp(Color("ffcf9e"), smoothstep(0.0, 150.0, y + cloud * 34.0))
			var sun := Vector2(x - 330, y - 92).length()
			c = c.lerp(Color("fff2cf"), exp(-sun / 46.0) * 0.8)
			c = c.lerp(Color("fff8e4"), clampf(21.0 - sun, 0.0, 1.0))
			c = c.lerp(Color("b493b0").lerp(Color("eab9a4"), (y - 110) / 90.0), clampf(y - 128.0 + sin(x * 0.014 + 0.6) * 20.0 + sin(x * 0.043) * 6.0, 0.0, 1.0))
			c = c.lerp(Color("8079a4").lerp(Color("c79aa0"), (y - 130) / 80.0), clampf(y - 158.0 + sin(x * 0.021 + 3.0) * 16.0, 0.0, 1.0))
			for hedge: Vector3 in [Vector3(26, 196, 44), Vector3(96, 210, 30), Vector3(168, 203, 36), Vector3(250, 212, 27), Vector3(395, 206, 34), Vector3(462, 194, 46)]:
				var v := Vector2(x - hedge.x, y - hedge.y) / hedge.z
				var ball := v.length() + g * 0.16
				if ball < 1.0:
					var lit := v.dot(Vector2(0.45, -0.8)) + g * 0.9
					c = c.lerp(Color("35566b").lerp(Color("6f9a6c"), smoothstep(-0.4, 0.6, lit)).lerp(Color("d8c878"), smoothstep(0.62, 1.05, lit) * 0.8), clampf((1.0 - ball) * hedge.z, 0.0, 1.0))
			if y > 208:                                    # flat stones of a path
				var row := 0 if y < 216 else (1 if y < 230 else 2)
				var top: float = [208.0, 216.0, 230.0][row]
				var tall: float = [8.0, 14.0, 40.0][row]
				var wide: float = [30.0, 46.0, 80.0][row]
				var along := fposmod(x + row * 17.0, wide)
				var edge := minf(minf(along, wide - along), minf(y - top, top + tall - y))
				var own := fposmod(sin(floorf((x + row * 17.0) / wide) * 41.3 + row * 9.1) * 97.0, 1.0)
				c = Color("a48795").lerp(Color("c3a293"), own) * (0.8 + 0.12 * g - row * 0.07)
				c = c.lerp(Color("5d5273"), 1.0 - smoothstep(0.2, 1.6 + row * 0.5, edge))
				c.a = 1.0
			im.set_pixel(x, y, c)
	return im
