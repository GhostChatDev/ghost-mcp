---
name: pixel-anime-character
description: "Makes a tall slim pixel character with a real anime face, hair and a big open coat, 48 to 96 pixels high. Use when somebody wants an anime hero or girl, 'a real anime face', better eyes, other expressions, hair styles or clothes, says 'he looks like some dude' or 'the face looks creepy', or has an AI picture that only looks like pixel art and wants clean pixels."
---

# Anime characters in pixels

At the end you have a standing figure as PNG with a face people like, a set of expressions and hair styles that fit the same head,
and a body for the Godot kit "draw" that runs, jumps and strikes. ![Nine figures, ten faces, hair, and four faces that are wrong](example.png)

## Do it

Needs Python 3.10, numpy, Pillow. Commands run in this skill's folder.

1. **See what is there:** `python3 scripts/figure.py demo OUT`. Look at `cast.png`, `heads_right.png`, `heads_front.png`, `heads_side.png`, `heads_small.png`,
   `sizes.png`, `extras.png` and `black.png`. All grids are in [scripts/heads.txt](scripts/heads.txt): one letter = one pixel. Clothes are in [scripts/outfits.json](scripts/outfits.json).
2. **Write one line about the person** (job, mood, one big thing), then choose height, build, hair, clothes. The idea itself: `character-design-for-games`.
   Hard limit of this look: slim, head about 1/4 to 1/5 of the height, few strong colours, a calm face.
3. **Size and proportions.** The head does not grow with the body: 17 rows from 70 px on, 13 rows below that.

   | Whole height | Head with hair, rows | Heads high | Shoulders wide | Waist wide | Crotch at row | Knee | Eye wide x high |
   |---|---|---|---|---|---|---|---|
   | 48 | 13 | 3.7 | 8 | 5 | 28 | 37 | 2 x 3 |
   | 64 | 13 | 4.9 | 12 | 7 | 34 | 48 | 2 x 3 |
   | 75 | 17 | 4.4 | 14 | 8 | 41 | 56 | 4 x 4 |
   | 96 | 17 | 5.6 | 19 | 12 | 50 | 71 | 4 x 4 |

   This is the slim woman. Slim man, broad fighter, child, necks and hands: [references/proportions-and-clothes.md](references/proportions-and-clothes.md).
   In one game: woman 75, man 78, broad fighter 81, child 54.
4. **Make the figure.** Choices: `outfit` coat, robe, cape, armour, hoodie; `hair` bob, long, tail, messy, spiky, buns; `build` woman, man, broad, child;
   `look` calm, smile, laugh, angry, shout, hurt, surprised, shut, sad, cool; in the hand `item` lantern, spear, staff, sword, none; on top `add=scarf,beard,hat` (see `extras.png`).
   ```
   python3 scripts/figure.py make OUT/me.png outfit=robe hair=buns look=smile build=woman height=75 palette=my.json
   ```
   Two wishes and their commands. "A cool girl with short silver hair, a red scarf and a spear", and "a grumpy old wizard, 64 pixels":
   ```
   python3 scripts/figure.py make OUT/girl.png outfit=coat hair=bob look=cool item=spear add=scarf palette=girl.json
   python3 scripts/figure.py make OUT/wizard.png outfit=robe hair=long look=angry build=man height=64 item=staff add=beard,hat palette=wizard.json
   ```
   `girl.json`: `{"hair": "#c4c8d6", "coat": "#2c3454", "trim": "#d0303a", "eye": ["#30184a", "#7a48c0", "#d8a0ff"]}`. `wizard.json`: `{"hair": "#d8d8e0", "coat": "#4a3f8a", "trim": "#c89030"}`.
   Scarf, sash and spear ribbon take `trim`, the hat takes `coat`, collar and cuffs `light`, beard and brows `hair`. The coat brings a lantern: `item=none` leaves the hand empty.
   Something else in the hand or on the head: copy a block, see "Your own outfit" in [references/proportions-and-clothes.md](references/proportions-and-clothes.md).
   Old people: the beard brings white bushy brows and a nose. Below 70 px the small head has only calm, smile, angry, shut and bob, long, messy; the script says when it takes the nearest one.
   `my.json` needs only what is different. One colour becomes a ramp, a list is taken as it is:
   ```json
   {"hair": "#c8683c", "coat": "#4a62b0", "eye": ["#30184a", "#7a48c0", "#d8a0ff"]}
   ```
