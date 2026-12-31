---
name: game-ideas
description: "Finds a game idea that is your own and tests it in one hour. Has 60 fresh ideas in one line each (phone, action, story, puzzle, with a friend, strange) and 60 twists for fights, places and foes. Use when you say \"what game should I make\", \"give me ideas\", \"surprise me\", \"my game is like all the others\" or \"it needs something special\"."
---

# Game ideas

At the end you have one idea in one sentence, a gray room in which it was tried with and without the idea, and a yes or no.
The lists: [60 ideas](references/60-ideas.md) and [60 twists](references/60-twists.md), 20 each for fights, places and foes.

## Do it

1. **Ask one thing only,** and only if the person said nothing at all: "What did you do last week that you could talk about for an hour?" A job, a hobby, a street, a grandmother's kitchen. Real things you know beat dragons you don't.
2. **Get ten raw lines in ten minutes.** Use two or three of these six ways, don't judge yet:

   | Way | How | Example |
   |---|---|---|
   | Two things that never met | one from your life, one from a dream; ask what the first *does* to the second | tax office + ghosts: work out what they still owe, in years, in apologies |
   | One rule turned round | take a rule all games of a kind share and say the opposite | you protect what others would fight |
   | A limit as a gift | take something away for good: one room, one button, no words | nobody can be hurt from the front |
   | A job | what does this person fear, repeat, know by touch? | piano tuner in a house full of sleepers |
   | A place | what does the place *do* to people in it? | a market on ice that counts who stands on it |
   | A sound | close your eyes: what must happen after it? | a kettle just before it whistles |

3. **Stuck? Throw the dice.** Agents and people come back to the same five ideas. The dice don't:

   ```
   python3 scripts/idea_dice.py throw 42 OUT_FOLDER
   python3 scripts/idea_dice.py throw 42 OUT_FOLDER action
   ```

   Another number, other throws. Keep **one** line of each throw. Three clever things together are a mess, one clever thing and two plain ones are a game.
4. **Say each idea as a verb with a price:** "You (do), but (what it costs)." "You write the hunters' road with your feet, but you can't stand still." No verb: it is a story or a picture. No price: it is a toy. Keep the three best and give 0 to 2 points for each line:

   | Question | 2 points when |
   |---|---|
   | Do I see it in a picture? | a stranger gets it from one screenshot |
   | Does the thumb do something new? | the button does what no button did for me before |
   | Does it get deeper by itself? | I can name five rooms without a new rule |
   | Can I make it? | one room in an hour, all of it in the time there is |
   | Is it mine? | I know something about it that others don't |

   Under 6: throw again. 8 or more: test it today.
5. **Test it in one hour, with and without.** Copy `scripts/one_hour_test.gd`, a gray room in one file for Godot 4:

   | Minutes | Do |
   |---|---|
   | 0 to 5 | write down what will be *different* if the idea works, as a number: "4 of 6 hunters fall in, without it none" |
   | 5 to 35 | the idea in **one** function (`hunter_goal()`), with a switch that turns it off. Boxes only |
   | 35 to 45 | play it yourself: `godot --path . -s one_hour_test.gd`, T turns the idea on and off |
   | 45 to 50 | let the bot play both ways and look at the picture: `xvfb-run -a godot --path . --rendering-driver opengl3 -s one_hour_test.gd -- demo OUT_FOLDER` |
   | 50 to 60 | give it to somebody without a word. Yes only if he tries a second time by himself |

   Start it in a folder with a `project.godot`. An empty file with that name is enough.
6. **Search before you love it.** Search the rule in five words plus "game", and the name plus "game". Found the same rule? Turn one more thing round, or take another line. Found the same name? New name.
7. **Decide in one line:** go on (then `idea-to-game-plan`), change one thing and test once more, or put it in the drawer with one sentence about what you learned.

## What the test taught us with our own example

The idea: "Blind hunters follow your warm footprints step for step, so you write their road with your feet."
The first test said **FAIL**. Hunters without the idea ran straight at the hero and fell into the wells just as often: 6 of 6, against 5 of 6 with the idea. The footprints looked lovely and did nothing.
The mistake was in the comparison: hunters with eyes would walk round a well. With that mended it was 0 of 6 without the idea and 4 of 6 with it. Now we know what the idea really is: not the footprints, but that they are *blind*. The next rooms should be about that: water that wipes out the trail, a second person's feet, a hunter who hears.
`example.png` shows it: above without the idea, below with it, four moments of each.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "It's like that other game with a cat" | only the dress is new | turn a rule round, not the hero |
| Nice to hear, dull to play | a story idea without a verb | "You (do), but (price)" |
| Needs five minutes to explain | three ideas in one | keep the one that is left when the others are gone |
| Fun for one minute | nothing grows | name five rooms. Can't? It is a twist, put it into another game |
| The agent gives ten ideas that sound alike | the first thoughts are everybody's first thoughts | dice, or a thing only this person knows |
| "We test it later, when it has art" | fear of a no | one hour, boxes, today |

## Look

Lay the two rows of `test.png` side by side and cover the words. If a stranger can't say which row has the idea, it is too weak or too hidden.
Then look at one picture alone: do you see what the hero wants, what is dangerous, and what is special here?

Score out of 10: 2 each for seen in one picture, a new thing for the thumb, five rooms by itself, can be made, is mine. A 10: the tester hands it back and tells *you* what else one could do with it. Mend the lowest one, then test again.

## Works well with

`idea-to-game-plan` as the next step, `prototype-fast` for writing down keep or drop, `combat-design` and `boss-fight-design` for twists in fights, `phone-game-fit` for ideas 1 to 10, `real-places-with-supersplat` when the idea is a real place, `one-look-style-guide` when the answer is yes, `game-jam` to try three ideas in a weekend.

Tried: the dice with Python 3.13; the gray room with Godot 4.7.2, by a bot and with key presses sent by a script. The six ways and points are our own working method.
Not tried: the 120 lines were invented here and not searched in stores, so some may exist somewhere. None but the footprints was built, and no person has played that one yet.
