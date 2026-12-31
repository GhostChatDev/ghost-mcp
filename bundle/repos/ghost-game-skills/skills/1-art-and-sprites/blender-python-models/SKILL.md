---
name: blender-python-models
description: "Build a 3D game model (creature, prop, weapon) in Blender with a Python script and a list of parts, no hands. Gives a .glb with clean sizes, names, pivots and triangle budget, plus a picture from four sides. Use when someone says: make me a 3D model, a chest, a monster, a crate, a sword for my game, model this without opening Blender, or my model has the wrong size or turns round the wrong point."
---
# 3D models from a list of parts

You write a list of simple parts (tube, ball, box, plate). A script builds the model, writes one `.glb` that opens in any engine, takes a picture from four sides and reads the file back to check it.

![A creature from four sides and a chest](example.png)

## Do it

1. **Blender as a Python module.** It lies in the folder that `BLENDER_PATH` names, else in `~/.local/share/remi-tools/blender-5.3.1`; the scripts look there by themselves. Is it there?
   `PYTHONPATH=~/.local/share/remi-tools/blender-5.3.1 python3.13 -c "import bpy; print(bpy.app.version_string)"`. Missing? Ask the person first (about 1 GB), then:
   `python3.13 -m pip install --target ~/.local/share/remi-tools/blender-5.3.1 bpy==5.3.1 numpy pillow`
2. **Run the example once**, in this skill's folder: `python3.13 scripts/make_model.py demo OUT` builds `drake.json` (a creature, 1 m, under 4,000 triangles) and `chest.json` (a prop with a lid that opens). About 10 seconds.
3. **Write down five numbers before any shape**: height in metres, triangle budget, 4 to 7 colours, the parts that move, the point each one turns round. Start values: small prop 300 to 1,200 triangles, small creature 2,000 to 4,000, hero 3,000 to 8,000 on a phone.
4. **Copy the nearer example and change it.** Then `python3.13 scripts/make_model.py make mine.json OUT/mine.glb`. A whole small model:

```json
{ "name": "lamp", "height": 0.5, "budget": 400,
  "palette": { "iron": ["#39415a", "#8a96b0"], "glow": ["#e08a2c", "#ffe9a0"] },
  "joints": { "Lamp": {"at": [0, 0, 0]}, "Handle": {"at": [0, 0, 0.4], "in": "Lamp"} },
  "parts": [
    {"in": "Lamp", "shape": "box", "colour": "iron", "size": [0.26, 0.26, 0.05], "at": [0, 0, 0.025], "bevel": 0.012},
    {"in": "Lamp", "shape": "ball", "colour": "glow", "size": [0.18, 0.18, 0.28], "at": [0, 0, 0.19], "sides": 10, "rows": 6},
    {"in": "Lamp", "shape": "box", "colour": "iron", "size": [0.26, 0.26, 0.08], "top": 0.5, "at": [0, 0, 0.36], "bevel": 0.012},
    {"in": "Lamp", "shape": "box", "colour": "iron", "size": [0.025, 0.025, 0.3], "at": [0.1, 0.1, 0.19], "mirror": true},
    {"in": "Lamp", "shape": "box", "colour": "iron", "size": [0.025, 0.025, 0.3], "at": [0.1, -0.1, 0.19], "mirror": true},
    {"in": "Handle", "shape": "tube", "colour": "iron", "sides": 6, "steps": 2,
     "rings": [[-0.07, 0, 0.39, 0.012], [-0.05, 0, 0.47, 0.012], [0, 0, 0.488, 0.012], [0.05, 0, 0.47, 0.012], [0.07, 0, 0.39, 0.012]]} ] }
```

5. **Work big to small, with a picture after each round**: body and head only; then limbs and tail; then eyes, teeth, buckles. If the first round does not look like the thing in plain black, small parts will not save it.
6. **Open it in the engine.** Godot: put the `.glb` into the project; the joints become nodes, so `$Body/Head` or `$Box/Lid` can be turned in code at once.

