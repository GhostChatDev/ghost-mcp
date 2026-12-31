// Breach Line: a first-person shooter starter (three.js draws; the rules below run at a fixed 1/60 s).
// Three modes on one set of rules: Rounds (Kestrel against Ashen, three a side, first to 3 rounds; win a round by
// taking out the other team or holding the data core), Mission (a guarded relay: find the switch, reach the exit)
// and Range (targets pop up; hit as many as you can). Two looks: low-poly and voxel. Bots use a path grid.
// Follows the game loop contract (src/loop.js) and has sound (src/sound.js). The maps are text in src/maps.js.
import * as THREE from "three";
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createView, createInput, createTouch, figure, buildBoxes, flatMaterial, disposeTree, warmUp, LOOKS, mulberry32 } from "./kit.js";
import { MAPS, CELL } from "./maps.js";

// ---- tuning (metres, seconds, radians) ----
const WALL_H = 3.2, CRATE_H = 1.2, EYE = 1.6, RADIUS = 0.35, CHEST = 1.3;
const RUN = 5.2, WALK = 2.6, ACCEL = 40, TURN_KEYS = 2.4, MOUSE = 0.0024, TOUCH_LOOK = 0.006, PITCH_MAX = 1.25;
const HP = 100, LIVES = 3;
// recoil: each shot kicks the view up (kick, settling back at settle rad/s) and widens the spread (bloom, capped).
const RIFLE = { mag: 30, reserve: 90, rate: 9, damage: 26, head: 2.4, range: 90, reload: 1.6, spread: 0.004, moveSpread: 0.03,
  kick: 0.004, kickMax: 0.02, settle: 0.1, bloom: 0.003, bloomMax: 0.02, assist: 0.025 };
const BOT = { speed: 4.2, turn: 4.5, react: 0.35, error: 0.03, rate: 6, damage: 14, sight: 32, fov: 2.4, hear: 14, reload: 2 };
const FREEZE = 2.5, ROUND_LIVE = 60, ROUND_END = 3, HOLD_WIN = 10, ZONE = 3, WINS = 3;
const LENGTH = { rounds: ROUND ?? 300, mission: ROUND ?? 300, range: ROUND ?? 45 };
const RANGE_UP = [1.4, 2.2], RANGE_DOWN = [0.8, 2.6];
const STEP = 1 / 60, SEED = 7;
const MODES = { rounds: "Rounds", mission: "Mission", range: "Range" };
const TEAM = {
  kestrel: { name: "Kestrel", colors: { body: 0x2f8f9d, legs: 0x23343f, skin: 0xd9b48f, trim: 0x9be7f0 } },
  ashen: { name: "Ashen", colors: { body: 0xc2562d, legs: 0x3b2a24, skin: 0xc79a74, trim: 0xffc15e } },
};
const PALETTE = {
  "low-poly": { sky: 0x9cc3e6, floorA: 0x8b9087, floorB: 0x80857c, wall: 0xcbb89b, crate: 0x9a6b3f, door: 0x5d6d7e, ground: 0x4e5a4a },
  voxel: { sky: 0x86b6de, floorA: 0x7f8c69, floorB: 0x77845f, wall: 0xb39c7b, crate: 0x8a5a2b, door: 0x56606c, ground: 0x485440 },
};
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---- settings: mode and look, from the address (?mode=, ?look=) or the last choice ----
const SAVE = "breach-line-save-v1";
const SETTINGS = "breach-line-settings-v1";
const query = new URLSearchParams(location.search);
let settings = {};
try { settings = JSON.parse(localStorage.getItem(SETTINGS) || "{}") || {}; } catch { settings = {}; }
let mode = MODES[query.get("mode")] ? query.get("mode") : MODES[settings.mode] ? settings.mode : "rounds";
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[settings.look] ? settings.look : "low-poly";
const keepSettings = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ mode, look })); } catch { /* private mode */ } };

