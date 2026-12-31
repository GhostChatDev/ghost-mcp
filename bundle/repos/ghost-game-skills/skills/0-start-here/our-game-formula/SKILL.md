---
name: our-game-formula
description: "The front door: a whole way of building learned from a finished painted game, the order of building with 'done when', words to copy and paste, and how to carry it to another kind of 2D or 3D game. Use when you start a new game, want the formula, ask 'how do I make a game like my last one', or a game has grown without being finished."
---

# The game formula

**One clear idea, one small playable room, then look, fix and repeat. The person directs, the agent builds.**
It was learned from a finished painted game. Its numbers are starting points for the next one, not laws.
H = the hero's body height, a step = 1/60 second. Fight timings: the house rules in `weight-in-every-move`.

## Three rules

1. **A second pair of eyes.** Whoever checks a piece of work did not build it.
2. **Never remove or weaken a failing check.** Fix the game.
3. **Make everything your own.** Another game may guide the feel, never names, art, levels or music.

## Ten craft lines

1. **Wind up, snap, stop, settle.** A blow gathers, strikes fast, freezes for a blink, eases back.
2. **The whole body throws the weapon.** Feet, hips, chest, arms; the tip arrives last.
3. **One hit, many voices, one instant.** Freeze, shake, flash, star, number and crack all say "got you" together.
4. **Nothing pops and nothing is dead still.** Moves melt into each other; heads, cloth and weapons arrive late.
5. **Draw what really happened.** The trail follows the true blade, feet grip the true ground, the whoosh meets the true hit.
6. **Every element is its own creature.** Own colours, own shape, own way of falling.
7. **Paint colour and light apart.** One painted world then lives through morning, evening and moonlight.
8. **The hero is never lost.** Dark line, light line, rim light, a calmer world behind.
9. **Hard but fair.** Every attack warns by shape and sound and says three things before it hurts: **who** (a sign over the foe), **where** (its path and a ring where it lands), **when**
   (the ring closes). When it hits or misses, the warning is gone and ONE strong mark tells which. A timed press is rewarded; simply holding guard is safe.
10. **Make it, film it, measure it, mend it.** Robots play it, numbers catch glitches, fresh eyes give the mark.

## Order of building

Do one step at a time. A step is about 400 changed code lines (pictures and data not counted) and ends playable, tested and filmed.

| Step | Do | Done when |
|---|---|---|
| 1 Idea | Who the hero is, what they act with, what the player should feel, in one line | name, hero, tool and feeling stand in GAME.md |
| 2 Story on paper | Rooms in a table: what happens, minutes, its own trick, foes. No building | `check_plan.py` says PASS and the person says yes to the table |
| 3 Gray boxes | Move and hit with boxes only. Set screen shape, controls and fight rules now | the person plays and says "one more" |
| 4 One room in full beauty | Final art (2D: painted by code first, `ink-and-paint-figures`, `painted-figures-by-code`, `painted-places-and-sound`, then `bake-sprites-from-code`), sound and foe in room one. Then room two the same way | room two, judged by someone else, is as good as room one |
| 5 Look | Film every move the same way (same seed, place, camera) and look step by step | every new move, foe and room got a mark of 7 of 10 or more |
| 6 Fix the worst | Mend the weakest mark, film again, put before above after | 9, or two rounds gain less than 0.3 and you tried 2 other ideas side by side |
| 7 Robots | One command loads everything and runs all checks; a robot plays the story with real key presses | the log is clean, the robot finishes, no check was made softer |
| 8 Phone and people | Play on the real phone; 3 friends play without help | they finish the 10 minutes and you wrote down what they did not get |

**Repeat 4 to 6 for every new room, 7 after every step, 8 after every big step.** Bosses are a step of their own.
Bugs before new things. After every job: run it, look, fix. For bigger ideas list up to 3 and ask.

## A small game in one go

Somebody wants one level now, not eight steps? Then the same order in small, and these seven before you say "finished". The first five are what fresh judges missed most.

1. **Something new every 10 to 15 seconds.** Write the level as a list first: second, what is new, where it is shown without danger, where it is mixed with the old. A minute of the same
   gap and the same foe is ten seconds of game. Rising: the last quarter uses everything, then a calm end.
2. **Own letters, title and HUD:** `menus-with-taste` (one command gets a free typeface with its licence). Never
   build letters from strokes in code: judges found them worse than the engine's own. No typeface to be had? Keep the engine's. No words over the picture's main thing. Lives and counters are things from this world.
3. **Teach every key where it is first needed**, one short line with the button of this device, beside the thing it is for, before it can hurt. He failed there? Show it again.
4. **Warnings say who, where, when** (craft line 9), and a blow of the hero is felt: freeze, bend, spark (`feel-tricks`, `hit-sparks-and-dust`).
5. **Hero and foes large and clear:** the hero at least a tenth of the picture's height on a phone, darkest and lightest colours kept for them, no busy clouds behind.
6. **Measure:** `feel-playtest` has a script that says in seconds how he answers and jumps. Godot, side view or from above: no `MEND` left.
7. **A robot finishes it, and standing still does not** (`robot.gd` in `feel-playtest`, Godot, side view or from above; it also names the place where it falls most). Then film it (`film-look-improve`) and look at eight moments as pictures.

