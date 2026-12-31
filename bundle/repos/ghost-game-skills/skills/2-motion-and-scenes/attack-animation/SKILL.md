---
name: attack-animation
description: "Makes sword blows and punches look strong and play fast: poses, frame timing, smears, freeze and combos. Use when an attack looks weak, slow, floaty or stiff, when a hit has no punch, for light, medium and heavy attacks, a three-hit combo, cancel windows, or to plan attack frames before anyone draws them. Comes with a script that draws the blows from one timing table as GIF and sheet and checks it."
---

# Attack animation

At the end you have one table of numbers for each blow, a moving stick fighter that shows those numbers, and a list of pictures to draw.
The table is used twice, by the rules of the game and by the pictures, so the blade touches exactly when the hit counts.

![Three blows, picture by picture](example.png)

## Do it

All numbers are steps of 1/60 second.

1. **Write the table first.** Start with these numbers for a hero, change them later:

   | | ready | strike | follow | recover | all | freeze | next blow from | dodge from |
   |---|---|---|---|---|---|---|---|---|
   | light | 4 | 3 | 3 | 8 | 18 | 2 | 8 | 10 |
   | middle | 7 | 3 | 4 | 12 | 26 | 4 | 12 | 14 |
   | heavy | 14 | 4 | 6 | 17 | 41 | 6 | none | 30 |

   **ready** cannot hit yet. **strike** can hit, its first step is the contact. **follow**: the blade runs out. **recover**: back to the stance. "next" and "dodge" count from 0 and leave the freeze out.
2. **See it move before you draw.** `python3 scripts/attack.py demo OUT` makes `attack.gif`, `attack_slow.gif`, `attack_sheet.png` and `timings.json`. Change `TIMES` and `KEYS` in `scripts/blows.py`, run again, look again. For the numbers alone: `python3 scripts/blows.py check my.json` (same form as `timings.json`).
3. **Four key poses for each blow.** Draw these, then what lies between:
   - **Wind-up:** body and blade go the other way: chest 10 to 20 degrees back, blade 150 to 180 degrees away from where it will hit. For a cut upwards he coils down instead, knees bent, blade low behind him. It is reached in the first half of "ready" and then nearly stands still. That hold is what the eye reads as strength.
   - **Contact:** arm straight, chest 15 to 30 degrees forward, front foot down, blade on the foe. One picture, never a blend.
   - **End:** 35 to 65 degrees past the contact.
   - **Out:** the arm bends, the weight stays low. The body comes back last.
4. **Fast in the middle, slow at both ends.** The blade does most of its way in the last step before the contact. Do not spread the swing evenly over the pictures. The script gets about 90 to 100 body heights a second at the tip there.
5. **Arcs.** Hand and tip go round the shoulder. Turn the arm by its angle, never move the hand in a straight line from pose to pose.
6. **The smear.** In the contact picture draw the way of the blade, not many blades: a crescent, wide at the blade, thin at its tail, at most about 120 degrees long. Nearly white, with a 1 to 2 px rim in the hero's own colour on the outside. Next pictures: 60 %, 40 %, 25 %, gone. No smear before the contact, or the hit looks late. Not along the floor. Where the smear is, the hit box is too.
7. **Freeze at the contact picture,** both fighters, on top of the table. For crowds 2, 4, 6 steps. For a duel of two, 8, 10, 12. In the same step the foe turns white, bends away from the blow, and the spark starts. Code for the freeze: `game-feel`.
8. **Cancel windows are the feel of the hero.** A new blow may start right after "strike" for a light one, a little later for a middle one. A dodge always gets him out, before half of "recover" is over. Remember a press for 12 steps, so nobody has to be exact (`input-systems`).
9. **A chain of three grows.** Down, up, big down. Each blow begins where the last one ended: the end of a cut downwards is already half the wind-up of a cut upwards. The example takes 61 steps and 12 of freeze, 1.2 seconds. Only the last one plays its whole recovery.
10. **List the pictures.** The sheet says how many steps each picture stands: 7 for light, 8 for middle, 9 for heavy. Give that list to whoever draws, or to `blender-to-pixel-sprites`.

**Small example.** A quick spear stab: ready 5, strike 3, follow 2, recover 9, freeze 2. Wind-up: hand back to the hip, chest 8 degrees back, 3 steps held. Contact: arm and spear in one line. The smear is a thin lens along the spear, not a crescent.

**Foes are slower on purpose.** 24 to 40 steps of ready for a small foe, 30 to 60 for a boss, or the player cannot answer. `boss-fight-design` has the rest.

**A duel in which both can parry is slower too.** There `combat-design` starts with 9 steps of ready for the cut, 15 for the thrust and 26 for the heavy blow: a parry needs time to see. The table above is for a quick hero among slower foes. Take one of the two and keep it in the whole game. `blows.py check` lets both pass.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It has no power" | the wind-up is missing or passes by | hold it for at least a quarter of "ready"; push the pose further back |
| "It feels late" | too many steps before the contact | cut "ready" of the light blow to 3 or 4, keep the pose, drop the way there |
| "It floats" | the swing has the same speed everywhere | contact one step after the wind-up, slow only after "end" |
| The hit comes, the picture not yet | the smear or the contact picture starts at the wrong step | contact picture = first step of "strike" |
| "I'm stuck in the attack" | no cancel window | let dodge in earlier, then the next blow |
| All blows feel the same | same freeze, same length | each weight needs a longer wind-up and a longer freeze |
| The blade goes through the floor | the arm stays straight at the lowest point | bend the elbow there, or end the swing sooner |
| Feet glide while he swings | the front foot moves on the ground | lift it 2 to 5 % of his height while it steps |

## Look

1. `attack_sheet.png`: cover the words. Can you say from each picture alone whether he is about to hit, hits, or has hit?
2. `attack.gif`: a step is shown for 20 ms because browsers do not play GIFs faster, so it runs at five sixths of the real speed. Then the slow one, a quarter of that.
3. In your game: film the blow against a foe, put wind-up, contact and end beside each other (`film-look-improve`).

Score: 2 the wind-up reads as a pose, 2 blade and foe touch in the contact picture, 2 the smear is one clean shape, 2 light and heavy are told apart without sound, 1 feet stand, 1 the chain flows without a stop. 10 = a stranger says "that hurt" at the heavy one. Mend the lowest first, then look again.

## Works well with

`feel-playtest` (its probe measures in Godot the steps from the key to the contact and how long he is stuck), `hit-sparks-and-dust`, `cloth-hair-follow-through`, `run-jump-land-animation`, `combat-design`, `boss-fight-design`, `game-feel`, `film-look-improve`, `blender-to-pixel-sprites`, `godot-sprites-from-sheet`, `game-sound-by-code`.

Tried: Python 3.13 with Pillow 13 (Pillow 10.1 is the oldest that can work); the pictures were looked at. The table, the poses and the smear are checked by the script itself.

Not tried: these numbers with players holding a controller, blows seen from above, and drawn or 3D fighters in place of the stick fighter.
