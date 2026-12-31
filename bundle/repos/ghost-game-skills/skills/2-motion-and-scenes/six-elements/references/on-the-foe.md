# What stays on the foe, hit bits, and the foe's answer

## Stays: own place and own motion, so it reads without icons
s = the foe's height, w = its width, t = steps since the hit. All in bright tones, drying over the last 40 steps.

| Element | Where | Motion |
|---|---|---|
| Fire | 5 flames at box points (.55,.30) (.14,.62) (.88,.60) (0,1) (1,1), heights .62 .46 .50 .36 .32 of s | height x (1 + .10 sin(.23t + 2k)), frame changes every 5 steps |
| Water | 5 to 7 drops running down, 2 rings at the feet | u = frac(.020t + .29k), y = .12 + .82u^2; ring u = frac(.012t + .5k), radius w(.45 + .5u) |
| Earth | 4 rocks at the feet, 3 dust puffs | y = feet - .30s sin(PI u), u = frac(.026t + .31k), spin .05 a step, turn by turn |
| Wind | 3 bands at heights .18 .50 .84, radius w(.72 - .08k) | arc of 4 rad turning .18 rad a step |
| Light | 5 stars on a ring above the head, radius .58w by .12s | .05 rad a step |
| Ice | 5 six-arm stars on the body, a rime of spikes at the feet | size breathes .11s + .04s sin(.2t + k) |

A new mark replaces the old. A colour tint over the foe is extra (alpha 0.46 x smoothstep(0, 30, left)); it may
not be the only sign, because colour dies in grey.

## Hit bits
5 bits (12 heavy, a third in a calm setting), at most 50 alive, life 18 to 36 steps. Speed .010 to .036H a step,
gravity .0016H x fall a step, no drag, size shrinks to 60%, dries after 55% of life.
Size .016 to .040H x {fire 3.2, water 3.0, earth 2.6, wind 3.2, light 4.2} x (1 - 0.4u).
Ice shards: size .018 to .050H, speed .012 to .042H plus .012H up, gravity .0022H, life 20 to 40, fall and tumble.
Fall factors: ice 2.2 (of the .0016H), water 1.4, earth 1.8, fire -0.6, wind -0.2, light 0.

## The foe answers (the same for all six)
- Jolt 10 steps (5 if blocked): s = (jolt/10)^2, x1.4 heavy. Scale x (1 + .17s), y (1 - .13s), shove .075 H s.
- A white four-point burst for 6 steps at the near side, star length .27H (.40 heavy).
- 7 drops (12 heavy) in the FOE's own colour. White says contact, the drop colour says who was hurt, so neither
  competes with the element. The example does not draw this part.

## Play numbers that worked as a starting set (60 steps a second, speeds in H per second)
| Element | Mark lasts | Every hit | Heavy blow |
|---|---|---|---|
| Fire | 240, -2 health every 30 | burns | weak foes panic 130 and pass it on by touch |
| Water | wet 300 | push 2.2 | slides 5.0 along, 0.9 up |
| Earth | 120 | stun x1.5 | trips 3.2 up, 0.6 sideways, shake 0.3 |
| Wind | 90 | push 1.4 | lifts 5.5 |
| Light | 240 | +30% on a marked foe | stands stunned 70 |
| Ice | wet 420 | wets | freezes a wet foe 190 (dry 80, leader 70); the breaking blow counts double |

Leaders and duels: only the heavy blow, and only as a loss of balance. Some foes ignore their own element.
Balance these in your own game; they are not tested here.