5. **The face first, the rest later.** Mend it in `heads.txt`, then `python3 scripts/figure.py heads OUT/heads.png view=right`. How a near eye of 4 x 4 is built:
   ```
   .eeee     e  lash: the darkest line of the whole face, 1 px thick, its outer end one row lower
   eWcp.     W  white, only on the outer side    c  catch light, one pixel, always in the same corner    p  dark top of the iris
   .Wpi.     i  the iris
   .Wjj.     j  its bright foot: this pixel pair makes the eye glow
   ```
   The far eye is 3 wide without white. Between the eyes 4 px of plain skin. The nose is nothing at all from the front and from three quarters. The mouth is 2 px in a
   colour only a little darker than skin, 2 rows above the chin. Blush: 1 or 2 px under the outer end of the eye.
   All rules, what each feeling changes, own hair: [references/faces.md](references/faces.md).
6. **Clothes are 2 or 3 big shapes,** no straps and pockets first: a coat that is 2 times as wide at the hem as the shoulders, open so that a dark dress shows, and one
   light part right under the chin (collar, scarf, fur). It throws the eye to the face. At most 6 materials beside skin and hair, each a ramp of 5:
   line, deep shadow, shadow, body, light. Shadows turn towards blue or violet, light towards yellow. Folds: 2 or 3 long lines per part, not more.
7. **One small light** (lantern, brooch, spark) of 3 to 6 px in the warmest colour. One, else nothing shines.
8. **Check:** `python3 scripts/figure.py check OUT/me.png` finds stray pixels, half-transparent pixels, more than 60 colours, and a figure that touches the border of its
   picture. `make` checks also that the eyes are not covered and do not touch the edge of the head. Then use your eyes, see Look.

## From the still figure to moves