Tried: the same AI (Claude Sonnet 5.6) built "one level of 60 seconds" in Godot with this pack and without. Two judges who did not know which was which gave 39 and 40 of 50 with it, 29 and 32
without. Measured jumping was equally good in both; the pack won by hero, place, letters and wanting to play. Built once more with points 1, 4, 6 and 7 of this list, the level had better warnings, more
that is new and a better ending, and still lost narrowly to the first one (35 and 35 against 38 and 37): letters drawn by code, and the lantern was never taught. Points 2 and 3 now say so; not
tried again since.

**Seen from above** (a town, a garden, a cellar), seven more:

1. **Time passes in the light, by what is done, not only by the clock.** Every delivery moves the sky a step from blue to rose to gold, so also a quick player gets the morning, and a golden one, not grey. The most praised thing of all.
   A danger that comes nearer (storm, flood) is in the world too: shadow of clouds, bent grass, first drops, darker each time. A bar at the top alone is only a number.
2. **Somebody takes it.** At a goal a door opens, a person stands in the light and says two words. Judges called this the best moment of the story; a tick in a corner is none.
3. **Only goals glow.** Every other window is dark, lamps are pools of light on the ground and not white dots. Signs at the edge of the picture: two that point the same way become one, the nearest is larger, none lies on the title.
   By day the same with colour: what is looked for never lies on its own colour (a yellow duckling in yellow flowers was lost).
4. **Nothing tall in front of a goal or of the hero.** Two hero widths free of lamps, stalls and trees round every door and where a foe leaps; what stands before the hero is drawn half see-through.
5. **No empty stretch, no copied house.** Every screen has one thing to remember (a fountain, washing on a line, a well), lanes are narrower than a third of the picture, the start place is the finest house of all.
6. **Words never lie on words.** The title on its own panel, clear of the shop's sign; it goes away at once, not as a dark ghost. End words stand beside the place that has changed and never over the hero. What runs out (warmth, breath) has a large bar with its name.
7. **Long enough: let `robot.gd above` play before you draw anything.** A machine that knows the way needs about two thirds of the time a person does. For 90 seconds it should need 60; it needs 38? Move the goals apart now. "A person will be slower" is no answer.

Tried with "Night Bakery", seen from above, by the same AI; judges did not know which was which, saw eight pictures each and played nothing. With this pack 37 and 38 of 50, without 32 and 32. Then two more games with
a first version of these rules, each against the first one: 35.75 on average for both sides, three of four judges liked the new ones better. So the rules cured what they name (empty streets, small bar, morning that never
came) and did not lift the marks: a title over the shop's sign, lamps like dots and windows that glow for nothing came instead. Points 2, 3 and 6 are from that round.
Then all seven in another kind of place, "Five Ducklings", a garden by day: two games with this pack got 36 and 35, 38 and 36, the one without 29 and 28, 31 and 30; all four judges took the ones with it, for larger
figures, a charge one can see on the ground and one hand in everything. (Luck helped a little: no picture of the game without showed a goose charging, though it has that too.) A robot needed 49 and 74 s with the pack, 61 without.
The storm in the world, the duckling on yellow flowers and the hero under the end words are what judges still missed; the lines about them are new.

