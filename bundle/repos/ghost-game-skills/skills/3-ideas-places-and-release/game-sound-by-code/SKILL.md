---
name: game-sound-by-code
description: "Makes game sounds without any recordings: hits, sword swings, steps, coins, menu clicks, wind and a short music loop as .wav files, from Python alone. Use when someone says my game is silent, make sound effects, retro sounds, free sounds without licence trouble, punchy hit sound, footsteps, all sounds have different loudness, a click or crackle at the end of a sound, or a loop with a gap."
---

# Game sound by code

At the end you have a set of 12 `.wav` files that belong together: same family, loudnesses that fit, no clicks, loops without a gap, and nobody else's rights in them.
`audio-design` tells how to mix them in the game (buses, sliders, music that reacts). This skill makes the files.

![The set: left the wave, right the pitches over time](example.png)

## Do it

1. Run `python3 scripts/make_sounds.py demo out` (numpy and Pillow, about 2 seconds). Listen to `out/all_in_a_row.wav`, look at `out/sounds.png`.
2. **Write the list** for your game before you make anything: what the hero does, what hits him, what he picks up, menus, one bed of air for each place, one tune. Ten good sounds beat fifty.
3. **Build each sound in layers.** One tone is a beep. A blow is three things:

   | Layer | What it says | In the script |
   |---|---|---|
   | Thump | how heavy | `tone(170, 44, 20, .50, 7.5)`: falls from 170 to 44 Hz in half a second |
   | Crack | the moment they touch | `noise(7000, 3500, 30, .05, 60)`: 0.05 s, starts within 0.001 s |
   | Tail | the room, and what it is made of | `noise(1800, 420, 8, .50, 9.5)`: gets duller while it fades |

   Light blow: thump from 420 to 190 Hz, 0.15 s in all. Heavy: 0.5 s, `squash=1.6` presses the peaks down so that it sounds thick and not just loud.
4. **Make the pitch move.** Falling is heavy, hurt, closing. Rising is light, gained, opening. A swing rises from 700 to 4,200 Hz and swells for 0.07 s, so it is loudest when the blade crosses.
5. **Say what it is made of.** Overtones at whole numbers (1, 2, 3) sound like a string or a voice. Crooked ones (1, 2.76, 5.4, 8.9) sound like struck metal: use them for a guard or a bell.
6. **Give each its loudness**, measured in LUFS as broadcasters do, over the loudest 0.4 seconds:

   | Sound | LUFS | Sound | LUFS |
   |---|---|---|---|
   | heavy hit | -16 | coin | -25 |
   | guard | -20 | tune | -27 |
   | light hit | -21 | menu yes | -28 |
   | swing | -26 | step, menu move | -34 |
   | | | wind | -36 |

   Starting values of ours. The order matters more than the numbers: what the player must react to is louder than what happens all the time. No peak above -1 dB.
7. **Ends.** Every sound begins and ends at zero: 0.5 thousandths of a second in, 8 out. **Every layer fades too** (the script's `ends`), or there is a click in the middle where a short layer stops.
8. **Loops** go round because they were made round. Wind: noise built from a spectrum repeats by itself, and each swell makes 1, 2 or 3 whole turns. Tune: a note that rings past the last bar is added to the beginning. The script also writes the loop marks into the file, so Godot loops it on import with "Detect from WAV".
9. **Variants.** Three steps at pitch 1, 1.12 and 0.9, never the same twice in a row. For hits let the game change the pitch by up to 6 percent each time:
   ```gdscript
   player.pitch_scale = randf_range(0.94, 1.06)                # each blow a little different
   coin.pitch_scale = 2.0 ** (mini(chain, 7) * 2 / 12.0)       # coins in a row climb; after 7 they stay
   ```
10. **Your own sound:** copy a line of `SOUNDS`, change one layer, run, listen. Change one thing at a time. Then `python3 scripts/make_sounds.py check my_folder` measures any 16 bit `.wav` files, also ones you bought or recorded, and draws `sounds.png` beside them; files with `loop` in the name are tested at the seam.

An AI agent cannot hear. It can measure and look at the pitch picture, and must say so: "please listen to these three".

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "Beep", a toy | one bare tone, pitch stands still | add a crack and a tail, let the pitch slide |
| Hits feel weak though loud | no thump, or no crack | thump under 200 Hz, crack in the first 0.03 s |
| Hits feel weak on a phone | phone speakers have no lows | something between 300 and 3,000 Hz in every important sound (heavy hit: a second tone from 330 Hz) |
| Like a machine gun | the same file ten times | 3 files, pitch 6 percent up and down |
| A tick at the end | cut off while still swinging | fade 8 thousandths of a second |
| A tick in the middle | a layer stops too early | fade every layer |
| The hit comes late | silence at the front | strong within 25 thousandths of a second |
| The menu is louder than the fight | set by ear, one by one | the table above, measured |
| One hears the loop start over | gap or jump at the seam | make it round; listen to it twice in a row |
| Tiring after five minutes | bright and loud all the time | steps and wind quieter, fewer highs |

## Look

`sounds.png` shows each sound twice, left the wave, right the pitches over time.
- A hit is a wedge: tall at once, then thinner. A swing is an eye: thin, thick, thin.
- In the pitch picture a hit has a tall bright wall at the very left (crack) and a band that falls (thump). An upright bright smear anywhere else is a click: a layer without a fade. We found three that way in our own first version.
- The loop's last picture and first picture look alike.
- Then listen, on a phone speaker and on earbuds: the row once, a fight for one minute, the loop for three.

Out of 10: 4 is beeps at random loudness. 7 passes `check` and each sound is known without the picture. 9 has a family: metal, stone and magic each have their own ring. 10: people turn the sound on again after you mute it. Mend the most frequent sound first: usually the step or the light hit.

## Works well with

`audio-design` (mix), `godot-audio` (players and buses), `attack-animation` and `hit-sparks-and-dust` (sound, flash and stop on the same frame), `combat-design` (each weight its own hit), `phone-game-fit` (silent when a call comes), `trailer-and-store-pictures` (cuts on the beat).

Tried here, December 2026: Python 3.13, numpy 2.5; our loudness agrees with ffmpeg's `ebur128` within 0.1 on four of the sounds; Godot 4.7.2 imports the loop files as loops. The seam check found 19 of 20 badly cut loops.
Not tried: nobody has listened to the sounds yet (no speaker here), and no phone was used.
