---
name: pixel-art-by-code
description: "Draws pixel art with a small Python script: heroes, item icons, small effects, colour palettes, shading, outlines. Use when somebody wants a pixel character, a walk cycle, potions, coins, gems, dust, sparks or fire and has no drawings and no art program, or says 'make me pixel art', 'my sprite looks flat' or 'give me a nice palette'. Says also when code is the wrong way."
---

# Pixel art by code

At the end you have a hero who stands and walks, item icons and small effects as PNG files, painted from shapes by a script you can change,
and one palette for all of them. ![Hero and icons made by the example script](example.gif)

## Do it

1. **Is code the right way?** Yes for icons, machines, simple figures up to about 64 px, effects, many variants of one thing, and work in progress
   that must move today. No for a face larger than 20 px: a painting that is turned into pixels is `ink-and-paint-figures`, a painted figure `painted-figures-by-code`, painted scenery is
   `painted-places-and-sound`; keeping a pixel look: `pixel-anime-character` or `arcade-hero-from-clay`. Fur or a unique hand style: ask an artist. Many moves of one 3D-like body: `blender-to-pixel-sprites`.
2. **Fix the size first.** Icons 24 x 24 on a 26 x 26 picture (1 px is for the outline). A hero 40 to 50 px tall on a picture with at least 2 px of
   air on every side in his widest pose. Never draw large and shrink.
3. **Run the example and look at it.** Needs Python 3.10, numpy, Pillow. Commands run in this skill's folder.
   ```
   python3 scripts/hero_icons_effects.py demo OUT     # hero.png, walk.gif, icons.png, effects.png and all single frames
   python3 scripts/pixel_art.py demo OUT              # ramps.png, shapes.png
   python3 scripts/pixel_art.py ramp "#c8553d"        # six tones for one colour, the outline tone first
   ```
4. **Make the ramps, not single colours.** One material = one ramp of 5 tones plus a line tone. Shadows turn up to 26 degrees towards blue violet,
   lights up to 26 degrees towards yellow, the shadow a little less strong. Only lighter and darker of the same hue looks like plastic.
   Neighbouring tones differ by at least 0.03 in lightness (0 to 1), else nobody sees the step. The demo checks this for its own nine colours; look at the ramp of your own colour, above all a very dark or very light one.
5. **Build the figure from few shapes**, back to front: far arm, far leg, near leg, body, head, hat, near arm.
   `limb(a, b, r1, r2)` for arms and legs, `ball` for heads, `poly` for coats, hats, blades. Each knows how its surface leans, so one light does
   all the shading: from the left, above, slightly in front. Use the same light for the whole game.
   ```python
   from pixel_art import Canvas, ramp
   c = Canvas(26, 26)
   red, green, wood = ramp("#c4483f"), ramp("#5f9e4c"), ramp("#8f5f3a")
   c.paint(c.ball((13, 15), 8), red)                                   # the fruit
   c.paint(c.limb((13, 8), (14, 4), 1), wood)                          # its stalk, in front
   c.paint(c.poly([(14, 6), (18, 2), (22, 3), (20, 7)], 2), green)     # a leaf
   c.dots([(9, 11), (8, 12)], ramp("#ffffff"), 5)                      # the shine: two pixels by hand
   c.finish("soft").save("cherry.png")
   ```
6. **Seams.** Where one part lies before another, the part behind gets one tone darker (`seam=1`). Without that a sleeve melts into the coat.
   The far arm and leg are a whole step darker (`lift=-0.28`).
7. **Outline.** `soft`: the line has the dark tone of the part beside it, and is lighter on the light side. `black`: the same line everywhere, better on
   phones and busy ground. None: effects and backgrounds. Choose one for all characters.
8. **Dither** (a chequered change between two tones) only on rough things over 10 px: stone, cloth, sky (`dither=0.06` to `0.12`). On small smooth
   things it is noise, and in a moving sprite it crawls.
9. **The face is made by hand:** `dots` for eyes (1 x 3 px at this size), a cheek, a shine. Four pixels give him his character.
10. **Walk:** 8 pictures of 6 ticks (60 ticks = 1 second). The foot on the ground moves back by the same number of pixels each picture, so it does not
    slide. In the example a round is 28 px long and takes 48 ticks: the game must move him 28 / 0.8 = 35 px a second. Body up and down 1 px, whole
    pixels only. Scarf and lantern follow 0.15 to 0.2 of a round later.
11. **Effects:** a hit is largest in its first picture (2 ticks), then only thin rays (3, 3, 4). Dust is 6 pictures; it shrinks away, it does not get
    see-through. A flame loop is sine waves that fit a whole number of times into the loop.
12. **Few colours at the end:** `fewer(all_frames, 32, keep=SKIN)` joins the two most alike again and again, for all frames together. Without
    `keep` the hero's face took the yellow of his coat; at 24 colours his coat turned orange.
13. Check with `sprite-check-and-mend`, pack with `sprite-sheet-packer`. The example is ready for both: `OUT/hero`, `OUT/spark`, `OUT/dust` and `OUT/flame` hold
    the single frames, one folder for each picture size, with their times in `clips.json`.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| Flat, like plastic | tones differ only in brightness | ramps that turn: `ramp()` |
| Like a soft pillow | light tone in the middle, dark all round | light from one side, never from the edge |
| Dirty, gritty | single pixels alone in their tone, dither on small things | `calm` does it by itself; `dither=0` |
| The figure is one lump | parts of like brightness touch | another tone behind, a seam, or another colour for the trousers |
| Stairs and bumps in a line | the shape's edge falls between pixels | move the point by half a pixel, look again |
| Hat cut off in one picture | he breathes higher than the picture | 2 px more air; ours had this in its first version |
| Everything same bright | each thing uses its whole ramp | things to pick up bright, ground dull |
| Icon not known at once | too much inside, too little outline | fill it black: is it still a key? |

## Look

Open `hero.png` and `icons.png` enlarged by a whole number, then at real size. Then the black shape test: all pixels black; can you still say what it is?
Then play `walk.gif` beside a line on the ground. Points out of 10: shape known in black (3), light from one side everywhere (2), material can be told apart (2),
calm surfaces (1), motion without jumps (2). 10 = a stranger names every icon in one second and wants to walk with the hero. Mend the
weakest one first and look again.

## Works well with

`one-look-style-guide` for the palette of the whole game, `character-design-for-games` before the first shape, `sprite-check-and-mend`,
`sprite-sheet-packer`, `tiles-and-room-art` for grounds, `hit-sparks-and-dust` for effects inside Godot, `create-game-assets` for licences and lists.

Tried with Python 3.13, numpy 2.5 and Pillow 13: both demos, pictures looked at; hero of 44 px, 8 icons, 3 effects.
Not tried: figures over 64 px, eight directions, hands that hold different weapons.
