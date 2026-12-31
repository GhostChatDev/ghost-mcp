// The voxel world as plain data (no drawing): blocks, the terrain generator and the edits on top of it.
// A chunk is CS x CS columns of H blocks, stored as a Uint8Array indexed x + z * CS + y * CS * CS (local x, z).
// The same seed always makes the same world; digging and building are edits kept apart from it (and saved).
export const CS = 16, H = 48;
export const B = { AIR: 0, GRASS: 1, DIRT: 2, STONE: 3, SAND: 4, LOG: 5, LEAVES: 6, CRYSTAL: 7, PLANK: 8, BEDROCK: 9 };
export const NAMES = ["Air", "Grass", "Dirt", "Stone", "Sand", "Log", "Leaves", "Glimmer", "Plank", "Bedrock"];
export const HARD = [0, 0.35, 0.35, 0.9, 0.3, 0.6, 0.15, 1.1, 0.5, Infinity];     // seconds to dig with bare hands
// What a dug block gives you (grass gives dirt; glimmer is counted, not carried).
export const DROPS = [0, B.DIRT, B.DIRT, B.STONE, B.SAND, B.LOG, B.LEAVES, 0, B.PLANK, 0];
// Texture tile for each block and face direction (0 +x, 1 -x, 2 +y top, 3 -y bottom, 4 +z, 5 -z).
export const TILES = 11;
export function tileOf(id, dir) {
  if (id === B.GRASS) return dir === 2 ? 0 : dir === 3 ? 2 : 1;
  if (id === B.LOG) return dir === 2 || dir === 3 ? 6 : 5;
  return [0, 0, 2, 3, 4, 5, 7, 8, 9, 10][id];
}

export function hash(x, y, z, seed) {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(z | 0, 2246822519) ^ Math.imul(seed | 0, 1597334677);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
// Smooth value noise in 2D, and a few octaves of it.
function noise(x, z, seed) {
  const xi = Math.floor(x), zi = Math.floor(z), fx = x - xi, fz = z - zi;
  const s = (t) => t * t * (3 - 2 * t), u = s(fx), v = s(fz);
  const a = hash(xi, 0, zi, seed), b = hash(xi + 1, 0, zi, seed), c = hash(xi, 0, zi + 1, seed), d = hash(xi + 1, 0, zi + 1, seed);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
const fbm = (x, z, seed) => noise(x, z, seed) * 0.6 + noise(x * 2.1, z * 2.1, seed + 1) * 0.28 + noise(x * 4.3, z * 4.3, seed + 2) * 0.12;
// The ground's top block height at a column: rolling hills, sand by the low ground.
export const heightAt = (x, z, seed) => Math.max(5, Math.min(H - 12, Math.floor(10 + fbm(x / 48, z / 48, seed) * 16 + fbm(x / 13, z / 13, seed + 7) * 4)));
export const SAND_BELOW = 13;

export function generate(cx, cz, seed) {
  const data = new Uint8Array(CS * CS * H);
  const at = (x, y, z) => x + z * CS + y * CS * CS;
  for (let x = 0; x < CS; x++) for (let z = 0; z < CS; z++) {
    const wx = cx * CS + x, wz = cz * CS + z, h = heightAt(wx, wz, seed);
    data[at(x, 0, z)] = B.BEDROCK;
    for (let y = 1; y <= h; y++) data[at(x, y, z)] = y === h ? (h < SAND_BELOW ? B.SAND : B.GRASS) : y > h - 4 ? (h < SAND_BELOW ? B.SAND : B.DIRT) : B.STONE;
    // Glimmer: mostly just under the ground, now and then showing at the top.
    for (let y = Math.max(2, h - 6); y <= h; y++) {
      const depth = h - y, p = depth === 0 ? 0.003 : 0.008;
      if (hash(wx, y, wz, seed + 99) < p) data[at(x, y, z)] = B.CRYSTAL;
    }
  }
  // Trees on grass, kept two blocks inside the chunk so a tree never spans two chunks.
  for (let x = 2; x < CS - 2; x++) for (let z = 2; z < CS - 2; z++) {
    const wx = cx * CS + x, wz = cz * CS + z, h = heightAt(wx, wz, seed);
    if (data[at(x, h, z)] !== B.GRASS || hash(wx, 7, wz, seed + 5) > 0.008) continue;
    const t = 4 + Math.floor(hash(wx, 8, wz, seed + 6) * 2);
    for (let y = h + 1; y <= h + t; y++) data[at(x, y, z)] = B.LOG;
    for (let dy = t - 1; dy <= t + 1; dy++) {
      const r = dy === t + 1 ? 1 : 2;
      for (let dx = -r; dx <= r; dx++) for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) === r && Math.abs(dz) === r && r === 2) continue;
        const y = h + dy;
        if (y < H && data[at(x + dx, y, z + dz)] === B.AIR) data[at(x + dx, y, z + dz)] = B.LEAVES;
      }
    }
  }
  return data;
}

