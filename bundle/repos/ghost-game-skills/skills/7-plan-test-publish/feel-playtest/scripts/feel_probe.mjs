#!/usr/bin/env node
// Plays a browser game like a referee and measures how it feels, in steps of 1/60 s: Phaser, PixiJS, three.js, LittleJS or none.
//   node feel_probe.mjs http://127.0.0.1:5173            (or a file: index.html, its folder is then served)
//     [hero=window.game.hero] [left=ArrowLeft right=ArrowRight jump=Space] [above up=ArrowUp down=ArrowDown] [start=Enter or the word on the button; Play and Start are found] [ready=window.game.ready]
//     [hit=KeyX foe=window.game.foes [reach=60]]   how a blow feels, instead of running and jumping: foes is one { x, y, hp } or a list
//     [high=up]  y grows upwards (three.js)      [json=OUT.json] [before=OLD.json]
// The game must show where the hero is:   window.game = { ready: true, hero: { get x() { return hero.x; }, get y() { return hero.y; }, get ground() { return hero.body.blocked.down; } } };
// With  camera: { get x() {...}, get y() {...}, wide: 960 }  in window.game (the left upper corner of the picture, in the same measure) it says whether the camera trembles.
// How it works: the page gets a clock that stands still and is moved on one picture at a time, and the same dice in every try. So it is exact, and quick on any computer.
// For a blow it plays the same moment twice, once without the key: what differs, in the numbers and in the picture, the blow did. MEND = most players feel it (exit 1), LOOK = your taste. Needs: npm install playwright && npx playwright install chromium
import fs from "node:fs"; import http from "node:http"; import { createRequire } from "node:module"; import path from "node:path";

const say = { hero: "window.game.hero", ready: "window.game?.ready ?? window.game?.hero", left: "ArrowLeft", right: "ArrowRight", up: "ArrowUp", down: "ArrowDown", jump: "Space", start: "", high: "down", hit: "", foe: "window.game.foes", reach: "", json: "", before: "" };
let where = "", above = false;
for (const a of process.argv.slice(2)) { const at = a.indexOf("="), k = a.slice(0, at); if (a === "above") above = true; else if (at > 0 && k in say) say[k] = a.slice(at + 1); else if (!where) where = a; else stop(`I do not know "${a}"`); }
function stop(why) { console.log(why); process.exit(2); }
if (!where) stop("Say the address or the index.html of the game");
let playwright; for (const from of [path.join(process.cwd(), "x.js"), import.meta.url]) try { playwright ??= createRequire(from)("playwright"); } catch { /* the next place */ }
if (!playwright) stop("Needs playwright: npm install playwright && npx playwright install chromium");

let server; if (!/^https?:/.test(where)) {
  if (!fs.existsSync(where)) stop(`There is no file ${where}`);
  const file = fs.realpathSync(fs.statSync(where).isDirectory() ? path.join(where, "index.html") : where), folder = path.dirname(file), TYPE = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".wasm": "application/wasm", ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".wav": "audio/wav" };
  server = http.createServer((q, a) => { const f = path.join(folder, path.normalize(decodeURIComponent(new URL(q.url, "http://x").pathname))); if (!f.startsWith(folder) || !fs.existsSync(f) || !fs.statSync(f).isFile()) return a.writeHead(404).end(); a.writeHead(200, { "content-type": TYPE[path.extname(f).toLowerCase()] || "application/octet-stream" }).end(fs.readFileSync(f)); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r)); where = `http://127.0.0.1:${server.address().port}/${path.basename(file)}`;
}

