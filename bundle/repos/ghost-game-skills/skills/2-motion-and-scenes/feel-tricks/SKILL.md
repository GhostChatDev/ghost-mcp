---
name: feel-tricks
description: Use when a game feels stiff, unfair or flat and you want one small fix. 19 trick cards with numbers, Godot 4 code with tests and OFF/ON GIFs, and a panel with sliders to tune speed, gravity and jump while the game runs (Godot, browser) - coyote time, jump buffer, hit stop, faster falling, jump height, camera look-ahead, cancels, warnings, safe time, aim help, last chance, health bar, attack turns, offscreen foes, coin pull, dash refill, layered sound, instant retry, teach test twist.
---

# feel-tricks

Add ONE trick, play, keep it only if you can feel it. A step is 1/60 second.

| No | Trick | The player says | Card | Function (scripts/) |
|---|---|---|---|---|
| 1 | Coyote time | "I did press jump!" | [jump](references/jump.md) | `coyote_can_jump` |
| 2 | Input buffering | "My early press was lost" | [jump](references/jump.md) | `buffered_press` |
| 3 | Hit stop | "Hits feel like air" | [hit](references/hit.md) | `hitstop_steps` |
| 5 | Faster falling | "The jump is floaty" | [jump](references/jump.md) | `gravity_for_step` |
| 6 | Variable jump height | "I can't do small hops" | [jump](references/jump.md) | `release_jump_speed` |
| 7 | Camera look-ahead | "I never saw the spikes" | [world](references/world.md) | `camera_lookahead` |
| 8 | Animation cancels | "I'm stuck in my swing" | [hit](references/hit.md) | `can_cancel` |
| 9 | Attack telegraphs | "That came from nowhere" | [hit](references/hit.md) | `warning_over` |
| 10 | Invincibility frames | "One hit became three" | [fair](references/fair.md) | `in_iframes` |
| 11 | Bullet magnetism | "I just missed, again" | [fair](references/fair.md) | `assist_aim` |
| 12 | Last-chance health | "I died so fast" | [fair](references/fair.md) | `mercy_hp` |
| 13 | Delayed health bar | "How much did that hurt?" | [hit](references/hit.md) | `ghost_bar` |
| 14 | Attack slots | "They all jump me at once" | [fair](references/fair.md) | `claim_attack_slot` |
| 15 | Offscreen attacks | "Something I couldn't see hit me" | [fair](references/fair.md) | `may_attack` |
| 16 | Pickup magnetism | "Picking up coins is fiddly" | [fair](references/fair.md) | `pull_coin` |
| 17 | Dash resets | "Can I dash now?" | [jump](references/jump.md) | `dash_after` |
| 18 | Layered impact sounds | "The hit sounds thin" | [hit](references/hit.md) | sound, no code |
| 19 | Instant retries | "I walk back forever" | [world](references/world.md) | `checkpoint_x` |
| 20 | Teach, test, twist | "I don't get this new thing" | [world](references/world.md) | `room_stage` |

## Put them in a game (Godot 4)

`python3 scripts/add.py GAME_FOLDER` copies the functions and their test into `GAME_FOLDER/feel/`
and leaves a note in the game's AGENTS.md. Then call them, do not write them again:
`const Jump = preload("res://feel/tricks_jump.gd")`.
Another engine: read the card and port its function, with the same numbers and edge cases as `scripts/tricks_test.gd`.

## Turn the numbers while you play (Godot 4)

`add.py` also copies `feel_panel.gd`. In the game's first script: `add_child(preload("res://feel/feel_panel.gd").new())`.

- **F2** or three fingers: sliders for the numbers of the hero, the camera and the main scene, over the running game. Move one, jump, feel it.
- **F3**: the old numbers, again: yours. Close your eyes to the numbers and say which is better. Cannot tell? Then keep the old one.
- **Keep** remembers them for the next start; **Write into the scripts** puts them into the `.gd` files (plain numbers only; it says what it left alone).
- 2D and 3D. A game that holds the mouse lets it go while the panel is open.
- Other nodes: put them into the group `tune`. A `const` cannot be turned while the game runs: make it `@export var`, best with `@export_range(0, 900, 10)`.
- One or two numbers at a time. Take the panel out before the release.

**In the browser** (any engine): copy `scripts/feel_panel.mjs`, keep the numbers in one object, and open the game with `?tune`. The keys are the same; **Copy** gives the changed lines for your file.

```js
export const FEEL = { speed: 220, jump: 560, gravity: 1400, shake: true };   // the game reads FEEL.speed each time it needs it
if (location.search.includes("tune")) (await import("./feel_panel.mjs")).panel(FEEL, { range: { speed: [0, 900, 10] } });
```

## How

1. Write one sentence on what feels wrong. It picks the card.
2. Change only that. Play again with the same moves.
3. Film it (skill `film-look-improve`) and compare before and after.

## Test room: feel each trick

Open this folder in Godot 4 and press Play (or `godot --path FOLDER`).
Arrows move, Space jumps, X hits, C dashes, F shoots. Each key turns one trick off and on:

| Key | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 | Q | W | E | R | T | Y | U | I | O |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Card | 1 | 2 | 3 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |

## Check

Both must end in `PASS`:
`godot --headless --path FOLDER -s scripts/tricks_test.gd` and `godot --headless --path FOLDER -s room/room_test.gd`.
To look frame by frame, `python3 scripts/make_gifs.py frames /tmp/frames` writes one sheet per GIF with every frame.
`python3 scripts/make_gifs.py` remakes `gifs/`, `18-off-then-on.wav` and `example.png`;
`python3 scripts/make_gifs.py check` fails on a GIF with fewer than 24 frames.
`python3 scripts/agent_test.py` checks that agents can find these skills and use their commands.
Both panels were tried by a test (Godot 4.8, Chromium), and their pictures were looked at. Not tried: three fingers on a real phone, C# scripts.
`trial/` holds a game that felt bad on purpose, its fix and the marks (`trial/MARKS.md`).
