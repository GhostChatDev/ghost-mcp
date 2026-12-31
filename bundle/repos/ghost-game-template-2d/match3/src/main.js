// Gem Swap: a match-3 starter (Phaser 4 draws; the rules below are engine-free and run at a fixed 1/60 s).
// Follows the game loop contract (src/loop.js) and has sound (src/sound.js). Swap two neighbouring gems to line up
// three or more of a kind; cleared gems fall and new ones drop in, and chains score more.
import * as Phaser from "phaser";
import { createLoop, mulberry32, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";

// ---- tuning ----
const N = 8, TYPES = 6, CELL = 64, VIEW = { w: N * CELL, h: N * CELL };
const ROUND_S = ROUND ?? 90, POINTS = 10, STEP = 1 / 60;
const SWAP_T = 0.15, CLEAR_T = 0.22, FALL_SPEED = 10;    // seconds, seconds, cells per second
// One colour AND one shape per type, so the board reads without colour too.
const LOOK = [
  { color: 0xe5484d, shape: "circle" }, { color: 0x3e9bff, shape: "square" }, { color: 0x46c46c, shape: "triangle" },
  { color: 0xf2b705, shape: "diamond" }, { color: 0xa66cff, shape: "hexagon" }, { color: 0xf2f2f2, shape: "cross" },
];

// Music: an original 4-bar loop (easy, G Em C D), one token per sixteenth note ("." rests). Change the notes, the
// instruments (ZzFX lists; the pitch is set per note) or the tempo; src/sound.js renders it once as a seamless loop.
const SONG = { bpm: 100, tracks: [
  { instrument: [.55, 0, 0, .01, .14, .08, 1, 1], notes: "G2 . . . . . G3 . G2 . . . . . D3 . E2 . . . . . E3 . E2 . . . . . B2 . C2 . . . . . C3 . C2 . . . . . G2 . D2 . . . . . D3 . D2 . . . . . A2 ." },
  { instrument: [.2, 0, 0, .005, .02, .18, 2, .8], notes: "G4 . B4 . D5 . G5 . D5 . B4 . G4 . B4 . E4 . G4 . B4 . E5 . B4 . G4 . E4 . G4 . C4 . E4 . G4 . C5 . G4 . E4 . C4 . E4 . D4 . F#4 . A4 . D5 . A4 . F#4 . D4 . F#4 ." },
  { instrument: [.06, 0, 0, 0, .005, .03, 4, 1], notes: ". . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 ." },
] };
const sound = createSound({ saveKey: "gem-swap-sound-v1", music: SONG, effects: {
  start: [, , 537, .02, .02, .22, 1, 1.59, -6.98, 4.97],
  pick: [.6, , 700, , .02, .04, 1, 1.5],
  swap: [.7, , 420, .01, .03, .07, 1, 1.2, 8],
  nope: [.8, , 160, .01, .04, .1, 2, 1.5, -2],
  clear: [, , 880, .01, .05, .2, 1, 1.6, , , 440, .05],
  chain: [, , 1320, .01, .06, .25, 1, 1.6, , , 660, .05],
  shuffle: [, , 300, .02, .1, .3, 1, 1, 20],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();
let taps = [];                          // taps and swipes since the last step

let rng, board, drop, flash, cursor, selected, busy, phase, pending, combo, score, timeLeft, stats;
let frames = 0, ready = false;
const loop = createLoop({
  onScreen: (screen) => sound.scene(screen),   // the music follows the screens
  saveKey: "gem-swap-save-v1",
  onStart() {
    input.reset();
    rng = mulberry32(1);
    board = freshBoard(); drop = grid(() => N); flash = [];
    cursor = { c: 3, r: 3 }; selected = null; busy = 0; phase = "idle"; pending = null; combo = 0; score = 0; timeLeft = ROUND_S;
    stats = { swaps: 0, invalid: 0, cleared: 0, bestCombo: 0, shuffles: 0 };
    sound.play("start");
  },
});

const grid = (f) => Array.from({ length: N }, (_, r) => Array.from({ length: N }, (_, c) => f(c, r)));
// Every cell that is part of a line of 3+ of one type.
function matches(b) {
  const hit = new Set();
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const t = b[r][c];
    if (t < 0) continue;
    if (c <= N - 3 && b[r][c + 1] === t && b[r][c + 2] === t) for (let k = c; k < N && b[r][k] === t; k++) hit.add(r * N + k);
    if (r <= N - 3 && b[r + 1][c] === t && b[r + 2][c] === t) for (let k = r; k < N && b[k][c] === t; k++) hit.add(k * N + c);
  }
  return hit;
}
const swapped = (b, a, z) => { const x = b.map((row) => [...row]); [x[a.r][a.c], x[z.r][z.c]] = [x[z.r][z.c], x[a.r][a.c]]; return x; };
// A swap that makes a match, or null when the board has none (then it is reshuffled).
function findMove(b) {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) for (const [dc, dr] of [[1, 0], [0, 1]]) {
    const a = { c, r }, z = { c: c + dc, r: r + dr };
    if (z.c < N && z.r < N && matches(swapped(b, a, z)).size) return { a, b: z };
  }
  return null;
}
function freshBoard() {
  for (;;) {
    const b = grid(() => -1);
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
      let t;
      do t = Math.floor(rng() * TYPES);
      while ((c >= 2 && b[r][c - 1] === t && b[r][c - 2] === t) || (r >= 2 && b[r - 1][c] === t && b[r - 2][c] === t));
      b[r][c] = t;
    }
    if (findMove(b)) return b;
  }
}
const adjacent = (a, z) => Math.abs(a.c - z.c) + Math.abs(a.r - z.r) === 1;

function trySwap(a, z) {
  if (phase !== "idle" || !adjacent(a, z)) return;
  board = swapped(board, a, z); selected = null; stats.swaps++;
  if (matches(board).size) { phase = "clear"; busy = SWAP_T; combo = 0; sound.play("swap"); }
  else { phase = "back"; pending = { a, z }; busy = SWAP_T; stats.invalid++; sound.play("nope"); }
}
function pick(t) {
  if (phase !== "idle") return;
  cursor = { ...t };
  if (selected && adjacent(selected, t)) return trySwap(selected, t);
  selected = selected && selected.c === t.c && selected.r === t.r ? null : { ...t };
  sound.play("pick");
}

function step(dt) {
  // Keys: arrows move the cursor; Space or Enter picks a gem, then an arrow swaps it that way.
  const dirs = { ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0], ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1] };
  for (const [code, [dc, dr]] of Object.entries(dirs)) if (input.take(code)) {
    const t = { c: Math.min(N - 1, Math.max(0, cursor.c + dc)), r: Math.min(N - 1, Math.max(0, cursor.r + dr)) };
    if (selected && phase === "idle" && (t.c !== cursor.c || t.r !== cursor.r)) { const from = selected; cursor = t; trySwap(from, t); }
    else cursor = t;
  }
  if (input.take("Space", "Enter")) pick(cursor);
  for (const t of taps.splice(0)) {
    if (t.point) cursor = t.point;                       // the cursor follows a finger as soon as it lands
    else if (t.to) { if (phase === "idle") trySwap(t.from, t.to); }
    else pick(t.from);
  }

  // Gems still falling (drawing only; the board itself is already settled).
  for (const row of drop) for (let c = 0; c < N; c++) row[c] = Math.max(0, row[c] - FALL_SPEED * dt);
  flash = flash.filter((f) => (f.life -= dt) > 0);
  if (busy > 0) busy = Math.max(0, busy - dt);
  if (busy === 0 && phase === "back") { board = swapped(board, pending.a, pending.z); phase = "idle"; pending = null; }
  if (busy === 0 && phase === "clear") resolve();

  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && phase === "idle") { sound.play("over"); loop.end(score, "Time's up", `Score ${score}. Longest chain ${stats.bestCombo}.`); }
}
// One round of clearing: remove matches, let gems fall, drop new ones in; come back while the board keeps matching.
function resolve() {
  const hit = matches(board);
  if (!hit.size) {
    phase = "idle";
    if (!findMove(board)) { board = freshBoard(); drop = grid(() => N); stats.shuffles++; sound.play("shuffle"); }
    return;
  }
  combo++; stats.bestCombo = Math.max(stats.bestCombo, combo); stats.cleared += hit.size;
  score += hit.size * POINTS * combo;
  sound.play(combo > 1 ? "chain" : "clear");
  for (const k of hit) { const r = Math.floor(k / N), c = k % N; flash.push({ c, r, t: board[r][c], life: CLEAR_T }); board[r][c] = -1; }
  for (let c = 0; c < N; c++) {
    let write = N - 1;
    for (let r = N - 1; r >= 0; r--) if (board[r][c] >= 0) {
      if (write !== r) { board[write][c] = board[r][c]; board[r][c] = -1; drop[write][c] = Math.max(drop[write][c], write - r); }
      write--;
    }
    for (let r = write; r >= 0; r--) { board[r][c] = Math.floor(rng() * TYPES); drop[r][c] = write + 1; }
  }
  busy = CLEAR_T;
}

