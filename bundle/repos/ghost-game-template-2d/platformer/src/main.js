// Sky Hop: a platformer starter (Phaser 4 draws; the rules below are engine-free and run at a fixed 1/60 s).
// Follows the game loop contract (src/loop.js) and has sound (src/sound.js). The level is text in src/level.js.
import * as Phaser from "phaser";
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { TILE, LEVEL } from "./level.js";

// ---- tuning (pixels and seconds) ----
const VIEW = { w: 960, h: 544 };
const PLAYER = { w: 22, h: 28 };
const RUN = 260, ACCEL_GROUND = 2400, ACCEL_AIR = 1600, GRAVITY = 2000, JUMP = 700, MAX_FALL = 900;
const COYOTE = 0.1, BUFFER = 0.12;    // jump just after leaving a ledge, or just before landing, still counts
const ENEMY_SPEED = 60, STOMP_BOUNCE = 450, SAFE_AFTER_HIT = 1;
const LIVES = 3, ROUND_S = ROUND ?? 120, STEP = 1 / 60;
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;

const COLS = LEVEL[0].length, ROWS = LEVEL.length, WORLD = { w: COLS * TILE, h: ROWS * TILE };
const find = (ch) => { const out = []; LEVEL.forEach((row, r) => [...row].forEach((c, k) => { if (c === ch) out.push({ c: k, r }); })); return out; };
const START = find("P")[0], GOAL = find("F")[0];
const COINS = find("o"), ENEMIES = find("e"), CHECKPOINTS = find("C");
const solidAt = (c, r) => c < 0 || c >= COLS || (r >= 0 && r < ROWS && LEVEL[r][c] === "#");
const spikeAt = (c, r) => r >= 0 && r < ROWS && LEVEL[r]?.[c] === "^";
const footOf = (t) => ({ x: t.c * TILE + TILE / 2, y: (t.r + 1) * TILE });   // standing point of a tile

