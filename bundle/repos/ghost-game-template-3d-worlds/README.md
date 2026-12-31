# Ghost 3D worlds

Three original 3D browser game starters made with three.js. Each one already plays, and each passes its checks as
it is:

| Folder | Game | What it is | Bot playtest |
|---|---|---|---|
| `shooter/` | **Breach Line** | A first-person tactical shooter. Two original factions (Kestrel, the player's side, against Ashen). Three modes: Rounds (best of 5: take the core or wipe the other team), Mission (find the switch, open the vault, reach the exit) and Range (targets). | Wins a mission; plays a full Rounds match |
| `city/` | **Courier City** | An open-world city that never ends. Walk or drive, take any car, deliver parcels against the clock. Heat and police come after you, and day turns to night. | Does courier jobs for a whole shift |
| `voxel/` | **Glimmer Dig** | An endless world of blocks. Dig, build and jump. Glimmer hunt: dig out ten glimmers before the clock runs out. Build: your own world, saved on the device. | Hunts glimmers, climbing out of its own holes |

Every starter has two looks, switched with the **Look** button or `?look=`:

- **Low poly:** flat-shaded shapes.
- **Voxel:** the same world built from small cubes. In Glimmer Dig this look has pixel-textured blocks.

All three share the same features:

- the game loop contract:
  - four screens: title, playing, paused, over;
  - Play, Pause, Resume and Play again;
  - a hidden tab pauses the game;
  - a read-only `window.game` for checks and bots;
- controls:
  - mouse with pointer lock, or a keyboard alone;
  - touch on a phone: a stick on the left, looking on the right, buttons;
- sound and an original music loop, made with ZzFX (no audio files);
- install to a phone's home screen, and offline play after one visit;
- a self-contained zip for itch.io or any static host;
- an adaptive pixel ratio, so a slow phone keeps its frame rate.

## Play

Open the folder through any web server. ES modules don't load from `file://`.

```sh
python3 -m http.server 8000      # then http://localhost:8000/
```

Useful URL options:

- `?round=N`: a short run of N seconds.
- `?look=voxel` or `?look=low-poly`.
- `?mode=` picks a mode:
  - Breach Line: `rounds`, `mission` or `range`;
  - Glimmer Dig: `hunt` or `build`.
- Courier City only:
  - `?time=0.8` starts at night;
  - `?wanted=2` starts with two stars of heat.

## Start a game of your own

```sh
node tools/new-game.mjs --from voxel --name sky-dig --title "Sky Dig"                  # a folder here
node tools/new-game.mjs --from shooter --name dust-op --title "Dust Op" --repo ../dust-op   # a new repository
```

The tool copies the starter and gives the copy its own title. It also gives the copy its own save slots, so two games
on one site don't share a best score or a saved world. It copies the bot and adds the game to CI. Then fill in
`PRODUCT.md` and change the rules.

## Checks

Install once:

```sh
npm install --no-save --no-package-lock playwright@1.58.2 axe-core@4.14.1
```

Then run the four checks for a folder:

```sh
node tests/contract.check.mjs voxel   # 31 checks:
                                      # the game loop contract on a phone and a computer, and sound
node tests/genre.check.mjs voxel      # the genre's rules, and a playtest by the bot with a balance table
node tests/publish.check.mjs voxel    # it installs, plays offline, and the zip runs with no internet
node tests/quality.check.mjs voxel    # accessibility, keyboard only, reduced motion, download size,
                                      # freezes, memory
```

`.github/workflows/checks.yml` runs all four checks for every starter on every push. It also makes a new game in a
new repository and runs every check there.

## Licence

MIT, see `LICENSE`. `src/zzfx.js` is ZzFX 1.4.0 (MIT, Frank Force). three.js (MIT) loads from jsDelivr at 0.187.0 and
is put inside the zip by `tools/package.mjs`.
