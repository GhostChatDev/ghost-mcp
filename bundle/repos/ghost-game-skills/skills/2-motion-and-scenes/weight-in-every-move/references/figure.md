# The figure: recipe, poses, solver, look, faces

## A text recipe becomes a painted 3D body (for a 2D or a 3D game)

One text file holds body type, colours by role, costume measures and texture size. A script builds the mesh and
the texture, so a colour or a prop is a one-line edit and every angle is free.

1. Body: soft ellipsoids and tapered rods, each owned by a bone, blended with a smooth minimum, meshed with
   surface nets, smoothed 2 times (0.4), snapped back to the surface.
2. Cloth: a shell pushed out along the normals by `0.012*(0.9+1.25*wide)+0.004*bump`, folds added, smoothed,
   never closer to the skin than 0.004 H, open edges turned in as a hem (0.006).
3. Weights: `exp(-(d - dmin)/0.016)`, 4 bones per vertex.
4. Unwrap: group faces by the 6 axis directions, 4 majority passes, shelf-pack with 3 px gaps.
5. Paint each texel: base, stuff pattern, form shading (occlusion and a fixed light; shadow multiplies toward
   cool violet, bright screens toward warm), then 3 brush passes broad to small (size 1.35, 0.8, 0.5), then crisp
   edges, seams, island dilate. Eyes and glows skip the shading.
6. Put line width, occlusion, gloss and glow into the vertex colour. Expressions are blend shapes.

Sizes that worked: 1 unit = sole to eye top, texture 1024 px, about 68 bones (body and head 14, arms 6, fingers
16, legs 14, weapon 4, scarf 14), about 26,000 mesh points.

## Pose words

`hips (ahead, up, near), yaw, lean, bow, side, twist, bend, crunch, tip, look, nod, tilt, hand_r, hand_l`
(from 0.10 above the chest), `elbow_r, elbow_l` (pole directions), `grip, aim, deep, flat` (weapon), fingers,
`foot_r, foot_l` (ball of the foot, heel angle, toe heading), `tumble, long, rest, drop`.
A file line is: pose name, optionally "like other", then only the changed words. `+20` means relative.
Mirror: negate the sideways parts; 180 - x for yaw, look, aim and toe heading.

## Solver order

Tumble, hips, chest, spine (3 bones at 0.25, 0.6, 1.0 between hips and chest), neck, legs, arms, weapon, loose
parts.

- Two-bone IK: clamp reach to `[|a-b|+0.02, 0.995(a+b)]`, `x=(r²+a²-b²)/2r`, `y=sqrt(a²-x²)`, bend to the pole.
- Knee pole: foot forward + 0.8 hip forward, a little up. The shoulder follows a far reach by 0.14 of it.
- Two hands: solve the far arm, turn the hand, move the goal so the palm (not the wrist) sits on the shaft,
  solve again. Fingers curl 1.45 rad at the knuckle, 2.9 at the tip.
- The weapon never enters the floor: clamp its pitch so tip and butt stay 0.025 H above.
- A small hero with a big head or a long weapon needs many special cases (the source game needed over a thousand lines).
  Choose proportions and a weapon length that avoid it.
- Viewer for a 3D body seen as 2D: distance 2.8 H, eye height 0.55 H. Near things grow by `2.8/(2.8-z)`. The
  solver needs no screen, so tests and hit boxes use the same numbers. A three-quarter default (about 45
  degrees) keeps the face in view.

## The inked painted look (each figure in its own small 3D picture, drawn as a sprite)

- Paint pass: unshaded two tones, the shadow edge broken by the brush height; a gloss spot; far parts 0.42
  toward shadow; faces get 0.2 to 0.28 extra light.
- Outline pass: front faces culled, pushed along the normal by 0.006 to 0.013 H, near-black tinted by the paint.
- Sprite pass, in order: a painterly filter (3x3 windows, take the calmest), a rim of 0.0125 H (1.6 to 9 px)
  from the back light, a thinner warm rim opposite, a broken white line 2.3 px toward the key light, then room
  tone, hit flash. Weak machines drop only the painterly filter.
- One sprite per figure means one viewport per figure. Measure that on a phone before you rely on it.
- More on lines: `ink-lines-in-3d`.

## Faces that read small

- Few large features that move as whole shapes. Twelve moods: calm, keen, glad, proud, effort, surprised,
  worried, sad, hurt, angry, frightened, talking. Each is lid angles, mouth shape weights and gaze. Ease to it.
- Blink: a 9-step sine about every 200 steps, offset per figure, the far eye 6 steps later. None in effort,
  fright or joy.
- Hold a mood at least 5 steps, except when hurt, hit, launched or knocked out.
- Eyes follow the nearest foe ahead (within 5 H), eased 0.12, head nods 0.6 of the way.
- The weapon never crosses eyes or mouth outside contact.
