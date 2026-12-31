# Asset brief: SM_LumpyRock

A rock for a 3D browser game: kind `import`. It stands in for a model from an AI generator (such as Scenario) or a
download, and shows what the import step fixes.

- **Source:** `source.glb`, made by `tests/make_messy_model.py` on purpose the way outside models often arrive:
  centimetre-sized numbers (78 m across), 30 m off the origin, lying on its side under a rotated parent, two loose
  parts, 5,568 triangles, no UVs, with a camera and a light. Licence MIT (this repository); SHA-256 pinned in
  `asset.json`.
- **Made game-ready:** scaled so it is 0.9 m tall, origin at the bottom centre, camera and light dropped, parts joined,
  duplicate vertices merged, box UVs added, reduced to the budget.
- **Budgets:** ≤ 1,200 triangles (built: 1,164), 1 material, no textures, ≤ 80 KB (about 38 KB).
- **Orientation** is kept as the source has it: check the review images.
