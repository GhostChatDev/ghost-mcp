extends RefCounted
## World feel tricks (pure, static, Godot 4.7): one-way platforms, moving ground, landings, camera.


## Drop through a one-way platform: true while a down/jump press is within grace_steps (default 10). Negative is false.
static func drop_through_window(steps_since_press: int, grace_steps: int = 10) -> bool:
	return steps_since_press >= 0 and grace_steps > 0 and steps_since_press < grace_steps


## Moving platform carry: moves the rider by the platform's delta, clamped to max_carry per step; riders not on it get 0.
static func platform_carry(platform_delta: Vector2, on_platform: bool, max_carry: float = 32.0) -> Vector2:
	if not on_platform:
		return Vector2.ZERO
	var limit: float = maxf(max_carry, 0.0)
	if platform_delta.length() <= limit:
		return platform_delta
	return platform_delta.normalized() * limit


## Land squash fraction (0..1 of max_squash) from fall speed. Soft landings below min_speed do not squash.
static func land_squash(fall_speed: float, min_speed: float = 300.0, max_speed: float = 900.0, max_squash: float = 0.25) -> float:
	var lo: float = maxf(min_speed, 0.0)
	var hi: float = maxf(max_speed, lo + 0.001)
	var t: float = clampf((fall_speed - lo) / (hi - lo), 0.0, 1.0)
	return clampf(t * maxf(max_squash, 0.0), 0.0, maxf(max_squash, 0.0))


## Camera look-ahead offset on x: 0 inside the speed deadzone, then grows with vx, capped at max_offset.
static func camera_lookahead(velocity_x: float, max_offset: float = 48.0, speed_per_px: float = 5.0, deadzone_speed: float = 20.0) -> float:
	var limit: float = maxf(max_offset, 0.0)
	if absf(velocity_x) < maxf(deadzone_speed, 0.0):
		return 0.0
	var denom: float = maxf(speed_per_px, 0.001)
	return clampf(velocity_x / denom, -limit, limit)


## Instant retry: the furthest marker already passed, or the start.
static func checkpoint_x(markers: Array, furthest_x: float, start_x: float) -> float:
	var best: float = start_x
	for m: float in markers:
		if m <= furthest_x and m > best:
			best = m
	return best


## Teach, test, twist: the stage after this many clears.
static func room_stage(clears: int) -> String:
	return ["teach", "test", "twist"][clampi(clears, 0, 2)]