// Music: an original 4-bar loop (tense, D minor: Dm Bb F C), one token per sixteenth ("." rests).
const SONG = { bpm: 104, tracks: [
  { instrument: [.5, 0, 0, .01, .1, .1, 2, .6], notes: "D2 . D2 . . . D3 . D2 . . . D2 . C3 . A#1 . A#1 . . . A#2 . A#1 . . . A#1 . A2 . F2 . F2 . . . F3 . F2 . . . F2 . E3 . C2 . C2 . . . C3 . C2 . . . E2 . G2 ." },
  { instrument: [.16, 0, 0, .02, .1, .2, 0, 1.2], notes: "A4 . . . . . . . F4 . . . D4 . . . F4 . . . . . . . D4 . . . A#3 . . . A4 . . . . . . . C5 . . . A4 . . . G4 . . . . . . . E4 . . . C4 . . ." },
  { instrument: [.07, 0, 0, 0, .005, .04, 4, 1], notes: "A7 . . . A7 . A7 . A7 . . . A7 . A7 . A7 . . . A7 . A7 . A7 . . . A7 . A7 . A7 . . . A7 . A7 . A7 . . . A7 . A7 . A7 . . . A7 . A7 . A7 . . . A7 . A7 ." },
] };
const sound = createSound({ saveKey: "breach-line-sound-v1", music: SONG, effects: {
  start: [, , 220, .02, .1, .3, 1, 1.4, , , 220, .08, .1],
  shot: [.9, , 300, .005, .02, .08, 4, 2.2, -4, , , , , 1.6, , .2, , .7],
  hit: [, , 1200, , .02, .05, 1, 2, , , , , , , , , , .6],
  head: [, , 1700, , .03, .08, 1, 2.2, , , 400, .03],
  kill: [, , 500, .01, .06, .2, 1, 1.5, , , 300, .06, .06],
  hurt: [1.2, , 130, .01, .05, .2, 4, 2, , , , , , .8, , .3],
  reload: [, , 900, .01, .02, .05, 1, 1.5, , , , , .25, , , , .2],
  empty: [.6, , 1500, , .01, .02, 4, 2.5],
  door: [.7, , 90, .05, .2, .3, 1, .5, 2, , , , , , , .1],
  pickup: [, , 900, .01, .05, .15, 1, 1.8, , , 600, .05],
  switch: [, , 400, .01, .1, .2, 1, 1, , , 800, .08, .08],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  lose: [, , 300, .04, .2, .4, 1, .6, -2, , , , , , , , .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });

// ---- the view ----
const container = document.getElementById("game");
if (!document.createElement("canvas").getContext("webgl2")) document.getElementById("no-webgl").hidden = false;
const view = createView(container, { fov: 72, far: 200 });
const { scene, camera } = view;
scene.add(camera);
const hemi = new THREE.HemisphereLight(0xdfefff, 0x4e5a4a, 2.2);
const sun = new THREE.DirectionalLight(0xfff1dc, 2.4);
sun.position.set(-20, 40, 12);
scene.add(hemi, sun);
const input = createInput(view.renderer.domElement, { wantLock: () => loop?.screen === "playing", onUnlock: () => { if (loop?.screen === "playing" && lockedOnce) loop.setScreen("paused"); } });
let lockedOnce = false;
document.addEventListener("pointerlockchange", () => { if (document.pointerLockElement) lockedOnce = true; });
const touch = createTouch(view.renderer.domElement, input, { lookScale: 1 });
addEventListener("pointerdown", (e) => { if (e.pointerType === "touch") document.body.classList.add("touch"); }, true);

// ---- the level (parsed from text) ----
let L = null;                                   // the parsed map
function parse(rows) {
  const W = rows[0].length, H = rows.length;
  const lvl = { rows, W, H, kind: new Uint8Array(W * H), doorAt: new Int16Array(W * H).fill(-1), doors: [], K: [], X: [], e: [], t: [], packs: [], P: null, O: null, s: null, E: null };
  rows.forEach((row, r) => [...row].forEach((ch, c) => {
    const i = r * W + c, at = { c, r };
    if (ch === "#") lvl.kind[i] = 1;
    else if (ch === "c") lvl.kind[i] = 2;
    else if (ch === "D" || ch === "L") { lvl.kind[i] = 3; lvl.doorAt[i] = lvl.doors.length; lvl.doors.push({ ...at, locked: ch === "L", open: 0 }); }
    else if (ch === "K" || ch === "X" || ch === "e" || ch === "t") lvl[ch].push(at);
    else if (ch === "h" || ch === "a") lvl.packs.push({ ...at, kind: ch === "h" ? "health" : "ammo", taken: false });
    else if ("POsE".includes(ch)) lvl[ch] = at;
  }));
  return lvl;
}
const mid = (n) => n * CELL + CELL / 2;
const cellOf = (v) => Math.floor(v / CELL);
const kindAt = (c, r) => (c < 0 || r < 0 || c >= L.W || r >= L.H ? 1 : L.kind[r * L.W + c]);
const doorShut = (c, r) => { const d = L.doors[L.doorAt[r * L.W + c]]; return !d || d.open < 0.95; };
const solid = (c, r) => { const k = kindAt(c, r); return k === 1 || k === 2 || (k === 3 && doorShut(c, r)); };
const blocksSight = (c, r) => { const k = kindAt(c, r); return k === 1 || (k === 3 && doorShut(c, r)); };

// Where a ray from o along d (unit) first meets a wall, closed door, crate (below 1.2 m) or the floor.
function traceWall(ox, oy, oz, dx, dy, dz, max) {
  let c = cellOf(ox), r = cellOf(oz);
  const sc = Math.sign(dx), sr = Math.sign(dz);
  const ddx = dx ? CELL / Math.abs(dx) : Infinity, ddz = dz ? CELL / Math.abs(dz) : Infinity;
  let tx = dx > 0 ? ((c + 1) * CELL - ox) / dx : dx < 0 ? (c * CELL - ox) / dx : Infinity;
  let tz = dz > 0 ? ((r + 1) * CELL - oz) / dz : dz < 0 ? (r * CELL - oz) / dz : Infinity;
  const floorT = dy < 0 ? -oy / dy : Infinity;
  let t = 0;
  while (t < max) {
    const out = Math.min(tx, tz, max);
    if (blocksSight(c, r)) return Math.min(t, floorT);
    if (kindAt(c, r) === 2 && dy !== 0) {
      const tc = (CRATE_H - oy) / dy;                   // where the ray crosses the crate's top
      if (oy + dy * t < CRATE_H) return Math.min(t, floorT);
      if (tc >= t && tc <= out) return Math.min(tc, floorT);
    } else if (kindAt(c, r) === 2 && oy < CRATE_H) return t;
    if (floorT <= out) return floorT;
    if (tx < tz) { c += sc; t = tx; tx += ddx; } else { r += sr; t = tz; tz += ddz; }
  }
  return max;
}

// ---- people: you, your team and theirs ----
let actors = [];             // { id, team, bot, x, z, yaw, pitch, vx, vz, hp, alive, mag, reserve, reload, cd, fig, ... }
let player = null;
let rng = mulberry32(SEED);
const gauss = () => { const u = Math.max(1e-6, rng()), v = rng(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
function makeActor(team, at, yaw, bot) {
  return { id: actors.length, team, bot, x: mid(at.c), z: mid(at.r), yaw, pitch: 0, vx: 0, vz: 0, hp: HP, alive: true,
    mag: RIFLE.mag, reserve: RIFLE.reserve, reload: 0, cd: 0, recoil: 0, flash: 0, walk: 0, home: at,
    brain: { path: [], goal: null, think: rng() * 0.2, target: null, react: 0, strafe: 1, strafeT: 0, alert: false, last: null, sweep: rng() * 6 } };
}
const yawTo = (a, x, z) => Math.atan2(-(x - a.x), -(z - a.z));     // yaw 0 looks north (-z); left turns are positive
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const dirOf = (yaw, pitch) => new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));

function canSee(a, b, useFov = true) {
  if (!b.alive) return false;
  const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz);
  if (d > BOT.sight) return false;
  if (useFov && d > 5 && Math.abs(wrap(yawTo(a, b.x, b.z) - a.yaw)) > BOT.fov / 2) return false;
  const dy = CHEST - EYE, len = Math.hypot(d, dy);
  return traceWall(a.x, EYE, a.z, dx / len, dy / len, dz / len, len) >= len - 0.05;
}

// A ray against a person: a cylinder for the body, a ball for the head. Returns { t, head } or null.
function hitPerson(o, d, b) {
  let best = null;
  const hx = o.x - b.x, hy = o.y - (EYE + 0.02), hz = o.z - b.z;            // head ball, r 0.18
  const hb = hx * d.x + hy * d.y + hz * d.z, hc = hx * hx + hy * hy + hz * hz - 0.18 * 0.18, hdisc = hb * hb - hc;
  if (hdisc >= 0) { const t = -hb - Math.sqrt(hdisc); if (t > 0) best = { t, head: true }; }
  const a = d.x * d.x + d.z * d.z;                                          // body cylinder, r 0.32, 0..1.45 m
  if (a > 1e-9) {
    const bb = hx * d.x + hz * d.z, cc = hx * hx + hz * hz - 0.32 * 0.32, disc = bb * bb - a * cc;
    if (disc >= 0) {
      const t = (-bb - Math.sqrt(disc)) / a, y = o.y + d.y * t;
      if (t > 0 && y >= 0 && y <= 1.45 && (!best || t < best.t)) best = { t, head: false };
    }
  }
  return best;
}

// ---- range targets ----
let targets = [];             // { c, r, x, z, up (0..1), timer, wantUp }
function hitTarget(o, d, tg) {
  if (tg.up < 0.9 || Math.abs(d.z) < 1e-6) return null;
  const t = (tg.z - o.z) / d.z;
  if (t <= 0) return null;
  const x = o.x + d.x * t, y = o.y + d.y * t;
  if (Math.abs(x - tg.x) > 0.32 || y < 0.1 || y > 1.85) return null;
  return { t, head: y > 1.45 };
}

// ---- a run ----
let score = 0, timeLeft = LENGTH[mode], lives = LIVES, frames = 0, ready = false, won = false;
let stats = {}, round = null, objective = null, switchOn = false, checkpoint = null, feed = [], banner = { text: "", t: 0 };
let hurtFlash = 0, hitFlash = 0, spectate = null, runs = 0;

function setupRun() {
  rng = mulberry32(SEED);
  L = parse(MAPS[mode]);
  actors = [];
  score = 0; lives = LIVES; timeLeft = LENGTH[mode]; won = false; switchOn = false; feed = []; banner = { text: "", t: 0 };
  hurtFlash = 0; hitFlash = 0; spectate = null;
  stats = { shots: 0, hits: 0, heads: 0, kills: 0, deaths: 0, wallHits: 0, damageTaken: 0, teamKills: { kestrel: 0, ashen: 0 }, rounds: [] };
  if (mode === "rounds") {
    round = { n: 0, kestrel: 0, ashen: 0, phase: "freeze", t: FREEZE, clock: ROUND_LIVE, hold: { kestrel: 0, ashen: 0 } };
    const k = [...L.K].sort((a, b) => a.r - b.r || a.c - b.c), x = [...L.X].sort((a, b) => b.r - a.r || a.c - b.c);
    player = makeActor("kestrel", k[1], 0, false); actors.push(player);       // the middle of the front row, facing north
    for (const at of [k[0], k[2]]) actors.push(makeActor("kestrel", at, 0, true));
    for (const at of [x[0], x[1], x[2]]) actors.push(makeActor("ashen", at, Math.PI, true));
    startRound();
  } else {
    round = null;
    player = makeActor("kestrel", L.P, 0, false); actors.push(player);
    checkpoint = L.P;
    if (mode === "mission") for (const at of L.e) { const a = makeActor("ashen", at, 0, true); a.yaw = guardFacing(at); a.post = a.yaw; actors.push(a); }
    targets = L.t.map((at, i) => ({ ...at, x: mid(at.c), z: mid(at.r), up: 0, wantUp: false, timer: 0.6 + i * 0.35 + rng() * 1.2 }));
  }
  if (mode !== "range") targets = [];
  objective = objectiveNow();
  buildVisuals();
}
// A guard faces the open side of its post: toward the most open direction.
function guardFacing(at) {
  let best = 0, bestYaw = 0;
  for (let k = 0; k < 8; k++) {
    const yaw = (k / 8) * Math.PI * 2, d = dirOf(yaw, 0);
    const t = traceWall(mid(at.c), EYE, mid(at.r), d.x, 0, d.z, 30);
    if (t > best) { best = t; bestYaw = yaw; }
  }
  return bestYaw;
}
function startRound() {
  round.n++; round.phase = "freeze"; round.t = FREEZE; round.clock = ROUND_LIVE; round.hold = { kestrel: 0, ashen: 0 };
  for (const a of actors) {
    Object.assign(a, { x: mid(a.home.c), z: mid(a.home.r), yaw: a.team === "kestrel" ? 0 : Math.PI, pitch: 0, vx: 0, vz: 0, hp: HP, alive: true,
      mag: RIFLE.mag, reserve: RIFLE.reserve, reload: 0, cd: 0, recoil: 0, kick: 0 });
    Object.assign(a.brain, { path: [], goal: null, target: null, react: 0, last: null });
  }
  spectate = null;
  say(`Round ${round.n}`, FREEZE);
}
function objectiveNow() {
  if (mode === "rounds") return { x: mid(L.O.c), z: mid(L.O.r), text: "Hold the core" };
  if (mode === "mission") return switchOn ? { x: mid(L.E.c), z: mid(L.E.r), text: "Reach the exit" } : { x: mid(L.s.c), z: mid(L.s.r), text: "Find the switch" };
  return { x: mid(L.P.c), z: mid(L.P.r) - 10, text: "Hit the targets" };
}
const say = (text, t = 2) => { banner = { text, t }; };
const log = (text) => { feed.unshift({ text, t: 4 }); feed.length = Math.min(feed.length, 4); };

const loop = createLoop({
  saveKey: SAVE,
  onScreen(screen) {
    sound.scene(screen);
    document.body.classList.toggle("playing", screen === "playing");
    if (screen !== "playing") { input.release(); touch.clear(); }
  },
  onStart() { input.reset(); setupRun(); runs++; sound.play("start"); },
});

// ---- the rules ----
function shoot(a, dir) {
  const o = { x: a.x, y: EYE, z: a.z };
  const wallT = traceWall(o.x, o.y, o.z, dir.x, dir.y, dir.z, RIFLE.range);
  let best = { t: wallT, who: null, target: null, head: false };
  for (const b of actors) {
    if (b === a || !b.alive || b.team === a.team) continue;
    const h = hitPerson(o, dir, b);
    if (h && h.t < best.t) best = { t: h.t, who: b, target: null, head: h.head };
  }
  for (const tg of targets) { const h = hitTarget(o, dir, tg); if (h && h.t < best.t) best = { t: h.t, who: null, target: tg, head: h.head }; }
  best.point = { x: o.x + dir.x * best.t, y: o.y + dir.y * best.t, z: o.z + dir.z * best.t };
  return best;
}
// Aim help (small, for thumbs and keys): a shot that would just miss someone in the open goes to their chest.
function assist(a, dir) {
  let pick = null, bestAngle = RIFLE.assist;
  const cands = mode === "range" ? targets.filter((t) => t.up >= 0.9).map((t) => ({ x: t.x, z: t.z, alive: true })) : actors.filter((b) => b.alive && b.team !== a.team);
  for (const b of cands) {
    const v = new THREE.Vector3(b.x - a.x, CHEST - EYE, b.z - a.z), len = v.length();
    v.divideScalar(len);
    const ang = Math.acos(Math.min(1, v.dot(dir)));
    if (ang < bestAngle && traceWall(a.x, EYE, a.z, v.x, v.y, v.z, len) >= len - 0.05) { bestAngle = ang; pick = v; }
  }
  return pick ?? dir;
}
function fire(a) {
  if (a.reload > 0 || a.cd > 0) return;
  if (a.mag <= 0) { if (!a.bot) { sound.play("empty"); a.cd = 0.25; } startReload(a); return; }
  a.mag--; a.cd = 1 / (a.bot ? BOT.rate : RIFLE.rate); a.flash = 0.05;
  let dir;
  if (a.bot) {
    const tg = a.brain.target;
    const err = BOT.error * (1 + Math.hypot(a.vx, a.vz) / 3) * (tg ? 1 + Math.hypot(tg.vx, tg.vz) / 6 : 1);
    dir = dirOf(a.yaw + gauss() * err, a.pitch + gauss() * err * 0.6);
  } else {
    stats.shots++;
    dir = dirOf(a.yaw, a.pitch + (a.kick ?? 0));
    if (!hitAny(a, dir)) dir = assist(a, dir);
    const moving = Math.hypot(a.vx, a.vz) / RUN, spread = RIFLE.spread + RIFLE.moveSpread * moving + a.recoil;
    dir = dirOf(Math.atan2(-dir.x, -dir.z) + gauss() * spread, Math.asin(dir.y) + gauss() * spread);
    a.recoil = Math.min(RIFLE.bloomMax, a.recoil + RIFLE.bloom);
    a.kick = Math.min(RIFLE.kickMax, (a.kick ?? 0) + RIFLE.kick);
  }
  const h = shoot(a, dir);
  if (!a.bot || dist(a, player) < 25) sound.play("shot");
  tracer(a, h.point);
  if (h.who) damage(h.who, (a.bot ? BOT.damage : RIFLE.damage) * (h.head ? RIFLE.head : 1), a, h.head);
  else if (h.target) {
    h.target.up = 0.85; h.target.wantUp = false; h.target.timer = RANGE_DOWN[0] + rng() * (RANGE_DOWN[1] - RANGE_DOWN[0]);
    stats.hits++; if (h.head) stats.heads++;
    score += h.head ? 150 : 100; hitFlash = 0.12; sound.play(h.head ? "head" : "hit");
    puff(h.point, 0xffb347, 6);
  } else { if (!a.bot) stats.wallHits++; puff(h.point, 0xc9c2b4, 4); }
  // Mission: a guard hears a shot near it.
  if (mode === "mission") for (const b of actors) if (b.bot && b.alive && !b.brain.alert && dist(a, b) < BOT.hear) alert(b, a);
  if (a.mag === 0) startReload(a);
}
const hitAny = (a, dir) => { const h = shoot(a, dir); return !!(h.who || h.target); };
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
function startReload(a) { if (a.reload > 0 || a.reserve <= 0 || a.mag >= RIFLE.mag) return; a.reload = a.bot ? BOT.reload : RIFLE.reload; if (!a.bot) sound.play("reload"); }
function alert(b, by) { b.brain.alert = true; b.brain.last = { x: by.x, z: by.z }; }
function damage(b, amount, from, head) {
  if (!b.alive) return;
  b.hp -= amount;
  if (b === player) { hurtFlash = 0.6; stats.damageTaken += amount; sound.play("hurt"); }
  if (from === player) { stats.hits++; if (head) stats.heads++; hitFlash = 0.12; sound.play(head ? "head" : "hit"); }
  puff({ x: b.x, y: head ? EYE : CHEST, z: b.z }, 0xffd23f, 5);
  if (b.bot) { if (mode === "mission") alert(b, from); if (!b.brain.target) { b.brain.lookAt = { x: from.x, z: from.z }; } }
  if (b.hp > 0) return;
  b.alive = false; b.hp = 0;
  stats.teamKills[from.team]++;
  log(`${who(from)} took out ${who(b)}${head ? " (head)" : ""}`);
  if (from === player) { stats.kills++; score += 100; sound.play("kill"); }
  if (b === player) {
    stats.deaths++;
    if (mode === "mission") {
      if (--lives <= 0) { sound.play("over"); return finish("Mission failed", `The relay held. You scored ${score}.`); }
      Object.assign(player, { x: mid(checkpoint.c), z: mid(checkpoint.r), hp: HP, alive: true, mag: RIFLE.mag, reserve: Math.max(player.reserve, 60), reload: 0, yaw: 0, pitch: 0 });
      say(`Down. ${lives} ${lives === 1 ? "life" : "lives"} left`, 1.6);
      for (const g of actors) if (g.bot) g.brain.target = null;
    } else say("You are down: watching your team", 2);
  }
}
const who = (a) => (a === player ? "You" : `${TEAM[a.team].name} ${a.id + 1}`);
function finish(title, text) { loop.end(score, title, text); }

function step(dt) {
  if (!player) return;
  timeLeft = Math.max(0, timeLeft - dt);
  for (const f of feed) f.t -= dt;
  feed = feed.filter((f) => f.t > 0);
  banner.t = Math.max(0, banner.t - dt);
  hurtFlash = Math.max(0, hurtFlash - dt); hitFlash = Math.max(0, hitFlash - dt);
  const live = mode !== "rounds" || round.phase === "live";
  // You.
  const look = input.look();
  if (player.alive) {
    const lookScale = document.pointerLockElement ? MOUSE : TOUCH_LOOK;
    player.yaw -= look.x * lookScale; player.pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, player.pitch - look.y * lookScale));
    const turn = (input.any("KeyQ") ? 1 : 0) - (input.any("KeyE") ? 1 : 0);
    player.turnHeld = turn ? (player.turnHeld ?? 0) + dt : 0;
    player.yaw = wrap(player.yaw + turn * TURN_KEYS * Math.min(1, 0.35 + player.turnHeld * 4) * dt);
    const fwd = (input.any("KeyW", "ArrowUp") ? 1 : 0) - (input.any("KeyS", "ArrowDown") ? 1 : 0) - touch.stick.y;
    const side = (input.any("KeyD", "ArrowRight") ? 1 : 0) - (input.any("KeyA", "ArrowLeft") ? 1 : 0) + touch.stick.x;
    const speed = input.any("ShiftLeft", "ShiftRight") ? WALK : RUN;
    const len = Math.max(1, Math.hypot(fwd, side));
    const s = Math.sin(player.yaw), c = Math.cos(player.yaw);
    const tx = ((-s * fwd + c * side) / len) * speed, tz = ((-c * fwd - s * side) / len) * speed;
    accelerate(player, tx, tz, dt);
    if (live && input.any("Space", "KeyJ", "Mouse0")) fire(player);
    if (input.take("KeyR")) startReload(player);
  } else { accelerate(player, 0, 0, dt); input.take("KeyR"); }
  player.recoil = Math.max(0, player.recoil - dt * 0.015);
  player.kick = Math.max(0, (player.kick ?? 0) - dt * RIFLE.settle);
  // Everyone: weapons, bots, movement.
  for (const a of actors) {
    a.cd = Math.max(0, a.cd - dt); a.flash = Math.max(0, a.flash - dt);
    if (a.reload > 0 && (a.reload -= dt) <= 0) { const n = Math.min(RIFLE.mag - a.mag, a.reserve); a.mag += n; a.reserve -= n; a.reload = 0; }
    if (!a.alive) { a.vx = a.vz = 0; continue; }
    if (a.bot) think(a, dt, live);
    move(a, dt);
  }
  separate();
  doors(dt);
  if (mode === "rounds") return roundRules(dt);
  if (mode === "mission") return missionRules();
  return rangeRules(dt);
}
function accelerate(a, tx, tz, dt) {
  const k = Math.min(1, ACCEL * dt / Math.max(0.001, Math.hypot(tx - a.vx, tz - a.vz)));   // at most ACCEL m/s² toward the target
  a.vx += (tx - a.vx) * k; a.vz += (tz - a.vz) * k;
}
function move(a, dt) {
  a.x += a.vx * dt; a.z += a.vz * dt;
  for (let it = 0; it < 2; it++) {
    const c0 = cellOf(a.x - RADIUS), c1 = cellOf(a.x + RADIUS), r0 = cellOf(a.z - RADIUS), r1 = cellOf(a.z + RADIUS);
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
      if (!solid(c, r)) continue;
      const qx = Math.max(c * CELL, Math.min(a.x, c * CELL + CELL)), qz = Math.max(r * CELL, Math.min(a.z, r * CELL + CELL));
      const dx = a.x - qx, dz = a.z - qz, d = Math.hypot(dx, dz);
      if (d >= RADIUS) continue;
      if (d > 1e-6) { a.x += (dx / d) * (RADIUS - d); a.z += (dz / d) * (RADIUS - d); }
      else { a.x = mid(cellOf(a.x)); a.z = mid(cellOf(a.z)); }
    }
  }
  a.walk = Math.hypot(a.vx, a.vz);
}
function separate() {
  for (let i = 0; i < actors.length; i++) for (let j = i + 1; j < actors.length; j++) {
    const a = actors[i], b = actors[j];
    if (!a.alive || !b.alive) continue;
    const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz);
    if (d > 0.01 && d < RADIUS * 2) { const p = (RADIUS * 2 - d) / 2; a.x -= (dx / d) * p; a.z -= (dz / d) * p; b.x += (dx / d) * p; b.z += (dz / d) * p; }
  }
}
function doors(dt) {
  for (const d of L.doors) {
    const x = mid(d.c), z = mid(d.r);
    const near = (!d.locked || switchOn) && actors.some((a) => a.alive && Math.hypot(a.x - x, a.z - z) < 2.6);
    const was = d.open;
    d.open = Math.max(0, Math.min(1, d.open + (near ? 2.2 : -1.6) * dt));
    if (was === 0 && d.open > 0 && dist(player, { x, z }) < 14) sound.play("door");
    // Nobody is crushed: a closing door waits while someone stands in it.
    if (!near && actors.some((a) => a.alive && cellOf(a.x) === d.c && cellOf(a.z) === d.r)) d.open = Math.max(d.open, 0.96);
  }
}

