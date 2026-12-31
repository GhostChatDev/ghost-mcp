---
name: tiles-and-room-art
description: "Tile sets and rooms that do not look like tiles: edges, corners, variations, decoration, depth layers, no seams. Use when a level looks like graph paper or repeats, when lines show between tiles, for the question 16 or 47 tiles, autotile or terrain art, or a background for a 2D room. Scripts draw a set in your colours, build a room and find seams."
---

# Tiles and rooms that do not look like tiles

At the end you have a sheet of 47 ground tiles with variations and decoration in your own colours, a finished room in six depth layers, a Godot TileSet, and a proof that no joint shows.

![The example room, 640 x 360, shown twice as big](example.png)

## Do it

Needs Python 3.10 or newer, numpy, and Pillow 10.1 or newer. Commands run in this skill's folder.

1. **See it once:** `python3 scripts/example_room.py demo OUT`. Open `room.png`, then `room_plain.png`: the same map with one tile and nothing on top. All the work below is the way from the second to the first.
2. **Choose the number of tiles.**

| Set | Looks at | Take it when |
|---|---|---|
| 16 | the 4 sides | thin platforms, pipes, paths. Inner corners stay ugly |
| 47 | 4 sides and 4 corners | rock, earth, walls with depth. The normal choice |
| 16, grid moved by half a tile | the 4 cells round each corner | all corners with 16 pictures, but drawn tiles and solid cells no longer lie on each other, so the game needs two layers |

   Why 47 and not 256: a corner only counts when both sides next to it are ground.
3. **Size:** tile = 2/3 of the hero (hero 48 px, tile 32), width and height a multiple of 8.
4. **Draw the material, not tiles.** Decide what one pixel looks like from two things only: its place in the cell and how far the air is. Light stones up to 10 px from the air, darker to 19, then calm and almost flat. The tiles are cut out of that picture and fit by themselves.
5. **Edges, each with a job.** Top: flat for the feet, brightest line, moss 5 to 10 px deep with an uneven lower rim. Side to the light: 1 px bright. Other side and underside: dark. Bumps of 0 to 2 px on sides and underside, never on top.
6. **Variations: same rim, other heart.** Everything that touches the border is the same in all variations, only the middle changes. Full tile: 1 plain and 3 with a small mark; top: 4; sides and underside: 2. Marks stay rare, 1 tile in 8 or fewer: two equal marks side by side show the grid.
7. **Decoration hides the grid.** Things 26 to 44 px wide on 32 px tiles, never placed at multiples of 32, one thing for every 2 to 3 tiles of floor, in groups with empty floor between. They stand 1 px into the ground, else they float.
8. **Depth layers,** from far to near:

| Layer | Moves with the camera | Paint |
|---|---|---|
| sky | 0.05 | 3 steps, one light |
| far shapes | 0.2 | 2 steps, no detail |
| back wall with holes | 0.6 | dark, one or two steps, calm behind the hero |
| ground, hero | 1.0 | full contrast, lit edges |
| decoration | 1.0 | brightest greens, small loud spots |
| front | 1.2 | darkest colour only, at the rim of the picture, never over the play |

9. **Your colours:** `python3 scripts/make_tiles.py make OUT style.json` and `example_room.py demo OUT style.json` with the `style.json` of `one-look-style-guide`. Out come `tiles.png`, `decor.png`, `layout.json`.
10. **Look for seams** in any sheet, also drawn or bought ones: `python3 scripts/seam_check.py check tiles.png layout.json seams.png`. You write the `layout.json`: for each tile its place and which neighbours are ground (bits 1 up, 2 up right, 4 right, 8 down right, 16 down, 32 down left, 64 left, 128 up left).
11. **Into Godot 4:** copy `scripts/make_tileset.gd` to the game's `tools/`, import once (`godot --headless --import`), then
    `godot --headless -s res://tools/make_tileset.gd -- make res://art/tiles.png res://art/layout.json res://art/ground.tres`.
    It sets terrain, all corner bits, solid shapes and rare variations. Paint terrain "ground", or `layer.set_cells_terrain_connect(cells, 0, 0)`. Tile code beyond that: `godot-tilemap`.

**How the proof works.** `example_room.py` paints the ground once as one big picture and once tile by tile, and compares: 0 different pixels. `seam_check.py` lays all pairs that may meet (576 in the example) and compares the jump over the joint with the usual jump inside. Over 2 times is a seam. Our set has 1.7 at worst (moss against a wall, which is right). Two tiles moved by 1 px gave 2.4, by 5 px 4.7.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Graph paper | every tile has its own frame of light and dark | light only where air is, nothing at inner borders |
| The same stone every 32 px | strong contrast deep inside | calm and dark after 19 px, detail only near the air |
| Fine lines while the camera moves | soft filter or half pixels | nearest filter, whole-pixel camera, or 1 px of repeated rim round tiles |
| Hero floats or sinks | moss drawn above the solid line | feet line = first row of the tile; grass is decoration |
| Black notches in inner corners | only 16 tiles | 47, or fill the 4 inner corners |
| What can I stand on? | back wall as bright as the ground | back wall two steps darker, no bright top edge |
| Plants in rows | placed on the grid | odd widths, odd places, groups |
| Rich but tiring | detail everywhere | detail at edges, half of every surface empty |

## Look

1. `room.png` for ten seconds, eyes half shut. Can you point at tile borders? Those are the ones to mend.
2. `room_grey.png`: floor edge and hero first, back wall last.
3. `room_layers.png`: each layer alone must be simple. If one is a whole picture by itself, it is too loud.
4. `seams.png`: the worst joints are marked in pink. Look at them even when all are green.
5. In the game, walking for 20 seconds: does anything flicker or repeat?

Score out of 10. **10:** nobody finds the grid, the way is clear in grey, and the room has one place you remember. **6:** no seams, but wallpaper. Mend repeats first, then edges, then decoration.

The example is about 9. Weakest: the big dark areas of rock are almost empty, and the front leaves are only spikes.

## Works well with

- `one-look-style-guide` before, `character-design-for-games` for the size of the hero.
- `godot-tilemap` for tile code, `level-design` for where platforms go, `procedural-gen` for rooms made by code.
- `godot-2d-light-and-mood` for real light in the room, `game-asset-pack` to hand the set on.

Tried here: Python 3.13, numpy 2.5.3, Pillow 13.0.0; Godot 4.7.2: TileSet saved, 49 cells painted by terrain, all right, picture looked at; a night and a noon palette.
Not tried: 16-tile sheets in the seam check, slopes, view from above, the six layers moving in a game, animated tiles.
