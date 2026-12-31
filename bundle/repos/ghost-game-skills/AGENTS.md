# Making games: read this page, then only the skills your step needs

Load only what the step in front of you needs: **one skill, two at most.** Ask `recommend_skills` with the person's own words (MCP, or
`node studio.mjs recommend_skills '{"task": "..."}'` from the game's folder); it names the one to read now. Or find the line below: the skills
in a line are an order of work. Read each when you get to its step, not all at once. Another step, another question.

| Making | Skills, in this order |
|---|---|
| **Art through code** for a 2D game: a painted hero, character, creature or figure, sprites, an enemy drawn by code with brush strokes like a painting; anime or Japanese look; paint first and then turn it to pixel art; make the character look better, it looks flat or plastic; draw without an art program | `ink-and-paint-figures` (our best look), `painted-figures-by-code` (a person in many poses from a short text), `bake-sprites-from-code`, then `film-look-improve` |
| **An effect floats** in the air: a splash, ripples or dust not on the water or ground where the hero lands; bake a walk into a sprite sheet; a black or light halo round a sprite | `bake-sprites-from-code`, then `hit-sparks-and-dust` |
| **A small whole game or one level, now**; a new game built the proven way, or "the formula" | `our-game-formula` first (for a small one its part "A small game in one go"), then at their step `weight-in-every-move`, `painted-places-and-sound`, `six-elements` (elemental powers), `painted-duel` (duels) |
| Moves feel weightless, feet skate, poses snap | `weight-in-every-move` |
| A painted place, background or scenery by code; a place looks flat or muddy, night is just dark, hits and warnings sound alike | `painted-places-and-sound` |
| Element powers look like one shape recoloured | `six-elements`, then `hit-sparks-and-dust` |
| A parry and balance duel, a crowd that fights fair | `painted-duel`, then `combat-design`, `boss-fight-design` |
| **Gates, GAME.md and BOARD.md for a project** | `studio-project` |
| **It feels stiff, unfair or flat** | `feel-tricks` (19 small fixes with GIFs, sliders over the running game), `feel-playtest` (scripts for Godot 2D and 3D and the browser that measure how the hero answers and jumps, how a hit lands, and what a change did; then a judge who did not build it) |
| **A new game, any kind** | `game-ideas` (no idea yet), `idea-to-game-plan`, `one-look-style-guide`, then the rows below; first moving and hitting with grey boxes, art after that, for a 2D painted look: `ink-and-paint-figures`, `painted-figures-by-code`, `bake-sprites-from-code` |
| **Which look?** | `art-styles-atlas` (old and new styles, and how to mix an own one), then `one-look-style-guide` |
| Comic look, ink lines, live in 3D | `ink-lines-in-3d` |
| **One 3D model on a website**, turned by finger or mouse; a model viewer that is slow, dark or blocks scrolling | `model-on-a-web-page` |
| A 3D world in the browser looks like a tech demo | `world-taste` |
| Build until it looks like a target picture, a separate critic marks it | `dream-loop` |
| Free models, textures, sounds, music or fonts | `free-game-assets` |
| **A big detailed hero**, 90s arcade look, step by step | `character-design-for-games`, `arcade-hero-from-clay`, then `attack-animation` for his moves |
| **A character** | `character-design-for-games`, `ink-and-paint-figures` or `painted-figures-by-code` (painted look), `pixel-anime-character` (tall anime figures with real faces), `attack-animation`, `run-jump-land-animation`, `cloth-hair-follow-through` |
| **Pixel sprites** | `pixel-art-by-code`, `sprite-sheet-packer`, `sprite-check-and-mend`, `godot-sprites-from-sheet` |
| **Sprites from a figure that code draws** (painted, soft edges), or an effect in the wrong place | `bake-sprites-from-code`, `sprite-sheet-packer` |
| Sprites from 3D | `blender-python-models`, `blender-rig-and-moves`, `blender-to-pixel-sprites`, `sprite-check-and-mend` |
| A thing that turns, from four flat views | `sprite-kit-turnarounds` |
| **3D models** | `blender-python-models`, `blender-materials-and-light`, `blender-rig-and-moves`, `blender-model-check`, `godot-3d-models-in-game` |
| **A finished or downloaded 3D model** is giant, tiny, floats, has holes, is see-through or flickers | `blender-model-check` |
| **Fights** | `combat-design`, `attack-animation`, `hit-sparks-and-dust`, `game-feel`, `film-look-improve` |
| **A boss** | `boss-fight-design`, `combat-design`, `attack-animation` |
| Movement in Godot | `godot-2d-movement`, `platformer`, `run-jump-land-animation` |
| **Levels** | `level-design`, `tiles-and-room-art`, `godot-tilemap`, `godot-2d-light-and-mood` |
| A real place as a scene | `real-places-with-supersplat` |
| Sound | `game-sound-by-code`, `audio-design`, `godot-audio` |
| Menus and HUD; a menu looks boring, generic or like a web form | `menus-with-taste` (the look, and scripts that check it, on web pages and in Godot), `game-ui-ux`, `godot-ui-control`, `phone-game-fit` |
| **A web page** for a game, studio or product; it looks like every other page | `web-pages-with-taste` |
| **For phones** | `phone-game-fit`, `performance-optimization`, `godot-export` |
| An asset pack to give or sell | `one-look-style-guide`, `game-asset-pack` |
| A game in the browser | `skills/8-browser-games/OUR-BROWSER-SKILLS.md` first, then `phaser-core` or `threejs-scene-setup` |
| Another engine | `router` finds it |
| **After every step** | `film-look-improve`: play it, look, give marks, mend the weakest, look again; code: `godot-gdscript-headless-testing` |
| **Release** | people play it first, then `trailer-and-store-pictures`, `itch-publish`, `steam-publish`; on Roblox `roblox-thumbnails` |

Websites, apps, servers: the repository `ghost-app-skills`. Pictures, videos, songs, files: `ghost-skills`.

## Rules

1. The game's own rules (AGENTS.md, DESIGN.md) and what the person asked for come before anything here.
2. Look at what is there first. Keep its engine, version and look.
3. Games the person names are a feeling, never a template: own names, figures, levels, music.
4. A move or picture is done when you have LOOKED at it, enlarged and at real size, not when the code runs.
5. Say in one short line which skills you use, and at the end what was tried and what not.
6. Art for our games with a 2D painted look is painted by code first (`ink-and-paint-figures`, `painted-figures-by-code`, `painted-places-and-sound`), looked at in rounds and baked (`bake-sprites-from-code`). No empty boxes or plain ovals left as art (grey boxes while proving the moves are fine). A picture model only when the person asks or agrees. A game that already has a look, pixel art for one, keeps it.

## Changing this repository

Never add files under `.github/`. Never touch `v/`: those are published versions that never change (README, "Pin a version"); search and read in `skills/`.

Every skill has the header `name` (its folder) and `description` (what it does and "Use when ..."). After a change:
`python3 check.py index`, then `python3 check.py`. The licences of what was copied stay (see README).
