# Teaching by doing, and proof by rule-made players

## 13. Teaching

In code (press T):
- A teacher warns 54 steps, beats 44 and 44, hits for 2, never counters and never takes the last health.
- After three repels in a row he kneels. That is the whole lesson.
- While he warns, one line shows the real key. Elsewhere a hint comes only after 20 s with nothing happening, then every 24 s.

On paper, from a finished painted game:
- The first minute is a big fight with one large prompt at a time: strike, heavy, ability, roll, partner, finisher. Each moves on once done. After its limit (480, 420, 660, 400, 500, 520 steps) the easy ones are skipped and the hard ones are done for the player so that he sees them.
- Order in the world: run, jump and strike, again on a straw figure, a wave of 3, a wave of 5 with the roll, double jump strike, then repel against 2 foes of which 1 attacks.
- One new thing, inside real play, help only when stuck.

**Weak:** whether a newcomer understands was never measured. Watch three people play the teacher without a word from you.

## 14. Players made of rules (`bots.gd`, `test.gd`)

The watching player:
- knows a wind-up 13 steps after he can see it (5 inside a row);
- aims to press 4.5 steps before contact with a spread of 2 steps;
- errs in 15 % of blows: does nothing, or presses 3 steps after contact, or 16 to 22 steps early with a plain repel even against a warning;
- answers thrust with a roll into it (4 steps earlier), sweep with a jump (9 earlier) and a second press, grab by walking off and rolling;
- strikes up to three times when nothing threatens and finishes a kneeling foe.

Bounds in the test: strokes, blocks, turtle, rolls win 0; wild fewer than 3 of 30; watch at least 24 of 30, median 25 to 60 s, fastest at least 18, slowest at most 80; child at least 8 of 10. A duel is cut at 120 s.

A second run with 100 other seeds: strokes 0, blocks 0, wild 0, watch 96 of 100 (24 to 40 s).

When it fails, change `moves.json`, one number at a time:

| Fails | Try |
|---|---|
| strokes wins | fewer strokes before the answer, more of his harm |
| blocks wins | a special row more often, more block balance |
| watch loses | longer warnings, less harm, check that the right answer is really accepted |
| watch too slow | repel takes more, or balance comes back slower |
| wild wins | a shorter second window, more balance |

**Weak, and still so:** they read the kind of a warning without fail, never tire, and do not get greedy. Feel is proven by people only. No person has played this code. In the source game, speed on a phone, a real controller and the sounds were never checked either.

**Traps you will meet.** A check that stays green after you remove a rule proves nothing: take the rule out once and see it fail. While writing this, removing the ward left everything green until a direct check was added.
