---
name: ghost-game-ready
description: "Says whether a 3D model is ready for a game: real size, triangle and material budgets, grounded, loads in three.js, licence recorded. Use before putting any .glb into a game, or when someone asks \"is this model ready\"."
---
# Is it ready?

1. For an asset of the lab: `tools/blender/build.sh <name>` and read `dist/<name>/report.json`. Any `failed` means not ready.
2. For a loose `.glb` (with ghost-mcp): `check_3d_asset` with the budgets and height you want.
3. Report passed, failed and unverified apart. Looks are unverified until a person or you have looked at a picture of it.
