extends Node2D
## A small room to try a sheet in: arrow keys run, Space strikes the straw post. The demo plays it by itself (walk, strike).
## Copy what you need: _move() shows run speed that fits the feet, and the hit frames that move the post.

const SheetSprite := preload("sheet_sprite.gd")
const RUN: float = 96.0                      # px a second = the way of the foot on the ground (23 px) / its time (0.24 s)
const FLOOR: float = 150.0
const HIT_STOP: float = 0.083                # s both stand still at the hit: 5 frames of 60

var sheet: String = "res://hero.json"
var by_hand: bool = true                     # false: the demo sets walk and strike
var walk: float = 0.0
var strike: bool = false
var problems: PackedStringArray = []
var hero: SheetSprite
var post := Sprite2D.new()
var _bend: float = 0.0
var _speed: float = 0.0


func _ready() -> void:
	texture_filter = TEXTURE_FILTER_NEAREST  # the project setting does the same for all; here so that it works alone too
	var back := Sprite2D.new()
	back.texture = ImageTexture.create_from_image(_room())
	back.centered = false
	add_child(back)
	post.texture = ImageTexture.create_from_image(_post())
	post.offset = Vector2(0, -22)
	post.position = Vector2(228, FLOOR)
	add_child(post)
	hero = SheetSprite.new()
	problems = hero.open(sheet)
	hero.position = Vector2(60, FLOOR)
	add_child(hero)
	hero.hit_started.connect(_hit)
	hero.animation_finished.connect(func() -> void: hero.play(&"idle"))
	hero.play(&"idle")


func _physics_process(delta: float) -> void:
	if by_hand:
		walk = Input.get_axis("ui_left", "ui_right")
		strike = Input.is_action_just_pressed("ui_accept")
	_move(delta)
	_speed += (-_bend * 420.0 - _speed * 7.0) * delta        # the post swings back like a spring
	_bend += _speed * delta
	post.rotation = _bend


func _move(delta: float) -> void:
	if hero.animation == &"slash":
		return                               # the clip ends by itself and goes to idle
	if strike:
		strike = false
		hero.play(&"slash")
	elif walk != 0.0:
		hero.face(walk)
		hero.play(&"run")
		hero.position.x = clampf(hero.position.x + walk * RUN * delta, 20.0, 300.0)
	else:
		hero.play(&"idle")


func _hit(_clip: StringName) -> void:
	var way := -1.0 if hero.flip_h else 1.0
	if absf(hero.position.x + way * 32.0 - post.position.x) > 26.0:
		return
	hero.speed_scale = 0.0
	await get_tree().create_timer(HIT_STOP).timeout
	hero.speed_scale = 1.0
	_speed = 6.0 * way


func _room() -> Image:                       # an evening yard in few colours, 320 x 180
	var im := Image.create_empty(320, 180, false, Image.FORMAT_RGBA8)
	var sky := [Color("27304f"), Color("3d4468"), Color("65597c"), Color("9a7285"), Color("cf9382"), Color("eebd8a")]
	for y: int in 180:
		for x: int in 320:
			var s := clampf(y / 118.0, 0.0, 0.999) * 6.0 + (0.25 if (x + y) % 2 == 0 else -0.25)       # two colours in a grid between two steps
			var c: Color = sky[clampi(int(s), 0, 5)]
			if Vector2(x - 86, y - 62).length() < 15.0:
				c = Color("ffe9b8")
			if y > 96.0 - sin(x * 0.021 + 1.0) * 14.0 - sin(x * 0.053) * 5.0:
				c = Color("7a6480")
			if y > 118.0 - sin(x * 0.03 + 4.0) * 9.0 - sin(x * 0.11) * 2.0:
				c = Color("4f4a68")
			if y >= 104 and x > 4 and (x % 26) < 5 and y >= 106 + (x % 26 == 0 as int) as int or (y in [114, 115, 116, 130, 131, 132]):
				c = Color("332f4a") if y % 16 else Color("433e5c")                                    # a fence
			if y >= int(FLOOR) - 2:
				c = Color("23243a")
			if y == int(FLOOR) - 2 or (y == int(FLOOR) - 3 and (x * 7) % 11 < 5) or (y == int(FLOOR) - 4 and (x * 7) % 23 < 3):
				c = Color("5d8a6a")
			if y > int(FLOOR) + 3 and (x * 13 + y * 29) % 97 < 2:
				c = Color("3a3b56")
			im.set_pixel(x, y, c)
	return im


func _post() -> Image:
	var im := Image.create_empty(28, 46, false, Image.FORMAT_RGBA8)
	for y: int in 46:
		for x: int in 28:
			var straw := Vector2((x - 13.5) / 9.0, (y - 19.0) / 14.0).length()
			var head := Vector2(x - 13.5, y - 5.0).length() / 5.5
			var c := Color(0, 0, 0, 0)
			if absf(x - 13.5) < 2.0 or (y > 14 and y < 18):
				c = Color("76513b") if x < 14 else Color("4b322c")
			if straw < 1.0 or head < 1.0:
				c = [Color("f0c878"), Color("c9914e"), Color("8f5c3c")][clampi(int((x - 5) / 7.0 + (x * 5 + y * 3) % 7 / 7.0), 0, 2)]
				if y in [12, 13, 24, 25]:
					c = Color("a03a31")
			im.set_pixel(x, y, c)
	var seen := im.duplicate() as Image
	for y: int in range(1, 45):
		for x: int in range(1, 27):
			if seen.get_pixel(x, y).a == 0.0 and (seen.get_pixel(x - 1, y).a + seen.get_pixel(x + 1, y).a + seen.get_pixel(x, y - 1).a + seen.get_pixel(x, y + 1).a) > 0.0:
				im.set_pixel(x, y, Color("0f1220"))
	return im
