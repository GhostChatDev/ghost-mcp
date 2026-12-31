# Asset brief: LV_ArenaBlockout

A greybox arena for a small 3D action game: kind `blockout` (the plan is `blockout.json`).

- **What it is:** a 12 × 12 m walled arena with side openings, a raised platform reached by a ramp, two pillars and a
  low wall for cover, and a lava strip. The player starts at `spawn`, the goal is on the platform.
- **Original work:** laid out for this repository; based on no existing game's level.
- **Markers:** `MK_spawn`, `MK_goal` (empty nodes in the `.glb`; a three.js game finds them with
  `gltf.scene.getObjectByName("MK_spawn")`).
- **Prop slots:** `PROP_supply_crate_1`, `PROP_supply_crate_2`: the game puts `assets/supply-crate.glb` there.
- **Colours** (greybox, one per type): floor `#9AA5B1`, wall `#5F6B7A`, platform `#D6B85A`, ramp `#7FA7D9`,
  cover `#B07A5A`, hazard `#D9544D`.
- **Budgets:** ≤ 1,500 triangles (built: 192), ≤ 7 materials (6), no textures, ≤ 150 KB (about 20 KB).
- **Not proven:** that spawn reaches goal. The plan checks cannot walk it; play it.
