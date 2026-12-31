extends Node2D
## Press Play: six swings in a loop. 1 2 3 = light, middle, dark place. B = black shapes. F = big forms.
const Panel_ = preload("res://scripts/panel.gd")
var panels: Array = []
var step := 0.0


func _ready() -> void:
	var rows := Panel_.rows()
	for i in rows.size():
		var p := Panel_.new()
		p.row = rows[i]
		p.position = Vector2(i % 3, i / 3) * Panel_.SIZE
		add_child(p)
		panels.append(p)


func _physics_process(_delta: float) -> void:
	step = fmod(step + 0.5, 60.0)    # half speed, so the shapes can be read
	for p in panels:
		var big: bool = "big" in p.layers
		p.swing_u = clampf(step / 8.0, 0.05, 1.0)
		p.t = step if big else step - 8.0
		p.queue_redraw()


func _unhandled_key_input(e: InputEvent) -> void:
	if not e.pressed:
		return
	for p in panels:
		match e.keycode:
			KEY_1: p.place = "light"
			KEY_2: p.place = "middle"
			KEY_3: p.place = "dark"
			KEY_B: p.black = not p.black
			KEY_F: p.layers = ["place", "big"] if not "big" in p.layers else ["place", "foe", "trail", "hero", "weapon", "bits", "status"]
