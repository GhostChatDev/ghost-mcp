// Reads a Tiled map (.tmj / .json, "Export As") into what a game needs: layers, solid tiles, named places. No library.
//   node scripts/tiled.mjs            tests it          node scripts/tiled.mjs level.tmj      checks yours
// Use the engine's own loader where there is one (Phaser: this.load.tilemapTiledJSON). This is for the rest and for checking maps.
const FLIP_X = 0x80000000, FLIP_Y = 0x40000000, TURN = 0x20000000, HEX = 0x10000000; // the top four bits of a tile number are no number
export const tile = (gid) => ({ /* id: Tiled's number for the whole map; the picture in its tileset is id - firstgid */ id: (gid & ~(FLIP_X | FLIP_Y | TURN | HEX)) >>> 0, flipX: !!(gid & FLIP_X), flipY: !!(gid & FLIP_Y), turned: !!(gid & TURN) });
const props = (o) => Object.fromEntries((o.properties || []).map((p) => [p.name, p.value]));

export function readMap(json) {
  if (json.infinite) throw new Error("This map is infinite: Map > Map Properties > Infinite off, then export again");
  if (json.orientation !== "orthogonal") throw new Error(`Only square tiles here, this map is ${json.orientation}`);
  const { width: w, height: h, tilewidth: tw, tileheight: th } = json, map = { w, h, tw, th, layers: {}, places: [], solid: new Uint8Array(w * h) };
  if (json.tilesets.some((s) => s.source)) map.outside = json.tilesets.filter((s) => s.source).map((s) => s.source); // tiles marked solid stand in another file: embed the tileset on export
  const solidIds = new Set(json.tilesets.flatMap((s) => (s.tiles || []).filter((t) => props(t).solid).map((t) => t.id + s.firstgid)));
  const walk = (layers, dx = 0, dy = 0) => { for (const l of layers) {
    const x0 = dx + (l.offsetx || 0), y0 = dy + (l.offsety || 0);
    if (l.type === "group") walk(l.layers, x0, y0);
    else if (l.type === "tilelayer") {
      if (typeof l.data === "string") throw new Error(`Layer "${l.name}" is packed: Map Properties > Tile Layer Format > CSV, then export again`);
      map.layers[l.name] = l.data; const all = props(l).solid; l.data.forEach((g, i) => { const { id } = tile(g); if (id && (all || solidIds.has(id))) map.solid[i] = 1; });
    } else if (l.type === "objectgroup") for (const o of l.objects) // a tile object is held at its lower left corner, all others at the upper left
      map.places.push({ name: o.name, kind: o.type || o.class || "", x: x0 + o.x, y: y0 + o.y - (o.gid ? o.height : 0), w: o.width, h: o.height, ...props(o) });
  } }; walk(json.layers);
  map.isSolid = (x, y) => { const a = Math.floor(x / tw), b = Math.floor(y / th); return a < 0 || b < 0 || a >= w || b >= h || map.solid[b * w + a] === 1; }; // outside is a wall
  map.place = (name) => { const p = map.places.find((o) => o.name === name); if (!p) throw new Error(`The map has no place called "${name}". It has: ${map.places.map((o) => o.name).join(", ") || "none"}`); return p; };
  return map;
}
/** Moves a box, one way after the other, and stops at solid tiles. Fast things go in steps, so nothing passes through a wall. */
export function move(map, box, dx, dy) {
  const free = (x, y) => { for (let v = y; ; v = Math.min(v + map.th, y + box.h - 0.01)) { for (let u = x; ; u = Math.min(u + map.tw, x + box.w - 0.01)) { if (map.isSolid(u, v)) return false; if (u >= x + box.w - 0.01) break; } if (v >= y + box.h - 0.01) return true; } };
  const hit = { x: false, y: false }, steps = Math.max(1, Math.ceil(Math.max(Math.abs(dx) / map.tw, Math.abs(dy) / map.th) * 2));
  for (let i = 0; i < steps; i++) {
    if (dx && !hit.x) { if (free(box.x + dx / steps, box.y)) box.x += dx / steps; else { hit.x = true; box.x = dx > 0 ? Math.ceil((box.x + box.w - 0.02) / map.tw) * map.tw - box.w : Math.floor(box.x / map.tw + 1e-6) * map.tw; } }
    if (dy && !hit.y) { if (free(box.x, box.y + dy / steps)) box.y += dy / steps; else { hit.y = true; box.y = dy > 0 ? Math.ceil((box.y + box.h - 0.02) / map.th) * map.th - box.h : Math.floor(box.y / map.th + 1e-6) * map.th; } }
  }
  return hit;
}
/** Faults of a level in words: no start, a place inside a wall, an exit nobody can walk to (seen from above). */
export function check(map, { start = "start", exit = "exit", walk = true } = {}) {
  const bad = map.outside ? [`the tileset ${map.outside.join(", ")} is in its own file: tiles marked solid there are not seen (embed it when you export)`] : [], at = (n) => map.places.find((p) => p.name === n), cell = (p) => [Math.floor((p.x + p.w / 2) / map.tw), Math.floor((p.y + p.h / 2) / map.th)];
  for (const n of [start, exit]) if (!at(n)) bad.push(`no place called "${n}"`); for (const p of map.places) { const [x, y] = cell(p); if (map.isSolid(x * map.tw, y * map.th)) bad.push(`"${p.name || p.kind}" stands in a wall or outside the map`); }
  if (!map.solid.includes(1)) bad.push("nothing is solid: give a layer or single tiles the property solid = true (bool)");
  if (walk && !bad.length) { const seen = new Set([cell(at(start)).join()]), todo = [cell(at(start))]; for (const [x, y] of todo) for (const [u, v] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) if (!seen.has(`${u},${v}`) && !map.isSolid(u * map.tw, v * map.th)) { seen.add(`${u},${v}`); todo.push([u, v]); } if (!seen.has(cell(at(exit)).join())) bad.push("no way from the start to the exit (a jump-and-run? check(map, { walk: false }))"); }
  return bad;
}

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("tiled.mjs")) {
  if (process.argv[2]) { const { readFileSync } = await import("node:fs"); const bad = check(readMap(JSON.parse(readFileSync(process.argv[2], "utf8")))); console.log(bad.join("\n") || "PASS: start, exit and a way between them"); process.exit(bad.length ? 1 : 0); }
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } };
  const rows = ["######", "#s.#e#", "#..#.#", "#....#", "######"], json = { infinite: false, orientation: "orthogonal", width: 6, height: 5, tilewidth: 16, tileheight: 16, tilesets: [{ firstgid: 1, tiles: [{ id: 1, properties: [{ name: "solid", type: "bool", value: true }] }] }],
    layers: [{ type: "group", offsetx: 0, layers: [{ type: "tilelayer", name: "ground", data: rows.join("").split("").map((c, i) => (c === "#" ? (i % 2 ? 2 : 2 + FLIP_X) : 1)) }] }, { type: "objectgroup", name: "places", objects: [{ name: "start", type: "spawn", x: 16, y: 16, width: 16, height: 16 }, { name: "exit", gid: 1, x: 64, y: 32, width: 16, height: 16, properties: [{ name: "to", value: "cellar" }] }] }] };
  const map = readMap(json); is(tile(2 + FLIP_X).id === 2 && tile(2 + FLIP_X).flipX && map.isSolid(0, 0) && map.isSolid(16, 0), "a mirrored tile is the same tile"); is(map.place("exit").y === 16 && map.place("exit").to === "cellar", "a tile object is held at its foot"); is(check(map).length === 0, `sound: ${check(map)}`);
  const box = { x: 18, y: 18, w: 12, h: 12 }; is(move(map, box, 500, 0).x && Math.abs(box.x + box.w - 48) < 1e-6, `stops at the wall at any speed: ${box.x}`); is(move(map, box, -500, 0).x && box.x === 16, "and at the other one"); move(map, box, 0, 500); is(Math.abs(box.y + box.h - 64) < 1e-6 && !move(map, box, 20, 0).x, "stands on the floor and still slides along it");
  const slow = { x: 36, y: 34, w: 12, h: 12 }; for (let i = 0; i < 9; i++) move(map, slow, 0.005, 0); move(map, slow, 1, 0); is(Math.abs(slow.x - 36) < 0.03, `tiny steps never lead into the wall: ${slow.x}`);
  const spoil = (f) => { const c = structuredClone(json); f(c); return check(readMap(c)).join(" "); }; is(/no way/.test(spoil((c) => { c.layers[0].layers[0].data[21] = 2; })), "a shut way"); is(/stands in a wall/.test(spoil((c) => { c.layers[1].objects[0].x = 0; })), "a start in the wall"); is(/no place called "exit"/.test(spoil((c) => { c.layers[1].objects.pop(); })), "no exit");
  let packed = ""; try { readMap({ ...json, layers: [{ type: "tilelayer", name: "g", data: "eJw=" }] }); } catch (e) { packed = e.message; } is(/CSV/.test(packed), "a packed map says what to do");
  console.log("PASS: mirrored tiles, groups, places, walls at any speed, and three planted faults are found");
}
