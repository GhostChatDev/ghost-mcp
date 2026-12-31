// The city's layout, as plain data (no drawing): an endless grid of roads and blocks, the same every time for the
// same seed. A block (one "chunk") is BLOCK metres square; roads run along every multiple of BLOCK in x and z.
// Everything a car or a walker can bump into comes from here, so the rules, the drawing and the checks agree.
//
//   road centre lines: x = i * BLOCK (north-south roads), z = j * BLOCK (east-west roads)
//   |<- road (ROAD_HALF each side) ->|<- sidewalk ->|<- lot (buildings, parks) ->|
//   Traffic keeps to the right: a car heading north uses x = i*BLOCK + LANE, heading south x = i*BLOCK - LANE;
//   heading east z = j*BLOCK + LANE, heading west z = j*BLOCK - LANE.
export const BLOCK = 48, ROAD_HALF = 5, SIDEWALK = 8, LANE = 2.5, WALK_LINE = 6.5;
export const SEED = 20261202;

export function hash(a, b, c = 0) {
  let h = Math.imul(a | 0, 374761393) ^ Math.imul(b | 0, 668265263) ^ Math.imul(c | 0, 2246822519) ^ SEED;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export const chunkOf = (v) => Math.floor(v / BLOCK);

// The block whose low corner is (i*BLOCK, j*BLOCK): a park, a plaza or buildings. Taller toward the middle.
const cache = new Map();
export function layout(i, j) {
  const key = `${i},${j}`;
  if (cache.has(key)) return cache.get(key);
  const x0 = i * BLOCK + SIDEWALK, z0 = j * BLOCK + SIDEWALK, size = BLOCK - 2 * SIDEWALK;   // the lot: 32 m square
  const downtown = Math.max(Math.abs(i + 0.5), Math.abs(j + 0.5)) < 3;
  const r = hash(i, j, 1);
  const kind = i === 0 && j === 0 ? "plaza" : r < (downtown ? 0.06 : 0.16) ? "park" : r < (downtown ? 0.1 : 0.2) ? "plaza" : "buildings";
  const out = { i, j, kind, buildings: [], trees: [], lamps: [] };
  if (kind === "buildings") {
    // Split the lot into one, two or four plots; each gets a building set back 1 m from its edges.
    const split = hash(i, j, 2), plots = [];
    const h2 = size / 2;
    if (split < 0.2) plots.push([0, 0, size, size]);
    else if (split < 0.45) plots.push([0, 0, h2, size], [h2, 0, h2, size]);
    else if (split < 0.7) plots.push([0, 0, size, h2], [0, h2, size, h2]);
    else plots.push([0, 0, h2, h2], [h2, 0, h2, h2], [0, h2, h2, h2], [h2, h2, h2, h2]);
    plots.forEach(([px, pz, pw, pd], k) => {
      const hr = hash(i, j, 10 + k);
      const h = downtown ? 22 + Math.floor(hr * 13) * 3.2 : 6.4 + Math.floor(hr * 6) * 3.2;
      const inset = 1 + Math.floor(hash(i, j, 20 + k) * 2);
      out.buildings.push({ x: x0 + px + inset, z: z0 + pz + inset, w: pw - 2 * inset, d: pd - 2 * inset, h, color: Math.floor(hash(i, j, 30 + k) * 6) });
    });
  } else if (kind === "park") {
    for (let k = 0; k < 9; k++) out.trees.push({ x: x0 + 4 + hash(i, j, 40 + k) * (size - 8), z: z0 + 4 + hash(i, j, 60 + k) * (size - 8), s: 0.8 + hash(i, j, 80 + k) * 0.6 });
  } else {
    out.trees.push({ x: x0 + 6, z: z0 + 6, s: 1 }, { x: x0 + size - 6, z: z0 + 6, s: 1 }, { x: x0 + 6, z: z0 + size - 6, s: 1 }, { x: x0 + size - 6, z: z0 + size - 6, s: 1 });
  }
  // Street lamps at the four corners of the sidewalk.
  for (const [dx, dz] of [[0, 0], [1, 0], [0, 1], [1, 1]]) out.lamps.push({ x: i * BLOCK + (dx ? BLOCK - 6.2 : 6.2), z: j * BLOCK + (dz ? BLOCK - 6.2 : 6.2) });
  if (cache.size > 400) cache.delete(cache.keys().next().value);
  cache.set(key, out);
  return out;
}

// What stands at a point (for collisions): the building whose footprint, grown by r, holds the point.
export function buildingAt(x, z, r = 0) {
  const b = layout(chunkOf(x), chunkOf(z));
  for (const s of b.buildings) if (x > s.x - r && x < s.x + s.w + r && z > s.z - r && z < s.z + s.d + r) return s;
  return null;
}
// Push a circle (x, z, r) out of the buildings near it. Returns the push { x, z } (0, 0 when nothing was hit).
export function pushOut(p, r) {
  let px = 0, pz = 0;
  for (const di of [-1, 0, 1]) for (const dj of [-1, 0, 1]) {
    for (const s of layout(chunkOf(p.x) + di, chunkOf(p.z) + dj).buildings) {
      const qx = Math.max(s.x, Math.min(p.x, s.x + s.w)), qz = Math.max(s.z, Math.min(p.z, s.z + s.d));
      let dx = p.x - qx, dz = p.z - qz, d = Math.hypot(dx, dz);
      if (d >= r) continue;
      if (d < 1e-6) {                                   // the centre is inside: leave by the nearest side
        const sides = [[p.x - s.x, -1, 0], [s.x + s.w - p.x, 1, 0], [p.z - s.z, 0, -1], [s.z + s.d - p.z, 0, 1]].sort((a, b) => a[0] - b[0]);
        dx = sides[0][1]; dz = sides[0][2]; d = 0;
        const push = sides[0][0] + r;
        p.x += dx * push; p.z += dz * push; px += dx * push; pz += dz * push;
        continue;
      }
      const push = r - d;
      p.x += (dx / d) * push; p.z += (dz / d) * push; px += (dx / d) * push; pz += (dz / d) * push;
    }
  }
  return { x: px, z: pz };
}
// Is this point on a road (between the kerbs)?
export function onRoad(x, z) {
  const ox = Math.abs(x - Math.round(x / BLOCK) * BLOCK), oz = Math.abs(z - Math.round(z / BLOCK) * BLOCK);
  return ox < ROAD_HALF || oz < ROAD_HALF;
}
// A point in the right-hand lane of a road near (x, z), for job markers and spawning cars.
export function laneSpot(x, z, rnd) {
  if (rnd() < 0.5) {
    const i = Math.round(x / BLOCK), dir = rnd() < 0.5 ? 1 : -1;
    const zz = Math.floor(z / BLOCK) * BLOCK + 14 + rnd() * (BLOCK - 28);
    return { x: i * BLOCK - dir * LANE, z: zz, axis: "z", road: i, dir };
  }
  const j = Math.round(z / BLOCK), dir = rnd() < 0.5 ? 1 : -1;
  const xx = Math.floor(x / BLOCK) * BLOCK + 14 + rnd() * (BLOCK - 28);
  return { x: xx, z: j * BLOCK + dir * LANE, axis: "x", road: j, dir };
}
// The route a driver takes to a point on a road: along the current road to a crossing, then across, then along.
// Returns waypoints (crossing centres, then the goal).
export function route(from, to) {
  const near = (v) => Math.round(v / BLOCK);
  const ew = (p) => Math.abs(p.z - near(p.z) * BLOCK) < Math.abs(p.x - near(p.x) * BLOCK);    // on an east-west road
  if (ew(from)) {
    const j = near(from.z);
    if (ew(to) && near(to.z) === j) return [to];
    const i = near(to.x);
    return ew(to) ? [{ x: i * BLOCK, z: j * BLOCK }, { x: i * BLOCK, z: near(to.z) * BLOCK }, to] : [{ x: i * BLOCK, z: j * BLOCK }, to];
  }
  const i = near(from.x);
  if (!ew(to) && near(to.x) === i) return [to];
  const j = near(to.z);
  return ew(to) ? [{ x: i * BLOCK, z: j * BLOCK }, to] : [{ x: i * BLOCK, z: j * BLOCK }, { x: near(to.x) * BLOCK, z: j * BLOCK }, to];
}
// Where you start: on the north sidewalk of the plaza block, facing north, with open pavement to the east.
export const START = { x: 14, z: WALK_LINE, yaw: 0 };
export const START_CAR = { x: 24, z: LANE, yaw: -Math.PI / 2 };   // your van, in the eastbound lane beside you