// Bots: see, turn, shoot; otherwise walk the path grid toward the goal.
function think(a, dt, live) {
  const b = a.brain;
  b.think -= dt; b.react = Math.max(0, b.react - dt);
  if (b.think <= 0) {
    b.think = 0.15;
    let best = null, bd = Infinity;
    if (live) for (const o of actors) if (o.team !== a.team && o.alive && canSee(a, o)) { const d = dist(a, o); if (d < bd) { bd = d; best = o; } }
    if (best && best !== b.target) b.react = BOT.react * (0.7 + rng() * 0.6);
    b.target = best;
    if (best && mode === "mission") alert(a, best);
    b.goal = goalFor(a);
  }
  const tg = b.target && b.target.alive ? b.target : null;
  let mx = 0, mz = 0;
  if (tg) {
    b.lookAt = null;
    turnToward(a, yawTo(a, tg.x, tg.z), dt);
    const d = dist(a, tg);
    a.pitch = Math.atan2(CHEST - EYE, d);
    if ((b.strafeT -= dt) <= 0) { b.strafeT = 0.6 + rng() * 0.8; b.strafe = rng() < 0.5 ? -1 : 1; }
    const s = Math.sin(a.yaw), c = Math.cos(a.yaw);
    mx = c * b.strafe * 1.6; mz = -s * b.strafe * 1.6;
    if (b.react <= 0 && Math.abs(wrap(yawTo(a, tg.x, tg.z) - a.yaw)) < 0.09) fire(a);
  } else {
    a.pitch *= 0.9;
    if (b.lookAt) { turnToward(a, yawTo(a, b.lookAt.x, b.lookAt.z), dt); if (Math.abs(wrap(yawTo(a, b.lookAt.x, b.lookAt.z) - a.yaw)) < 0.1) b.lookAt = null; }
    if (b.goal) {
      const at = { c: cellOf(a.x), r: cellOf(a.z) };
      if (!b.path.length || b.pathGoal !== `${b.goal.c},${b.goal.r}` || (b.repath -= dt) <= 0) { b.path = findPath(at, b.goal); b.pathGoal = `${b.goal.c},${b.goal.r}`; b.repath = 1.5; }
      while (b.path.length && Math.hypot(mid(b.path[0].c) - a.x, mid(b.path[0].r) - a.z) < 0.6) b.path.shift();
      const next = b.path[0];
      if (next) {
        const nx = mid(next.c) - a.x, nz = mid(next.r) - a.z, n = Math.hypot(nx, nz);
        mx = (nx / n) * BOT.speed; mz = (nz / n) * BOT.speed;
        if (!b.lookAt) turnToward(a, yawTo(a, mid(next.c), mid(next.r)), dt);
      } else if (!b.lookAt) idleLook(a, dt);
    } else if (!b.lookAt) idleLook(a, dt);
  }
  if (!live) { mx *= 0.5; mz *= 0.5; }
  accelerate(a, mx, mz, dt);
  if (a.mag < 8 && !tg) startReload(a);
}
function idleLook(a, dt) {
  const b = a.brain;
  b.sweep += dt * 0.6;
  const base = mode === "rounds" ? (a.team === "kestrel" ? 0 : Math.PI) : a.post ?? a.yaw;
  turnToward(a, base + Math.sin(b.sweep) * 0.9, dt);
}
function turnToward(a, yaw, dt) { const d = wrap(yaw - a.yaw); a.yaw = wrap(a.yaw + Math.sign(d) * Math.min(Math.abs(d), BOT.turn * dt)); }
function goalFor(a) {
  if (mode === "rounds") {
    const inZone = Math.hypot(a.x - mid(L.O.c), a.z - mid(L.O.r)) < ZONE - 0.8;
    if (inZone) return null;
    // Spread round the core: each bot takes its own cell next to it.
    const spots = [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, 1]].map(([dc, dr]) => ({ c: L.O.c + dc, r: L.O.r + dr })).filter((s) => !solid(s.c, s.r));
    return spots[a.id % spots.length];
  }
  if (mode === "mission" && a.brain.alert && a.brain.last) {
    const g = { c: cellOf(a.brain.last.x), r: cellOf(a.brain.last.z) };
    if (cellOf(a.x) === g.c && cellOf(a.z) === g.r) { a.brain.last = null; return null; }
    return g;
  }
  return null;
}
// Breadth-first search over the cells (8 directions, no corner cutting). Doors count as open unless locked.
function findPath(from, to) {
  const W = L.W, H = L.H, prev = new Int32Array(W * H).fill(-1), start = from.r * W + from.c, goal = to.r * W + to.c;
  const walkable = (c, r) => { const k = kindAt(c, r); return k === 0 || (k === 3 && (!L.doors[L.doorAt[r * W + c]].locked || switchOn)); };
  const q = [start]; prev[start] = start;
  for (let h = 0; h < q.length; h++) {
    const i = q[h];
    if (i === goal) break;
    const c = i % W, r = (i / W) | 0;
    for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const nc = c + dc, nr = r + dr, n = nr * W + nc;
      if (!walkable(nc, nr) || prev[n] !== -1) continue;
      if (dc && dr && (!walkable(c + dc, r) || !walkable(c, r + dr))) continue;
      prev[n] = i; q.push(n);
    }
  }
  if (prev[goal] === -1) return [];
  const path = [];
  for (let i = goal; i !== start; i = prev[i]) path.unshift({ c: i % W, r: (i / W) | 0 });
  return path;
}

