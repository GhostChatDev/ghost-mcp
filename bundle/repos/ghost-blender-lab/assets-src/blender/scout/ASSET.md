# CH_Scout

- **What:** the player character for small 3D web games: an original, blocky low-poly figure (blue suit, dark legs,
  a visor so its facing reads from above).
- **Size:** 1.2 m tall, 0.53 m wide with arms, 0.25 m deep; origin between the feet; faces -Y in Blender (+Z in glTF).
- **Rig:** 9 bones (hips, spine, head, two arms, two upper legs, two shins); every box bound to one bone (rigid).
- **Clips (24 fps, all loop):** Idle 2 s (breathing, small arm sway), Walk 1 s, Run 2/3 s (bigger stride, lean).
- **Budget:** 300 triangles, 3 materials, no textures, 120 KB, 12 bones.
- **Used by:** `play.html` (Idle standing, Walk under 2 m/s, Run above, cross-faded, facing where it moves).
