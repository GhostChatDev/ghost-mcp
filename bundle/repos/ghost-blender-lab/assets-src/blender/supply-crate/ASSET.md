# Asset brief: SM_SupplyCrate

Filled from `ghost-project-template/references/blender-pipeline/ASSET.template.md`. Machine-readable budgets: `asset.json`.

## What it is

- **Asset name:** `SM_SupplyCrate`
- **What it is:** a low-poly wooden supply crate with dark corner posts and rails, for a 3D browser game.
- **Original work:** a generic crate built from boxes in `build.py`; based on no existing game's model.
- **Where it appears:** `index.html` (the lab's viewer); any three.js game can load `assets/supply-crate.glb`.
- **Static or animated:** static.

## Size and placement

- **Size:** 0.82 × 0.82 × 0.80 m (posts included).
- **Units:** 1 Blender unit = 1 m.
- **Pivot / origin:** bottom centre; sits on the ground at height 0.
- **Axes:** built Z-up in Blender; the glTF export gives +Y up in three.js.
- **How it is seen:** from above at about 35-45°, 1-10 m away. The underside is never seen.

## Look

- **Style:** low poly, flat colours (`ghost-skills` `art-styles`).
- **Palette:** planks `#B9824B`, posts and rails `#5A3B22`.
- **Textures:** none. Box-projected UVs are kept so a texture can be added later.
- **Reference images:** none.

## Budgets

- **Triangles:** ≤ 300 (built: 156)
- **Materials:** ≤ 2 (built: 2)
- **Textures:** 0
- **File size:** ≤ 60 KB (built: about 13 KB)

## Delivery

- **Export preset:** `gltf` (plain GLB, no compression).
- **Output path:** `assets/supply-crate.glb`.
- **If loading fails:** the viewer shows a red wireframe placeholder and a message.

## Done means

- The two builds in one run are identical, and the committed `.glb` is byte-for-byte what `build.py` makes.
- Size within 1 cm, origin at the bottom, budgets met.
- Upstream `qa_check` passes (one accepted warning: stacked UVs, since there are no textures to bake).
- glTF validator: 0 errors. The viewer loads it with no console error, at the right size, on the ground.
- A missing file shows the placeholder.
- A person has looked at `review-solid.png`, `review-wire.png` and `app.png`.

## Record

- Upstream skills revision: `ab601e27a247c18773924188eb580f81c561b249`
- Blender: bpy 5.3.0 (PyPI), Python 3.13
- Script: `build.py` in this folder
- QA results: in the `blender-assets` workflow artifact (`dist/supply-crate/report.json`) and the run's summary.
