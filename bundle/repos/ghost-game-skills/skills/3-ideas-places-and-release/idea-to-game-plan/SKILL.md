---
name: idea-to-game-plan
description: "Turns one sentence about a game into a plan on one page that can really be finished: first room, art list, order of work. Use when you say \"I have an idea for a game\", \"where do I start\", \"how long will it take\", \"make a plan\" or when a project has grown too big. Also says how it should feel, what you do every 3 seconds and what is cut."
---

# From an idea to a game plan

At the end you have one page (picture and text) that says what the game is, what it is not, and what can be played after each step.
A script has checked that the hours are enough and that the first room needs the idea.

## Do it

1. **Take the sentence as it is.** Do not improve it yet. Underline the word that moves something: in "a bell-maker's daughter climbs a silent mountain and hangs bells whose ringing wakes the wind" it is *ringing wakes the wind*. That is the idea. The rest is dress.
2. **Ask at most 3 questions,** and only those whose answer changes the plan. Write beside each what you do if nobody answers, then go on without waiting. Good ones: phone or computer first? How many hours a week do you have? May the hero die? Never ask what you can decide and change later (names, colours, engine details).
3. **The feeling in ten words,** from the hero's side. "Small and brave, high up, then the wind carries me." Not "an emotional journey". Read it before every decision: does this make the feeling stronger?
4. **Three clocks.** If one of them is empty, there is a hole in the game.

   | Every | The question | Example |
   |---|---|---|
   | 3 seconds | What does the thumb do? Verbs only. | jump, strike a bell, ride its wind |
   | 3 minutes | What do I want, and what is different afterwards? | find a place for a bell, clear it of foes, hang it, a new way opens |
   | 30 minutes | What do I tell somebody at dinner? | three bells wake one side of the mountain, its keeper falls, the wind can now do one thing more |

5. **At most 3 verbs at the start.** A fourth one must replace one, or come after an hour of play.
6. **Draw the first room as text** (`#` solid, `P` start, `E` exit, `B` the thing of the idea, `f` foe, `^` hurts; one letter is one body height, 32 x 12 fills one screen). The rule: **the exit can be reached with the idea and can't be reached without it.** No words on the screen. The first danger is one the hero survives.
7. **Cut before you build.** Write at least 5 things that will not be in this game. The usual ones: shop, second hero, online, levels made by chance, crafting, talking to everybody, day and night. A cut thing isn't bad, it waits for the next game.
8. **Art list with counts.** Say pictures, not "graphics". Start values for one side-view game with plain drawn sprites, checked and mended included:

   | What | How many pictures | Minutes each |
   |---|---|---|
   | Hero: stand 4, run 8, jump 4, fall 2, strike 8, hurt 2, special 10 | 38 | 13 |
   | A small foe: walk 4, sign 2, blow 2, falls 2 | 10 | 10 |
   | A boss, gray body from parts | 18 | 14 |
   | Tiles for one place | 24 | 8 |
   | Background, 4 layers | 4 | 60 |

   Do the first three pictures, take the time, and put your own minutes in.
9. **Order of work: after every step there is something to play.** Hero in gray boxes (at most 8 hours), then the idea, then other people try it, then one foe, then a small whole game with an end, and only then real art. Put `may_go` on everything without which the game is still whole.
10. **Add 30 % to the sum** for what nobody thought of. If the hours don't fit, take things away. Never plan more hours a week than you had last week.
11. **Run the check** and show the page to the person:

    ```
    python3 scripts/plan_page.py demo OUT_FOLDER
    python3 scripts/plan_page.py check OUT_FOLDER/plan.json OUT_FOLDER
    ```

    Change `plan.json`, not the script. It writes `plan.png` (see `example.png`) and `plan.md`. It finds: too many hours and what to cut, art before the fun test, steps with nothing to play, a room that teaches nothing, art lists that don't fit, too many questions.
12. **After every step, look at the page again.** Write the real hours beside the planned ones. If two steps in a row took over 1.5 times the plan, cut one `may_go` today, not at the end.

## A small whole example

"I want a game about a girl and bells."

- **Sentence:** A bell-maker's daughter climbs a silent mountain and hangs bells whose ringing wakes the wind.
- **First room:** a step, three spikes, one foe, one bell, a wall of 7 body heights. The hero jumps 2. The bell's wind lifts 7. So you must strike the bell.
- **Work:** 107 hours, with reserve 139. There are 14 weeks with 10 hours each, 140 hours. It fits by one hour, and the "second side" (12 hours) may go if something breaks.
- **Not in it:** shop, second hero, weather by the clock, villagers, map, levels by chance.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "It has crafting, fishing, romance and bosses" | a list of parts, no idea | ask which one makes the others needless, cut the rest |
| After 3 months nothing can be played | layers built one by one (all code, all art) | every step ends with a build somebody can open |
| Beautiful hero, boring game | art before the fun test | boxes until three people play a second time without being asked |
| The first room is a text about buttons | the room doesn't need the idea | step 6: exit only with the idea |
| "Nearly done" for weeks | no list of what is cut, no hours | the page, and a date when it goes out as it is |
| The person feels interrogated | ten questions before anything is there | 3 questions with your own answer beside them |
| The plan is 20 pages | nobody will read it twice | one page. Detail goes to `game-docs` when it is built |

## Look

- Look at `plan.png` from two metres away: can you say what the hero does? The first room must tell it without the text.
- Follow the path in the room with your finger, once with the idea, once without it.
- The bars of the work: the first one is short, test comes before art, no bar is longer than a quarter of all.
- After step 2 of the work, put a picture of the gray room beside the plan. Still the same game?

Score out of 10: 2 each for a feeling you can repeat by heart, three clocks without a hole, a room that teaches without words, hours that fit with reserve, a cut list that hurts a little. A 10: somebody reads the page in one minute and says "when can I play it?" Mend the lowest one, then look again.

## Works well with

`game-ideas` when there is no sentence yet, `prototype-fast` for the one-question test, `one-look-style-guide` before the art step, `combat-design` and `boss-fight-design` for fights, `phone-game-fit` if the answer was "phone", `level-design` for the rooms after the first, `game-docs` for longer notes, `game-loop` to build it all in one go, `studio-project` for gates, GAME.md and BOARD.md.

Tried: the script with Python 3.13 and Pillow 13. Our plan passes, four spoiled copies are caught. The room check looks only at distances and at the free way above the bell, so play the room too.
Not tried: "Nine Quiet Bells" was never built. Hours and minutes are starting guesses, not measured with a person who draws by hand.
