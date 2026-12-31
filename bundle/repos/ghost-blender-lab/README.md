# Ghost Blender Lab

Blender-made 3D assets for browser games, built and checked automatically: no Blender install, no GPU, no person
at a Blender window. Three kinds of asset, one set of checks:

- **Scripted** (`supply-crate`): a Python script models it. An original low-poly crate.
- **Blockout** (`arena-blockout`): a level described as a plan (blocks, a spawn, a goal, slots for props) becomes a
  coloured greybox level the game can load, with its markers as named nodes. Describe a level to Ghost Code and it
  writes the plan.
- **Import** (`lumpy-rock`): a model from outside (an AI generator, a download, an artist) is fitted to its real size,
  cut to its triangle budget, grounded, and checked, with its source and licence recorded.

**Animate it** (`spin-gem`): keyframed clips are checked in Blender, in the `.glb` and in three.js: right length,
the model moves, a loop ends where it starts.

**Rig it** (`scout`): a skinned character with Idle, Walk and Run. Checks: one armature within its bone budget,
every vertex bound with weights adding up to 1, one skin in the `.glb`, each clip the right length and looping in
three.js. In `play.html` it is the player: Idle standing, Run while moving, facing where it goes.

**Edit levels** (`editor.html`): lay out a blockout on a grid with the builder's own checks shown live, and get its
`blockout.json`; `tools/check_editor.mjs` proves an edited plan builds.

**Review a run** (`dist/index.html`): every asset's review images, in-app screenshot and checks on one page.

**Play it** (`play.html`): the arena becomes a small game. The player starts at the level's spawn marker, crates
stand in its prop slots, the gold ring sits on the goal marker up the ramp, and lava sends you back.
`tools/check_play.mjs` finds a walkable route from spawn to goal, walks it with the game's own movement, and checks
walls, the platform edge, lava, Pause, a hidden tab and Play again on a phone and a computer.

The blockout and import ideas come from studying [Scenario for Blender](https://github.com/scenario-labs/blender-plugin)
(its Blockout lane and its mesh placement with real-world size and a face limit). Here they are free, local and
repeatable, written from scratch: no code was copied from that GPL-3.0 project, and no paid service is used.

How it works:

1. Each `assets-src/blender/<asset>/` holds a brief and either a script, a blockout plan or an outside model.
2. Blender runs as the `bpy` module from PyPI (pinned by hash), so plain Python is enough, on GitHub Actions and in
   any Linux sandbox with Python 3.13.
3. `tools/blender/make_asset.py` builds it twice and checks the size, the budgets and the geometry (upstream
   EL4CTEO/blender-skills `qa_check`), renders review images, exports a plain `.glb` and re-imports it.
4. `tools/blender/check_app.mjs` validates the `.glb` (Khronos glTF validator) and loads it in `index.html` with
   three.js in Chromium, then checks that a missing file shows a placeholder.
5. `tests/run_tests.py` breaks things on purpose (a block outside the level, no goal, a model with no licence...) and
   requires the matching check to catch each one.
6. `.github/workflows/blender-assets.yml` runs all of that on every push and uploads the asset, the review images,
   an app screenshot and `report.json`. It never commits; you decide what goes in.

## Build on your Mac (free and private)

Needs a Mac with Apple Silicon (M1 or newer) on macOS 13 or newer: `bpy` 5.3 has no Intel Mac build.

```sh
brew install python@3.13 node          # once (or the installers from python.org and nodejs.org)
git clone https://github.com/GhostChatDev/ghost-blender-lab && cd ghost-blender-lab
npm install --no-save --no-package-lock playwright@1.58.2 gltf-validator@2.0.0-dev.3.10 && npx playwright install chromium
tools/blender/build.sh                  # the first run installs Blender (about 1 GB), then builds and checks
```

It prints every check, copies a new `.glb` into `assets/`, and names the review images and the app screenshot to
look at. Nothing leaves your Mac and no GitHub minutes are used. Already have the Blender app? `BLENDER_APP=1
tools/blender/build.sh` uses it instead (its version is not pinned, so its `.glb` can differ from CI's).

CI's Linux build stays the reference: if, after you push, the workflow says the committed `.glb` is not what the
script builds, download the `blender-assets` artifact from that run and commit its `.glb`.

Open `index.html` through a web server (or GitHub Pages) to see the crate. Agent rules and the local commands:
[AGENTS.md](AGENTS.md). The design and its limits: `references/blender-pipeline/` in ghost-project-template.

Upstream scripts in `tools/blender/vendor/` are © 2026 EL4CTEO, MIT licence (`tools/blender/vendor/LICENSE`).

---
<img src="https://ghostchat.tech/icons/ghost-code-dev.png" width="20" height="20" alt="" align="top"> Built by [Ghost Code Dev](https://ghostchat.tech)
