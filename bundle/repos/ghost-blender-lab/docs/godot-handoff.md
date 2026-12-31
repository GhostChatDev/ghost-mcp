# Godot 4 handoff for a `.glb`

Passing the lab's checks does **not** prove that Godot imports the file cleanly. Check it by hand.

## 2. Where to place the `.glb` in a Godot project

Place exported `.glb` files under a dedicated asset folder inside your Godot project root (`res://`), matching the `asset_id`:

```text
res://assets/props/<asset_id>/<asset_id>.glb
```

For example, `treasure-chest.glb` goes in:

```text
res://assets/props/treasure-chest/treasure-chest.glb
```

When the editor focuses or runs `godot --headless --import`, Godot generates `treasure-chest.glb.import` alongside the file. Commit both the `.glb` and `.glb.import` files to version control.

## 3. Scale and orientation checks

- **Units:** 1 Blender unit = 1 meter = 1 Godot unit. Check `report.json` for the size.
- **Up axis:** glTF/GLB uses `+Y` up (`-Z` forward), which matches Godot 4's coordinate system. Blender converts `+Z` up to `+Y` up on glTF export automatically.
- **Pivot / origin:** Place the asset in a test 3D scene at `(0, 0, 0)`. Confirm the bottom of a floor prop rests on the `Y = 0` plane (its lowest point is at 0) rather than floating or sinking halfway through the floor.
- **Transform:** Ensure the root node in Godot has scale `(1, 1, 1)` and rotation `(0, 0, 0)`.

## 4. Materials and textures

- **PBR channels:** GLB exports Principled BSDF Base Color, Metallic, and Roughness into Godot's `StandardMaterial3D`.
- **Texture size limit:** Check that any embedded or external textures do not exceed the brief's budget.
- **UV layout:** inspect textured surfaces in Godot under neutral light; the checks do not judge stretching.

## 5. Collision is a separate task

- The lab makes no physics collision shapes.
- Do **not** use a high-triangle visual mesh as a concave trimesh collider for dynamic props unless intended.
- In Godot, choose one of:
  1. Create an inherited scene from the `.glb` and add a `StaticBody3D` with a simple `BoxShape3D` or `ConvexPolygonShape3D`.
  2. Use Godot's Scene Import dock (`Advanced...`) to generate simple box or convex collision shapes on import.

## 6. Rig and animation

Check `Skeleton3D`, and that every clip in `asset.json` is on the `AnimationPlayer` and loops.

## 7. Manual import verification checklist

Only mark Godot handoff as **passed** after a human or a verified Godot runner completes every item below:

- [ ] The asset's checks have no `failed` line.
- [ ] `<asset_id>.glb` copied into `res://assets/props/<asset_id>/` and imported without errors in the Godot Output panel.
- [ ] Asset placed at `(0, 0, 0)` next to a 1m × 1m × 1m reference `MeshInstance3D` box; proportions and ground contact match expectations.
- [ ] Materials appear intact under a `DirectionalLight3D` and `WorldEnvironment` (no missing-texture magenta, inverted normals, or unintended backface culling).
- [ ] Triangle count in Godot's Viewport `View Information` matches the budget (`max_triangles`).
- [ ] Collision shape added and tested against a character or raycast in a test scene.
