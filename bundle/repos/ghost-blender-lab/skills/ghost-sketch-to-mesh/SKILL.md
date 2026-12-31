---
name: ghost-sketch-to-mesh
description: "Turns a described or sketched 3D asset into a checked .glb with the Blender lab: write the brief, pick blockout, import or a build script, build it and read every check. Use when someone wants a 3D prop, level or character for a game, or says \"make a 3D model of\"."
---
# From a description to a model

**Needs:** Python 3.13 with `bpy` (`tools/blender/build.sh` installs it on first run), from the repository `ghost-blender-lab`.

1. **Write the brief** in `assets-src/blender/<name>/`: `ASSET.md` (what it is) and `asset.json` (size in metres, budgets, output path, `kind`).
2. **Pick the kind.** `blockout`: a level, written as `blockout.json`. `import`: a model from outside (record its licence; no licence, no import).
   `build`: a `build.py` whose `build()` makes the objects. Copy the closest example folder.
3. **Build:** `tools/blender/build.sh <name>`. Read every line: passed, failed or unverified.
4. **Look** at the review images and `app.png`. A picture nobody looked at is not a passed look.
5. Fix the brief or the script, not the `.blend`, and build again.

Nothing copied from an existing game.
