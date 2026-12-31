# Hit cards: 3, 8, 9, 13, 18

Code: `scripts/tricks_hit.gd` (card 9 uses `tricks_fair.gd`). A step is 1/60 second.
More: [game-feel](../../../5-design-and-feel/game-feel/SKILL.md), [attack-animation](../../attack-animation/SKILL.md).

## 3. Hit stop

- **Idea:** the world stops on the contact picture, then lets go.
- **Build:** `hitstop_steps("middle", in_duel)`. Crowd: light 2, middle 4, heavy 6. Duel: 8, 10, 12. Never over 30.
- **In your loop:** on contact set `freeze = hitstop_steps(...)`. While `freeze > 0`, count it down, still note button presses, and skip the rest of the step.
- **The foe sells it:** `push = knockback_velocity(foe_pos, hero_pos, 120.0, 200.0).x`, draw the foe at `foe_x + push / 10`, take 10 off `push` each step after the freeze (12 px, 12 steps). Raise 120 (and the 200 cap with it) if the foe seems not to notice; lower if it slides like ice. Raise the 10 a step for a quicker recovery; lower it for a longer slide.
- **Screen shake:** draw everything moved by `shake_offset(steps_since_hit, 8, 6.0)`. Raise 8 steps or 6 px for heavy blows; lower if the hero is hard to follow.
- **Example:** fist on jaw, held still, then the foe flies back.
- **Common mistake:** stopping one step before the blade touches.
- **Numbers:** Crowd 2, 4, 6 and duel 8, 10, 12 steps: raise if hits feel like air; lower if the fight stutters. Cap 30: raise only for one final blow; lower if the game seems to hang.
- **Check:** film it. The held picture shows contact.

## 8. Animation cancels

- **Idea:** after the hit, the slow ending can be cut into a dodge.
- **Build:** `can_cancel(step, contacted)` with your blow's ready, strike, follow, recover.
- **Example:** slash, touch, dodge at once.
- **Common mistake:** cancelling a miss too, so swinging has no risk.
- **Numbers:** Ready, strike, follow, recover (7, 3, 4, 12 for a middle blow): raise recover if blows have no risk; lower it if the hero feels stuck. Raise ready if the blow is unreadable; lower it if the press feels late. Raise strike if blows that look like hits miss; lower it if the blow hits after the picture has passed. Raise follow if the blow has no weight; lower it if the arm seems to hang.
- **Check:** a miss plays to the end; a hit can roll out.

## 9. Attack telegraphs

- **Idea:** windup, a readable pause, then strike.
- **Build:** hit only when `warning_over(steps_since_warning)` (45). Most foes 30 to 46, bosses 28 to 60. Use shape, sound and one danger colour.
- **Example:** a hammer goes up, waits, then drops.
- **Common mistake:** a long windup that looks like standing still.
- **Numbers:** 45 steps (foes 30 to 46, bosses 28 to 60): raise if hits feel unfair; lower if the foe looks asleep.
- **Check:** a new player can dodge it on the second try.

## 13. Delayed health bar

- **Idea:** a pale part shows what you just lost, then drains.
- **Build:** draw the pale bar at `ghost_bar(ghost, hp, steps_since_hit)` under the real one. It waits 30 steps. A weak foe needs no bar: one small pip per hit point over its head is enough.
- **Example:** a big blow leaves a long pale piece.
- **Common mistake:** delaying the real bar. Only the pale one waits.
- **Numbers:** 30 steps before the pale bar drains: raise if players miss how much they lost; lower if it lags into the next hit.
- **Check:** the real bar drops on the hit step.

## 18. Layered impact sounds

- **Idea:** three sounds as one: a short crack, a low thump, a fading room echo.
- **Build:** start all three on the contact step. Vary pitch a little each time. More: [audio-design](../../../5-design-and-feel/audio-design/SKILL.md).
- **Example:** `18-off-then-on.wav` in this folder.
- **Common mistake:** all three loud and long, which turns to mud.
- **Numbers:** Vary pitch a little (start at 5 percent either way): raise if repeats sound like a machine; lower if it sounds like another object. Echo loudness 0.12: raise in big rooms; lower if it turns to mud.
- **Check:** mute one layer at a time. Each is missed.
