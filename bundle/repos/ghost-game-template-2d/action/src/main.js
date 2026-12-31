// Arc Blade: a dash-and-slash action starter. Run, dash, wall-jump up sheer cliffs, cut with a three-hit energy blade
// (it knocks shots back), fire a buster that charges while held, and beat the Warden at the end of the stage.
// Ranked at the end on time, damage and kills. The moves and enemies come from src/action.js; this file is the stage,
// its rules, its sound and its HUD. Two looks (src/art.js): Pixel and Painted.
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, VIEW, createWorld, stepWorld, hurtPlayer, feetOf } from "./action.js";
import { createArt, LOOKS } from "./art.js";
import { createHost } from "./host.js";

// ---- the stage: one character per 16 px tile (see src/action.js for #, =, ^; the rest are marks) ----
//   P start   C checkpoint   o crystal (score)   h health   g grunt   s gunner   b flier   t turret   B brute   K the Warden
// Column 183 (rows 10..13) is the door to the Warden's room: it shuts behind you.
const LEVEL = [
  "#                                                                                                                                                                                      #                             #",
  "#                                                                                                                                                                                      #                             #",
  "#                                                                                                                                                                                      #                             #",
  "#                                                                                                                                                                                      #                             #",
  "#                                                                            t      C   g    o                                                                                         #                             #",
  "#                                                                         #######################                                                                                      #                             #",
  "#                                                         b               #######################              b                                                      t                #                             #",
  "#                                                   b                     #######################                                                                    ==                #                             #",
  "#                                                                         #######################   g                                                                                  #                             #",
  "#                                                      o                  ###############################         o                                                                    #                             #",
  "#                     oso                             ====                ###############################        ====                                 so                                                             #",
  "#                   ======                      ====                      ###############################  ====        h                            ======                                ====              ====     #",
  "#                                     o o o                               ###############################            ====                   ##              ##                                                       #",
  "#  P          g               g               ^^^^^^^^^^^^^^^   s   h   o ###############################                       B     C     ## s            ##  g g       h o o                        K             #",
  "##################################   ####################################################################                #############################################################################################",
  "##################################   ####################################################################                #############################################################################################",
  "##################################   ####################################################################                #############################################################################################",
];
const DOOR = { c: 183, rows: [10, 11, 12, 13] };

// ---- tuning ----
const MOVES = {
  hp: 16, run: 140, jump: 360, dash: 300, dashTime: 0.26, airDash: 1, wallJump: true, wallSlide: 60, iframes: 1.1, spikes: 4,
  melee: { reach: 26, height: 30, time: 0.26, active: [0.15, 0.65], combo: [2, 2, 4], window: 0.28, knock: 120, reflect: true, dashCut: true },
  gun: { speed: 330, rate: 6, damage: 1, charge: 0.9, bigDamage: 5, life: 0.9 },
};
const KINDS = { boss: { hp: 60, speed: 60, shot: 170, damage: 2, score: 5000 } };
const LIVES = 3, ROUND_S = ROUND ?? 300, CRYSTAL = 50;

