// Genre checks for the 3D starters: the rules that make each genre work, and playtests by its bot
// (tests/bots/<bot>.js) with a short balance report. Writes test-results/<folder>/genre.json.
//   node tests/genre.check.mjs <folder>     (<folder>/ghost.json: { "genre", "bot" })
import { mkdir, writeFile, readFile } from "node:fs/promises";
import path from "node:path";
import { start, g, press, screenIs, runBot } from "./lib.mjs";

const FOLDER = process.argv[2];
const OUT = path.join("test-results", FOLDER);
await mkdir(OUT, { recursive: true });
const checks = [];
const record = (check, ok, detail) => { checks.push({ check, ok, detail }); console.log(`${ok ? "PASS" : "FAIL"}: ${check}: ${detail}`); };
const { open, close } = await start(FOLDER);
const META = JSON.parse(await readFile(path.join(FOLDER, "ghost.json"), "utf8").catch(() => "{}"));
const GENRE = META.genre ?? FOLDER, BOT = META.bot ?? FOLDER;
const balance = [];
const importFresh = async (rel) => import(`${path.resolve(FOLDER, rel)}?t=${Date.now()}`);

// One bot run: open with the query, press Play, let the bot play until the run is over (or the time is up).
async function playtest(name, query, seconds, summary) {
  const { context, page, errors, ready } = await open(undefined, query);
  if (!ready) { await context.close(); return { name, ready: false, errors: errors.length }; }
  await press(page, "Play", false);
  const t0 = Date.now();
  const botError = await runBot(page, BOT, seconds);
  const end = await g(page);
  const row = { run: name, seconds: +((Date.now() - t0) / 1000).toFixed(1), screen: end.screen, ...summary(end), errors: errors.length + (botError ? 1 : 0) };
  if (botError) row.botError = botError;
  if (errors.length) row.firstError = errors[0];
  balance.push(row);
  await page.screenshot({ path: path.join(OUT, `bot-${name}.png`) });
  await context.close();
  return row;
}
// Wait in game time: ms of fixed rule steps (a slow machine draws fewer frames a second; the rules still get their steps).
const wait = async (page, ms) => {
  const from = await page.evaluate(() => window.game.steps);
  await page.waitForFunction(([f, n]) => window.game.steps >= f + n || window.game.screen !== "playing", [from, Math.round(ms * 60 / 1000)], { timeout: ms * 10 + 5000 });
};
const hold = async (page, k, ms) => { await page.keyboard.down(k); await wait(page, ms); await page.keyboard.up(k); };
const tap = (page, k) => hold(page, k, 50);

