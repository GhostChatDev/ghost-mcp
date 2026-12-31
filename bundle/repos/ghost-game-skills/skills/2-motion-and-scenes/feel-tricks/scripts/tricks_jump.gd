extends RefCounted
## Jump feel tricks (pure, static, Godot 4.7). Steps are 1/60 s physics steps.
## MOTION law 6: a press up to 8 steps too early counts; a jump 6 steps after the edge still works.


## Coyote time: true on the ground, or for 0..coyote_steps after leaving it (6 works, 7 does not).
static func coyote_can_jump(on_floor: bool, steps_since_floor: int, coyote_steps: int = 6) -> bool:
	if on_floor:
		return true
	var limit: int = maxi(coyote_steps, 0)
	return steps_since_floor >= 0 and steps_since_floor <= limit


## Jump buffer: a press up to buffer_steps ago still fires (8 works, 9 does not). Negative ages never count.
static func buffered_press(steps_since_press: int, buffer_steps: int = 8) -> bool:
	return steps_since_press >= 0 and steps_since_press <= maxi(buffer_steps, 0)


## Both together: may the hero jump right now? One press is consumed by the caller when this is true.
static func can_jump(on_floor: bool, steps_since_floor: int, steps_since_press: int, coyote_steps: int = 6, buffer_steps: int = 8) -> bool:
	if not buffered_press(steps_since_press, buffer_steps):
		return false
	return coyote_can_jump(on_floor, steps_since_floor, coyote_steps)


## Variable jump height: releasing the button while rising cuts upward speed by cut (0..1). Falling never changes.
static func release_jump_speed(velocity_y: float, released: bool, cut: float = 0.5) -> float:
	if not released or velocity_y >= 0.0:
		return velocity_y
	var safe_cut: float = clampf(cut, 0.0, 1.0)
	return velocity_y * safe_cut


## Apex hang: gentler gravity while |velocity_y| <= apex_band, heavier gravity while falling. velocity_y < 0 is up.
static func gravity_for_step(velocity_y: float, base_gravity: float, apex_band: float = 60.0, rise_scale: float = 1.0, apex_scale: float = 0.6, fall_scale: float = 1.5) -> float:
	var gravity: float = maxf(base_gravity, 0.0)
	if velocity_y < 0.0:
		if -velocity_y <= maxf(apex_band, 0.0):
			return gravity * maxf(apex_scale, 0.0)
		return gravity * maxf(rise_scale, 0.0)
	if velocity_y <= maxf(apex_band, 0.0):
		return gravity * maxf(apex_scale, 0.0)
	return gravity * maxf(fall_scale, 0.0)


## Corner nudge: sideways shift in px to slip past a ceiling corner. Never more than max_px either way.
static func corner_nudge(offset_x: float, max_px: float = 4.0) -> float:
	var limit: float = maxf(max_px, 0.0)
	return clampf(offset_x, -limit, limit)


## Dash reset: landing gives the dash back, using it spends it.
static func dash_after(has_dash: bool, dashed_now: bool, on_floor: bool) -> bool:
	if dashed_now:
		return false
	return has_dash or on_floor
