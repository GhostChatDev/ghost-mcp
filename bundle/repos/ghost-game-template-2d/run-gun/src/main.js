// Iron Rain: a run-and-gun starter. Push right through a desert war zone with a gun that aims eight ways, pick up
// spread and heavy guns from crates, lob grenades, free hostages, and blow up the tank at the end. Three hits a life,
// three lives; you come back where you fell. The moves and enemies come from src/action.js; this file is the stage,
// its rules, its sound and its HUD. Two looks (src/art.js): Pixel and Painted.
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, VIEW, SOLID, createWorld, stepWorld, hurtPlayer, feetOf } from "./action.js";
import { createArt, LOOKS } from "./art.js";
import { createHost } from "./host.js";

// ---- the stage: one character per 16 px tile (see src/action.js for #, =, ^; the rest are marks) ----
//   P start   o medal (score)   w weapon crate   H hostage   s rifleman   b drone   t turret   B heavy trooper   K the tank
const LEVEL = [
  "#                                                                                                                                                                                                                          #",
  "#                                                                                                                                                                                                                          #",
  "#                                                                                                                                                                                                                          #",
  "#                                                                                                                                                                                                                          #",
  "#                                                                                                                                                                                                                          #",
  "#                                                                                                                                                                                                                          #",
  "#                                                             b                                                              b                                                                                             #",
  "#                                                      b                                                                           b                                                                                       #",
  "#                                                                                                                                                                                                                          #",
  "#                                                                                                                 s   B                                                                                                    #",
  "#                                              s          t                                                    ##########                                ooso                                                              #",
  "#                                           =======       ##                 o                             o   ##########                               ======                                                             #",
  "#              oo    o                              oo    ##                ===                         #################                                                                                                  #",
  "#  P        w     s     ##    s     H                     ##                        s     s    H  w     #################               t          ^^^          H     B   w           H                      K             #",
  "##########################################################################       ###########################################################################################################################################",
  "##########################################################################       ###########################################################################################################################################",
  "##########################################################################       ###########################################################################################################################################",
];

// ---- tuning ----
const PISTOL = { speed: 360, rate: 5, damage: 1, aim8: true, life: 0.75 };
const WEAPONS = {                                             // crates hand these out in turn; each runs out
  spread: { name: "Spread", gun: { ...PISTOL, rate: 4, spread: [-0.22, 0, 0.22] }, ammo: 45 },
  heavy: { name: "Heavy", gun: { ...PISTOL, rate: 13, speed: 420 }, ammo: 140 },
};
const CRATES = ["spread", "heavy"];
const MOVES = {
  hp: 3, run: 120, jump: 340, iframes: 1.6, crouch: true, spikes: 1,
  gun: PISTOL, thrown: { speed: 150, up: 240, damage: 7, cost: 1, kind: "grenade", boom: 28 },
};
const TANK = { tank: { letter: "K", w: 56, h: 34, hp: 70, speed: 0, touch: 2, sight: 470, heavy: true, boss: true, look: "tank", score: 6000, think: tankThink } };
const KINDS = { gunner: { rate: 1.9, shot: 140 }, brute: { hp: 12, score: 500 }, ...TANK };
const LIVES = 3, ROUND_S = ROUND ?? 300, MEDAL = 100, HOSTAGE = 500, GRENADES = 8;

