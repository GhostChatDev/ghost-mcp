---
name: painted-duel
description: "A face-to-face duel won by balance, not health, and a crowd that fights fair: moves as data, one hit-stop clock, forgiving input, guard and repel with a shrinking window, foes that strike in rows, three warnings told apart by shape, sound and colour, difficulty that never changes a pose, teaching by doing, and four rule-made players that prove it. Comes as Godot 4 code: a gray box, and a painted version with posed figures when the motion, places and element skills stand beside it. Use when you want a tense sword or staff duel, blocking or parry that feels good, a boss that rewards watching over mashing, or a crowd that stops piling on."
---

# Painted duel

A method and its numbers, taken from a finished painted game and written again from nothing as a small library.
The promise: **only striking loses, only blocking loses, mashing loses, watching and answering wins in about half a minute.**
A step is 1/60 second. H is the hero's body height.

`combat-design` chooses which moves a game needs. `boss-fight-design` builds a whole boss. This skill is one finished way to run a duel, with the code.

## Run it

```
godot --path THIS_FOLDER                                    # play: a gray box, no art
godot --headless --path THIS_FOLDER -s duel/test.gd         # the rules and the players: PASS or FAIL
godot --headless --path THIS_FOLDER -s duel/smoke.gd        # the gray box starts and runs in all three modes
xvfb-run -a godot --path THIS_FOLDER -s duel/picture.gd --rendering-driver opengl3 --audio-driver Dummy
godot --path THIS_FOLDER -s duel/play_painted.gd            # play it painted (needs the three skills below)
```

Keys: A D walk, Space jump (twice against a sweep), J strike, K guard and repel, L roll, 1 2 3 way, T teacher, C crowd, M calm, R again.

![six moments of the painted duel](example.png)

## Painted: how the skills join

