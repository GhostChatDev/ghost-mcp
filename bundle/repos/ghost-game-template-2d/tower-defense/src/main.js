// Bridge Keep: a tower defense starter (Phaser 4 draws; the rules below are engine-free and run at a fixed 1/60 s).
// Follows the game loop contract (src/loop.js) and has sound (src/sound.js). The map and waves are in src/map.js.
import * as Phaser from "phaser";
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, MAP, WAVES, wave } from "./map.js";

// ---- tuning ----
const COLS = MAP[0].length, ROWS = MAP.length, VIEW = { w: COLS * TILE, h: ROWS * TILE };
const TOWER = { cost: 50, upgrade: 60, range: [2.2, 2.6], damage: [1, 2], every: 0.6, maxLevel: 2 };   // range in tiles
const START_GOLD = 120, KILL_GOLD = 5, WAVE_GOLD = 20, LIVES = 10;
const FIRST_WAVE_IN = 6, BREAK = 4;   // seconds to build before wave 1, and between waves
const STEP = 1 / 60;

// The path, in order, from S to E (the map has one, a tile wide).
const at = (c, r) => MAP[r]?.[c];
const PATH = (() => {
  let r = MAP.findIndex((row) => row.includes("S")), c = MAP[r].indexOf("S");
  const out = [{ c, r }], seen = new Set([`${c},${r}`]);
  for (;;) {
    const next = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([dc, dr]) => ({ c: c + dc, r: r + dr }))
      .find((t) => !seen.has(`${t.c},${t.r}`) && (at(t.c, t.r) === "#" || at(t.c, t.r) === "E"));
    if (!next) break;
    out.push(next); seen.add(`${next.c},${next.r}`); ({ c, r } = next);
    if (at(c, r) === "E") break;
  }
  return out;
})();
const centre = (t) => ({ x: (t.c + 0.5) * TILE, y: (t.r + 0.5) * TILE });

