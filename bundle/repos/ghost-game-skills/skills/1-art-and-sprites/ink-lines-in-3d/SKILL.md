---
name: ink-lines-in-3d
description: "Draws 3D things as if inked by hand: thick black lines on buildings, thin ones on characters, a broken white line close to the black like the highlight of a tattoo, flat colours with real shadows. Runs live in the browser with three.js, and makes a film of a turn or see-through pixel sprites from all sides. Use for \"monoline\", \"comic look\", \"ink outline\", \"cel shading\", \"tattoo style\", or when characters must stand out from the scene."
---
# Ink lines in 3D

The person's own idea of 27 December 2026: **thick lines on houses and things, thin lines on characters.** The eye goes to the finest drawing, so
the hero stands out without a glow or a brighter colour, and the world feels heavy.

```bash
cp -r skills/1-art-and-sprites/ink-lines-in-3d/scripts my-house && cd my-house
npm init -y && npm install three && npx serve .        # then open index.html: an old house and its guard, turn it with a finger
npm install playwright && npx playwright install chromium
node film.mjs film out/ 120             # a turn, then: ffmpeg -framerate 20 -i out/%03d.png -vf scale=900:-2:flags=lanczos -pix_fmt yuv420p turn.mp4
node film.mjs sprite sprites/ 8         # 200 x 222, see-through, eight sides
```

| File | What it is |
|---|---|
| `ink.js` | the look: `inkRenderer(canvas, w, h, { thick, thin, white, paper, ink })` gives `part()` and `draw()` |
| `old-house.js` | the example, all from boxes and turned shapes: copy its parts (`beam`, windows, roof, tree, guard) |
| `index.html`, `film.mjs` | the live page, and pictures from it |

## How it works

Everything is drawn twice: once in colour, once so that every pixel knows **which part it is and which way it faces**. Where that changes, a line
is drawn. So lines follow the form from every side, and nothing has to be drawn by hand.

`part(geometry, colour, options)`:

| Option | Meaning |
|---|---|
| `kind` | thickness: 1 a building, 0.45 to 0.6 small things on it (tiles, stones, bars), 0.2 a character, 0.02 no line at all (eyes, mouth, cheeks) |
| `group` | parts of one group get fine lines between them, two groups a thick one. All tiles are "roof", the whole hero is "hero" |
| `bare` | no white line: ground, grass, smoke, every face |
| `glow` | no shadow falls on it: windows, lamps, eyes |

## Do it

1. **Big shape first**, one colour per part. Look at it small: is it clear what it is as a black shadow?
2. **Make it old and alive:** nothing exactly straight. The roof sags in the middle, the upper floor leans one degree, the chimney another way.
3. **Give every part its `kind` and `group`.** Too black? The small things have no group or a `kind` that is too high.
4. **Shadows make it 3D, not the white line.** The roof must darken the wall, the figure must stand in its own shadow.
5. **White last, and little.** It lies directly against the black, breaks off, and sits only on edges towards the light. If you notice it first, it is too much. Never on a face.
6. **Draw at double size** and make it smaller: clean lines. For pixel sprites the opposite: draw it small at once. In the address of `index.html` (as `film.mjs` does) that is `thick=5.6&thin=3.6`, which the page multiplies by min(w, 0.9 h) / 900; passed straight to `inkRenderer` for 200 pixels it is `thick` near 1.25 and `thin` near 0.8.
7. **Look from all sides**, not only the front, and at 390 pixels wide.

## What went wrong while making it

- White line with a gap to the black: looks like a second drawing. It has to touch it.
- White on every tile: noise. Now only about one small part in four has any.
- Lines around eyes and cheeks: a dirty face. Use `kind: 0.02`.
- Tiles that cut through each other leave black specks: turn every tile with the sag of the roof.

**Not proven:** speed on old phones (every pixel looks at up to 100 neighbours; if it is slow, draw at half size), and scenes with hundreds of moving
figures. In Godot the same idea is a screen shader over a second viewport; that one has not been built.
