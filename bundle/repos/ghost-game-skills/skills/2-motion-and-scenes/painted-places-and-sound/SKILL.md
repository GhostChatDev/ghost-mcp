---
name: painted-places-and-sound
description: "The exact method and numbers, learned from a finished painted game, for painted places and fight sound: colour and light painted apart, an hour table for morning to night, far layers, weather by one word, a figure that stands out, night that stays readable, rooms sized from the jump, hits in four layers, a whoosh timed back from the hit, a climbing parry ring, warnings, footsteps, music that follows. Use when a place looks flat or muddy, the hero gets lost in the background, night is just dark, or hits, swings and warnings sound thin, late or all the same, in Godot 2D or 3D."
---

# Painted places and sound

At the end one small room, built by code, shows morning, evening and night from the same pictures, the figure is measured
to stand out, and your blows, swings, parries, warnings and steps are WAV files that pass a check.

![Top: the 2D room at 7:12, 19:24 and 23:00. Bottom: the same hours in 3D](example.png)

The numbers were read from the code of a finished painted game and then mended where they were weak. What was mended and
what is still unproven is written at the end of each part in [places](references/places.md) and [sound](references/sound.md).

## Run it

In `scripts/` (Godot 4; no screen: put `xvfb-run -a` in front of the two commands that draw):

| Command | Does | Ends in |
|---|---|---|
| `godot --headless -s rules_test.gd` | hour table, weather, room from the jump, grass, swing timing, footsteps, music | PASS or FAIL |
| `godot --rendering-driver opengl3 -s room.gd -- check` | 12 hours and weathers, 2D and 3D: does the figure stand out, is night not black | PASS or FAIL |
| `godot --rendering-driver opengl3 -s room.gd -- play` | left/right, space jumps, up/down hour, W weather | |
| `godot --rendering-driver opengl3 -s room.gd -- shots OUT` | remakes `example.png` | |
| `python3 make_blows.py make OUT` | blows, whoosh, parry ladder, warnings, steps as WAV, then measures them | PASS or FAIL |

## A place: do it in this order

1. **Grey boxes first**, sized by the hero: jump 1.55 H (H = the hero's body height), hole at most 2.6 H and at most 85 % of what
   the run speed carries, wall at most 1.5 H. `room_faults()` in `rules.gd` refuses a room that breaks this.
2. **Paint colour and light apart.** Colour as on a grey day, plus one number per pixel: 0 shade, 1 sun, light from the
   upper left. Never paint an hour into a picture. `brush.gd`.
3. **Light by the hour table** (8 rows in `hours.json`, blended in OKLab): shader in `paint.gdshader`. Shade is always
   blue or violet, never grey or black.
4. **Layers, far to near**, with depth and haze: hills .10/.46, far bank .28/.24, woods .45/.12, houses .66/.07,
   play 1.0, front 1.32 at 62 % colour, only at the sides.
5. **One line for the whole game:** near black outside every shape, a broken white line just inside on the lit side.
   Thinner and fainter with distance, none on sky or hills.
6. **A veil between the place and the people.** By day it thickens downward, at night it is a band on the floor and
   darkened 54 %, so the figure is the lighter thing.
7. **Light the figure itself:** its own two colours from the table, a rim on the back side, a warm edge opposite,
   warmer near a lamp.
8. **Weather by one word** changes haze, sky, light, lamps, wind and what falls, together.
9. **Ground that answers:** tufts that bend and spring back, two soft shadows that stop at edges.
10. **Measure.** Screenshot with and without the figure; under .085 it is lost, under .13 faint. Run it at every hour.

In your game, take `rules.gd`, `hours.json`, `brush.gd` and `paint.gdshader`. Call `R.hour_row(rows, hour)` then
`R.weathered(row, "rain")`, and hand the colours to your shaders as `room_scene.gd` `set_hour()` does.

**3D (Godot 3D, not proven in a finished game):** the same row drives `DirectionalLight3D` (key colour and power,
elevation 10 to 65 degrees from sun height), ambient light (shade), sky colours, depth fog (haze) that starts behind
the fight, one lamp, and rim plus an outline hull on the figure. See `room3d.gd` and the 3D part of `places.md`.

## Sound: do it in this order

1. **A blow is four layers**: crack (contact), body (weight), material (what was hit), tail (room). Each weight is at
   least 1.2 dB louder, has 1.3 times more low end and lasts 1.25 times longer than the one below.
2. **Ask what happened before what was hit:** block and parry first, material after.
3. **Schedule the whoosh backwards from the hit:** start = hit + late - 2 steps - peak seconds x 60 / pitch,
   pitch = (8 / wind-up steps)^0.15 kept in 0.85 to 1.2. Late start: play from inside the file. Cancel it if the
   attacker is interrupted.
4. **A parry chain climbs** your tune's scale, six rings, then stays. Success sounds better than safety.
5. **Warnings told with eyes shut:** one rise (thrust), three beats (sweep), a sinking wobble (grab).
6. **Footsteps from distance walked**, one per half stride, per ground, very quiet, four of each.
7. **Music follows:** a fight cuts in, lingers 2.5 s, the room's tune goes on where it was. `Tunes` in `rules.gd`.

Every number is in [sound](references/sound.md). For simple game sounds and loudness in general: `game-sound-by-code`.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Hero vanishes into houses or bushes | same line, same warm colour behind him | less line and saturation far off, more veil |
| Night is mud | darkened toward black | tinted shade, a lamp, hero lighter than the veil |
| A dead brown band under the floor | floor too high, nothing painted below | floor near 0.78 of the height, water, roots, reeds |
| Two moons | two systems each drew one | one disc, one owner |
| Seams in far layers | strip does not tile | whole sine waves across the width |
| All hits sound soft | every target set to one soft material | data says the material; test that they differ |
| The swish comes after the hit | it starts when the blade does | schedule its loudest point |
| A setting does nothing | nobody reads it | delete it or test it |

## Check

Done means all three say PASS (`rules_test.gd`, `room.gd -- check`, `make_blows.py make`), **and** you looked at the
pictures enlarged and at real size, **and** a person listened to every sound once. The checks cannot hear and cannot
say whether it is beautiful. The stand-out score counts the edge as well as the body: a figure with a strong line can
pass while its inside has almost the same brightness as the ground behind (the check prints "body alone": look there).

## Works well with

`godot-2d-light-and-mood` (lamp shadows, mist, mirror water), `tiles-and-room-art` (tile rooms and seams),
`game-sound-by-code` (coins, menus, wind, loops), `audio-design`, `godot-audio`, `combat-design`, `level-design`,
`film-look-improve`.

Tried here, December 2026: Godot 4.4.1, Compatibility renderer on a processor (no graphics card), Python 3.
Not tried: a real phone, a graphics card, Forward+ renderer, a controller, the play mode by hand, and nobody has
listened to the sounds.