function roundRules(dt) {
  const alive = (t) => actors.filter((a) => a.team === t && a.alive).length;
  if (!player.alive && (!spectate || !spectate.alive)) spectate = actors.find((a) => a.team === "kestrel" && a.alive) ?? null;
  if (round.phase === "freeze") { if ((round.t -= dt) <= 0) { round.phase = "live"; say("Go", 0.8); } }
  else if (round.phase === "live") {
    round.clock = Math.max(0, round.clock - dt);
    const inZone = (t) => actors.some((a) => a.team === t && a.alive && Math.hypot(a.x - mid(L.O.c), a.z - mid(L.O.r)) < ZONE);
    const k = inZone("kestrel"), x = inZone("ashen");
    if (k && !x) round.hold.kestrel += dt;
    if (x && !k) round.hold.ashen += dt;
    let winner = null, why = "";
    if (!alive("ashen")) { winner = "kestrel"; why = "Ashen are out"; }
    else if (!alive("kestrel")) { winner = "ashen"; why = "Kestrel are out"; }
    else if (round.hold.kestrel >= HOLD_WIN) { winner = "kestrel"; why = "Kestrel hold the core"; }
    else if (round.hold.ashen >= HOLD_WIN) { winner = "ashen"; why = "Ashen hold the core"; }
    else if (round.clock === 0) { winner = round.hold.kestrel > round.hold.ashen ? "kestrel" : round.hold.ashen > round.hold.kestrel ? "ashen" : "draw"; why = "Time"; }
    if (winner) {
      if (winner !== "draw") round[winner]++;
      if (winner === "kestrel") score += 300;
      stats.rounds.push({ n: round.n, winner, why });
      round.phase = "end"; round.t = ROUND_END;
      say(winner === "draw" ? `Round ${round.n}: draw` : `${why}: ${TEAM[winner].name} take round ${round.n}`, ROUND_END);
      sound.play(winner === "kestrel" ? "win" : "lose");
    }
  } else if ((round.t -= dt) <= 0) {
    if (round.kestrel >= WINS || round.ashen >= WINS) return endMatch();
    startRound();
  }
  if (timeLeft === 0) return endMatch();
}
function endMatch() {
  won = round.kestrel > round.ashen;
  if (won) score += 1000;
  sound.play(won ? "win" : "over");
  const line = `Kestrel ${round.kestrel} – ${round.ashen} Ashen. You took out ${stats.kills}. Score ${score}.`;
  finish(won ? "Victory" : round.kestrel === round.ashen ? "Draw" : "Defeat", line);
}
function missionRules() {
  const here = (at) => at && cellOf(player.x) === at.c && cellOf(player.z) === at.r;
  for (const p of L.packs) if (!p.taken && here(p)) {
    if (p.kind === "health" && player.hp >= HP) continue;
    p.taken = true; sound.play("pickup");
    if (p.kind === "health") player.hp = Math.min(HP, player.hp + 50); else player.reserve += 60;
    log(p.kind === "health" ? "Health +50" : "Ammo +60");
  }
  if (!switchOn && here(L.s)) {
    switchOn = true; checkpoint = L.s; objective = objectiveNow(); score += 250;
    sound.play("switch"); say("Switch on: the locked door is open", 2.2);
  }
  if (here(L.E)) {
    won = true; score += 1000 + Math.round(timeLeft) * 5 + lives * 200; sound.play("win");
    return finish("Mission complete", `You reached the exit with ${Math.round(timeLeft)} s left. Score ${score}.`);
  }
  if (timeLeft === 0) { sound.play("over"); finish("Out of time", `The relay held. You scored ${score}.`); }
}
function rangeRules(dt) {
  for (const tg of targets) {
    tg.timer -= dt;
    if (tg.timer <= 0) {
      tg.wantUp = !tg.wantUp;
      const [lo, hi] = tg.wantUp ? RANGE_UP : RANGE_DOWN;
      tg.timer = lo + rng() * (hi - lo);
    }
    tg.up = Math.max(0, Math.min(1, tg.up + (tg.wantUp ? 6 : -5) * dt));
  }
  if (timeLeft === 0) {
    won = true; sound.play("win");
    const acc = stats.shots ? Math.round((stats.hits / stats.shots) * 100) : 0;
    finish("Range done", `${stats.hits} hits (${stats.heads} to the head) from ${stats.shots} shots: ${acc}% accuracy. Score ${score}.`);
  }
}

