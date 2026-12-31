---
name: boss-fight-design
description: "Designs a boss fight people want to win: one idea, phases, clear signs before each attack, rests, arena, camera, music and a good end, with a script that finds unfair attacks. Use when you say \"make a boss\", \"my boss is boring\", \"too hard\", \"unfair\" or \"just a big health bar\". Has a whole invented boss with a table of attacks."
---

# Boss fight design

At the end you have a boss as a table: one idea, three phases, every attack with a sign, an answer and a chance to strike back. A script has checked it before anybody drew or coded him.
Times are steps (60 are 1 second). Lengths are body heights of the hero.

## Do it

1. **One idea, one sentence.** It must change *where you stand* or *what you press*, not how he looks. "He is huge and angry" is no idea. "The floor is a pair of scales: the heavier side sinks" is one. Find it in his job, his place or in the skill the player just learned.
2. **Ask what the fight is an exam for.** Pick one or two things the levels before taught, for example the jump over a low blow and the dodge. New things are taught inside phase 1, one at a time.
3. **Write the attacks as a table**, 3 for phase 1 and 6 to 8 in all. For each: sign, hits, open, damage, area, answer, pose, sound.
   - Sign of a first blow at least 24, better 30 to 50. Second blow of a chain at least 14, because the first one was its warning.
   - Damage about half of the sign at most: 40 steps of sign may cost 24 of 100 health. Nothing costs more than 40.
   - Two attacks that look or sound alike must want the same answer.
   - The aim is fixed 8 steps before the blow. He never turns after that.
4. **Phases change the question, not the health.** From 100 %: a fixed order that can be learned. From 65 %: one or two new attacks and shorter rests. From 30 %: the idea at its strongest. Between them 70 steps in which nothing hurts, all shots vanish and he shows what is new.
5. **Give time back.** 55 to 70 % of phase 1 belongs to the player (open plus rest), never under 35 % later. After the biggest attack comes the longest chance.
6. **Run the check** and mend until it says FAIR:

   ```
   python3 scripts/boss_check.py demo OUT_FOLDER
   python3 scripts/boss_check.py check OUT_FOLDER/boss.json OUT_FOLDER
   ```

   It reckons with a real hero: 18 steps until he reacts, his walk, jump and dodge. It tells you answers that don't work, signs that are too short or alike, places where nobody is ever attacked, phases without a chance to strike, and how long the fight takes.
7. **Gray boxes first.** Boss = one box, danger = red area, sign = yellow flash plus the pose name as text. Play it ten times. Only when you smile at your own mistakes does he get a body.
8. **Learning by dying.** From death to the next first attack under 5 seconds: no walk, no talk, door closed at once. Say who hit you: the last attack's name or picture for 1 second. The hero's health should allow 4 to 9 mistakes. Show how far he was: "31 % left" makes people try again.

### Arena, camera, music

| Part | Numbers to start with | Why |
|---|---|---|
| Arena | 16 to 20 body heights wide, flat, walls at both ends you can see | you dodge backwards: holes behind the hero are cheap deaths |
| One thing in it that belongs to the idea | scales, a rope, a lamp | without it he could stand anywhere |
| Camera | shows both all the time, hero never closer than 2 body heights to the edge, moves at most 3 px a step at 320 x 180 | a camera that runs after a jumping boss makes people sick |
| Zoom | once, 1.15 times nearer in the pause between phases | not at every blow |
| Boss's size | 2.5 to 4 body heights, weak place at sword height | the eye must reach his arms and yours at once |
| Music | same tempo in all phases, one instrument more per phase, one bar of silence when a phase breaks | the ear learns the fight too |
| Sound of signs | louder than the music by a good step, one per attack, deep for heavy ones | many players answer the sound, not the picture |

### The end
The last blow stops the picture for 16 steps, then 60 steps at a third of the speed. Music stops at once. He does one last thing that belongs to his idea, nothing hurts any more, not even his shots. 2 seconds of quiet with only the place's own sound. Then the reward, and it is something you can *do*, not a number.

## A whole example: Ossa Tare, the Weighmaster

Invented for this skill. Picture: `example.png`. The table as a file: `boss.json` from the demo.

**Who:** the giant who weighs every cargo in a drowned harbour and has never let one go free. **Hero:** a porter with a boat hook.
**Idea:** the floor is two pans of a pair of scales, 9 body heights each, over dark water. The heavier side sinks, up to 1.5 body heights. From the higher side a falling blow counts double.
**Exam for:** jumping over low blows, reading weight and height.