**With Godot and the kit "draw"** (https://github.com/GhostChatDev/remi-2d-and-3d-studio, folder `proof/arcade/kit/draw`, guide in its chapter 40 section 7). A project from its
`side-action` start already has it. [references/keeper_body.gd](references/keeper_body.gd) is a whole body: the face as a stamp of letters, coat and scarf as chains that fly by themselves.
Copy it to `game/keeper_body.gd` in the project, then there:
```
godot --headless -s kit/draw/tools/draw.gd -- body=res://game/keeper_body.gd look=shots/run.png clips=run from=0 to=5
godot --headless -s kit/draw/tools/draw.gd -- body=res://game/keeper_body.gd out=art/keeper
```
The first shows single pictures with the black shape below, the second bakes all 25 moves of the kit into one sheet (389 pictures, 25 to 40 seconds). Your own person: change
`ramps` first, then the head with one command, then single shapes:
```
python3 scripts/figure.py body references/keeper_body.gd GAME/game/hero_hurt.gd hair=messy look=hurt palette=my.json
```
- One body has one face. Bake `hurt,ko` from a second file with `look=hurt`, and the blows from one with `look=angry`.
- The stamp stays upright when the body leans. That keeps the face clean; only a somersault needs a drawing of its own.
- A pony tail or long hair is not in the stamp: hang it on the head as a chain like `scarf` (`"on": "head"`, 5 pieces, `out` [-1, 0.5], `stiff` 0.1).

**Without Godot:** `figure.py` makes the still figure only. For a blink show `look=shut` for 6 frames (at 60 per second) every 3 to 5 seconds. For breathing move everything above the
belt 1 px down for half of a 96 frame loop. Real moves: `run-jump-land-animation`, `attack-animation`.

## Starting from a made picture

Words for a picture model. Keep the order, fill in your own person:
```text
Full body pixel art of one original character, standing, three-quarter view facing right, whole figure with feet in the picture.
Tall and slim, head one fifth of the height, calm anime face, large eyes with one catch light, very small mouth, no nose line.
WHO: a lantern keeper with silver chin-length hair, side locks in front of the ear.
CLOTHES: big open green coat to the knee, wide cream collar, plum dress, brown boots. One small lantern in the raised hand.
DRAWING: figure 75 pixels high, large visible square pixels, all of one size, hard edges, 4 flat tones for each colour, shadows turn to blue violet.
BACKGROUND: one flat grey #8f8580, no floor, no shadow. NOT: soft shading, text, a second figure, cropped feet, tiny straps.
```
Never write the name of a game, studio, film or artist. What comes back only looks like pixels: soft squares, thousands of colours. Bring it onto a real grid:
```
python3 scripts/clean_pixels.py clean made.png clean.png                    # finds the size of a square by itself and cuts out the flat ground
python3 scripts/clean_pixels.py clean made.png clean.png size=8.2 colours=32 # when the size it says is wrong, or too many colours are left
```
Then paint eyes, mouth and hands again by the rules of step 5. Models nearly always spoil exactly those.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| "She stares, she is scared" | white all round the iris, iris not touched by the lash | iris hangs from the lash, white only outside |
| "Looks like a doll" | both eyes the same, dark line all round, tiny mouth in the middle | far eye 1 px narrower, no line under the eye |
| "Stiff, asleep, dead" | flat lash, catch light in the middle, long straight mouth | outer end of the lash 1 row lower, catch light in a corner, mouth 2 px |
| "Looks old" | lines beside nose and mouth, shadow under the eyes | only blush under the eyes; shade only chin, ear and cheek edge |
| "Some dude" | thick neck, wide jaw, all the same width | neck 3 px, chin 5 px wide, waist 0.6 of the shoulders |
| Helmet instead of hair | one smooth ball with one shine | uneven fringe of 3 to 5 tips, a side lock past the chin, a shine in two pieces |
| Face gets lost | hair and skin equally bright, no light part near it | darken the hair or its line, light collar |
| Sharp large, mush at real size | details of 1 px in the clothes | bigger areas, fewer folds |

## Look

1. The head alone at 14 times, then at real size, on dark and on light ground. Cover one eye, then the other: do both look the same way?
2. All expressions beside each other at real size: can somebody who does not know the names tell calm, angry, hurt and glad apart?
3. `black.png`: person, front and the one big thing must be clear without any colour.
4. Next to the foes and on the busiest wall of the real game. Then moving.

Points out of 10: face (4), black shape (2), proportions (2), colours (1), clean pixels (1). **10:** a stranger says "I want to play that one" at real size, before you say anything.
A face under 3 of 4 is mended before anything else. The figures here are about 8: weakest are the hands (3 or 4 px without fingers), the one standing
pose with straight legs that all share, the 13 row head (four looks, one hint of a mouth), and an old face that is only beard and brows.

## Works well with

`character-design-for-games` for the idea before, `one-look-style-guide` for the colours of the whole game, `sprite-check-and-mend` and `sprite-sheet-packer` for finished
frames, `cloth-hair-follow-through` for coat and hair, `film-look-improve` to judge the moves, `godot-sprites-from-sheet`, `pixel-art-by-code` for things and effects.

Tried with Python 3.13, numpy 2.5, Pillow 13, Godot 4.7.2: every look, hair style, outfit and thing in the hand seen enlarged and at real size; all 25 moves of the kit baked into one sheet, nothing cut off,
idle, run, jump, hurt and two blows looked at. `clean_pixels.py demo`: three figures enlarged 7 to 12.6 times, blurred, with noise and JPEG dirt came back with 99.5 to 99.8 of 100 pixels the
same (no colour channel off by more than 16 of 255), and 98.9 to 99.5 exactly when the palette was given.
Not tried: the words above in a picture model, Godot below 4.7, heads larger than 20 px, an old woman, a bald head, bodies from the front, side or back (only their heads are here).
