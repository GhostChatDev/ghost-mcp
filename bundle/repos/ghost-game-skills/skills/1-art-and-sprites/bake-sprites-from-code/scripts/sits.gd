extends RefCounted
## Where an effect sits: the same rule as sits.py. surfaces: [[x0, x1, top_y, kind], ...], y grows downward.
## Returns [what, floor_y]: "ring", "splash", "dust" drawn flat ON floor_y; "fall" = only falling drops (floor_y INF: no floor).

const TOUCH := 4.0
const EFFECT := {"water": "ring", "wet": "splash", "ground": "dust", "stone": "dust", "deck": "dust"}

static func sits(surfaces: Array, x: float, y: float, touch := TOUCH, reach := 600.0) -> Array:
	var best := INF
	var kind := ""
	for s in surfaces:
		if x >= s[0] and x < s[1] and s[2] - y >= -touch and s[2] - y <= reach and s[2] < best:
			best = s[2]
			kind = s[3]
	if best == INF or best - y > touch:
		return ["fall", best]
	return [EFFECT.get(kind, "dust"), best]
