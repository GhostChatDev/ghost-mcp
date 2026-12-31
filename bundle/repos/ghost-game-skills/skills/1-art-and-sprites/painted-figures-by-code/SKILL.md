---
name: painted-figures-by-code
description: "Cooks a painted game character (not pixel art) with a Python script from a small text recipe: body, clothes, hair, face, brush strokes that follow the form, warm light, cool shadows, dark outline, and the same figure in several poses. Use when somebody wants to paint a figure, a painted character, a hero or a sprite, asks for art by code, says 'draw my hero without an art program' or 'I want brush strokes', or when a figure looks flat, plastic or gets lost in the background."
---

# Painted figures by code

At the end you have your own figure as see-through PNG pictures, one per pose, that looks painted by hand, and a check that says whether
it can be seen in the game. ![A lantern keeper and a baker, each standing and in three poses, large and at game size by day and night](example.png)

## Run it

Python 3.10, numpy, Pillow. No art program. In this skill's folder; a run takes under a minute, the figure check up to a minute and a half.

```
python3 scripts/paint_figure.py OUT                     # both examples, every pose but windup, hit and settle, and OUT/example.png
python3 scripts/paint_figure.py OUT my.txt --pose hit   # one pose: the way to see windup, hit and settle
python3 scripts/paint_figure.py OUT my.txt --px 520     # yours, 520 px from sole to crown
python3 scripts/check_figure.py my.txt --game 150       # can it be seen at 150 px? exits 1 on a fault
python3 scripts/check_figure.py my.txt --controls       # breaks it fifteen ways: every check must catch its own (needs a coat or an apron, and a pose line)
python3 scripts/check_figure.py my.txt --out OUT        # and a picture with a ring round any pinhole
```

## The recipe

Copy `scripts/recipes/baker.txt`. One thing per line, `word: value, value, name number`, `#` starts a remark.

```
name: heron_watcher
body: stout 1.1, tall 0.95, age 58
hair: #8a8078, short
beard: #b0a89c, full
coat: #2f6f73, long, low 0.2, trim #e3b55a
boots: #4a3228
thing: lantern
pose lift: face glad, hand_r -0.27 0.80 0.14, aim -0.2 1 0.2, nod -10
```

Words: `name, seed, body, skin, eyes, hair (short bun none), beard (full), hat (brim scarf), coat (long short), shirt, skirt,
trousers, apron, boots, belt, scarf, thing (lantern peel paddle ladle staff)`. `thing: peel, loaf` puts a loaf on the peel.
A wrong word gets a warning with the closest one and is skipped: a thing that is not in the list is not drawn.
`seed` changes only the strokes, patches and locks. A part that is not listed is not worn (skin, shirt, trousers, boots and belt
have usual colours).

A pose moves joints: `hand_l, hand_r, foot_l, foot_r` (x = the figure's left, y = up, z = forward; 1 = its height), `aim` (where the
tool points), `lean, nod, turn, tilt` in degrees, `crouch`, and `view` (how far the picture is turned, 28 usual, 50 for walking).
`face` is one of `calm glad keen effort surprised`. `breath` lifts the chest, `sway` swings the hem forward or back and `flap` lifts
one side of it (both about .02 to .05).
Arms and legs keep their length: a hand asked too far stops on the way.

## Aiming a blow (view 45: the figure faces right on the screen)

Forward on the screen is **+x and +z together**. The tool is in the right hand (x about -.1 when it reaches forward).

| Pose | hand_r | aim | also |
|---|---|---|---|
| forward blow | -.08 .56 .26 | .70 .05 .70 | lean 14 |
| overhead, wound up | -.25 .82 -.04 | -.30 .85 -.70 | lean -9 |
| low sweep | -.12 .44 .22 | .62 -.55 .55 | lean 22, crouch .06 |

![The baker in the three poses of the table: a forward blow, overhead, a low sweep](references/blows.png)

With `lean` over 20 keep the free hand at x .20 to .28, y .50 to .60, z -.10 to .05: further back the arm crosses the trunk.
Name three poses `windup`, `hit` and `settle` (see the baker) and the baker of sprites makes a real blow from them.

## How it is cooked, and in this order

