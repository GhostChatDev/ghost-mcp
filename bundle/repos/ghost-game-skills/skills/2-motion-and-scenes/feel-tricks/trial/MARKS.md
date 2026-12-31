# Trial: marks before and after

Same button presses for both (`record.gd`). Film: `python3 trial/film.py before.json after.json out.mp4`.
The fix is by a fresh agent that did not see how the game was broken; its notes are in `FIX_NOTES.md`.

| Mark | Before | After | What was seen |
|---|---|---|---|
| Answer | 4 | 7 | The jump press at step 90, still in the air, is lost before; after, it jumps again on landing (step 95) |
| Weight | 2 | 5 | The world now stops and the foe is pushed. The film draws boxes and has no sound |
| Fair | - | - | The foe never attacks, so there is nothing to judge |
| Feet | 6 | 6 | Unchanged |
| Reads | 7 | 7 | Unchanged |
| Again | 4 | 5 | Still one foe and nothing that can go wrong |

"Before" marks are the fresh agent's, from reading the code. "After" marks are from a few film frames and
the step records. Nobody has played either game by hand. Only the owner says 10 of 10.

## What the trial changed in the skills

- Hit card 3: how to use the freeze, the push and the shake in a game loop, with numbers.
  The agent had to guess, and its push was about 2 px, too small to see. `fixed.gd` was mended after.
- Jump card 1: "set the count high" is now 999.
- Hit card 13: what a weak foe shows instead of a bar.
- `feel-playtest`: one card a round, faults with no card, and what to do without a film.
