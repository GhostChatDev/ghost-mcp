---
name: feel-playtest
description: Use when a move, fight, level or whole game needs a judge before you say it is done. A director pass - play it, film it, give marks out of 10, name the ONE weakest thing, pick one fix, film again. At most 3 rounds. Who builds never judges. With scripts that play a Godot 2D, Godot 3D or browser game (Phaser, PixiJS, three.js, LittleJS) and measure input delay, jump, early and late presses, how hard a hit lands (hit stop, push, flash, sound, shake), a trembling camera, and what a change made better or worse.
---

# feel-playtest: the director

The judge is not the builder. Use another agent, or at least a fresh look at a film only.

## Measure first (Godot, 2D)

`scripts/feel_probe.gd` plays the game by itself, without a screen, in a few seconds. Run it before the first film and after every change:

```bash
godot --headless --path GAME --fixed-fps 60 -s /full/path/scripts/feel_probe.gd -- res://main.tscn player=Hero jump=jump
```

It says how many steps of 1/60 s pass until he moves, is fast, stands and leaves the ground, how high he jumps, whether falling is quicker than rising and a short press jumps
lower, and how many steps too early or too late a jump may be pressed and still counts. `MEND` lines are felt by most players: mend them before you judge anything by eye.
A title comes first? `start=ui_accept`. Other names for the keys: `left=ui_left right=ui_right`. It says so when it cannot measure something.
It also watches the camera: whether it trembles while he runs evenly, whether he stays in the picture, and how much of the picture lies ahead of him.

**How a blow lands:** the key of the blow and the name or group of a foe. It plays the same moment twice with the same dice, once without the blow; what differs, the blow did:

```bash
godot --headless --path GAME --fixed-fps 60 -s /full/path/scripts/feel_probe.gd -- res://main.tscn hit=attack foe=enemy
```

It says when he answers, when the blow touches, how long the world stops, how far the foe is pushed, whether it changes colour, whether a sound comes in the same moment, whether the picture shakes and
comes to rest again, how long the hero is stuck, and whether a second early press counts. `reach=60` when he has to stand nearer or further.

**A 3D game in Godot** (seen from behind, from above or through his own eyes) has its own script, `feel_probe_3d.gd`:

```bash
godot --headless --path GAME --fixed-fps 60 -s /full/path/scripts/feel_probe_3d.gd -- res://main.tscn player=Hero
```

It finds usual key names by itself (`move_forward`, `jump`, `ui_up` ...), else `forward=... back=... left=... right=...`. It measures the same as above in metres, a blow or shot too (`hit=attack foe=enemy`; it sets the foe in front of him),
and what is special in 3D: how soon his body looks the way he runs, whether a wall comes between camera and hero or the camera ends up in a wall, whether he trembles in the picture on a 144 Hz screen (the most usual fault of a Godot 3D camera),
whether the mouse turns the picture at once and no quick movement gets lost. A game that holds the mouse: run the line without `--headless`.

**Before and after:** `json=/full/path/a.json` keeps the numbers, `before=/full/path/a.json` in the next run writes beside each number what it was, and `NOW WORSE` where the change broke something else.

**In the browser** (Phaser, PixiJS, three.js, LittleJS or none; needs `playwright`):

```bash
node scripts/feel_probe.mjs http://127.0.0.1:5173
```

The game must show where its hero is: `window.game = { ready: true, hero: { get x() {...}, get y() {...}, get ground() {...} } }` (skill `game-loop-contract`). It measures running, jumping and the edges like the one for Godot,
and knows `json=`, `before=`, `above`, `left=KeyA right=KeyD`; `high=up` where y grows upwards (three.js, LittleJS). For a 3D game from above let `hero.y` give z.

A blow in the browser: `hit=KeyX`, and the game shows its foes, `foes: [{ x, y, hp }]` in `window.game` (its own objects will do). It compares the game's numbers and the picture itself with and without the blow,
so it also sees a flash, sparks and a shake that no number tells. The camera: `camera: { get x() {...}, get y() {...}, wide: 960 }`, the left upper corner of the picture in the hero's measure.

**Turning the numbers:** `feel_panel.gd` (skill `feel-tricks`) puts sliders over the running game in Godot, `feel_panel.mjs` in the browser, with before and after on one key. Measure, turn, play, measure again.

Then let `scripts/robot.gd` play the level. It runs, jumps, uses one key against foes, and where it falls it tries another timing the next time:

```bash
godot --headless --path GAME --fixed-fps 60 -s /full/path/scripts/robot.gd -- res://main.tscn goal=goal foes=gull act=swing
```