### The list

| Word | Meaning |
|---|---|
| `palette` | name: dark tone (bottom of the part), light tone (top). All colours sit in one small picture: one material, one draw call, and a new palette is a new variant |
| `joints` | the nodes of the file. `at` is the point it turns round, in the room, `in` its parent. A name that ends in `L` also makes the `R` one |
| `mirror` | this part stands on the left (+X) and is made on the right too. Half the work, and left and right are the same |
| `tube` | `rings` of [x, y, z, half width, half depth]; a soft curve runs through them. Bodies, legs, horns, tails. `sides`, `steps` between rings |
| `ball` | `size` across, `sides`, `rows`. Heads, eyes, toes |
| `box` | `size`, `top` (0.2 = nearly a pyramid), `bevel` in metres. Crates, bands, spikes |
| `plate` | `outline` of [x, z] points, `thick`, `bevel`. Ears, wings, leaves, barrel lids, blades |
| `turn` | degrees round x, then y, then z |

### Rules that save hours

- 1 unit is 1 metre. The lowest point is at 0, the model stands on the middle. No turn or size is left on a node: all of it is in the points.
- Z is up and it looks along -Y in Blender. That comes out as +Z in the `.glb`. Godot's own forward is -Z: use `look_at(target, Vector3.UP, true)`, or turn the model by 180 degrees once inside a parent node.
- No dots in names: Godot changes `Arm.L` into `Arm_L`. Write `ArmL`.
- Bevel 2 to 3 % of the part's size, one step. It catches the light and costs little. The script also weights the normals, so large faces stay flat and only the bevel is round.
- Let parts go into each other by at least a fifth of their thickness. Parts that only touch show a gap as soon as they move.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It looks like a balloon animal" | every part is a ball of the same size | one large, one middle, some small; tubes with changing thickness; a sharp part (horn, spike, blade) next to the round ones |
| Edges look like paper | no bevel | `bevel` on every box and plate that is seen from near |
| A jagged border between two colours | two bodies that nearly touch cross at a flat angle | push one 1 to 2 cm further out, so that they cross steeply |
| The eye is torn or swallowed | the pupil lies inside the white | half of its depth in front of the white, look from the front AND at three quarters |
| The lid turns through the box | the joint is in the middle | joint on the hinge: back edge, at the height where lid and box meet |
| Dull, grey colours in the picture | Blender's film-like view | `view_transform = "Standard"` (the script does it) |
| Over budget | round things nobody looks at | the check prints triangles by part; take from toes, teeth and buckles first: 6 sides are enough |

## Look

`OUT/<name>.png` shows front, side, back and three quarters with a light that hangs on the camera, so two models can be compared fairly. Ask in this order: What is it, in one second? Where does it look? Does every part belong to one family of shapes? Is a gap or a flicker anywhere?

Score out of 10. 5: one can tell what it is. 7: the outline is clear from all four sides, no torn border. 10: it has a character (someone says "that one is shy"), three sizes of shapes, and it holds next to the other models of the game at the same distance. Mend the weakest side first, then take the picture again.

## Works well with

`blender-model-check` finds gaps, holes and flicker in the finished file, also in models from elsewhere. `character-design-for-games` (decide the shape first), `one-look-style-guide` (palette), `blender-materials-and-light` (looks and pictures), `blender-rig-and-moves` (when it must bend and not only turn), `blender-to-pixel-sprites`, `godot-3d-models-in-game`, `create-game-assets` (import and licence questions).

Tried with bpy 5.3.1 on Python 3.13 and Godot 4.7.2 on Linux: both examples were built, checked, imported, drawn, and the lid turned on its hinge.
Not tried: other Blender versions, Unity, Unreal, textures drawn by hand, bodies as one closed skin for 3D printing (these parts go through each other).
