# Ghost 2D game starters

Small, complete browser games to copy when a game is 2D. All follow the same **game loop contract** as the 3D
[ghost-game-template](https://github.com/GhostChatDev/ghost-game-template) and ghost-skills `game-loop-contract`:
title → playing ⇄ paused → over, buttons **Play / Pause / Resume / Play again** (tap, click and keyboard), a hidden
tab pauses, a best score is saved, and a read-only `window.game` shows the real state. Every game has sound effects
and its own original music loop, made in code with [ZzFX](https://github.com/KilledByAPixel/ZzFX) (MIT, vendored),
no audio files: the music plays while you play, dips under effects and when paused; Sound and Music buttons mute
each, M mutes both, and the choices are saved.

| Folder | Engine | Game | Pick it for |
|---|---|---|---|
| `phaser/` | [Phaser](https://github.com/phaserjs/phaser) 4.2.1 (MIT) | Coin Catch: move a basket, three misses and it is over | a fuller 2D game: scenes, input, physics later |
| `littlejs/` | [LittleJS](https://github.com/KilledByAPixel/LittleJS) 1.31.2 (MIT) | Meteor Dodge: survive 30 s (a landscape arena: on an upright phone it sits in a band) | a tiny, fast game |
| `platformer/` | Phaser 4.2.1 | Sky Hop: run and jump to the flag; spikes, pits, walkers to stomp, a checkpoint; the level is text (`src/level.js`) | platformers, runners |
| `tower-defense/` | Phaser 4.2.1 | Bridge Keep: build and upgrade towers beside a road, hold 6 waves; map and waves in `src/map.js` | tower defense, strategy on a grid |
| `match3/` | Phaser 4.2.1 | Gem Swap: swap gems (tap, swipe or keys), chains, reshuffle when stuck, 90 s score attack; each gem has its own colour **and** shape | match-3, tile puzzles |

### The action pack (Phaser 4.2.1 draws; the rules are plain JavaScript)

Side-on action games built on one shared core (`src/action.js`: moves, enemies, bosses, shots, tiles; the same file in
every action folder, checked by `tests/shared.check.mjs`). Each has two looks from the same rules, switched by the
**Look** button or `?look=`, and saved: **Pixel** (crisp 1x sprites, a limited palette, hard shadows) and **Painted**
(soft 2x shapes, gradients, glow and depth layers). Every sprite is drawn in code: no image files.

| Folder | Game | Pick it for |
|---|---|---|
| `action/` | Arc Blade: dash, a three-hit slash combo, a charged buster shot, wall jumps; a boss that dashes, leaps and slams | fast action platformers |
| `run-gun/` | Iron Rain: aim eight ways, crouch, crates with the spread and heavy guns, grenades, hostages to free, a tank at the end | run-and-gun shooters |
| `metroidvania/` | Gloam Keep: flip-screen rooms and a map, a whip that strikes bolts from the air, an axe that costs hearts, candles, shrines, a relic (double jump) that reaches the key, a locked door, the Gargoyle in its sealed throne room | castle explorers |
| `roguelite/` | Hollow Descent: three floors dug from hand-made chunks in a new order every run (`?seed=N` repeats one), a sword combo, a roll nothing can hurt, throwing knives, one of three boons after each floor, one life, the Warden in a hall that seals behind you | run-based action, roguelites |
| `cinematic/` | Lantern Halls: weighty, careful moves (a held jump under 3 tiles, ledges to catch and climb, a careful step that crosses spikes and stops at edges, falls of 4 tiles hurt and 8 kill), crumbling floors, plates that lift gates for 5 s, sword duels with wardens that block while ready (parry their strike, cut while they reel), a captain who carries the key, lanterns to come back to | careful platformers, sword-duel adventures |

One more starter stands on its own (its own rules file, not the action core), with three looks from the same rules:
**Shadow** (ink silhouettes against the sky, only the blades and sparks in colour), **Pixel** and **Painted**.

| Folder | Game | Pick it for |
|---|---|---|
| `fighter/` | Dusk Duel: one-on-one sword duels on a bridge at dusk against three rivals in a row (Ash, Wren, Kestrel), each sharper; a three-cut combo that knocks down, a heavy blow that breaks a guard, block, a parry that makes the attacker reel, counters for extra damage, a dodge that blows pass through, slash trails and sparks, screen shake, and a slow-motion finishing blow; a duel AI that blocks, parries, dodges and counters at its own levels | fighting games, duels, boss fights |

The genre starters keep their rules engine-free (plain JavaScript in `step(dt)`, reading keys through
`src/input.js`); Phaser only draws. That keeps the rules testable and lets a bot play them.

No build step: each engine comes from one pinned import map entry. Pages need a web server (or GitHub Pages).

## Make a game from one

```sh
node tools/new-game.mjs --from platformer --name cave-run --title "Cave Run"                  # a folder here
node tools/new-game.mjs --from match3 --name gem-rush --title "Gem Rush" --repo ../gem-rush  # its own repository
```

It copies the starter with its own title, manifest and save slots (games on one site never share a best score),
its bot and its checks, and adds it to CI; CI proves a freshly made game passes every check. Then:

1. Fill in `<name>/PRODUCT.md` (the twist, the loop, how a run ends).
2. Keep `src/loop.js`, `src/sound.js` and the button words. Replace the rules in `step(dt)` and the drawing.
   Design effects in the [ZzFX sound designer](https://killedbyapixel.github.io/ZzFX/) and paste each parameter list
   into `effects`; call `sound.play("name")` when something happens. Write a new `SONG` (notes per sixteenth; a
   bass, an arpeggio and hats are enough) so each game has its own music.
3. Add a field to `window.game` for anything a check needs (enemies, level), and run the checks.

## Publish a game

- **On the web:** any static host serves a folder as it is (GitHub Pages: Settings, Pages, deploy from `main`, root;
  each game is then at `/<folder>/`). No build. (Pages on a private repository needs a paid GitHub plan.)
- **On a phone:** open it once, then "Install app" (Android, Chrome) or Share, "Add to Home Screen" (iPhone). It opens
  full screen and, after that first visit, plays with no network.
- **On itch.io or a USB stick:** `node tools/package.mjs <folder>` writes `dist/<folder>.zip` with the engine inside,
  so it runs with no internet. Upload it to itch.io as an HTML game. CI builds every game's zip on each push
  (artifacts `zip-<folder>`).
- Your own icon: edit `<folder>/icons/icon.svg`, then `node tools/icons.mjs <folder>`; the name and colours are in
  `<folder>/manifest.webmanifest`.

## Checks

```sh
npm install --no-save --no-package-lock playwright@1.58.2 axe-core@4.14.1 phaser@4.2.1 littlejsengine@1.31.2 && npx playwright install chromium
node tests/contract.check.mjs phaser
node tests/contract.check.mjs littlejs
node tests/publish.check.mjs phaser      # installs, plays offline, the zip runs with no internet
node tests/quality.check.mjs phaser      # accessibility, keyboard, reduced motion, size, freezes, memory
```

**Genre checks and playtests** (`node tests/genre.check.mjs <folder>`): each game's own rules (a held jump clears 3
tiles; towers cost gold and only go on grass; a swap with no line slides back, a swipe swaps...), then its bot in
`tests/bots/<folder>.js` plays through real key events and the run must reach its goal: the bot finishes the level,
holds every wave, plays a full round; the waves beat a player who builds nothing; the bot beats a player who does
nothing. A balance table (score, lives, hits, leaks, chains...) is printed and saved in
`test-results/<folder>/genre.json`. Change a level, a wave or a tuning number and the bot tells you if it broke.

Contract checks: 31 each, on a phone (tap, touch drag) and a computer (click, arrow keys): loads on the title screen, fills the
screen with no sideways scroll, Play starts, touch or keys move the player, the run advances, Pause freezes it,
Resume continues, a hidden tab pauses, no errors; and with `?round=3`: Enter starts, the run ends, the best score is
saved, Play again resets, sound plays; and sound: every effect is audible but far from clipping (peak 0.05..0.5,
at most 1.5 s), M mutes so nothing plays, the setting survives a reload, the Sound button turns it back on; the music
is a seamless loop of the right length under the effects, really comes out of the speakers while playing (the
output is measured), dips when paused, and the Music button turns it off and on, saved. CI runs them on every push. No CDN access? Also
`npm install --no-save --no-package-lock phaser@4.2.1 littlejsengine@1.31.2`: the checks then serve the engine from
`node_modules`.

## Two traps these starters avoid

- **Phaser ignores key events that were already cancelled.** Do not `preventDefault()` arrow keys in your own
  listener before Phaser sees them, or the keys stop working (the checks caught this).
- **LittleJS cancels Tab and Space by default**, which stops keyboard players reaching and pressing HTML buttons.
  The LittleJS starter calls `setInputPreventDefault(false)`.

---
<img src="https://ghostchat.tech/icons/ghost-code-dev.png" width="20" height="20" alt="" align="top"> Built by [Ghost Code Dev](https://ghostchat.tech)
