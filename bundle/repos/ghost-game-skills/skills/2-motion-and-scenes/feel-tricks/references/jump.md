# Jump and dash cards: 1, 2, 5, 6, 17

Code: `scripts/tricks_jump.gd`. A step is 1/60 second. `velocity.y` below 0 means going up.
More on jumping: [platformer](../../../6-genres/platformer/SKILL.md).

## 1. Coyote time

- **Idea:** the jump still works just after running off a ledge.
- **Build:** count steps since the floor. `coyote_can_jump(on_floor, steps_since_floor)` allows 6.
- **Example:** you press 4 steps past the edge and still make the gap.
- **Common mistake:** allowing it after a real jump too, which gives a free double jump. When a jump starts, set the count to 999.
- **Numbers:** 6 steps: raise if players fall off edges they meant to jump from; lower if the hero seems to jump from thin air.
- **Check:** press 6 steps late (works) and 7 (falls).

## 2. Input buffering

- **Idea:** a press just before landing is remembered.
- **Build:** count steps since the press. `buffered_press(steps_since_press)` keeps it 8 steps. Use it up when the jump fires.
- **Example:** you press while still in the air and jump the moment you land.
- **Common mistake:** not using the press up, so one press jumps twice.
- **Numbers:** 8 steps: raise if early presses still get lost; lower if jumps fire that the player no longer wanted.
- **Check:** press 8 steps before landing (jumps) and 9 (does not).

## 5. Faster falling

- **Idea:** fall faster than you rise, so the jump is not floaty.
- **Build:** `velocity.y += gravity_for_step(velocity.y, gravity) * delta`. Falling is 1.5 times, the top is softer (0.6).
- **Example:** the same jump height, a shorter way down.
- **Common mistake:** no top fall speed, so long drops become too fast to read.
- **Numbers:** Fall 1.5: raise if still floaty; lower if drops are too fast to steer. Top 0.6: raise if the hero hangs at the top; lower if there is no time to aim the landing. Apex band 60 px/s: raise for a longer hang; lower for a sharper peak.
- **Check:** film one jump. The way down takes fewer pictures than the way up.

## 6. Variable jump height

- **Idea:** tap to hop, hold to climb.
- **Build:** on the step the button is let go, `velocity.y = release_jump_speed(velocity.y, true)`. Upward speed is halved.
- **Example:** a small hop under a low roof, a full jump over a wall.
- **Common mistake:** halving on every step after release, which stops the hero dead.
- **With card 2:** a stored press may fire after the button is already up, so no release comes. On the step the jump starts, if the button is not held, cut it once: `velocity.y = release_jump_speed(velocity.y, true)`.
- **Numbers:** Cut 0.5: raise (towards 1) if a tap stops too suddenly; lower if a tap is nearly as high as a hold.
- **Check:** a tap and a hold end at clearly different heights. A tap just before landing gives the small hop too.

## 17. Dash resets

- **Idea:** one dash, spent until you land.
- **Build:** `has_dash = dash_after(has_dash, dashed_now, is_on_floor())`. Show it: a colour or a full bar.
- **Example:** jump, dash, the scarf goes grey; land, it lights again.
- **Common mistake:** nothing on screen says whether the dash is ready.
- **Numbers:** 1 dash: raise to 2 if gaps feel cramped; lower to 0 only in a room that teaches without it.
- **Check:** a second dash in the air does nothing; after landing it works.