const hud = (id, text) => { const el = document.getElementById(id); if (el.textContent !== text) el.textContent = text; };
function drawGem(g, t, x, y, s, alpha = 1) {
  const { color, shape } = LOOK[t];
  g.fillStyle(color, alpha);
  if (shape === "circle") g.fillCircle(x, y, s);
  else if (shape === "square") g.fillRect(x - s * 0.85, y - s * 0.85, s * 1.7, s * 1.7);
  else if (shape === "triangle") g.fillTriangle(x, y - s, x + s, y + s * 0.8, x - s, y + s * 0.8);
  else if (shape === "diamond") g.fillPoints([{ x, y: y - s }, { x: x + s, y }, { x, y: y + s }, { x: x - s, y }], true);
  else if (shape === "hexagon") g.fillPoints([0, 1, 2, 3, 4, 5].map((i) => ({ x: x + s * Math.cos(i * Math.PI / 3), y: y + s * Math.sin(i * Math.PI / 3) })), true);
  else { g.fillRect(x - s, y - s * 0.32, s * 2, s * 0.64); g.fillRect(x - s * 0.32, y - s, s * 0.64, s * 2); }
}
class Play extends Phaser.Scene {
  constructor() { super("play"); }
  create() {
    const bg = this.add.graphics();
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) bg.fillStyle((r + c) % 2 ? 0x24324a : 0x2a3a55).fillRect(c * CELL, r * CELL, CELL, CELL);
    this.layer = this.add.graphics();
    // A tap picks a gem; a swipe from a gem swaps it with the neighbour in that direction.
    const cellOf = (p) => ({ c: Math.floor(p.worldX / CELL), r: Math.floor(p.worldY / CELL) });
    const inside = (t) => t.c >= 0 && t.c < N && t.r >= 0 && t.r < N;
    this.input.on("pointerdown", (p) => { if (loop.screen === "playing" && inside(cellOf(p))) { this.down = { from: cellOf(p), x: p.worldX, y: p.worldY, swiped: false }; taps.push({ point: cellOf(p) }); } });
    this.input.on("pointermove", (p) => {
      const d = this.down;
      if (!d || d.swiped || !p.isDown) return;
      const dx = p.worldX - d.x, dy = p.worldY - d.y;
      if (Math.max(Math.abs(dx), Math.abs(dy)) < CELL * 0.45) return;
      const to = Math.abs(dx) > Math.abs(dy) ? { c: d.from.c + Math.sign(dx), r: d.from.r } : { c: d.from.c, r: d.from.r + Math.sign(dy) };
      if (inside(to)) { taps.push({ from: d.from, to }); d.swiped = true; }
    });
    this.input.on("pointerup", () => { if (this.down && !this.down.swiped && loop.screen === "playing") taps.push({ from: this.down.from }); this.down = null; });
    this.acc = 0;
  }
  update() {
    // Real time from the clock, not Phaser's delta: Phaser smooths that and holds it at 1/60 s while the window is out
    // of focus or the frame rate is under 5 fps, which would play the rules in slow motion on a slow machine.
    const now = performance.now(), dt = this.clock ? Math.min((now - this.clock) / 1000, 0.25) : 0;
    this.clock = now;
    if (loop.screen === "playing") {
      this.acc += dt;
      while (this.acc >= STEP && loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP); this.acc -= STEP; } // ghostBot: the test bot, if attached
    } else { this.acc = 0; taps = []; }
    const g = this.layer.clear();
    if (board) {
      const anim = phase === "back" || (phase === "clear" && combo === 0) ? busy / SWAP_T : 0; // a swap slides in
      for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
        const t = board[r][c];
        if (t < 0) continue;
        let x = (c + 0.5) * CELL, y = (r + 0.5 - drop[r][c]) * CELL;
        if (anim && pending && phase === "back") {
          const o = pending.a.c === c && pending.a.r === r ? pending.z : pending.z.c === c && pending.z.r === r ? pending.a : null;
          if (o) { x += (o.c - c) * CELL * anim; y += (o.r - r) * CELL * anim; }
        }
        if (y > -CELL) drawGem(g, t, x, y, CELL * 0.32);
      }
      for (const f of flash) drawGem(g, f.t, (f.c + 0.5) * CELL, (f.r + 0.5) * CELL, CELL * 0.32 * (1 + (1 - f.life / CLEAR_T)), f.life / CLEAR_T);
      if (selected) g.lineStyle(4, 0xffffff, 1).strokeCircle((selected.c + 0.5) * CELL, (selected.r + 0.5) * CELL, CELL * 0.45);
      if (loop.screen === "playing" || loop.screen === "paused") g.lineStyle(3, 0xf2b705, 0.9).strokeRect(cursor.c * CELL + 3, cursor.r * CELL + 3, CELL - 6, CELL - 6);
    }
    hud("score", `Score: ${score ?? 0}`);
    hud("lives", `Time: ${Math.ceil(timeLeft ?? ROUND_S)}${combo > 1 ? ` · Chain x${combo}` : ""}`);
    hud("best", `Best: ${loop.best}`);
    frames++;
    ready = true;
  }
}

new Phaser.Game({
  type: Phaser.AUTO, parent: "game", width: VIEW.w, height: VIEW.h, backgroundColor: "#1b2433",
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH }, scene: [Play],
});

// Read-only debug output for the checks, the bot (tests/bots/match3.js) and the Ghost Screenshots play test.
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score ?? 0; }, get best() { return loop.best; },
  get timeLeft() { return timeLeft ?? ROUND_S; }, get level() { return 1; }, get lives() { return 3; },
  get player() { const q = cursor ?? { c: 3, r: 3 }; return { x: q.c, y: q.r }; }, get selected() { return selected ?? null; },
  get board() { return board ? board.map((row) => row.join("")) : null; }, get size() { return N; },
  get idle() { return phase === "idle"; }, get combo() { return combo ?? 0; },
  get hint() { return board && phase === "idle" ? findMove(board) : null; }, get stats() { return { ...(stats ?? {}) }; },
  get frames() { return frames; }, get ready() { return ready; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