`FINISHED after 159 s of play, thrown back 13 times, mostly at x 8976`: go and look at that place. With `still` it only stands there; a level that is won like that asks nothing of the player.
A robot that fails is no proof: it knows no wall jump, no dash and no way back to the left. Play the place yourself before you change it.

**Seen from above:** add `above up=ui_up down=ui_down` to both. The probe then measures how he answers, stops and turns round, whether two keys at once are faster than one (1.41 is the classic
fault), and whether he sticks when he pushes into a wall. The robot finds its way round walls to the nearest thing in the goal group, one after the other: `goal=door foes=cat act=stamp via=Bakery`
(`via` is where it fetches something when a door does not take it: a node, or a place as `via=2480,2756`).

From above, a hero without a body of Godot's works too (the game counts its walls by itself): the robot first sets him down on every spot of a throwaway copy to feel where walls are (5 to 15 seconds), then starts the game anew.

In a side view both need a hero that is a CharacterBody2D with a collision shape of his own, and the probe a game that plays the same way twice when `seed()` is the same. They know nothing about fun.

## One round

1. Play it for two minutes. Then play it badly: mash, stand still, run away.
2. Film it at full speed and slow (skill `film-look-improve`).
3. Give marks. Each mark needs one thing you saw, with the time in the film.
4. Name the ONE weakest thing. Pick its card (skill `feel-tricks`).
5. The builder changes only that. Same inputs, film again, show before and after.

- Several faults? Still one card a round: the lowest mark first, the rest go in the report.
- A fault with no card? Name it. Do not force a card onto it.
- Cannot run or film it? Say so. Marks from reading code are guesses, not marks.
- The film must show the effect you judge. If it leaves out the push or the sound, give no mark for it.

Stop after 3 rounds (more only if the marks still rise; fewer if two rounds changed nothing). Only the owner says 10 of 10.

## When to change the numbers

| Number | Raise it when | Lower it when |
|---|---|---|
| 2 minutes of play | faults only show later | the whole piece is seen sooner |
| 3 rounds | the marks still rise | two rounds changed nothing |
| 30 to 70 wins of 100 (raise or lower both ends) | the game is meant to be gentle | the game is meant to be hard |
| Press 8 steps early | early presses still get lost | actions fire that nobody wanted |
| Jump 6 steps after the edge | players still fall off edges | the hero jumps from thin air |

## Marks

| Mark | Question |
|---|---|
| Answer | Does the hero do what I pressed, at once? |
| Weight | Without sound, in plain black: can I tell light from heavy? |
| Fair | Did I see every hit coming? |
| Feet | Do standing feet stay still? Do runs go by distance? |
| Reads | Do I find the hero within a second? |
| Again | Do I want one more try? |

## Motion laws to check

1. Table first: ready, strike, follow, recover in 1/60 s. The blade touches on the first strike step.
2. The wind-up nearly stands still, then the blow moves in one or two steps.
3. The world stops on the contact picture.
4. The one who is hit is bent away, different for head, belly and leg.
5. Feet that stand do not slide. Hair and cloth come later than the body.
6. A press 8 steps early counts. A jump 6 steps after the edge works.
7. A foe warns before it hurts: shape, sound and colour.

## The test player

A bot or many plays as a usual player should win 30 to 70 of 100 (over 70: make the game harder; under 30: easier), never by standing still or mashing.

## Tried

The probe in Godot 4.8: heroes with known numbers (a press counts 8 steps early and 6 late, keys read 7 steps behind) gave exactly those; six planted faults were found. The robot finished two whole games built by an AI and named the hard place in one
of them (moving rafts). From above, a hero who runs aslant too fast, one who sticks to
walls and one on ice were found, and the robot finished seven whole games built by an AI, three of them without any bodies. A goose that shoved the hero was once taken for his top speed; that is mended. A blow with known numbers gave exactly those, ten faults planted in it and two in the camera were found, and on foreign games it first gave false alarms that are mended.
In 3D: a hero with known numbers from behind and through his own eyes, eighteen planted faults, Godot's own ready-made 3D hero with four cameras, and a captured mouse in a window.
In the browser: heroes with known numbers, six planted faults, a blow with known numbers and eleven faults planted in it, two of a camera, a blow in the real Phaser 4 (from the side and from above), and a hero each in the real Phaser 4, PixiJS, three.js and LittleJS. Not tried: a finished browser game, Firefox and Safari, Godot before 4.8, a finished 3D game, a gamepad, a hero who moves by tiles or by mouse.

## Report

Marks, the weakest thing, what changed, before and after, and what was not checked.
