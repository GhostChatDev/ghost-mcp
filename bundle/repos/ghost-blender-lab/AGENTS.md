# AGENTS.md

This repository proves that a Blender-made 3D asset can be built, checked and loaded in a browser game
automatically, with no Blender install and no GPU. Follow these rules for any asset work here.

## Rules
- Blender runs as the `bpy` module from PyPI: `pip install --require-hashes -r requirements-blender.txt`
  (Linux x86_64, Python 3.13). Never install Blender another way here, never unpin, never drop the hashes.
- Every asset is a folder `assets-src/blender/<name>/` with `ASSET.md` (the brief, from
  `ghost-project-template/references/blender-pipeline/ASSET.template.md`) and `asset.json` (size, budgets, output
  path, and its `kind`):
  - `build` (default): `build.py` with a `build()` that makes the objects in an empty scene and returns their names.
  - `blockout`: `blockout.json`, a level plan (pieces, `spawn`/`goal` markers, prop slots); see the format at the top
    of `tools/blender/blockout.py`. When someone describes a level, write this plan; do not model it by hand.
  - `import`: a model from outside (an AI generator such as Scenario, a download, an artist) in `.glb`, `.gltf`, `.fbx`
    or `.obj`, with `source` recording `file`, `sha256`, `made_with`, `licence` and `author`. It is fitted to the brief's
    size, reduced to the triangle budget and grounded. No licence recorded, no import. Static models only for now.
- Never hand-edit a `.blend`. Nothing copied from an existing game, and no prompts that name one: keep assets original.
- `tools/blender/vendor/` holds reviewed upstream files from EL4CTEO/blender-skills (MIT, see its `LICENSE`).
  Never edit them; CI checks their SHA-256 against `tools/blender/upstream.lock.json`.
- The exported `.glb` in `assets/` must be exactly what `build.py` makes. After changing a `build.py`, run the
  pipeline and commit the new `.glb` (or download it from the workflow's `blender-assets` artifact).
- Plain `.glb` only (`export_preset: gltf`). No meshopt, Draco or WebP until the app's loader is tested with them
  (and the PyPI `bpy` has no meshopt or Draco library: it logs "Draco is not available" and can only export plain).
- After any change to `tools/blender/`, run `.venv-blender/bin/python tests/run_tests.py`: 23 cases, each broken one
  must fail its own check. Add a case for every new check.
- Animation (a `build` asset): keyframe objects in `build.py` from **frame 0** (glTF times keys from frame 0; a clip
  that starts at frame 1 runs a frame long and hitches when it loops), and list each clip in `asset.json`:
  `"animations": [{ "name": "Idle", "seconds": 2, "loop": true }]`. The checks measure the clip in Blender, in the
  `.glb` and in three.js, and that every animated value (object or bone) ends where it starts.
- Characters (a `build` asset with an armature): copy `assets-src/blender/scout/`. One armature, the mesh bound by
  an Armature modifier and **not parented** to it (glTF wants a skinned mesh at the root), each clip its own action
  with a fake user, and no action left assigned (the rest pose is the bind pose). Add `"rig": {"max_influences": 4}`
  and a `"bones"` budget to `asset.json`; the checks then require every vertex bound to real bones with weights
  adding up to 1, one skin in the `.glb` with the same bones after re-import, and each clip playing in three.js.
- Levels: lay them out in `editor.html` (open it through a web server, `?plan=<asset>`), or write `blockout.json`
  by hand; the editor shows the same checks as the builder and writes the JSON.
- Report every check as passed, failed or unverified. A picture nobody looked at is not a passed look.

## Run it
One command, on Linux x86_64 or an Apple Silicon Mac (macOS 13+): `tools/blender/build.sh [asset]`. It creates
`.venv-blender` with the pinned `bpy` on first run; `BLENDER_APP=1` uses an installed Blender app instead. By hand:
```sh
python3.13 -m venv .venv && .venv/bin/pip install --require-hashes -r requirements-blender.txt
.venv/bin/python tools/blender/make_asset.py assets-src/blender/supply-crate --out dist/supply-crate
cp dist/supply-crate/supply-crate.glb assets/
npm install --no-save --no-package-lock playwright@1.58.2 gltf-validator@2.0.0-dev.3.10
node tools/blender/check_app.mjs assets-src/blender/supply-crate --out dist/supply-crate
```
Review images need OpenGL: on Linux without a GPU, install Mesa (`libegl1 libgl1-mesa-dri libegl-mesa0`).
Without it they are reported as unverified, never as passed. No CDN access? Also install `three@0.187.0` the same way.

## File map
- `skills/`: five short agent skills (brief to model, game ready, Godot handoff, paid-service gate, scene look)
- `assets-src/blender/supply-crate/`: scripted build example (`build.py`)
- `assets-src/blender/arena-blockout/`: blockout example, a 12 m arena with spawn, goal and two crate slots
- `assets-src/blender/lumpy-rock/`: import example, a deliberately messy outside model (`source.glb`) made game-ready
- `assets-src/blender/spin-gem/`: animated example, a gem pickup with a 2 s `Idle` loop
- `assets-src/blender/scout/`: rigged character, 9 bones, `Idle` / `Walk` / `Run` loops; the player in `play.html`
- `editor.html`: the blockout editor; `tools/check_editor.mjs` clicks through it and builds what it writes
- `tools/gallery.mjs`: writes `dist/index.html`, one page with every asset's pictures and checks
- `assets/*.glb`: the exported assets the app loads
- `play.html`: the arena as a game (spawn and goal from the level's markers, crates in the prop slots, the
  game loop contract, the scout as the player with Idle / Walk / Run by speed); `tools/check_play.mjs` proves it can
  be won and that walls, the ramp, lava, pause, Play again and the scout's animation work, on a phone and a computer
- `index.html`: three.js viewer that loads one `.glb` (`?src=`), with a placeholder when loading fails; `window.viewer`
  is read-only output for the checks
- `tools/blender/make_asset.py`: build twice, size, budgets, upstream `qa_check`, review images (separate process),
  plain glTF export, fresh import, marker nodes, `report.json`
- `tools/blender/blockout.py`: plan checks and the greybox builder; `tools/blender/ingest.py`: the import step;
  `tools/blender/shapes.py`: shared mesh helpers
- `tests/run_tests.py`: pipeline tests; `tests/make_messy_model.py`: makes a messy outside model for them
- `tools/blender/check_app.mjs`: glTF validator, load in the viewer (size, triangles, marker positions), missing-file
  test, `app.png`
- `tools/blender/vendor/`: reviewed upstream scripts; `tools/blender/upstream.lock.json`: their commit and hashes
- `tools/blender/build.sh`: build, check and load every asset (or one) on this computer
- `requirements-blender.txt`: bpy and its dependencies, pinned by SHA-256 (Linux x86_64 and macOS arm64 files)
- `.github/workflows/blender-assets.yml`: runs all of it on every relevant push, uploads `dist/`, never commits
