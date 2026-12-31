extends RefCounted
## Fairness tricks (pure, static, Godot 4.7): foes warn, few hit at once, aim help never yanks, parry windows shrink.


## Foe warning: a hit may land only once warning_steps have passed since the telegraph began.
## Default 45 steps: 44 is still unfair (false), 45 is fair (true).
static func warning_over(steps_since_warning: int, warning_steps: int = 45) -> bool:
	return steps_since_warning >= maxi(warning_steps, 0)


## Is there a free attack slot for a foe that is not already holding one? Enforces the crowd attack limit.
static func has_attack_slot(active_attackers: Array, attacker_id: int, max_slots: int = 2) -> bool:
	var limit: int = maxi(max_slots, 0)
	for id: Variant in active_attackers:
		if id == attacker_id:
			return true
	return active_attackers.size() < limit


## Claim an attack slot without mutating the caller's array. At the slot limit the list comes back unchanged.
static func claim_attack_slot(active_attackers: Array, attacker_id: int, max_slots: int = 2) -> Array:
	var next: Array = active_attackers.duplicate()
	if not has_attack_slot(active_attackers, attacker_id, max_slots):
		return next
	for id: Variant in next:
		if id == attacker_id:
			return next
	next.append(attacker_id)
	return next


## Aim assist on angles in radians: if the aim is off target by MORE than near_deg it is unchanged.
## Within near_deg, turns toward target_angle by at most max_deg (never overshoots, never turns the wrong way).
static func assist_aim(aim_angle: float, target_angle: float, near_deg: float = 20.0, max_deg: float = 6.0) -> float:
	var near_rad: float = deg_to_rad(maxf(near_deg, 0.0))
	var max_rad: float = deg_to_rad(maxf(max_deg, 0.0))
	var diff: float = angle_difference(aim_angle, target_angle)
	if absf(diff) > near_rad or max_rad <= 0.0:
		return aim_angle
	var step: float = clampf(diff, -max_rad, max_rad)
	return aim_angle + step


## Parry catch window in steps after press (MOTION feeling 7): 1st press 10, rapid re-presses 7, 4, then 0.
static func parry_window_steps(repeat_count: int) -> int:
	var windows: Array[int] = [10, 7, 4, 0]
	if repeat_count < 0:
		return windows[0]
	if repeat_count >= windows.size():
		return windows[-1]
	return windows[repeat_count]


## Did a press `steps_since_press` after a parry connect? Window shrinks with rapid repeat pressing.
static func parry_catches(steps_since_press: int, repeat_count: int = 0) -> bool:
	if steps_since_press < 0:
		return false
	return steps_since_press < parry_window_steps(repeat_count)


## Post-hit invulnerability (i-frames): safe from hit_count windows. `window` 0 means no i-frames.
static func in_iframes(steps_since_hit: int, window: int = 60) -> bool:
	return steps_since_hit >= 0 and window > 0 and steps_since_hit < window


## Offscreen attacks: true only when the foe is inside the view, margin px in from its edges.
static func may_attack(foe_pos: Vector2, view: Rect2, margin: float = 0.0) -> bool:
	return view.grow(-maxf(margin, 0.0)).has_point(foe_pos)


## Pickup magnet: a coin within radius moves toward the hero, never past.
static func pull_coin(coin: Vector2, hero: Vector2, radius: float = 64.0, speed: float = 6.0) -> Vector2:
	if coin.distance_to(hero) > radius:
		return coin
	return coin.move_toward(hero, maxf(speed, 0.0))
