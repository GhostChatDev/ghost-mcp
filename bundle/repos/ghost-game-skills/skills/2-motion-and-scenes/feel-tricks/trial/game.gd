extends Node2D
## A tiny game: run, jump onto the step, hit the post-man. step() is one 1/60 s step.

const FLOOR := 300.0
var pos := Vector2(60, FLOOR)
var vel_y := 0.0
var floored := true
var swing := -1
var foe_x := 470.0
var foe_hp := 3
var foe_push := 0.0
var freeze := 0
var flash := 0
var sounds: Array[String] = []


func ground(x: float) -> float:
	if x > 200.0 and x < 330.0:
		return 250.0
	return FLOOR


func step(inp: Dictionary) -> void:
	var dir: float = inp.get("dir", 0.0)
	if inp.get("jump", false) and floored:
		vel_y = -260.0
		floored = false
	vel_y += 420.0 / 60.0
	var x := pos.x + dir * 130.0 / 60.0
	if ground(x) >= pos.y - 0.1:
		pos.x = x
	pos.y += vel_y / 60.0
	floored = vel_y >= 0.0 and pos.y >= ground(pos.x)
	if floored:
		pos.y = ground(pos.x)
		vel_y = 0.0
	if inp.get("hit", false) and swing < 0:
		swing = 0
	if swing >= 0:
		swing += 1
		if swing == 20 and absf(foe_x - pos.x - 30.0) < 30.0:
			foe_hp -= 1
		if swing > 45:
			swing = -1


func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 360), Color("#FCFBF7"))
	draw_rect(Rect2(0, FLOOR, 640, 60), Color("#0A0A0A"))
	draw_rect(Rect2(200, 250, 130, 50), Color("#C9CDF0"))
	draw_rect(Rect2(pos.x - 8, pos.y - 36, 16, 36), Color("#2445F5"))
	if foe_hp > 0:
		draw_rect(Rect2(foe_x - 10, FLOOR - 32, 20, 32), Color("#555555"))
	if swing >= 20 and swing < 26:
		draw_line(pos - Vector2(0, 22), pos + Vector2(40, -22), Color("#0A0A0A"), 6)
