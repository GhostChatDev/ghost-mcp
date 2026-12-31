// Gloam Keep: an explore-the-castle starter. Flip-screen rooms, a whip, an axe thrown in an arc that costs hearts,
// candles to whip for hearts, a twin-wing relic that gives a double jump, a key for the locked door, shrines that
// heal and keep your place, a map of the rooms you have seen, and the Gargoyle on its throne. The moves and enemies
// come from src/action.js; this file is the castle, its rules, its sound and its HUD. Two looks: Pixel and Painted.
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, VIEW, createWorld, stepWorld, hurtPlayer, feetOf } from "./action.js";
import { createArt, LOOKS } from "./art.js";
import { createHost } from "./host.js";

// ---- the castle: 4 x 2 rooms of 30 x 17 tiles, one screen each (see src/action.js for #, =, D) ----
//   P start   S shrine (heals, and you come back here)   c candle (whip it: a heart)   a twin-wing relic (double jump)
//   k key (opens the door D)   g skeleton   s bone archer   b bat   K the Gargoyle
const LEVEL = [
  "########################################################################################################################",
  "#                            ##                            ##                            ###############################",
  "#                            ##                            ##                            ###############################",
  "#                            ##                            ##                            ###############################",
  "#                            ##                            ##                            ###############################",
  "#              b             ##                            ##                            ###############################",
  "#                            ##                            ##     b                      ###############################",
  "#                            ##                            ##                            ###############################",
  "#                            ##                            ##                       b    ###############################",
  "#                            ##     s                      ##          k                 ###############################",
  "#                            ##   =====                    ##        #####               ###############################",
  "#                            ##                            ##        #####               ###############################",
  "#                                         =====    ====              #####               ###############################",
  "#                                                                    #####               ###############################",
  "#     a     c     c   g                 c              g                        g        ###############################",
  "################################################      ##############################    ################################",
  "################################################      ##############################    ################################",
  "################################################======##############################    ################################",
  "#                            ##                            ##                            ##                            #",
  "#                            ##                            ##                            ##                            #",
  "#                            ##                  ====      ##                            ##                            #",
  "#                            ##                            ##                            ##                            #",
  "#                            ##                            ##                            ##                            #",
  "#              b             ##             ====           ##                            ##                            #",
  "#                            ##    b                       ##                            ##                            #",
  "#                      b     ##                            ##                            ##                            #",
  "#                            ##                  ====      ##             s              ##                            #",
  "#                            ##                            ##           ======           ##                            #",
  "#            ====            ##                            ##                            ##    =====          =====    #",
  "#                                           ====                                         D                             #",
  "#                                                                                        D                             #",
  "#  P   S   c       c  g               g                 c           g      g    c   S    D                    K        #",
  "########################################################################################################################",
  "########################################################################################################################",
];
const ROOM = [30, 17], ROOMS_X = 4, ROOMS_Y = 2;

// ---- tuning ----
const MOVES = {
  hp: 12, run: 110, jump: 345, iframes: 1.4, doubleJump: false, airControl: 0.85,
  melee: { reach: 40, height: 12, time: 0.36, active: [0.45, 0.72], combo: [2], window: 0, knock: 90, cut: true },   // the whip strikes bolts from the air
  thrown: { speed: 150, up: 300, damage: 3, cost: 1, kind: "thrown" },
};
const KINDS = { grunt: { hp: 4, speed: 30, score: 100 }, gunner: { hp: 3, rate: 2.4, shot: 120, score: 150 }, flyer: { hp: 1, score: 80 }, boss: { hp: 40, speed: 52, shot: 150, damage: 1, score: 5000 } };
const LIVES = 3, ROUND_S = ROUND ?? 480, HEARTS = 5, CANDLE = 20;

