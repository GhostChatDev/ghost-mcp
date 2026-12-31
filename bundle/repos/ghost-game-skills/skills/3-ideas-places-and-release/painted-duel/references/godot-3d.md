# The same duel in Godot 3D

**Not proven in a finished game.** Reasoned from the same principles. Only the swept contact below was run, headless, on two spheres; nothing here was played.

## Keep the rules, change the eyes

A duel is mostly a line between two fighters. Keep `rules.gd`, `hero.gd` and `duel.gd` as they are and map them:
- lock on: `x` is the distance along the line from one end of the arena, `y` is height;
- in the world, `position = arena_start + axis * x + Vector3.UP * y`, with H in metres (1.8 for a grown figure);
- let the axis turn slowly while neither is in the warning's last 9 steps, never during them.

Circling, side steps and several foes at many angles need 2D positions on the floor. `duel.gd` does not have them: that is new work.

## Moves and motion

- Rules in `_physics_process` at 60; set `AnimationPlayer.callback_mode_process` to manual and `seek` the clip from the move's phase. A stop then freezes the pose by itself, and a slower difficulty stretches the warning without a new clip. Do not use `Engine.time_scale` for hit stop: it also freezes menus and sound timing.
- Drive the same pose numbers into IK on the rig and spread twist over the spine.
- Soft aim: turn toward the chosen foe by a few degrees a step during startup, never after contact.

## Contact: sweep a shape along the weapon

A fast blade passes through a foe between two steps. Ask the space for the whole way the tip and grip moved:

```gdscript
## True if a capsule or sphere moved from `a` to `b` in this step touched a body on `mask`.
static func swept(space: PhysicsDirectSpaceState3D, shape: Shape3D, a: Transform3D, b: Vector3, mask: int) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = shape
	q.transform = a
	q.motion = b - a.origin
	q.collision_mask = mask
	return space.cast_motion(q)[0] < 1.0 or not space.intersect_shape(q, 1).is_empty()
```

Call it for 3 points along the blade each active step, and keep a `done` set so one blow hits once.

## Hit feel

- Contact point from the sweep, not the middle of the foe.
- Shake position by at most 3 % of the screen height and add a tiny roll (under 1 degree). Off in calm mode.
- Flash from the side of the blow with a rim term in the material, 2 or 3 frames, then none for 9. Squash by scaling the trunk bone, not the body root.
- Camera in a duel: frame both, ease in (about 0.045 of the gap a step), do not swing during a warning.

## Warnings

- The same three shapes and colours on a `Sprite3D` over the head with billboard on, `no_depth_test` on so walls never hide them, and a fixed size on screen.
- The ground sketch as a flat mesh or `Decal` under the threat.
- A foe out of view: an arrow at the screen edge and the warning sound from an `AudioStreamPlayer3D` at its place. Better still, the referee gives no turn to a foe the camera cannot see (`camera.is_position_in_frustum`).
- Depth is hard to read: the closing ring matters more in 3D than in 2D. Widen the repel window by 2 steps until people tell you otherwise.

## Check before you trust it

Run the players of `bots.gd` against your 3D build through the same `coming()` and button bits, then add one check 3D needs: in every blow, the frame of first contact and the frame the rules say differ by at most 3.