// The world: generated chunks plus edits. get / set use world block coordinates.
export function createWorld(seed, edits = new Map()) {
  const chunks = new Map(), byChunk = new Map();       // byChunk: chunk key -> [[x, y, z, id]] edits in it
  const key = (cx, cz) => `${cx},${cz}`;
  const index = (k, id) => {
    const [x, y, z] = k.split(",").map(Number), ck = key(Math.floor(x / CS), Math.floor(z / CS));
    if (!byChunk.has(ck)) byChunk.set(ck, new Map());
    byChunk.get(ck).set(k, [x, y, z, id]);
  };
  for (const [k, id] of edits) index(k, id);
  const world = {
    seed, edits, chunks,
    chunk(cx, cz) {
      const k = key(cx, cz);
      let c = chunks.get(k);
      if (!c) {
        const data = generate(cx, cz, seed);
        c = { cx, cz, data, crystals: [] };
        for (const [x, y, z, id] of byChunk.get(k)?.values() ?? []) data[(x - cx * CS) + (z - cz * CS) * CS + y * CS * CS] = id;
        c.crystals = findCrystals(c);
        chunks.set(k, c);
      }
      return c;
    },
    get(x, y, z) {
      if (y < 0) return B.BEDROCK;
      if (y >= H) return B.AIR;
      const cx = Math.floor(x / CS), cz = Math.floor(z / CS);
      return world.chunk(cx, cz).data[(x - cx * CS) + (z - cz * CS) * CS + y * CS * CS];
    },
    set(x, y, z, id) {
      if (y < 1 || y >= H) return false;
      const cx = Math.floor(x / CS), cz = Math.floor(z / CS), c = world.chunk(cx, cz);
      c.data[(x - cx * CS) + (z - cz * CS) * CS + y * CS * CS] = id;
      edits.set(`${x},${y},${z}`, id);
      index(`${x},${y},${z}`, id);
      c.crystals = findCrystals(c);
      return true;
    },
    // Drop chunk data far from (cx, cz); edits stay, so it comes back the same.
    forget(cx, cz, radius) { for (const [k, c] of chunks) if (Math.abs(c.cx - cx) > radius || Math.abs(c.cz - cz) > radius) chunks.delete(k); },
  };
  return world;
}
// A fast block reader for meshing one chunk: its own data and its four neighbours', local coordinates.
export function chunkReader(world, cx, cz) {
  const self = world.chunk(cx, cz).data, west = world.chunk(cx - 1, cz).data, east = world.chunk(cx + 1, cz).data;
  const north = world.chunk(cx, cz - 1).data, south = world.chunk(cx, cz + 1).data, L = CS * CS;
  return (x, y, z) => {
    if (y < 0) return B.BEDROCK;
    if (y >= H) return B.AIR;
    if (x < 0) return west[CS - 1 + z * CS + y * L];
    if (x >= CS) return east[z * CS + y * L];
    if (z < 0) return north[x + (CS - 1) * CS + y * L];
    if (z >= CS) return south[x + y * L];
    return self[x + z * CS + y * L];
  };
}
function findCrystals(c) {
  const out = [];
  for (let i = 0; i < c.data.length; i++) if (c.data[i] === B.CRYSTAL) {
    const x = i % CS, z = Math.floor(i / CS) % CS, y = Math.floor(i / (CS * CS));
    out.push({ x: c.cx * CS + x, y, z: c.cz * CS + z });
  }
  return out;
}
// Where to stand at the start: the nearest grass column to (x, z) with no tree beside it.
export function spawnPoint(world, x = 8, z = 8) {
  for (let r = 0; r < 12; r++) for (let dx = -r; dx <= r; dx++) for (let dz = -r; dz <= r; dz++) {
    const px = x + dx, pz = z + dz, h = heightAt(px, pz, world.seed);
    if (world.get(px, h, pz) !== B.GRASS) continue;
    let clear = true;
    for (let ax = -1; ax <= 1; ax++) for (let az = -1; az <= 1; az++) for (let y = h + 1; y <= h + 3; y++) if (world.get(px + ax, y, pz + az) !== B.AIR) clear = false;
    if (clear) return { x: px + 0.5, y: h + 1, z: pz + 0.5 };
  }
  return { x: x + 0.5, y: heightAt(x, z, world.seed) + 1, z: z + 0.5 };
}
