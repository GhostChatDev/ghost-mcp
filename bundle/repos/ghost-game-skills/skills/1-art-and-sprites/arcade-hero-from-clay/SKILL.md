---
name: arcade-hero-from-clay
description: "Draws a big detailed pixel hero in the look of 90s arcade games, step by step: a body as clay, trousers, coat, scarf, steel, hair and weapon each as its own part, then light, then pixels by a rule, then the face by hand. Gives front, side, back, colour variants and new poses from one file. Use when somebody wants a cool detailed fighter or swordsman, a coat that waves, 'like an old arcade game', 'draw this step by step', or a hero that looks better than flat pixel art."
---
# An arcade hero, from clay to pixels

Nobody paints 14,000 pixels well one by one. So the hero is **built as a body and dressed**, a lamp shines on him, a rule turns the light into few
colours, and only the face is set by hand. Everything is code: change a number and he stands anew.

![The eight steps, a second hero from the same parts, and a new pose](example.png)

## Try it

Python 3.13 with Blender as a module (`blender-python-models`, step 1, says how to get it), numpy, Pillow. In this skill's folder:

```bash
python3.13 scripts/arcade.py steps scripts/wanderer.py OUT              # every step side by side, about a minute
python3.13 scripts/arcade.py make  scripts/wanderer.py OUT              # hero.png (real size), hero_big.png, face_big.png: 25 seconds
python3.13 scripts/arcade.py make  scripts/wanderer.py OUT upto=coat    # only as far as a step: use this while you work
python3.13 scripts/arcade.py make  scripts/wanderer.py OUT view=back    # front, side, back, other
python3.13 scripts/arcade.py sheet scripts/wanderer.py OUT              # all colours, side and back
python3.13 scripts/arcade.py make  scripts/huntress.py OUT              # a second hero out of the same parts
```

| File | What it is |
|---|---|
| `scripts/clay.py` | the forms: `ball`, `bone`, `box`, `melt` (join softly), `carve` (take away), `lock` (a strand of hair or cloth) |
| `scripts/arcade.py` | cloth (`ridges`, `noise`, `shell`), light, pixels, the commands |
| `scripts/wanderer.py` | the sword hero in eight steps. **Read this one, copy it for your own** |
| `scripts/huntress.py` | shows how little a new hero needs: own skeleton numbers, two new parts, one new list of colours |

## Step by step

Do them in this order and LOOK after each (`upto=`). A mistake in step 1 can't be hidden by a buckle in step 6.

0. **One line about the person**, with one loud thing: "a wanderer with a torn night-blue coat, and a red scarf that always blows to one side".
1. **Body.** `STAND` holds the points: shoulder, elbow, wrist, fist, hip, knee, ankle, toe, in metres, he looks to -y. Heroic proportions: 1.85 m, the head
   is 1/7.5 of it, the shoulders are 3 heads wide, the waist 2/3 of the shoulders. Weight on one leg, shoulders tilted against the hips, the arms at different heights, feet
   wider than the shoulders. Stand him so that air shows between arm and body: he must be clear in plain black.
2. **Legs.** Trousers are the same leg, 2 cm thicker: `leg(q, s, 0.022)`. Folds only where cloth gathers: hip, knee, ankle (`ridges`). Boots, three straps, knee plates in layers.
3. **Chest.** Shirt 1.2 cm over the body, one strap across, two belts at different angles, one pouch on one side.
4. **Coat.** A `shell` 3.4 cm out, cut open ahead. The tails get wider downwards, seven big folds and thirteen small, a torn hem from random points, four long rips,
   and a **lining in another colour** inside: it makes the dark coat readable.
5. **Scarf.** The one loud colour, right under the face. Its ends blow to one side, and the hair later goes the same way.
6. **Steel** on ONE shoulder and the forearms. Left and right must differ, else he looks like a paper doll.
7. **Head and hair.** The head has its own room (`in_head`), turned to the enemy, chin a little down. Hair is 40 to 50 strands (`strand`), all with the wind, five fall over the brow.
8. **Weapon.** `outline` makes a blade from a flat line, `rod` a shaft. Both hang on the fist and its grip, so they follow every pose.

Then by themselves:

- **Light:** a sun from the upper left with real shadows, a weak rim light from behind on the right, darkness in corners.
- **Pixels:** each belongs to one part and takes one tone of that part's ramp (5 or 6 colours, dark to light). A dark line comes only where one part lies in front of another.
  Steel gets bands, leather a shine, single stray pixels go.
- **Face by hand:** `FACE` in the hero's file, one letter = one pixel, set where the nose is.

## Look and mend

Open `hero.png` at real size, `hero_big.png` and `face_big.png`. Give each a mark out of 10, mend the weakest, build again.

| What you see | What to change |
|---|---|
| He is a dark lump | outline first: arms away from the body. Then `GAIN` of the dark materials up by 0.05 to 0.12, or a lighter lining |
| Boots and trousers melt into the coat | different hue, not only brightness: warm boots under a cold coat; `leather_dark` and `trousers` up in `GAIN` |
| The face is dark or dirty | under a hood or thick hair the light doesn't reach it: set the WHOLE face by hand, skin in three tones (see `huntress.py`) |
| He squints | both eyes the same order: white, pupil, iris. One light pixel, always on the lamp's side |
| "Nothing of it lies in its box" | the part is outside the space it is looked for in: widen `low` and `high`, or the limb is too short for it |
| Holes, or a thin part breaks up | a smaller `step` (0.003 to 0.004) for that part only |
| The weapon leaves the picture | a taller `FRAME`, and `high` in the same proportion, so that a pixel stays the same size |

## Your own hero

1. Copy `huntress.py`. Change `STAND`, then `torso`: **all clothes follow the body by themselves.**
2. Swap one or two steps in `STEPS` (hood for hair, spear for sword). Leave out what he doesn't need.
3. New ramps in `PALETTES`: shadows go to blue or violet, lights to yellow. Three hues in all: a big quiet one, a second, one loud.
4. New rows in `FACE`.
5. Own name, own clothes, own story. Games the person names are a feeling: never rebuild their figures.

## Poses and moves

`POSES` changes only the points that move; `pose=raise` and `pose=point` are examples. For a cut: ready, strike, follow-through as three poses first, judge them in black, then the
frames between (`attack-animation`). Every frame is built anew, 25 seconds each, so plan 6 to 12 frames, not 60.

## Tried, and not

Tried on 27 December 2026 with Blender 5.3.1: both heroes from the front, the Wanderer's eight steps, the raised arm. Coat tails and scarf ends do **not** follow the legs yet: for
running or jumping bend them yourself in `tails` and `ends` (`cloth-hair-follow-through`). Whole animations and heights other than 226 with the hand-set face were not tried.
The Wanderer is the person's own hero, made in Remi Studio: use his parts, not him, unless the game is theirs.
