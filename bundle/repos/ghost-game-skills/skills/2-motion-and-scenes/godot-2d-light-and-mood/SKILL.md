---
name: godot-2d-light-and-mood
description: "Gives a 2D place in Godot 4 light and mood: lamps with shadows, night and evening colours, mist, water that mirrors, dust in the light, far layers that move. Use when a level looks flat, dead or like paper, when it should feel like dusk, night, rain-cold or home, when lights do nothing or are too slow on a phone, and for day and night in a side view."
---

# 2D light and mood in Godot

At the end one place of your game has depth, a light that means something, and an own colour for every hour. There is also a lighter version of it for weak phones.

![The same place at 17, 19 and 22 o'clock](example.png)

## Do it

1. **Decide the mood in one sentence first**, for example: "It is late, the lamp is the only safe spot." The brightest and warmest point of the picture is where the player should go. Everything else is colder and darker.
2. **Build from back to front**, and look after each step:

   | Order | Part | How | Numbers to start with |
   |---|---|---|---|
   | 1 | Sky | `CanvasLayer` at -10, a ColorRect with a shader | 2 colours, 1 sun or moon |
   | 2 | 2 or 3 far layers | `Parallax2D` | `scroll_scale` 0.08, 0.2, 0.42 |
   | 3 | Mist between the layers | ColorRect, noise read twice | 10 to 26 px a second |
   | 4 | The place itself | sprites with a normal map (`CanvasTexture`) | |
   | 5 | Lamps | `PointLight2D` | reach 2 to 5 body heights, energy 1.5 to 2.6 |
   | 6 | People and things | `LightOccluder2D` for shadows | |
   | 7 | Water | shader that reads the screen | lower 15 to 20 % of the picture |
   | 8 | A dark thing close to the eye | `Parallax2D` at 1.35, unshaded | reeds, a branch, a beam |
3. **Far away = more haze, less contrast.** Mix every far layer with the haze colour, the farthest most (about 45 %, 20 %, 0 %), and more at its foot than at its top. The haze has the colour of the low sky.
4. **Tint the room with one `CanvasModulate`.** It colours everything on its canvas. Sky, halo and glowing windows get `render_mode unshaded` or light mode *Unshaded*, then they stay bright.
5. **An hour is a full set of colours, never only "darker"**: sky top, sky low, room, haze, far layers, sun or moon, strength of lamps, mist, stars. Night is blue, not grey. `scripts/mood_hours.gd` has 8 hours ready and mixes between them:

   | Hour | Room | Haze | Lamps | Says |
   |---|---|---|---|---|
   | 7 | `d8c8c4` | `f2d6bd` | 0 | a new start |
   | 12 | `fffaf0` | `cfe4e8` | 0 | safe, busy |
   | 17 | `f0d2b4` | `f6cfa0` | 0.15 | going home |
   | 19 | `a87c92` | `e8907c` | 0.8 | longing |
   | 22 | `3a4672` | `40557f` | 1 | danger, or closeness by the lamp |
6. **A lamp is five things**, not one: the glass (unshaded), the light, a soft halo (added, 40 %), a small swing (two sines that never meet again, together under 10 degrees), and a flicker of about 5 %. `scripts/mood_lamp.gd` has all five.
7. **Shadows from people:** give the occluder `cull_mode` so that only the side turned away from the lamp blocks. Else the hero stands in his own shadow and looks black next to a lamp. With points in clockwise order on the screen it is `CULL_COUNTER_CLOCKWISE`.
8. **Dust in the air:** particles of 2 to 5 px, 3 to 11 px a second, with light mode *Light Only* and blend *Add*. They appear only where light falls. That is the whole trick.
9. **Water:** read the screen upside down from the edge, squeeze it (2 to 3 times, so that the lamp fits in), push it sideways by flat noise, more towards us, and draw bright things longer. Never read below the edge: there lies what the water hides. See `scripts/mood_water.gdshader`.
10. **Make the lower setting at the same time**, not at the end: `set_quality()` in `scripts/mood_scene.gd`.

    | Level | Shadows | Normal maps | Water | Mist | Dust |
    |---|---|---|---|---|---|
    | 2 | 2 lamps, soft | yes | mirror | 3 bands | 60 |
    | 1 | 1 lamp, hard | yes | mirror | 3 bands | 24 |
    | 0 | none | no | colour and glints | 1 band | 8 |

    Without normal maps every stone faces the lamp and looks brighter, so level 0 lowers the lamps to 62 %.

Try it: `godot --headless -s scripts/demo.gd -- demo OUT` tests it and leaves a small project: left and right walk, up and down change the hour, 1 2 3 the quality. With a screen, or `xvfb-run -a godot --rendering-driver opengl3 -s ...`: also `hours.png` and `quality.png`; one more word `film` at the end gives a walk into the night (slow without a graphics card: over a minute).
In your game: `var place := preload("res://mood_scene.gd").new()`, `add_child(place)`, `place.set_hour(21.5)`. Or take single parts: the lamp, the hours and the shaders work alone.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Night is just dark, one sees nothing | only the brightness was lowered | blue room colour, one warm lamp, hero in a colour that is not in the background |
| The lamp has no effect | the item is unshaded, on another canvas, or its light mask differs; or the light falls off too fast | light on the same canvas; a texture that still has 60 % at a third of the way |
| The hero is black beside the lamp | his own occluder shades him | step 7 |
| Everything glows | halo, mist and light all strong | one thing leads; halo at most 40 % |
| White snow instead of dust | grains too large and white | 2 to 5 px, warm, half see-through |
| Hills look like a paper row | same colour in every layer | step 3 |
| Water looks like spilled paint | wide bright patches | thin glints only, and weaker sideways push |
| A red or bright line at the water's edge | the shader reads below the edge | stop the reading 1.5 px above it |
| Things swing in step | same speed for all | start each lamp at another time |

## Look

1. The place at six hours on one page (`hours.png`). Each hour must be another feeling, not another brightness.
2. The same page very small, about 200 px wide: do you still find the hero and the way to go?
3. Made grey: the hero is clearly lighter or darker than what is behind him.
4. Three qualities side by side: level 0 must still be a nice picture, not a broken one.
5. Four seconds of film: something small always moves, nothing pulls the eye away from the hero.

Score: 10 = you want to stay and look, and you still see at once where to go. 7 = nice, but one thing is flat or too loud. 4 = effects without a mood.

## Works well with

`one-look-style-guide`, `tiles-and-room-art`, `real-places-with-supersplat`, `game-sound-by-code` (night needs its own sounds), `godot-shaders`, `camera-systems`, `phone-game-fit`, `film-look-improve`

Tried with Godot 4.7.2, Compatibility renderer, without a graphics card: all pictures here, all three qualities, hours, shadows.
Not tried: a real phone. Drawing by the processor, the three levels took about the same time, so the demo's milliseconds say nothing about your phone: measure there.
