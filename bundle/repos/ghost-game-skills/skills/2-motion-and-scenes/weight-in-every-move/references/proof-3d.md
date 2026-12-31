# Proof, weak points, character sheet, Godot 3D

## Measure

Per step: travel of hands, feet, weapon tip, hips, head; change of that travel (jerk, freeze left out); planted
foot slide; limb length; contact step; settle. Caps from the source game, H per step: hand 0.68, foot 0.80, tip 1.40,
body 0.45; jerk 0.90, 0.95, 1.65, 0.52; slide 6 px; limb 1.50 times; turn jerk 35 degrees per step per step.
These are loose ceilings. `scripts/check.gd` also holds quiet steps (no blow, no fall) much tighter.
Then look: a sheet of front, three-quarter, side, back and key poses, each with a black silhouette below; a film
strip per move with step, move, phase and face printed on each picture. Someone else judges the film.

## Weak points, and what was done about them

| Weak in the source | Here | Still open |
|---|---|---|
| A long weapon on a big head needed huge special code | short weapon, one plain blow | no safe-road planner |
| Every stroke hand-tuned | one timeline for all blows | rich strokes still need hand keys |
| Two solvers and two sets of numbers side by side | one file for 2D and 3D | |
| Arms and legs merged in silhouettes | darker far limbs, check: hand clear of head | only the head is tested; look at the shapes |
| Contact unclear in stills | hit box drawn, check on the first touching step | the blade only, not a body to hit |
| Smoothness limits read but never run | the check runs and each break fails it | numbers are not beauty |
| Documents drifted from the data | the numbers live in `moves.json` | the tables in the skill are written by hand |
| Feel proven by bots only | | no person has played this |

## Character sheet

Front, side, back at one scale, one palette, feet on one baseline. With a 3D figure this is free: one
orthographic camera of fixed size and height, turn the figure -90, 0 and 90 degrees, unshaded colours
(`scripts/film.gd` does it). With drawn art: draw the baseline first and measure the head top in all three.

## Godot 3D (advice; not proven in a finished game)

`scripts/figure3d.gd` shows only that the same pose numbers move simple shapes with the same still feet.

- Run rules in `_physics_process` at 60 and count steps yourself. For hit stop freeze your own counter and the
  animation of the two fighters, not `Engine.time_scale`.
- Rig: a `Skeleton3D`. Drive hand and foot goals with a two-bone IK modifier or your own solve and
  `set_bone_pose_rotation`. Spread twist over 3 spine bones (0.25, 0.6, 1.0), never one joint.
- With Blender clips: play them by step (`AnimationPlayer.seek` in manual mode), so the contact frame is the
  step the rules use. See `blender-rig-and-moves`, `godot-3d-models-in-game`.
- Planted feet: keep the world position of the foot goal; lock in world space, not under the character node.
  On slopes cast a ray down for the height.
- Hit box: a capsule or box swept from last tip to this tip (`ShapeCast3D` or a space-state query), so a fast
  blade cannot pass through. Add soft aim assist that turns at a limited speed.
- Smear: a ribbon mesh from stored hand and tip positions, one step. Stretch by bone scale on the arm only.
- Squash on a visual child node, never on the physics body.
- The pose numbers here are a side view. In 3D a blow also needs sideways keys (z) and a turn toward the target.
- Camera: a lock target, a turn speed limit, shake through `h_offset` and `v_offset` so the aim does not move.
- Film from the game camera and from the side. A blow that reads from the side may vanish from behind.
