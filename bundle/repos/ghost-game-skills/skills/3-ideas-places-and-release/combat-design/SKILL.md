---
name: combat-design
description: "Makes fights deep with few buttons: attack, parry, dodge, posture and foes that ask different questions, with frame numbers to start from and a script that finds the move that always wins. Use when fights feel like button mashing, one attack is too strong, foes are only sponges, sword and gun don't fit together, or you want harder fights without more health."
---

# Combat design

At the end you have a table of moves in which every attack has an answer and every answer has a risk, three foes that ask different questions, and a report that proves no single move wins alone.
All times are steps: 60 steps are 1 second. All lengths are body heights of the hero, so they fit any picture size.

## Do it

1. **Write the promise of a fight in one line.** Example: "I wait for the mistake, then I end it with one clean cut." Every number below serves this line.
2. **At most four buttons:** attack, guard, dodge, jump. More depth comes from *when* and *how long* you press, not from more buttons: tap attack = cut, dodge then attack = thrust, hold 20 steps = heavy, guard pressed in the last 9 steps before the blow = parry.
3. **Fill the circle first, numbers later.** For each attack write what it beats, what beats it and what a mistake costs. If a line has no "loses to", the move is broken before you code it.

   | Move | Beats | Loses to | A mistake costs |
   |---|---|---|---|
   | cut | anything slower | parry | a big counter |
   | thrust | those who wait or back off | guard, dodge | a counter |
   | heavy | guard, early parry, early dodge | quick cuts, calm eyes | the biggest counter |
   | grab | guard, parry | cut, dodge | a counter |
   | shot | those who stand far away | going near | one bullet |

4. **Start with these numbers.** They are the table in `example.png`, tested by the script below.

   | Move | Sign | Hits | Not free | Reach + step | Damage | Posture |
   |---|---|---|---|---|---|---|
   | cut | 9 | 3 | 14 | 1.4 + 0.3 | 9 | 8 |
   | thrust | 15 | 4 | 24 | 1.7 + 1.5 | 15 | 12 |
   | heavy | 26 | 5 | 26 | 1.8 + 0.6 | 28, half through guard | 34 |
   | grab | 16 | 3 | 28 | 1.2 + 0.4 | 24 | 10 |
   | shot | 16 | flies | 22 | up to 7 | 8 | 4 |

   | Answer | Safe in steps | Not free until | Earns |
   |---|---|---|---|
   | guard | 2 to 40 | 46, or 12 after a caught blow | nothing, half the posture comes through |
   | parry | 2 to 11 | 34 if nothing came | the other one staggers 36 steps |
   | dodge | 2 to 20 | 30 | 0.9 body heights and the time he needs to recover |

   These are the slow, readable blows of a duel in which both sides can parry. A quick hero among many slower foes takes the shorter table of `attack-animation` (4, 7 and 14 steps of sign). Choose one for the whole game. "Sign" here is "ready" there, "not free" is "follow" and "recover" together.

5. **Know the eye line: 18 steps.** Most people need 15 to 20 steps to see and press. A blow with a sign over 24 can be *seen and answered*. One under 15 can only be *guessed*. The player may use both. Foes use only the first kind, except as the second blow of a chain.
6. **Run the laboratory** and mend the table until it says FAIR:

   ```
   python3 scripts/duel_lab.py demo OUT_FOLDER
   python3 scripts/duel_lab.py check OUT_FOLDER/moves.json OUT_FOLDER
   ```

   It plays every choice against every other step by step, then 300 fights for each player who knows only one move, against one who learns from the last 8 presses and picks at random 45 % of the time. It names a move that wins alone, one that has no risk, one that is only a better copy of another, a quick blow that hurts more than a slow one, and buttons nobody needs.
7. **Give foes three questions,** not three health bars (next table). Then mix two kinds in a room. At most two foes may attack at the same time, with 30 steps between their starts. The others walk round and look dangerous.
8. **Then code it**, and let a bot measure the real game (section "Measure with a bot").

### Posture in five numbers
A second bar that rewards attack and good defence, so waiting forever is not the best plan.
Full at 100. A blow adds its posture. A parry adds 20 to the attacker. After 60 steps without a blow it sinks by 12 a second, by half of that when health is low. When it is full: 90 steps wide open, and one finishing blow worth 5 cuts.

### Sword and gun in one hand
They fight each other for the player's love unless one feeds the other.
- The gun has 2 bullets, 3 at most. **Each blade hit gives one back.** So shooting asks for courage first.
- The gun does what the blade can't: it stops a sign from far away, hits flyers, keeps somebody in the air. It never does more damage in a second than the blade.
- Aim costs movement: half speed for 16 steps.
- The laboratory shows why. With endless quick bullets, the shot becomes the right choice about two times in three even up close.