`duel/painted.gd` is the joined example. It only reads the rules and draws them with
[weight-in-every-move](../../2-motion-and-scenes/weight-in-every-move/SKILL.md) (figures),
[painted-places-and-sound](../../2-motion-and-scenes/painted-places-and-sound/SKILL.md) (the room) and
[six-elements](../../2-motion-and-scenes/six-elements/SKILL.md) (water on the hero's blade). Copy this glue:

- **One clock:** while the duel is stopped, do not step the figures.
- **The rules move, the figure follows:** `place(x, y)`, `turn()` when the face changes; feet stay planted.
- **Your timings, its poses:** `add_move(name, startup, active, recover, like)`, then set `s` to the rules' step.
- **A warning is a long wind-up:** one wind, hit and end pose for each of thrust, sweep and grab.
- **One floor:** `arena` in `moves.json` is narrowed to the room's width; the room gets flat ground.

Not joined: the sounds (the duel plays its own stand-in tones; use the WAV files of painted-places-and-sound
in a game), and the room's stand-out check has not been run on these figures.

## The files

| File | What it holds | Touches nodes? |
|---|---|---|
| `duel/moves.json` | every number: moves, weights, ways, foes, rows, crowd | |
| `duel/rules.gd` | clock, press buffer, balance, repel window, row choice, crowd referee, juggle, shake, warning sounds | no |
| `duel/hero.gd` | walk, jump, roll, chains with a pause branch, guard, repel | no |
| `duel/duel.gd` | the duelist: rows, ward and answer, warnings, kneel, last stroke, seals | no |
| `duel/yard.gd` | small foes held back by the referee | no |
| `duel/bots.gd` | players made of rules | no |
| `duel/game.gd` | keys, gray boxes, warnings, star, numbers, shake, sound | yes |
| `duel/painted.gd` | the same game drawn with figures, room and element | yes |

## Where it differs from the house rules

`weight-in-every-move` gives the house rules for a new game's blows. The duel shares its hit stop (3, 6, 8), its 6-step
buffer and its jolt and flash. It differs on purpose in three places, because its rule-made players proved it this way:
its blows are slower (startup 5 to 15, recovery 14 to 28); a guard or a roll may break your own blow without a hit, and a
chain goes on after a miss, 3 steps later; and there is no 48-step safe time, because the beats of a row are the content.

One exception to `boss-fight-design`: it asks at least 24 steps of sign before a first blow. The answers warn 20 and
22, because they follow the player's own strokes after a bright clack.

## Do it

1. **Write the promise** of your duel as the four lines above, before any number.
2. **Put your moves into `moves.json`.** One row a move: startup, active, recovery, damage, weight, reach, step in, when the next may start after a hit and after a miss. [numbers](references/numbers.md)
3. **One clock.** Hit stop 3, 4, 6, 8 steps by weight (light, mid, heavy, finisher); two stops never add; presses are read but do not age while stopped.
4. **Guard and repel on one button.** Held: a block that costs health and balance. Pressed just before contact: a repel that costs nothing. The window is 10 steps, then 7, 4, 0 if pressed again within 30; a success makes it whole.
5. **End by balance.** The foe's health never reaches 0 alone. Repels and strokes fill its balance; full, it kneels; one press puts out one of his seals. Two seals.
6. **Make him ward.** Facing you and standing, he takes no health from a stroke, and after 2 or 3 his clack turns bright and he answers. The guard is what stops "only strike" (it takes the health
   damage). The answer is for the feel: with it removed the striking bot still wins 0 of 30.
7. **Strike in rows.** A row is a warning, then blows on its own beat, then an opening. Never the same row three times, never two special rows in a row. [fairness](references/warnings-and-fairness.md)
8. **Three warnings that need three answers.** Each differs in shape, colour and sound:

   | Warning | Shape | Colour | Sound | Answer | Guard |
   |---|---|---|---|---|---|
   | thrust | arrow, level line on the ground | crimson `#f73975` | rising tone, 0.62 s | roll into it | repel only, never block |
   | sweep | sickle, flat arc over the floor | teal `#4ad8c1` | three falling taps | jump, then jump again | goes through |
   | grab | two claws, brackets closing on you | lime `#e9e64a` | low falling growl, 0.8 s | get away | goes through |

9. **Difficulty changes numbers, never poses.** Window x1 / x1.6 / x2.4, damage x1 / 0.75 / 0.35, time between blows x1 / 1.15 / 1.35. After falls his balance shrinks 14 % each, to half.
10. **Teach by doing.** A teacher who warns long (54), hits weakly, never takes the last health and kneels after three repels in a row. [teaching and proof](references/teaching-and-proof.md)
11. **Prove it with players made of rules**, then tune only `moves.json` until PASS.
12. **Let a person play it.** The bots cannot tell you it is fun.

3D with Godot: [references/godot-3d.md](references/godot-3d.md), advice that is **not proven in a finished game**.

## Check

`godot --headless --path THIS_FOLDER -s duel/test.gd` must end in `PASS`. It printed on this code:

| Player | Presses | Won | Median | Range |
|---|---|---|---|---|
| strokes | strikes every 7 steps | 0 of 30 | 12 s | 10 to 14 |
| blocks | holds guard | 0 of 30 | 25 s | 23 to 29 |
| wild | a random button every 3 to 5 steps | 0 of 30 | 19 s | 12 to 29 |
| watch | answers what it sees, errs 15 % | 27 of 30 | 32 s | 28 to 40 |
| turtle | guards, strikes only when open | 0 of 30 | 22 s | 16 to 28 |
| rolls | rolls and strikes | 0 of 30 | 24 s | 16 to 44 |
| child | story way, errs 35 %, shaky hand | 10 of 10 | 29 s | 26 to 32 |

It also stages one contact for each claim (hit stop, block cost, the answer, blade room, grab stumble, the ending,
no foe inside the hero).

It fails when: the window stops shrinking, the referee's gap is removed, the ward is removed, or a tapped repel is lost because the button was let go.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| "I tapped in time and still got hit" | the repel asked the button to be held | the window counts after release too. With the hold required, the watching bot fell from 27 wins to 2 |
| "I just mash" | stray strokes land on a standing foe | ward, then an answer |
| "I hold guard forever" | guard answers all | two warnings go through it, one cannot be blocked |
| "He turned after I dodged" | it follows to the last step | no turning from 9 steps before contact |
| "They all jump me" | every foe decides alone | the referee: 2 at once, 24 steps apart, none from off screen |
| Chains stall in a crowd | full hit stop on every hit | from the 10th hit cap it at 2, finisher 5 |

## Works well with

`feel-tricks` (single fixes, among them attack slots and warnings), `hit-sparks-and-dust` and `attack-animation` once the boxes feel right, `game-sound-by-code`, `feel-playtest` for a judge who did not build it.
