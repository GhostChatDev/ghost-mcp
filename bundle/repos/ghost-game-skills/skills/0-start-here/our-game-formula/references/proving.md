# Proving it

How a finished painted game was checked, with its numbers. H = the hero's height. A step is 1/60 s.
Numbers were read from its source, not measured again for this page. Start with these and tune by watching.
Fight timings for a new game are the house rules in `weight-in-every-move`; a duel's are in `painted-duel`.

## Planning a bigger story (after the 10-minute game)

Write rooms as tables with minutes, jobs, things to make, the new verb and where it is needed. Build two finished rooms first,
then area by area; after each area the robot plays from the start. Last, the robot plays it all twice at a person's pace.
For 3 builders at once: first one small shared "ground" commit (the contract, an empty stub for every room, a missing part is
simply left out). No file belongs to two builders. A change to another's file is written down as data and one merger applies it.
Write beforehand: join order, a weight budget each, what gets cut first and what never.

## 1. The motion film

Film one move, every step, plus silhouettes, the path of hand and tip, and the same film of the version before.
Shoot until 6 calm steps follow the action (110 at most). Turn what you see into numbered sentences naming the step and the fix,
and act on the **3 gravest only**.

| Measure | Limit |
|---|---|
| Wind-up outline differs from rest and from the strike | 0.20 or more of the area |
| Held contact | 3 steps or more |
| Foot slide during a blow, read from drawn pixels | 0.10 H at most (walking: 0.02 H). A headless pose check holds planted feet to 0.01 H |
| Effects cover at the hit | hero 35% at most, weapon 60% |
| Trail ends near the tip | within 0.18 H |
| Sounds at the hit | 2 or more |

The film tool is real work: each game needs its own stage and a hero that reports its hand, tip and feet. Plan a step for it.

## 2. Motion rules without a screen

Play every move on a flat floor, sample hands, feet, head and tip each step, and flag: sliding planted foot, a pop (one step far
larger than its neighbours), a dead stop with no settle, a hurt that does not move by the second step, a foe warning under 10 steps.
Store known breaks with today's value and a reason. Fail if something new breaks, one gets worse (over 1.15x + 2), a mended
one is still listed, or the list grows. Add this while the game is small.

## 3. Every move against every interruption

Run each move alone and cut off by the others at steps 6, 16 and 30. Check each step that the weapon hides no eye or mouth
outside the contact, and that nothing turns more than about 25 degrees in one step. Count what fails; the count may only fall.

## 4. One command

Import, load every script and scene once, run every test with a fixed 60 steps a second, in parallel. Red on a script error, a
parse error, a FAIL line, a timeout, a bad exit code, **or a missing "RESULT: PASS" line**. Zero checks is a fail. The engine can
exit 0 after a script error, so read the log. Keep completeness checks: every setting does something, every foe blow has its
pictures, every new ability has a sound. Each fixed bug gets a check that replays it.

## 5. A robot plays the story

It acts only through key presses (it may read the game's state to decide). Profiles: good, clumsy (waits 90 steps at each new
beat), timid. It saves, leaves, loads and checks nothing is lost or happens twice. No new event for 6000 steps: dump the state
and stop. It proves the game can be finished and how long that takes at least. It does not prove fun or fair difficulty.

## 6. Duel balance by rule players

Four players: only strikes, only guards, presses at random, and a "watcher" who sees a wind-up 13 steps after it starts, aims to
press 4.5 steps before contact with an error of 2 steps, and errs badly in 15% of blows. 30 duels each, seeded. Pass when:
strikes-only and guard-only win 0; random under 1 in 10; watcher 8 of 10 or more; middle length 25 to 60 s, none under 18 or
over 80 s. Tune the data file only. The numbers fit one kind of duel; re-derive them for yours.

## 7. Figures as text

The figure is a short text file (parts, colours, weapon) and poses are named numbers, so art can be compared and remade. A checker
names open joints, floating feet, a wind-up that looks like the contact, and a weak outline against the room. The shape and paint
code behind the text file is large. Budget it, or use pixel or vector sprites first.

## 8. Lines and effects by program

A style rule written as code (a dark outline, a broken light line on the lit side, effect sheets coloured at run time in 4 tones)
covers every later asset too.

## 9. Budgets and speed

Rules always run at 60 steps a second; only drawing changes. Batch drawing: collect, then draw once. Pictures at most 160 MB
for each place. When slow, find out whether code or pixels are the limit before lowering quality, and keep the player's chosen
frame rate. In that game the last speed round won 0 to 14% where 40% was aimed at: measure, do not assume.

## 10. One kit, many games

Keep shared code in versioned folders copied into each game, with a hash of each. The check is red if a copy was edited.
Put a game's own rule in the game's scripts. Content stays data.
