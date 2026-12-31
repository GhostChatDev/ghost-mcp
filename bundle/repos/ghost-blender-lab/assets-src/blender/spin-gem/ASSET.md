# Asset brief: SM_SpinGem

- **What it is:** a low-poly gem pickup that spins and bobs on a loop. Original, built in `build.py`.
- **Size:** 0.44 × 0.44 × 0.48 m, origin at the bottom; it rests on the ground at the start of its clip.
- **Animation:** one clip, `Idle`, 2 s at 24 fps (frames 0 to 48): a full turn and a 6 cm bob, linear keys, ending
  where it starts. Object animation (keyframes on the object), not a rig. A three.js game plays it with
  `new THREE.AnimationMixer(gltf.scene).clipAction(gltf.animations[0]).play()`.
- **Budgets:** ≤ 100 triangles (built: 32), 2 materials, no textures, ≤ 40 KB (about 7 KB).
