# Rows, fairness, warnings, difficulty

## 10. Rows and fair play (in code)

A row: `warn` steps to the first contact, `blows`, `beats` from contact to contact, `open` steps to punish, `often`, and from and to which distance.
The Gatekeeper's rows are new, the numbers are the shape that worked in the source game:

| Row | Warn | Beats | Open |
|---|---|---|---|
| two taps | 32 | 22 | 46 |
| held breath (the late one) | 36 | 40 | 56 |
| roll call | 34 | 18, 18, 26 | 54 |
| tap and mow | 32 | 48 | 50 |
| pendulum | 30 | 19, 19, 19 | 48 |
| pike (thrust) | 46 | | 50 |
| clutch (grab) | 50 | | 50 |
| answer after a ward | 20 to 22 | 20 | 30 to 34 |

Rules, all in `duel.gd`:
- He turns to you until 9 steps before contact, then the blow stands.
- In the last 7 steps he closes in, at most 0.40 H (a blow may say more), and stops at 0.72 of its reach.
- Blades keep 0.95 H; at the wall you give way instead.
- No blow follows another sooner than 18 steps (tested on every row).
- A grab that had you in reach and missed makes him stumble.
- No row starts from off screen. The arena of the gray box is small, so only the crowd's referee tests this.
- He rests 34 to 66 steps between rows and stands off at 1.55 H.

Crowd (`yard.gd`, `give_turn`): 2 at once, turns at least 24 steps apart, a turn ends after 260, foes 0.42 H apart, the next is the one with the best `waited seconds - distance in H + a random 0.5`, never one off screen. Small foes warn at least 15 steps (here 40 and 52).

**Weak:** a room or a hard level in the source game let 3 attack while the notes said 2. Decide the number per room and test that room. The crowd here has no players made of rules: only its turns are proven, not its balance.

## 11. Warnings

- Ring: radius 0.17 H disc, the ring around it shrinks from 2.07 to 1.32 of that radius and closes at contact. It appears 1.45 times as large and settles.
- Sketch on the ground, growing more solid (alpha 0.35 to 1): thrust a line at 0.52 H from 0.75 H ahead, growing to 1.05 H, with a head; sweep a flat arc 1.05 by 0.13 H; grab two brackets closing from 0.62 to 0.40 H.
- Small foes: one upright stroke with a dot (guard answers it), two crossed strokes (it does not).
- Sounds are made in `DuelRules.warning_sound`. Make them louder than the music.
- **Weak:** nobody listened to these three sounds or judged the shapes at phone size. Do both: close your eyes and name each of 10 random sounds; print the picture grey and name each shape.

## 12. Difficulty and mercy (in code: `hardness`)

| Way | Window | Harm | Time between blows | Window in steps |
|---|---|---|---|---|
| duel | x1 | x1 | x1 | 10 |
| journey | x1.6 | x0.75 | x1.15 | 16 |
| story | x2.4 | x0.35 | x1.35 | 24 (and his balance x0.6) |

After falls: his balance -14 % each, down to half; from the third fall harm -12 % each, down to 45 %. Say nothing about it.
The test checks that the blows of a row are the same on duel and story, only later.

**Mended:** in the source game two ladders (a way and a five-step level) stacked with the mercy, hard to reason about. Here there is one function. If you add levels, let them add foes and health only, in the same function. Changing `open` or the poses by difficulty would break what the player learned.
