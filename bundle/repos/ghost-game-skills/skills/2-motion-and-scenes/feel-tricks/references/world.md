# World cards: 7, 19, 20

Code: `scripts/tricks_world.gd`. A step is 1/60 second.
More: [camera-systems](../../../5-design-and-feel/camera-systems/SKILL.md), [level-design](../../../5-design-and-feel/level-design/SKILL.md).

## 7. Camera look-ahead

- **Idea:** the view leads where you run, so danger shows earlier.
- **Build:** ease the camera offset toward `camera_lookahead(velocity.x)`, up to 48 px.
- **Example:** spikes appear a moment sooner.
- **Common mistake:** jumping to the other side on every turn.
- **Numbers:** 48 px: raise if danger still shows too late; lower if the view swims. 5 (speed per px): raise for a shorter lead; lower for a longer one. Dead zone 20 px/s: raise if the view shakes; lower if it starts late.
- **Check:** tap left and right. The view must not shake.

## 19. Instant retries

- **Idea:** fail, and try again right away, close by.
- **Build:** `position.x = checkpoint_x(markers, furthest_x, start_x)`. Put a marker just before each hard part. Keep what was already won.
- **Example:** miss the jump, stand before it again in under a second.
- **Common mistake:** a long walk back that was already easy.
- **Numbers:** 1 second to control: raise (a short fade) if the death is not understood; lower if players sigh while waiting.
- **Check:** count the seconds from death to control. Aim for 1.

## 20. Teach, test, twist

- **Idea:** a new thing comes safe first, then for real, then changed.
- **Build:** `room_stage(n)` gives teach, test, twist. Teach has no way to die.
- **Example:** a low block, then a block over a pit, then a moving block.
- **Common mistake:** explaining with text in a dangerous room.
- **Numbers:** 3 stages: raise (add a practice room) if the test is where players stop; lower to 2 for something they already know.
- **Check:** a new player passes all three with no words from you.
