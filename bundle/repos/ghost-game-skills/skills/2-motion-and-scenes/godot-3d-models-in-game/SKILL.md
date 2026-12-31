---
name: godot-3d-models-in-game
description: "Brings a 3D model (.glb) into a Godot 4 game: right size, colours, collision, moves by name, soft change between moves. Use when a model from Blender or the internet is giant, tiny, white, floats, slides over the floor or does not move, when a 2D game should have a 3D hero who really turns round, or when you want to check a model file before using it."
---

# 3D models in the game

At the end your `.glb` stands on the floor at the right size, runs without sliding, and goes softly from one move to the next. Or it lives inside a 2D game as a figure that can turn, roll and be seen from another side.

![A 3D figure in a painted 2D place: he runs, rolls while the camera goes round him, and turns past us](example.gif)

## Do it

1. **Check the file first**, before any work in the game:

   ```
   godot --headless -s scripts/demo.gd -- check /full/path/hero.glb
   ```
   It prints height, triangles, materials, bones, clips, and the speed at which the feet fit the ground. Then the faults in plain words: made in cm, origin not between the feet, surfaces without material, too many surfaces, bones without clips. Mend faults in Blender, not by scaling in Godot.
2. **What a good file has:** 1 unit = 1 m. A hero is 1.6 to 1.9 m, stands on y = 0, looks along +z. At most 8 surfaces, up to 20,000 triangles for a hero, 5,000 for a common foe, 500 to 2,000 for a prop. (Our starting budgets, not limits of Godot.) In Blender: scale applied (Ctrl+A), each action on an own NLA track, export glTF Binary with "Apply Modifiers".
3. **Put it into a 3D game:** drop the `.glb` into the project, then make a *New Inherited Scene* from it and add your own nodes there. A new export of the model then keeps your work. Words at the end of names in Blender do jobs on import:

   | Name ends with | Godot does |
   |---|---|
   | `-col` | adds exact collision (floors, walls) |
   | `-convcol` | adds a simple hull (boxes, stones) |
   | `-colonly` | collision only, nothing to see |
   | `-loop` on a clip | the clip goes round; in code its name is without `-loop` |
4. **Collision:** never use the model's own triangles for something that walks. A capsule, as tall as the model, radius about 0.22 of its height. `Model.as_character(node, facts)` makes it. Still things: `Model.as_static(node, true)` for floors and walls, `false` for props.
5. **Moves by name, with a soft change:** `player.play("run", 0.15)`. The second number is the blend in seconds: 0.1 to 0.2 between standing and running, 0.05 into a blow, 0 when hit. Longer than 0.25 feels like mud. Speed = the `ground_speed` that the check prints, nothing else, or the feet slide.
6. **Light, in this order:** one sun from the side or behind (30 to 60 degrees off the view, energy 1.0 to 1.5), shade in the opposite colour (warm sun, violet or blue shade, energy 0.4 to 0.7), then a rim light from behind. Metal looks black without something to mirror: add a sky, or set metal to 0 for a drawn look. More in `godot-3d-essentials`.
7. **A 3D figure in a 2D game:** copy `figure_2d.gd` and `model_check.gd` into the game.

   ```gdscript
   const Figure := preload("res://figure_2d.gd")

   func _ready() -> void:
       var hero := Figure.new()
       add_child(hero)
       print(hero.open("res://hero.glb", 150.0))      # 150 px tall. Also in an exported game: there it takes the scene that Godot imported      # 150 px tall; the node's position is between his feet
       hero.set_light(Color("fff0d6"), Color("ffb27a"), Color("8a86c4"))   # sun, rim, shade: pick them from your background
       hero.play(&"run")
       velocity.x = hero.ground_speed("run")
       hero.face(-1.0)                                # turns round in 0.14 s, past the camera
       hero.look_from(-48.0, 26.0, 0.75)              # the camera goes round him: for a dodge, a finisher, a win
   ```
   Before `open()` you may set: `side` (62 = we see the face, 90 = pure profile), `toon`, `line` (outline in m), `pixel` (4 = hard pixels). Give him a soft dark spot under the feet and take the light colours from the picture behind him: those two things make him belong there.
8. **Show his third dimension only for moments:** a dodge, a big blow, a door. All the time it makes jumping harder to judge.

Try it: `godot --headless -s scripts/demo.gd -- demo OUT` builds a figure, saves it as a real `gardener.glb`, loads it back, tests all and leaves a small project (arrow keys, Space = roll). With a screen, or `xvfb-run -a godot --rendering-driver opengl3 -s ...`: also `look.png` and `film/`.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Giant or invisible | cm instead of m | apply the scale in Blender, export again |
| Floats or sinks | origin not between the feet | set the origin, or the lowest point to 0 |
| White | no material, or a Blender node setup that glTF cannot carry | a plain Principled material, or bake it to a picture |
| Feet slide | speed guessed | `ground_speed` |
| Snaps from pose to pose | no blend time | step 5 |
| Looks like a sticker on the 2D picture | other light, no spot on the floor | `set_light()`, spot under the feet |
| Dark seam around the figure in 2D | see-through edge mixed twice | blend mode *Premult Alpha* on the sprite (the script does it) |
| In a roll the head goes through the floor | the body turns around the hips | turn it around the middle of the ball: `_roll()` in `demo_model.gd` |
| The clip plays once and stops | `.glb` has no word for "goes round" | `-loop` in the name, or `loop_mode` in code |
| Tests see no mesh at all | Godot started without a project gives import meshes | start with `--path`, or use `load_glb()`, which turns them into real ones |

Loading at run time is for tests, for models that players bring, and for a quick look. For your own models the editor's import is better: smaller, faster to load. The exported game does not hold the raw `.glb`, so there use `load("res://hero.glb").instantiate()`.

## Look

1. The figure at real size on its real background. Squint: does he stand out, and does the light on him come from the same side as in the picture?
2. Eight frames of the run: one foot is flat on the floor, and between two frames it stays on the same stone.
3. The turn, frame by frame: we see his face in the middle, no flat paper.
4. For 3D games: from the front, the side and the back.

Score: 10 = he looks made for this place and nothing slides, snaps or floats. 7 = one of these is off when you look for it. 4 = you see it at once.

## Works well with

`blender-model-check` before the import: it shows and mends size, feet, holes and parts inside out.

`blender-python-models`, `blender-materials-and-light`, `blender-rig-and-moves`, `godot-3d-essentials`, `godot-animation`, `godot-2d-light-and-mood`, `phone-game-fit`, `film-look-improve`

Tried with Godot 4.7.2 (OpenGL, without a graphics card): write and read a `.glb` with bones and clips, faults of a wrong file, blending, the four name endings, what lies in the exported pack, the figure in 2D, smooth and pixel look.
Tried with Godot 4.8: the figure, the dragon and the chest straight from `blender-rig-and-moves` and `blender-python-models`, with their pictures in the file: right size, moves by name (`walk-loop` is
`walk` by code too), and the walk fits 1.17 m/s in both programs. How they look as 2D figures:

![Three poses of a ranger, his attack, a dragon and a chest, all straight from Blender](from-blender.png)

Not tried: figures from other people's Blender files, a real phone, how many figures at once a phone can carry.