| Attack | Sign | Hits | Open | Damage | Where | You see | You hear | Answer |
|---|---|---|---|---|---|---|---|---|
| Low hook | 40 | 6 | 48 | 16 | 0 to 4.5, low | arm far behind him, low | chain drags | jump, dodge |
| Hook back (only after it) | 22 | 6 | 44 | 12 | the same | same arm, turned round | chain drags, higher | jump again |
| Iron weight | 54 | 5 | 62 | 26 | 1.5 to 4, all heights | both hands over his head | a deep breath in | walk out, dodge |
| Coins | 34 | 10 | 30 | 10 | 5 to 18, aimed | hand in his coat | coins ring | walk aside, dodge |
| Stamp | 44 | 4 | 56 | 14 | whole floor, very low | one knee at his chest | wood creaks | jump |
| Chain whip | 32 | 5 | 40 | 14 | 0 to 8, over your head | arm straight up, chain turns | a whistle that rises | duck, dodge |
| High tide | 128 | 30 | 70 | 28 | his whole pan | he pulls the bell rope | the bell, three times | run to the other pan |

| Phase | Order | Rest | What it asks | What the scales do |
|---|---|---|---|---|
| 1, from 100 % | hook, weight, hook, coins | 44 | "Do you see my hands?" | the iron weight stays lying: his side sinks, and you learn that high is good |
| 2, from 65 % | stamp, hook + hook back, coins, weight | 34 | "Do you still jump when I am quick?" | the stamp throws your side up: jump with it and you fly twice as high, right above his head |
| 3, from 30 % | tide, whip, hook + hook back, stamp, coins | 26 | "Do you know which side is the right one?" | one chain is broken, his pan floods. Cut the iron weights loose and he rises |

**First 20 seconds:** he doesn't attack for 60 steps. He puts a coin on one pan and it sinks. Now everybody knows the idea without a word.
**Music:** a slow work song of dock hands, one drum. Phase 2 adds a low horn, phase 3 the harbour bell, always on the beat of the tide.
**The end:** he drops his last weight, his pan goes up, and for the first time he is lighter than somebody. He looks at the hook in his hand and lets go. The reward: the hero's falling blow now pushes any scale, lift and bridge down.
**What the check says:** fair, about 143 seconds for a calm player who uses 60 % of his chances, 6 mistakes allowed, 65, 60 and 51 % of the time is yours.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "I died and don't know why" | sign too short, or hidden behind sparks | sign 30 or more, weapon in front of everything, flash 6 steps before the blow |
| "He only stands there" | the same attack from every distance | one attack for near, one for the middle, one for far |
| You can stand in one corner forever | no attack reaches it | the check names the place: aim one attack there |
| Phase 2 is phase 1 with more speed | the idea doesn't grow | one new use of the arena thing per phase |
| Boring from the third try on | long way back, long first phase | under 5 s to the next try, phase 1 at most 50 s |
| "I hit him 100 times" | health instead of ideas | 45 to 200 s in all, take health away first |
| The end feels like nothing | he just falls down | freeze, slow motion, quiet, one last gesture |

## Look

1. `boss.png`, time lines: there is green in every group, and phase 3 is denser than phase 1 but still has gray.
2. The cards: cover the words. Can you tell the attacks apart by the red area and the answer?
3. In the game, take one picture of each sign, 12 steps after it begins, paint all of them black and lay them side by side. Two alike? Change a pose. Film them with `film-look-improve`.
4. Show the fight to somebody for 30 seconds without sound. Ask: "What must you not do?" If he knows, the signs work.

Score out of 10: 2 each for the idea in one sentence, signs you can read, a chance after every danger, growing phases, an end you tell others about. A 10: you lost, you know why, and your thumb is already on "again". Mend the lowest one, then look again.

## Works well with

`combat-design` for the hero's moves, `attack-animation` for poses with weight, `character-design-for-games` for his outline, `hit-sparks-and-dust`, `game-sound-by-code` for the signs, `camera-systems`, `audio-design` for music in layers, `game-ideas` for 20 twists for fights.

Tried: the script with Python 3.13 and Pillow 13. Ossa Tare passes, five copies spoiled on purpose are caught. The numbers for time, pauses and slow motion come from our own 2D games, checked by bots.
Not tried: Ossa Tare as a playable fight, and any of these numbers with real players. The check doesn't know about two bosses at once, flying bosses or arenas with several floors.
