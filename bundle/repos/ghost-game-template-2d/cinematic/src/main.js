// Lantern Halls: a careful-movement and sword-duel starter. Flip-screen rooms of old stone halls; you walk, climb
// ledges, step carefully past spikes and edges (a long fall hurts, a longer one kills), cross crumbling floors, beat a
// plate's gate before it shuts, and cross swords with masked wardens: parry a strike and answer while they reel. Their
// captain carries the key to the way out. Lanterns you light bring you back if you fall. The moves and enemies come
// from src/action.js; this file is the halls, their rules, their sound and the HUD. Two looks: Pixel and Painted.
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, VIEW, SOLID, createWorld, stepWorld, feetOf } from "./action.js";
import { createArt, LOOKS } from "./art.js";
import { createHost } from "./host.js";

// ---- the halls: 3 x 2 rooms of 30 x 17 tiles, one screen each (see src/action.js for # = ^ L | D) ----
//   P start   l lantern (light it: you come back here)   h flask (heals)   p plate (opens the gates | for a while)
//   G warden   Q the captain (carries the key to the door D)   E the way out
// Top row, left to right: the gatehouse, the plate hall, the lantern stair. Down the stair's shaft, then right to
// left along the bottom: the cellar, the gate gallery, the captain's hall.
const LEVEL = [
  "##########################################################################################",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#                            ##                        #   ##                            #",
  "#              ^^^  l        ##                        #   ##                            #",
  "#            ##########      ##                        |   ##                            #",
  "#            ##########                                |                                 #",
  "#            ##########   G               p       ###### h      l    G                   #",
  "#  P     #########################LLLLLL######   #########################               #",
  "################################## ^^^^ ######^^^#########################               #",
  "##########################################################################               #",
  "##############################################################################           #",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #              ##             ########       #",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #              ##             ####    ####   #",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #              ##             ####        ####",
  "#     #                      ##             #              ##             ####           #",
  "#     #                      ##             #     ##       ##             ####  ######   #",
  "#     D                                     |     ##                                     #",
  "#  E  D        Q          l      h    G     |     ##    p       G  ^^^^        l      h  #",
  "##########################################################################################",
  "##########################################################################################",
  "##########################################################################################",
];
const ROOM = [30, 17];

// ---- tuning ----
// A held jump climbs under 3 tiles; a wall up to 4 tiles is climbed by its ledge. Falls: 4 tiles hurt, 8 kill.
const MOVES = {
  hp: 4, iframes: 1, run: 92, accel: 900, airAccel: 700, airControl: 0.6, jump: 310, maxFall: 460, coyote: 0.08,
  ledge: true, climbTime: 0.45, careful: 40, fallHurt: 4, fallKill: 8, spikes: 2,
  melee: { reach: 26, height: 20, time: 0.32, active: [0.3, 0.7], combo: [1, 1, 2], window: 0.25, knock: 70 },
  parry: 0.3,
};
// Wardens always block a swing while they stand ready (block: 1): cut them as they recover from a strike, or parry.
const KINDS = {
  guard: { hp: 4, block: 1 },
  captain: { letter: "Q", w: 13, h: 29, hp: 8, speed: 40, touch: 0, sight: 160, windup: 0.42, slash: 2, duel: true, block: 1, score: 1500 },
};
const CAREFUL = 0.33, LIVES = 3, ROUND_S = ROUND ?? 600, GATE_S = 5, LANTERN = 200, FLASK = 50;

