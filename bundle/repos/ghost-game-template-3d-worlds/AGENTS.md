# AGENTS.md

## Rules
- Start a 3D browser game from the starter closest to it, in one command:
  `node tools/new-game.mjs --from <shooter|city|voxel> --name <name> --title "Title" [--repo <dir>]`.
  The tool copies the folder, gives the game its own title, manifest and save slots (every `"<slug>-...-v1"` key),
  copies the bot, adds the game to CI and writes `<name>/PRODUCT.md`, which you fill in first. Never copy a folder by
  hand: two games on one site would share saves.
- three.js comes from the import map in `index.html`, pinned at 0.187.0 (`three.module.js`). No bundler, no build
  step, no package.json: a package.json makes the Ghost Screenshots check treat the repo as an app and build it.
  WebGL2 only, so the game runs on an iPad and an Android phone. No post-processing, no physics library, no
  external art: everything is built from code (`buildBoxes`, `figure` and the voxel mesher).
- Keep `src/loop.js`, `src/kit.js`, `src/sound.js`, `src/zzfx.js`, `src/offline.js` and `sw.js` the same in every
  folder (CI compares them). Change a shared file in all three, or make it the game's own file under another name.
- The game loop contract, from `src/loop.js`:
  - the screens are title, playing, paused and over;
  - the buttons are Play, Pause, Resume and Play again. Keep these words: the Ghost Screenshots play test presses
    them;
  - a hidden tab pauses the game, and so does losing the mouse lock (Esc);
  - nothing un-pauses without the player;
  - `?round=N` sets the run length.
- Game rules run only in `step(dt)`, at a fixed 1/60 s, while `loop.screen === "playing"`. Keep
  `globalThis.ghostBot?.()` right before each `step(STEP)` call: the playtest bot runs there. `onStart` / `startRun`
  resets everything a run changes, including the seeded random numbers.
- `window.game` is read-only debug output: at least `screen`, `score`, `player`, `timeLeft`, `frames` and `ready`,
  plus the genre's fields. Add fields; never rename or remove one.
- Directions: yaw 0 looks toward -z, and a positive yaw turns left. Forward is (-sin yaw, -cos yaw) and right is
  (cos yaw, -sin yaw). Tuning numbers live in the constants at the top of `src/main.js`.
- Looks: `low-poly` and `voxel`, chosen by the Look button or `?look=`. The choice is saved. Build every look from
  the same world data, so the rules never depend on the look.
- Every game has a bot in `tests/bots/<folder>.js` and genre checks in `tests/genre.check.mjs`, picked by `genre` in
  `ghost.json`. When you change the rules, maps, world or tuning:
  - update the bot if it needs a new trick;
  - keep its checks passing;
  - report the balance table the checks print.

  A level the bot can't finish is a level to fix, not a check to loosen.
- Sound:
  - Effects are ZzFX parameter lists in `createSound({ effects })`, played from the rules with
    `sound.play("name")`.
  - Music is `SONG`, an original loop written as notes. It plays only while the game is playing.
  - Keep the Sound and Music buttons and the M key.
  - Each effect peaks at 0.05..0.5 and lasts at most 1.5 s.
  - Write new music for a new game. Never copy a known tune.
- Publishing:
  - Every folder installs to a phone's home screen and plays offline after one visit (`manifest.webmanifest`,
    `icons/`, `sw.js`, `src/offline.js`).
  - On a new game, change the manifest's colours and draw `icons/icon.svg`, then run `node tools/icons.mjs <folder>`.
  - `node tools/package.mjs <folder>` makes `dist/<folder>.zip` with three.js inside.
- Original games only. A genre is free to use. Names, characters, maps, factions, art and music from an existing
  game are not.
- After a change, run the four checks for the folder and report what they printed:
  - `node tests/contract.check.mjs <folder>`
  - `node tests/genre.check.mjs <folder>`
  - `node tests/publish.check.mjs <folder>`
  - `node tests/quality.check.mjs <folder>`

  Install once, in one command. A second `npm install --no-save` removes the first one's packages:
  `npm install --no-save --no-package-lock playwright@1.58.2 axe-core@4.14.1`.

## File map
- Shared, the same in every folder:
  - `src/kit.js`:
    - the renderer with an adaptive pixel ratio (`createView`);
    - keys, mouse and pointer lock (`createInput`);
    - the touch stick, look and buttons (`createTouch`);
    - seeded random numbers;
    - `buildBoxes` (merged, vertex-coloured boxes in either look);
    - `figure` (a person built from boxes, with a pose);
    - `disposeTree`.
  - `src/loop.js`: the game loop contract.
  - `src/sound.js`: effects, the music loop, ducking, mute.
  - `src/zzfx.js`: ZzFX 1.4.0, MIT.
  - `src/offline.js` and `sw.js`.
- `shooter/`:
  - `src/maps.js`: the three maps as text.
  - `src/main.js`:
    - modes;
    - the rifle, with recoil and spread;
    - hits on the body and the head;
    - team bots that path over the map grid, with sight and hearing;
    - rounds, the core, the mission switch, doors and exit;
    - the range targets.
- `city/`:
  - `src/city.js`: the endless, seeded block layout (roads, pavements, plazas, parks, buildings), lane spots and
    routes.
  - `src/main.js`:
    - chunk streaming;
    - walking, and arcade driving with collisions;
    - traffic on lanes, and people;
    - courier jobs;
    - heat, police and the bust;
    - day and night.
- `voxel/`:
  - `src/world.js`: blocks, the terrain generator, edits on top of the world (saved in Build mode), and the chunk
    reader.
  - `src/mesher.js`: greedy meshing, plain arrays (tested against a block-by-block count).
  - `src/main.js`:
    - the player's box physics;
    - dig and place along a voxel ray;
    - time-sliced chunk streaming;
    - the flat and pixel shader;
    - the glimmer signal.
- `<folder>/ghost.json`: the genre, the bot, the save slug, and the drag used by the touch check.
- Checks:
  - `tests/contract.check.mjs`: 31 browser checks for one folder, on a phone and a computer.
  - `tests/genre.check.mjs`: genre rules and bot playtests, with a balance table.
  - `tests/bots/`: one bot per folder.
  - `tests/lib.mjs`: the server, the browser and the bot runner.
  - `tests/publish.check.mjs`: install, offline play and the zip.
  - `tests/quality.check.mjs`: axe-core, keyboard only, reduced motion, size (1.5 MB gzip), freezes, memory.
- Tools:
  - `tools/new-game.mjs`: a new game from a starter.
  - `tools/icons.mjs`: SVG to the 192 and 512 px PNGs.
  - `tools/package.mjs`: the zip.
- Workflows:
  - `.github/workflows/checks.yml`: every check for every starter, plus a new game made in a new repository.
  - `ghost-screenshots.yml`: the Ghost Screenshots play test.
  - `workflow-security.yml`: zizmor.
- `index.html`: links to the three games.