// Runs in the page before anything of the game: time, timers, pictures and chance are ours
const CLOCK = () => {
  for (const [o, f] of [[window.AudioBufferSourceNode?.prototype, "start"], [window.OscillatorNode?.prototype, "start"], [window.HTMLMediaElement?.prototype, "play"]]) if (o) { const was = o[f]; o[f] = function (...a) { window.__feel.sounds++; return was.apply(this, a); }; }
  const real = { set: window.setTimeout.bind(window) }, T0 = Date.now(), STEP = 1000 / 60; let now = 0, id = 1, pictures = [], timers = [], seed = 7, own = false;
  Math.random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  performance.now = () => now; const D = Date; window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(T0 + now); } static now() { return T0 + now; } };
  window.requestAnimationFrame = (f) => { pictures.push([id, f]); return id++; }; window.cancelAnimationFrame = (n) => { pictures = pictures.filter((p) => p[0] !== n); };
  const timer = (again) => (f, ms = 0, ...a) => { timers.push({ id, f, a, due: now + Math.max(again ? 1 : 0, +ms || 0), again: again ? Math.max(1, +ms || 0) : 0 }); return id++; }; window.setTimeout = timer(false); window.setInterval = timer(true); window.clearTimeout = window.clearInterval = (n) => { timers = timers.filter((t) => t.id !== n); };
  const step = () => { now += STEP; for (const t of [...timers].sort((a, b) => a.due - b.due)) if (t.due <= now && timers.includes(t)) { if (t.again) t.due += t.again * Math.ceil((now - t.due + 0.001) / t.again); else timers = timers.filter((x) => x !== t); if (typeof t.f === "function") t.f(...t.a); } const all = pictures; pictures = []; for (const [, f] of all) f(now); };
  (function pump() { if (!own) step(); real.set(pump, 4); })(); // while it loads the clock runs by itself
  const held = new Set(), key = (code, down) => { const k = { Space: " " }[code] ?? (/^Key/.test(code) ? code.slice(3).toLowerCase() : code), n = { ArrowLeft: 37, ArrowUp: 38, ArrowRight: 39, ArrowDown: 40, Space: 32, Enter: 13 }[code] ?? k.toUpperCase().charCodeAt(0); const e = new KeyboardEvent(down ? "keydown" : "keyup", { code, key: k, bubbles: true, cancelable: true }); for (const w of ["keyCode", "which"]) Object.defineProperty(e, w, { get: () => n }); (document.activeElement ?? document.body ?? document).dispatchEvent(e); };
  window.__feel = { sounds: 0, take() { own = true; }, press(codes) { for (const c of [...held]) if (!codes.includes(c)) { held.delete(c); key(c, false); } for (const c of codes) if (!held.has(c)) { held.add(c); key(c, true); } }, step };
};
const browser = await playwright.chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }), FAR = 12, wrong = [], rows = [];
async function fresh() {
  const c = await browser.newContext({ viewport: { width: 960, height: 540 } }), p = await c.newPage(); p.on("pageerror", (e) => { if (!wrong.length) wrong.push(e.message); }); await p.addInitScript(CLOCK); await p.goto(where);
  const there = async (what, s = 15) => { for (let i = 0; i < s * 20; i++) { if (await p.evaluate((w) => { try { return !!eval(w); } catch { return false; } }, what)) return true; await new Promise((r) => setTimeout(r, 50)); } return false; };
  if (!await there(say.ready)) { await finish(`The game never says that it is ready (${say.ready}).${wrong.length ? ` It has a fault: ${wrong[0]}` : ""}\nLet it show the hero: window.game = { ready: true, hero: { get x() {...}, get y() {...}, get ground() {...} } }`); }
  await p.evaluate(() => window.__feel.take()); await p.evaluate((start) => { // past the title: the button with that word (by itself Play or Start), else a key
    const f = window.__feel, words = [...document.querySelectorAll("button, [role=button], a")].filter((b) => b.getClientRects().length), at = words.find((b) => start ? b.textContent.trim().toLowerCase().startsWith(start.toLowerCase()) : window.game?.screen === "title" && /^(play|start|new game|begin)/i.test(b.textContent.trim()));
    if (at) at.click(); else if (start) { f.press([start]); f.step(); f.step(); f.press([]); } for (let i = 0; i < 3; i++) f.step(); }, say.start);
  if (!await p.evaluate((h) => { try { const o = eval(h); return Number.isFinite(o.x) && Number.isFinite(o.y); } catch { return false; } }, say.hero)) await finish(`${say.hero} has no x and y. Say hero=... or let the game show it`);
  return p;
}
async function finish(why) { await browser.close(); server?.close(); stop(why); }
/** plan: [[from, to, "right"], ...]: the keys held in these steps. Gives [{x, y, ground}] after each step, first where he stood. */
async function play(steps, plan) {
  const p = await fresh(), keys = plan.map(([a, b, k]) => [a, b, say[k]]);
  const seen = await p.evaluate(([steps, keys, hero, flip]) => {
    const look = () => { const h = eval(hero); return { x: +h.x, y: +h.y * flip, ground: h.ground ?? h.onGround ?? h.grounded ?? h.isOnFloor, eye: window.game?.camera && { x: +window.game.camera.x, y: +window.game.camera.y * flip, wide: +(window.game.camera.wide ?? 0) } }; }; let last = look(), still = 0;
    for (let i = 0; i < 900 && still < 12; i++) { __feel.step(); const n = look(); still = Math.abs(n.y - last.y) < 0.002 && Math.abs(n.x - last.x) < 0.002 ? still + 1 : 0; last = n; } // he comes to rest first
    const out = [look()]; for (let i = 0; i < steps; i++) { __feel.press(keys.filter(([a, b]) => i >= a && i < b).map((k) => k[2])); __feel.step(); out.push(look()); } return out;
  }, [steps, keys, say.hero, say.high === "up" ? -1 : 1]);
  await p.context().close(); return seen;
}
const row = (kind, what, got, tip = "") => rows.push({ kind, what, got, tip }), grade = (what, v, good, bad, unit, tip) => row(bad ? "MEND" : good ? "OK" : "LOOK", what, `${+v.toFixed(2)} ${unit}`.trim(), good && !bad ? "" : tip);
let PACE = 1; // how far he runs in one step: pixels or metres, everything small is measured by it
const usual = (l) => { const most = Math.max(...l), go = l.filter((v) => v > most * 0.25).sort((a, b) => a - b); return go[go.length >> 1] ?? 0; }; // the speed he has most of the time

