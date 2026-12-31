# Our own 29 browser game skills

Instruction library for game work. It is **not** a game, not an installed
engine, and not a package. Every entry is a written instruction file at
`skills/8-browser-games/<skill-name>/SKILL.md`.

## Read this first, then load only what matches

1. Read this index. If you are unsure how to pick from it, read
   `AGENTS.md` at the top of this repository first: it explains how to find, read and
   apply only the skills that match the task.
2. Open **only** the `SKILL.md` files whose "when to use it" line matches the
   task in front of you. Do not load all 29.
3. Read the target game repository's own instructions (`AGENTS.md`, `README`,
   its checks) before choosing an engine. If they conflict with these skills,
   say so and follow the target repository; report the conflict.
4. Read `docs/repositories.md` before naming a licence or a version. A row that
   says `not read` means nobody has confirmed it yet: open the project's own
   `LICENSE` first and never guess.

These are repository instructions. They are **not** registered Ghost Chat
Skills and **not** globally loaded agent capabilities. An agent sees them only
when this repository (or a Project holding it) is chosen for the session.

## The 29 skills

| # | Skill | File | Use it when |
| --- | --- | --- | --- |
| 1 | Game planning and scope | [game-planning-and-scope/SKILL.md](game-planning-and-scope/SKILL.md) | starting any game: one screen, one loop, three mechanics, the done check |
| 2 | Engine selection | [engine-selection/SKILL.md](engine-selection/SKILL.md) | before writing code: pick one primary engine, and say why |
| 3 | Phaser 2D | [phaser-2d/SKILL.md](phaser-2d/SKILL.md) | a fuller 2D browser game with scenes, physics and input |
| 4 | LittleJS small games | [littlejs-small-games/SKILL.md](littlejs-small-games/SKILL.md) | one small idea, one file, fast to load |
| 5 | Three.js 3D | [threejs-3d/SKILL.md](threejs-3d/SKILL.md) | a 3D world; its game systems must be planned separately |
| 6 | PixiJS rendering | [pixijs-in-a-browser-game/SKILL.md](pixijs-in-a-browser-game/SKILL.md) | custom 2D rendering only; it is not a gameplay engine |
| 7 | Tilemaps and level design | [tilemaps-and-level-design/SKILL.md](tilemaps-and-level-design/SKILL.md) | laying out levels, tilesets, collision layers |
| 8 | Enemy AI and behaviour trees | [enemy-ai-and-behavior-trees/SKILL.md](enemy-ai-and-behavior-trees/SKILL.md) | enemies that decide, not just walk |
| 9 | Dialogue and narrative | [dialogue-and-narrative/SKILL.md](dialogue-and-narrative/SKILL.md) | branching dialogue, quests, text the player chooses |
| 10 | Procedural world generation | [procedural-world-generation/SKILL.md](procedural-world-generation/SKILL.md) | worlds or levels built from a seed |
| 11 | Animation and game feel | [animation-and-game-feel/SKILL.md](animation-and-game-feel/SKILL.md) | tweening, juice, hit stop, screenshake |
| 12 | Retro sound effects | [retro-sound-effects/SKILL.md](retro-sound-effects/SKILL.md) | generated beeps, blips and chiptune sounds |
| 13 | Music and audio playback | [music-and-audio-playback/SKILL.md](music-and-audio-playback/SKILL.md) | music, mixing, unlock-on-tap, volume |
| 14 | Multiplayer with Colyseus | [multiplayer-with-colyseus/SKILL.md](multiplayer-with-colyseus/SKILL.md) | real online play; needs a server you run |
| 15 | Turn-based with boardgame.io | [turn-based-with-boardgameio/SKILL.md](turn-based-with-boardgameio/SKILL.md) | turns, moves, hidden state, a rules object |
| 16 | Asset pipeline and licensing | [asset-pipeline-and-licensing/SKILL.md](asset-pipeline-and-licensing/SKILL.md) | bringing in art, sound or code from anywhere else |
| 17 | Web game testing | [web-game-testing/SKILL.md](web-game-testing/SKILL.md) | before saying a browser game works |
| 18 | Performance and accessibility | [performance-and-accessibility/SKILL.md](performance-and-accessibility/SKILL.md) | frame budget, draw calls, keyboard and touch, contrast |
| 19 | Release and documentation | [release-and-documentation/SKILL.md](release-and-documentation/SKILL.md) | a build someone else can run and read |
| 20 | Unity and desktop tool boundaries | [unity-and-desktop-tool-boundaries/SKILL.md](unity-and-desktop-tool-boundaries/SKILL.md) | Unity, Godot, art tools and build machines: what an agent can and cannot do |
| 21 | ZzFX sound effects | [zzfx-sound-effects/SKILL.md](zzfx-sound-effects/SKILL.md) | sound effects generated in code from one array: presets, mute, volume |
| 22 | Tone.js music | [tonejs-music/SKILL.md](tonejs-music/SKILL.md) | generated music, loops, transport timing, synths — no audio files |
| 23 | Motion interface animation | [motion-ui/SKILL.md](motion-ui/SKILL.md) | menus, screens and HUD motion in a React/Vue app, with reduced motion |
| 24 | Anime.js timelines and titles | [animejs-motion/SKILL.md](animejs-motion/SKILL.md) | title screens, staggered entrances, SVG line drawing, sequenced intros |
| 25 | tsParticles backgrounds and confetti | [tsparticles/SKILL.md](tsparticles/SKILL.md) | ambient particles, snow or embers, a confetti burst on a win |
| 26 | Game loop contract | [game-loop-contract/SKILL.md](game-loop-contract/SKILL.md) | every browser game: screens, button words, `window.game`, pause, restart, save |
| 27 | Game genres | [game-genres/SKILL.md](game-genres/SKILL.md) | a genre named (runner, platformer, match-3, word, tower defense, idle, deckbuilder, racing, rhythm...) |
| 28 | Art styles | [art-styles/SKILL.md](art-styles/SKILL.md) | a look named (low poly, voxel, toon, pixel art, neon, isometric, cozy, 1-bit...) |
| 29 | A model on a web page | [model-on-a-web-page/SKILL.md](model-on-a-web-page/SKILL.md) | one 3D model on a website, turned by hand, with a still picture when 3D is missing |