// The tank rolls back and forth across its yard, lobs a shell to where you stand, and sweeps its machine gun at
// standing height: crouch under it. Below half health it fires faster.
function tankThink(world, e, dt, { sees }) {
  const p = world.p;
  if (!e.awake) { e.vx = 0; if (!sees) return; e.awake = true; e.cd = 1.4; e.mg = 2.6; world.events.push({ type: "bosswarn", x: e.x, y: e.y }); }
  const angry = e.hp < e.maxHp / 2;
  e.face = -1; e.flash = Math.max(0, (e.flash ?? 0) - dt); e.mg -= dt;
  e.vx = Math.sin(world.time * 0.8) * 36;
  if (e.x < e.home.x - 100) e.vx = Math.abs(e.vx); else if (e.x > e.home.x + 8) e.vx = -Math.abs(e.vx);
  if (e.cd <= 0) {
    const T = 1.15, g = 520, sx = e.x - 26, sy = e.y - 30;
    world.shots.push({ from: "enemy", kind: "shell", x: sx, y: sy, vx: (p.x - sx) / T, vy: (p.y - 6 - sy - 0.5 * g * T * T) / T, gravity: g, r: 5, damage: 1, life: 3 });
    e.cd = angry ? 1.7 : 2.5; e.flash = 0.12;
    world.events.push({ type: "cannon", x: sx, y: sy });
  }
  if (e.mg <= 0) {
    for (let i = 0; i < 4; i++) world.shots.push({ from: "enemy", kind: "enemy", x: e.x - 30 - i * 16, y: e.y - 25, vx: -230, vy: 0, r: 3, damage: 1, life: 3 });
    e.mg = angry ? 2.4 : 3.2;
    world.events.push({ type: "enemyshot", x: e.x - 30, y: e.y - 25 });
  }
}