// ---- drawing ----
let world = null;            // everything built for the current map and look
const flatMat = flatMaterial();
const glow = (hex) => new THREE.MeshBasicMaterial({ color: hex });
const tracerMats = { kestrel: new THREE.LineBasicMaterial({ color: 0x9be7f0, transparent: true, opacity: 0.85 }), ashen: new THREE.LineBasicMaterial({ color: 0xffc15e, transparent: true, opacity: 0.85 }) };
const tracers = Array.from({ length: 16 }, () => {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(6), 3));
  const line = new THREE.Line(g, tracerMats.kestrel);
  line.visible = false; line.frustumCulled = false; line.userData.t = 0;
  scene.add(line);
  return line;
});
let tracerAt = 0;
const muzzleWorld = new THREE.Vector3();
function tracer(a, p) {
  const line = tracers[tracerAt++ % tracers.length];
  const arr = line.geometry.attributes.position.array;
  if (a === player) { viewGun.muzzle.getWorldPosition(muzzleWorld); } else muzzleWorld.set(a.x - Math.sin(a.yaw) * 0.5, 1.35, a.z - Math.cos(a.yaw) * 0.5);
  arr.set([muzzleWorld.x, muzzleWorld.y, muzzleWorld.z, p.x, p.y, p.z]);
  line.geometry.attributes.position.needsUpdate = true;
  line.material = tracerMats[a.team];
  line.visible = true; line.userData.t = 0.05;
}
const bits = Array.from({ length: 36 }, () => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.07, 0.07), new THREE.MeshBasicMaterial({ color: 0xffffff }));
  m.visible = false; m.userData = { t: 0, v: new THREE.Vector3() };
  scene.add(m);
  return m;
});
let bitAt = 0;
function puff(p, color, n) {
  if (REDUCED_MOTION) n = Math.min(n, 2);
  for (let i = 0; i < n; i++) {
    const b = bits[bitAt++ % bits.length];
    b.position.set(p.x, p.y, p.z); b.material.color.setHex(color); b.visible = true;
    b.userData.t = 0.35 + rng() * 0.2; b.userData.v.set((rng() - 0.5) * 4, rng() * 3, (rng() - 0.5) * 4);
  }
}
// Your rifle, held in front of the camera.
const viewGun = (() => {
  const g = new THREE.Group();
  const dark = new THREE.MeshLambertMaterial({ color: 0x2b2f36, flatShading: true }), trim = new THREE.MeshLambertMaterial({ color: 0x2f8f9d, flatShading: true });
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.11, 0.55), dark); g.add(body);
  const barrel = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.045, 0.3), dark); barrel.position.set(0, 0.02, -0.4); g.add(barrel);
  const mag = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.16, 0.08), trim); mag.position.set(0, -0.12, -0.08); g.add(mag);
  const sight = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.04, 0.12), trim); sight.position.set(0, 0.08, 0.02); g.add(sight);
  const flash = new THREE.Mesh(new THREE.OctahedronGeometry(0.07, 0), new THREE.MeshBasicMaterial({ color: 0xffe08a })); flash.position.set(0, 0.02, -0.6); flash.visible = false; g.add(flash);
  const muzzle = new THREE.Object3D(); muzzle.position.set(0, 0.02, -0.58); g.add(muzzle);
  g.position.set(0.24, -0.22, -0.48);
  g.scale.setScalar(0.8);
  camera.add(g);
  return { g, mag, flash, muzzle };
})();