/** The camera, if the game shows it: does he tremble in the picture, how much of it lies ahead of him. */
async function camera(way, dir) {
  const run = await play(150, [[0, 150, way]]); if (!run[0].eye) return console.log("NOTE: window.game.camera is missing, so the camera is not measured"); if (Math.abs(run[149].eye.x - run[0].eye.x) < PACE * 10) return console.log("NOTE: the camera did not move while he ran, so it is not measured");
  const at = run.map((s) => s.x - s.eye.x), wide = run[0].eye.wide; let jerks = 0, steps = 0, last;
  for (let i = 3; i < run.length; i++) { if (Math.abs(run[i].eye.x - run[i - 1].eye.x) > PACE * 0.4 && i > 45) last = at[i]; if (Math.abs(run[i].x - run[i - 1].x) < PACE * 0.9) continue; // only while he runs evenly
    const [a, b, c] = [at[i] - at[i - 1], at[i - 1] - at[i - 2], at[i - 2] - at[i - 3]]; steps++; if ((a - b) * (b - c) < 0 && Math.min(Math.abs(a - b), Math.abs(b - c)) > PACE * 0.12) jerks++; } // to and fro, step by step
  if (steps > 10) grade("camera: he trembles in the picture in this share of the steps", jerks / steps, jerks < steps * 0.05, jerks > steps * 0.25, "", "move camera and hero in the same step, round neither or both (camera-systems)");
  if (wide && last !== undefined) { const ahead = dir > 0 ? (wide - last) / wide : last / wide; grade("camera: this much of the picture lies ahead of him", ahead, ahead >= 0.5, ahead < 0.35, "", "he runs into what he cannot see: look ahead (feel-tricks 7)"); }
}

