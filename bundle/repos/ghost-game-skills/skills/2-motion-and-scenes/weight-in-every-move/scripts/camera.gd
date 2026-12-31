# Camera shift in pixels of a picture 180 lines high: a kick along the blow plus trauma shake, and look-ahead.
extends RefCounted

const TRAUMA := {"light": 0.28, "heavy": 0.60, "finisher": 0.76}
const KICK := {"light": 1.4, "heavy": 2.6, "finisher": 3.0}
const MAX := 4.0

var trauma := 0.0
var kick := Vector2.ZERO
var speed := Vector2.ZERO
var clock := 0
var ahead := 0.0
var same := 0
var last_face := 0
var calm := false   # the player's "less motion" setting

func hit(weight: String, way: Vector2) -> void:
	if calm:
		return
	trauma = minf(trauma + TRAUMA[weight], 1.0)
	kick = (kick + way.normalized() * KICK[weight]).limit_length(MAX)

# face: -1, 0 (standing) or 1; busy: an attack is playing. Call every step, frozen steps too.
func step(face: int, busy: bool) -> Vector2:
	clock += 1
	var power := MAX * trauma * (0.4 + 0.6 * trauma) * (1.0 - minf(kick.length() / MAX, 1.0))
	var shake := Vector2(_wave(0), _wave(1)) * power
	var shift := (kick + shake).limit_length(MAX)
	trauma = maxf(trauma - 0.05, 0.0)
	speed = (speed - kick * 0.25) * 0.7
	kick += speed
	if kick.length() < 0.05 and speed.length() < 0.05:
		kick = Vector2.ZERO
		speed = Vector2.ZERO
	if not busy:
		same = same + 1 if face != 0 and face == last_face else 0
		last_face = face
		var goal := 28.0 * face if same >= 12 else 0.0
		ahead += (goal - ahead) * (0.12 if goal != 0.0 else 0.04)
		if absf(ahead) < 0.05 and goal == 0.0:
			ahead = 0.0
	return shift + Vector2(ahead, 0)

func _wave(a: int) -> float:
	return 0.6 * sin(clock * 0.61 + a * 2.4) + 0.4 * sin(clock * 1.07 + a * 4.1)