function disposeWorld() {
  if (!world) return;
  scene.remove(world.root);
  disposeTree(world.root);
}
// A restart on the same map and look keeps the meshes (a rebuild is a long frame on a slow machine); the people keep
// their figures, in the same order as before.
function buildVisuals() {
  const key = `${mode}|${look}`;
  if (world?.key === key && world.figs.length === actors.length && world.figs.every((f, i) => f.team === actors[i].team)) {
    actors.forEach((a, i) => Object.assign(a, world.figs[i].parts));
    return;
  }
  disposeWorld();
  const P = PALETTE[look];
  scene.background = new THREE.Color(P.sky);
  scene.fog = new THREE.Fog(P.sky, 30, 90);
  hemi.groundColor.setHex(P.ground);
  const root = new THREE.Group();
  const boxes = [];
  for (let r = 0; r < L.H; r++) for (let c = 0; c < L.W; c++) {
    const k = L.kind[r * L.W + c], x = c * CELL, z = r * CELL;
    if (k === 1) boxes.push({ x, y: 0, z, w: CELL, h: WALL_H, d: CELL, color: P.wall, wall: true, c, r, top: true });
    else {
      boxes.push({ x, y: -0.3, z, w: CELL, h: 0.3, d: CELL, color: (c + r) % 2 ? P.floorA : P.floorB, floor: true, jitter: 0.08 });
      if (k === 2) boxes.push({ x: x + 0.06, y: 0, z: z + 0.06, w: CELL - 0.12, h: CRATE_H, d: CELL - 0.12, color: P.crate, top: true, grain: 0.4 });
    }
  }
  // Hidden faces are dropped: under everything, between two walls, and the sides of floor tiles.
  const skip = (f, b) => f === 3 || (b.floor && f !== 2) || (b.wall && ((f === 0 && kindAt(b.c + 1, b.r) === 1) || (f === 1 && kindAt(b.c - 1, b.r) === 1) || (f === 4 && kindAt(b.c, b.r + 1) === 1) || (f === 5 && kindAt(b.c, b.r - 1) === 1)));
  const level = new THREE.Mesh(buildBoxes(boxes, look, { skip }), flatMat);
 
  root.add(level);
  // The ground outside the map, so the edges do not float.
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400).rotateX(-Math.PI / 2), new THREE.MeshLambertMaterial({ color: P.ground }));
  ground.position.set(L.W, -0.31, L.H);root.add(ground);
  // Doors slide up into the wall.
  const doorMeshes = L.doors.map((d) => {
    const m = new THREE.Mesh(buildBoxes([{ x: -CELL / 2, y: 0, z: -CELL / 2, w: CELL, h: WALL_H - 0.05, d: CELL, color: d.locked ? 0x8c3b2f : P.door, grain: 0.4 }], look), flatMat);
   m.position.set(mid(d.c), 0, mid(d.r)); root.add(m); return m;
  });
  // The core, its zone, the switch, the exit, packs and targets.
  const props = {};
  if (L.O) {
    const core = new THREE.Mesh(look === "voxel" ? new THREE.BoxGeometry(0.7, 0.7, 0.7) : new THREE.OctahedronGeometry(0.55, 0), glow(0x7ef9ff));
    core.position.set(mid(L.O.c), 1.3, mid(L.O.r));root.add(core);
    const ring = new THREE.Mesh(new THREE.RingGeometry(ZONE - 0.25, ZONE, look === "voxel" ? 8 : 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7 }));
    ring.position.set(mid(L.O.c), 0.03, mid(L.O.r));root.add(ring);
    Object.assign(props, { core, ring });
  }
  if (L.s) {
    const post = new THREE.Mesh(buildBoxes([{ x: -0.3, y: 0, z: -0.3, w: 0.6, h: 1.1, d: 0.6, color: 0x5d6d7e }], look), flatMat);
    post.position.set(mid(L.s.c), 0, mid(L.s.r));root.add(post);
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.2, 0.4), new THREE.MeshBasicMaterial({ color: 0xff4d4d }));
    lamp.position.set(mid(L.s.c), 1.2, mid(L.s.r));root.add(lamp);
    props.lamp = lamp;
  }
  if (L.E) {
    const pad = new THREE.Mesh(new THREE.BoxGeometry(CELL * 0.9, 0.06, CELL * 0.9), new THREE.MeshBasicMaterial({ color: 0x5cff9d, transparent: true, opacity: 0.8 }));
    pad.position.set(mid(L.E.c), 0.03, mid(L.E.r));root.add(pad); props.exit = pad;
  }
  props.packs = L.packs.map((p) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.35, 0.5), new THREE.MeshLambertMaterial({ color: p.kind === "health" ? 0xf2f2f2 : 0xf2b705, flatShading: true }));
    const cross = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.37, 0.1), new THREE.MeshBasicMaterial({ color: p.kind === "health" ? 0xd8333a : 0x4a3a10 }));
    m.add(cross); m.position.set(mid(p.c), 0.4, mid(p.r)); root.add(m); return m;
  });
  props.targets = targets.map((tg) => {
    const pivot = new THREE.Group();
    const board = figure(look, { body: 0xf3efe6, legs: 0xd8d2c4, skin: 0xd8333a, trim: 0xd8333a });
    board.root.scale.set(1, 1, 0.35);
    pivot.add(board.root);
    pivot.position.set(tg.x, 0, tg.z);
    root.add(pivot);
    return pivot;
  });
  // People.
  const shadowGeo = new THREE.CircleGeometry(0.42, look === "voxel" ? 4 : 12).rotateX(-Math.PI / 2);
  const shadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28, depthWrite: false });
  for (const a of actors) {
    a.fig = figure(look, TEAM[a.team].colors);
    a.shadow = new THREE.Mesh(shadowGeo, shadowMat);
    a.flashMesh = new THREE.Mesh(new THREE.OctahedronGeometry(0.08, 0), new THREE.MeshBasicMaterial({ color: 0xffe08a }));
   
    a.fig.gun.add(a.flashMesh); a.flashMesh.position.set(0, 0, -0.36); a.flashMesh.visible = false;
    root.add(a.fig.root, a.shadow);
  }
  scene.add(root);
  world = { key, root, doorMeshes, props, figs: actors.map((a) => ({ team: a.team, parts: { fig: a.fig, shadow: a.shadow, flashMesh: a.flashMesh } })) };
  warmUp(view.renderer, scene, camera);
}