## The golden path for a new browser game

Same order every time, so every game comes out the same shape:

1. `game-planning-and-scope`: the one-build brief.
2. `game-genres`: the genre's loop, three mechanics, `window.game` fields and checks.
3. `art-styles`: one look, one palette, one material, one light.
4. `engine-selection`: one engine, and the closest starter:
   - 2D: a folder in `GhostChatDev/ghost-game-template-2d`: `platformer/`, `tower-defense/`, `match3/`, `action/`,
     `run-gun/`, `metroidvania/`, `roguelite/`, `cinematic/` or `fighter/`; `phaser/` or `littlejs/` for anything else.
   - 3D shooter, open city or block world: `shooter/`, `city/` or `voxel/` in
     `GhostChatDev/ghost-game-template-3d-worlds`.
   - Any other 3D game: `GhostChatDev/ghost-game-template`.

   In the first two, `node tools/new-game.mjs` makes the copy with its own title and save slots; in the last one it is
   `node tools/rename.mjs`. All follow the game loop contract and have sound and music, install and offline play, and
   browser checks. The genre folders also have a playtest bot that plays the game.
5. `game-loop-contract`: title / playing / paused / over, before any gameplay.
6. The engine skill (`phaser-2d`, `littlejs-small-games`, `threejs-3d`, `pixijs-rendering`), then only the
   feature skills the genre block names (sound, AI, tilemaps...).
7. `web-game-testing` and `performance-and-accessibility`: prove it, at phone width, before saying it works.

Every skill lives in `skills/8-browser-games/<folder>/SKILL.md`.

| Skill name | Folder | When to use it | Status |
| --- | --- | --- | --- |
| Game Planning and Scope | `game-planning-and-scope/` | Before any game work: define the one loop, the scope and what is left for later. | ready |
| Engine Selection | `engine-selection/` | Choosing one primary engine, or deciding whether a library is even needed. | ready |
| Phaser 2D | `phaser-2d/` | A fuller 2D browser game with scenes, physics and sprites. | ready |
| LittleJS Small Games | `littlejs-small-games/` | A compact, single-file browser game with tiny download size. | ready |
| Three.js 3D | `threejs-3d/` | 3D rendering; game systems still have to be planned and written. | ready |
| PixiJS Rendering | `pixijs-rendering/` | Custom 2D rendering; it is a renderer, not a gameplay engine. | ready |
| Tilemaps and Level Design | `tilemaps-and-level-design/` | Building levels, tilesets and collision layers. | ready |
| Enemy AI and Behavior Trees | `enemy-ai-and-behavior-trees/` | Enemy or NPC behaviour that needs more than a few `if` lines. | ready |
| Dialogue and Narrative | `dialogue-and-narrative/` | Branching dialogue, quest text or narrative scripting. | ready |
| Procedural World Generation | `procedural-world-generation/` | Generated levels, rooms, terrain or loot. | ready |
| Animation and Game Feel | `animation-and-game-feel/` | Making movement, hits and feedback feel right. | ready |
| Retro Sound Effects | `retro-sound-effects/` | Generating small chiptune-style sound effects. | ready |
| Music and Audio Playback | `music-and-audio-playback/` | Playing music and mixing sound in the browser. | ready |
| Multiplayer with Colyseus | `multiplayer-with-colyseus/` | Real-time multiplayer with an authoritative server. | ready |
| Turn-Based with boardgame.io | `turn-based-with-boardgameio/` | Turn-based games with defined moves and phases. | ready |
| Asset Pipeline and Licensing | `asset-pipeline-and-licensing/` | Importing art, fonts or audio, and checking each licence. | ready |
| Web Game Testing | `web-game-testing/` | Pressing every button, checking errors and proving the game runs. | ready |
| Performance and Accessibility | `performance-and-accessibility/` | Frame budget, load size, input alternatives and readable UI. | ready |
| Release and Documentation | `release-and-documentation/` | Writing the README, controls, credits and store facts. | ready |
| Unity and Desktop Tool Boundaries | `unity-and-desktop-tool-boundaries/` | Unity, desktop editors and build actions: what needs what environment. | ready |
| ZzFX Sound Effects | `zzfx-sound-effects/` | Generated sound effects from one array: presets, mute, volume, no audio files. | ready |
| Tone.js Music | `tonejs-music/` | Music and loops written in code with a transport, synths and scheduling. | ready |
| Motion Interface Animation | `motion-ui/` | Menus, screens and HUD motion in a React/Vue app, with reduced-motion support. | ready |
| Anime.js Timelines and Titles | `animejs-motion/` | Title screens, staggered entrances, SVG line drawing, sequenced intros. | ready |
| tsParticles | `tsparticles/` | Ambient backgrounds, weather, confetti — with a particle-count limit. | ready |
| Game Loop Contract | `game-loop-contract/` | Every browser game: the four screens, button words, `window.game`, pause, restart and save that the checks rely on. | ready |
| Game Genres | `game-genres/` | Turning a genre (2D, 3D, puzzle, word, tower defense, idle, card, racing, rhythm...) into a first build. | ready |
| Art Styles | `art-styles/` | Building one consistent look in code: low poly, voxel, toon, pixel art, neon, isometric and more. | ready |


