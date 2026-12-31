---
name: ink-and-paint-figures
description: "The way to our best 2D look: a hero, animal, monster or whole scene drawn by code as ink and paint, like a hand-painted anime or storybook frame, with a dark uneven ink line, brush strokes, blue violet shade, warm light and a good face; then, if wanted, the same painting turned into real pixel art. Use when somebody wants beautiful painted art, an anime or Japanese look, a frog or any creature, a magician, a ninja, a key picture for a game, says 'paint it first, then make it pixels', or when figures made another way look stiff or like dolls."
---

# Ink and paint figures

You draw with points, the brush kit paints. ![A ninja magician with a fox of foxfire, and a frog; each as a painting and as pixel art](example.png)

```
node scripts/paint.cjs frog OUT.png --wide 1000              # the small example, 2 seconds
node scripts/paint.cjs ninja OUT.png                         # the whole scene, 1920 x 1080, about 10 seconds
node scripts/paint.cjs my.js OUT.png --wide 1000 --see-through  # yours, without a background; for pixels the painting must be at least twice as wide as the pixel width
python3 scripts/to_pixels.py OUT.png PIXEL 480 48            # painting to pixel art: 480 wide, 48 colours
```

Needs Node with Playwright (`npm i playwright`, `npx playwright install chromium`); the pixels need Python with numpy and Pillow.

## Make your own

Copy `scripts/frog.js` (60 lines, every part explained). It sets `window.size` and `window.draw`, and draws from back to front:
what flies behind (cape, tail, hair), far leg, near leg, trunk, clothes, tool, arms and hands, scarf, head, face, hat.

| Tool of the kit | What it does |
|---|---|
| `shape([[x, y], [x, y, 'c'], ...])` | a closed soft form through the points; `'c'` makes that point a sharp corner |
| `ribbon(points, t => half width)` | a form round a line: arm, tail, scarf, lock of hair, flame. `lockW(w)` is the width of a lock with a tip |
| `paint(ctx, form, { base, dark, light, dir, len, wid, sh, lt, rim, ink, more })` | the whole look for one form, in the right order |
| `ink(c, points, width, colour)` | a brush line, thin at both ends: smile, brow, whisker, light on hair |
| `fold(c, points, width, dark colour)` | a painted crease; use it inside `more` |
| `outline(ctx, form, width)` | only the ink line; for eyes |
| `seed(n)` | the same strokes every time: call it first |

In `paint`: `dir` is the way the strokes run (an angle, or a function of the place, so strokes follow a tail), `sh` moves the shade away from
the light, `lt` the lit edge, `rim: 0` no cool edge, `ink: 0` no line (belly, spots), `more` paints on the form and never over its edge.

## What makes it beautiful, in this order

1. **The black patch.** Fill every form with black in your mind: can a stranger say who it is? A tilted hat, a scarf in the wind, one arm out,
   feet apart. No arms straight down.
2. **Large head, large hands, large eyes.** About three and a half heads high, or nothing reads in a game.
3. **The face is a third of the work.** Eyes: white, iris in two tones (dark above), pupil, one large and one small light, a shadow under the
   lid, a heavy upper line, almost no lower line. Brows show the mood. The mouth is one line with a lifted corner. No round head with dots
   for eyes. Draw it last, look at it enlarged, mend it at least three times.
4. **Three colours for each thing:** base, a dark that goes to blue violet or wine (never grey, never black), a light that is warmer. The dark
   of one thing is still another colour than the dark of its neighbour.
5. **One light.** Shade on the same side everywhere, two steps of it with a clean edge; a cool rim on the far side; a coloured edge from magic.
6. **The ink line** is near black violet, thick away from the light, thin toward it, and thicker outside than inside.
7. **Strokes follow the form** and stay quiet: you see them near, not from far.
8. **Few large quiet areas, few small rich ones.** Pattern only on borders, gold only in two or three places.
9. **The place is paler the further it is**, blurred a little, and has no ink line. Then the figure stands out by itself.
10. **One thing glows.** All other lights are weaker.

## Look, and look again

After each round open the picture at full size, then the face alone, then at game size. Name the three weakest things and mend them. The ninja
took five rounds. The usual ones: a hat that floats, an arm with a square end, a hand like a mitten, a belt that does not touch, a face
without a mood, hair as one lump.

## Then pixels

Paint large first (1920 for a scene, 1000 for a figure), then `to_pixels.py`. It takes the colour most of each square has, lets dark lines win
where they fill a third, picks one palette with room for skin, gold and petals, uses no blending, and removes lone pixels. A
see-through figure keeps a hard edge.
A scene: 480 wide with 40 to 48 colours. A hero: 96 to 160 wide with 16 to 24. Under 64 draw it by hand: `pixel-art-by-code`.
**Then the hand pass**, which no script does for you: open the `_1x.png`, and in the face set 10 to 40 pixels by code: a clean eye light, a smile
of 5 to 8 dark pixels, warm skin in place of grey or lilac, no broken line round the chin. Look at it enlarged six times.

## In the game

Poses: make `draw` take a pose (joint points as values) and draw every frame from the same recipe, never from the frame before. Same
canvas, feet on the same line, same palette. The beats of a blow, the checks and the sheet: `bake-sprites-from-code`; packing: `sprite-sheet-packer`.
Painted ground, sky and light by the hour: `painted-places-and-sound`.

| You want | Use |
|---|---|
| the most beautiful still, a creature, a key picture, a face with character | this one |
| a person in many poses from a short text, turning in the round | `painted-figures-by-code` |
| small pixel figures drawn directly | `pixel-art-by-code`, `pixel-anime-character` |

## Tried and not tried

Tried, December 2026: both examples, painting and pixels, with Chromium on Linux; two runs gave the same picture.
Not tried: a walk or a blow with this kit (both examples are one pose), another browser, a picture over 4096 wide. The points are placed by eye:
a new figure takes several rounds of looking, and an agent that cannot see pictures cannot judge it.
