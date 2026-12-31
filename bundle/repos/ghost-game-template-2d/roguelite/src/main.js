// Hollow Descent: a run-based starter. Each run digs three floors from hand-made chunks in a seeded order (a new
// order every run; ?seed=N repeats one), with a sword combo, a roll that nothing can hurt, and throwing knives.
// Between floors you take one of three boons; you have one life; the Warden waits at the bottom. The moves and
// enemies come from src/action.js; this file is the chunks, the floors, the boons, the sound and the HUD.
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, VIEW, createWorld, stepWorld, hurtPlayer, mulberry32 } from "./action.js";
import { createArt, LOOKS } from "./art.js";
import { createHost } from "./host.js";

// ---- the chunks: 24 x 17 tiles (the boss room 30), joined left to right; every chunk is open on both sides from
// row 11 to 14 above a floor, so any order joins up (tests/genre.check.mjs proves each floor can be crossed) ----
//   P start   o gold   h a flask (heals)   E the way down   g ghoul   s bone archer   b bat   B brute   K the Warden
//   (see src/action.js for #, =, ^ and L)
const CHUNKS = {
  start: [
    "########################",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#                       ",
    "#  P            o       ",
    "########################",
    "########################",
  ],
  pit: [
    "########################",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "          b             ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "         ======         ",
    "           o            ",
    "                        ",
    "##########^^^^##########",
    "########################",
  ],
  steps: [
    "########################",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "              g         ",
    "         ######         ",
    "      ##########        ",
    "      ##########        ",
    "########################",
    "########################",
  ],
  archer: [
    "########################",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                 s      ",
    "              ########  ",
    "                        ",
    "          ===           ",
    "                        ",
    "   g                o   ",
    "########################",
    "########################",
  ],
  brute: [
    "########################",
    "########################",
    "########################",
    "######        ##########",
    "####              ######",
    "##                    ##",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "      o         B       ",
    "########################",
    "########################",
  ],
  bats: [
    "########################",
    "                        ",
    "   ##     ###     ##    ",
    "    #      #       #    ",
    "                        ",
    "        b               ",
    "                 b      ",
    "                        ",
    "    b                   ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "           o            ",
    "########################",
    "########################",
  ],
  cache: [
    "########################",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "            h           ",
    "          =====         ",
    "                        ",
    "                        ",
    "     ====       ====    ",
    "                        ",
    "                        ",
    "  g                  g  ",
    "########################",
    "########################",
  ],
  loose: [
    "########################",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "                        ",
    "           o            ",
    "                        ",
    "      ####LLL#####      ",
    "      ####^^^#####   s  ",
    "########################",
    "########################",
  ],
  exit: [
    "########################",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "                       #",
    "   g             E     #",
    "########################",
    "########################",
  ],
  boss: [
    "##############################",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "                             #",
    "       =====       =====     #",
    "                             #",
    "                             #",
    "                       K     #",
    "##############################",
    "##############################",
  ],
};
const MIDDLE = ["pit", "steps", "archer", "brute", "bats", "cache", "loose"];
const FLOORS = [3, 4, 4];                               // middle chunks per floor; the last floor ends at the Warden

// ---- tuning ----
const MOVES = {
  hp: 8, run: 130, jump: 350, iframes: 1, airControl: 0.9,
  roll: 250, rollTime: 0.34, rollCool: 0.35,
  melee: { reach: 30, height: 30, time: 0.26, active: [0.3, 0.75], combo: [1, 1, 2], window: 0.3, knock: 110 },
  thrown: { speed: 300, up: 40, damage: 2, cost: 1, kind: "knife" },
};
const KINDS = { grunt: { hp: 3, speed: 38, touch: 0, score: 100 }, gunner: { hp: 2, rate: 2, shot: 130, score: 150 }, flyer: { hp: 1, score: 80 },
  brute: { hp: 7, score: 400 }, boss: { hp: 34, speed: 56, shot: 150, damage: 1, score: 5000 } };
const ROUND_S = ROUND ?? 600, KNIVES = 4, GOLD = 25, FLASK = 3;
// Boons: one of three after each floor. A boon taken does not come up again unless it stacks.
const BOONS = [
  { id: "vigor", name: "Vigor", text: "+3 life, and heal 3", stacks: true, take: (p) => { p.maxHp += 3; p.hp = Math.min(p.maxHp, p.hp + 3); } },
  { id: "edge", name: "Keen edge", text: "Sword hits +1", stacks: true, take: (p) => { p.m.melee = { ...p.m.melee, combo: p.m.melee.combo.map((d) => d + 1) }; } },
  { id: "quiver", name: "Quiver", text: "+4 knives", stacks: true, take: (p) => { p.ammo2 += 4; } },
  { id: "fleet", name: "Fleet", text: "Faster run, quicker rolls", take: (p) => { p.m.run += 20; p.m.rollCool = 0.15; } },
  { id: "leech", name: "Leech", text: "Every third kill heals 1", take: () => { boons.leech = true; } },
  { id: "wings", name: "Wings", text: "Jump again in the air", take: (p) => { p.m.doubleJump = true; } },
];