// Music: an original 4-bar loop (bouncy, F C Dm Bb), one token per sixteenth note ("." rests). Change the notes, the
// instruments (ZzFX lists; the pitch is set per note) or the tempo; src/sound.js renders it once as a seamless loop.
const SONG = { bpm: 116, tracks: [
  { instrument: [.55, 0, 0, .01, .14, .08, 1, 1], notes: "F2 . . . . . F3 . F2 . . . . . C3 . C2 . . . . . C3 . C2 . . . . . G2 . D2 . . . . . D3 . D2 . . . . . A2 . A#2 . . . . . A#3 . A#2 . . . . . F3 ." },
  { instrument: [.2, 0, 0, .005, .02, .18, 2, .8], notes: "F4 . C5 . A4 . F5 . F4 . C5 . A4 . C5 . C4 . G4 . E4 . C5 . C4 . G4 . E4 . G4 . D4 . A4 . F4 . D5 . D4 . A4 . F4 . A4 . A#4 . F5 . D5 . A#5 . A#4 . F5 . D5 . F5 ." },
  { instrument: [.06, 0, 0, 0, .005, .03, 4, 1], notes: ". . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 ." },
] };
const sound = createSound({ saveKey: "sky-hop-sound-v1", music: SONG, effects: {
  start: [, , 537, .02, .02, .22, 1, 1.59, -6.98, 4.97],
  jump: [, , 280, .01, .03, .12, 1, 1.4, 12],
  coin: [, , 1675, , .06, .24, 1, 1.82, , , 837, .06],
  stomp: [, , 180, .01, .04, .14, 2, 1.6, -9],
  hurt: [1.4, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();
const touch = { dir: 0, jump: false };   // filled from the pointers each frame

let stats = { jumps: 0, stomps: 0, hurts: 0, peak: 0 };
let p, coins, enemies, checkpoint, score, lives, timeLeft, safe, coyote, buffer, jumpHeld, won, frames = 0, ready = false;
const loop = createLoop({
  onScreen: (screen) => sound.scene(screen),   // the music follows the screens
  saveKey: "sky-hop-save-v1",
  onStart() {
    input.reset();
    const s = footOf(START);
    p = { x: s.x, y: s.y, vx: 0, vy: 0, onGround: true, face: 1 };
    coins = COINS.map((t) => ({ x: t.c * TILE + TILE / 2, y: t.r * TILE + TILE / 2, taken: false }));
    enemies = ENEMIES.map((t) => ({ ...footOf(t), vx: -ENEMY_SPEED, alive: true }));
    stats = { jumps: 0, stomps: 0, hurts: 0, peak: 0, hurtAt: [] };
    checkpoint = START; score = 0; lives = LIVES; timeLeft = ROUND_S; safe = 0; coyote = 0; buffer = 0; jumpHeld = false; won = false;
    sound.play("start");
  },
});

// Move a box (x = centre, y = feet) by dx, dy against the solid tiles, one axis at a time. Returns what it hit.
function moveBox(b, w, h, dx, dy) {
  const hit = { x: 0, y: 0 };
  b.x += dx;
  {
    const top = Math.floor((b.y - h) / TILE), bot = Math.floor((b.y - 0.01) / TILE);
    const edge = dx > 0 ? b.x + w / 2 : b.x - w / 2, c = Math.floor(edge / TILE);
    for (let r = top; r <= bot && dx; r++) if (solidAt(c, r)) {
      b.x = dx > 0 ? c * TILE - w / 2 - 0.001 : (c + 1) * TILE + w / 2 + 0.001; hit.x = Math.sign(dx); break;
    }
  }
  b.y += dy;
  {
    const left = Math.floor((b.x - w / 2) / TILE), right = Math.floor((b.x + w / 2 - 0.001) / TILE);
    const r = dy > 0 ? Math.floor(b.y / TILE) : Math.floor((b.y - h) / TILE);
    for (let c = left; c <= right && dy; c++) if (solidAt(c, r)) {
      b.y = dy > 0 ? r * TILE : (r + 1) * TILE + h + 0.001; hit.y = Math.sign(dy); break;
    }
  }
  return hit;
}
const overlaps = (a, aw, ah, b, bw, bh) => Math.abs(a.x - b.x) < (aw + bw) / 2 && a.y - ah < b.y && b.y - bh < a.y;

function hurt(why) {
  sound.play("hurt");
  stats.hurts++;
  (stats.hurtAt ??= []).push(`${why} at tile ${Math.floor(p.x / TILE)},${Math.floor((p.y - 1) / TILE)}`);
  if (--lives <= 0) { sound.play("over"); return loop.end(score, "Game over", `You scored ${score}.`); }
  const s = footOf(checkpoint);
  Object.assign(p, { x: s.x, y: s.y, vx: 0, vy: 0 });
  safe = SAFE_AFTER_HIT;
}

function step(dt) {
  // Input: keys or touch. Jump is buffered so a press just before landing still jumps.
  const dir = touch.dir || (input.any("ArrowRight", "KeyD") ? 1 : 0) - (input.any("ArrowLeft", "KeyA") ? 1 : 0);
  if (input.take("ArrowUp", "KeyW", "Space", "KeyZ") || (touch.jump && !jumpHeld)) buffer = BUFFER;
  jumpHeld = input.any("ArrowUp", "KeyW", "Space", "KeyZ") || touch.jump;
  // Run.
  const target = dir * RUN, accel = p.onGround ? ACCEL_GROUND : ACCEL_AIR;
  p.vx += Math.sign(target - p.vx) * Math.min(Math.abs(target - p.vx), accel * dt);
  if (dir) p.face = dir;
  // Jump: coyote time after leaving a ledge, a short hop when the key is let go early.
  coyote = p.onGround ? COYOTE : Math.max(0, coyote - dt);
  buffer = Math.max(0, buffer - dt);
  if (buffer > 0 && coyote > 0) { p.vy = -JUMP; buffer = 0; coyote = 0; stats.jumps++; stats.takeoff = p.y; sound.play("jump"); }
  if (!jumpHeld && p.vy < -JUMP / 2.5) p.vy = -JUMP / 2.5;
  p.vy = Math.min(MAX_FALL, p.vy + GRAVITY * dt);
  const hit = moveBox(p, PLAYER.w, PLAYER.h, p.vx * dt, p.vy * dt);
  if (hit.x) p.vx = 0;
  if (hit.y) p.vy = 0;
  if (stats.takeoff !== undefined) stats.peak = Math.max(stats.peak, stats.takeoff - p.y); // highest jump so far (px)
  p.onGround = hit.y > 0 || (p.vy >= 0 && solidUnder(p, PLAYER.w));
  safe = Math.max(0, safe - dt);
  // Hazards: falling out of the world, spikes.
  if (p.y - PLAYER.h > WORLD.h) return hurt("fell");
  const pc = Math.floor(p.x / TILE), pr = Math.floor((p.y - 1) / TILE);
  if (!safe && [pc - 1, pc, pc + 1].some((c) => spikeAt(c, pr) && Math.abs(c * TILE + TILE / 2 - p.x) < (PLAYER.w + TILE * 0.6) / 2)) return hurt("spikes");
  // Coins, checkpoints, goal.
  for (const c of coins) if (!c.taken && overlaps(p, PLAYER.w, PLAYER.h, { x: c.x, y: c.y + 10 }, 20, 20)) { c.taken = true; score += 10; sound.play("coin"); }
  for (const t of CHECKPOINTS) if (t !== checkpoint && Math.abs(p.x - footOf(t).x) < TILE && Math.abs(p.y - footOf(t).y) < TILE) checkpoint = t;
  if (Math.abs(p.x - footOf(GOAL).x) < TILE && Math.abs(p.y - footOf(GOAL).y) < TILE * 1.5) {
    won = true; score += 100 + lives * 50; sound.play("win");
    return loop.end(score, "You made it", `Score ${score}.`);
  }
  // Enemies walk and turn at walls and ledges; land on one to stomp it, touch its side and lose a life.
  for (const e of enemies) {
    if (!e.alive) continue;
    const ahead = Math.floor((e.x + Math.sign(e.vx) * 14) / TILE), row = Math.floor((e.y - 1) / TILE);
    if (solidAt(ahead, row) || !solidAt(ahead, row + 1)) e.vx = -e.vx;
    e.x += e.vx * dt;
    if (!overlaps(p, PLAYER.w, PLAYER.h, e, 26, 22)) continue;
    if (p.vy > 0 && p.y - e.y < -8) { e.alive = false; p.vy = -STOMP_BOUNCE; score += 25; stats.stomps++; sound.play("stomp"); }
    else if (!safe) return hurt("walker");
  }
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0) { sound.play("over"); return loop.end(score, "Time's up", `You scored ${score}.`); }
}
function solidUnder(b, w) {
  const r = Math.floor((b.y + 0.5) / TILE);
  return Math.abs(b.y - r * TILE) < 0.5 && (solidAt(Math.floor((b.x - w / 2) / TILE), r) || solidAt(Math.floor((b.x + w / 2 - 0.001) / TILE), r));
}

const hud = (id, text) => { const el = document.getElementById(id); if (el.textContent !== text) el.textContent = text; };
class Play extends Phaser.Scene {
  constructor() { super("play"); }
  create() {
    this.cameras.main.setBackgroundColor("#20304a");
    this.cameras.main.setBounds(0, 0, WORLD.w, WORLD.h);
    const g = this.add.graphics();
    LEVEL.forEach((row, r) => [...row].forEach((ch, c) => {
      const x = c * TILE, y = r * TILE;
      if (ch === "#") { g.fillStyle(r > 0 && LEVEL[r - 1][c] !== "#" ? 0x5fae5a : 0x4a3a2e).fillRect(x, y, TILE, TILE); }
      else if (ch === "^") { g.fillStyle(0xd9dde3).fillTriangle(x + 2, y + TILE, x + TILE / 2, y + 8, x + TILE - 2, y + TILE); }
      else if (ch === "C") { g.fillStyle(0xb9c3d1).fillRect(x + 14, y - TILE, 4, TILE * 2); g.fillStyle(0x4fb3ff).fillTriangle(x + 18, y - TILE, x + 34, y - TILE + 8, x + 18, y - TILE + 16); }
      else if (ch === "F") { g.fillStyle(0xe8edf3).fillRect(x + 14, y - TILE * 2, 4, TILE * 3); g.fillStyle(0xf2b705).fillRect(x + 18, y - TILE * 2, 26, 18); }
    }));
    this.coinShapes = COINS.map((t) => this.add.circle(t.c * TILE + TILE / 2, t.r * TILE + TILE / 2, 9, 0xf2b705));
    this.enemyShapes = ENEMIES.map(() => this.add.rectangle(0, 0, 26, 22, 0xd8574a).setOrigin(0.5, 1));
    this.player = this.add.rectangle(0, 0, PLAYER.w, PLAYER.h, 0x4fb3ff).setOrigin(0.5, 1);
    this.input.addPointer(1);           // two fingers: one moves, one jumps
    this.acc = 0;
  }
  update() {
    // Real time from the clock, not Phaser's delta: Phaser smooths that and holds it at 1/60 s while the window is out
    // of focus or the frame rate is under 5 fps, which would play the rules in slow motion on a slow machine.
    const now = performance.now(), dt = this.clock ? Math.min((now - this.clock) / 1000, 0.25) : 0;
    this.clock = now;
    // Touch: the top third of the screen jumps; lower down, a finger pulls the player toward it.
    touch.dir = 0; touch.jump = false;
    if (loop.screen === "playing" && p) {
      for (const ptr of this.input.manager.pointers) {
        if (!ptr.isDown) continue;
        if (ptr.y < VIEW.h / 3) touch.jump = true;
        else { const d = ptr.worldX - p.x; if (Math.abs(d) > 12) touch.dir = Math.sign(d); }
      }
      this.acc += dt;
      while (this.acc >= STEP && loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP); this.acc -= STEP; } // ghostBot: the test bot, if one is attached
    } else this.acc = 0;
    if (p) {
      this.player.setPosition(p.x, p.y).setAlpha(safe && !REDUCED_MOTION && Math.floor(safe * 10) % 2 ? 0.3 : 1);
      coins.forEach((c, i) => this.coinShapes[i].setVisible(!c.taken));
      enemies.forEach((e, i) => this.enemyShapes[i].setPosition(e.x, e.y).setVisible(e.alive));
      this.cameras.main.setScroll(Math.round(Math.min(WORLD.w - VIEW.w, Math.max(0, p.x - VIEW.w / 2))), 0);
    } else {
      const s = footOf(START);
      this.player.setPosition(s.x, s.y);
      ENEMIES.forEach((t, i) => this.enemyShapes[i].setPosition(footOf(t).x, footOf(t).y));
    }
    hud("score", `Score: ${score ?? 0}`);
    hud("lives", `Lives: ${lives ?? LIVES} · Time: ${Math.ceil(timeLeft ?? ROUND_S)}`);
    hud("best", `Best: ${loop.best}`);
    frames++;
    ready = true;
  }
}

new Phaser.Game({
  type: Phaser.AUTO, parent: "game", width: VIEW.w, height: VIEW.h, backgroundColor: "#20304a",
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH }, scene: [Play],
});

// Read-only debug output for the checks, the bot (tests/bots/platformer.js) and the Ghost Screenshots play test.
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score ?? 0; }, get best() { return loop.best; },
  get lives() { return lives ?? LIVES; }, get timeLeft() { return timeLeft ?? ROUND_S; }, get level() { return 1; },
  get won() { return won ?? false; }, get stats() { return { ...stats }; },
  get player() { const q = p ?? { ...footOf(START), vx: 0, vy: 0, onGround: true }; return { x: +q.x.toFixed(2), y: +q.y.toFixed(2), vx: +q.vx.toFixed(1), vy: +q.vy.toFixed(1), onGround: q.onGround }; },
  get coins() { return coins ? coins.filter((c) => !c.taken).length : COINS.length; }, get coinsTotal() { return COINS.length; },
  get enemies() { return (enemies ?? []).filter((e) => e.alive).map((e) => ({ x: +e.x.toFixed(1), y: e.y })); },
  get map() { return LEVEL; }, get tile() { return TILE; }, get goal() { return footOf(GOAL); },
  get frames() { return frames; }, get ready() { return ready; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
