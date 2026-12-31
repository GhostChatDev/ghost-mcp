# Trial game: judged and fixed (fresh judge, no film, no run)

Marks come from reading game.gd and record.gd only. I could not run it and saw no film.

Marks before: Answer 4, Weight 2, Fair 4, Feet 6, Reads 7, Again 4.
Weight: the 6 px blade shows 6 steps in 46, no stop, no knockback, foe never reacts. Jump fires only on the
exact press step. No foe attack, so nothing unfair but nothing warns.

## Problems, worst first

1. Weight: no blow table, no hit stop, no knockback, foe never reacts (card 3, hit stop). This is the one thing.
2. Answer: no coyote time, no jump buffer, no hit buffer, so presses get lost (cards 1 and 2).
3. Jump floaty: same gravity up and down, no small hop from a tap (cards 5 and 6).
4. Feet: hero stops at the step wall; no run by distance, but no slide.
5. Reads: 3 hp shown as nothing; pips added in _draw.

## Card picked and why

Card 3, hit stop, from references/hit.md, because the judge marks Weight lowest and the player's words ("hits feel like air")
are that card's words. `hitstop_steps("middle")` gives 4 steps, then card 2 lets the hit press be 8 steps early, and
card 1/2 `can_jump` covers jump. Same level, same foe, same step(inp) and names; only added helpers.

## Where the cards were unclear, missing, or I guessed

- `tricks_hit.gd` has no function to apply a hit to a foe and start a hit stop; I wired card 3 by hand.
- `knockback_velocity` returns pixels a second, game.gd had no speed unit; I guessed a rate of 120 and decay 40 a step.
- `shake_offset` has no "how many steps" helper; I guessed 8 steps and 6 px, not from any card.
- hit.md says my blow numbers are "7, 3, 4, 12" for middle; MOTION.md says 7, 3, 4, 12 for middle. They agree, but
  game.gd's old swing was 46 steps long, so I read the old 45 as a mistake, not a rule.
- Fair and Feet: the game has no foe attack, so cards 9, 10 and 14 cannot be used. jump.md card 1 says
  "set the count high when a jump starts"; it does not say how high. I used 999.
- jump.md card 6 with card 2: covered (cut once when the button is not held), good.
- No card says how a foe with hp shows its health; card 13 is the hero's bar only. I guessed pips.
- record.gd reads pos, swing, foe_x, foe_hp, freeze, flash, sounds; all kept. `foe_push` is kept but unused by it.