# Big form and sound

## Big form: bigger and layered, not brighter
For the special move only. A back layer behind the foe and a front layer before it. H = hero height, A = reach.
The shape itself says the element: up = fire, out along the ground = ice and rock, sideways = water, round = wind,
all directions = light.

| Kind | tall | thin (width/height) | every (x H) | stays (steps) | lean |
|---|---|---|---|---|---|
| marching crystals | 1.18 | 0.40 | 0.30 | 46 | 0.30 |
| breakers | 1.42 | 1.45 | two waves | 78 | 0 |
| flame wall | 2.1 | 0.36 | 0.42 | 36 | 0.12 |
| rock teeth | 1.2 | 0.72 | 0.50 | 40 | 0.22 |
| funnel | 1.6 | 0.7 | 0.25 | 80 | 0 |
| rays and rings | 2.4 | 1.0 | - | 62 | 0 |

- Rows of growths: each starts at |i| x 2.1 steps, height H x tall x (1 - .45|i|/(n+1)), pops over 11 steps with
  1 + 2.4q^3 + 1.4q^2 where q = age/11 - 1 (a small overshoot), dries over 28 steps after `stays`.
- Waves: the second comes 9 steps later and lower, travels from .35H to about A - .35H over 44 steps.
- Funnel: 7 arcs at heights (.06 + .17i)H, radius A(.07 + .038i), flat ry = .22rx, turning .24 rad a step.
- Cast: freeze 5 steps, shake 0.45. Cooldown about 600 steps.
- A calm setting keeps a third of thrown and looped small things.

The example draws one side (ahead of the hero), one layer, one moment. Drying and layering are yours to add.

## Sound idea
Each row's `sound`: `noise_ms` (grain), `noise_low` (under 1000 the grain is the low part, else the high part),
`tones` in Hz, `decay_ms`, `rise` (positive: tones bend up and come one by one, as bubbles; negative: they drop).

| Element | Idea | Recipe |
|---|---|---|
| Ice | glassy crack | 40 ms high grain, 2100 3170 4230 Hz, not in tune with each other |
| Water | splash, bubbles | 220 ms middle grain, 320 430 560 Hz bending up |
| Fire | roar, crackle | 420 ms middle grain, 90 and 137 Hz falling; add 6 to 10 tiny clicks for crackle |
| Earth | thud, gravel | 160 ms low grain, 62 and 84 Hz falling |
| Wind | swelling air | 500 ms grain that rises and falls, no tone |
| Light | bell chord | 784 988 1175 Hz, long ring |

Under it lay the blow itself (crack, body, material, tail), 3 or 4 takes, pitch jitter a few percent, the whoosh
timed to peak 1 to 3 steps before contact. `make_sounds.py` makes only the element layer. Nobody has listened to
its output: treat it as a first try, and listen before you keep it.
