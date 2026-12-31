# Blows, clock, input, camera, hits, guard, balance

H = hero's body height, steps at 60 a second. "In code" means `duel/` does it and you can change it in `moves.json`.
"On paper" means it is a number from a finished painted game that this gray box does not draw or does not test.

## 1. Moves as data (in code)

| Move | Startup / active / recovery | Damage | Weight | Reach H | Step in H | Next after hit / miss | Jump / roll |
|---|---|---|---|---|---|---|---|
| tip | 5 / 3 / 14 | 8 | mid | 1.3 | 0.3 | 8 / 11 | 7 / 7 |
| swing | 6 / 3 / 14 | 8 | mid | 1.3 | 0.26 | 9 / 12 | 8 / 8 |
| great | 15 / 4 / 28 | 18 | finisher | 1.55 | 0.55 | ends the chain | 27 / 25 |
| thrust (after a pause) | 10 / 4 / 20 | 17 | finisher | 1.6 | 0.8 | ends the chain | 22 / 18 |

- "Next" counts steps from the start of the move. Hitting opens the next blow 3 steps sooner than missing.
- The step in is spread over the last 4 startup steps and stops short of the foe.
- One blow hits one target once. A block counts as a hit for cancels.
- **Weak:** reach is one number on a line. A real game needs boxes with a height, and a check that every row finds its pose.

## 2. One shared clock (in code)

| Weight | Stop | Shake trauma | Kick (px at 180 lines) | Stun* | Digit height H* |
|---|---|---|---|---|---|
| light | 3 | 0.28 | 1.4 | 12 | 0.175 |
| mid | 4 | 0.44 | 1.9 | 14 | 0.185 |
| heavy | 6 | 0.60 | 2.6 | 18 | 0.215 |
| finisher | 8 | 0.76 | 3.0 | 22 | 0.250 |

*on paper. Repel stops 5, or 8 on the last blow of a row from the second in a chain. Block at most 3. Balance broken 8 (small foe 6). Last stroke 16, then 26 steps at half speed. No stop longer than 30. Two stops take the longer one.

**Mended:** in the source game the slow motion was counted from the call, so a stop asked at the same moment ate its first steps. Here it counts only steps that run: ask for 16 and 26 and you get both.
On paper: a roll pressed within 13 steps before a blow slows the world for 30 steps to 0.30.

## 3. Forgiving input

- In code: a press is kept 6 running steps; coyote 6; a pause of 12 steps after a blow gives the other blow, and the row lives 26 steps; guard cuts into your own blow before contact or 4 steps after it.
- On paper: a small cross of light at the weapon tip when the pause is long enough (13 steps); after a repel, 30 steps in which a light strike is a special answer; hanging in the air after an air hit (15 steps at 0.15 gravity, at most 120 a jump).
- **Weak:** without the glint nobody finds the pause blow. Draw it before you count it as a move.

## 4. Camera

- In code: `DuelRules.shake`: at most 4 px on a 180-line picture, trauma falls 0.05 a step, the kick springs back (pull 0.25, keep 0.7), all of it off with calm (M).
- On paper: in a duel (foe within 3.2 H) zoom eases to 1.42, to 1.60 for the last stroke, feet at 0.74 of the picture height, each repel pushes in 0.022 x (1 + 0.2 x chain). The gray box only follows the middle.
- **Weak:** shake was never judged on a phone by a person.

## 5. The struck foe

- In code: warm flash at most 3 steps and then none for 9; squash 17 % wide, 13 % short; a four-point star for 6 steps at the clash.
- On paper: squash over 10 steps, shove 0.075 H; 7 drops of its own colour (heavy 12); scratch lines 4 + 2 x weight along the blow for 11 steps; 3, 5, 8, 12 sparks by weight; sound in layers (swing loudest 2 steps before contact, crack, body, material, tail), at most 3 at once.
- **Weak:** several painters drew these in the source game and overlapped. Use one.

## 6. Damage numbers

- In code: bigger by weight, add up while you keep hitting, written beyond the foe so they cover no face and no warning.
- On paper: 42, 48, 62, 78 steps; add into one within 40 steps and 150 px; at most 9 on screen and 2 a foe; a finisher clears the others; own harm red with a minus.
- **Weak:** the gray box has one number and no search for a free spot.

## 7. Knock, lift, juggle (functions in code, no air fights in the gray box)

- Author heights, derive speed: `launch_speed(h)` with g = 0.22/26 H a step each step. The test checks the height it reaches.
- Each air hit lifts less: `lift_height` takes 8 % per air point. On paper: gravity also grows 3 % per point, and each foe has a limit, after which it is safe until it lands.
- On paper: bounce off a wall once if faster than 4.5 H/s (speed x -0.45, rise 0.5 H); a thrown body hits others; slams shake the floor to both sides (0.8 to 2.1 H); lie 26, rise 16, both safe.

## 8. Guard and repel (in code)

| | Numbers |
|---|---|
| window | 10, 7, 4, 0 by presses within 30 steps; a success resets |
| repel | no harm, chain kept 80 steps, you slide 0.07 H, costs 3 balance and never breaks it |
| block | a quarter of the harm, never kills, slide 0.22 H, balance 14 / 22 / 36 / 48 by weight; broken: you sit 30 |
| a hit | balance 8 / 12 / 20 / 26 |
| your balance | 100, 20 a second back after 40 steps, 1.6 times faster while guarding |

The repel notes climb along a chain: `REPEL_HZ` is D E G A C D, and the test checks they rise. **Mended:** in the source game the note said those letters and the data held other pitches. Pick notes from your own music and keep them in one place.

## 9. Balance ends the duel (in code)

| | Gatekeeper |
|---|---|
| seals, health | 2, 300 (health stops at 1) |
| balance | 250; 12 a second back after 60 quiet steps, less when he is hurt (down to a tenth), 0.4 of it while he attacks |
| repel takes | 11 / 15 / 21 / 26 by the weight of his blow |
| stroke takes | warded 0.12 of damage, landed 0.35 |
| right answer | thrust 46, sweep 40, grab 40 |
| kneels | 120 steps; not finished, he stands with half still lost |
| last stroke | within 1.7 H, 44 steps, contact at 14, you cannot be hit; he rises for 92 |

Small foes show a balance from your first repel of them: 34, a repel takes 18 x (1 + 0.25 x (weight - 2)), a stroke half its damage; kneeling, one stroke ends them.

**Mended:** two documents of the source game gave two balances (270 and 250). Here one file, one number. **Weak:** in the source game a line was drawn across the whole picture at the last stroke and the world dimmed. That is on paper.