const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
function draw(dt, now) {
  if (!world) return;
  const playing = loop.screen === "playing" || loop.screen === "paused";
  // The camera: your eyes, a teammate's when you are down, or a slow fly-round on the title screen.
  if (playing && player) {
    const eye = player.alive || !spectate ? player : spectate;
    camera.position.set(eye.x, EYE, eye.z);
    camera.rotation.set(eye.pitch + (eye.kick ?? 0), eye.yaw, 0);
    viewGun.g.visible = player.alive;
  } else {
    const t = now / 1000 * (REDUCED_MOTION ? 0 : 0.05), cx = L.W, cz = L.H, R = Math.max(L.W, L.H) * 0.9;
    camera.position.set(cx + Math.sin(t) * R, 18, cz + Math.cos(t) * R);
    camera.lookAt(cx, 0, cz);
    viewGun.g.visible = false;
  }
  // Your rifle: kick, reload dip and muzzle flash.
  if (player) {
    const kick = player.cd > 0 ? (player.cd * RIFLE.rate) * 0.04 : 0;
    const dip = player.reload > 0 ? Math.sin((1 - player.reload / RIFLE.reload) * Math.PI) * 0.25 : 0;
    viewGun.g.position.set(0.24, -0.22 - dip, -0.48 + kick);
    viewGun.g.rotation.x = dip * 1.2;
    viewGun.flash.visible = player.flash > 0;
  }
  for (const a of actors) {
    a.fig.root.visible = a !== (player.alive || !spectate ? player : spectate) || !playing;
    a.fig.root.position.set(a.x, 0, a.z);
    a.fig.root.rotation.y = a.yaw;
    a.fig.pose(dt, loop.screen === "playing" ? a.walk : 0, a.alive && (a.brain.target || a.cd > 0 || !a.bot), !a.alive);
    a.shadow.position.set(a.x, 0.02, a.z);
    a.shadow.visible = a.alive;
    a.flashMesh.visible = a.flash > 0;
  }
  world.doorMeshes.forEach((m, i) => { m.position.y = L.doors[i].open * (WALL_H - 0.1); });
  const pr = world.props;
  if (pr.core) {
    pr.core.rotation.y += REDUCED_MOTION ? 0 : dt * 1.2;
    const h = round?.hold ?? { kestrel: 0, ashen: 0 };
    pr.ring.material.color.setHex(h.kestrel > h.ashen ? 0x9be7f0 : h.ashen > h.kestrel ? 0xffc15e : 0xffffff);
  }
  if (pr.lamp) pr.lamp.material.color.setHex(switchOn ? 0x5cff9d : 0xff4d4d);
  if (pr.exit) pr.exit.material.opacity = switchOn ? 0.6 + 0.3 * Math.sin(now / 200) : 0.25;
  pr.packs.forEach((m, i) => { m.visible = !L.packs[i].taken; m.rotation.y += REDUCED_MOTION ? 0 : dt; });
  pr.targets.forEach((m, i) => { m.rotation.x = -(1 - targets[i].up) * Math.PI / 2; });
  for (const l of tracers) if (l.visible && (l.userData.t -= dt) <= 0) l.visible = false;
  for (const b of bits) if (b.visible) {
    const u = b.userData;
    if ((u.t -= dt) <= 0) { b.visible = false; continue; }
    u.v.y -= 9 * dt; b.position.addScaledVector(u.v, dt);
  }
  // HUD.
  if (player) {
    hud("hp", `Health ${Math.max(0, Math.ceil(player.hp))}${mode === "mission" ? ` · Lives ${lives}` : ""}`);
    hud("ammo", player.reload > 0 ? "Reloading…" : `Ammo ${player.mag} / ${player.reserve}`);
    hud("score", `Score ${score}`);
    hud("best", `Best ${loop.best}`);
    let info;
    if (mode === "rounds") {
      const h = round.hold, hold = Math.max(h.kestrel, h.ashen);
      info = `Kestrel ${round.kestrel} – ${round.ashen} Ashen · round ${round.n} · ${clock(round.phase === "live" ? round.clock : ROUND_LIVE)}${hold > 0 ? ` · core ${h.kestrel >= h.ashen ? "Kestrel" : "Ashen"} ${hold.toFixed(1)} / ${HOLD_WIN}` : ""} · match ${clock(timeLeft)}`;
    } else info = `${objective.text} · ${clock(timeLeft)}`;
    hud("info", info);
    hud("banner", banner.t > 0 ? banner.text : "");
    const list = $("feed"), html = feed.map((f) => `<li>${f.text}</li>`).join("");
    if (list.innerHTML !== html) list.innerHTML = html;
    $("cross").classList.toggle("hit", hitFlash > 0);
    $("hurt").style.opacity = String(Math.min(0.85, hurtFlash));
  }
}