## Engine-selection rules

- Choose **one primary engine per game.** Do not stack two game engines.
- Phaser: a fuller 2D browser game.
- LittleJS: a compact browser game, small and fast.
- Three.js: 3D rendering; you plan its game systems yourself.
- PixiJS: custom 2D rendering, not a full gameplay engine.
- melonJS: an alternative engine to evaluate, not a default dependency.
- Add jsfxr, Howler, a dialogue library or a multiplayer library only when the
  game needs it, and say why.
- Audio: **ZzFX** for single generated sound effects, **Howler** for playing
  files (music, voice) with reliable mobile behaviour, **Tone.js** for music
  played from code with a transport. Pick per job; they can coexist, but say
  why each is there.
- Interface and title motion: **Motion** in a React/Vue app, **Anime.js** for a
  plain page or an SVG title sequence. Do not add both to one page for the same
  job, and do not animate in-game sprites with either — the game loop owns those.
- Party, ambient and celebration effects: **tsParticles** for non-gameplay
  particles; particles that must collide or be counted belong in the game loop.
- Every one of them needs a reduced-motion path and a cleanup path. A skill that
  animates or plays sound without both is not applied.
- Unity packages and desktop art tools are separate workflows with their own
  prerequisites. An agent cannot drive a desktop application's UI; it can write
  files and project settings, and the human runs the editor.
- Never add a paid service or external dependency without saying why.
- 3D shooter, open city or block world: start from `shooter/`, `city/` or `voxel/` in
  `GhostChatDev/ghost-game-template-3d-worlds` (three.js, 31 browser checks each and a playtest bot).
- Any other 3D browser game with no engine chosen: start from `GhostChatDev/ghost-game-template`. It already has the
  `game-loop-contract` screens, `window.game` and 11 browser checks; its `AGENTS.md` wins over `threejs-3d`
  where they differ (fixed timestep, import map instead of `package.json`, no shadows by default).
- 2D browser game with no engine chosen: copy the closest folder from `GhostChatDev/ghost-game-template-2d`:
  `platformer/`, `tower-defense/`, `match3/`, `action/`, `run-gun/`, `metroidvania/`, `roguelite/`, `cinematic/` or
  `fighter/` (Phaser 4.2.1, engine-free rules), else `phaser/` (Phaser 4.2.1) or
  `littlejs/` (LittleJS 1.31.2). Each has the contract, a pinned import map, sound and music, 31 browser checks and a
  playtest bot with a balance table (`tests/genre.check.mjs`).
- 3D models made in Blender in a game: `GhostChatDev/ghost-blender-lab` `play.html` loads a level and props from
  `.glb` files and uses the level's spawn, goal and prop markers; `tools/check_play.mjs` proves it can be won.
- Every game, any engine: `game-loop-contract`. Genre and look: `game-genres` and `art-styles`.

## Adoption elsewhere

See `docs/adoption.md`. Short version: pick the skills you need, pin this
repository at a commit SHA, copy those folders into the target repository,
record the source, the SHA, the paths and the notices in the target's own
`AGENTS.md`, and never replace that file. A link alone gives no access.
