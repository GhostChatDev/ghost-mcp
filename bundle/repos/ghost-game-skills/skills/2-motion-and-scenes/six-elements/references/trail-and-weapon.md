# The trail from the true path, and the weapon's life

## Record
- Take `(grip, tip)` from the bones every step while a blade blow runs. Start
  clamp(round(0.36 x startup), 1, 4) steps before the strike (up to 4 in the air, 1 for kicks) and stop at
  startup + min(active, 9) + 2.
- Between two steps add 4 samples. Turn the blade (angle and length lerped). Turn the fist round its shoulder
  too: the example's check measures how far straight lines between steps would cut the corner (4.2 px at H 160).
  The example's swing is two plain turns, so turning follows it exactly; on your own rig measure it again.
- A new blow starts a new piece. Never join two strokes.
- Each step: age the samples, move them with the hero (at most 0.2H a step, then x0.55 across, y0.92 down),
  drop samples older than 12 steps (5 for kicks).

## Shape and paint (the common crescent)
- fresh = 1 - age/12. Width = 0.88 x fresh^0.7 x smoothstep(0, .42, v) of grip-to-tip. Outer edge at r 1.05.
- Smooth both rims 4 passes of .25/.5/.25, ends fixed.
- Three bands split at 0, .26, .58, 1 with tones 2, 1, 0; colour = mix(deep, bright, smoothstep(.45,.80,fresh)).
- Opaque outer edge, a see-through inside, all gone in 8 to 16 steps. Drying by grain looks like paint; a plain
  fade looks like fog. Fire and earth here use full strength tones: soft ones vanished on bright places.
- When the point moved more than 0.10H, shed one bit along its motion.

The example shows one frame at contact with all samples fresh. It does not age the trail over time.

## The weapon has a beginning and an end
- A value `grown` 0..1: up 0.22 a step while attacking with it or within 80 steps after, down 0.07 a step
  (0.25 during a punch or kick). Length = full x smoothstep(.3, 1, grown).
- Grow: 3 bits a step between elbow and fingers while under 0.35. The fist clenches with smoothstep(0, .5, grown).
- After 80 quiet steps: white zigzag cracks 0.022H wide at four places. On breaking: 2 bits at 5 places.
- Draw it straight out of the forearm (all joints on one line), so it reads solid and never bends or lags.
- Keep the face clear: cut the strip inside a circle of 0.11H round eyes and mouth.
- Forearm behind the chest: draw the weapon before the figure. Forearm pointing at the camera: close the
  wrist with a faceted lump.
- The bits must use the row's own brush. A fault in the source game gave every element the same
  diamond slivers because one flag was always set; test that each row's brush is really reached.

## Draw cost
Put all stamps of one node in one triangle array, so an effect draws in one or two batches. The example draws
triangle by triangle to stay short. Do not ship it like that on a phone.

## An element on your own tool (not proven in a game)
Keep your tool's outline, do not replace it with the row's weapon. Take its grip and working end as `(grip, tip)`.
Draw the row's trail from those samples, shed the row's bits from the working end, and lay two or three small
pieces of the row's own shape (a crystal, a tongue, a rock) on the outer half. The face stays clear.