/** Walks to the nearest foe, then does what is asked: "calm", "hit", "away" (hit, then walk off) or a number (hit, and once more at that step). The same way every time. */
async function strike(reach, what, full = false) {
  const p = await fresh(), seen = await p.evaluate(([reach, what, full, keys, say, above]) => {
    const f = window.__feel, hero = () => eval(say.hero), up = say.high === "up" ? -1 : 1, all = () => { const l = eval(say.foe); return Array.isArray(l) ? l : l && typeof l[Symbol.iterator] === "function" ? [...l] : l ? [l] : []; }, far = (o) => above ? Math.hypot(o.x - hero().x, o.y - hero().y) : Math.abs(o.x - hero().x);
    for (let i = 0; i < 40; i++) f.step(); const list = all().filter((o) => Number.isFinite(o?.x)); if (!list.length) return "none"; let foe = list.reduce((a, b) => far(a) <= far(b) ? a : b); const nr = all().indexOf(foe), same = all()[nr] === foe, now = () => same ? foe : all()[nr];
    const toward = () => { const o = now(), dx = o.x - hero().x, dy = (o.y - hero().y) * up, k = []; if (!above || Math.abs(dx) > Math.abs(dy) * 0.3) k.push(dx > 0 ? keys.right : keys.left); if (above && Math.abs(dy) > Math.abs(dx) * 0.3) k.push(dy > 0 ? keys.down : keys.up); return k; };
    let way = toward(); f.press(way); f.step(); for (let i = 0; i < 900 && now() && far(now()) > reach; i++) { way = toward(); f.press(way); f.step(); } if (!now() || far(now()) > reach) return "far"; way = toward(); f.press([]); for (let i = 0; i < 6; i++) f.step();
    const back = way.map((k) => ({ [keys.right]: keys.left, [keys.left]: keys.right, [keys.up]: keys.down, [keys.down]: keys.up })[k]), glass = document.createElement("canvas"), pen = glass.getContext("2d", { willReadFrequently: true }), out = [];
    const look = () => { const h = hero(), o = now(), s = { x: +h.x, y: +h.y * up, here: !!o && all().length >= nr, sounds: f.sounds }; if (o) { s.fx = +o.x; s.fy = +o.y * up; s.foe = JSON.stringify(Object.entries(o).filter(([k, v]) => ["number", "boolean", "string"].includes(typeof v) && k !== "x" && k !== "y")); for (const k of ["hp", "health", "life", "lives", "alive", "dead"]) if (o[k] !== undefined) s.life = `${s.life ?? ""} ${o[k]}`; } s.gone = !all().includes(o) && same;
      const c = [...document.querySelectorAll("canvas")].sort((a, b) => b.width * b.height - a.width * a.height)[0]; if (!c?.width) return s; const w = glass.width = c.width, t = glass.height = c.height; pen.drawImage(c, 0, 0); const d = new Uint32Array(pen.getImageData(0, 0, w, t).data.buffer); let hash = 0; for (let i = 0; i < d.length; i += 1) hash = Math.imul(hash ^ d[i], 16777619); s.hash = hash; if (!full) return s;
      const cols = new Float64Array(w), lines = new Float64Array(t), many = new Map(); for (let y = 0, i = 0; y < t; y++) for (let x = 0; x < w; x++, i++) { const v = d[i], a = v & 255, b = v >> 8 & 255, e = v >> 16 & 255, l = a + b * 2 + e; cols[x] += l; lines[y] += l; const q = a >> 4 << 8 | b >> 4 << 4 | e >> 4; many.set(q, (many.get(q) ?? 0) + 1); }
      s.cols = [...cols].map((v) => Math.round(v / t * 10)); s.lines = [...lines].map((v) => Math.round(v / w * 10)); s.many = [...many]; s.scale = c.clientWidth / w || 1; return s; };
    const n = way.some((k) => k === keys.right || k === keys.down) ? 1 : -1, side = way.some((k) => k === keys.right || k === keys.left); out.push(look()); // first: before the key
    for (let i = 0; i < 80; i++) { f.press(what === "calm" ? [] : i < 4 || typeof what === "number" && i >= what && i < what + 4 ? [keys.hit] : what === "away" ? back : []); f.step(); out.push(look()); } return { out, way: n, side };
  }, [reach, what, full, Object.fromEntries(["left", "right", "up", "down", "hit"].map((k) => [k, say[k]])), say, above]);
  await p.context().close(); return seen;
}
/** How far a picture is shifted against another, from the brightness of its columns or rows. 0 when that explains nothing. */
function shift(a, b) { const miss = (d) => { let n = 0, m = 0; for (let i = 32; i < a.length - 32; i++) { n += Math.abs(a[i] - b[i + d]); m++; } return n / m; }, zero = miss(0); let best = 0, least = zero; for (let d = -30; d <= 30; d++) { const v = miss(d); if (v < least) { least = v; best = d; } } return least < zero * 0.5 ? -best : 0; }