if (GENRE === "shooter") {
  const { MAPS } = await importFresh("src/maps.js");
  // 1. Maps: closed by walls, the markers each mode needs, and every marker reachable from the start.
  for (const [name, rows] of Object.entries(MAPS)) {
    const W = rows[0].length, H = rows.length, at = (c, r) => rows[r]?.[c];
    const closed = rows.every((r) => r.length === W && r[0] === "#" && r.at(-1) === "#") && /^#+$/.test(rows[0]) && /^#+$/.test(rows.at(-1));
    const count = (ch) => rows.join("").split(ch).length - 1;
    const need = { rounds: { K: 6, X: 6, O: 1 }, mission: { P: 1, s: 1, E: 1 }, range: { P: 1 } }[name] ?? {};
    const markers = Object.entries(need).map(([ch, n]) => `${ch} ${count(ch)}/${n}`);
    const enough = Object.entries(need).every(([ch, n]) => count(ch) >= n);
    const startCh = name === "rounds" ? "K" : "P";
    const sr = rows.findIndex((r) => r.includes(startCh)), sc = rows[sr]?.indexOf(startCh);
    const seen = new Set([`${sc},${sr}`]), q = [[sc, sr]];
    for (let h = 0; h < q.length; h++) for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const c = q[h][0] + dc, r = q[h][1] + dr, ch = at(c, r);
      if (ch && !"#c".includes(ch) && !seen.has(`${c},${r}`)) { seen.add(`${c},${r}`); q.push([c, r]); }
    }
    const lost = [];
    rows.forEach((row, r) => [...row].forEach((ch, c) => { if (/[KXOPseEhat]/.test(ch) && !seen.has(`${c},${r}`)) lost.push(`${ch} at ${c},${r}`); }));
    record(`map ${name}: closed, complete, every marker reachable`, closed && enough && !lost.length,
      `${W}x${H}; ${markers.join(", ")}; ${lost.length ? `unreachable: ${lost.join(", ")}` : "all markers reachable"}`);
  }

  // 2. Range: you start facing a wall. Shots stop at it, and walking into it stops at it.
  {
    const { context, page, errors } = await open(undefined, "?mode=range&round=30");
    await press(page, "Play", false);
    await wait(page, 300);
    await hold(page, "Space", 1500);
    const s = (await g(page)).stats;
    record("walls stop bullets", s.shots >= 5 && s.hits === 0 && s.wallHits === s.shots, `${s.shots} shots at the wall ahead: ${s.wallHits} stopped by it, ${s.hits} hits beyond it`);
    await hold(page, "ArrowUp", 2500);
    const p = (await g(page)).player;
    record("walls stop walking", p.z >= 14 + 0.3 && p.z < 19, `walked north into the wall (its face at z 14): stopped at z ${p.z}`);
    // 3. The magazine: 30 shots, then a reload that takes from the reserve.
    await hold(page, "Space", 3000);
    const a = (await g(page)).ammo, shots = (await g(page)).stats.shots;
    await wait(page, 2200);
    const b = (await g(page)).ammo;
    record("magazine and reload", shots === 30 && a.mag === 0 && a.reloading && b.mag === 30 && b.reserve === 60,
      `${shots} shots then empty (mag ${a.mag}, reloading ${a.reloading}); after the reload ${b.mag} / ${b.reserve}`);
    record("no errors (range)", !errors.length, errors[0] ?? "none");
    await context.close();
  }

  // 4. Mode and look: the buttons switch them, both looks draw, and the choice is kept.
  {
    const { context, page, errors } = await open(undefined, "");
    const m0 = (await g(page)).mode;
    await press(page, "Mode: Rounds", false);
    const m1 = (await g(page)).mode;
    const lowTris = (await g(page)).triangles;
    await press(page, "Look: Low poly", false);
    await page.waitForTimeout(300);
    const v = await g(page);
    await page.screenshot({ path: path.join(OUT, "look-voxel.png") });
    await page.reload({ waitUntil: "load" });
    await page.waitForFunction(() => window.game?.ready === true, null, { timeout: 20000 }).catch(() => {});
    const kept = await g(page);
    record("mode and look buttons", m0 === "rounds" && m1 === "mission" && v.look === "voxel" && v.triangles > 0 && kept.look === "voxel" && kept.mode === "mission" && !errors.length,
      `mode ${m0} -> ${m1}; look low-poly (${lowTris} triangles) -> ${v.look} (${v.triangles} triangles, ${v.draws} draws); after a reload: ${kept.mode}, ${kept.look}${errors.length ? `; ${errors[0]}` : ""}`);
    await page.evaluate(() => localStorage.clear());
    await context.close();
  }

  // 5. Playtests by the bot: the range, the mission (must be won) and a rounds match (must reach a result).
  const sum = (e) => ({ score: e.score, won: e.won, kills: e.stats.kills, deaths: e.stats.deaths, shots: e.stats.shots,
    accuracy: e.stats.shots ? +(e.stats.hits / e.stats.shots).toFixed(2) : 0, damageTaken: e.stats.damageTaken, timeLeft: e.timeLeft });
  const range = await playtest("range", "?mode=range&round=30", 45, sum);
  record("bot: range", range.screen === "over" && range.shots > 0 && range.accuracy >= 0.35 && range.score >= 600 && !range.errors,
    `score ${range.score}, accuracy ${range.accuracy} over ${range.shots} shots (at least 0.35 and 600 points)${range.firstError ? `; ${range.firstError}` : ""}`);
  const mission = await playtest("mission", "?mode=mission&round=240", 260, (e) => ({ ...sum(e), lives: e.lives, switchOn: e.switchOn }));
  record("bot: wins the mission", mission.won && !mission.errors,
    `${mission.won ? "reached the exit" : `did not finish (screen ${mission.screen}, switch ${mission.switchOn})`} with ${mission.lives} lives and ${Math.round(mission.timeLeft)} s left; ${mission.kills} guards down, accuracy ${mission.accuracy}${mission.firstError ? `; ${mission.firstError}` : ""}`);
  const rounds = await playtest("rounds", "?mode=rounds&round=240", 260, (e) => ({ ...sum(e), kestrel: e.round.kestrel, ashen: e.round.ashen,
    rounds: e.stats.rounds.map((r) => `${r.winner}: ${r.why}`).join("; "), teamKills: e.stats.teamKills }));
  record("bot: a rounds match reaches a result", rounds.screen === "over" && rounds.kestrel + rounds.ashen >= 3 && rounds.teamKills?.kestrel + rounds.teamKills?.ashen > 0 && !rounds.errors,
    `Kestrel ${rounds.kestrel} – ${rounds.ashen} Ashen (${rounds.rounds}); kills ${JSON.stringify(rounds.teamKills)}; the bot took out ${rounds.kills}${rounds.firstError ? `; ${rounds.firstError}` : ""}`);
}

