---
name: hit-sparks-and-dust
description: "Draws hit sparks, slashes, dust puffs, shock rings and gun flashes for a game, as sprites and Godot particles. Use when hits, landings or shots need an effect, when effects look like random dots, when the screen gets too full to see the hero, or to choose the colour, size and length of an effect. Comes with a script that draws eleven effects as a sheet and a Godot player that shows less when much happens."
---

# Hit sparks and dust

At the end you have a see-through sheet with eleven small effects that fit your hero's size, and one line of code that plays them.
Each one says something: you hit, you are hurt, it was blocked, the ground is hard.

![Every picture of every effect, on dark and on light](example.png)

## Do it

1. **Draw the set.** `python3 scripts/sparks.py demo OUT 64`, where 64 is the height of your hero in px (32 to 400). You get `fx.png` and `fx.json` for the game, `look.png`, `busy.png` and `fx.gif`.
2. **Sizes come from the hero, lengths from steps of 1/60 second.**

   | Effect | Size in body heights | Pictures | Steps | When |
   |---|---|---|---|---|
   | spark_light, spark_mid, spark_heavy | 0.5, 0.8, 1.2 | 4, 5, 6 | 9, 13, 19 | your blow lands |
   | slash | 1.3 | 5 | 10 | the blade itself; better drawn along the real swing, see `attack-animation` |
   | guard | 0.55 | 4 | 10 | a blow was blocked |
   | hurt | 0.85 | 5 | 14 | you were hit |
   | gun_flash | 0.6 | 4 | 8 | a shot, back end at the muzzle |
   | ring_air, ring_ground | 1.2, 1.5 | 5, 6 | 12, 15 | a great blow, a hard landing |
   | dust_step, dust_land | 0.4, 1.3 | 5, 7 | 19, 26 | run, turn; landing |

3. **Shape of every spark: big at once, then only pieces.** Picture 1 is the biggest and nearly white, and it stands during the freeze. Picture 2 is a smaller star with splinters. From picture 3 the middle is empty and splinters fly out, fast at first. The last picture is a few dots. Effects get smaller and thinner. They do not fade: half see-through things look dirty over a busy level.
4. **Uneven on purpose.** Rays of different length, angles a bit off, turned a little for each hit. An even star looks like a badge.
5. **Colour says what happened,** the same in the whole game: warm yellow and orange = you hit; red and pink = you are hurt; cool blue = blocked; your hero's own colour = the blade; the colour of the floor = dust. Three tones each: nearly white in the middle, the colour, a dark edge. The edge keeps it visible on a light wall; the last tiny splinters get lost there, the first pictures must not. Shape differs too, for people who do not see the colours: star, tall lens, crescent, ring, cloud. Change them in `COLOURS` in `scripts/shapes.py` and draw the sheet again, and put the same three tones into `COLOURS` in `scripts/fx_player.gd`: the loose splinters take theirs from there.
6. **Dust stays low.** Puffs go out to both sides along the ground, light on top, dark below, under a third of the hero's height. Dust for a step is kicked back, once each time a foot comes down in a full run, never for walking.
7. **Place.** Sparks sit on the edge of the foe where the blade touched, not in the middle of him. Dust and rings at the feet. In front of the foe, behind the hero's hand.
8. **Much at once: show less.** Count the blows of the last 10 steps. The first is shown in full. The second and third: 0.7 of the size, no ring, no dust. More: a small light spark. Never above 60 loose particles. In `busy.png` this takes what is hidden of five foes from 53 % to 16 %.
9. **Godot.** Copy `scripts/fx_player.gd`, `fx.png` and `fx.json` into the game:

   ```gdscript
   var fx := FxPlayer.new()

   func _ready() -> void:
       fx.setup("res://art/fx.png", "res://art/fx.json")
       add_child(fx)

   func on_hit(contact: Vector2, push: Vector2) -> void:
       fx.play("spark_mid", contact, push)      # pictures, and 8 splinters that fly the way of the blow
   ```

   It plays the pictures, adds a few `CPUParticles2D`, obeys point 8 and cleans up. `fx.calm = true` for people who want less on the screen: put it into the settings. Import the sheet without mipmaps. For pixel art use the filter Nearest and make the sheet at the size of the game's own picture.
10. **Another engine:** `frames` and `clips` in `fx.json` have the common form, `px, py` is the point where it happens. Or play row `kinds[name].row` of `fx.json`, cells of `cell` px, `steps` for each picture, moved by `offset` px from the point where it happens.

**A new kind,** for example a poison puff: a row in `KINDS` (`"poison": ("poison", .6, [3, 3, 4, 4, 5], "body")`), three tones in `COLOURS`, a branch in `draw()` that calls `puffs`. Then run the demo and look.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "Confetti" | many small dots from the start | one big shape first, pieces later |
| "I can't see my hero" | everything is shown for every hit | point 8; effects under 1.3 body heights |
| "Was I hit or did I hit?" | both flash white or yellow | red only for the player's own hurt |
| The spark lags behind the hit | it starts a step later, or grows slowly | start it in the contact step, biggest picture first |
| A white square or a dark seam around it | wrong see-through edge | the script makes clean edges; do not save as JPG |
| It lingers like smoke | too long | sparks under 20 steps, dust under 28 |
| Invisible on snow or in light rooms | no dark edge | keep the third tone, look at the right half of `look.png` |
| Bright flashes one after another | the whole screen turns white | small sparks only, at most three great flashes a second (`game-feel`) |

## Look

1. `look.png`: from top to bottom, is each one known by its shape alone? Left on dark, right on light.
2. `busy.png`: count the foes. You must be able to do it in one look.
3. In the game: stop at the contact step. Hero, blade and foe are still seen.

Score: 2 the first picture hits the eye, 2 meaning clear without sound, 2 hero never lost, 2 seen on light and dark, 1 fits the weight of the blow, 1 the same hand drew them all. 10 = you see what happened without noticing an effect. Mend the lowest first.

## Where it sits

Dust, rings, splashes, scorch marks and shadows go on the surface under the point, never on the tip of a swing in mid-air:
[where-it-sits](../../1-art-and-sprites/bake-sprites-from-code/references/where-it-sits.md), with a wrong and a right picture.

## Works well with

`feel-playtest` (its probe measures in Godot whether flash, push, sound and shake come with the contact), `attack-animation`, `run-jump-land-animation`, `game-feel`, `game-visuals`, `combat-design`, `game-sound-by-code`, `one-look-style-guide`, `godot-2d-light-and-mood`, `sprite-sheet-packer`, `performance-optimization`.

Tried: Python 3.13 with Pillow 13, hero heights 64 and 120 px; `fx_player.gd` in Godot 4.7.2 without a screen (`scripts/fx_test.gd`) and as a picture with the Compatibility renderer.

Not tried: phones, the speed with hundreds of foes, 3D scenes, `GPUParticles2D`.
