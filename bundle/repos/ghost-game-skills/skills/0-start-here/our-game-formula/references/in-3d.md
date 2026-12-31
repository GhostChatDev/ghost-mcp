# The formula in Godot 3D

**Not proven in a finished game.** The source game draws 3D bodies into a 2D world. What follows is reasoned from that and from the
Godot 4 documentation. The class names exist in Godot 4.4.1; the recipes were not built or filmed.

| Craft line | In Godot 3D | First thing to look at |
|---|---|---|
| 1 wind, snap, stop, settle | Moves as data in steps. Drive `AnimationTree` or `AnimationPlayer` from your own 60 step clock. For hit stop, stop advancing the fighters' animation and movement for N steps; leave input and camera running | a press during the stop is not lost |
| 2 body throws | Twist spread over several spine bones, not one; feet by IK (`SkeletonIK3D` in 4.4, check what your version offers) | silhouette from the game camera and the side |
| 3 one instant | One `on_hit` call starts stop, camera kick, flash, particles, sound | film at quarter speed |
| 4 nothing pops | Short blends; never blend the start of a blow | a pose jump in one step |
| 5 true path | `BoneAttachment3D` on the weapon; sweep `ShapeCast3D` from last step's point to this one; build the trail from the same points | a thin fast blade does not pass through a foe |
| 6 elements | Fire: upright cards. Water: smooth mesh plus drop particles. Ice and earth: small solid meshes. Wind: thin ribbons. Light: cards with a little glow | tell them apart in grey |
| 7 colour and light apart | Plain albedo; one `DirectionalLight3D`, `WorldEnvironment` for sky, ambient and fog, one table per hour | the same room at noon and night |
| 8 hero never lost | Outline: a second material in `next_pass`, unshaded, front faces culled, `grow` on; rim light from the light or a shader; calm values behind fights | a phone at low brightness |
| 9 fair | Ground marks and sound placed in space (`AudioStreamPlayer3D`); an edge arrow for a foe out of view; no attack from off screen | camera turned away from the foe |
| 10 film it | Fixed camera and seed for films; rule players read positions, not pixels | |

Also needed in 3D and absent in 2D:

- **Camera:** `SpringArm3D` for walls, a limit on turn speed, a lock on one target. Nothing moves when the player stands still.
- **Aim help:** turn the attack a little toward the chosen foe in the first startup steps, never after contact.
- **Depth is hard to judge:** wider hit shapes than the picture, a soft shadow under everything that jumps.
- **Cost:** decide the renderer in week one (Compatibility for old phones and the web, Mobile for newer phones) and test the
  outline and the effects in it. Count draw calls and triangles with the engine's monitors, on the phone.
- **Art:** one rigged body and 5 moves before a second character.

Order: gray capsules and boxes with the camera first (step 3 is mostly camera in 3D), then one hero, one foe, one room.
Read `godot-3d-essentials`, `godot-3d-models-in-game`, `blender-rig-and-moves`.