// ---- look (saved), sound, input ----
const SLUG = "gloam-keep", SETTINGS = `${SLUG}-settings-v1`;
const query = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(SETTINGS) || "{}") ?? {}; } catch { return {}; } })();
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[saved.look] ? saved.look : "pixel";
const THEME = {
  sky: ["#06070f", "#1b1840", "#4a2a5a"], sun: { x: 0.8, y: 0.22, r: 22, color: "#e8e6ff" },
  layers: [
    { kind: "mountains", color: "#1c1a3a", speed: 0.06, base: 0.62, height: 0.3 },
    { kind: "castle", color: "#15132c", speed: 0.18, base: 0.8, height: 0.45 },
    { kind: "forest", color: "#0d0c1c", speed: 0.35, base: 0.95, height: 0.2 },
  ],
  haze: "#5a3a7a", motes: "#c8c0ff", light: "#c8d0ff",
  tile: { top: "#6a6f86", body: "#34364c", dark: "#1e1f30", line: "#08080f", platform: "#7a5a3e", spike: "#d8dde6", accent: "#ffb040" },
  hero: { body: "#6a2a2a", trim: "#d8b46a", skin: "#e8c0a0", hair: "#3a2416", scarf: "#8a1a24", blade: "#ffe6a0", line: "#08060c" },
  figures: {
    hero: { h: 28, bulk: 5.5, head: 4.4, cape: true, weapon: "whip" },
    grunt: { h: 27, bulk: 4, head: 4.4, weapon: "sword", eyes: "#ff5a3a", colors: { body: "#cfcab8", trim: "#9a9480", skin: "#e8e4d4", hair: "#e8e4d4" } },
    gunner: { h: 26, bulk: 4, head: 4.2, weapon: "gun", eyes: "#ff5a3a", colors: { body: "#bfb8a4", trim: "#7a5a3e", skin: "#e8e4d4", hair: "#e8e4d4" } },
    flyer: { wings: true, colors: { body: "#3a2a4a", trim: "#7a4a9a" } },
    boss: { h: 44, bulk: 9, head: 6, cape: true, weapon: "glaive", eyes: "#ffd040", colors: { body: "#4a4e5e", trim: "#2a2c3a", skin: "#6a7080", hair: "#2a2c3a", blade: "#ffb040" } },
  },
};
let art = createArt(look, THEME);
const keep = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original 4-bar loop for the halls (D minor, waltz-like: Dm Gm A Dm), one token per sixteenth.
const SONG = { bpm: 120, tracks: [
  { instrument: [.55, 0, 0, .01, .1, .2, 2, 1], notes: "D2 . . . A2 . . . D3 . . . A2 . . . G1 . . . D2 . . . G2 . . . D2 . . . A1 . . . E2 . . . A2 . . . C#3 . . . D2 . . . A2 . . . D3 . . . . . . ." },
  { instrument: [.15, 0, 0, .02, .12, .18, 0, .7], notes: "F5 . E5 . D5 . . . A4 . . . D5 . F5 . G5 . F5 . E5 . . . Bb4 . . . D5 . G5 . A5 . G5 . E5 . . . C#5 . . . E5 . A5 . F5 . E5 . D5 . . . A4 . . . D5 . . ." },
  { instrument: [.05, 0, 0, .3, .5, .8, 0, .5], notes: "D4 . . . . . . . . . . . . . . . Bb3 . . . . . . . . . . . . . . . C#4 . . . . . . . . . . . . . . . A3 . . . . . . . . . . . . . . ." },
] };
const sound = createSound({ saveKey: `${SLUG}-sound-v1`, music: SONG, effects: {
  start: [, , 220, .05, .2, .4, 1, 1.2, , , 330, .1, .1],
  jump: [.4, , 240, .01, .03, .09, 1, 1.4, 10],
  jump2: [.4, , 420, .01, .03, .1, 1, 1.6, 14],
  swing: [.5, , 900, .005, .02, .1, 3, 2.4, -50, , , , , .4],
  throw: [.4, , 380, .01, .02, .08, 1, 1.5, -14],
  hit: [.7, , 220, .01, .02, .1, 2, 1.6, -12, , , , , .6],
  kill: [.9, , 140, .01, .06, .3, 4, 1.8, -6, , , , , .8, , .2],
  candle: [.5, , 1200, , .02, .15, 3, 2, , , -600, .02],
  heart: [, , 880, , .04, .16, 1, 1.8, , , 440, .04],
  hurt: [1.2, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  relic: [, , 392, .05, .3, .6, 1, 1.4, , , 196, .15, .15],
  key: [, , 1046, .01, .1, .3, 1, 1.5, , , 523, .06],
  unlock: [.8, , 160, .02, .15, .3, 3, 1.2, -4, , , , , .3],
  slam: [.4, , 80, .01, .06, .3, 4, 2, , , , , , .5],
  shrine: [, , 523, .1, .4, .6, 0, 1.2, , , 784, .2, .2],
  warn: [.9, , 120, .05, .2, .4, 2, 1.2, , , , , , .5],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();

// ---- the run ----
let world, score = 0, lives = LIVES, timeLeft = ROUND_S, won = false, respawnT = 0, shrine, visited, relic = false, keyFound = false, hurtLog = [], moves = {};
const MOVE_EVENTS = ["jump", "jump2", "swing", "throw", "unlock", "room"];
const loop = createLoop({
  saveKey: `${SLUG}-save-v1`,
  onScreen: (s) => { sound.scene(s); document.body.classList.toggle("playing", s === "playing"); },
  onStart() {
    input.reset();
    world = newWorld();
    score = 0; lives = LIVES; timeLeft = ROUND_S; won = false; respawnT = 0; relic = false; keyFound = false; hurtLog = []; moves = {};
    sound.play("start");
  },
});
function newWorld() {
  const w = createWorld({ rows: LEVEL, moves: MOVES, kinds: KINDS, seed: 5, camera: { room: ROOM } });
  w.p.ammo2 = HEARTS;
  for (const it of w.items) if (it.ch === "c") it.breakable = true;
  for (const e of w.enemies) if (e.kind === "boss") e.drop = true;     // too heavy for the ledges: they are yours
  shrine = feetOf(w.lv.find("P")[0]);
  visited = new Set([roomOf(w.p)]);
  return w;
}
const roomOf = (b) => `${Math.floor(b.x / (ROOM[0] * TILE))},${Math.floor((b.y - (b.h ?? 0) / 2) / (ROOM[1] * TILE))}`;
world = newWorld();

function controls() {
  const h = host.touch, any = (...k) => input.any(...k);
  const dir = h.dir || (any("ArrowRight", "KeyD") ? 1 : 0) - (any("ArrowLeft", "KeyA") ? 1 : 0);
  const jumpKey = input.take("Space", "KeyZ") || (h.jump && !controls.touchJump);
  controls.touchJump = h.jump;
  const up = any("ArrowUp", "KeyW"), attack = input.take("KeyJ", "KeyX");
  return {
    dir, up, down: any("ArrowDown", "KeyS"), jump: jumpKey, jumpHeld: any("Space", "KeyZ") || h.jump,
    attack: attack && !up, special: input.take("KeyK", "KeyC") || (attack && up),   // Up + whip throws the axe, as K does
  };
}

function step(dt) {
  const p = world.p;
  if (respawnT > 0) {                                     // back at the last shrine you touched
    respawnT -= dt;
    stepWorld(world, { dir: 0 }, dt);
    if (respawnT <= 0) {
      Object.assign(p, { x: shrine.x, y: shrine.y, vx: 0, vy: 0, hp: p.maxHp, alive: true, inv: 1.5, hurtT: 0, attackT: 0 });
      world.shots.length = 0;
    }
    return tick(dt);
  }
  stepWorld(world, controls(), dt);
  seal();
  for (const e of world.events) {
    if (MOVE_EVENTS.includes(e.type)) moves[e.type] = (moves[e.type] ?? 0) + 1;
    if (e.type === "item") {
      const it = e.item;
      if (it.ch === "S") { if (p.hp < p.maxHp || shrine.x !== it.x) { p.hp = p.maxHp; shrine = { x: it.x, y: it.y + TILE / 2 }; sound.play("shrine"); art.react([{ type: "burst", x: it.x, y: it.y - 4, n: 12, color: "#8af0ff" }]); } }
      else if (it.ch === "a") { it.taken = true; relic = true; p.m.doubleJump = true; score += 1000; sound.play("relic"); art.react([{ type: "burst", x: it.x, y: it.y, n: 20, color: "#9af7ff" }]); }
      else if (it.ch === "k") { it.taken = true; keyFound = true; world.keys++; score += 500; sound.play("key"); art.react([{ type: "burst", x: it.x, y: it.y, n: 12 }]); }
    } else if (e.type === "break") { e.item.taken = true; p.ammo2 += 1; score += CANDLE; sound.play("candle"); art.react([{ type: "burst", x: e.item.x, y: e.item.y - 4, n: 8, color: "#ffb040" }]); }
    else if (e.type === "kill") {
      score += e.score ?? 100; sound.play("kill");
      if (e.kind === "boss") return finish();
    } else if (e.type === "room") visited.add(`${e.cx},${e.cy}`);
    else if (e.type === "hit" || e.type === "cut") sound.play("hit");
    else if (e.type === "swing") sound.play("swing");
    else if (e.type === "jump" || e.type === "jump2") sound.play(e.type);
    else if (e.type === "throw") sound.play("throw");
    else if (e.type === "unlock") sound.play("unlock");
    else if (e.type === "hurt") { sound.play("hurt"); hurtLog.push(`${e.why} in room ${roomOf(p)}`); }
    else if (e.type === "bosswarn") sound.play("warn");
    else if (e.type === "dead") {
      lives--;
      if (lives <= 0) { sound.play("over"); return loop.end(score, "Game over", `The keep claimed you. ${visited.size} of 7 rooms seen. Score ${score}.`); }
      respawnT = 1.2;
      seal(false);                                        // the throne room lets you back in, and the Gargoyle
      const b = world.enemies.find((k) => k.kind === "boss");   // goes back to its perch (it keeps its wounds)
      if (b?.alive) Object.assign(b, { x: b.x0, y: BOSS_Y, vx: 0, vy: 0, state: "idle", awake: false, cd: 1, fired: false });
    }
  }
  art.react(world.events, world);
  return tick(dt);
}
// The throne room: once the key has opened its door and you step inside, the door slams shut behind you until the
// Gargoyle falls (or you do), so the fight stays in the room and its waves do not roll out through the doorway.
const BOSS_Y = (LEVEL.findIndex((row) => row.includes("K")) + 1) * TILE;
const DOOR = LEVEL.flatMap((row, r) => [...row].map((ch, c) => (ch === "D" ? [c, r] : null)).filter(Boolean));
function seal(shut) {
  const b = world.enemies.find((e) => e.kind === "boss"), p = world.p, lv = world.lv;
  const doorX = (DOOR[0][0] + 1) * TILE, closed = lv.get(...DOOR[0]) === 6;
  if (shut === undefined) { if (closed || !keyFound || !(b?.alive && b.awake && p.alive && p.x - p.w / 2 > doorX)) return; shut = true; }
  else if (!closed || !keyFound || shut) return;
  for (const [c, r] of DOOR) lv.set(c, r, shut ? 6 : 0);
  world.shake = Math.max(world.shake ?? 0, shut ? 0.6 : 0);
  if (shut) { sound.play("slam"); }
}
function tick(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && loop.screen === "playing") { sound.play("over"); loop.end(score, "Dawn came", `The Gargoyle still holds the throne. Score ${score}.`); }
}
function finish() {
  won = true;
  const bonus = Math.round(timeLeft) * 10 + lives * 1000 + visited.size * 200;
  score += bonus;
  sound.play("win");
  loop.end(score, "The keep is free", `The Gargoyle falls. ${visited.size} of 7 rooms seen, ${world.stats.kills} foes, bonus ${bonus}. Score ${score}.`);
}

// ---- the HUD (the page): life, hearts, the map; the picture (src/art.js) ----
const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
const cells = [...document.querySelectorAll("#map i")];
function draw(dt) {
  if (loop.screen === "title") { const k = Math.floor(performance.now() / 4000) % 3, rooms = ["0,1", "1,1", "0,0"][k].split(",").map(Number); world.camera.x = rooms[0] * ROOM[0] * TILE; world.camera.y = rooms[1] * ROOM[1] * TILE; }
  art.draw(world, { dt: loop.screen === "playing" ? dt : 0 });
  const p = world.p, here = roomOf(p);
  hud("score", `Score ${score}`);
  hud("lives", `Lives ${lives}`);
  hud("hearts", `Hearts ${p.ammo2}`);
  hud("time", `Time ${Math.ceil(timeLeft)}`);
  hud("best", `Best ${loop.best}`);
  $("life").style.width = `${(p.hp / p.maxHp) * 100}%`;
  cells.forEach((el) => { const id = el.dataset.room; if (id !== "none") el.className = id === here ? "here" : visited.has(id) ? "seen" : ""; });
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

// Read-only debug output for the checks, the bot (tests/bots/metroidvania.js) and the Ghost Screenshots play test.
const r1 = (v) => +v.toFixed(1);
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get lives() { return lives; }, get timeLeft() { return +timeLeft.toFixed(2); }, get won() { return won; }, get look() { return look; },
  get player() { const p = world.p; return { x: r1(p.x), y: r1(p.y), w: p.w, h: p.h, vx: r1(p.vx), vy: r1(p.vy), hp: p.hp, maxHp: p.maxHp, onGround: p.onGround, state: p.state, face: p.face, alive: p.alive, jumps: p.jumps, attacking: p.attackT > 0 }; },
  get room() { return roomOf(world.p); }, get visited() { return [...visited]; }, get relic() { return relic; }, get keys() { return world.keys; }, get keyFound() { return keyFound; },
  get hearts() { return world.p.ammo2; }, get shrine() { return { ...shrine }; }, get roomSize() { return ROOM; },
  get enemies() { return world.enemies.filter((e) => e.alive).map((e) => ({ kind: e.kind, x: r1(e.x), y: r1(e.y), w: e.w, h: e.h, hp: e.hp, state: e.state, awake: !!e.awake })); },
  get shots() { return world.shots.map((s) => ({ from: s.from, kind: s.kind, x: r1(s.x), y: r1(s.y), vx: r1(s.vx), vy: r1(s.vy) })); },
  get boss() { const b = world.enemies.find((e) => e.kind === "boss"); return b ? { kind: b.kind, hp: b.hp, maxHp: b.maxHp, alive: b.alive, awake: !!b.awake, state: b.state, x: r1(b.x), y: r1(b.y), vx: r1(b.vx), face: b.face } : null; },
  get items() { return world.items.filter((i) => !i.taken).map((i) => ({ ch: i.ch, x: i.x, y: i.y })); },
  get tiles() { const lv = world.lv; return Array.from({ length: lv.H }, (_, r) => Array.from({ length: lv.W }, (_, c) => lv.get(c, r)).join("")); },
  get stats() { return { ...world.stats }; }, get hurtLog() { return hurtLog.slice(-30); }, get moves() { return { ...moves }; },
  get map() { return LEVEL; }, get tile() { return TILE; },
  get door() { return world.lv.get(...DOOR[0]) !== 6 ? "open" : keyFound && world.keys === 0 ? "sealed" : "locked"; },
  get frames() { return host.frames; }, get steps() { return host.steps; }, get ready() { return host.ready; }, get particles() { return art.particles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
