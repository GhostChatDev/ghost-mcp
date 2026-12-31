---
name: run-jump-land-animation
description: "Animates a hero who stands, runs, turns, jumps, falls, lands and rolls, with feet that do not slide. Use when a character looks like he is skating or moonwalking, when the walk cycle, run cycle or jump looks stiff, to know how many frames each move needs, for squash and stretch, or for a first moving placeholder hero. Comes with a script that draws the whole set as GIF and sheet and measures the feet."
---

# Run, jump and land

At the end you have a hero with six moves: how many pictures, which poses, how long each stands. His feet stand still on the ground while the body goes over them.
The script gives you a see-through sheet that you can put into a game today and replace with real art later.

![All moves as pictures](example.png)

## Do it

1. **Make the placeholder.** `python3 scripts/move.py demo OUT` gives `story.gif` (all moves in a row), `feet.gif` (feet that stand, feet that slide), `sheet.png` to look at, and `hero.png` with `hero.json` for the game: cells of 104 x 88 px, hero 64 px tall, feet at 50, 80. The JSON has the common form with `frames` and `clips`, so `godot-sprites-from-sheet` opens it as well.
2. **Draw this set first.** Steps are 1/60 second.

   | Move | Pictures | Steps for each | Key poses |
   |---|---|---|---|
   | idle | 4 | 14, 10, 14, 16 | chest up 0.7 % of his height, arms follow; feet never move |
   | run | 8 | by distance, see 3 | foot down, body lowest, push off, in the air; then the other leg |
   | turn | 3 | 4, 3, 3 | brake leaning back, low with the face already round, push off |
   | jump | 5 | crouch 2, take off 3, rise held, top 8, fall held | one fist up and one arm back going up, knees up at the top, both arms up and apart falling |
   | land | 3 | 1, 4, 5 | feet touch, deepest squash, up |
   | roll | 8 | 3 each | dive, once round as a ball, out onto the feet |

3. **The run is driven by distance, never by a clock.** One round is two steps. Measure how far the ground goes by in one round and call it the stride. Then `picture = int(way / stride * 8) % 8`. The example has a stride of 2.1 body heights and runs 4.2 body heights a second: two rounds a second, 3.75 steps for each picture. Ask for your numbers: `python3 scripts/move.py feet --tall 64 --speed 270 --stride 134`.
4. **Why feet slide.** While a foot is on the ground it must go back under the body exactly as fast as the body goes forward. In the example a foot stands for 28.5 % of the round, comes down 0.28 body heights before the hip and leaves 0.32 behind it. If you change the speed, the number of rounds changes with it. For a much faster run draw longer steps, do not only play it faster: above about 3 rounds a second legs look like a sewing machine.
5. **A run flies.** Both feet are in the air for about 40 % of the round. The body is lowest when a foot is under it, highest in the air, about 5 % of his height between. If one foot is always down, it is a walk.
6. **Arms go against the legs.** Left knee forward, right hand forward, elbows at about 90 degrees. Chest 15 degrees forward.
7. **Squash and stretch, little and short.** Take off 0.93 wide and 1.075 tall, crouch 1.07 and 0.935, hardest landing 1.12 and 0.89. Wide times tall stays 1, or he seems to grow. 2 to 5 steps, measured from the feet, never on the body that collides.
8. **The jump leaves at once.** The rules lift him in the step of the button. The crouch is shown for 2 steps at most, while he is already leaving, or not at all. A long crouch belongs only to a jump that is charged.
9. **Choose the air picture by speed:** fast up = rise, near zero = top, down = fall. Never by time, because a short hop has less of it.
10. **From move to move.** With joints: blend angles over 3 to 6 steps, 2 into a landing, 8 into idle. Drawn pictures are not blended: they need the in-between pictures of turn and land. Go from turn into the run at the round where the pushing foot is behind.
11. **Roll:** one turn on 1.6 to 2.2 body heights of way. More way slides, less spins on the spot.
12. **In Godot:** put `scripts/hero_pictures.gd` on a Sprite2D under the hero with `hero.png` as texture, and call `show_move(delta, velocity, is_on_floor())` after `move_and_slide()`. It does points 3 and 9, landing and looking left. It leaves turn and roll to you, because only your rules know when they happen. `point("hand")` tells where head, hair, neck, chest, hip and hand are in this picture, for a lamp, a blade or a scarf. Test: `scripts/hero_test.gd`. The movement itself: `godot-2d-movement`.

**Small example.** Your hero is 48 px tall and runs 200 px a second. Stride 2.1 x 48 = 101 px, so 2 rounds a second, a new picture each 12.6 px. He gets boots that make him 280 px a second: 2.8 rounds, just fine. At 400 px a second draw a second run with a stride of 2.8 body heights (134 px, 3 rounds a second).

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "He skates" | the run plays by a clock | point 3 |
| "He tiptoes in place" | stride drawn shorter than the way he goes | longer steps, or fewer rounds |
| Feet shake a little although the stride is right | a picture stands some steps while the body goes on: speed x (steps - 1) | more pictures; with 8 it is the way of cartoons and nobody minds |
| "The jump is late" | the crouch waits before he leaves | point 8 |
| "He lands like a feather" | no squash, or idle at once | 4 steps deepest pose, then 5 up; dust from `hit-sparks-and-dust` |
| Landing stops the run | the landing is a rule and not only a picture | he runs on in the rules, show 4 steps of landing at most |
| Legs melt together | both legs have one colour | far arm and leg a third darker |
| He flips like a card | the face changes with no picture between | the "swap" picture, 3 steps |

## Look

1. `feet.gif`: a green dot under a standing foot, a red line when it slides. Do the same with your own hero: film him before a wall with stripes, put 6 pictures beside each other, draw a line down from the toe. It must hit the same stripe.
2. `sheet.png` as plain black shapes: which move is it? Rise and fall must not look alike: that was the weakest spot of our own first sheet.
3. `story.gif`: watch only the head. It goes in waves and never jumps.

Score: 3 feet stand, 2 each move is known by its shape, 2 weight in take off and landing, 1 head goes in a smooth line, 1 turn has a middle picture, 1 idle breathes and does not bounce. 10 = nobody thinks about the legs any more. Mend the lowest first.

## Works well with

`attack-animation`, `cloth-hair-follow-through`, `hit-sparks-and-dust`, `pixel-art-by-code`, `blender-to-pixel-sprites`, `sprite-sheet-packer`, `godot-sprites-from-sheet`, `godot-2d-movement`, `platformer`, `film-look-improve`.

Tried: Python 3.13 with Pillow 13; sheet and `hero_pictures.gd` in Godot 4.7.2. The script measures 0.0 px of sliding at 64 px body height, and 38 px when the same run plays at half speed.

Not tried: four-legged animals, heroes seen from above, walking on slopes, and the sheet in a finished game with players.
