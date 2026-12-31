---
name: godot-sprites-from-sheet
description: "Turns a sprite sheet picture plus its JSON into a moving hero in Godot 4, with the feet fixed and hits on the right frame. Use when you have a sprite sheet and want it to run, strike and turn in the game, when the character jumps or slides while the frames play, looks blurry, has lines at the edge, mirrors around the wrong point, or when the blow must count on one exact picture."
---

# Godot sprites from a sheet

At the end your hero stands, runs and strikes in Godot from one picture and one JSON file. His feet stay on the ground in every frame, on both sides, and the game knows the frame in which the blow lands.

![Run, strike, turn round: one sheet of 20 frames](example.gif)

## Do it

1. **Have the sheet as `NAME.png` + `NAME.json`** in this form (`sprite-sheet-packer` writes it):

   ```json
   {"image": "hero.png",
    "frames": [{"x": 2, "y": 2, "w": 47, "h": 46, "px": 15, "py": 45, "ms": 133}],
    "clips": {"idle": {"frames": [0], "loop": true}, "slash": {"frames": [4, 5, 6], "loop": false, "hit": [1]}}}
   ```
   `px, py` = the point between the feet, in pixels from the frame's own corner. `ms` = how long the frame stands. `hit` (may be missing) = which places in the clip strike, counted from 0. Frames may be cut tight and have different sizes.
2. **Copy `scripts/sheet_sprite.gd` into the game** and use it like any AnimatedSprite2D:

   ```gdscript
   const SheetSprite := preload("res://sheet_sprite.gd")

   func _ready() -> void:
       var hero := SheetSprite.new()
       for fault: String in hero.open("res://art/hero.json"):
           push_error(fault)                      # says in words what is wrong with the sheet
       add_child(hero)                            # hero.position is the feet
       hero.play(&"run")
       hero.face(-1.0)                            # look left
       hero.hit_started.connect(func(_clip: StringName) -> void: $Blade.set_deferred("monitoring", true))
       hero.hit_ended.connect(func(_clip: StringName) -> void: $Blade.set_deferred("monitoring", false))
   ```
   `$Blade` is your Area2D. `hit_ended` also comes when the clip is cut off by another one, so the blade never stays on.
3. **Set the picture up for its kind of art:**

   | Setting | Pixel art | Painted art |
   |---|---|---|
   | Project > Rendering > Textures > Default Texture Filter | Nearest | Linear |
   | Import dock > Compress > Mode | Lossless | Lossless |
   | Import dock > Mipmaps | off | off; on if shown under half its size, then filter Linear Mipmap |
   | Import dock > Fix Alpha Border | on | on (else dark edges) |
   | Empty pixels between frames in the sheet | 1 to 2 | 2 to 4 |
   | Project > Rendering > 2D > Snap 2D Transforms to Pixel | on | off |
   | Project > Window > Stretch | mode `viewport`, scale mode `integer` | mode `canvas_items` |
   | Size in the game | whole numbers only: 1, 2, 3 times | drawn 1.5 to 2 times larger than shown |
4. **Take the run speed from the feet, never by guess.** Speed in px a second = way of one foot on the ground (px) / time it is on the ground (s). In the example 23 px / 0.24 s = 96. If the game must be faster, set `speed_scale` = new speed / 96.
5. **Start with these times** (ms per frame): idle 130 to 200, run 60 to 85 with 8 frames, wind-up 65 for a quick blow and 130 to 230 for a stronger one, strike picture 33, landing of the blow 115, recovery 80 to 100. Hold the wind-up and the landing, rush what lies between.
6. **Stop the picture at the hit:** `speed_scale = 0.0` for 0.08 s, then back to 1. `scripts/stage.gd` shows it.
7. **Want to see the frames in the editor?** `godot --headless --path GAME -s /full/path/demo.gd -- bake res://art/hero.json` writes `hero.tres` beside it, for an AnimatedSprite2D with *Centered* off and the offset it prints.

How the feet stay fixed: every frame becomes an AtlasTexture with a `margin`, so all frames get the same canvas, and the canvas is as wide to the left of the feet as to the right. That is why `flip_h` turns round at the feet and needs no other sum.

Try it: `godot --headless -s scripts/demo.gd -- demo OUT` tests everything and writes a small project (`OUT`) to open and play: arrow keys and Space. With a screen, or with `xvfb-run -a godot --rendering-driver opengl3 -s ...`, it also makes `look.png` and `film/`.
Your own sheet: `godot --headless --path GAME -s /full/path/demo.gd -- check res://art/hero.json`.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| He trembles or hops while standing | the feet are at another height in each frame | right `py` in every frame; `sprite-check-and-mend` |
| He skates | speed and feet do not fit | step 4 |
| Turning round, he jumps to the side | mirrored around the middle of the picture, not the feet | use `face()`, never move the node to repair it |
| Blurry pixels | filter Linear | Nearest in the project, for this node `texture_filter` |
| Some pixels larger than others | shown at 2.5 times | whole numbers, stretch `integer` |
| Thin lines of another frame at the edge | painted art reads its neighbour | 2 to 4 px empty between frames; the script also sets `filter_clip` |
| The blow counts before or after the picture | the hitbox runs on an own timer | `hit` in the JSON and the two signals |
| The run looks like a slide show | 4 frames held 130 ms | 8 frames at 75 ms, or feet farther apart |
| Works in the editor, white or missing in the exported game | file names with other capital letters | small letters only; the `.json` itself is exported, no filter needed |

## Look

1. Eight run frames beside each other: draw a line under the feet. One foot stands on it in every frame that is not in the air.
2. The strike in single frames: the picture with `hit` is the one in which the blade reaches the foe.
3. Left and right laid over one another: the feet are at the same x.
4. The whole game picture once at real size: is the hero the first thing you see?

Score: 10 = the four pictures are right and a person who only watches says nothing about the movement. 7 = right, but the run or idle is stiff. 4 = he slides or trembles. Mend the lowest first and film again (`film-look-improve`).

## Works well with

`sprite-sheet-packer`, `sprite-check-and-mend`, `pixel-art-by-code`, `blender-to-pixel-sprites`, `attack-animation`, `run-jump-land-animation`, `godot-animation`, `godot-2d-movement`, `film-look-improve`

Tried with Godot 4.7.2 on Linux: reading, times, hit frames, mirror (pixel by pixel), baking to `.tres`, a sheet from `sprite-sheet-packer`, and that `.json` lies in the exported pack.
Not tried: a real phone, sheets over 2048 px, the painted-art column with a real painted sheet, versions before 4.7.
