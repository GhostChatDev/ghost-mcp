---
name: character-design-for-games
description: "Design a hero or foe that people recognise when it is only 48 pixels high: shape, colours, faces, costume. Use when you invent a character, when a hero looks boring or gets lost on the background, for a silhouette test, a turnaround sheet, facial expressions, or words for an AI picture model and a check of what it gives back. A script makes the test sheet."
---

# Characters you can read at 48 pixels

At the end you have one hero with one strong idea, a turnaround sheet, five faces, and a test sheet that proves the hero is readable in the game.
The big beautiful picture comes last. The black shape at game size comes first.

![Test sheet: a readable hero and a weak first try](example.png)

## Do it

Needs Python 3.10 or newer, numpy, and Pillow 10.1 or newer. Commands run in this skill's folder.

1. **One sentence: job + trouble + thing.** "A night beekeeper who is afraid of the dark and carries a smoke pot." The thing gives the shape, the trouble gives the pose and the face.
2. **One strong idea, made too big.** Take one part and draw it 1.5 to 2 times as large as it would be: her hat is wider than she is thick, and the veil hangs to her knees. Everything else stays plain. Two strong ideas fight each other.
3. **Ten black shapes, 30 seconds each,** no lines inside. Keep the one you know again at 32 px. Ask: who is it, where does it look, what does it hold?
4. **Uneven on purpose.** Something on one side only (pot in front, veil behind). Then left and right are clear while running, and the eye knows the front.
5. **Proportions in heads.** The smaller on the screen, the bigger the head:

| Height in the game | Whole height in heads | Eyes |
|---|---|---|
| 24 to 32 px | 2 | 1 px wide, 2 or 3 high |
| 40 to 64 px | 2.5 to 3.5 | 1 or 2 px wide, 3 high |
| over 100 px | 4 to 6 | drawn, with lids |

   Hands and boots 1.3 times as large as real ones: they carry the moves.
6. **Colours by job,** 3 big areas and 1 small loud one: lightest = head or hat (the eye goes there), middle = body, dark = legs, loud = the thing carried, 2 to 5 % of the figure. Take them from the game's page (`one-look-style-guide`).
7. **Turnaround sheet:** front, side, back, on the same height lines (top, shoulder, hem, ground). For a side view game the side comes first. The thing stays in the same hand: in the back view it changes the side of the picture.
8. **Five faces:** calm, glad, angry, afraid, tired. Change only lids, brows and mouth, and change them a lot. At 48 px only eyes and brows are left; big feelings need the whole body: shoulders up, head down, hat over the eyes.
9. **Costume that moves:** one long soft part (veil, scarf, coat tail) and one that hangs and swings (pot, lantern, bag). Draw them as separate parts from the start, 5 to 15 px wide at game size. How they move: `cloth-hair-follow-through`.
10. **Test:** `python3 scripts/silhouette_sheet.py sheet out.png hero.png foe.png --size 48 --dark 1b2140 --light b9cbc6` with the darkest and lightest background of your game. WEAK (exit 1) names the line to mend. Several figures in one call are compared too: 78 % the same shape is too close.

See a whole example: `python3 scripts/draw_hero.py demo OUT` (views, faces, weak try) and `python3 scripts/silhouette_sheet.py demo OUT` (the sheets).

**Numbers of the test.** Fills 66 % or less of its box. 18 % or more is gap or sticks out. No more than 10 % is thinner than 2 px. 35 or more from dark to light. A third of the figure stands 22 or more off both backgrounds. They come from our own trial with few figures: a help for the eye, not a law. A round blob foe may fail on purpose.

## Words for an AI picture model

Fill in and keep every line the same for all pictures of this character:

```text
Game character, full body, side view facing right, standing, arms away from the body.
WHO: a small night beekeeper, 3 heads high, wary but kind.
STRONG IDEA: straw hat twice as wide as her shoulders, long pale veil hanging behind.
CARRIES: round smoke pot, warm yellow, on a short hook in the front hand.
COLOURS: hat #ead7a6, coat #3f4c7c, boots #3a2b3e, veil #a9c3c4, pot #f7b43a. No other colours.
DRAWING: flat shapes, 3 tones per colour, dark line #17182e of one width, light from the upper left.
BACKGROUND: one flat colour #ff00ff, no floor, no shadow, no smoke, no glow.
NOT: text, second figure, cropped feet or hat, tiny straps, buckles and patterns.
```

Never write the name of a game, studio, film or artist. Ask for one picture first, then for the other views with the first one as reference.

**Check what comes back,** in this order: one figure, whole, feet and hat inside the picture. Five fingers or a plain mitten. The thing in the right hand. Same number of buttons in all views. Then the test sheet. The flat `#ff00ff` is cut out by the script, holes too; smoke or soft shadow on it leaves pink dirt, so mend the picture, not the script. Then count the ideas: models love belts and pouches. Take away until only yours is left.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "Some guy" | no part is bigger than normal | make the one idea 1.5 times larger, drop two small ones |
| Hero gets lost | same brightness as the ground | light head, dark line, test on both backgrounds |
| Can't tell which way it runs | same on both sides | something in front, something behind |
| Arms vanish in the body | arm in front of the chest in the same tone | gap between arm and body, or a lighter glove |
| Two foes look the same | same outline, other colour | change the outline; colour is not enough |
| Pretty large, mush small | details under 2 px | paint at game size, cut every detail that blinks |
| The face is dead | brows never move | brows twice as thick, move them 3 px |
| "I know this one from somewhere" | outline or colours of a known hero | show the black shape to someone; if they say a name, start again |

## Look

1. Test sheet: cover the colour column. Is the black one still this person, and what do they hold?
2. The 24 and 32 px figures on the right: still the same hero?
3. The turnaround: lay a ruler on hat, shoulder, hem and ground. All views must touch the same lines.
4. In the real game, on the busiest background, while running. This counts most.

Score out of 10. **10:** a stranger sees the black 48 px shape for one second and can say what it is and which way it goes, and knows it again next day. **6:** clear in colour, dull in black. Mend the black shape first; colour never saves it.

The example hero is about 8.5: hat and pot read at 24 px, but the veil closes the gap to the resting arm, so that arm is lost in black.

## Works well with

- `one-look-style-guide` first, for the colours. `sprite-kit-turnarounds` for finished views in many directions.
- `pixel-anime-character` when the hero needs a real anime face. `pixel-art-by-code` or `blender-to-pixel-sprites` to make the sprites; `sprite-check-and-mend` before they go in.
- `run-jump-land-animation`, `attack-animation`, `cloth-hair-follow-through` for the moves. `boss-fight-design` when the foe is the size of a house.

Tried here: Python 3.13, numpy 2.5.3, Pillow 13.0.0; clear background and flat `#ff00ff`, two figures.
Not tried: the prompt in a real picture model, a large cast, foes with four legs or without a body.