if (GENRE === "city") {
  // 1. The layout, without a browser: the same blocks every time, roads and pavements clear of buildings.
  {
    const C = await importFresh("src/city.js");
    const again = await importFresh("src/city.js");
    let same = true, walls = 0;
    const blocked = [];
    const rnd = (() => { let s = 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
    for (let i = -6; i <= 6; i++) for (let j = -6; j <= 6; j++) {
      if (JSON.stringify(C.layout(i, j)) !== JSON.stringify(again.layout(i, j))) same = false;
      for (const b of C.layout(i, j).buildings) {
        walls++;
        if (b.x < i * C.BLOCK + C.SIDEWALK || b.z < j * C.BLOCK + C.SIDEWALK || b.x + b.w > (i + 1) * C.BLOCK - C.SIDEWALK || b.z + b.d > (j + 1) * C.BLOCK - C.SIDEWALK) blocked.push(`building outside its lot at ${i},${j}`);
      }
    }
    for (let k = 0; k < 3000; k++) {
      const s = C.laneSpot((rnd() - 0.5) * 1200, (rnd() - 0.5) * 1200, rnd);
      if (C.buildingAt(s.x, s.z, 2.5) || !C.onRoad(s.x, s.z)) blocked.push(`lane spot ${s.x.toFixed(1)},${s.z.toFixed(1)}`);
    }
    const startClear = !C.buildingAt(C.START.x, C.START.z, 1) && !C.buildingAt(C.START_CAR.x, C.START_CAR.z, 3) && C.onRoad(C.START_CAR.x, C.START_CAR.z);
    record("layout: the same city every time, roads clear", same && !blocked.length && startClear && walls > 100,
      `${walls} buildings in 169 blocks, identical on a second load: ${same}; 3000 lane spots on the road and clear of buildings${blocked.length ? `: NOT ${blocked.slice(0, 3).join(", ")}` : ""}; start and van clear: ${startClear}`);
  }

  // 2. Walk to the van, get in, drive, brake, get out.
  {
    const { context, page, errors } = await open(undefined, "?round=120");
    await press(page, "Play", false);
    await wait(page, 200);
    await page.keyboard.down("ArrowRight"); await wait(page, 1500); await page.keyboard.down("ArrowUp"); await wait(page, 600);
    await page.keyboard.up("ArrowUp"); await page.keyboard.up("ArrowRight");
    await tap(page, "KeyE");
    await wait(page, 150);
    const inside = (await g(page)).player;
    const x0 = inside.x;
    await hold(page, "ArrowUp", 3000);
    const fast = (await g(page)).player;
    await page.keyboard.down("ArrowDown");                       // brake until nearly stopped (held longer, it reverses)
    await page.waitForFunction(() => window.game.player.speed < 2, null, { timeout: 5000 }).catch(() => {});
    await page.keyboard.up("ArrowDown");
    const slow = (await g(page)).player;
    await tap(page, "KeyE");
    await wait(page, 150);
    const out = (await g(page)).player;
    record("walk to the van, drive, brake, get out", inside.inCar && fast.speed > 15 && fast.x > x0 + 20 && Math.abs(slow.speed) < 3 && !out.inCar && !errors.length,
      `in the van: ${inside.inCar}; after 3 s of throttle ${fast.speed} m/s (${Math.round(fast.speed * 3.6)} km/h), ${Math.round(fast.x - x0)} m east; after braking ${slow.speed} m/s; out again: ${!out.inCar}${errors.length ? `; ${errors[0]}` : ""}`);
    // 3. Traffic and people: all there, moving, traffic on the road.
    const a = await g(page);
    await wait(page, 1500);
    const b = await g(page);
    const moved = a.cars.filter((c) => c.kind === "traffic").filter((c) => b.cars.some((d) => d.kind === "traffic" && Math.hypot(d.x - c.x, d.z - c.z) > 3 && Math.hypot(d.x - c.x, d.z - c.z) < 40)).length;
    const offRoad = b.cars.filter((c) => c.kind === "traffic" && !c.onRoad).length;
    record("traffic drives its lanes, people walk", b.traffic === 10 && b.people.length === 12 && moved > 0 && offRoad === 0,
      `${b.traffic} traffic cars (${moved} of the nearby ones moved in 1.5 s, ${offRoad} off the road), ${b.people.length} people`);
    await context.close();
  }

  // 4. Heat: with two stars, police come; stand still beside them and you are busted (a strike, a fine, heat gone).
  {
    const { context, page, errors } = await open(undefined, "?wanted=2&round=120");
    await press(page, "Play", false);
    const came = await page.waitForFunction(() => window.game.police > 0, null, { timeout: 10000 }).then(() => true, () => false);
    const busted = await page.waitForFunction(() => window.game.stats.busts > 0, null, { timeout: 40000 }).then(() => true, () => false);
    const e = await g(page);
    record("police chase and bust you", came && busted && e.lives === 2 && e.heat === 0 && !errors.length,
      `police came: ${came}; busted while standing still: ${busted}; strikes left ${e.lives}, heat ${e.heat}${errors.length ? `; ${errors[0]}` : ""}`);
    await context.close();
  }

  // 5. Day and night; 6. the look button.
  {
    const night = await open(undefined, "?time=0.78");
    const n = await g(night.page);
    await night.page.screenshot({ path: path.join(OUT, "night.png") });
    await night.context.close();
    const day = await open(undefined, "?time=0.3");
    const d = await g(day.page);
    await press(day.page, "Play", false);
    await wait(day.page, 1000);
    const d2 = await g(day.page);
    const lowTris = d2.triangles;
    await press(day.page, "Pause", false);
    await press(day.page, "Look: Low poly", false);
    await day.page.waitForTimeout(800);
    await press(day.page, "Resume", false);
    await wait(day.page, 800);
    const v = await g(day.page);
    await day.page.screenshot({ path: path.join(OUT, "look-voxel.png") });
    record("day and night", n.night && !d.night && d2.timeOfDay > d.timeOfDay, `?time=0.78: night ${n.night}; ?time=0.3: night ${d.night}; time moves while playing: ${d.timeOfDay} -> ${d2.timeOfDay}`);
    record("look button", v.look === "voxel" && v.triangles > 0 && v.chunks >= 9 && !day.errors.length,
      `low-poly ${lowTris} triangles -> ${v.look} ${v.triangles} triangles, ${v.draws} draws, ${v.chunks} blocks loaded${day.errors.length ? `; ${day.errors[0]}` : ""}`);
    await day.context.close();
  }

  // 7. The bot's shift: jobs done, never inside a building, blocks streamed in and out as it goes.
  const shift = await playtest("shift", "?round=150", 175, (e) => ({ cash: e.cash, jobs: e.stats.jobs, late: e.stats.late, crashes: e.stats.crashes,
    knocked: e.stats.knocked, busts: e.stats.busts, maxHeat: e.stats.maxHeat, driven: e.stats.driven, maxKmh: Math.round(e.stats.maxSpeed * 3.6), inside: e.stats.inside, chunks: e.chunks }));
  record("bot: a shift of courier jobs", shift.jobs >= 2 && shift.inside === 0 && shift.chunks <= 49 && shift.driven > 600 && !shift.errors,
    `${shift.jobs} jobs (${shift.late} late), $${shift.cash}; drove ${shift.driven} m, top ${shift.maxKmh} km/h; ${shift.crashes} crashes, ${shift.knocked} people knocked, ${shift.busts} busts; inside a building ${shift.inside} times; ${shift.chunks} blocks loaded at the end (at most 49: 7 x 7 round you)${shift.firstError ? `; ${shift.firstError}` : ""}`);
}

if (GENRE === "voxel") {
  // 1. The world, without a browser: the same seed makes the same world, the greedy mesh covers exactly the faces a
  //    block-by-block mesher would draw (with far fewer quads), and edits survive a chunk being dropped and rebuilt.
  {
    const W = await importFresh("src/world.js");
    const { meshChunk, countFaces } = await importFresh("src/mesher.js");
    const a = W.createWorld(1207), b = W.createWorld(1207), other = W.createWorld(77);
    let same = true, differs = false, crystals = 0, quads = 0, faces = 0, wrong = [];
    for (let cx = -2; cx <= 2; cx++) for (let cz = -2; cz <= 2; cz++) {
      const da = a.chunk(cx, cz).data;
      if (Buffer.compare(Buffer.from(da), Buffer.from(b.chunk(cx, cz).data))) same = false;
      if (Buffer.compare(Buffer.from(da), Buffer.from(other.chunk(cx, cz).data))) differs = true;
      crystals += a.chunk(cx, cz).crystals.length;
    }
    // Dig a pit and a tunnel across a chunk edge, build a pillar, then mesh.
    for (let y = 8; y < 30; y++) for (let x = 14; x <= 17; x++) a.set(x, y, 6, W.B.AIR);
    for (let y = 20; y < 28; y++) a.set(3, y, 3, W.B.PLANK);
    for (let cx = -1; cx <= 1; cx++) for (let cz = -1; cz <= 1; cz++) {
      const get = W.chunkReader(a, cx, cz), m = meshChunk(get), f = countFaces(get);
      quads += m.quads; faces += f;
      if (m.area !== f || m.indices.length !== m.quads * 6) wrong.push(`${cx},${cz}: ${m.area} vs ${f}`);
    }
    const before = [a.get(15, 20, 6), a.get(3, 25, 3)];
    a.forget(50, 50, 1);
    const after = [a.get(15, 20, 6), a.get(3, 25, 3)];
    const spawn = W.spawnPoint(a), clear = a.get(Math.floor(spawn.x), spawn.y, Math.floor(spawn.z)) === 0 && a.get(Math.floor(spawn.x), spawn.y - 1, Math.floor(spawn.z)) !== 0;
    record("world: seeded, meshed exactly, edits kept", same && differs && !wrong.length && quads * 3 < faces && after.join() === before.join() && after.join() === "0,8" && clear && crystals >= 100,
      `25 chunks identical on a second build: ${same}, another seed differs: ${differs}; ${crystals} glimmers; greedy mesh ${quads} quads for ${faces} faces (${(faces / quads).toFixed(1)} faces a quad)${wrong.length ? `, WRONG ${wrong.join("; ")}` : ", areas exact"}; edits after the chunks were dropped: ${after.join(", ")}; spawn on ground and clear: ${clear}`);
  }

  // 2. Walk, jump, dig a block, place one, never inside a block.
  {
    const { context, page, errors } = await open(undefined, "?mode=hunt&round=120");
    await press(page, "Play", false);
    await wait(page, 300);
    const s0 = await g(page);
    await hold(page, "ArrowUp", 1500);
    await tap(page, "Space");
    await wait(page, 150);
    const jumping = await g(page);
    await wait(page, 900);
    await hold(page, "KeyF", 500);                          // look down at the ground a little ahead
    const aimed = await g(page);
    await hold(page, "KeyJ", 1200);                          // dig it
    const dug = await g(page);
    await tap(page, "Digit5");
    await tap(page, "KeyK");                       // place a plank in the hole
    await wait(page, 150);
    const placed = await g(page);
    const moved = Math.hypot(jumping.player.x - s0.player.x, jumping.player.z - s0.player.z);
    record("walk, jump, dig, place", moved > 3 && jumping.player.y > s0.player.y - 1 && !jumping.player.onGround && aimed.aim && dug.stats.dug >= 1 && dug.lastEdit?.now === 0 &&
      placed.stats.placed === 1 && placed.selected === "Plank" && placed.inventory.Plank === 15 && placed.lastEdit?.now === 8 && placed.stats.stuck === 0 && !errors.length,
      `walked ${moved.toFixed(1)} m, in the air after Space: ${!jumping.player.onGround}; aimed at ${aimed.aim?.name} ${aimed.aim?.dist} m away; dug ${dug.stats.dug} (inventory ${JSON.stringify(dug.inventory)}); placed ${placed.stats.placed} ${placed.selected}, planks left ${placed.inventory.Plank}; inside a block ${placed.stats.stuck} steps${errors.length ? `; ${errors[0]}` : ""}`);
    // 3. The look button: flat colours and pixel blocks draw the same world.
    await press(page, "Pause", false);
    await page.waitForFunction(() => window.game.pending === 0);
    await page.waitForTimeout(200);
    const pixel = await g(page);
    const pixelShot = await page.screenshot({ path: path.join(OUT, "look-pixel.png") });
    await press(page, "Look: Pixel blocks", false);
    await page.waitForTimeout(300);
    const flat = await g(page);
    const flatShot = await page.screenshot({ path: path.join(OUT, "look-flat.png") });
    record("look button", pixel.look === "voxel" && flat.look === "low-poly" && flat.triangles === pixel.triangles && !pixelShot.equals(flatShot) && !errors.length,
      `${pixel.look} -> ${flat.look}; the same ${flat.triangles} triangles in ${flat.draws} draws, drawn differently: ${!pixelShot.equals(flatShot)}`);
    await context.close();
  }

  // 4. Build mode: what you dig and place is saved, and is there after the page is closed and opened again.
  {
    const { context, page, errors } = await open(undefined, "?mode=build&round=300");
    await press(page, "Play", false);
    await wait(page, 300);
    await hold(page, "KeyF", 500);
    await hold(page, "KeyJ", 1200);
    await tap(page, "KeyK");
    await tap(page, "KeyK");
    await wait(page, 150);
    const made = await g(page);
    await press(page, "Pause", false);
    await page.reload();
    await page.waitForFunction(() => window.game?.ready);
    await press(page, "Play", false);
    await wait(page, 300);
    const back = await g(page);
    const key = await page.evaluate((k) => JSON.parse(localStorage.getItem(k)), back.worldKey);
    record("build mode: the world is saved", made.edits >= 2 && back.mode === "build" && back.edits === made.edits && back.lastEdit?.now === made.lastEdit?.now &&
      Math.abs(back.player.x - made.player.x) < 0.01 && key?.edits?.length === made.edits && !errors.length,
      `${made.edits} changes made (last: ${made.lastEdit?.id ? "placed" : "dug"} at ${made.lastEdit?.x},${made.lastEdit?.y},${made.lastEdit?.z}); after a reload ${back.edits} changes, the same block there: ${back.lastEdit?.now === made.lastEdit?.now}, standing in the same place: ${Math.abs(back.player.x - made.player.x) < 0.01}${errors.length ? `; ${errors[0]}` : ""}`);
    await context.close();
  }

  // 5. Streaming: walk a long way; chunks come and go within the view, and the frame never waits on them.
  {
    const { context, page, errors } = await open(undefined, "?mode=hunt&round=120");
    await press(page, "Play", false);
    const s0 = (await g(page)).player;
    // Sprint and hop forward; turn a quarter when something too tall is in the way.
    for (const k of ["ShiftLeft", "ArrowUp", "Space"]) await page.keyboard.down(k);
    let most = 0, last = s0;
    for (let i = 0; i < 16; i++) {
      await wait(page, 1000);
      const e = await g(page);
      most = Math.max(most, e.chunks);
      if (Math.hypot(e.player.x - last.x, e.player.z - last.z) < 2) await hold(page, "KeyQ", 700);
      last = e.player;
    }
    for (const k of ["ShiftLeft", "ArrowUp", "Space"]) await page.keyboard.up(k);
    await page.waitForFunction(() => window.game.pending === 0, null, { timeout: 5000 }).catch(() => {});
    const e = await g(page);
    const chunkOf = (p) => `${Math.floor(p.x / 16)},${Math.floor(p.z / 16)}`;
    record("chunks stream in and out", e.stats.distance > 40 && chunkOf(e.player) !== chunkOf(s0) && most <= 81 && e.pending === 0 && e.chunks >= 49 && e.stats.stuck === 0 && !errors.length,
      `walked ${e.stats.distance} m, from chunk ${chunkOf(s0)} to ${chunkOf(e.player)}; at most ${most} chunks drawn, ${e.chunks} now, ${e.pending} waiting; ${e.triangles} triangles in ${e.draws} draws; inside a block ${e.stats.stuck} steps${errors.length ? `; ${errors[0]}` : ""}`);
    await context.close();
  }

  // 6. The bot's hunt: follow the signal, dig glimmers out, climb out of its own holes.
  const hunt = await playtest("hunt", "?mode=hunt&round=240", 270, (e) => ({ crystals: e.crystals, won: e.won, score: e.score, dug: e.stats.dug,
    placed: e.stats.placed, jumps: e.stats.jumps, walked: e.stats.distance, deepest: e.stats.deepest, stuck: e.stats.stuck }));
  record("bot: a glimmer hunt", hunt.crystals >= 5 && hunt.stuck === 0 && !hunt.errors,
    `${hunt.crystals} of 10 glimmers (${hunt.won ? "won" : "time ran out"}), score ${hunt.score}; dug ${hunt.dug}, placed ${hunt.placed}, ${hunt.jumps} jumps, walked ${hunt.walked} m, deepest y ${hunt.deepest}; inside a block ${hunt.stuck} steps${hunt.firstError ? `; ${hunt.firstError}` : ""}`);
}

await close();
console.log("\nBalance (bot playtests):");
console.table(balance.map(({ firstError, ...r }) => r));
await writeFile(path.join(OUT, "genre.json"), JSON.stringify({ checks, balance }, null, 2));
const failed = checks.filter((c) => !c.ok).length;
if (!checks.length) { console.log(`No genre checks for "${GENRE}"`); process.exit(1); }
console.log(failed ? `\n${failed} of ${checks.length} genre checks FAILED (${FOLDER})` : `\nAll ${checks.length} genre checks passed (${FOLDER})`);
process.exit(failed ? 1 : 0);
