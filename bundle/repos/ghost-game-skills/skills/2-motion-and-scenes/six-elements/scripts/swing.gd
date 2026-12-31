extends RefCounted
## The true path of the weapon. The trail is built from these samples and from nothing else.
const SHOULDER := Vector2(98, 156)
const ARM := 34.0      # shoulder to fist
const BLADE := 80.0    # fist to point
const STEPS := 8       # game steps in the swing (60 per second)
const SUB := 4         # points added between two steps
const HERO_H := 160.0  # the hero height every size in shapes.gd is drawn for


## For your own game. The effects are drawn for a 160 px hero who faces right with his shoulder at SHOULDER.
## This gives the transform from that drawing space to yours: set it with draw_set_transform_matrix(), then
## record your own swing through it: samples = world (grip, tip) pairs, one a step, oldest first.
static func fit(shoulder: Vector2, hero_h: float, face := 1) -> Transform2D:
	var k := hero_h / HERO_H
	var out := Transform2D(Vector2(k * face, 0), Vector2(0, k), Vector2.ZERO)
	out.origin = shoulder - out * SHOULDER
	return out


## The trail path from your samples: brought into drawing space, then turned (not cut straight) between steps.
static func from_samples(samples: Array, to_world: Transform2D) -> Array:
	var back := to_world.affine_inverse()
	var steps: Array = samples.map(func(s): return [back * (s[0] as Vector2), back * (s[1] as Vector2)])
	if steps.size() < 2:
		steps = [steps[0], steps[0]]
	var out: Array = [steps[0]]
	for s in steps.size() - 1:
		for i in range(1, SUB + 2):
			out.append(between(steps[s], steps[s + 1], float(i) / (SUB + 1)))
	return out


## Where the weapon really is at swing time u (0 = wound up, 1 = contact).
static func pose(u: float) -> Array:
	var e := u * u * (3.0 - 2.0 * u)
	var arm := deg_to_rad(lerpf(-125.0, 12.0, e))
	var wrist := deg_to_rad(lerpf(-35.0, 10.0, e))
	var grip := SHOULDER + Vector2.from_angle(arm) * ARM
	return [grip, grip + Vector2.from_angle(arm + wrist) * BLADE]


## Between two steps: TURN the fist round the shoulder and TURN the blade. Straight lines would cut the corner.
static func between(a: Array, b: Array, u: float) -> Array:
	var ra: Vector2 = a[0] - SHOULDER
	var rb: Vector2 = b[0] - SHOULDER
	var grip := SHOULDER + ra.rotated(ra.angle_to(rb) * u).normalized() * lerpf(ra.length(), rb.length(), u)
	var va: Vector2 = a[1] - a[0]
	var vb: Vector2 = b[1] - b[0]
	var dir := va.rotated(va.angle_to(vb) * u).normalized()
	return [grip, grip + dir * lerpf(va.length(), vb.length(), u)]


## Samples from the tail (oldest) to the head (now). last = how far the swing has gone.
static func record(last := 1.0) -> Array:
	var steps: Array = []
	for s in STEPS + 1:
		steps.append(pose(float(s) / STEPS * last))
	var out: Array = [steps[0]]
	for s in STEPS:
		for k in range(1, SUB + 2):
			out.append(between(steps[s], steps[s + 1], float(k) / (SUB + 1)))
	return out


## The pair (grip, tip) at place v of the trail, 0 = tail, 1 = head.
static func at(path: Array, v: float) -> Array:
	var f := clampf(v, 0.0, 1.0) * (path.size() - 1)
	var i := mini(int(f), path.size() - 2)
	return between(path[i], path[i + 1], f - i)


## A point across the blade: r = 0 at the fist, 1 at the point.
static func point(path: Array, v: float, r: float) -> Vector2:
	var p := at(path, v)
	return p[0].lerp(p[1], r)
