class_name MenuMotion
extends Node
## Gives a list of buttons the motion of the skill menus-with-taste. Put it into the menu's scene, or in code:
##   add_child(MenuMotion.over($Rows, $Lamp))      # $Lamp: any Control or Node2D that shows which row is chosen, or null
## The mark slides in 80 ms, a press answers in the same picture, the mouse only moves the choice, and a menu that comes back
## remembers its row. MenuMotion.calm = true (a switch in your settings) lets nothing move.

const SLIDE := 0.08
const SQUEEZE := 0.1
static var calm := false

@export var rows: Container
@export var mark: CanvasItem
@export var gap := 12.0                                   ## from the mark's middle to the row's left edge
var last: Control
var slide: Tween


static func over(list: Container, shown_by: CanvasItem = null) -> Node:
	var m := new()
	m.rows = list
	m.mark = shown_by
	return m


func _ready() -> void:
	for b in rows.find_children("*", "BaseButton", true, false): _join(b)
	rows.visibility_changed.connect(func(): _wake.call_deferred())
	rows.sort_children.connect(func(): _to.call_deferred(last, false))
	_wake.call_deferred()


func _join(b: BaseButton) -> void:
	b.focus_entered.connect(func(): _to(b, last != null and last != b); last = b)
	b.mouse_entered.connect(func(): if not b.disabled: b.grab_focus())
	b.button_down.connect(_press.bind(b, true))
	b.button_up.connect(_press.bind(b, false))


func _wake() -> void:
	if not rows.is_visible_in_tree(): return
	if is_instance_valid(last) and last.is_visible_in_tree() and not last.disabled:
		last.grab_focus()
		return
	for b: BaseButton in rows.find_children("*", "BaseButton", true, false):
		if not b.disabled and b.is_visible_in_tree():
			b.grab_focus()
			return


func _to(b: Control, glide: bool) -> void:
	if mark == null or not is_instance_valid(b): return
	var at := b.global_position + Vector2(-gap, b.size.y / 2)
	if mark is Control: at -= mark.size / 2
	if slide: slide.kill()
	if calm or not glide:
		mark.global_position = at
		return
	slide = create_tween().set_trans(Tween.TRANS_QUINT).set_ease(Tween.EASE_OUT)
	slide.tween_property(mark, "global_position", at, SLIDE)


func _press(b: BaseButton, down: bool) -> void:
	if calm: return
	b.offset_transform_enabled = true                       # a container leaves this alone, unlike scale (Godot 4.7 and newer)
	var t := b.create_tween().set_trans(Tween.TRANS_QUINT).set_ease(Tween.EASE_OUT)
	t.tween_property(b, "offset_transform_scale", Vector2.ONE * (0.97 if down else 1.0), 0.02 if down else SQUEEZE)
