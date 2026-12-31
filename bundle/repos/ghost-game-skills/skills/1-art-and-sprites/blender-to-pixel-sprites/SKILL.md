---
name: blender-to-pixel-sprites
description: "Turn a 3D character into a pixel art sprite sheet: flat camera, 3 tones, one palette, dark outline, frames of a move and a JSON. Works with a .glb and its animations, or a body built by script. Use when someone says: make pixel sprites from my 3D model, a run cycle in pixel art, a sprite sheet from Blender, my small sprites look blurry or flicker, or I cannot draw every frame by hand."
---
# Pixel sprites from a 3D body

You get a sheet (`.png`) with crisp frames, a `.json` with feet, times and clips, a large picture to judge and a GIF with a floor that runs along. If the timing changes, you run it again and draw nothing.

![Eight frames of a run](example.png)

## Do it

Commands run in this skill's folder; give `OUT` and your files with their whole path.

1. **Run the example**: `python3.13 scripts/pixel_sprites.py demo OUT` (3 to 10 seconds): a fox runner, 8 frames, 57 to 59 px high, 20 colours. Blender as a Python module: see `blender-python-models`, step 1; installing asks the person first.
2. **With your own model** (its moves inside the `.glb`, looking along +Z):

```
python3.13 scripts/pixel_sprites.py make ranger.glb walk   OUT/ranger_walk.png   tall=60 colours=24 way=0.7
python3.13 scripts/pixel_sprites.py make ranger.glb attack OUT/ranger_attack.png tall=60 colours=24 at=0,6,10,13,15,17,23,31 mark=3,4,5
```

   `tall`: height of the body in pixels. `at`: exactly these frames of the move. `mark`: which pictures hit. `way`: metres of one walk cycle.
3. **Choose the size first.** Small hero 26 to 64 px, 3 tones, 16 to 24 colours. Over 100 px: 4 tones and up to 32 colours, or it looks like a small sprite blown up.
4. **Choose pictures by pose, not by even steps.** A loop: 8 even frames, 4 to 5 ticks each for a run (60 ticks are a second), 6 to 8 for a walk; the brisk walk of the example figure has 4 to 5. A blow: stand, wind-up twice, contact, middle, end, hold, way back. Two pictures of a start that show stand and blow, but not the wind-up, are the most common mistake.
5. **Into Godot**: `godot-sprites-from-sheet` reads this JSON as it is. The body moves `pixels_per_cycle` in one cycle: speed = `pixels_per_cycle * 60 / ticks of the clip`. For the fox that is 56.2 * 60 / 32 = 105 px in a second. Any other speed: play the clip faster or slower by the same factor.

### What happens on the way

1. A flat (orthographic) camera at the body's side, 16 to 24 degrees towards its front, 5 degrees above. One camera scale for the whole sheet.
2. Three hard tones, light from above and only a touch from the side: a sprite that is mirrored in the game still looks right.
3. One ray for each small pixel, 4 x 4 small ones for each finished one. No soft edge is ever made, so none must be cleaned.
4. **One palette for all frames**, chosen from all of them together, compared in a colour space that fits the eye (Oklab). A palette per frame flickers.
5. **One pixel, one vote**: the most common colour of the 16 wins. Rare colours (eye, buckle) count 2.2 times, or they vanish.
6. A second picture holds the distance. Where an arm stands clearly in front of the body, the body gets a pixel of its own shadow colour.
7. Lonely pixels take the colour round them. At last a line of 1 px round everything, in a very dark tone of the darkest colour, not black.

### The JSON

`size` of a frame, `frames` with `x y w h`, `px py` (the feet), `ms`, `ticks`; `clips` by name with `frames`, `loop`, `hit`; also `palette`, `pixels_per_metre`, `pixels_per_cycle`. It is the form of `sprite-sheet-packer`, so several sheets can be cut and packed into one.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Both legs become one | same colour, same light | the far arm and leg one step darker and cooler (`boot far` in `fox.py`) |
| The face is mud | too many small things | under 64 px: one dark eye of 2 x 3 px, a light muzzle, no gleam. We tried a gleam: the eye looked shut in every fourth picture |
| Two ears are one lump | they cover each other from the side | move one 4 to 5 cm forward. Build for the camera, not for the truth |
| A blade is thin or gone | under 1.5 px wide | make it thicker in 3D, 8 to 10 cm for a sword at 60 px |
| Colours flicker | another palette in each frame | one palette for the sheet |
| The feet tremble | frames cut to their own size without saying where the feet are | equal cells or `px py`, and draw at whole pixels |
| Looks like a small 3D render | soft shade, soft edge, no line | hard tones, votes, outline |
| It slides | the game's speed does not fit | `pixels_per_cycle`, step 5 |

## Look

`OUT/fox_big.png` (always the name of the sheet and `_big`) shows the frames 4 times larger, `OUT/run.gif` the move in its real time. Look at three things: hold a hand over the colours, is each pose clear as a black shape? Does a foot stay on its floor mark while it stands? Does something blink for one frame only (an eye, a buckle)? Then see it at the real size on the real background.

The script checks: colours within the number, no half see-through pixel, no frame cut at the edge, feet on the ground line, no two equal pictures in a row, no jump from last to first. Score out of 10. 5: clean and crisp. 7: every pose is clear in black. 10: people ask who drew it, and nothing blinks. Then a person may still touch up single pixels: faces win most from it.

## Works well with

`blender-rig-and-moves` (moves), `blender-python-models` (body), `sprite-sheet-packer`, `sprite-check-and-mend`, `pixel-art-by-code` (the same without 3D), `godot-sprites-from-sheet`, `hit-sparks-and-dust` (the streak of a blade), `run-jump-land-animation`, `one-look-style-guide`.

Tried with bpy 5.3.1 on Python 3.13: the fox, and walk and attack of the figure of `blender-rig-and-moves` at 60 px. The fox sheet was opened by the Godot 4.7.2 script of `godot-sprites-from-sheet` without a complaint.
Not tried: sprites over 72 px, eight directions, models with see-through parts, four tones (a line more in `TONES`).
