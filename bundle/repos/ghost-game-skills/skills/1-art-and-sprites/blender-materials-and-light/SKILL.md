---
name: blender-materials-and-light
description: "Give a 3D model a clear look in Blender: cel shading with 3 tones and an outline, painted, or clean low poly. One fixed light for every model, rim light and palette, made by script with Cycles on a normal processor. Use when someone says: make it look like a cartoon, like a painting, my models look grey or like plastic, my pictures do not match, or give it an outline."
---
# Three looks, one light

You get pictures of a model in a look that is written down in numbers, with the same light on every model of the game. The script shows three looks side by side, so that the choice is made by eye.

![One model as cel, painted and low poly](example.png)

## Do it

1. **See the three looks**: `python3.13 scripts/three_looks.py demo OUT` (10 to 15 seconds). With your own model: `python3.13 scripts/three_looks.py make MODEL.glb OUT/looks.png`. Blender as a Python module is needed; how to get it stands in `blender-python-models`, step 1, and installing asks the person first.
2. **Choose one look for the whole game** and say why in one line.

| Look | Good for | What it costs |
|---|---|---|
| Cel, 3 tones | small sprites, fast games, faces that must be read | shapes must be right: no soft shade hides a mistake |
| Painted | portraits, slow games, backgrounds, store pictures | falls apart under about 100 px height |
| Clean low poly | many models in little time, phones | the model itself must have few, well placed faces |

3. **Write the light down once** (`LIGHT` in the script), as directions seen by the camera, not in the room. Key from the upper left in front: (-0.55, 0.65, 0.62). Rim from the right and behind: (0.85, 0.35, -0.35). The camera carries both. Now a door, a hero and a coin have their shadow on the same side, whatever way they are turned.
4. **Write the tones down once** (`TONES`): numbers that the base colour is multiplied with.
   - shadow 0.36, 0.34, 0.62: darker and cooler, never black
   - middle 0.80, 0.78, 0.84
   - light 1.12, 1.06, 0.96: a little warm
   - borders at 0.05 and 0.52 (0 = light from the side, 1 = straight into it)
5. **Model colours are plain**: one colour per material in "Base Color", no light painted in. A good set: one main colour (60 % of the area), one that helps (30 %), one loud one near face or weapon (10 %), a dark one, a light one.
6. **View on Standard** (`scene.view_settings.view_transform = "Standard"`), or Blender's film-like view changes every colour of your palette.
7. **Check numbers, then eyes.** The demo counts the pixels inside of the surfaces: at least 95 % must be tones of the list, and the left side must be lighter in all three looks.

### How each look is made in Cycles

The usual cartoon trick (Shader to RGB) only works in the other engine, which needs a graphics card. Here the shader does the sum itself:

- **Tone** = (normal of the surface · direction of the key light), cut at two borders, times the base colour, given out by an Emission shader. Nothing in the scene can change it.
- **Cast shadow** = the Raycast node looks from the point to the light. Something in the way: shadow tone. It is in bpy 5.3.1; on an old Blender without it, leave this line out.
- **Rim** = facing away from the camera AND towards the rim light, over 0.5: one light colour. Only on one side. All round it looks like a sticker.
- **Outline** = a copy of the body, 0.65 % of its size larger, turned inside out, seen only from inside. Corners are joined first, or the line tears at hard edges. Eyes, mouth and cheeks get none: put their material names into `NO_LINE`.
- **Painted** = the same sum plus noise that is stretched along one way, so the border breaks like a brush mark; a slow noise that makes the base colour a little warmer and cooler; dark red instead of grey in the folds.
- **Low poly** = flat shading, a real sun and a rim sun from the same two directions, a blue sky at 0.75. Faces come from the model: 8 to 10 sides on large round things. Eyes stay finer.

A whole cel material in short:

```python
lit  = dot(normal, key) * (1 - ray_hits_something)
tone = SHADOW if lit <= 0.05 else MIDDLE if lit <= 0.52 else LIGHT
out  = RIM_COLOUR if facing_away * dot(normal, rim) > 0.5 else base * tone   # by Emission, strength 1
```

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It looks like plastic" | grey shadows, a white gleam everywhere | cool shadow tone, no gleam except on eyes and metal |
| Models do not fit together | each file has its own lamp | the light hangs on the camera, one `LIGHT` for all |
| Dirty shadow triangles in cel | few faces with smooth normals | a finer model for pictures (40 sides), or go low poly |
| The face is a black blob | the outline runs round eyes and mouth | names into `NO_LINE` |
| The line is thick on small things | its width comes from each model's own size | for a set: one width in metres for all, and one camera scale |
| Everything equally loud | five strong colours of equal area | 60, 30, 10. Look at the picture in grey: the face must still stand out |
| Specks in the shadow | too few samples with real lamps | 24 to 48 samples; cel and painted need them only for soft edges |

## Look

Put three pictures side by side: your model in the chosen look, a second model of the game, and both in grey at the size of the game. Look for: light on the same side, shadows in the same colour family, the face or the danger as the strongest contrast.

Score out of 10. 5: one can name the look. 7: two models look as if one person made them. 10: at the real size, in grey, one sees at once who it is and where it looks, and no tone was needed that is not in the list. Mend the weakest first; it is mostly the shadow colour.

## Works well with

`blender-python-models`, `one-look-style-guide` (write the chosen numbers there), `blender-to-pixel-sprites` (cel tones for small sprites), `character-design-for-games`, `trailer-and-store-pictures`, `godot-2d-light-and-mood`. In the game itself a look is made again in the engine, because a `.glb` carries only base colours: `godot-shaders`, `game-visuals`, `godot-3d-models-in-game`.

Tried with bpy 5.3.1 on Python 3.13, Cycles on the processor, 2 threads: the mushroom of the demo and the creature of `blender-python-models` as a `.glb`.
Not tried: a graphics card, models with see-through parts, colours stored in the corners of a mesh (only "Base Color" and its picture are read).