### Foes with three answers
Every foe can be beaten in three ways, so each player finds one of his own. Invented examples:

| Foe | His question | Sign | Answer 1 | Answer 2 | Answer 3 |
|---|---|---|---|---|---|
| Shutter guard, carries a door | "How do you get round me?" | push 28 | heavy opens the door | jump over, his turn takes 26 steps | parry the push, he falls on his back |
| Lamp boy, throws oil | "Do you go near or away?" | throw 32 | run in under the arc | shoot the lamp in his hand | dodge, let the fire stop the others |
| Bell crab, runs along the wall | "Do you keep your nerve?" | run 36 | step aside, it hits the wall and lies 70 steps | parry the claw at the last moment | cut the bell first, then it can't call |

### Harder without more health
Turn these screws from top to bottom. Health is not on the list: it makes fights longer, not better.

| Screw | Easy | Normal | Hard |
|---|---|---|---|
| Kinds of foes in one room | 1 | 2 | 3 |
| How many may attack at once | 1 | 2 | 2 |
| Rest between two attacks | 70 | 45 | 30 |
| Blows in a chain | 1 | 1 to 2 | 2 to 3 |
| A late blow mixed in (same start, 14 steps longer) | never | never | 1 of 4 |
| Sign of the first blow | 40 | 30 | 24, never below 24 (only the second blow of a chain may be shorter) |
| Player's parry | 13 | 9 | 7 |

### Measure with a bot
Three players made of code press the game's real buttons in the same room, 20 times each, with fixed seeds.
- **One-move bot:** presses only one thing. If it wins more than 1 of 3, that move is broken.
- **Calm bot:** sees the foe 18 steps late and gives the right answer 8 times of 10. It should win and lose 30 to 60 % of its health.
- **Wild bot:** presses anything. It should lose to the second foe of the game.

Write down for each fight: length (small foe 4 to 8 s, strong foe 15 to 30 s), hits taken, how often each move was pressed, and the longest time in which nothing happened (under 3 s).

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "I just mash" | the quick cut has no answer | let every second foe parry or guard the third cut in a row |
| "I only roll" | dodge is safe and free too early | safe 18 steps, then 10 not free, and one foe whose blow follows the roll |
| Nobody uses the heavy blow | slow and only a little stronger | it opens guards and gives three times the damage of a cut |
| "Unfair, I couldn't see it" | sign under 20, or it looks like another one | longer sign, another outline, another sound |
| Parry feels like luck | window hidden | sound and light in the step the window opens, the same 9 steps for every foe |
| Fights drag on | sponge foes | cut health by a third, shorten the rest |
| Fights feel flat though the numbers are fair | nothing stops at the contact | stop the picture: light 2 steps, middle 4, heavy 6, last blow 8; in a duel 8, 10, 12, 16 |
| The foe is hit but goes on as if nothing happened | hits don't break his attack | light hits break signs under 24, heavy ones break all but boss moves |

## Look

- `duel.png` part 1: signs of different lengths. If all yellow bars are alike, the moves feel alike.
- Part 2: every row needs blue **and** red. A row without red is a move without risk. A row without blue is a dead button.
- Part 3: no red bar, and "a mix of all moves" near 50 %.
- In the game: film one fight and take a picture at the start of every sign. Cover the numbers. Can you say what comes? Then film three foes at once: can you still see the hero?

Score out of 10: 2 for each of these: every attack has a clear sign; every move has a use; three foes ask three questions; a calm player loses less than a wild one; you want to fight once more. A 10 is a room you play again though you already won it. Mend the lowest one first, then look again.

## Works well with

`boss-fight-design` for the big ones, `attack-animation` and `hit-sparks-and-dust` so blows are believed, `film-look-improve` to judge them, `game-feel` for freeze and shake, `game-ai` for what foes think, `godot-physics` for hit boxes, `game-ideas` for 20 twists for fights, `feel-tricks` for hit stop, warnings, attack turns and safe time as ready Godot functions, `feel-playtest` for a judge.

Tried: the script with Python 3.13, numpy and Pillow 13. The fair table passes, three tables spoiled on purpose (a heavy blow as quick as a cut, a parry without a price, endless bullets) are caught. The laboratory knows one line between two people: no walls, no jumps, no groups.
Not tried: these numbers with real players. Foe table, difficulty table, posture and bot limits are our starting values, not measured in a finished game.
