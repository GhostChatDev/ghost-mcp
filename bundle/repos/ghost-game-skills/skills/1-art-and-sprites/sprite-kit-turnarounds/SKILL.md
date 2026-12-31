---
name: sprite-kit-turnarounds
description: "Turns four flat drawings of a thing (front, side, back, top) into a sprite that spins to any angle in a 2D game, with our Ghost Budget Sprite Kit. Use when somebody wants a car, boat, tower or chest that turns, a fake 3D look without 3D, sprite stacking, asks for the sprite kit, or when four views do not fit together."
---

# Turning sprites with our sprite kit

At the end you have one strip of thin slices with a JSON, and a thing in your Godot game that turns to any angle from that one small picture.
![A tug drawn as four views, turning](example.gif)

## Do it

1. **Get the kit** (ours, MIT, https://github.com/GhostChatDev/ghost-budget-sprite-kit). It is not copied in here. Python 3.12 or newer, numpy, Pillow; ask before you install.
   Run this in the folder that holds your game, so that `kit` lies beside it. `SKILL_FOLDER` is where this skill lies.
   ```
   git clone https://github.com/GhostChatDev/ghost-budget-sprite-kit kit
   python3 SKILL_FOLDER/scripts/turnaround.py demo OUT --kit kit   # full paths for SKILL_FOLDER and OUT: step 4 changes the folder
#     # a harbour tug: four views -> strip -> turn.gif and sides.png
   ```
2. **Does it fit?** Think of a cake: every floor stands on the one below. Cars, boats, houses, towers, tanks, crates, trees are good. The kit
   takes the width at each height from the front view for the *whole* length. So a narrow boiler beside a wide cab at the same height comes out as wide
   as the cab. We drew a steam engine first, and that is what happened. For such things build voxels and use `build.py --vox model.vox`:
   nothing is guessed there.
3. **Choose the size:** 12 to 24 cells wide, 12 to 32 long, 12 to 24 high. Every part at least 2 cells thick, since single ones blink while it turns.
4. **Make the empty sheet** and draw into its boxes. `my_guide.png` shows the boxes; do not export it.
   ```
   cd kit && python3 sheet_template.py --width 14 --length 30 --height 20 --scale 8 --out my.png
   ```
   Order from left to right, on flat magenta `#ff00ff`:

   | View | Size | Looks |
   |---|---|---|
   | top | width x length | nose **down** |
   | side | length x height | nose **right** (left: add `--side-faces left`) |
   | front | width x height | as it comes towards you |
   | back | width x height | as it drives away: what was right in front is now left |
5. **Rules so that the views agree:**
   - All standing views on one ground line, all the same height; top as wide as front, as long as side.
   - A thing on one side only (a crate) is on the other side in the back view, and in the right place in the top view.
   - Each view in its own light: top 1.12, side 1.0, front 0.9, back 0.82 times the colour. It looks more solid, and the kit does not take
     two parts at different heights for one: with the same red in front and back it refused our sheet.
   - No pure black `#000000` (it counts as a hole): take `#050505` or lighter. No magenta inside the figure.
   - A roof no wider than the walls. What it hides from above gets the roof's colour: with 1 cell of overhang we got a red ring on the deck.
   - Something round above something wide comes out square. Draw it square, or give it the top of the figure alone.
6. **Check, then build.** `--height` limits the longest side of all four views, so give the greater one of length and height.
   ```
   python3 check_views.py my.png                              # "views agree", or a sentence that names the view and what to change
   python3 SKILL_FOLDER/scripts/turnaround.py ghosts my.png --size 14,30,20      # width,length,height: parts that would be built twice
   python3 build.py --sheet my.png --height 30 --out ../game/art/tug_strip.png
   ```
   Read three lines of the answer: `thin` (want 0), `blink` (says from which zoom on nothing vanishes),
   `result PASS`. The kit does not notice every top view that is upside down: look whether the bow is down.
7. **Moving parts:** one sheet for each picture, `--sheet w1.png --sheet w2.png --clip walk=0-1 --fps 6`. The strip gets one row per picture.
8. **The JSON** beside the strip is the contract: `count` slices of `slice_w` x `slice_h`, ground slice left; `squash` 0.75 (how much the ground is pressed flat),
   `spacing` 1 (pixels up per slice), `min_scale` (smallest zoom), with moves also `frames`, `fps`, `clips`.
9. **Into Godot 4.4 or newer:** copy `sprite_stack.gd` from the kit into the project, the strip and its JSON into `art/`.
   ```gdscript
   extends Node2D
   const TURN: float = 1.8      # radians a second
   const SPEED: float = 60.0    # px a second
   var stack: Node2D

   func _ready() -> void:
   	stack = preload("res://sprite_stack.gd").new()
   	stack.strip_path = "res://art/tug_strip.png"
   	stack.meta_path = "res://art/tug_strip.json"
   	stack.pixel_scale = 3        # a whole number, at least min_scale
   	stack.spin = false
   	stack.turn = 0.0
   	stack.handle_input = false
   	add_child(stack)

   func _process(delta: float) -> void:
   	stack.turn += Input.get_axis("ui_left", "ui_right") * TURN * delta
   	stack.queue_redraw()
   	var nose := Vector2.from_angle(stack.turn + PI / 2.0)      # turn 0 = the nose points down
   	position += Vector2(nose.x, nose.y * stack.squash) * SPEED * Input.get_action_strength("ui_up") * delta
   ```
   The node's place is the middle of the thing on the ground: sort by its y. Godot 4.7 exports the `.json` by itself, no filter
   is needed (tried). Hits: a flat box on the ground with the size of a slice, turned by `stack.turn`.
10. **An engine that cannot stack slices?** `python3 SKILL_FOLDER/scripts/turnaround.py turn OUT/tug_strip.json OUT` also writes 8 single pictures `turn_00.png` to `turn_07.png`; pack them with
    `sprite-sheet-packer`. In Godot keep the strip: it turns smoothly and is smaller.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| A part is far too wide | a wider one stands beside it at the same height | move it higher or lower, or use `.vox` |
| Four chimneys instead of two | two apart in the side view and in the front view | `ghosts` names the height; put one higher |
| A strip of wrong colour on a wall | something before it hides the wall in that view | keep things on deck 2 cells high |
| Small and coarse | `--height` was the height of a long thing | give the length |
| Parts blink while it turns | 1 cell thick | 2 cells, or draw at `min_scale` |
| Gaps between slices | zoom is no whole number, or `spacing` over 1 | whole zoom, `spacing` 1 |
| The nose goes sideways | forward taken as `turn` | `turn + PI / 2` |

## Look

`turnaround.py turn` makes `sides.png` with 8 angles and `turn.gif`. Cover the sheet with your hand: do you know what it is from every side? Is the crate always on the same
side of the ship? Then a picture in the game, on the game's ground. Points out of 10: known from all 8 sides (4), nothing built that was not drawn (2), clean colours
on every wall (2), no blinking (2). 10 = people ask how you got 3D into it. Mend the weakest, look again. The demo tug: 8 of 3100 cells
too many, `thin 0`, `blink 0`; the windows get stripes at slanted angles, that is the technique.

## Works well with

`pixel-art-by-code` for the ramps, `blender-to-pixel-sprites` for bodies with arms and legs that must move well, `sprite-sheet-packer`, `godot-2d-movement`,
`one-look-style-guide`. For real rooms and landscapes: `real-places-with-supersplat`.

Tried on 26 December 2026 with the kit at commit 6ad69f3, Python 3.13, Godot 4.7.2: its 142 tests pass, the tug built, turned and drawn in a small Godot project
at 6 angles and driven by code to the left and forward. Not tried: `.vox` files from an editor, driving by hand on a phone, exported builds.