// Music: an original 4-bar loop (a march, Dm Bb F C), one token per sixteenth note ("." rests). Change the notes, the
// instruments (ZzFX lists; the pitch is set per note) or the tempo; src/sound.js renders it once as a seamless loop.
const SONG = { bpm: 96, tracks: [
  { instrument: [.55, 0, 0, .01, .14, .08, 1, 1], notes: "D2 . . . . . D3 . D2 . . . . . A2 . A#2 . . . . . A#3 . A#2 . . . . . F3 . F2 . . . . . F3 . F2 . . . . . C3 . C2 . . . . . C3 . C2 . . . . . G2 ." },
  { instrument: [.2, 0, 0, .005, .02, .18, 2, .8], notes: "D4 . D4 . F4 . F4 . A4 . A4 . F4 . F4 . A#4 . A#4 . D5 . D5 . F5 . F5 . D5 . D5 . F4 . F4 . A4 . A4 . C5 . C5 . A4 . A4 . C4 . C4 . E4 . E4 . G4 . G4 . E4 . E4 ." },
  { instrument: [.06, 0, 0, 0, .005, .03, 4, 1], notes: ". . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 ." },
] };
const sound = createSound({ saveKey: "bridge-keep-sound-v1", music: SONG, effects: {
  start: [, , 537, .02, .02, .22, 1, 1.59, -6.98, 4.97],
  build: [, , 300, .01, .05, .15, 1, 1.2, 4, , 200, .05],
  shot: [.6, , 900, , .02, .05, 3, .8, -30],
  pop: [, , 220, .01, .02, .12, 4, 1.4, -6],
  leak: [1.4, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  wave: [, , 440, .02, .1, .2, 1, 1.4, , , 220, .08],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();
let taps = [];                          // tiles tapped or clicked since the last step

let paid, towers, enemies, shots, gold, lives, score, waveNo, toSpawn, spawnIn, nextWaveIn, cursor, timeLeft, speed, won, stats, nextId;
let frames = 0, ready = false;
const loop = createLoop({
  onScreen: (screen) => sound.scene(screen),   // the music follows the screens
  saveKey: "bridge-keep-save-v1",
  onStart() {
    input.reset(); taps = [];
    towers = []; enemies = []; shots = []; gold = START_GOLD; lives = LIVES; score = 0; waveNo = 0; toSpawn = 0; spawnIn = 0;
    paid = true; nextWaveIn = FIRST_WAVE_IN; cursor = { c: Math.floor(COLS / 2), r: Math.floor(ROWS / 2) }; timeLeft = ROUND; won = false;
    stats = { kills: 0, leaks: 0, built: 0, upgraded: 0, spent: 0 }; nextId = 1;
    sound.play("start");
  },
});
const end = (title, text, fx) => { sound.play(fx); loop.end(score, title, text); };

// Build on grass, or upgrade a tower that is there.
function buildAt(c, r) {
  const t = towers.find((k) => k.c === c && k.r === r);
  if (t) {
    if (t.level < TOWER.maxLevel && gold >= TOWER.upgrade) { gold -= TOWER.upgrade; t.level++; stats.upgraded++; stats.spent += TOWER.upgrade; sound.play("build"); }
    return;
  }
  if (at(c, r) !== "." || gold < TOWER.cost) return;
  gold -= TOWER.cost; stats.built++; stats.spent += TOWER.cost;
  towers.push({ c, r, level: 1, cool: 0 });
  sound.play("build");
}

function step(dt) {
  // Input: arrows move the build cursor, Space or Enter builds; a tap moves the cursor there and builds.
  if (input.take("ArrowLeft", "KeyA")) cursor.c = Math.max(0, cursor.c - 1);
  if (input.take("ArrowRight", "KeyD")) cursor.c = Math.min(COLS - 1, cursor.c + 1);
  if (input.take("ArrowUp", "KeyW")) cursor.r = Math.max(0, cursor.r - 1);
  if (input.take("ArrowDown", "KeyS")) cursor.r = Math.min(ROWS - 1, cursor.r + 1);
  if (input.take("Space", "Enter")) buildAt(cursor.c, cursor.r);
  for (const t of taps) { cursor = t; buildAt(t.c, t.r); }
  taps = [];
  if (input.take("KeyF")) speed = speed === 1 ? 3 : 1;

  // Waves: a break, then a wave spawns one enemy at a time; the next break starts when the field is clear.
  if (toSpawn === 0 && enemies.length === 0) {
    if (!paid) { paid = true; gold += WAVE_GOLD; score += 50; }   // a wave cleared
    if (waveNo === WAVES) { won = true; score += lives * 20; return end("The keep holds", `All ${WAVES} waves. Score ${score}.`, "win"); }
    nextWaveIn -= dt;
    if (nextWaveIn <= 0) { waveNo++; toSpawn = wave(waveNo).count; spawnIn = 0; paid = false; sound.play("wave"); }
  }
  if (toSpawn > 0 && (spawnIn -= dt) <= 0) {
    const w = wave(waveNo);
    enemies.push({ id: nextId++, d: 0, hp: w.hp, maxHp: w.hp, speed: w.speed });
    toSpawn--; spawnIn = w.every;
    if (toSpawn === 0) nextWaveIn = BREAK;
  }
  // Enemies walk the path (d = tiles walked); one that reaches the gate costs a life.
  for (let i = enemies.length - 1; i >= 0; i--) {
    const e = enemies[i];
    e.d += e.speed * dt;
    if (e.d >= PATH.length - 1) {
      enemies.splice(i, 1); stats.leaks++; sound.play("leak");
      if (--lives <= 0) return end("The gate fell", `You held ${waveNo - 1} of ${WAVES} waves. Score ${score}.`, "over");
    }
  }
  // Towers shoot the enemy furthest along the path within range.
  shots = shots.filter((s) => (s.life -= dt) > 0);
  for (const t of towers) {
    t.cool = Math.max(0, t.cool - dt);
    if (t.cool > 0) continue;
    const range = TOWER.range[t.level - 1] * TILE, tc = centre(t);
    let target = null;
    for (const e of enemies) { const p = posOf(e); if (Math.hypot(p.x - tc.x, p.y - tc.y) <= range && (!target || e.d > target.d)) target = e; }
    if (!target) continue;
    t.cool = TOWER.every;
    target.hp -= TOWER.damage[t.level - 1];
    shots.push({ from: tc, to: posOf(target), life: 0.08 });
    if (target.hp <= 0) { enemies.splice(enemies.indexOf(target), 1); gold += KILL_GOLD; score += 10; stats.kills++; sound.play("pop"); }
    else sound.play("shot");
  }
  if (timeLeft !== null) {
    timeLeft = Math.max(0, timeLeft - dt);
    if (timeLeft === 0) return end("Time's up", `Score ${score}.`, "over");
  }
}
function posOf(e) {
  const i = Math.min(PATH.length - 2, Math.floor(e.d)), f = e.d - i, a = centre(PATH[i]), b = centre(PATH[i + 1]);
  return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f };
}

const hud = (id, text) => { const el = document.getElementById(id); if (el.textContent !== text) el.textContent = text; };
class Play extends Phaser.Scene {
  constructor() { super("play"); }
  create() {
    const g = this.add.graphics();
    MAP.forEach((row, r) => [...row].forEach((ch, c) => {
      const x = c * TILE, y = r * TILE;
      g.fillStyle(ch === "." ? ((c + r) % 2 ? 0x5a9e52 : 0x63a85a) : ch === "x" ? 0x5a9e52 : 0xc9b48a).fillRect(x, y, TILE, TILE);
      if (ch === "x") g.fillStyle(0x7d8590).fillCircle(x + TILE / 2, y + TILE / 2, TILE * 0.32);
      if (ch === "E") { g.fillStyle(0x6b4f3a).fillRect(x + 8, y + 4, TILE - 16, TILE - 8); g.fillStyle(0x3a2a1f).fillRect(x + 20, y + 24, TILE - 40, TILE - 28); }
    }));
    this.layer = this.add.graphics();
    this.input.on("pointerdown", (p) => {
      if (loop.screen !== "playing") return;
      const c = Math.floor(p.worldX / TILE), r = Math.floor(p.worldY / TILE);
      if (c >= 0 && c < COLS && r >= 0 && r < ROWS) taps.push({ c, r });
    });
    this.acc = 0;
  }
  update() {
    // Real time from the clock, not Phaser's delta: Phaser smooths that and holds it at 1/60 s while the window is out
    // of focus or the frame rate is under 5 fps, which would play the rules in slow motion on a slow machine.
    const now = performance.now(), dt = this.clock ? Math.min((now - this.clock) / 1000, 0.25) : 0;
    this.clock = now;
    if (loop.screen === "playing") {
      this.acc += dt * speed;
      while (this.acc >= STEP && loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP); this.acc -= STEP; } // ghostBot: the test bot, if attached
    } else this.acc = 0;
    const g = this.layer.clear();
    if (towers) {
      if (loop.screen === "playing" || loop.screen === "paused") {
        const ok = at(cursor.c, cursor.r) === "." || towers.some((t) => t.c === cursor.c && t.r === cursor.r);
        g.lineStyle(4, ok ? 0xffffff : 0xd8574a, 0.9).strokeRect(cursor.c * TILE + 2, cursor.r * TILE + 2, TILE - 4, TILE - 4);
      }
      for (const t of towers) {
        const p = centre(t);
        g.fillStyle(0x2f3d55).fillRect(p.x - 20, p.y - 20, 40, 40);
        g.fillStyle(t.level === 2 ? 0xf2b705 : 0x4fb3ff).fillCircle(p.x, p.y, t.level === 2 ? 14 : 11);
      }
      for (const e of enemies) {
        const p = posOf(e);
        g.fillStyle(0xd8574a).fillCircle(p.x, p.y, 15);
        g.fillStyle(0x111111).fillRect(p.x - 16, p.y - 26, 32, 5);
        g.fillStyle(0x8be07a).fillRect(p.x - 16, p.y - 26, 32 * Math.max(0, e.hp / e.maxHp), 5);
      }
      for (const s of shots) g.lineStyle(3, 0xfff3b0, 1).lineBetween(s.from.x, s.from.y, s.to.x, s.to.y);
    }
    hud("score", `Score: ${score ?? 0}`);
    const waveText = !towers ? `Wave 0/${WAVES}` : toSpawn === 0 && enemies.length === 0 && waveNo < WAVES ? `Wave ${waveNo + 1} in ${Math.ceil(nextWaveIn)}` : `Wave ${waveNo}/${WAVES}`;
    hud("lives", `Lives: ${lives ?? LIVES} · Gold: ${gold ?? START_GOLD} · ${waveText}${speed === 3 ? " · 3x" : ""}${timeLeft != null ? ` · Time: ${Math.ceil(timeLeft)}` : ""}`);
    hud("best", `Best: ${loop.best}`);
    frames++;
    ready = true;
  }
}

speed = 1;
new Phaser.Game({
  type: Phaser.AUTO, parent: "game", width: VIEW.w, height: VIEW.h, backgroundColor: "#1b2433",
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH }, scene: [Play],
});

// Read-only debug output for the checks, the bot (tests/bots/tower-defense.js) and the Ghost Screenshots play test.
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score ?? 0; }, get best() { return loop.best; },
  get lives() { return lives ?? LIVES; }, get timeLeft() { return timeLeft ?? null; }, get level() { return 1; },
  get won() { return won ?? false; }, get gold() { return gold ?? START_GOLD; }, get wave() { return waveNo ?? 0; }, get waves() { return WAVES; },
  get nextWaveIn() { return nextWaveIn ?? FIRST_WAVE_IN; }, get speed() { return speed; },
  get player() { const q = cursor ?? { c: Math.floor(COLS / 2), r: Math.floor(ROWS / 2) }; return { x: q.c, y: q.r }; },
  get enemies() { return (enemies ?? []).map((e) => ({ d: +e.d.toFixed(2), hp: e.hp })); },
  get towers() { return (towers ?? []).map((t) => ({ c: t.c, r: t.r, level: t.level })); },
  get path() { return PATH; }, get map() { return MAP; }, get tower() { return TOWER; }, get stats() { return { ...(stats ?? {}) }; },
  get frames() { return frames; }, get ready() { return ready; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