// ---- look (saved), sound, input ----
const SLUG = "lantern-halls", SETTINGS = `${SLUG}-settings-v1`;
const query = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(SETTINGS) || "{}") ?? {}; } catch { return {}; } })();
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[saved.look] ? saved.look : "pixel";
const THEME = {
  sky: ["#07060c", "#191326", "#3a2622"], sun: { x: 0.18, y: 0.2, r: 10, color: "#ffcf8a" },
  layers: [
    { kind: "castle", color: "#1d1622", speed: 0.08, base: 0.7, height: 0.5 },
    { kind: "cave", color: "#120e14", speed: 0.25, base: 0.98, height: 0.35 },
  ],
  haze: "#6a3a2a", motes: "#ffd9a0", light: "#ffd9a0",
  tile: { top: "#8a7f6a", body: "#3e362e", dark: "#241e1a", line: "#0c0a08", platform: "#7a5a3e", spike: "#d8d0c0", accent: "#ffb84a" },
  hero: { body: "#36485a", trim: "#d8b46a", skin: "#e0b890", hair: "#2a1c14", scarf: "#c8642a", blade: "#e8f0ff", line: "#0a0806" },
  figures: {
    hero: { h: 28, bulk: 5, head: 4.3, scarf: true, weapon: "sword" },
    guard: { h: 28, bulk: 5.5, head: 4.3, helmet: true, weapon: "sword", eyes: "#ffd070", colors: { body: "#4a3a5a", trim: "#a0a8b8", skin: "#8a8078", hair: "#2a2030", blade: "#d8dde6" } },
    captain: { h: 31, bulk: 6.5, head: 4.7, helmet: true, cape: true, weapon: "sword", eyes: "#ff7a4a", colors: { body: "#5a2a2a", trim: "#d8b46a", skin: "#8a8078", hair: "#3a1a1a", blade: "#ffd8a0" } },
  },
};
let art = createArt(look, THEME);
const keep = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original, slow 4-bar loop for the halls (A minor: Am Em F C / Dm Am E), one token per sixteenth.
const SONG = { bpm: 92, tracks: [
  { instrument: [.5, 0, 0, .01, .12, .3, 2, 1], notes: "A1 . . . . . . . E2 . . . . . . . F1 . . . . . . . C2 . . . . . . . D2 . . . . . . . A1 . . . . . . . E1 . . . . . . . E2 . . . . . . ." },
  { instrument: [.14, 0, 0, .01, .1, .25, 0, .8], notes: "A4 . C5 . E5 . . . D5 . C5 . B4 . . . A4 . . . F4 . A4 . C5 . . . . . . . D5 . . . F5 . E5 . D5 . . . A4 . . . B4 . G#4 . E4 . . . . . . . . . . ." },
  { instrument: [.05, 0, 0, .3, .5, .8, 0, .5], notes: "A3 . . . . . . . . . . . . . . . F3 . . . . . . . . . . . . . . . D3 . . . . . . . . . . . . . . . E3 . . . . . . . . . . . . . . ." },
] };
const sound = createSound({ saveKey: `${SLUG}-sound-v1`, music: SONG, effects: {
  start: [, , 196, .05, .2, .4, 1, 1.2, , , 294, .1, .1],
  jump: [.35, , 220, .01, .03, .08, 1, 1.4, 8],
  grab: [.4, , 160, .005, .02, .06, 4, 1.6],
  climb: [.3, , 300, .02, .05, .1, 1, 1.2, 6],
  swing: [.45, , 820, .005, .02, .09, 3, 2.2, -45, , , , , .4],
  clang: [.6, , 1400, .002, .02, .12, 3, 2.6, , , -300, .01, , .3],
  parry: [.7, , 1760, .002, .04, .18, 1, 2, , , 880, .03],
  hit: [.7, , 200, .01, .02, .1, 2, 1.6, -12, , , , , .6],
  kill: [.9, , 130, .01, .06, .3, 4, 1.8, -6, , , , , .8, , .2],
  hurt: [1.2, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  thud: [.6, , 70, .01, .05, .2, 4, 2, , , , , , .5],
  rumble: [.4, , 60, .02, .2, .3, 4, 1.5, , , , , , 1],
  crumble: [.6, , 90, .01, .1, .35, 4, 2.2, -3, , , , , .9],
  plate: [.5, , 330, .01, .05, .12, 3, 1.4, , , -110, .05],
  gate: [.5, , 110, .02, .25, .35, 2, 1.3, , , , , , .6],
  lantern: [, , 523, .08, .3, .5, 0, 1.2, , , 784, .15, .15],
  flask: [, , 880, , .04, .16, 1, 1.8, , , 440, .04],
  key: [, , 1046, .01, .1, .3, 1, 1.5, , , 523, .06],
  unlock: [.8, , 160, .02, .15, .3, 3, 1.2, -4, , , , , .3],
  warn: [.7, , 140, .05, .15, .3, 2, 1.2, , , , , , .5],
  win: [, , 440, .02, .2, .5, 1, 1.5, , , 220, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();

// ---- the run ----
let world, score = 0, lives = LIVES, timeLeft = ROUND_S, won = false, respawnT = 0, lantern, visited, keyFound = false, hurtLog = [], moves = {}, safeSpikes = new Set();
const MOVE_EVENTS = ["jump", "grab", "climb", "swing", "parry", "parried", "block", "gate", "loose", "crumble", "unlock", "room"];
const loop = createLoop({
  saveKey: `${SLUG}-save-v1`,
  onScreen: (s) => { sound.scene(s); document.body.classList.toggle("playing", s === "playing"); },
  onStart() {
    input.reset();
    world = newWorld();
    score = 0; lives = LIVES; timeLeft = ROUND_S; won = false; respawnT = 0; keyFound = false; hurtLog = []; moves = {}; safeSpikes = new Set();
    sound.play("start");
  },
});
function newWorld() {
  const w = createWorld({ rows: LEVEL, moves: MOVES, kinds: KINDS, seed: 9, camera: { room: ROOM }, gateOpen: GATE_S });
  lantern = feetOf(w.lv.find("P")[0]);
  visited = new Set([roomOf(w.p)]);
  return w;
}
const roomOf = (b) => `${Math.floor(b.x / (ROOM[0] * TILE))},${Math.floor((b.y - (b.h ?? 0) / 2) / (ROOM[1] * TILE))}`;
world = newWorld();

// Is there floor just ahead of the front foot? A careful step stops at an edge instead of walking off it.
function floorAhead(p, s) {
  const c = Math.floor((p.x + s * (p.w / 2 + 1)) / TILE), r = Math.floor((p.y + 1) / TILE), t = world.lv.get(c, r);
  return SOLID(t) || t === 2;
}
function controls() {
  const h = host.touch, any = (...k) => input.any(...k), p = world.p;
  let dir = h.dir || (any("ArrowRight", "KeyD") ? 1 : 0) - (any("ArrowLeft", "KeyA") ? 1 : 0);
  const careful = any("ShiftLeft", "ShiftRight");
  if (careful && dir) { if (p.onGround && !floorAhead(p, Math.sign(dir))) dir = 0; else dir *= CAREFUL; }
  const jumpKey = input.take("Space", "KeyZ") || (h.jump && !controls.touchJump);
  controls.touchJump = h.jump;
  return {
    dir, careful, up: any("ArrowUp", "KeyW"), down: any("ArrowDown", "KeyS"), jump: jumpKey, jumpHeld: any("Space", "KeyZ") || h.jump,
    attack: input.take("KeyJ", "KeyX"), parry: input.take("KeyK", "KeyC", "ArrowUp", "KeyW"),
  };
}

function step(dt) {
  const p = world.p;
  if (respawnT > 0) {                                     // back at the last lantern you lit
    respawnT -= dt;
    stepWorld(world, { dir: 0 }, dt);
    if (respawnT <= 0) {
      Object.assign(p, { x: lantern.x, y: lantern.y, vx: 0, vy: 0, hp: p.maxHp, alive: true, inv: 1.5, hurtT: 0, attackT: 0, ledge: null, climbT: 0, fallFrom: lantern.y });
      for (const e of world.enemies) if (e.alive) Object.assign(e, { x: e.home.x, y: e.home.y, vx: 0, vy: 0, state: "idle", t: 0, cd: 1 });   // the wardens go back to their posts
      world.shots.length = 0;
    }
    return tick(dt);
  }
  const ctl = controls();
  stepWorld(world, ctl, dt);
  // Spikes crossed with a careful step (counted once per spike tile, for the checks).
  if (ctl.careful && p.onGround && p.alive) { const c = Math.floor(p.x / TILE), r = Math.floor((p.y - 1) / TILE); if (world.lv.get(c, r) === 3) safeSpikes.add(`${c},${r}`); }
  for (const e of world.events) {
    if (MOVE_EVENTS.includes(e.type)) moves[e.type] = (moves[e.type] ?? 0) + 1;
    if (e.type === "item") {
      const it = e.item;
      if (it.ch === "l") { if (!it.on) { it.on = true; lantern = { x: it.x, y: it.y + TILE / 2 }; p.hp = p.maxHp; score += LANTERN; sound.play("lantern"); art.react([{ type: "burst", x: it.x + 5, y: it.y - 9, n: 14 }]); } }
      else if (it.ch === "h") { if (p.hp < p.maxHp) { it.taken = true; p.hp = Math.min(p.maxHp, p.hp + 2); score += FLASK; sound.play("flask"); art.react([{ type: "burst", x: it.x, y: it.y, n: 10, color: "#ff7a8a" }]); } }
      else if (it.ch === "E" && world.keys === 0 && keyFound) return finish();
    } else if (e.type === "kill") {
      score += e.score ?? 100; sound.play("kill");
      if (e.kind === "captain") { keyFound = true; world.keys++; sound.play("key"); art.react([{ type: "burst", x: e.x, y: e.y, n: 16 }]); }
    } else if (e.type === "room") visited.add(`${e.cx},${e.cy}`);
    else if (e.type === "hit") sound.play("hit");
    else if (e.type === "swing") sound.play("swing");
    else if (e.type === "block") sound.play("clang");
    else if (e.type === "parried") { sound.play("parry"); world.shake = Math.max(world.shake, 0.3); }
    else if (e.type === "enemyswing") sound.play("swing");
    else if (e.type === "jump" || e.type === "grab" || e.type === "climb") sound.play(e.type);
    else if (e.type === "land" && (e.hard || e.tiles >= MOVES.fallHurt)) sound.play("thud");
    else if (e.type === "loose") sound.play("rumble");
    else if (e.type === "crumble") sound.play("crumble");
    else if (e.type === "gate") sound.play(e.open ? "plate" : "gate");
    else if (e.type === "unlock") sound.play("unlock");
    else if (e.type === "hurt") { sound.play("hurt"); hurtLog.push(`${e.why} in room ${roomOf(p)}`); }
    else if (e.type === "dead") {
      lives--;
      if (lives <= 0) { sound.play("over"); return loop.end(score, "Game over", `The halls keep you. ${visited.size} of 6 rooms seen, ${lit()} of ${LANTERNS} lanterns lit. Score ${score}.`); }
      respawnT = 1.2;
    }
  }
  art.react(world.events, world);
  return tick(dt);
}
const LANTERNS = LEVEL.join("").split("l").length - 1;
const lit = () => world.items.filter((i) => i.ch === "l" && i.on).length;
const DOOR = LEVEL.flatMap((row, r) => [...row].map((ch, c) => (ch === "D" ? [c, r] : null)).filter(Boolean));
function tick(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && loop.screen === "playing") { sound.play("over"); loop.end(score, "The lamps burned out", `The way out stays shut. Score ${score}.`); }
}
function finish() {
  won = true;
  const bonus = Math.round(timeLeft) * 10 + lives * 1000 + lit() * 300;
  score += bonus;
  sound.play("win");
  loop.end(score, "Out of the halls", `Daylight at last. ${lit()} of ${LANTERNS} lanterns lit, ${world.stats.kills} wardens beaten, bonus ${bonus}. Score ${score}.`);
}

// ---- the HUD (the page): life, lanterns, the map; the picture (src/art.js) ----
const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
const cells = [...document.querySelectorAll("#map i")];
function draw(dt) {
  if (loop.screen === "title") { const k = Math.floor(performance.now() / 4000) % 3, rooms = ["0,0", "1,0", "0,1"][k].split(",").map(Number); world.camera.x = rooms[0] * ROOM[0] * TILE; world.camera.y = rooms[1] * ROOM[1] * TILE; }
  art.draw(world, { dt: loop.screen === "playing" ? dt : 0 });
  const p = world.p, here = roomOf(p);
  hud("score", `Score ${score}`);
  hud("lives", `Lives ${lives}`);
  hud("lanterns", `Lanterns ${lit()}/${LANTERNS}`);
  hud("time", `Time ${Math.ceil(timeLeft)}`);
  hud("best", `Best ${loop.best}`);
  $("life").style.width = `${(p.hp / p.maxHp) * 100}%`;
  cells.forEach((el) => { const id = el.dataset.room; el.className = id === here ? "here" : visited.has(id) ? "seen" : ""; });
  const cap = world.enemies.find((e) => e.kind === "captain");
  $("boss").hidden = !(cap?.alive && roomOf(p) === roomOf(cap) && cap.state !== "idle");
  if (cap) $("boss-life").style.width = `${(Math.max(0, cap.hp) / cap.maxHp) * 100}%`;
}
const host = createHost({ getArt: () => art, step, draw, playing: () => loop.screen === "playing", playerX: () => (world.p.x - world.camera.x) / VIEW.w });

function showLook() { for (const b of document.querySelectorAll('button[data-action="look"]')) b.textContent = `Look: ${LOOKS[look]}`; }
document.addEventListener("click", (e) => {
  if (e.target.closest("button[data-action]")?.dataset.action !== "look") return;
  const k = Object.keys(LOOKS); look = k[(k.indexOf(look) + 1) % k.length]; keep(); art = createArt(look, THEME); showLook();
});
showLook();

// Read-only debug output for the checks, the bot (tests/bots/cinematic.js) and the Ghost Screenshots play test.
const r1 = (v) => +v.toFixed(1);
const foe = (e) => ({ kind: e.kind, x: r1(e.x), y: r1(e.y), w: e.w, h: e.h, hp: e.hp, maxHp: e.maxHp, state: e.state, t: +e.t.toFixed(2), cd: +e.cd.toFixed(2), face: e.face, home: { ...e.home } });
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get lives() { return lives; }, get timeLeft() { return +timeLeft.toFixed(2); }, get won() { return won; }, get look() { return look; },
  get player() {
    const p = world.p;
    return { x: r1(p.x), y: r1(p.y), w: p.w, h: p.h, vx: r1(p.vx), vy: r1(p.vy), hp: p.hp, maxHp: p.maxHp, onGround: p.onGround, state: p.state, face: p.face, alive: p.alive,
      ledge: !!p.ledge, climbing: p.climbT > 0, attacking: p.attackT > 0, combo: p.combo, parrying: p.parryT > 0, inv: +p.inv.toFixed(2), fallFrom: r1(p.fallFrom), respawning: respawnT > 0 };
  },
  get room() { return roomOf(world.p); }, get visited() { return [...visited]; }, get roomSize() { return ROOM; },
  get lanterns() { return lit(); }, get lanternCount() { return LANTERNS; }, get lantern() { return { ...lantern }; },
  get keyFound() { return keyFound; }, get keys() { return world.keys; },
  get door() { return world.lv.get(...DOOR[0]) !== 6 ? "open" : "locked"; }, get gateOpen() { return +world.gatesT.toFixed(2); },
  get enemies() { return world.enemies.filter((e) => e.alive).map(foe); },
  get captain() { const c = world.enemies.find((e) => e.kind === "captain"); return c ? { ...foe(c), alive: c.alive } : null; },
  get items() { return world.items.filter((i) => !i.taken).map((i) => ({ ch: i.ch, x: i.x, y: i.y, on: !!i.on })); },
  get tiles() { const lv = world.lv; return Array.from({ length: lv.H }, (_, r) => Array.from({ length: lv.W }, (_, c) => lv.get(c, r)).join("")); },
  get stats() { return { ...world.stats }; }, get hurtLog() { return hurtLog.slice(-30); }, get moves() { return { ...moves, safeSpikes: safeSpikes.size }; },
  get rules() { return { run: MOVES.run, careful: MOVES.careful, carefulSpeed: +(MOVES.run * CAREFUL).toFixed(1), fallHurt: MOVES.fallHurt, fallKill: MOVES.fallKill, parry: MOVES.parry, gateOpen: GATE_S }; },
  get map() { return LEVEL; }, get tile() { return TILE; },
  get frames() { return host.frames; }, get steps() { return host.steps; }, get ready() { return host.ready; }, get particles() { return art.particles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
