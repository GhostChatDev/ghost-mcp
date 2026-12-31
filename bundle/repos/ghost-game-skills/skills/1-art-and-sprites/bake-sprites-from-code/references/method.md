# The bake, with its numbers

`bake.py` and `bake.gd` follow the same rules. h = the figure's height.

## Camera and canvas
- Side view that never moves. The foot point is one fixed pixel of a large clear render picture (4.2 h by 2.7 h, 0.55 h under the foot).
  A figure that touches its border stops the bake.
- Paint 3 times the screen size. For each frame keep the used part and where the foot lies in it.
- The canvas comes from **all** moves together: left = right = the widest reach from the foot (so it can be mirrored), up and down the
  highest and lowest. Only empty pixels are cut.
- A 3D figure: orthographic camera. Keep the body turned within a narrow range toward the side view, or frames look like other people.
- Mirroring also mirrors the light. If that shows, bake both facings or keep the light close to upright.

## Edges
1. A clear render target (2D and 3D in Godot, and `paint.py`) holds **premultiplied** colour.
2. Make it smaller while premultiplied: average each 3 x 3 block of all four numbers. Start the blocks so that the foot falls on a corner.
3. Then colour = colour / alpha. Alpha under 6 of 255 becomes 0.
4. Copy the neighbouring colour 3 px into the empty pixels before saving.
5. A premultiplied picture you want to recolour in a shader: divide by alpha, work, multiply again.

## The painted look (`paint.py`, `painted.gdshader`)
- Every shape knows how its surface leans. Brush strokes run **along** the part: noise that is long in the limb's direction, narrow across.
- Lit = colour x warm key (1.14, 1.02, 0.86). Shade = colour x (0.50, 0.48, 0.80) x 0.8 + a little violet. The step between them is
  narrow (-0.10 to 0.10) and pushed about by the brush, so the edge breaks into strokes.
- Patches lean a little warm or cool. A highlight above 0.80. A cool rim only on edges that face back.
- Near-black line round every part (0.0085 h), a thin broken light line just inside it on the lit side.
- Parts behind the body are darker and cooler. Join the parts of one limb before the line, or every joint shows.
- A small face: head 1.14 times larger, a white in the eye, little brush on the skin.

## Simulation
- Per clip: hold the last pose of the clip it follows for 40 ticks at that clip's speed, then blend pose to pose tick by tick and take
  the picture at the goal pose. A loop runs twice unrecorded, and its "pose before" is its own last one.
- All motion inside a loop is sine and cosine of 2 pi i / N.
- A hanging chain per tick: keep its own speed less some air (0.04 to 0.1), add gravity and a little backward wind, pull toward the cut
  shape, keep each length, stay above the floor.

## Walk
Foot down while t < 0.625 of the cycle: x = front - stride x t. Then it swings back up, eased. The other foot is half a cycle later.
Travel per tick = stride / cycle ticks. Pixels of one cycle = stride x height on screen.

## Data
`clips.json` beside the frames is what `sprite-sheet-packer` reads; it keeps every extra key per clip in the sheet's JSON:

```json
{"feet": [145, 210], "height": 150,
 "clips": {"walk": {"ticks": [6, 6, 6, 6, 6, 6, 6, 6], "loop": true, "travel": 2.25, "cycle": 108.0,
                    "planted": [["near"]], "points": [{"tip": [61.2, -88.0], "near": [31.5, 0.0]}]}}}
```
(shortened: `planted` and `points` have one entry per frame). `feet` = the foot point on the canvas. `points` are px from the feet for
the figure looking right: mirrored, x changes sign. The packed JSON gives each frame `x, y, w, h, px, py, ticks`.
Browser: `translate(feet); scale(face, 1); drawImage(sheet, x, y, w, h, -px, -py, w, h)`.

Large sets: at most 2048 px wide per sheet; for download size save the sheet as WebP, quality 88, alpha 92.
