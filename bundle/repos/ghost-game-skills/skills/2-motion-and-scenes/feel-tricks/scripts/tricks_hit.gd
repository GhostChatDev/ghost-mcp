extends RefCounted
## Hit feel tricks (pure, static, Godot 4.7). Freeze steps follow MOTION weights, capped at 30.


## Hit-stop (freeze) in 1/60 s steps from the MOTION weight table. Unknown weights use middle. Never over 30.
static func hitstop_steps(weight: String = "middle", in_duel: bool = false) -> int:
	var steps: int = 4
	match weight:
		"light":
			steps = 8 if in_duel else 2
		"middle":
			steps = 10 if in_duel else 4
		"heavy":
			steps = 12 if in_duel else 6
		"finisher":
			steps = 16 if in_duel else 8
		_:
			steps = 10 if in_duel else 4
	return clampi(steps, 0, 30)


## Damage a target with hp actually takes: never negative, never more than the hp it has (overkill is discarded).
static func applied_damage(hp: int, damage: int) -> int:
	return mini(maxi(hp, 0), maxi(damage, 0))


## Overkill: how much damage went past 0 hp (0 when the blow does not kill, or damage <= 0).
static func overkill_damage(hp: int, damage: int) -> int:
	var safe_hp: int = maxi(hp, 0)
	var safe_damage: int = maxi(damage, 0)
	return maxi(safe_damage - safe_hp, 0)


## Cheat death (mercy): a lethal blow on a hero above 1 hp leaves 1 hp once. If hp is already 1, or mercy was
## already used, damage applies normally (overkill still never drops hp below 0). Returns the new hp.
static func mercy_hp(hp: int, damage: int, mercy_used: bool = false) -> int:
	var safe_hp: int = maxi(hp, 0)
	var next_hp: int = maxi(safe_hp - maxi(damage, 0), 0)
	if not mercy_used and safe_hp > 1 and next_hp == 0:
		return 1
	return next_hp


## Knockback vector: pushes from from_pos away toward to_pos's opposite, with force capped at max_force.
## Coincident positions push right so a hit never produces NaN.
static func knockback_velocity(from_pos: Vector2, to_pos: Vector2, force: float, max_force: float = 900.0) -> Vector2:
	var limit: float = maxf(max_force, 0.0)
	var strength: float = clampf(force, 0.0, limit)
	var away: Vector2 = from_pos - to_pos
	var dir: Vector2 = away.normalized() if away.length_squared() > 0.000001 else Vector2.RIGHT
	return dir * strength


## Screen shake offset at step (0-based): biggest at step 0, linear decay to 0 at duration. Deterministic, pure.
static func shake_offset(step: int, duration: int = 8, strength: float = 6.0) -> Vector2:
	if step < 0 or duration <= 0 or step >= duration or strength <= 0.0:
		return Vector2.ZERO
	var left: float = 1.0 - float(step) / float(duration)
	var amp: float = strength * left
	var sx: float = sin(float(step) * 12.9898 + 0.7) * 43758.5453
	var sy: float = sin(float(step) * 78.233 + 1.9) * 24634.6345
	var rx: float = (sx - floorf(sx)) * 2.0 - 1.0
	var ry: float = (sy - floorf(sy)) * 2.0 - 1.0
	return Vector2(rx, ry) * amp


## Animation cancel: only after the blow touched, from the end of the strike until it is over.
static func can_cancel(step: int, contacted: bool, ready: int = 7, strike: int = 3, follow: int = 4, recover: int = 12) -> bool:
	return contacted and step >= ready + strike and step < ready + strike + follow + recover


## Delayed health bar: the pale value waits, then drains to hp. It is never below hp.
static func ghost_bar(ghost: float, hp: float, steps_since_hit: int, wait_steps: int = 30, per_step: float = 0.05) -> float:
	if ghost <= hp:
		return hp
	if steps_since_hit < wait_steps:
		return ghost
	return maxf(ghost - per_step, hp)
