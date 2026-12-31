---
name: motion-basics
description: "Makes things move with weight instead of sliding like cardboard: how long, how fast, what goes first, when to rest. Use when an animation, GIF, video, title, logo or app feels stiff, cheap, floaty, too slow or too busy, when someone asks for smooth or natural motion, or before you make anything move. Gives times in milliseconds and a bad and good GIF side by side."
---
# Motion basics

You end with a short list of moves, each with a start, a length and a curve, that feel as if the thing had weight.
Every other motion skill here builds on these numbers.

## Do it

1. **Say what the motion is for, in one sentence.** "It shows where the parcel went." "It tells you the button heard you." No sentence, no motion.
2. **Pick one hero for each moment.** Only one big thing moves at a time. Everything else stands still, or moves less than a third as far.
3. **Give each move a length.** Far and big takes longer than near and small, but not in proportion: twice the way needs about 1.4 times the time.

| What moves | Come in | Go away |
|---|---|---|
| Finger down on a button | 60 to 100 ms | 150 to 200 ms |
| Small thing: icon, switch, tick | 120 to 200 ms | 100 to 150 ms |
| Card, row, message | 250 to 350 ms | 150 to 220 ms |
| Whole page, sheet; name line in a video | 350 to 500 ms | 200 to 280 ms |
| Title or hero in a film, logo | 600 to 1200 ms | 250 to 500 ms |

4. **Give each move a curve.** The gap from one picture to the next is the feeling: wide is fast, tight is slow.

| Name | Use it for | CSS |
|---|---|---|
| arrive | things that come in: fast start, soft landing | `cubic-bezier(.16, 1, .3, 1)` |
| travel | things that go from A to B and stay in view | `cubic-bezier(.65, 0, .35, 1)` |
| leave | things that go for good | `cubic-bezier(.5, 0, .9, .4)` |
| pop | small things only, goes about 10 percent too far | `cubic-bezier(.34, 1.56, .64, 1)` |
| even speed | wheels, clouds, belts, fading. Never for a thing that starts or stops | `linear` |

5. **Decide the weight.**
   - Falling speeds up. A real fall takes 0.45 s from 1 m, 0.64 s from 2 m, 0.9 s from 4 m.
   - Stone: no bounce, shape stays, the ground answers (dust, a cup rattles). Rubber: flattens by 25 to 35 percent for 60 to 90 ms, hops back to a quarter of the height, then to a twentieth, then lies.
   - Steam, cloth, paper: slow start, never a hard stop.
   - Flattened things get wider by as much as they get lower.
6. **Lean back before a big move**: 5 to 10 percent of the way in the other direction, 150 to 250 ms. Not for small buttons, there it feels late.
7. **Let parts follow.** The heavy part stops first. Hair, cord, lamp, coat arrive 80 to 150 ms later, go past the end once or twice, and come to rest.
8. **Start things one after another**: 40 to 80 ms apart, in the order they should be read, all of them inside 400 ms. Start the next one while the last one still moves, or it feels like a queue.
9. **Rest.** After each big move nothing moves for at least 400 ms, in a film 1 to 2 seconds. The eye understands in the rest, not in the motion.
10. **Write it down as a table of times** before you build it:

```
A letter falls into a letterbox (2.6 s)
0     to 200   hand holds the letter, nothing moves
200   to 380   hand lifts 2 cm (lean back)
380   to 620   letter slides into the slot, speeding up; hand follows 90 ms later
620   to 700   flap slams shut, letter is gone
700   to 1100  flap swings twice more, smaller each time
1100  to 2600  the box stands in the rain. Nothing else.
```

### Words to copy when a video model makes the motion

Say what is heavy, what stops first and what is still moving after that. Leave out words like "smooth" and "dynamic": they say nothing.

- `A cast-iron pan is set down on a wooden table. It comes down fast and slows only in the last finger's width. The table knocks once, three crumbs hop and lie still. Then nothing moves for two seconds.`
- `A heavy theatre curtain is pulled aside in one go. The hand stops first. The cloth is still coming, swings past the hand, falls back and hangs. Dust turns slowly in the gap of light.`
- `A woman lifts a full bucket out of a well. Her knees bend before the bucket moves, her free arm goes out for balance. She stops, and a beat later the water slaps over the rim.`
- `A tired delivery rider puts down the last box of the day. The box is light, he lifts it too fast and nearly laughs. Fixed camera, one take, he sits down on it at the end.`

### Show it

`python3 scripts/side_by_side.py demo OUT` makes three GIFs with the flat way on the left and the good way on the right: a falling ball, a page that opens, a cart with a lamp on a soft rod. The small ticks show the spacing. `curves.png` shows the five curves as dots.
`python3 scripts/side_by_side.py curve OUT 0.2,0.8,0.2,1 300` draws your own curve next to even speed.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Slides like cardboard | even speed | curve `arrive` or `travel` |
| Floats, has no weight | falling slows down before the ground | speed up all the way, stop hard, then flatten or answer |
| Feels slow although it is short | slow start on something that answers a tap | start fast: `arrive`, under 200 ms |
| Feels nervous | many things at once, or no rest | one hero, 400 ms of nothing after it |
| Feels like a toy | everything pops too far | `pop` only for things smaller than a thumb |
| Looks like one stiff block | all parts start and stop together | let light parts follow 80 to 150 ms later |
| Trembles at the end | a spring that never quite stops | fade the swing to exactly zero |
| People feel sick | big zooms, spins, long slides | shorter way, fade instead, and offer less motion |

## Look

Make a sheet of 12 pictures over the move only, not over the rest, and look at it. Questions:
1. Cover the first and last picture: can you still tell what it weighs?
2. Is there one picture where it is flattened, bent or leaning? A move with none is stiff.
3. Do the gaps between pictures change? Equal gaps are the flat way.
4. Do you see at least three equal pictures at the end? That is the rest.

Score: 2 for a clear hero, 2 for spacing, 2 for weight, 2 for parts that follow, 2 for rest. A 10 is a move somebody would describe with a word for a body: tired, proud, heavy, startled. Mend the lowest part first, change one thing, make the sheet again.

## Works well with

`titles-and-text-motion`, `logo-motion-and-loops`, `motion-for-apps-and-sites`, `video-shot-prompts`, `picture-to-video`, `explainer-video-by-code`, `sound-effects-and-mix` (a hit is felt when its sound comes in the same picture), `shot-timeline` for 3D scenes.

Always: no more than 3 flashes in one second, no sexual pictures, nothing that makes a real person seem to do something they did not do.

Tried here: the script with Python 3.13, Pillow 13, numpy 2.5; its GIFs were looked at as sheets of pictures and mended.
Not tried: the words for video models, because no video service was called.
