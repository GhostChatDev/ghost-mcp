---
name: sprite-sheet-packer
description: "Packs loose animation frames into one sprite sheet with a JSON, takes a sheet apart again, and makes GIFs that run at the game's speed. Use when somebody has many PNG frames, a sheet that must be cut up, a character that jumps around when the frames play, or asks for a GIF of an animation, a texture atlas, or times per frame."
---

# Sprite sheet packer

At the end you have one PNG, one JSON that says where each frame lies, where the feet are and how long it stands, and a GIF of every clip that runs
exactly as long as in the game. ![A packed sheet; the light boxes show the frames](example.png)

## Do it

1. **Name the frames** `<clip>_<number>.png`: `idle_00.png`, `walk_00.png`, `walk_01.png`. All on pictures of **one size**, with the figure
   standing on the same spot. Do not trim by hand: the script trims and remembers.
2. **Write the times** in `clips.json` beside them. 60 ticks = 1 second. Without the file every picture stands 6 ticks and every clip loops.
   ```json
   {"feet": [30, 50],
    "clips": {"idle": {"ticks": [18, 10, 18, 10]},
              "spit": {"ticks": [14, 3, 6, 10], "loop": false, "hit": [1]}}}
   ```
   `feet` is the spot on the ground between the feet, counted from the top left corner of the whole picture; y is the first row under the figure. Leave it
   out and the script takes it from the first `idle` picture. `hit` lists the pictures that strike, counted from 0.
   Times that work: idle 10 to 22, walk 6 to 8, run 4 to 5, one blow picture 2 to 3, coming back 6 to 10. Wind-up, all its pictures together: 4 for a light
   blow, 7 middle, 14 heavy, 18 and more for foes (`attack-animation`).
3. **Pack, look, use.** Needs Python 3.10, numpy, Pillow. Commands run in this skill's folder; give your own files with their whole path.
   ```
   python3 scripts/sheet.py demo OUT                        # a whole example first: 16 frames of a jelly with a leaf
   python3 scripts/sheet.py pack frames OUT/hero.png        # hero.png + hero.json; --atlas adds a file in the Phaser and PixiJS shape
   python3 scripts/sheet.py gif  OUT/hero.json OUT          # idle.gif, walk.gif ...
   python3 scripts/sheet.py cut  OUT/hero.json apart        # whole frames again + clips.json; packs to the same sheet
   python3 scripts/sheet.py cut  old.png apart --cell 52x60 --rows idle:4,walk:8      # a plain grid from elsewhere
   ```
4. **The JSON** has one line per frame:
   ```json
   {"image": "hero.png", "size": [72, 56], "feet": [30, 50],
    "frames": [{"x": 83, "y": 78, "w": 26, "h": 29, "px": 13, "py": 29, "ms": 83.333, "ticks": 5, "name": "hop_00"}],
    "clips": {"hop": {"frames": [0, 1, 2], "loop": true}}}
   ```
   Draw the piece `x, y, w, h` so that the point `px, py` in it lies on the figure's place in the world. In the air `py` is greater than `h`:
   the feet are below the picture, that is right.
5. **Into Godot 4:** `godot-sprites-from-sheet` reads this JSON as it is. Mirror around the feet, not around the picture's middle.
6. **How big?** At most 2048 x 2048 (`--max`), else split by clips. 2 px between frames; 4 for painted art with a soft filter (`--pad 4`).
   A picture used twice is stored once.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| The figure jumps while it plays | each frame trimmed by hand, the offset lost | whole pictures of one size, let the script trim |
| Jumps only when it turns round | mirrored around the picture's middle | mirror around `px` |
| A blow feels soft | every picture stands equally long | wind-up long, blow 2 to 3 ticks, then a hold |
| The GIF is slow, the game is fine | a GIF counts in 1/100 s, and browsers slow down anything under 2/100 | `gif` carries the rest along; a one-tick picture stands 20 ms |
| A thin line at the edge of a frame | the neighbour bleeds in | more `--pad`; Nearest filter for pixel art |
| A huge sheet for one spit | an effect flies far inside the figure's frame | pack effects as clips of their own |
| "does not fit" | over 2048 px | one sheet for every two or three clips |

## Look

Open `sheet_big.png` from the demo to see how the pieces lie, then the GIFs: the dark floor under the figure shows at once whether the feet leave it.
Points out of 10: feet stay on the floor where they should (3), times feel like the move (3), nothing cut off or bled (2), sheet not half empty (1),
clips named so that a stranger finds them (1). 10 = nobody can tell from the game that a sheet is behind it. Mend the weakest, look again.

The demo proves: 16 frames in and out without one changed pixel, no two pieces touch, packing again gives the same JSON, the GIFs last as long as the
ticks say (within 10 ms). There 71 % smaller than the same frames in a plain grid.

## Works well with

`pixel-art-by-code` and `blender-to-pixel-sprites` make frames, `sprite-check-and-mend` before packing, `godot-sprites-from-sheet` after it,
`attack-animation` and `run-jump-land-animation` for the times, `phaser-core` and `pixijs-rendering` for the browser.

Tried with Python 3.13, numpy 2.5, Pillow 13; the demo's JSON opened in Godot 4.7.2 without a complaint.
Not tried: the `--atlas` file inside a running Phaser or PixiJS game, sheets with more than 100 frames.
