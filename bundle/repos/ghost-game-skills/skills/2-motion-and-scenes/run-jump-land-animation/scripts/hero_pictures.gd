extends Sprite2D
## Shows hero.png of move.py: a child of the hero's CharacterBody2D, standing at his feet. The rules never wait for it, it only looks at them.
##   in the hero, after move_and_slide():   $Pictures.show_move(delta, velocity, is_on_floor())
## Test: godot --headless --path FOLDER -s hero_test.gd      FOLDER holds hero_pictures.gd, hero_test.gd, hero.png, hero.json and a project.godot

@export_file("*.json") var data := "res://hero.json"
@export var walks_from := 20.0                      # px a second; slower than this he stands
var sheet: Dictionary
var move := "idle"
var way := 0.0                                      # px walked
var picture := 0
var age := 0.0                                      # steps of 1/60 s in this move

func _ready() -> void:
	sheet = JSON.parse_string(FileAccess.get_file_as_string(data))
	region_enabled = true
	centered = false
	offset = -Vector2(sheet.feet[0], sheet.feet[1])  # the node stands at the feet

func show_move(delta: float, velocity: Vector2, on_floor: bool) -> void:
	var was := move
	if not on_floor:
		move = "jump"
	elif was == "jump" or (was == "land" and age < 10.0 and absf(velocity.x) < walks_from):
		move = "land"
	else:
		move = "run" if absf(velocity.x) > walks_from else "idle"
	age = 0.0 if move != was else age + delta * 60.0
	way = way + absf(velocity.x) * delta if move == "run" else 0.0
	var m: Dictionary = sheet.moves[move]
	var i := 0
	if move == "run":
		i = int(way / float(sheet.stride_px) * float(m.pictures)) % int(m.pictures)      # by distance: feet cannot slide
	elif move == "jump":
		i = 1 if age < 3.0 and velocity.y < 0.0 else 2 if velocity.y < -60.0 else 3 if velocity.y < 60.0 else 4      # take off, rise, top, fall
	else:
		var t := fmod(age, m.steps.reduce(func(a: float, b: float) -> float: return a + b)) if m.loop else age
		while i < m.pictures - 1 and t >= m.steps[i]:
			t -= m.steps[i]
			i += 1
	if absf(velocity.x) > 5.0:
		flip_h = velocity.x < 0.0
		offset.x = -(sheet.cell[0] - sheet.feet[0]) if flip_h else -sheet.feet[0]
	picture = i
	region_rect = Rect2(i * sheet.cell[0], m.row * sheet.cell[1], sheet.cell[0], sheet.cell[1])


## A place on the body in this picture: head, hair, neck, chest, hip, hand. px from the feet as if he looks to the right.
func point(place: String) -> Vector2:
	var p: Array = sheet.moves[move].points[picture][place]
	return Vector2(p[0], p[1])
