extends Node
## Stops well, goes on well, and gets lighter on a weak phone. Add it as an autoload named PhoneLife, above everything that plays.
##   PhoneLife.stopped.connect(save_and_show_pause)      a call came, the player switched apps or pressed "back"
##   PhoneLife.go_on()                                   from the button "tap to go on"; counts 3, 2, 1 before the game moves
##   PhoneLife.too_slow.connect(offer_low_setting)       5 seconds of play were not smooth
##   PhoneLife.set_low(true)                             half the particles, 3D drawn at 70 percent, 30 pictures a second in menus
## In the project settings turn off application/config/quit_on_go_back, or "back" ends the game before this hears it.

signal stopped
signal counting(number: int)
signal going_on
signal too_slow(slowest_ms: float)

@export var count_down: int = 3            # seconds before play moves again; 0 for calm games
const LOOK: float = 5.0                    # seconds of play that are judged together
const SLOW_MS: float = 20.0                # 60 pictures a second is 16.7 ms each
var low: bool = false
var _times: PackedFloat32Array = []
var _left: float = -1.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Engine.max_fps = 60


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_GO_BACK_REQUEST]:
		stop()


func stop() -> void:
	if not is_inside_tree() or (get_tree().paused and _left < 0.0):
		return
	_left = -1.0
	_times.clear()
	get_tree().paused = true
	AudioServer.set_bus_mute(0, true)
	stopped.emit()                         # save now: the phone may close the game without another word


func go_on() -> void:
	AudioServer.set_bus_mute(0, false)
	_left = count_down
	counting.emit(count_down)
	if count_down == 0:
		_start()


func _start() -> void:
	_left = -1.0
	get_tree().paused = false
	going_on.emit()


func _process(delta: float) -> void:
	if _left > 0.0:
		var was := ceili(_left)
		_left -= delta
		if _left <= 0.0:
			_start()
		elif ceili(_left) < was:
			counting.emit(ceili(_left))
	elif not get_tree().paused:
		judge(delta)


func judge(delta: float) -> void:
	_times.append(delta * 1000.0)
	var sum := 0.0
	for t in _times:
		sum += t
	if sum < LOOK * 1000.0:
		return
	_times.sort()
	var slowest := _times[int(_times.size() * 0.95)]     # 19 of 20 pictures were at least this quick
	_times.clear()
	if slowest > SLOW_MS and not low:
		too_slow.emit(slowest)


func set_low(on: bool) -> void:
	low = on
	get_viewport().scaling_3d_scale = 0.7 if on else 1.0
	for p in get_tree().get_nodes_in_group(&"particles"):    # put your GPUParticles2D and 3D into this group
		p.amount_ratio = 0.5 if on else 1.0


func menu(open: bool) -> void:
	Engine.max_fps = 30 if open and low else 60