async function blow() {
  const walk = await play(40, [[0, 40, "right"]]), back = await play(40, [[0, 40, "left"]]), pace = (s) => usual(s.slice(1).map((p, i) => Math.abs(p.x - s[i].x))); PACE = Math.max(pace(walk), pace(back)); if (PACE < 0.0005) await finish(`The hero does not move when ${say.right} or ${say.left} is held, so he cannot walk to a foe`);
  let a, b, at = 0, touch = -1, answer = -1, near = false; const differs = (s, i) => s.gone !== b[i].gone || (s.life !== undefined ? s.life !== b[i].life : s.foe !== b[i].foe || Math.hypot(s.fx - b[i].fx, s.fy - b[i].fy) > PACE * 0.01);
  for (const reach of say.reach ? [+say.reach] : [16, 11, 7, 22, 30].map((n) => n * PACE)) {
    const [one, two] = await Promise.all([strike(reach, "hit", true), strike(reach, "calm", true)]); if (one === "none") await finish(`I find no foe in ${say.foe} at the start. Show them: window.game.foes = [{ x, y, hp }], or say foe=...`); if (one === "far" || two === "far") continue;
    near = true; a = one.out; b = two.out; at = reach; blow.way = one.way; blow.side = one.side; answer = a.findIndex((s, i) => s.hash !== b[i].hash || Math.hypot(s.x - b[i].x, s.y - b[i].y) > PACE * 0.01); touch = a.findIndex(differs); if (touch >= 0) break; }
  if (!near) await finish("He never came near a foe: something stands in the way, or the foe runs off. Say reach=... or show a nearer one"); if (answer < 0 && touch < 0) await finish(`${say.hit} changes neither the picture nor the foe. Is that the key of the blow?`);
  if (answer >= 0) grade("blow: he answers the key", answer, answer <= 3, answer > 6, "steps", "the first picture of the blow comes at once, the wind-up is part of it");
  if (touch < 0) return row("LOOK", "blow: it touches the foe", "never", "tried from several distances: say reach=..., or it is hard to hit with it");
  grade("blow: it touches after the key", touch, touch <= 14, touch > 26, "steps", "a light blow touches after 4 to 10 steps, a heavy one after 12 to 20");
  let shake = 0, ends = 0; if (a[0].cols && a[0].cols.length === b[0].cols.length) { const off = a.map((s, i) => [shift(s.cols, b[i].cols) * s.scale, shift(s.lines, b[i].lines) * s.scale]); // the trembling alone: without the calm way of the camera, the middle of seven pictures
    for (let i = touch; i < a.length; i++) { const part = off.slice(Math.max(0, i - 3), i + 4), mid = [0, 1].map((k) => part.reduce((n, o) => n + o[k], 0) / part.length), far = Math.hypot(off[i][0] - mid[0], off[i][1] - mid[1]); shake = Math.max(shake, far); if (far > 0.9) ends = i - touch; } }
  // The freeze: from the contact on both stand still, or creep in slow motion. Who is not pushed: the picture itself stands still
  const goes = a.map((s, i) => !i || s.fx === undefined || a[i - 1].fx === undefined ? 0 : Math.max(Math.hypot(s.fx - a[i - 1].fx, s.fy - a[i - 1].fy), Math.hypot(s.x - a[i - 1].x, s.y - a[i - 1].y))), most = Math.max(...goes.slice(touch)), pushed = most > PACE * 0.05, still = (i) => pushed ? goes[i] < most * 0.12 : a[i].hash === a[i - 1].hash;
  let from = touch + 1; if (!still(from) && still(from + 1)) from++; let held = 0; while (from + held < a.length && still(from + held)) held++;
  if (from + held >= a.length || !pushed && !held && shake > 0.9) row("LOOK", "blow: hit stop", "not measured", "the foe is not pushed, so I cannot tell a freeze from the rest: film it"); else grade("blow: hit stop, both stand still", held, held >= 2 && held <= 14, held < 1 || held > 30, "steps", held < 2 ? "hits feel like air: freeze 2 to 6 steps, in a duel 8 to 12 (feel-tricks 3)" : "the game seems to hang: over 14 only for the last blow");
  const push = Math.max(...a.slice(touch).map((s, i) => { const c = b[touch + i]; return s.fx === undefined || c.fx === undefined ? 0 : above ? Math.hypot(s.fx - c.fx, s.fy - c.fy) : (s.fx - c.fx) * blow.way; })) / PACE; grade("blow: the foe is pushed away", push, push >= 1, false, "steps of his running", "the foe sells the blow: as far as he runs in 3 to 6 steps, and back to rest (feel-tricks 3)");
  // Flash or sparks: a colour that was hardly there before the contact and is not there without the blow
  const old = new Map(); for (const s of a.slice(0, touch)) for (const [c, n] of s.many ?? []) old.set(c, Math.max(n, old.get(c) ?? 0)); let light = -1; for (let i = touch; i < Math.min(a.length, touch + 9) && light < 0 && a[i].many; i++) { const calm = new Map(b[i].many); if (a[i].many.some(([c, n]) => n > 24 + 2.5 * Math.max(old.get(c) ?? 0, calm.get(c) ?? 0))) light = i - touch; }
  if (light < 0) row("LOOK", "blow: flash or sparks after the contact", "never", "a white flash of 2 or 3 steps and sparks away from the blow (game-feel, hit-sparks-and-dust)"); else grade("blow: flash or sparks after the contact", light, light <= 1, false, "steps", "on the contact picture itself, not later");
  const loud = a.findIndex((s, i) => i >= touch - 2 && s.sounds - a[Math.max(0, touch - 3)].sounds > b[i].sounds - b[Math.max(0, touch - 3)].sounds); if (loud < 0) row("MEND", "blow: a sound on the contact", "none", "half of the weight is sound: a crack, a thump and an echo (feel-tricks 18)"); else grade("blow: the sound comes after the contact", Math.max(0, loud - touch), loud - touch <= 1, loud - touch > 4, "steps", "sound and picture must be one: start it in the step of the hit");
  if (a[0].cols) { if (shake <= 0.9) row("LOOK", "blow: the picture shakes", "no", "nothing for a light blow, 3 to 8 px for a heavy one (game-feel)"); else { grade("blow: the picture shakes", shake, shake <= 16, shake > 28, "px", "too much: one loses the hero"); grade("blow: and is quiet again after", ends, ends <= 24, ends >= a.length - touch - 5, "steps", "it does not end: count it down, and set the offset to zero at the end"); } }
  // How long he is stuck, and whether a press in that time is kept
  const { out: go } = await strike(at, "away"), k = above && !blow.side ? "y" : "x"; let free = -1; for (let i = 5; i < go.length - 1 && free < 0; i++) if ((go[i][k] - go[i - 1][k]) * blow.way < -PACE * 0.3 && (go[i + 1][k] - go[i][k]) * blow.way < -PACE * 0.3) free = i;
  if (free < 0) row("MEND", "blow: he can walk away after", "more than 80 steps", "stuck in the blow: let the end of a blow that hit be cut short (feel-tricks 8)"); else { grade("blow: he can walk away after", free, free <= 30, free > 45, "steps", "stuck in the blow: let the end of a blow that hit be cut short (feel-tricks 8)");
    const press = Math.max(6, free - 8), { out: two } = await strike(at, press), kept = two.some((s, i) => i > press && (s.hash !== a[i].hash || s.x !== a[i].x || s.foe !== a[i].foe)); row(kept ? "OK" : "LOOK", "blow: a second press 8 steps too early", kept ? "counts" : "is lost", kept ? "" : "keep it for 8 steps, or a chain of blows feels deaf (feel-tricks 2)"); }
}
/** Running one way: answer, full speed, stop, turning round. */
async function running(way, back, side) {
  const speed = (s) => s.slice(1).map((p, i) => Math.hypot(p.x - s[i].x, side ? 0 : above ? p.y - s[i].y : 0)), s = speed(await play(110, [[0, 60, way]])), top = PACE = usual(s.slice(0, 60));
  if (top < 0.0005) await finish(`The hero does not move when ${say[way]} is held. Is the key right, does a title come first (start=Enter, or start=WORD ON THE BUTTON)?`);
  const first = s.findIndex((v) => v > top * 0.02) + 1, full = s.findIndex((v) => v > top * 0.9) + 1, rest = s.slice(60).findIndex((v) => v < top * 0.05) + 1;
  grade("he moves after the key", first, first <= 3, first > 6, "steps", "more than 3 steps feels like mud: read the keys in the update of the same picture"); grade("until nearly full speed", full, full <= 12, false, "steps", "over 12 is heavy or ice");
  if (rest < 1) row("MEND", "until he stands after the key is let go", "more than 50 steps", "he slides: more drag"); else grade("until he stands after the key is let go", rest, rest <= 15, rest > 30, "steps", "he slides on: more drag on the ground");
  const t = await play(110, [[0, 50, way], [50, 110, back]]), dir = Math.sign(t[45].x - t[20].x) || 1, dirY = Math.sign(t[45].y - t[20].y); let turn = -1; for (let i = 51; i < t.length && turn < 0; i++) { const d = above && way !== "right" && way !== "left" ? (t[i].y - t[i - 1].y) * -dirY : (t[i].x - t[i - 1].x) * -dir; if (d > top * 0.7) turn = i - 50; }
  grade("turning round until he runs the other way", turn < 0 ? 60 : turn, turn > 0 && turn <= 12, turn < 0 || turn > 24, "steps", "turning must be quicker than starting: brake harder when the key points the other way"); return top;
}
/** The first jump that starts at or after a step. */
function jumpOf(s, from = 0) {
  let off = -1; for (let i = Math.max(1, from); i < s.length && off < 0; i++) if (s[i].y < s[i - 1].y - PACE * 0.07 && (s[i].ground === undefined || !s[i].ground)) off = i; if (off < 0) return null;
  const ground = s[off - 1].y; let peak = off, land = s.length; for (let i = off; i < s.length; i++) { if (s[i].y < s[peak].y) peak = i; if (i > off + 1 && (s[i].ground ?? (i > peak && Math.abs(s[i].y - s[i - 1].y) < PACE * 0.007))) { land = i; break; } } return { first: off, height: ground - s[peak].y, up: peak - off + 1, fall: land - peak, land };
}
if (say.hit) await blow();
else if (above) {
  const top = await running("right", "left", false), two = await play(60, [[0, 60, "right"], [0, 60, "down"]]), fast = usual(two.slice(1).map((p, i) => Math.hypot(p.x - two[i].x, p.y - two[i].y))) / top;
  grade("speed with two keys against one", fast, fast < 1.08 && fast > 0.9, fast > 1.2, "", fast > 1 ? "running aslant is too fast: divide the two keys by their length (Math.hypot)" : "running aslant is slower: a wall there?");
} else {
  const top = await running("right", "left", true); await camera("right", 1); const [hold, tap] = await Promise.all([play(150, [[0, 50, "jump"]]), play(150, [[0, 2, "jump"]])]), high = jumpOf(hold), low = jumpOf(tap);
  if (!high) row("LOOK", "jump", "none", `${say.jump} does not lift him: jump=KEY, or say above for a game seen from above`);
  else {
    if (hold[0].ground === undefined) console.log("NOTE: hero.ground is missing, so landing is guessed from his height");
    grade("he leaves the ground after the key", high.first, high.first <= 4, high.first > 7, "steps", "a crouch before the jump may take 2 or 3 steps, not more"); row("OK", "jump: height", `${+high.height.toFixed(2)}, ${high.up} steps up, ${high.fall} down`);
    grade("falling takes this much of the rising time", high.fall / Math.max(1, high.up), high.fall < high.up * 0.95, high.fall > high.up * 1.1, "", "he floats: more gravity on the way down (feel-tricks 5)");
    if (low) { grade("a short press jumps this much of a long one", low.height / high.height, low.height < high.height * 0.8, low.height > high.height * 0.97, "", "every jump is the same height: cut the rise when the key is let go (feel-tricks 6)");
      const early = (await Promise.all(Array.from({ length: FAR }, (_, i) => play(low.land + 40, [[0, 2, "jump"], [low.land - i - 1, low.land - i + 1, "jump"]]).then((s) => !!jumpOf(s, low.land + 1))))).concat(false).indexOf(false);
      grade("a jump pressed before landing still counts", early, early >= 5, early < 3, `steps early${early === FAR ? " or more" : ""}`, "keep the press for 8 steps (feel-tricks 2)"); }
    let told = false; for (const way of ["right", "left"]) { // an edge: running on without jumping he falls
      const walk = await play(600, [[0, 600, way]]); let edge = -1; for (let i = 4; i < walk.length - 3 && edge < 0; i++) if (walk[i + 2].y > walk[i].y + top * 0.015 && walk[i + 1].y >= walk[i].y && Math.abs(walk[i].y - walk[i - 1].y) < top * 0.007 && Math.abs(walk[i].x - walk[i - 1].x) < top * 6) edge = i + (walk[i + 1].y > walk[i].y + top * 0.0003 ? 1 : 2);
      if (edge < 0) continue; const late = (await Promise.all(Array.from({ length: FAR }, (_, n) => play(edge + n + 24, [[0, 2000, way], [edge + n, edge + n + 12, "jump"]]).then((s) => { for (let i = edge + n + 1; i < Math.min(s.length, edge + n + 10); i++) if (s[i].y < s[i - 1].y - top * 0.07) return true; return false; })))).concat(false).indexOf(false);
      grade("a jump pressed after the edge still counts", late, late >= 4, late < 2, `steps late${late === FAR ? " or more" : ""}`, "let him jump for 6 steps after he left the ground (feel-tricks 1)"); told = true; break; }
    if (!told) row("LOOK", "a jump pressed after the edge", "not measured", "running left and right without jumping he never came to an edge");
  }
}
if (wrong.length) row("MEND", "the game throws a fault while he plays", wrong[0].slice(0, 160));
let was = new Map(); if (say.before) try { was = new Map(JSON.parse(fs.readFileSync(say.before, "utf8")).map((r) => [r.what, r])); } catch { console.log(`NOTE: before=${say.before} is no json of this probe`); }
for (const r of rows) { const o = was.get(r.what), then = o && o.got !== r.got ? `   (before: ${o.got}${o.kind !== "OK" && r.kind === "OK" ? ", now better" : o.kind === "OK" && r.kind !== "OK" ? ", NOW WORSE" : ""})` : ""; console.log(`${r.kind.padEnd(4)} ${r.what}: ${r.got}${then}${r.tip ? `. ${r.tip}` : ""}`); }
if (say.json) fs.writeFileSync(say.json, JSON.stringify(rows, null, 1)); const mend = rows.filter((r) => r.kind === "MEND").length;
console.log(`${mend} to mend. Numbers say that he answers, not that it is fun: film it and let somebody play.`); await browser.close(); server?.close(); process.exit(mend ? 1 : 0);
