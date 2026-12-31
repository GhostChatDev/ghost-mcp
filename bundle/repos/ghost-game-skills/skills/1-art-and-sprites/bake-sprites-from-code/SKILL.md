---
name: bake-sprites-from-code
description: "Turns a figure or effect that code draws (a Godot scene 2D or 3D, a shader, a Python painter) into finished sprite frames with soft painted edges, checks them, plays them in Godot and in a browser, and puts effects on the surface under them. Use when somebody says bake sprites, sprite sheet from code, turn my 3D or painted figure into sprites, frames jump, dark edge round my sprite, halo, feet slide, effect floats in the air, or ripples in the wrong place."
---

# Bake sprites from code

At the end every move of your figure is a row of frames on one canvas with one foot point, a sheet with a JSON, a player, and water rings that lie on the water.

![A lamp keeper painted by code walks, throws water from his ladle, and walks back](example.gif)

For **painted** figures with soft edges. Hard pixel art: `pixel-art-by-code`, `sprite-check-and-mend`, `blender-to-pixel-sprites`.

## A painted figure from `painted-figures-by-code`

Its recipe file is enough. In this skill's folder, one command each:

```
python3 scripts/bake_painted.py OUT ../painted-figures-by-code/scripts/recipes/baker.txt   # idle, walk, blow
python3 scripts/check_bake.py OUT/frames                                                   # must say PASS
python3 ../sprite-sheet-packer/scripts/sheet.py pack OUT/frames OUT/hero.png --pad 4
python3 scripts/make_player.py OUT/hero.json OUT/play.html                                 # opens from disk
python3 scripts/scene.py OUT/frames --move blow                                            # by water: scene.gif, scene.png
python3 scripts/scene.py OUT/frames --move blow --ground stone                             # on dry stone
```

