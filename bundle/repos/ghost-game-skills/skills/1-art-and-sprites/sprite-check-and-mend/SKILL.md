---
name: sprite-check-and-mend
description: "Finds and mends faults in pixel sprites: a character that shivers or changes size, feet that hop, pink or white edges, blurry borders, loose pixels, wrong colours, empty or double frames. Use when a sprite sheet looks wrong and nobody knows why, after an AI drew the frames, after cutting out a background, or before sprites go into the game. Marks every bad pixel in a picture."
---

# Sprite check and mend

At the end you know for every frame what is wrong, in numbers and in a marked picture, and you have a mended copy. The old files stay as they are.
![Ten of eleven frames with a planted fault, each found](example.png)

## Do it

1. **Get single frames** `<clip>_<number>.png` of one size. From a sheet: `cut` of `sprite-sheet-packer`.
2. **Check.** Needs Python 3.10, numpy, Pillow. Commands run in this skill's folder; give your own files with their whole path.
   ```
   python3 scripts/sprite_check.py demo  OUT                               # first see that it works: plants 12 faults and finds them
   python3 scripts/sprite_check.py check frames OUT --free jump,slash      # marked.png, report.json; exit 1 when something is found
   python3 scripts/sprite_check.py mend  frames OUT --free jump,slash      # mended frames in OUT/mended, picture mended.png
   ```
   `--free` names the clips that leave the ground, strike, crouch or burst: there feet, size, side and loose bits are not judged. Forget it and every jump
   is reported as "feet too high".
   `--palette hero.hex` (one `#rrggbb` per line): every other colour is a fault. Without it only near doubles of a colour are found.
   `--key magenta`, `green`, `white`, `none` or `#rrggbb`: the ground the figure was cut from. A style with a white line round the figures needs
   `--key none`.
3. **Read the list from the top**, and look at `marked.png` before you mend. A machine cannot know that three loose pixels are a firefly.
4. **Mend**, then look at `mended.png`. What gets a yellow frame there was resized: its outline has gaps, draw it again.
5. **Ask where a fault comes from** and mend it there: soft edges come from shrinking with a soft filter, halos from cutting out, wobbling size from
   frames that were drawn one by one.
6. Pack the mended frames; `mend` brings `clips.json` along. If a double frame was taken out, take its entry out of `ticks` there, give the picture before it the time of both, and correct the numbers in `hit`.

| Fault | How it is found | What mending does |
|---|---|---|
| feet | the lowest row differs from the clip's usual one, by 1 px or more | moves the whole frame |
| side | the middle of the upper half is over 5 % of the height (at least 2 px) away from the clip's usual place | moves the whole frame |
| size | height and the root of the area both over 6 % off, the same way. A crouch changes only one | resizes by whole pixels: a stopgap |
| soft edge | pixels that are half see-through | from half on solid, else gone |
| halo | outline colours that are a palette colour mixed with the old ground (at least 18 %) | gives the palette colour back |
| colour | not in the palette, or used at most 3 times and nearly like another | takes the nearest one |
| stray | loose bits of up to 3 px | takes them away |
| hole | one see-through pixel with four neighbours | fills it from above |
| empty, double | nothing in it; the same as the frame before | leaves it out |
| cut off | the figure touches the border of its picture | cannot be mended: draw on a bigger picture |

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| "He shivers when he stands" | feet or side 1 px off in one frame | `mend` |
| "He breathes too hard" | size differs from frame to frame | draw all frames in one go, or from one body |
| A pink glow on dark ground | halo of the magenta key | `mend`; cut out exact colours only next time |
| Blurry in the game, sharp in the file | the game's filter, not the sprite | Nearest filter, whole-number zoom |
| All frames "wrong" in one clip | it jumps or strikes | `--free` with its name |
| A shine or a firefly is gone | it was a loose bit of 1 to 3 px | `--free` for that clip, or let it touch the body |
| Nothing found, still ugly | shape, light or timing | no script sees that: `pixel-art-by-code`, `film-look-improve` |

## Look

Three pictures: `marked.png` (every ring must sit on something you see as wrong), `mended.png`, and `walk_before.gif` beside `walk_after.gif` for your own
clips (make them with `gif` of `sprite-sheet-packer`). Look on dark, light and green ground. Points out of 10: nothing jumps (3), clean edge on all three grounds (3),
only palette colours (2), figure still the same person (2). 10 = no finding left, no yellow frame, and nothing lost that belonged there.
Mend the worst one, look again.

What the demo proves: a good sheet of 10 frames gives 0 findings and 0 changed pixels. 12 planted faults, one at a time: each found in its own
frame and nothing else reported. After mending the frame is pixel for pixel the good one again, except for size (62 and 223 px differ).
It also found real faults in the hero of `pixel-art-by-code`: a hat cut off in one idle picture and four holes. They are mended there.

## Works well with

`pixel-art-by-code`, `blender-to-pixel-sprites`, `sprite-sheet-packer`, `one-look-style-guide` for the palette file, `godot-sprites-from-sheet`,
`create-game-assets` (its `asset_report.py` tests size, alpha and number of colours of single pictures).

Tried with Python 3.13, numpy 2.5, Pillow 13, on three sets of 10 to 16 frames of our own, 50 to 72 px wide.
Not tried: frames made by an AI picture tool, painted art with thousands of colours (it is not made for that), frames over 200 px.