1. **Text to record** (`recipe.py`).
2. **Every piece is a tube along a skeleton** (`body.py`): a path and, at places along it, half width and half depth. A head, a sleeve,
   a hat brim, a lock of hair, a finger and a loaf are all this. Head, hands and eyes larger than life, or nothing reads at game size.
3. **Cloth that hangs** is a wider open tube with 8 waves that grow toward the hem, pushed out wherever a leg would come through.
4. **The piece's own grid is its paint sheet** (rows along, columns around). Paint it ONCE on the standing figure; every pose bends the
   tube and the paint goes with it. This is why nothing swims.
5. **Base colour** (`brush.py`): the stuff, soft lighter and darker patches, painted folds, hairline.
6. **Brush strokes** in three sizes, along the piece (round it on hats and belts), each with the colour from under its middle, a little
   warmer or cooler, with bristle gaps and a dry end. Hair strokes stay on hair.
7. **After the strokes:** seams, buttons, borders, patch, buckle, then the face, small and clean.
8. **Light** (`render.py`): two tones with an edge that the strokes make ragged; shade is blue violet, never grey or black; cast shadows
   and hollows; a warm top, a cool rim on the far side.
9. **Edges:** flat dabs smoothing, a dark line round the figure and where one piece lies over another, a broken warm line just inside on
   the lit side.
10. **Look, then check.**

Numbers: [materials and light](references/materials-and-light.md). Head: [faces and hair](references/faces-and-hair.md).
What went wrong while making it: [traps](references/traps.md).

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Plastic doll | one colour per thing, smooth light | patches, folds, strokes, a ragged shadow edge |
| Camouflage, dirt | patches stronger than folds and strokes | patches faint, strokes long and thin |
| Flat cardboard | strokes go any way | strokes along the piece, round it on a hat or belt |
| Muddy shade | shade is the colour times grey | multiply toward blue violet |
| Lost at night | dark colour, no rim | lighter big colour; the check says which |
| Two parts melt | like brightness side by side | other colour; a belt or a band between |
| Paint crawls when it moves | strokes made on the screen or per frame | paint the piece's grid once |
| Smeared face | big strokes over eyes and mouth | face last, hair strokes not on skin |
| A painted wooden doll | one calm face, arms straight down, even line, straight hem | `face` per pose, soft elbows, a wide hem, a line that is thin in the light |
| Poses look alike | hands and feet move toward the viewer | move them sideways or turn the `view` |

## Look

Open `example.png`.  Then one pose at `--px 900` and look at the face and hands enlarged. Then the game size on the two backgrounds. Name the
three weakest things, mend, look again, at least five times. Points out of 10: shape known as a black patch (3), painted, not plastic (3),
cool shade and warm light (2), face and hands clean (2). 10 = a stranger takes it for hand painted and says who the figure is.
The checks cannot say this; only looking can.

## In the game

For sprite frames of idle, walk and your first pose, one command: `bake-sprites-from-code` (`../bake-sprites-from-code/scripts/bake_painted.py`).
By hand: each pose is one picture. For walking, give more poses (`walk1`, `walk2` ...) with the same `view`, or move the joints in a script:
`Figure(path).draw` in `paint_figure.py` takes any pose. To move a sprite in Godot see `godot-sprites-from-sheet`; pack with
`sprite-sheet-packer`. Painted ground, sky and light by the hour for the same game: `painted-places-and-sound`.

## Limits, tried and not tried

Tried, December 2026: Python 3, numpy 2.5, Pillow 13, on a processor; the two examples and one bare test figure, looked at enlarged and at
game size.
It makes people of one build of skeleton: no animals, no long loose hair, no swords or capes, no side or back views were judged
(`view` turns, but faces were only looked at between 28 and 55 degrees). There are five expressions on one face shape, so
two figures' faces are alike. Cloth swings only as far as `sway` and `flap` say. Next to a figure painted by hand it is still
smoother and stiffer. Not tried: inside a running game, figures under 100 px or over 900 px, another painter's eye.
For a livelier, more beautiful single figure, an animal or a whole scene: `ink-and-paint-figures`. For pixel art: `pixel-art-by-code`.