// ---- look (saved), sound, input ----
const SLUG = "hollow-descent", SETTINGS = `${SLUG}-settings-v1`;
const query = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(SETTINGS) || "{}") ?? {}; } catch { return {}; } })();
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[saved.look] ? saved.look : "pixel";
const THEME = {
  sky: ["#05060a", "#0f1a1c", "#1d3a34"], sun: { x: 0.2, y: 0.2, r: 0, color: "#000000" },
  layers: [
    { kind: "mountains", color: "#0e1a1a", speed: 0.08, base: 0.55, height: 0.35 },
    { kind: "cave", color: "#0b1414", speed: 0.2, base: 0.85, height: 0.5 },
    { kind: "forest", color: "#070d0d", speed: 0.4, base: 0.98, height: 0.18 },
  ],
  haze: "#2a5a4a", motes: "#9affd8", light: "#bfffe8",
  tile: { top: "#4a6a5e", body: "#22332e", dark: "#121c1a", line: "#050807", platform: "#5a4a32", spike: "#cfe0da", accent: "#6affc8" },
  hero: { body: "#2a3a5a", trim: "#d8c890", skin: "#e0b898", hair: "#1a1410", scarf: "#c83a3a", blade: "#e8f4ff", line: "#050607" },
  figures: {
    hero: { h: 26, bulk: 5, head: 4.2, cape: true, weapon: "sword" },
    grunt: { h: 25, bulk: 4.4, head: 4.4, weapon: "blade", eyes: "#6affc8", colors: { body: "#3a4a44", trim: "#1e2a26", skin: "#8aa098", hair: "#1e2a26" } },
    gunner: { h: 26, bulk: 4, head: 4.2, weapon: "gun", eyes: "#6affc8", colors: { body: "#cfcab8", trim: "#7a5a3e", skin: "#e8e4d4", hair: "#e8e4d4" } },
    flyer: { wings: true, colors: { body: "#2a3a34", trim: "#4a8a74" } },
    brute: { h: 34, bulk: 9, head: 5, weapon: "club", eyes: "#ff7a3a", colors: { body: "#4a3a2a", trim: "#2a2016", skin: "#8a7a60", hair: "#2a2016" } },
    boss: { h: 42, bulk: 9, head: 6, cape: true, weapon: "glaive", eyes: "#6affc8", colors: { body: "#1e2a2a", trim: "#0e1414", skin: "#5a7a70", hair: "#0e1414", blade: "#6affc8" } },
  },
};
let art = createArt(look, THEME);
const keep = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original 4-bar loop for the deep (A minor, driving: Am F G Em), one token per sixteenth.
const SONG = { bpm: 132, tracks: [
  { instrument: [.6, 0, 0, .01, .08, .14, 2, 1], notes: "A1 . A2 . A1 . A2 . A1 . A2 . A1 . A2 . F1 . F2 . F1 . F2 . F1 . F2 . F1 . F2 . G1 . G2 . G1 . G2 . G1 . G2 . G1 . G2 . E1 . E2 . E1 . E2 . E1 . E2 . E1 . E2 ." },
  { instrument: [.14, 0, 0, .01, .06, .1, 0, .8], notes: "A4 C5 E5 . A4 C5 E5 . B4 . C5 . E5 . . . F4 A4 C5 . F4 A4 C5 . E5 . D5 . C5 . . . G4 B4 D5 . G4 B4 D5 . G5 . F5 . D5 . . . E4 G4 B4 . E4 G4 B4 . E5 . D5 . B4 . . ." },
  { instrument: [.05, 0, 0, 0, .01, .03, 4, 0], notes: "C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 . C6 . C6 C6 . . C6 ." },
] };
const sound = createSound({ saveKey: `${SLUG}-sound-v1`, music: SONG, effects: {
  start: [, , 196, .05, .2, .4, 1, 1.2, , , 294, .1, .1],
  jump: [.4, , 260, .01, .03, .09, 1, 1.4, 10],
  jump2: [.4, , 440, .01, .03, .1, 1, 1.6, 14],
  swing: [.45, , 1100, .005, .02, .08, 3, 2.6, -60, , , , , .3],
  roll: [.35, , 160, .01, .05, .12, 4, 1.2, , , , , , .6],
  knife: [.4, , 700, .005, .02, .06, 1, 2, -30],
  hit: [.7, , 240, .01, .02, .1, 2, 1.6, -12, , , , , .6],
  kill: [.9, , 150, .01, .06, .3, 4, 1.8, -6, , , , , .8, , .2],
  gold: [.5, , 1500, , .02, .12, 1, 2, , , 750, .03],
  heal: [, , 660, .02, .15, .3, 1, 1.4, , , 330, .08],
  hurt: [1.2, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  down: [, , 330, .05, .3, .5, 1, 1.2, , , -165, .1, .1],
  boon: [, , 523, .02, .2, .4, 1, 1.5, , , 784, .08, .1],
  slam: [.4, , 80, .01, .06, .3, 4, 2, , , , , , .5],
  warn: [.9, , 120, .05, .2, .4, 2, 1.2, , , , , , .5],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();

// ---- the run: a seed, three floors, boons ----
// A new run digs a new order (the next seed); ?seed=N always digs the same one, for tests and for sharing a run.
const RUNS = `${SLUG}-runs-v1`;
const FIXED = Number.isInteger(+query.get("seed")) && query.get("seed") !== null ? +query.get("seed") : null;
let seed = FIXED ?? 1, floor = 1, world, plan, score = 0, lives = 1, timeLeft = ROUND_S, won = false, picking = null, boons = {}, taken = [], kills = 0, gold = 0, hurtLog = [], moves = {}, carried = null;
const MOVE_EVENTS = ["jump", "jump2", "swing", "throw", "roll", "boon", "down"];
function nextSeed() {
  if (FIXED !== null) return FIXED;
  let n = 0; try { n = (+localStorage.getItem(RUNS) || 0) + 1; localStorage.setItem(RUNS, String(n)); } catch { n = 1 + Math.floor(Math.random() * 999); }
  return n;
}
// The chunks of one floor, in the run's order: the start, a few of the middle chunks (no repeats), then the way down
// (or the Warden's hall on the last floor).
function floorPlan(s, f) {
  const rnd = mulberry32(s * 7919 + f * 104729);
  const pool = [...MIDDLE], out = ["start"];
  for (let i = 0; i < FLOORS[f - 1]; i++) out.push(pool.splice(Math.floor(rnd() * pool.length), 1)[0]);
  out.push(f === FLOORS.length ? "boss" : "exit");
  return out;
}
function floorRows(names) {
  const rows = Array.from({ length: 17 }, () => "");
  for (const n of names) CHUNKS[n].forEach((r, i) => { rows[i] += r; });
  return rows;
}
function buildFloor() {
  plan = floorPlan(seed, floor);
  const rows = floorRows(plan);
  const w = createWorld({ rows, moves: MOVES, kinds: KINDS, seed: seed * 31 + floor });
  if (carried) Object.assign(w.p, carried, { x: w.p.x, y: w.p.y, vx: 0, vy: 0 });   // the hero keeps life, boons, knives
  else w.p.ammo2 = KNIVES;
  for (const e of w.enemies) {
    if (e.kind === "boss") e.drop = true;
    else if (floor > 1) { e.hp += floor - 1; e.maxHp = e.hp; }                     // deeper floors hit back harder
  }
  w.gateCol = rows[0].length - CHUNKS.boss[0].length + 1;                          // where the Warden's hall begins
  world = w;
}
const loop = createLoop({
  saveKey: `${SLUG}-save-v1`,
  onScreen: (s) => { sound.scene(s); document.body.classList.toggle("playing", s === "playing"); if (s !== "playing") showPick(null); },
  onStart() {
    input.reset();
    seed = nextSeed(); floor = 1; carried = null; boons = {}; taken = []; kills = 0; gold = 0;
    score = 0; lives = 1; timeLeft = ROUND_S; won = false; picking = null; hurtLog = []; moves = {};
    buildFloor(); showPick(null);
    sound.play("start");
  },
});
buildFloor();

function controls() {
  const h = host.touch, any = (...k) => input.any(...k);
  const dir = h.dir || (any("ArrowRight", "KeyD") ? 1 : 0) - (any("ArrowLeft", "KeyA") ? 1 : 0);
  const jumpKey = input.take("Space", "KeyZ") || (h.jump && !controls.touchJump);
  controls.touchJump = h.jump;
  return {
    dir, up: any("ArrowUp", "KeyW"), down: any("ArrowDown", "KeyS"), jump: jumpKey, jumpHeld: any("Space", "KeyZ") || h.jump,
    attack: input.take("KeyJ", "KeyX"), dash: input.take("KeyK", "KeyC", "ShiftLeft", "ShiftRight"), special: input.take("KeyL", "KeyV"),
  };
}

// ---- boons: three to choose from (keys 1, 2, 3 or a tap); the rules wait while you choose ----
function offer() {
  const rnd = mulberry32(seed * 131 + floor * 17);
  const pool = BOONS.filter((b) => b.stacks || !taken.includes(b.id));
  const out = [];
  while (out.length < 3 && pool.length) out.push(pool.splice(Math.floor(rnd() * pool.length), 1)[0]);
  return out;
}
function choose(i) {
  const b = picking?.[i];
  if (!b) return;
  b.take(world.p); taken.push(b.id);
  moves.boon = (moves.boon ?? 0) + 1;
  sound.play("boon");
  carried = snapshot(world.p);
  floor++; picking = null; showPick(null);
  buildFloor();
}
const snapshot = (p) => ({ hp: p.hp, maxHp: p.maxHp, ammo2: p.ammo2, m: { ...p.m, melee: { ...p.m.melee }, thrown: { ...p.m.thrown } } });

function step(dt) {
  if (picking) {
    for (let i = 0; i < 3; i++) if (input.take(`Digit${i + 1}`, `Numpad${i + 1}`)) { choose(i); break; }
    return;
  }
  const p = world.p;
  stepWorld(world, controls(), dt);
  if (p.alive && p.y - p.h > world.lv.H * TILE) hurtPlayer(world, 99, "pit");    // never meant to happen: no floor is open below
  seal();
  for (const e of world.events) {
    if (MOVE_EVENTS.includes(e.type)) moves[e.type] = (moves[e.type] ?? 0) + 1;
    if (e.type === "item") {
      const it = e.item;
      if (it.ch === "o") { it.taken = true; gold++; score += GOLD; sound.play("gold"); art.react([{ type: "burst", x: it.x, y: it.y, n: 8 }]); }
      else if (it.ch === "h") { if (p.hp < p.maxHp) { it.taken = true; p.hp = Math.min(p.maxHp, p.hp + FLASK); sound.play("heal"); art.react([{ type: "burst", x: it.x, y: it.y, n: 10, color: "#ff5a6a" }]); } }
      else if (it.ch === "E" && p.onGround) {
        it.taken = true; score += 500; moves.down = (moves.down ?? 0) + 1; sound.play("down");
        picking = offer(); showPick(picking);
        return tick(dt);
      }
    } else if (e.type === "kill") {
      kills++; score += e.score ?? 100; sound.play("kill");
      if (boons.leech && kills % 3 === 0) p.hp = Math.min(p.maxHp, p.hp + 1);
      if (e.kind === "boss") return finish();
    }
    else if (e.type === "hit") sound.play("hit");
    else if (e.type === "swing") sound.play("swing");
    else if (e.type === "roll") sound.play("roll");
    else if (e.type === "jump" || e.type === "jump2") sound.play(e.type);
    else if (e.type === "throw") sound.play("knife");
    else if (e.type === "hurt") { sound.play("hurt"); hurtLog.push(`${e.why} on floor ${floor} in ${chunkAt(p.x)}`); }
    else if (e.type === "bosswarn") sound.play("warn");
    else if (e.type === "dead") { sound.play("over"); return loop.end(score, "The hollow keeps you", `Fallen on floor ${floor} of ${FLOORS.length}, run ${seed}. ${kills} foes, ${gold} gold. Score ${score}.`); }
  }
  art.react(world.events, world);
  return tick(dt);
}
const chunkAt = (x) => { let c = Math.floor(x / TILE); for (const n of plan) { const w = CHUNKS[n][0].length; if (c < w) return n; c -= w; } return plan.at(-1); };
// The Warden's hall: once it wakes and you are inside, the way back shuts until one of you falls.
function seal() {
  const b = world.enemies.find((e) => e.kind === "boss"), p = world.p, lv = world.lv, c = world.gateCol;
  if (!b?.alive || !b.awake || lv.get(c, 14) === 5 || p.x - p.w / 2 < (c + 1) * TILE) return;
  for (let r = 11; r <= 14; r++) lv.set(c, r, 5);
  world.shake = Math.max(world.shake ?? 0, 0.6); sound.play("slam");
}
function tick(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && loop.screen === "playing") { sound.play("over"); loop.end(score, "The lamps went out", `Floor ${floor} of ${FLOORS.length}, run ${seed}. Score ${score}.`); }
}
function finish() {
  won = true;
  const bonus = Math.round(timeLeft) * 5 + world.p.hp * 200 + gold * 10;
  score += bonus;
  sound.play("win");
  loop.end(score, "Out of the hollow", `The Warden falls. Run ${seed}: ${taken.length} boons, ${kills} foes, ${gold} gold, bonus ${bonus}. Score ${score}.`);
}

// ---- the HUD (the page) and the boon picker; the picture (src/art.js) ----
function $(id) { return document.getElementById(id); }
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
function showPick(list) {
  const pickButtons = [...document.querySelectorAll("#pick button")];
  $("pick").hidden = !list;
  if (!list) return;
  list.forEach((b, i) => { const btn = pickButtons[i]; if (!btn) return; btn.hidden = false; btn.querySelector("b").textContent = `${i + 1}. ${b.name}`; btn.querySelector("span").textContent = b.text; });
  for (let i = list.length; i < pickButtons.length; i++) pickButtons[i].hidden = true;
  pickButtons[0]?.focus();
}
document.querySelectorAll("#pick button").forEach((btn, i) => btn.addEventListener("click", () => { if (loop.screen === "playing") choose(i); }));
function draw(dt) {
  if (loop.screen !== "playing") { world.camera.x += (loop.screen === "title" ? 14 : 0) * dt; world.camera.x %= Math.max(1, world.lv.W * TILE - VIEW.w); }
  art.draw(world, { dt: loop.screen === "playing" && !picking ? dt : 0 });
  const p = world.p;
  hud("score", `Score ${score}`);
  hud("floor", `Floor ${floor}/${FLOORS.length}`);
  hud("knives", `Knives ${p.ammo2}`);
  hud("time", `Time ${Math.ceil(timeLeft)}`);
  hud("best", `Best ${loop.best}`);
  $("life").style.width = `${(Math.max(0, p.hp) / p.maxHp) * 100}%`;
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

// Read-only debug output for the checks, the bot (tests/bots/roguelite.js) and the Ghost Screenshots play test.
const r1 = (v) => +v.toFixed(1);
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get lives() { return lives; }, get timeLeft() { return +timeLeft.toFixed(2); }, get won() { return won; }, get look() { return look; },
  get player() { const p = world.p; return { x: r1(p.x), y: r1(p.y), w: p.w, h: p.h, vx: r1(p.vx), vy: r1(p.vy), hp: p.hp, maxHp: p.maxHp, onGround: p.onGround, state: p.state, face: p.face, alive: p.alive, jumps: p.jumps, attacking: p.attackT > 0, rolling: p.rollT > 0, inv: r1(p.inv), doubleJump: !!p.m.doubleJump, damage: p.m.melee.combo, run: p.m.run, rollCool: p.m.rollCool }; },
  planOf: (s, f) => floorPlan(s, f),                                   // the chunks of floor f in run s (for the checks)
  get seed() { return seed; }, get floor() { return floor; }, get floors() { return FLOORS.length; }, get plan() { return [...plan]; }, get chunks() { return CHUNKS; },
  get picking() { return picking ? picking.map((b) => b.id) : null; }, get boons() { return [...taken]; }, get knives() { return world.p.ammo2; }, get gold() { return gold; }, get kills() { return kills; },
  get enemies() { return world.enemies.filter((e) => e.alive).map((e) => ({ kind: e.kind, x: r1(e.x), y: r1(e.y), w: e.w, h: e.h, hp: e.hp, state: e.state, awake: !!e.awake, vx: r1(e.vx), face: e.face })); },
  get shots() { return world.shots.map((s) => ({ from: s.from, kind: s.kind, x: r1(s.x), y: r1(s.y), vx: r1(s.vx), vy: r1(s.vy), ground: !!s.ground })); },
  get boss() { const b = world.enemies.find((e) => e.kind === "boss"); return b ? { kind: b.kind, hp: b.hp, maxHp: b.maxHp, alive: b.alive, awake: !!b.awake, state: b.state, x: r1(b.x), y: r1(b.y), vx: r1(b.vx), face: b.face } : null; },
  get items() { return world.items.filter((i) => !i.taken).map((i) => ({ ch: i.ch, x: i.x, y: i.y })); },
  get tiles() { const lv = world.lv; return Array.from({ length: lv.H }, (_, r) => Array.from({ length: lv.W }, (_, c) => lv.get(c, r)).join("")); },
  get map() { return world.lv.rows; }, get tile() { return TILE; },
  get stats() { return { ...world.stats }; }, get hurtLog() { return hurtLog.slice(-30); }, get moves() { return { ...moves }; },
  get frames() { return host.frames; }, get steps() { return host.steps; }, get ready() { return host.ready; }, get particles() { return art.particles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
