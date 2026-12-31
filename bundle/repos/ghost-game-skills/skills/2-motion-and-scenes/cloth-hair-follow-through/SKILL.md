---
name: cloth-hair-follow-through
description: "Makes a ponytail, scarf, coat or tail swing and trail by itself behind a moving character. Use when hair or a cape looks glued on or stiff, for follow-through and overlapping motion, cloth in the wind, a cape that goes through the body, hair that behaves differently on slow computers, or to bake moving hair into a sprite sheet. Comes with a Godot script, a Python baker and tests."
---

# Hair, scarf, coat and tail that move by themselves

At the end your hero has loose parts that stay behind when he starts, whip past when he stops, and come to rest. Nobody draws them.
Two ways with the same numbers: alive in Godot, or baked into the pictures of a sheet.

![Eight moments: what loose parts do](example.png)

## Do it

1. **See it.** `python3 scripts/cloth.py demo OUT` makes `cloth.gif` (stands, runs, jumps, lands, rests), `strip.png` and `run_baked.png`, a run of 8 pictures with hair and scarf in it (its `.json` opens with `godot-sprites-from-sheet`). It takes about 10 seconds.
2. **A loose part is a chain of points.** 4 to 8 links. The first point is fastened to the body, the others are pulled along. Start with a kind and change its numbers (`KINDS` in `scripts/chain.py`; lengths in body heights):

   | Kind | Length | Links | Pull down | Air | Calm | Stiff | Bend |
   |---|---|---|---|---|---|---|---|
   | ponytail | 0.36 | 6 | 26 | 4.5 | 6 | 0.10 | 40 |
   | scarf | 0.50 | 7 | 17 | 6.5 | 4 | 0.03 | 45 |
   | coat | 0.37 | 4 | 30 | 4.0 | 9 | 0.12 | 24 |
   | tail | 0.62 | 8 | 8 | 2.5 | 11 | 0.30 | 32 |

   **Air**: how much the air takes it along, more for light cloth. **Calm**: how soon it stops swinging. **Bend**: the most degrees between two links, so it never makes a knot.
3. **Stiff at the root, soft at the end.** Hair leaves the head in a direction before it falls. Stiffness is full at the first link and shrinks with the square of the distance.
4. **Every link keeps its length.** Mend all lengths 8 times in a step, then lay the links one after the other from the root, exactly as long as they are.
5. **Never through the body.** Give head and chest as round pieces (from, to, radius). A point inside is pushed to the nearest place outside. Legs are left out: the near half of a coat is drawn over them, the far half behind.
6. **The same at every picture rate.** This is what most home-made hair gets wrong: count in fixed steps of 1/120 second, and let the root go the way in between during those steps. Without that, 30 and 60 pictures a second differ by 0.043 body heights on average, with it by 0.007. After a hang count at most 0.1 second. After a door or a new life move the whole chain along, or it whips across the level.
7. **Pull it harder than real life.** Jumps in games fall faster than real ones: 23 body heights a second squared on the way up in the example. The pull on hair and coat must be about the same or a little more, or they float.
8. **Flutter only in fast air.** A small wave from the root to the end, as strong as the wind that the point feels. At rest it is zero, so everything comes to rest.
9. **Draw a band, not a line.** Its width changes along the way: hair thick in the middle and pointed at the end, cloth wider at the end and cut straight. Dark edge, colour, lighter strip on top. From back to front: hair and tail, far coat half, body, near coat half, front arm.
10. **In Godot.** Copy `scripts/cloth_chain.gd`:

    ```gdscript
    var tail := ClothChain.new()

    func _ready() -> void:
        tail.kind = "ponytail"
        tail.tall = 64.0
        tail.at = Vector2(-6, -57)          # px from the hero's feet, hero looks right
        tail.wearer = self
        tail.body = [[Vector2(0, -56), Vector2(0, -56), 6.0], [Vector2(0, -46), Vector2(0, -33), 5.0]]
        add_child(tail)
        move_child(tail, 0)                  # first child: drawn before his pictures, so behind him
    ```

    Turn him with `tail.side = -1`, not with a scale of -1. Wind for a storm: `tail.wind = Vector2(-150, 0)`. **The head moves in the pictures,** deep down in a landing: then `at` and `body` must follow, or the hair hangs beside the head. Let the sheet say where the head is. The sheet of `run-jump-land-animation` does:

    ```gdscript
    func _process(_delta: float) -> void:
        var pics := $Pictures                # hero_pictures.gd
        tail.at = pics.point("hair")
        tail.body = [[pics.point("head"), pics.point("head"), 6.0], [pics.point("chest"), pics.point("hip"), 4.5]]
    ```
11. **Baked into a sheet** when the whole hero is pixel art, or the engine is weak. Play the loop 5 times first, then take the pictures. The flutter must fit the loop: a whole number of waves in one round. The last picture then fits the first exactly. A baked part cannot answer the wind or a sudden stop, so bake turn, stop and landing too.

**Which one?** Alive: one to ten heroes with smooth art, or loose parts of flat colour. Baked: pixel art, crowds, a boss with a fixed set of moves.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "Glued on" | moves with the body in the same step | less stiff, less calm |
| "Like a rubber band" | links get longer in fast moves | point 4, lengths last |
| "It never stops" | too little calm, or wind at rest | calm 6 or more; flutter only from air |
| "It floats when he falls" | pull smaller than the hero's own fall | point 7 |
| It goes through neck or back | only the ends are tested | push out in every turn of point 4, and again when laying |
| It explodes on a slow computer | one big step for each picture | point 6 |
| Knots after a stop | links fold onto each other | bend 24 to 45 degrees |
| The coat swings up in front like an apron | it may swing both ways | 75 degrees back, 30 forward (`swing`) |
| Hair hangs beside the head in some pictures | it is fastened to one fixed place | point 10: take the place from the sheet |
| Too much of everything | hair, scarf, coat and tail on one hero | two loose parts, one long and one short |

## Look

1. `strip.png`: starting, rising, falling, landing, stopping. In each one the end must be late: it still does what the body did a moment ago.
2. Play the hero, run and let go of the stick. It passes him once, comes back, rests within a second.
3. Look at neck and shoulder in the fastest picture: no gap at the root, nothing in the chest.
4. Set the game to 30 pictures a second (`Engine.max_fps = 30`) and look again.

Score: 3 the ends are late and settle, 2 length and body are right, 2 light and heavy things move differently, 2 it helps you read what he does, 1 the band is a nice shape when still. 10 = you miss it when it is switched off. Mend the lowest first.

## Works well with

`run-jump-land-animation`, `attack-animation`, `character-design-for-games`, `blender-to-pixel-sprites`, `sprite-sheet-packer`, `godot-sprites-from-sheet`, `film-look-improve`, `godot-physics`.

Tried: Python 3.13 with Pillow 13. `cloth_chain.gd` in Godot 4.7.2: length, body, rest, and 30, 60 and 120 pictures a second (`scripts/cloth_test.gd`), and as a picture.

Not tried: 3D hair and capes, chains that hit each other, phones, and more than a handful of chains at once.