// ---- look (saved), sound, input ----
const SLUG = "arc-blade", SETTINGS = `${SLUG}-settings-v1`;
const query = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(SETTINGS) || "{}") ?? {}; } catch { return {}; } })();
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[saved.look] ? saved.look : "pixel";
const THEME = {
  sky: ["#0e1430", "#2c3570", "#d0705a"], sun: { x: 0.78, y: 0.42, r: 26, color: "#ffc48a" },
  layers: [
    { kind: "mountains", color: "#33346a", speed: 0.08, base: 0.66, height: 0.4 },
    { kind: "city", color: "#24264c", speed: 0.22, base: 0.8, height: 0.36 },
    { kind: "hills", color: "#171a36", speed: 0.4, base: 0.9, height: 0.12 },
  ],
  haze: "#d0705a", motes: "#ffd9a8", light: "#ffd4a0",
  tile: { top: "#5fd0c8", body: "#2a2f4a", dark: "#1a1d30", line: "#07070f", platform: "#7a86a8", spike: "#e6ecf5", accent: "#ffcf5a" },
  hero: { body: "#2f62c8", trim: "#eef2fa", skin: "#f1c7a0", hair: "#1a1830", scarf: "#ff7a3a", blade: "#6ff7ff", line: "#06060c" },
};
let art = createArt(look, THEME);
const keep = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original 4-bar loop (driving, A minor: Am F C G), one token per sixteenth ("." rests).
const SONG = { bpm: 138, tracks: [
  { instrument: [.6, 0, 0, .005, .06, .06, 1, 1.2], notes: "A2 . A3 . A2 . A3 . A2 . A3 . G2 . A3 . F2 . F3 . F2 . F3 . F2 . F3 . E2 . F3 . C3 . C4 . C3 . C4 . C3 . C4 . B2 . C4 . G2 . G3 . G2 . G3 . G2 . D3 . E3 . G3 ." },
  { instrument: [.18, 0, 0, .01, .08, .14, 2, .9], notes: "E5 . . . A5 . . . G5 . E5 . D5 . C5 . C5 . . . F5 . . . E5 . C5 . A4 . C5 . G5 . . . E5 . . . G5 . C5 . B4 . G4 . D5 . . . G5 . . . A5 . G5 . D5 . B4 ." },
  { instrument: [.05, 0, 0, 0, .005, .03, 4, 1], notes: ". . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 ." },
] };
const sound = createSound({ saveKey: `${SLUG}-sound-v1`, music: SONG, effects: {
  start: [, , 537, .02, .02, .22, 1, 1.59, -6.98, 4.97],
  jump: [.6, , 280, .01, .03, .1, 1, 1.4, 12],
  dash: [.5, , 900, .01, .02, .12, 4, .6, -40],
  swing: [.5, , 600, .01, .01, .07, 3, 2.2, -30, , , , , .4],
  hit: [.8, , 220, .01, .02, .1, 2, 1.6, -12, , , , , .6],
  kill: [1, , 140, .01, .06, .3, 4, 1.8, -6, , , , , .8, , .2],
  shoot: [.4, , 1100, .01, .01, .05, 1, 1.8, -50],
  bigshot: [.8, , 300, .02, .05, .25, 1, 1.4, -10, , , , , .3],
  hurt: [1.2, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  item: [, , 1675, , .06, .24, 1, 1.82, , , 837, .06],
  heal: [, , 700, .02, .1, .3, 0, 1.4, , , 350, .05, .05],
  checkpoint: [, , 520, .02, .1, .3, 1, 1.5, , , 260, .08],
  warn: [.9, , 120, .05, .2, .4, 2, 1.2, , , , , , .5],
  block: [.7, , 1500, .005, .01, .06, 3, 2, -60],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();

// ---- the run ----
let world, hurtLog = [], moves = {}, score = 0, lives = LIVES, timeLeft = ROUND_S, won = false, checkpoint, respawnT = 0, bossLocked = false, rank = "", ready = false;
const loop = createLoop({
  saveKey: `${SLUG}-save-v1`,
  onScreen: (s) => { sound.scene(s); document.body.classList.toggle("playing", s === "playing"); },
  onStart() {
    input.reset();
    world = createWorld({ rows: LEVEL, moves: MOVES, kinds: KINDS, seed: 7 });
    score = 0; lives = LIVES; timeLeft = ROUND_S; won = false; respawnT = 0; bossLocked = false; rank = ""; hurtLog = []; moves = {};
    checkpoint = feetOf(world.lv.find("P")[0]);
    sound.play("start");
  },
});
world = createWorld({ rows: LEVEL, moves: MOVES, kinds: KINDS, seed: 7 });
checkpoint = feetOf(world.lv.find("P")[0]);

function controls() {
  const h = host.touch, any = (...k) => input.any(...k);
  const dir = h.dir || (any("ArrowRight", "KeyD") ? 1 : 0) - (any("ArrowLeft", "KeyA") ? 1 : 0);
  const jumpKey = input.take("Space", "KeyZ") || (h.jump && !controls.touchJump);
  controls.touchJump = h.jump;
  return {
    dir, up: any("ArrowUp", "KeyW"), down: any("ArrowDown", "KeyS"), jump: jumpKey, jumpHeld: any("Space", "KeyZ") || h.jump,
    attack: input.take("KeyJ", "KeyX"), dash: input.take("KeyK", "KeyC", "ShiftLeft", "ShiftRight"), dashHeld: any("KeyK", "KeyC", "ShiftLeft", "ShiftRight"),
    shoot: any("KeyL", "KeyV"), shootPressed: input.take("KeyL", "KeyV"),
  };
}

const MOVE_EVENTS = ["jump", "walljump", "dash", "swing", "shoot", "bigshot", "reflect"];   // counted for the checks
function step(dt) {
  const p = world.p;
  if (respawnT > 0) {                                     // a moment after losing a life, back at the last checkpoint
    respawnT -= dt;
    stepWorld(world, { dir: 0 }, dt);
    if (respawnT <= 0) {
      Object.assign(p, { x: checkpoint.x, y: checkpoint.y, vx: 0, vy: 0, hp: p.maxHp, alive: true, inv: 1.5, hurtT: 0, ledge: null, dashT: 0, attackT: 0 });
      world.shots.length = 0;
    }
    return tick(dt);
  }
  stepWorld(world, controls(), dt);
  if (p.alive && p.y - p.h > world.lv.H * TILE) hurtPlayer(world, 99, p.x, "pit");
  for (const e of world.events) {
    if (MOVE_EVENTS.includes(e.type)) moves[e.type] = (moves[e.type] ?? 0) + 1;
    if (e.type === "item") {
      const it = e.item;
      if (it.ch === "o") { it.taken = true; score += CRYSTAL; sound.play("item"); art.react([{ type: "burst", x: it.x, y: it.y, n: 8 }]); }
      else if (it.ch === "h") { it.taken = true; p.hp = Math.min(p.maxHp, p.hp + 6); sound.play("heal"); }
      else if (it.ch === "C" && !it.on) { for (const o of world.items) if (o.ch === "C") o.on = false; it.on = true; checkpoint = { x: it.x, y: it.y + TILE / 2 }; sound.play("checkpoint"); }
    } else if (e.type === "kill") {
      score += e.score ?? 100; sound.play("kill");
      if (e.kind === "boss") return finish(true);
    } else if (e.type === "hit") sound.play("hit");
    else if (e.type === "swing") sound.play("swing");
    else if (e.type === "dash") sound.play("dash");
    else if (e.type === "jump" || e.type === "walljump") sound.play("jump");
    else if (e.type === "shoot") sound.play("shoot");
    else if (e.type === "bigshot") sound.play("bigshot");
    else if (e.type === "hurt") { sound.play("hurt"); hurtLog.push(`${e.why} at column ${Math.floor(e.x / TILE)}`); }
    else if (e.type === "reflect" || e.type === "parried") sound.play("block");
    else if (e.type === "bosswarn") sound.play("warn");
    else if (e.type === "dead") {
      lives--;
      if (lives <= 0) { sound.play("over"); return loop.end(score, "Game over", `You fell in the stage. Score ${score}.`); }
      respawnT = 1.2;
    }
  }
  art.react(world.events, world);
  // The Warden's door shuts behind you.
  if (!bossLocked && p.x > (DOOR.c + 2) * TILE) { bossLocked = true; for (const r of DOOR.rows) world.lv.set(DOOR.c, r, 1); sound.play("warn"); checkpoint = { x: p.x, y: p.y }; }
  return tick(dt);
}
function tick(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && loop.screen === "playing") { sound.play("over"); loop.end(score, "Time's up", `The Warden held. Score ${score}.`); }
}
// The rank: time left, damage taken and enemies cut down.
function finish() {
  won = true;
  const st = world.stats, total = world.enemies.length;
  const pts = Math.min(40, timeLeft / ROUND_S * 60) + Math.max(0, 40 - st.damage * 2) + st.kills / total * 20;
  rank = pts >= 85 ? "S" : pts >= 70 ? "A" : pts >= 50 ? "B" : "C";
  score += Math.round(timeLeft) * 10 + { S: 5000, A: 3000, B: 1500, C: 500 }[rank];
  sound.play("win");
  loop.end(score, `Rank ${rank}`, `The Warden falls. ${st.kills} of ${total} enemies, ${st.damage} damage taken, ${Math.round(timeLeft)} s left. Score ${score}.`);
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
  hud("time", `Time ${Math.ceil(timeLeft)}`);
  hud("best", `Best ${loop.best}`);
  $("life").style.width = `${(p.hp / p.maxHp) * 100}%`;
  const boss = world.enemies.find((e) => e.kind === "boss");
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
ready = true;

// Read-only debug output for the checks, the bot (tests/bots/action.js) and the Ghost Screenshots play test.
const r1 = (v) => +v.toFixed(1);
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get lives() { return lives; }, get timeLeft() { return +timeLeft.toFixed(2); }, get won() { return won; }, get rank() { return rank; }, get look() { return look; },
  get player() { const p = world.p; return { x: r1(p.x), y: r1(p.y), w: p.w, h: p.h, vx: r1(p.vx), vy: r1(p.vy), hp: p.hp, maxHp: p.maxHp, onGround: p.onGround, state: p.state, face: p.face, alive: p.alive, wall: p.wall, airDashes: p.airDashes, charge: r1(p.charge), attacking: p.attackT > 0 }; },
  get enemies() { return world.enemies.filter((e) => e.alive).map((e) => ({ kind: e.kind, x: r1(e.x), y: r1(e.y), hp: e.hp, state: e.state, awake: !!e.awake })); },
  get shots() { return world.shots.map((s) => ({ from: s.from, kind: s.kind, x: r1(s.x), y: r1(s.y), vx: r1(s.vx), vy: r1(s.vy) })); },
  get boss() { const b = world.enemies.find((e) => e.kind === "boss"); return b ? { hp: b.hp, maxHp: b.maxHp, alive: b.alive, awake: !!b.awake, state: b.state, x: r1(b.x), y: r1(b.y), vx: r1(b.vx), face: b.face } : null; },
  get items() { return world.items.filter((i) => !i.taken).map((i) => ({ ch: i.ch, x: i.x, y: i.y, on: !!i.on })); },
  get checkpoint() { return { ...checkpoint }; }, get bossLocked() { return bossLocked; }, get stats() { return { ...world.stats }; }, get hurtLog() { return hurtLog.slice(-30); }, get moves() { return { ...moves }; },
  get map() { return LEVEL; }, get tile() { return TILE; }, get door() { return DOOR; },
  get frames() { return host.frames; }, get steps() { return host.steps; }, get ready() { return ready && host.ready; }, get particles() { return art.particles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