Then look at `OUT/sheet_check.png`. Your own recipe goes where `baker.txt` is; `--height` is the height on screen. About half a
minute, heights 60 to 300. One view (45 degrees) and one paint for all moves. The blow comes from the recipe's poses `windup`, `hit`
and `settle`: three wind-up frames that deepen (7, 8, 8), two flash frames (2, 2), the landing (3, the `hit` frame), a held settle
(9) and back (6, 6). Without them the recipe's first pose is played as a move. Each frame has the points `near far tool_hand
free_hand tip` (tip = the blade, the ladle, the lamp): start effects at `tip`. If a tool covers the face, change its `aim` in the
recipe (table in `painted-figures-by-code`).

## Do it

1. **Choose the height on screen** (the example: 150 px). Everything is painted 3 times larger and made smaller once. One camera, one
   scale, one light and one line width for all moves. Nothing is scaled per move.
2. **Run the example first**, in this skill's folder. Python 3.10, numpy, Pillow; for the Godot part Godot 4 and `xvfb-run`.
   ```
   python3 scripts/bake.py OUT                          # keeper.py -> OUT/frames, OUT/sheet_check.png
   python3 scripts/check_bake.py OUT/frames             # must say PASS
   python3 ../sprite-sheet-packer/scripts/sheet.py pack OUT/frames OUT/hero.png --pad 4
   python3 scripts/make_player.py OUT/hero.json OUT/play.html      # opens from disk
   godot --path scripts -s player_demo.gd -- /whole/path/OUT/hero.json   # arrows and space
   python3 scripts/example_scene.py OUT                 # example.gif and example.png again
   ```
   A 3D or 2D Godot scene instead of Python:
   ```
   xvfb-run -a godot --rendering-driver opengl3 --path scripts -s bake.gd -- figure_baker.tscn /whole/path/OUT height=170
   ```
3. **Give your figure its small interface.** Python: `CLIPS`, `start()`, `step(state, pose, move)`, `paint(canvas, pose, state)`
   returning named points (`scripts/keeper.py`). Godot: `bake_height()`, `bake_clips()`, `bake_apply(pose, move)`, `bake_points()`
   (`scripts/figure_baker.gd`). A pose is a row of numbers; a new pose is an old one with a few changed.
4. **Set frames and held times** (60 ticks = 1 s). Idle 6 frames of 9. Walk 8 of 6. A blow: 2 or 3 wind-up poses that deepen slowly
   (7, 8, 8), flash frames (2, 2), landing (3), a held settle (9), back (6). Hold the wind-up and the landing, rush the middle. Write
   which frames strike in `hit`; never work it out from a share of the frames.
5. **Simulate what hangs, do not pose it.** Scarf, hair, coat hem and lantern are points in world space, moved every tick. The baker
   holds 40 ticks before each clip, runs a loop twice before it records, and moves the figure by `travel` while it walks.
6. **Feet:** on the ground a foot moves back evenly by one stride per cycle. List the feet that are down in `planted` and give points
   with their names, so the check can measure the slide. In the game advance a walk by **distance**, not by time.
7. **Check, then look** (below). Mend the worst thing, bake again. Four rounds is normal.
8. **Effects are not baked.** Draw water, sparks, dust, shadow in the game from a named point, and ask `sits()` where:
   [references/where-it-sits.md](references/where-it-sits.md).

Canvas, edges, light and data: [references/method.md](references/method.md).

## The checks

`check_bake.py OUT/frames` exits 1 and names the fault. `python3 scripts/test_check_bake.py` breaks a good bake one way at a time and
proves that each check fails.

| Name | What it measures |
|---|---|
| canvas | every frame the same size, none missing |
| edge | nothing on the border (nothing cut off) |
| foot | standing frames have their lowest pixel on the foot line |
| halo | half-clear edge pixels are not darker, lighter or near black beside the solid ones |
| bleed | the empty pixels beside the figure carry its colour |
| size | every move as large as idle; no frame grows or loses a part |
| jump | the middle of the figure does not leap sideways between frames |
| colour | no frame in other colours than the rest |
| solid | the body is solid, not see-through |
| cut | no dead straight hard edge |
| hole | no frame has a hole that its neighbours do not have |
| step | in a loop no frame is unlike both its neighbours |
| loop | last to first is a step like the others |
| slide | a planted foot goes back as fast as the figure goes forward; a clip that travels must list its feet |

A Godot bake says `dark_line` in `clips.json`: its outline is black, so a black rim and the colour bleed are not looked for there.
**Not checked:** a hole or missing part that is the same in every frame, a wrong pose of the right size in a move that does not loop,
and whether it looks good. `python3 scripts/test_heights.py` bakes both painted recipes at 60, 100, 150, 170 and 300 (four minutes).

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| The figure jumps or shrinks between moves | each frame cropped or scaled alone | one camera, one canvas, feet as a fixed pixel |
| Jumps and runs lose their air | every frame snapped to its lowest pixel | keep the rendered foot point |
| Dark rim round the sprite | straight RGBA resized, or premultiplied saved as straight | average premultiplied, then divide by alpha (`shrink`) |
| Dark seam only in the engine | filter reads the colour of empty pixels | bleed the colour outward (the bakers do; Godot: Fix Alpha Border) |
| Feet skate | walk played by time, or speed guessed | frame by distance: `cycle / frames` px per frame |
| Scarf stiff in frame 0, loop jerks | posed, no pre-roll | step every tick, warm up |
| A blow strikes on a wind-up frame | hit frames guessed in the game | `hit` from the JSON |
| Rings like glasses floating in the air | effect centred on the end of an arc | `sits()`: nothing until it touches |
| Line broken on a box or cylinder edge | a grown-mesh outline splits at hard corners | round the corners or smooth the normals |
| A raised arm hides the face | drawn in front of the head | draw it behind while it is high |

## Look

1. `sheet_check.png`: one row per move, foot line drawn, named points marked. Is every frame on the line, is every point where it says?
2. One frame 4 times larger on black, white and green. Then at real size.
3. The film frame by frame, above all the blow. Name the three weakest things, mend, bake, look again.
4. Is the face readable at real size? Can you tell coat from arm from leg? If not: other tone behind, larger head, line between.

## Works well with

`sprite-sheet-packer` (the sheet and JSON; this skill has no packer of its own), `godot-sprites-from-sheet`, `attack-animation`,
`cloth-hair-follow-through`, `hit-sparks-and-dust`, `six-elements`, `painted-places-and-sound`, `weight-in-every-move`.

Tried here: Python 3 with numpy 2.5 and Pillow 13; Godot 4.7.2, Compatibility renderer on a processor, 3D and a small 2D scene; the
HTML player in headless Chromium; both painted-figure recipes baked and passed `check_bake.py` at 60, 100, 150, 170 and 300 px;
`scene.py` on water and stone, looked at as still pictures.
Not tried: the scene GIFs watched moving, a graphics card, the Forward+ renderer, a phone, another browser, the players by hand with keys, figures with many
chains of hair or sewn cloth, a figure lit by scene lights.
