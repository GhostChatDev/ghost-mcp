---
name: blender-model-check
description: "Checks a 3D model (.glb, .blend, .fbx, .obj, .stl) before it goes into a game or onto a web page: right size, feet at zero, parts inside out, holes, open edges, triangles, surfaces that flicker, floating parts, bones, materials, pictures. Shows each fault in colour in a picture, and a second script mends what is safe to mend. Use when a model came from Blender, the internet, a shop or an AI, or when it is giant, tiny, floats, sinks, is see-through, black, flickers or is slow in the game."
---

# Is this model ready for the game?

At the end you have a picture that shows what is wrong and where, a list in plain words, and a new file with the safe things mended.

![Above: a spoiled lantern post, its faults in colour. Below: after mending; what is left needs a decision](example.png)

## Do it

1. **Blender as a Python module**, once: `blender-python-models`, step 1. The scripts look in `BLENDER_PATH`, then in `~/.local/share/remi-tools/blender-5.3.1`.
2. **Check:**

   ```bash
   python3.13 scripts/check_model.py model.glb OUT --kind prop --tall 0.6
   ```

   `--kind` is `prop`, `character` or `place` and sets the usual height and the triangles for a phone (3,000, 8,000, 60,000). `--tall` is the height you want in
   metres, `--triangles` your own limit, `--closed` when nothing may be open (3D print, glass, water), `--only feet,normals` for some checks.
   Look up the real height of the thing first. A door is 2 m, a table 0.75, a chair seat 0.45, a barrel 0.9.
3. **Open the picture** `OUT/model.png`. Above as it is, below in clay with the faults in colour, from five sides, also from below.
4. **Mend what is safe:**

   ```bash
   python3.13 scripts/mend_model.py model.glb OUT/model_mended.glb --kind prop --tall 0.6
   ```

   It writes a new file, checks it and says how many faults are left. Turning points (a lid's hinge) stay where they are when the part hangs under a parent; a loose lid beside the chest gets its point at zero, so put both under one root first.
A model with bones, clips or shape keys gets only its names mended: put its size, feet and normals right in the source file before rigging and export again, or set size and height on a parent node in the engine.
5. **Decide the rest** with the table, in Blender's script or in the list of `blender-python-models`, and check again until nothing says `MEND`.
6. **Try it in the engine**: `godot-3d-models-in-game`, or `model-on-a-web-page`. Unity and Unreal bring their own rules.

`python3.13 scripts/demo_faults.py OUT` builds a sound and a spoiled model to see how it works.

## What it says, and what to do

| Check | What people notice in the game | Mend it |
|---|---|---|
| `scale` | a giant, an ant, or a sword in the hand grows | **by itself**, with `--tall`; made in centimetres is the usual reason (100 times) |
| `feet` | it floats, sinks, or swings round when it turns | **by itself**; things that hang (lamp, bird) may want their zero point where they hang: then leave it |
| `normals`, red | one sees through the outside to the inside | **by itself** |
| `holes`, yellow | a gap, or nothing is there from one side | the underside of a rug or a cape may stay open, or make the material two-sided. A missing pane: fill it |
| `triangles` | slow with many of them, hot phone | first fewer sides on small round things, then a `Decimate` step; look at the outline after |
| `flicker`, pink | it sparkles when the camera moves | push one surface out by 0.2 % of the model's size, or delete the hidden one |
| `floating`, blue | a gap that shows as soon as it moves | push it in by a fifth of its thickness, or join it on purpose with a part between |
| `skin` | a point stays behind and pulls a long spike | give it to the nearest bone, then `blender-rig-and-moves` |
| `colours` | grey, pink, blurred, or slow to load | give a material, a UV map, a picture of at most 1024 for a phone |
| `names` | code cannot find the part in Godot | **by itself**: the dot becomes `_` |

`MEND` is a measured fault. `LOOK` is a question to you: open edges and hidden triangles can be right.

## Look

1. The upper row: what is it, in one second, from every side? No script sees that.
2. The clay row: is anything red? In a game that spot is a hole.
3. The small person in the corner: is the size believable beside a human?
4. From below: does it matter there? Then nothing may be missing there.

Out of 10 for the file, not for its beauty: **10** no `MEND`, every `LOOK` answered, tried in the engine. **6** no `MEND`, nobody opened the picture.

## Tried

bpy 5.3.1, Python 3.13, Linux. Eight planted faults: all found, five mended by itself, the lid of a chest kept its hinge, a figure with bones kept its three moves. It also found
a real fault in our own dragon: its wings hung 1 cm off its body. Now they do not.
Models by other people, from Khronos' [sample assets](https://github.com/KhronosGroup/glTF-Sample-Assets): the fox is 79 m high and the lantern 26 m, it said so; the duck and the lantern looked
the same after mending, with their pictures and soft shading. `.blend`, `.fbx`, `.obj` and `.stl` of one chest gave the same measures; 137,000 triangles took 11 seconds.
Not tried: Windows, Mac, models over 150,000 triangles (flicker and floating parts are left out there, and it says so), `.fbx` from many different programs. The flicker and
floating checks take samples, so a tiny overlap can be missed. Overlaps in the UV map are not checked.

Learned from [blender-skills](https://github.com/GhostChatDev/blender-skills) by EL4CTEO (MIT), its mesh review and delivery check: which faults to ask for, the sign of the volume, the
order of the edges. The code here is our own, and new are the plain words, the faults in colour, the two-sided test for open parts and the mending.