![Built with this pack: Night Bakery (night, a cat scared by the stamp, morning) and Five Ducklings (a goose's charge, the beds, all home)](from-above.jpg)

## Which tool does each step

The name in the table is the tool's name over MCP, and the same word in a terminal (last row). Ask the Director `next_step` whenever unsure.

| Step | Nerin Director | Comet Kit | Remi Studio | Ghost Game Skills |
|---|---|---|---|---|
| 1 Idea | `start_game` | | | `recommend_skills` |
| 2 Story | `check_plan` | | | `get_skill` |
| 3 Gray boxes | `next_step` | | `studio op=new`, `game op=start`, `test op=run` | `add_feel_tricks` |
| 4 One room | `hand_in` | `make_hero`, `make_sheet`, `make_sound` | `scene op=edit` | `add_tool` |
| 5 Look | `save_mark` | `look` | `look op=move`, `look op=scene` | `get_skill` |
| 6 Fix the worst | `next_step` | `change_part` | `look op=compare` | `recommend_skills` |
| 7 Robots | `hand_in` | | `test op=run`, `test op=playtest` | `check_game` |
| 8 Phone and people | `person_says`, `player_numbers` | | `project op=export` | `get_skill` |
| In a terminal | `node studio.mjs TOOL '{json}'` | `node studio.mjs TOOL '{json}'` | `node tools/godot/cli.mjs TOOL op=X` | `node studio.mjs TOOL '{json}'` |

## Run it

```
python3 scripts/new_plan.py my-game --name "Soup Road" --kind 2d-action --hero "Bo" --tool "a long ladle" \
  --feel "quick and warm, one swing clears the way" \
  --room "Yard|2|learn to walk and swing|a gate that opens when struck|1 pot crab" \
  --room "Steam Stairs|3|climb to the roof|steam lifts you when you stir it|2 pot crabs"
python3 scripts/check_plan.py my-game
```

It writes `GAME.md` (the one order of work), `ROOMS.md`, `numbers.json` and `CHECKLIST.md` (10-minute game first, with a
table for the marks). Files that exist are kept. A `GAME.md` of another shape fails until it has these lines.
Kinds: 2d-action, turns-rpg, run-shoot, castle, runner, duel, 3d-action, 3d-adventure, cozy-farm.

![The eight steps and an example plan](example.png)

## Words to copy and paste

Open [the five messages](references/words.md), fill the brackets and send one at a time. It also has what to say to change art, story, feel or sound.

## A different game from the same formula

Skills for every kind, by step:

| Step | Read |
|---|---|
| 1, 2 | `game-ideas` (no idea yet), `idea-to-game-plan`, `studio-project` |
| 3 | `prototype-fast`, `godot-2d-movement` (3D: `godot-3d-essentials`), `weight-in-every-move`, `feel-tricks`, `feel-playtest` (its script measures the jump) |
| 4 | `one-look-style-guide`, `character-design-for-games`, 2D painted only: `ink-and-paint-figures`, `painted-figures-by-code`, `bake-sprites-from-code`, `painted-places-and-sound`; then `attack-animation`, `six-elements` (powers), `game-sound-by-code`, `menus-with-taste` (title, HUD, letters) |
| 5, 6 | `film-look-improve`, `feel-playtest`, `game-feel` |
| 7 | `godot-gdscript-headless-testing` (browser: `web-game-testing`) |
| 8 | `phone-game-fit`, `performance-optimization`, `godot-export` |

Then the row of your kind. Numbers are the craft lines above.

| Kind | Stay | Change | Also read (at step) |
|---|---|---|---|
| 2D action | all ten | nothing | `combat-design` (3), `hit-sparks-and-dust` (4), `level-design` (2) |
| Monster RPG with turns | 1, 3, 4, 6, 7, 8, 10 | 2 and 5: each attack is a short staged scene. 9: show what the foe will do next, no timing needed. Room = one place plus one fight rule | `rpg` (2), `dialogue-systems` (4), `save-systems` (3) |
| Run and shoot | all ten | 2: legs run while arms aim. 9: bullets are slow enough to see and unlike the background | `platformer` (3), `camera-systems` (3), `hit-sparks-and-dust` (4) |
| Castle (joined rooms) | all ten | a room's trick is often a new power that opens old doors; save and map from step 3 | `level-design` (2), `godot-tilemap` (3), `tiles-and-room-art` (4), `save-systems` (3) |
| Runner | 3, 4, 5, 7, 8, 9, 10 | 1 and 2 shrink to jump, duck and one swipe. A "room" is a stretch with its own trick; the robot runs many seeds | `procedural-gen` (3), `physics-tuning` (3) |
| Duel | all ten | few rooms, deep foes: the foe's phrases are the content. Rule bots prove the balance | `painted-duel` (3), `combat-design` (2), `boss-fight-design` (4), `game-ai` (3) |
| 3D action | 1 to 4, 6, 9, 10 | 5, 7, 8 need 3D tools. See [3D](references/in-3d.md). Not proven in a finished game | `blender-python-models` (4), `blender-rig-and-moves` (4), `godot-3d-models-in-game` (4), `camera-systems` (3) |
| 3D adventure | 4, 6, 7, 8, 10 | fights are rare, places carry the story; 9 becomes "never stuck". Same 3D page, not proven | `level-design` (2), `dialogue-systems` (4), `blender-materials-and-light` (4) |
| Cozy farm | 3, 4, 5, 7, 8, 10 | hits become tool work (one swing, sound, puff). 9 becomes kind: nothing is lost. A "room" is a day or a place | `survival-crafting` (2), `godot-tilemap` (3), `game-ui-ux` (4), `save-systems` (3) |

The duel bot and damage numbers fit fights only. For turns, runners and farms, write rule players that play your own rules.

## Go deeper

- The pieces joined and running: `painted-duel`, `duel/painted.gd` (duel rules, posed figures, painted room, one element).
- [What goes wrong](references/what-goes-wrong.md) and how to avoid it. Read it before step 1.
- [Proving it](references/proving.md): the film tool, motion rules, the story robot, duel bots, budgets, with exact numbers.
- [3D with Godot](references/in-3d.md).

## Check

`python3 scripts/check_plan.py GAME_FOLDER` ends in PASS or FAIL. FAIL: no hero tool, no one-line feeling (or over 20 words),
a room without its own trick or sharing one, rooms or first game over 10 minutes, or an empty name.
The skill's own check is `python3 scripts/test_plan.py` (PASS or FAIL). `python3 scripts/make_picture.py` redraws the picture.

**Unproven:** the plan check sees that a plan is complete and small, not that it is fun. Built and compared so far: side-view action and one small
game seen from above, both in Godot. Other kinds have not been tried. Passing robots do not prove fun or beauty.
