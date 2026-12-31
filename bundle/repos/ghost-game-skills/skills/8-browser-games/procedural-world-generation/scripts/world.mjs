// Rooms and corridors from a seed, checked before anybody plays them. No library.  node scripts/world.mjs [seed]  tests it and draws one.
// The same seed gives the same world on every computer: one generator goes through all passes, Math.random() nowhere.

/** Numbers 0..1 from a seed (a number or a word). One for each world, handed from pass to pass. */
export function dice(seed) {
  let a = 2166136261; for (const c of String(seed)) a = Math.imul(a ^ c.charCodeAt(0), 16777619);
  const roll = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return Object.assign(roll, { int: (lo, hi) => lo + Math.floor(roll() * (hi - lo + 1)), of: (list) => list[Math.floor(roll() * list.length)] });
}

const PASSES = [
  function rooms(w, roll) { // no two touch: a wall of one tile stays between them
    for (let i = 0; i < 200 && w.rooms.length < w.want; i++) {
      const r = { w: roll.int(4, 8), h: roll.int(3, 6) }; r.x = roll.int(1, w.wide - r.w - 1); r.y = roll.int(1, w.high - r.h - 1);
      if (w.rooms.every((o) => r.x > o.x + o.w || o.x > r.x + r.w || r.y > o.y + o.h || o.y > r.y + r.h)) { w.rooms.push(r); for (let y = r.y; y < r.y + r.h; y++) for (let x = r.x; x < r.x + r.w; x++) w.tiles[y][x] = "."; }
    }
  },
  function ways(w, roll) { // each room to the nearest one that is joined already, and two more: a ring is nicer than a dead end
    const mid = (r) => [r.x + (r.w >> 1), r.y + (r.h >> 1)], far = (a, b) => Math.abs(mid(a)[0] - mid(b)[0]) + Math.abs(mid(a)[1] - mid(b)[1]);
    const dig = (a, b) => { let [x, y] = mid(a); const [u, v] = mid(b), flat = roll() < 0.5; const go = (side) => { while (side ? x !== u : y !== v) { if (side) x += Math.sign(u - x); else y += Math.sign(v - y); if (w.tiles[y][x] === "#") w.tiles[y][x] = "."; } }; go(flat); go(!flat); };
    const joined = [w.rooms[0]], open = w.rooms.slice(1);
    while (open.length) { let best; for (const a of joined) for (const b of open) if (!best || far(a, b) < far(...best)) best = [a, b]; dig(...best); joined.push(best[1]); open.splice(open.indexOf(best[1]), 1); }
    for (let i = 0; i < 2 && w.rooms.length > 2; i++) dig(roll.of(w.rooms), roll.of(w.rooms));
    w.start = mid(w.rooms[0]); const d = reach(w, w.start); w.exit = w.rooms.map(mid).sort((p, q) => d[q[1]][q[0]] - d[p[1]][p[0]])[0]; // the exit is the farthest room
  },
  function things(w, roll) { // never on the start, the exit or each other; the key is not next to the door
    const d = reach(w, w.start), free = []; w.tiles.forEach((row, y) => row.forEach((c, x) => { if (c === "." && d[y][x] > 3 && !(x === w.exit[0] && y === w.exit[1])) free.push([x, y]); }));
    const take = () => free.splice(Math.floor(roll() * free.length), 1)[0]; w.key = take(); w.foes = Array.from({ length: Math.min(w.rooms.length, free.length >> 3) }, take);
  },
];

/** Steps from a place to every tile, -1 where nobody gets: the check and the pathfinding in one. */
export function reach(w, [x, y]) {
  const d = w.tiles.map((r) => r.map(() => -1)), todo = [[x, y]]; d[y][x] = 0;
  for (const [a, b] of todo) for (const [u, v] of [[a + 1, b], [a - 1, b], [a, b + 1], [a, b - 1]]) if (w.tiles[v]?.[u] === "." && d[v][u] < 0) { d[v][u] = d[b][a] + 1; todo.push([u, v]); }
  return d;
}
/** What must be true of every world, in words. [] = good. Write your own promises here first. */
export function faults(w) {
  if (w.rooms.length < 4) return ["fewer than four rooms"]; const d = reach(w, w.start), at = ([x, y]) => d[y][x], bad = [];
  if (at(w.exit) < 12) bad.push("the exit is too near"); if (!w.key || at(w.key) < 0) bad.push("the key cannot be reached"); if (w.foes.some((f) => at(f) < 4)) bad.push("a foe stands at the start");
  if (w.tiles.some((r, y) => r.some((c, x) => c === "." && d[y][x] < 0))) bad.push("a part nobody reaches"); return bad;
}
/** The world of this seed. A bad one is thrown away and the next is made, at most 50 times. */
export function world(seed, { wide = 48, high = 26, want = 9 } = {}) {
  for (let go = 0; go < 50; go++) { const w = { seed, go, wide, high, want, rooms: [], tiles: Array.from({ length: high }, () => Array(wide).fill("#")) }, roll = dice(`${seed}/${go}`); PASSES[0](w, roll); if (w.rooms.length < 4) continue; PASSES[1](w, roll); PASSES[2](w, roll); if (!faults(w).length) return w; }
  throw new Error(`Seed ${seed}: 50 worlds and none keeps the promises. The map is too small for ${want} rooms.`);
}

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("world.mjs")) {
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } }, text = (w) => JSON.stringify(w);
  is(text(world("harbour")) === text(world("harbour")), "same seed, same world"); is(text(world(1)) !== text(world(2)), "another seed, another world");
  const t = Date.now(); let again = 0; for (let s = 0; s < 500; s++) { const w = world(s); again += w.go; is(!faults(w).length, `seed ${s}`); } const ms = (Date.now() - t) / 500;
  const shut = world(7); shut.tiles[shut.exit[1]][shut.exit[0]] = "."; for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) shut.tiles[shut.exit[1] + y][shut.exit[0] + x] = "#"; is(faults(shut).length, "a walled-in exit is noticed");
  let small = ""; try { world(1, { wide: 14, high: 10 }); } catch (e) { small = e.message; } is(/too small/.test(small), "says so when the map is too small");
  const w = world(process.argv[2] ?? "harbour"), show = w.tiles.map((r) => [...r]); for (const [c, p] of [["K", w.key], ["S", w.start], ["E", w.exit], ...w.foes.map((f) => ["f", f])]) show[p[1]][p[0]] = c; console.log(show.map((r) => r.join("")).join("\n"));
  console.log(`PASS: 500 seeds keep every promise (${again} were made again), ${ms.toFixed(1)} ms each, same seed same world`);
}
