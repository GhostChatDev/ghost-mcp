// Greedy meshing: one chunk's visible block faces, merged into as few rectangles as possible (faces of the same
// tile, facing the same way, side by side become one quad). Plain arrays out, no three.js, so the checks can test
// it: the merged quads must cover exactly the faces a block-by-block mesher would draw.
//   get(x, y, z) -> block id at chunk-local coordinates (x and z may be -1 or CS: the neighbours)
import { CS, H, tileOf } from "./world.js";

export function meshChunk(get) {
  const dims = [CS, H, CS];
  const pos = [], nor = [], tile = [], idx = [];
  let quads = 0, area = 0;
  for (let d = 0; d < 3; d++) {
    const u = (d + 1) % 3, v = (d + 2) % 3;
    const x = [0, 0, 0], q = [0, 0, 0];
    q[d] = 1;
    const mask = new Int16Array(dims[u] * dims[v]);
    for (x[d] = -1; x[d] < dims[d];) {
      // The mask: for each cell of this slice, the tile of the face between x and x + q (+ facing +d, - facing -d).
      let n = 0;
      for (x[v] = 0; x[v] < dims[v]; x[v]++) for (x[u] = 0; x[u] < dims[u]; x[u]++, n++) {
        const a = x[d] >= 0 ? get(x[0], x[1], x[2]) : (d === 1 ? 9 : get(x[0], x[1], x[2]));
        const b = x[d] < dims[d] - 1 ? get(x[0] + q[0], x[1] + q[1], x[2] + q[2]) : (d === 1 ? 0 : get(x[0] + q[0], x[1] + q[1], x[2] + q[2]));
        const mine = (side) => (side === 0 ? x[d] >= 0 : x[d] < dims[d] - 1);   // only faces of this chunk's blocks
        if (a && !b && mine(0)) mask[n] = tileOf(a, d * 2) + 1;
        else if (b && !a && mine(1)) mask[n] = -(tileOf(b, d * 2 + 1) + 1);
        else mask[n] = 0;
      }
      x[d]++;
      // Grow rectangles over the mask.
      n = 0;
      for (let j = 0; j < dims[v]; j++) for (let i = 0; i < dims[u];) {
        const m = mask[n];
        if (!m) { i++; n++; continue; }
        let w = 1;
        while (i + w < dims[u] && mask[n + w] === m) w++;
        let h = 1, done = false;
        for (; j + h < dims[v]; h++) {
          for (let k = 0; k < w; k++) if (mask[n + k + h * dims[u]] !== m) { done = true; break; }
          if (done) break;
        }
        x[u] = i; x[v] = j;
        const du = [0, 0, 0], dv = [0, 0, 0];
        du[u] = w; dv[v] = h;
        const base = pos.length / 3;
        const corner = [x[0], x[1], x[2]];
        pos.push(...corner, corner[0] + du[0], corner[1] + du[1], corner[2] + du[2],
          corner[0] + du[0] + dv[0], corner[1] + du[1] + dv[1], corner[2] + du[2] + dv[2], corner[0] + dv[0], corner[1] + dv[1], corner[2] + dv[2]);
        const nn = [0, 0, 0];
        nn[d] = m > 0 ? 1 : -1;
        for (let k = 0; k < 4; k++) { nor.push(...nn); tile.push(Math.abs(m) - 1); }
        if (m > 0) idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
        else idx.push(base, base + 2, base + 1, base, base + 3, base + 2);
        quads++; area += w * h;
        for (let l = 0; l < h; l++) for (let k = 0; k < w; k++) mask[n + k + l * dims[u]] = 0;
        i += w; n += w;
      }
    }
  }
  return { positions: new Float32Array(pos), normals: new Float32Array(nor), tiles: new Float32Array(tile), indices: new Uint32Array(idx), quads, area };
}

// The face count a block-by-block mesher would draw (for the checks).
export function countFaces(get) {
  let faces = 0;
  for (let y = 0; y < H; y++) for (let z = 0; z < CS; z++) for (let x = 0; x < CS; x++) {
    if (!get(x, y, z)) continue;
    for (const [dx, dy, dz] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
      const ny = y + dy;
      const other = ny < 0 ? 9 : ny >= H ? 0 : get(x + dx, ny, z + dz);
      if (!other) faces++;
    }
  }
  return faces;
}
