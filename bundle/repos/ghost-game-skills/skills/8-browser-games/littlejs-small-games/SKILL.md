---
name: littlejs-small-games
description: "Build a compact browser game in a few files with LittleJS. When to use it: A compact, single-file browser game with tiny download size."
license: MIT
metadata:
  library: ghost-game-engine
---
# Skill: LittleJS Small Games

## Purpose

Ship a tiny browser game fast: one page, one script, no build step, a few
hundred lines that run anywhere.

Starting a new LittleJS game? Copy `littlejs/` from `GhostChatDev/ghost-game-template-2d`: LittleJS 1.31.2 from a
pinned import map, the game loop contract and 31 browser checks (sound and music included). Trap it documents: LittleJS cancels Tab and Space by
default, which stops keyboard players reaching HTML buttons; call `setInputPreventDefault(false)`.

## When to use it

- A jam-size game, a prototype or one mechanic in one screen.
- The person wants a single HTML file and no npm install.
- Very small download size matters.

## When not to use it

- Levels, scenes and a long campaign: Phaser.
- 3D with lighting and models: Three.js.
- An engine with an editor is wanted: Godot or Unity.

## Required inputs and prerequisites

- The one mechanic and the win or lose condition.
- The source of the engine file you load, with its version, and the engine's
  licence read from its own `LICENSE` file. The LittleJS row in `docs/repositories.md` records the licence (MIT) and the default branch.
- A way to open the page: a local server, not `file://`, if you load files.

## Steps

1. One HTML file, one script, no build step unless the person asks.
2. Keep it under about 500 lines. Past that, move to Phaser and say why.
3. Use the engine's update loop; movement times delta, capped so a slow frame
   does not teleport the player.
4. Draw sprites from canvas-made textures or small code-drawn shapes: no asset
   pack for a jam game.
5. One screen, one loop, one score. No menus in the first version.
6. Touch and keyboard both work; the page never scrolls sideways at 390 px.
7. The first screen draws in under a few seconds on a slow machine.
8. Save the best score in `localStorage` if the person asks for it.

## Compatibility and licence cautions

Licence and branch: `docs/repositories.md`. Check it before repeating a claim. Loading the engine from a CDN pins a version in the URL.

## Acceptance criteria and verification

Acceptance criteria:

- The file opens and the game runs with no uncaught error.
- Every key and tap does what the screen says.
- The score changes and the win or lose state is reachable.
- No sideways scroll at 390 px, 820 px and 1280 px.

Steps: open the page, play once to the end, refresh, read the console.

## Known limitations

- Small engine: fewer docs and examples than Phaser or Three.js.
- No editor, no scene graph to speak of, no built-in level format.
- Not a fit for large projects, teams or long content.

## Ready code

`scripts/starter.html` is an empty frame in one file, not a game: title, playing, paused and over with real buttons, keys and touch buttons, a pause that holds, a clean new run, and a grey box
that already runs and jumps well (a press counts 8 steps early and 6 late, a short press jumps low). Copy it, serve the folder (`npx serve`), write your idea into `startRun()` and `rules()`, then draw it.
Measure it after each change: `feel_probe.mjs` of the skill `feel-playtest` with `high=up`. Tried in Chromium at phone size with LittleJS 1.31.11; two tests use it.

What people trip over: colours are 0 to 1, not 0 to 255; y goes up; sizes are in world units, so set the camera scale from `mainCanvasSize` in every update; the splash screen is on until
`setShowSplashScreen(false)`; `EngineObject` moves by its own `velocity` per step (1/60 s), so either use that or `timeDelta`, never both.

## Upstream references

`KilledByAPixel/LittleJS`. Facts: `docs/repositories.md`.

## Do not

- Do not vendor the engine into the repository.
- Do not grow a jam game into a campaign without switching engine and saying so.
