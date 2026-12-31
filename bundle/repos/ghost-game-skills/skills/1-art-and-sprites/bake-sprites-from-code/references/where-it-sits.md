# Where an effect sits

A ripple, splash, puddle, dust ring, scorch mark or shadow belongs to a **surface**, not to the thing that caused it.

WRONG: rings at the end of a water arc that is still in the air. They look like floating drinking glasses.

![Wrong: rings hang in the air around the end of the arc](wrong.png)

RIGHT: the arc goes on until it meets the water. The rings lie on the water line, flattened by the view, and the arc's end touches them.

![Right: flat rings on the water where the arc touches it](right.png)

Both made by `python3 scripts/sits.py demo OUT`.

## The one question

`sits(surfaces, x, y)` in `scripts/sits.py` (and `sits.gd`) looks for the first surface **under** the point.

| It finds | It says | Draw |
|---|---|---|
| nothing in reach | `fall`, no floor | drops or sparks that move down. No ring, no puddle, no shadow |
| a surface further than a few px below | `fall`, floor | the same; each drop carries the floor and ends there |
| water, touched | `ring` | rings on the water line |
| wet stone, touched | `splash` | short drops and short flat dashes |
| dry ground, deck, stone, touched | `dust` | a low dust ring |

## Rules

1. **Ask from where it was.** A fast drop jumps past a floor in one tick. Ask with the old position, then see if the new one is past
   the floor, and put it on the floor. Asking with the new position finds nothing, and the water runs through the ground.
2. **Make the effect where and when each drop lands**, not when the blow starts.
3. **Centre on the surface line**, never on the tool's tip or the body's middle.
4. **Flatten by the view:** height / width 0.16 (dust, thin rings) to 0.31. One ratio for the whole scene. (The example: 0.2.)
5. **One line width all round.** A circle scaled into an oval gets fat sides: draw the oval path with a stroke.
6. **Clip to the surface:** stop at a ledge, at a step over 12 px, at a bank. No shadow on water or over a hole.
7. **Layers, back to front:** water and mirror, scenery, ground, contact shadow, far half of a ring, the figure, near half of the ring,
   drops and foam, front pool or grass.
8. **Shadow:** two soft ovals (a wide faint one, a small dark one), smaller and fainter the higher the figure is above what `sits` found.
9. **Trails and smears** stop at the floor line and stay thin over the face.

## Numbers (hero 150 px; scale with the hero)

The arc and rings are run by `example_scene.py` and `scene.py`, the grit and puff by `scene.py --ground stone`. The wading and
standing numbers and the two-tone dust are **not run here**.

| Effect | Numbers |
|---|---|
| Water arc | falls 0.34 px per tick each tick, 13 ticks long; three strokes (deep, mid, light on top); 34 drops |
| Impact | when the first drop lands: 16 drops thrown up (1.8 to 3.8 px a tick) and a foam patch for 16 ticks. Put the water line well inside the visible water, not on its far edge |
| Ring | radius 7 + 0.85 per tick, second ring at 0.58, gone after 55 ticks, at most 9 |
| Entering water | strength = fall speed / 14, kept in 0.35 to 1; wading every 14 ticks 0.32; standing every 75 ticks 0.18 |
| Dust | 20 ticks, hard tones, dark first, light last; slows by 0.86 sideways |

## Check

A test scene with the figure on flat ground, at a ledge edge, over water and in mid-air. Mid-air must show no ring, and no shadow
except one on a real floor below.
