# AGENTS.md

## Rules
- Start a 2D browser game with one command, from the starter closest to the genre (`platformer`, `tower-defense`,
  `match3`, `action`, `run-gun`, `metroidvania`, `roguelite`, `cinematic`, `fighter`, or `phaser` / `littlejs` for anything else; see README):
  `node tools/new-game.mjs --from platformer --name cave-run --title "Cave Run" [--repo ../cave-run]`.
  It copies the folder, gives the game its own title, manifest and save slots, copies the bot, adds it to CI, and
  writes `<name>/PRODUCT.md` to fill in first. Never copy a folder by hand: two games on one site would share saves.
  One engine per game.
- Genre starters: rules are plain JavaScript in `step(dt)`, keys come from `src/input.js`, Phaser only draws. Keep
  `globalThis.ghostBot?.()` right before each `step(STEP)` call: the playtest bot runs there.
- Every game has a bot in `tests/bots/<folder>.js` and genre checks in `tests/genre.check.mjs`. When you change the
  rules, levels, waves or tuning, update the bot if it needs a new trick, keep its checks passing, and report the
  balance table it prints (a level the bot cannot finish is a level to fix, not a check to loosen).
- The engine comes from the import map in `index.html` at one pinned version. No bundler, no build step, no
  package.json (a package.json makes the Ghost Screenshots check treat the repo as an app and build it).
- Keep `src/loop.js` unchanged: it is the game loop contract (screens, buttons, pause on hidden tab, saved best,
  `?round=N`). Keep the button words Play, Pause, Resume and Play again: the Ghost Screenshots play test presses them.
- Game rules run only in `step(dt)` at a fixed 1/60 s while `loop.screen === "playing"`. `onStart` resets everything
  a run changes, including the seeded random numbers.
- `window.game` is read-only debug output with at least `screen`, `score`, `player`, `timeLeft`, `frames`, `ready`.
  Add fields, never rename one.
- Sound: effects are ZzFX parameter lists in `createSound({ effects })` in `src/main.js`; play them with
  `sound.play("name")` from the rules. Music is `SONG` in `src/main.js`: an original loop written as notes (one token
  per sixteenth, "." rests, every track the same length), rendered once into a seamless loop; `onScreen` in
  `createLoop` makes it play only while playing. Keep `src/sound.js`, `src/loop.js` and `src/zzfx.js` (vendored, MIT)
  unchanged, the Sound and Music buttons on the title and pause screens, and the M key (mutes both). Each effect
  peaks at 0.05..0.5 and lasts at most 1.5 s; the music stays below the loudest effect (checked). No audio files.
  Write new music for a new game; never copy a known tune.
- Publishing: every folder installs to a phone's home screen and plays offline after one visit
  (`manifest.webmanifest`, `icons/`, `sw.js`, `src/offline.js`). On a new game change the manifest's name,
  short_name and colours, draw `icons/icon.svg` and run `node tools/icons.mjs <folder>`. Keep `sw.js` next to
  `index.html`. `node tools/package.mjs <folder>` makes `dist/<folder>.zip` with the engine inside (itch.io).
- Original games only: no names, characters, levels or art from an existing game.
- After a change run, for the folder, `node tests/contract.check.mjs`, `tests/genre.check.mjs`,
  `tests/publish.check.mjs` and `tests/quality.check.mjs` (accessibility on every screen, keyboard only, reduced
  motion, download size, freezes, memory), and report what they printed. Install once, in one command (a second
  `npm install --no-save` removes the first one's packages), with the engines at the versions the pages pin so the
  checks serve them from `node_modules` and not the CDN (CI does the same and fails if a pin and the install differ):
  `npm install --no-save --no-package-lock playwright@1.58.2 axe-core@4.14.1 phaser@4.2.1 littlejsengine@1.31.2`.

## File map
- `phaser/`, `littlejs/`: `index.html` (import map, HUD, screens), `style.css`, `src/loop.js` (identical in every folder),
  `src/main.js` (the game), `src/sound.js` (effects, mute; identical in both), `src/zzfx.js` (ZzFX 1.4.0, MIT)
- `platformer/`, `tower-defense/`, `match3/`: the same files plus `src/input.js` (keys for the rules) and
  `src/level.js` / `src/map.js` (level and waves as text)
- `action/`, `run-gun/`, `metroidvania/`, `roguelite/`, `cinematic/` (the action pack, ghost.json `"pack": "action"`): the same
  files plus `src/action.js` (the engine-free core: moves, enemies, bosses, shots, tiles, rooms), `src/art.js` (the
  Pixel and Painted looks, drawn in code), `src/host.js` (Phaser glue); these, `src/input.js`, `src/offline.js` and
  `sw.js` are the same in every action folder (`tests/shared.check.mjs`). A game's level, moves, enemies and rules are
  its own `src/main.js`. Change a shared file in every copy, then run every action folder's checks.
- `roguelite/src/main.js`: `CHUNKS` (24 x 17 tiles, open on both sides from row 11 to 14 so any order joins up), the
  seeded floor order (`?seed=N` repeats a run), the boons. A new chunk must keep every floor crossable (genre check).
- `cinematic/src/main.js`: `LEVEL` (3 x 2 rooms of 30 x 17 tiles), the careful step (Shift: slow, crosses spikes, stops at
  edges), falls (`fallHurt` / `fallKill` tiles), plates and gates (`GATE_S`), wardens that block while ready (`block: 1`)
  and the captain's key. Keep every drop on the way at most 3 tiles and every wall at most 4 (the bot plans with those).
- `fighter/` (Dusk Duel, not in the action pack): `src/fight.js` (the engine-free duel: moves and their frame data
  in `MOVES`, combos, block, parry, counter, guard break, dodge, knock-down, the slow-motion finish, and the duel AI
  `think()`), `src/draw.js` (the Shadow, Pixel and Painted looks, poses, trails, sparks, shake, drawn in code),
  `src/view.js` (Phaser glue), `src/main.js` (`RIVALS`: the ladder of three, each with life and AI levels; score,
  lives, sound, HUD). A cut's `stun` must stay longer than the step into its chain's next cut and shorter than its
  own recovery plus a fresh cut (the genre check "no endless lock"); keep a fallen or launched fighter out of reach.
- `tests/shared.check.mjs`: the shared files are byte for byte the same where they should be
- `tests/contract.check.mjs`: 31 browser checks for one folder, phone and computer
- `tests/genre.check.mjs`: genre rules and a bot playtest with a balance table; `tests/bots/`: one bot per folder;
  `tests/lib.mjs`: server, browser, bot runner; `tests/publish.check.mjs`: installs, offline, the zip
- `<folder>/ghost.json`: the game's genre (which genre checks apply), its bot and its save slug
- `tests/quality.check.mjs`: axe-core on title / paused / over, keyboard only with a visible focus, reduced motion,
  download size (1.5 MB gzip budget), no freeze of 250 ms or more, JS heap steady over a minute of play and restarts
- `tools/new-game.mjs`: a new game (folder or repository) from a starter, passing every check as made
- `tools/icons.mjs`: a folder's `icons/icon.svg` to 192 / 512 px PNGs; `tools/package.mjs`: the self-contained zip
- `.github/workflows/checks.yml`: runs both kinds of checks for every folder on every push
- `index.html`: links to every game
