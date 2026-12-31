---
name: one-look-style-guide
description: "One page that keeps all art of a game in one look: colours with jobs, shapes, line, light, texture, sizes, never. A script draws the page and checks a folder of pictures against it. Use when art looks mixed or thrown together, when you need a colour palette or style guide, before making many pictures, or to check AI pictures for the right colours."
---

# One look: the style page

At the end you have `style_page.png` (one page a person understands in a minute), `style.json` and the palette as `palette.json`, `.hex` and `.gpl` (GIMP and most pixel editors open it).
And a checker: it paints every pixel that breaks the page in pink and says what to mend.

![The page of an example game](example.png)

## Do it

Needs Python 3.10 or newer, numpy, and Pillow 10.1 or newer. Commands run in this skill's folder.

1. **Get a start:** `python3 scripts/style_page.py demo OUT`. Copy `OUT/style.json` into the game as `art/style.json`.
2. **Write the feeling as one sentence with one thing that breaks the rule.** "Cold blue night, one warm thing that somebody left for you." The thing that breaks it is your loud colour.
3. **Fill the ramps.** A ramp is one material from dark to light. The page needs these steps:

| Ramp | Steps | Job |
|---|---|---|
| line | 1 | darkest colour, line round things |
| far | 4 | sky, hills, cloth. The big colour, 70 % of the screen |
| world, grow | 4 + 4 | stone and moss, or metal and rust. 25 % |
| hero | 3 | the hero's biggest part, letters |
| skin | 2 | faces, hands |
| loud | 3 | light and things to take |
| danger | 2 | what hurts, nothing else. hero, skin, loud and danger together 5 % |

   That makes 23 colours. For fewer, let one colour stand in two ramps (12 is the least). Step to step: 8 or more lighter (of 100), shadows a little bluer, lights a little yellower.
4. **Shapes:** pick one form each for "helps you", "carries you" and "hurts you", and keep the third one away from everything harmless.
5. **Line, light, texture in one sentence each, with numbers.** "1 px, darkest colour, all round." "From the top left. Light edge 1 px, shadow a quarter of the shape."
6. **Sizes in game pixels:** hero first, then foe, door, things, tile. Good start for a side view of 640 x 360: hero 48, tile 32, door 72 (1.5 heroes).
7. **Never:** five lines at most, each one a mistake you really saw.
8. **Draw it:** `python3 scripts/style_page.py page art/style.json OUT [hero.png]`. It measures the palette too and says `mend` where it fails: steps too close, hero not 25 lighter or darker than the ground, danger and loud too alike for colour-blind eyes.
9. **Check every batch:** `python3 scripts/style_check.py check art/style.json art/sprites board.png`. Exit 1 means something breaks the page. The first word of the file name is what it is: `foe_walk.png` is measured as a foe, and only names in `only_in` may use danger colours.
10. **Changing the page** is allowed, quietly drifting away is not: change `style.json`, draw it again, run the check over all old art, mend what falls out.

**Small example.** A red honey pot came in. The checker said `63% in 'danger' colours, allowed only in: foe, trap, hit`. Nobody would have picked it up. With the loud ramp instead of the red one it was right, in one minute.

**For an AI picture model:** give it `style_page.png` as a reference picture if it takes one, and write the hex colours, the light, the line and the never list into every prompt, always the same words. Then shrink with nearest to the true size, snap to the palette (`sprite-check-and-mend`) and check. The model's own word is no proof.

**Painted art instead of pixels:** set `"kind": "painted"`. Then colours near the palette count as right (0.06 in Oklab), and 5 % may lie outside.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It looks like three games" | pixel sizes or lines differ | one size, one line; checker line `drawn 2 x too big` |
| "Where am I?" | hero as light as the ground | change light and dark first, the hue later |
| Everything shouts | loud colour on walls and grass | loud only on light and things to take, under 5 % |
| Muddy, dirty colours | shadows are the same colour plus black | turn shadows toward blue, not toward black |
| Red mushrooms, red foes, red coins | danger has no colour of its own | one ramp for danger, nowhere else |
| Flat, like a sticker | light from another side in each picture | light edge on the same side everywhere |
| Neat page, but nobody follows it | too long, only words | one page, right beside wrong, a check that runs |

## Look

1. Open `style_page.png`. Cover the words: does the key picture alone tell the feeling?
2. The grey copy: find hero, danger and way out in two seconds each.
3. Shrink a real screenshot of the game to 200 px wide and lay it beside the page. Same game?
4. Open the board of the checker. Pink spots are wrong pixels; `look` lines are guesses (light side), so look yourself.

Score out of 10. **10:** a stranger sorts your pictures from others without a mistake, the check is clean, and the page has no line anybody asks about. **6:** colours fit but sizes and lines do not. Mend the weakest line of the page first, then draw it and look again.

The example page is about 9: the scene lives, but the door is only a block.

## Works well with

- `character-design-for-games` and `tiles-and-room-art`: the second one takes this `style.json` as its colours.
- `sprite-check-and-mend` to snap colours, `pixel-art-by-code` to draw in the ramps, `game-asset-pack` when others get the art.
- `create-game-assets` for the whole plan of a batch, prompts and rights. This skill gives it the page with numbers.
- `godot-2d-light-and-mood`: light in the engine must agree with the painted light.

Tried here: Python 3.13, numpy 2.5.3, Pillow 13.0.0; a night palette (clean) and a noon palette (the script found three real faults), 4 good and 6 spoiled pictures.
Not tried: `"kind": "painted"` on real paintings, prompts in a picture model, art made by several people.