// ---- look (saved), sound, input ----
const SLUG = "iron-rain", SETTINGS = `${SLUG}-settings-v1`;
const query = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(SETTINGS) || "{}") ?? {}; } catch { return {}; } })();
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[saved.look] ? saved.look : "pixel";
const THEME = {
  sky: ["#2a1a30", "#a0503c", "#f2b866"], sun: { x: 0.3, y: 0.55, r: 40, color: "#ffcf7a" },
  layers: [
    { kind: "dunes", color: "#8a4a3e", speed: 0.08, base: 0.7, height: 0.2 },
    { kind: "city", color: "#5a3036", speed: 0.2, base: 0.82, height: 0.38 },
    { kind: "dunes", color: "#3e2228", speed: 0.4, base: 0.92, height: 0.12 },
  ],
  haze: "#e0904a", motes: "#ffe0a0", light: "#ffd090",
  tile: { top: "#e0b878", body: "#8a6040", dark: "#5a3c28", line: "#140c08", platform: "#8a8070", spike: "#c8ccd0", accent: "#ffd040" },
  hero: { body: "#3c5c8a", trim: "#e6d6a6", skin: "#e8b48c", hair: "#2a1a10", scarf: "#d83a2a", blade: "#ffd860", line: "#0c0806" },
  figures: {
    hero: { h: 27, bulk: 6, head: 4.4, scarf: true, weapon: "gun" },
    gunner: { h: 26, bulk: 5.5, head: 4.2, helmet: true, weapon: "gun", colors: { body: "#6a6a3a", trim: "#c8b880", skin: "#c99a7a", hair: "#2a2a18" } },
    brute: { h: 33, bulk: 9, head: 4.6, helmet: true, weapon: "club", colors: { body: "#5a5236", trim: "#a89868", skin: "#c99a7a", hair: "#2a2a18" } },
    flyer: { wings: true, colors: { body: "#4a4e58", trim: "#e0a040" } },
    turret: { box: true, colors: { body: "#6a6650", trim: "#e05a3a" } },
    tank: { vehicle: true, colors: { body: "#6e6a42", trim: "#d8c070" } },
  },
};
let art = createArt(look, THEME);
const keep = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original 4-bar march (D minor: Dm Bb C A), one token per sixteenth ("." rests).
const SONG = { bpm: 148, tracks: [
  { instrument: [.6, 0, 0, .005, .05, .05, 1, 1.3], notes: "D2 . D2 D3 D2 . D2 D3 D2 . D2 D3 C3 . D3 . Bb1 . Bb1 Bb2 Bb1 . Bb1 Bb2 Bb1 . Bb1 Bb2 A2 . Bb2 . C2 . C2 C3 C2 . C2 C3 C2 . C2 C3 D3 . C3 . A1 . A1 A2 A1 . A1 A2 C#2 . C#2 C#3 E3 . A2 ." },
  { instrument: [.16, 0, 0, .01, .1, .12, 2, .8], notes: "D5 . . . A4 . . . D5 . F5 . E5 . D5 . F5 . . . D5 . . . Bb4 . D5 . F5 . G5 . E5 . . . C5 . . . G4 . C5 . E5 . G5 . A5 . . . E5 . . . C#5 . E5 . A5 . E5 ." },
  { instrument: [.06, 0, 0, 0, .004, .04, 4, .8], notes: "A7 . . . A7 . A7 . A7 . . . A7 . A7 A7 A7 . . . A7 . A7 . A7 . . . A7 . A7 A7 A7 . . . A7 . A7 . A7 . . . A7 . A7 A7 A7 . . . A7 . A7 . A7 . . . A7 A7 A7 A7" },
] };
const sound = createSound({ saveKey: `${SLUG}-sound-v1`, music: SONG, effects: {
  start: [, , 330, .02, .03, .25, 1, 1.4, 4, , 220, .06],
  jump: [.5, , 260, .01, .03, .09, 1, 1.4, 10],
  shoot: [.35, , 700, , .01, .06, 4, 1.6, -30, , , , , .3],
  heavy: [.3, , 500, , .01, .04, 4, 2, -40, , , , , .6],
  throw: [.4, , 380, .01, .02, .08, 1, 1.5, -14],
  boom: [1.4, , 60, .01, .12, .45, 4, 2.4, , , , , , 1.6, , .4, .1],
  hit: [.6, , 300, .005, .01, .06, 3, 1.8, -20, , , , , .5],
  kill: [.9, , 160, .01, .05, .28, 4, 1.8, -5, , , , , .8, , .2],
  hurt: [1.2, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  item: [, , 1400, , .05, .2, 1, 1.8, , , 700, .05],
  weapon: [, , 400, .02, .1, .3, 1, 1.4, , , 600, .08, .08],
  hostage: [, , 520, .03, .1, .35, 1, 1.6, , , 260, .1, .1],
  cannon: [1.1, , 80, .01, .08, .35, 4, 2, -2, , , , , 1.2],
  warn: [.9, , 120, .05, .2, .4, 2, 1.2, , , , , , .5],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();

// ---- the run ----
let world, score = 0, lives = LIVES, timeLeft = ROUND_S, won = false, respawnT = 0, safe, crate = 0, weapon = null, freed = 0, hurtLog = [], moves = {};
const MOVE_EVENTS = ["jump", "shoot", "throw", "boom"];
const loop = createLoop({
  saveKey: `${SLUG}-save-v1`,
  onScreen: (s) => { sound.scene(s); document.body.classList.toggle("playing", s === "playing"); },
  onStart() {
    input.reset();
    world = newWorld();
    score = 0; lives = LIVES; timeLeft = ROUND_S; won = false; respawnT = 0; crate = 0; weapon = null; freed = 0; hurtLog = []; moves = {};
    sound.play("start");
  },
});
function newWorld() {
  const w = createWorld({ rows: LEVEL, moves: MOVES, kinds: KINDS, seed: 11, camera: { oneWay: true } });
  w.p.ammo2 = GRENADES;
  safe = feetOf(w.lv.find("P")[0]);
  return w;
}
world = newWorld();

function controls() {
  const h = host.touch, any = (...k) => input.any(...k);
  const dir = h.dir || (any("ArrowRight", "KeyD") ? 1 : 0) - (any("ArrowLeft", "KeyA") ? 1 : 0);
  const jumpKey = input.take("Space", "KeyZ") || (h.jump && !controls.touchJump);
  controls.touchJump = h.jump;
  return {
    dir, up: any("ArrowUp", "KeyW"), down: any("ArrowDown", "KeyS"), jump: jumpKey, jumpHeld: any("Space", "KeyZ") || h.jump,
    shoot: any("KeyJ", "KeyX"), shootPressed: input.take("KeyJ", "KeyX"), special: input.take("KeyK", "KeyC"),
  };
}
function arm(name) {                                           // a crate's gun, until its ammo runs out
  const p = world.p;
  if (!name) { p.m.gun = PISTOL; p.ammo = Infinity; weapon = null; return; }
  p.m.gun = WEAPONS[name].gun; p.ammo = WEAPONS[name].ammo; weapon = name;
}

function step(dt) {
  const p = world.p;
  if (respawnT > 0) {                                     // back where you fell, blinking, with the screen cleared of shots
    respawnT -= dt;
    stepWorld(world, { dir: 0 }, dt);
    if (respawnT <= 0) {
      const x = Math.max(safe.x, world.camera.x + 40);
      Object.assign(p, { x, y: safe.y, vx: 0, vy: 0, hp: p.maxHp, alive: true, inv: 2.2, hurtT: 0, dashT: 0, attackT: 0 });
      if (!standable(x, safe.y)) p.x = safe.x;
      world.shots.length = 0; arm(null);
    }
    return tick(dt);
  }
  stepWorld(world, controls(), dt);
  if (p.alive && p.onGround && standable(p.x, p.y)) safe = { x: p.x, y: p.y };
  if (p.alive && p.y - p.h > world.lv.H * TILE) hurtPlayer(world, 99, p.x, "pit");
  for (const e of world.events) {
    if (MOVE_EVENTS.includes(e.type)) moves[e.type] = (moves[e.type] ?? 0) + 1;
    if (e.type === "item") {
      const it = e.item;
      if (it.ch === "o") { it.taken = true; score += MEDAL; sound.play("item"); art.react([{ type: "burst", x: it.x, y: it.y, n: 8 }]); }
      else if (it.ch === "w") { it.taken = true; arm(CRATES[crate++ % CRATES.length]); sound.play("weapon"); art.react([{ type: "burst", x: it.x, y: it.y, n: 12 }]); }
      else if (it.ch === "H") { it.taken = true; freed++; score += HOSTAGE; p.ammo2 += 3; sound.play("hostage"); art.react([{ type: "burst", x: it.x, y: it.y - 6, n: 14, color: "#ffffff" }]); }
    } else if (e.type === "weapon") arm(null);
    else if (e.type === "kill") {
      score += e.score ?? 100; sound.play("kill");
      if (e.kind === "tank") return finish();
    } else if (e.type === "hit") sound.play("hit");
    else if (e.type === "jump") sound.play("jump");
    else if (e.type === "shoot") sound.play(weapon === "heavy" ? "heavy" : "shoot");
    else if (e.type === "throw") sound.play("throw");
    else if (e.type === "boom") sound.play("boom");
    else if (e.type === "cannon") sound.play("cannon");
    else if (e.type === "hurt") { sound.play("hurt"); hurtLog.push(`${e.why} at column ${Math.floor(e.x / TILE)}`); }
    else if (e.type === "bosswarn") sound.play("warn");
    else if (e.type === "dead") {
      lives--;
      if (lives <= 0) { sound.play("over"); return loop.end(score, "Game over", `The rain stopped you. ${freed} hostages freed. Score ${score}.`); }
      respawnT = 1.0;
    }
  }
  art.react(world.events, world);
  return tick(dt);
}
// Ground a life can start on: solid underfoot, no wire.
function standable(x, y) {
  const c = Math.floor(x / TILE), r = Math.floor((y - 1) / TILE);
  return SOLID(world.lv.get(c, r + 1)) && world.lv.get(c, r) !== 3 && SOLID(world.lv.get(Math.floor((x - 6) / TILE), r + 1)) && SOLID(world.lv.get(Math.floor((x + 6) / TILE), r + 1));
}
function tick(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && loop.screen === "playing") { sound.play("over"); loop.end(score, "Time's up", `The tank held the yard. Score ${score}.`); }
}
function finish() {
  won = true;
  const bonus = Math.round(timeLeft) * 10 + lives * 1000 + freed * 300;
  score += bonus;
  sound.play("win");
  loop.end(score, "Mission complete", `The tank is scrap. ${world.stats.kills} enemies, ${freed} of ${LEVEL.join("").split("H").length - 1} hostages freed, ${lives} lives left, bonus ${bonus}. Score ${score}.`);
}

// ---- the HUD (the page) and the picture (src/art.js) ----
const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
function draw(dt) {
  if (loop.screen !== "playing") { world.camera.x += (loop.screen === "title" ? 12 : 0) * dt; world.camera.x %= (world.lv.W * TILE - VIEW.w); }
  art.draw(world, { dt: loop.screen === "playing" ? dt : 0 });
  const p = world.p;
  hud("score", `Score ${score}`);
  hud("lives", `Lives ${lives}`);
  hud("gun", weapon ? `${WEAPONS[weapon].name} ${p.ammo}` : "Pistol");
  hud("bombs", `Grenades ${p.ammo2}`);
  hud("time", `Time ${Math.ceil(timeLeft)}`);
  hud("best", `Best ${loop.best}`);
  $("life").style.width = `${(p.hp / p.maxHp) * 100}%`;
  const boss = world.enemies.find((e) => e.kind === "tank");
  $("boss").hidden = !(boss?.awake && boss.alive);
  if (boss) $("boss-life").style.width = `${(Math.max(0, boss.hp) / boss.maxHp) * 100}%`;
}
const host = createHost({ getArt: () => art, step, draw, playing: () => loop.screen === "playing", playerX: () => (world.p.x - world.camera.x) / VIEW.w });

function showLook() { for (const b of document.querySelectorAll('button[data-action="look"]')) b.textContent = `Look: ${LOOKS[look]}`; }
document.addEventListener("click", (e) => {
  if (e.target.closest("button[data-action]")?.dataset.action !== "look") return;
  const k = Object.keys(LOOKS); look = k[(k.indexOf(look) + 1) % k.length]; keep(); art = createArt(look, THEME); showLook();
});
showLook();

// Read-only debug output for the checks, the bot (tests/bots/run-gun.js) and the Ghost Screenshots play test.
const r1 = (v) => +v.toFixed(1);
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get lives() { return lives; }, get timeLeft() { return +timeLeft.toFixed(2); }, get won() { return won; }, get look() { return look; },
  get player() { const p = world.p; return { x: r1(p.x), y: r1(p.y), w: p.w, h: p.h, vx: r1(p.vx), vy: r1(p.vy), hp: p.hp, maxHp: p.maxHp, onGround: p.onGround, state: p.state, face: p.face, alive: p.alive, crouch: p.crouch, aim: p.aim.map(r1), inv: r1(p.inv) }; },
  get weapon() { return weapon ? { name: weapon, ammo: world.p.ammo } : { name: "pistol", ammo: null }; }, get grenades() { return world.p.ammo2; }, get freed() { return freed; },
  get enemies() { return world.enemies.filter((e) => e.alive).map((e) => ({ kind: e.kind, x: r1(e.x), y: r1(e.y), w: e.w, h: e.h, hp: e.hp, state: e.state, awake: !!e.awake })); },
  get shots() { return world.shots.map((s) => ({ from: s.from, kind: s.kind, x: r1(s.x), y: r1(s.y), vx: r1(s.vx), vy: r1(s.vy) })); },
  get boss() { const b = world.enemies.find((e) => e.kind === "tank"); return b ? { kind: b.kind, hp: b.hp, maxHp: b.maxHp, alive: b.alive, awake: !!b.awake, x: r1(b.x), y: r1(b.y), vx: r1(b.vx), w: b.w } : null; },
  get items() { return world.items.filter((i) => !i.taken).map((i) => ({ ch: i.ch, x: i.x, y: i.y })); },
  get camera() { return { x: r1(world.camera.x), y: r1(world.camera.y) }; },
  get stats() { return { ...world.stats }; }, get hurtLog() { return hurtLog.slice(-30); }, get moves() { return { ...moves }; },
  get map() { return LEVEL; }, get tile() { return TILE; },
  get frames() { return host.frames; }, get steps() { return host.steps; }, get ready() { return host.ready; }, get particles() { return art.particles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