// ---- mode and look buttons ----
function showChoices() {
  for (const b of document.querySelectorAll('button[data-action="mode"]')) b.textContent = `Mode: ${MODES[mode]}`;
  for (const b of document.querySelectorAll('button[data-action="look"]')) b.textContent = `Look: ${LOOKS[look]}`;
}
document.addEventListener("click", (e) => {
  const a = e.target.closest("button[data-action]")?.dataset.action;
  if (a === "mode") { const k = Object.keys(MODES); mode = k[(k.indexOf(mode) + 1) % k.length]; keepSettings(); showChoices(); setupRun(); }
  if (a === "look") { const k = Object.keys(LOOKS); look = k[(k.indexOf(look) + 1) % k.length]; keepSettings(); showChoices(); buildVisuals(); }
});
showChoices();
setupRun();

// ---- the frame loop: fixed-step rules, then drawing ----
let last = performance.now(), acc = 0, steps = 0;   // steps: fixed rule steps run so far (the checks wait in game time)
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  view.guard(dt);
  if (loop.screen === "playing") {
    acc += Math.min(dt, 0.25);
    while (acc >= STEP && loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP); steps++; acc -= STEP; } // ghostBot: the test bot, if one is attached
  } else { acc = 0; input.look(); }
  draw(loop.screen === "playing" ? dt : 0, now);
  view.render();
  frames++;
  ready = true;
}
requestAnimationFrame(frame);

// Read-only debug output for the checks, the bot (tests/bots/shooter.js) and the Ghost Screenshots play test.
const r2 = (v) => +v.toFixed(2);
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get mode() { return mode; }, get look() { return look; }, get saveKey() { return SAVE; },
  get timeLeft() { return r2(timeLeft); }, get lives() { return mode === "mission" ? lives : undefined; }, get won() { return won; },
  get player() { return player ? { x: r2(player.x), y: EYE, z: r2(player.z), yaw: r2(player.yaw), pitch: r2(player.pitch), hp: Math.ceil(player.hp), alive: player.alive } : null; },
  get ammo() { return player ? { mag: player.mag, reserve: player.reserve, reloading: player.reload > 0 } : null; },
  get figures() { return actors.filter((a) => a !== player).map((a) => ({ id: a.id, team: a.team, x: r2(a.x), z: r2(a.z), yaw: r2(a.yaw), hp: Math.ceil(a.hp), alive: a.alive, seen: player.alive && canSee(player, a, false) })); },
  get targets() { return targets.map((t) => ({ x: t.x, z: t.z, up: t.up >= 0.9 })); },
  get round() { return round ? { n: round.n, kestrel: round.kestrel, ashen: round.ashen, phase: round.phase, hold: { kestrel: r2(round.hold.kestrel), ashen: r2(round.hold.ashen) } } : null; },
  get objective() { return objective; }, get switchOn() { return switchOn; },
  get doors() { return L.doors.map((d) => ({ c: d.c, r: d.r, locked: d.locked, open: r2(d.open) })); },
  get map() { return L.rows; }, get cell() { return CELL; }, get stats() { return JSON.parse(JSON.stringify(stats)); },
  get frames() { return frames; }, get steps() { return steps; }, get ready() { return ready; }, get pixelRatio() { return view.ratio; }, get softwareGpu() { return view.software; },
  get draws() { return view.renderer.info.render.calls; }, get programs() { return view.renderer.info.programs?.length ?? 0; }, get triangles() { return view.renderer.info.render.triangles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
