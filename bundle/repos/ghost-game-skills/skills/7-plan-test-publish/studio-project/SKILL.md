---
name: studio-project
description: Use when a new game project starts, or when work drifts and nobody knows what comes next. Sets up the eight gates with their proof, a one page GAME.md and a BOARD.md, plus the order for art and motion, so a gray-box game is fun before any art is made.
---

# studio-project: gates, one page, one board

At the start of every task read the game's `GAME.md` and `BOARD.md`, then say three lines:
which gate we are at, what you do now, how you prove it. A wish for a later gate goes under "Later".

`python3 scripts/start.py GAME_FOLDER` puts [GAME.md](templates/GAME.md) and [BOARD.md](templates/BOARD.md)
into the game (yours are never overwritten) and tells the next agent in its AGENTS.md to read them.
Fill GAME.md from the owner's words and wait for a yes.

## Gates (✋ opens only with the owner's yes)

| Gate | What is made | Proof |
|---|---|---|
| 1 ✋ Idea | GAME.md, one page | the owner says it in one sentence |
| 2 ✋ Fun in gray | boxes, one hero, one foe, one room, no art | the owner says "one more round" |
| 3 ✋ The look | three black shapes, then one hero in one room | the owner picks |
| 4 ✋ One perfect piece | one room, 8 moves, 2 foes, 1 boss, 1 song, final | strangers want to go on |
| 5 More of it | batches of 3 | each batch beside the first piece |
| 6 Everything in | title to end | a test player gets through |
| 7 ✋ Nothing new | faults, balance, speed, phones | 5 strangers finish the start alone |
| 8 ✋ Out | page, trailer, version 1.0 | the owner presses the button |

## Rules

- One task, one gate, one pull request. No second hero before a yes to the first.
- Cut before you grow. Tests are never made softer. Old saves keep working.
- Three tries on one fault, then look for the cause anew.
- Stop and tell the owner when art comes before gate 2, or money is half used and nothing can be seen.

## Art, in this order (from gate 3)

One line (job, trouble, thing) → black shape → flat colours → light from upper left →
face → few big details → motion. A picture after each step; mend the weakest mark, at most 3 rounds.
Skills: `character-design-for-games`, `one-look-style-guide`, `attack-animation`.
One game has one look: pick it from [LOOKS.md](templates/LOOKS.md). Other games show a feeling only: names, figures, levels and music are our own.

## Motion and judging

Fix feel with `feel-tricks`. Judge with `feel-playtest`.
