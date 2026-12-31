// Coin Catch: a Phaser 4 starter that follows the game loop contract (src/loop.js).
// Phaser draws and reads input; the rules run in step(dt) at a fixed 1/60 s, only while playing.
import * as Phaser from "phaser";
import { createLoop, mulberry32, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";

// ---- tuning ----
const W = 540, H = 960;               // the game's own size; Phaser scales it to fit the window
const BASKET = { w: 130, h: 26, y: 880, speed: 620 };
const COIN_R = 22;
const SPAWN_EVERY = 0.75;             // seconds between coins at the start; it shrinks as the score grows
const FALL_SPEED = 260;               // pixels per second at the start
const LIVES = 3;
const STEP = 1 / 60;
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Sound effects: ZzFX parameter lists (make them at https://killedbyapixel.github.io/ZzFX/).
// Music: an original 4-bar loop (bright, C G Am F), one token per sixteenth note ("." rests). Change the notes, the
// instruments (ZzFX lists; the pitch is set per note) or the tempo; src/sound.js renders it once as a seamless loop.
const SONG = { bpm: 120, tracks: [
  { instrument: [.55, 0, 0, .01, .14, .08, 1, 1], notes: "C2 . . . . . C3 . C2 . . . . . G2 . G2 . . . . . G3 . G2 . . . . . D3 . A2 . . . . . A3 . A2 . . . . . E3 . F2 . . . . . F3 . F2 . . . . . C3 ." },
  { instrument: [.2, 0, 0, .005, .02, .18, 2, .8], notes: "C4 . E4 . G4 . C5 . G4 . E4 . C4 . E4 . G4 . B4 . D5 . G5 . D5 . B4 . G4 . B4 . A4 . C5 . E5 . A5 . E5 . C5 . A4 . C5 . F4 . A4 . C5 . F5 . C5 . A4 . F4 . A4 ." },
  { instrument: [.06, 0, 0, 0, .005, .03, 4, 1], notes: ". . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 ." },
] };
const sound = createSound({ saveKey: "coin-catch-sound-v1", music: SONG, effects: {
  start: [, , 537, .02, .02, .22, 1, 1.59, -6.98, 4.97],
  coin: [, , 1675, , .06, .24, 1, 1.82, , , 837, .06],
  miss: [, , 150, .01, .04, .2, 2, 1.5, -4, , , , , .4],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });

const input = createInput();
let stats = { caught: 0, missed: 0 };
let rng, score, lives, coins, spawnIn, elapsed, timeLeft, basketX, targetX, frames = 0, ready = false;
const held = { left: false, right: false };
const hud = (id, text) => { const el = document.getElementById(id); if (el.textContent !== text) el.textContent = text; };

const loop = createLoop({
  onScreen: (screen) => sound.scene(screen),   // the music follows the screens
  saveKey: "coin-catch-save-v1",
  onStart() {
    rng = mulberry32(1);
    score = 0; lives = LIVES; spawnIn = 0.4; elapsed = 0; timeLeft = ROUND;
    basketX = W / 2; targetX = null; stats = { caught: 0, missed: 0 };
    for (const c of coins || []) c.shape.destroy();
    coins = [];
    sound.play("start");
  },
  onEnd() { sound.play("over"); },
});

function step(dt, scene) {
  // Basket: keys move it; a drag or tap sets where it should go.
  const dir = (held.right ? 1 : 0) - (held.left ? 1 : 0);
  if (dir) targetX = null;
  if (dir) basketX += dir * BASKET.speed * dt;
  else if (targetX !== null) basketX += Math.sign(targetX - basketX) * Math.min(Math.abs(targetX - basketX), BASKET.speed * dt);
  basketX = Phaser.Math.Clamp(basketX, BASKET.w / 2, W - BASKET.w / 2);
  // Coins.
  elapsed += dt;
  spawnIn -= dt;
  if (spawnIn <= 0) {
    spawnIn = Math.max(0.35, SPAWN_EVERY - score * 0.01);
    const x = COIN_R + rng() * (W - 2 * COIN_R);
    coins.push({ x, y: -COIN_R, shape: scene.add.circle(x, -COIN_R, COIN_R, 0xf2b705) });
  }
  const speed = FALL_SPEED + score * 6;
  for (let i = coins.length - 1; i >= 0; i--) {   // backwards: removing a coin never skips the next one
    const c = coins[i];
    c.y += speed * dt;
    const caught = c.y + COIN_R >= BASKET.y - BASKET.h / 2 && c.y - COIN_R <= BASKET.y + BASKET.h / 2 && Math.abs(c.x - basketX) <= BASKET.w / 2 + COIN_R * 0.5;
    if (caught || c.y - COIN_R > H) {
      c.shape.destroy();
      coins.splice(i, 1);
      if (caught) { score++; stats.caught++; sound.play("coin"); }
      else if (stats.missed++, --lives <= 0) return loop.end(score, "Game over", `You caught ${score}.`);
      else sound.play("miss");
    }
  }
  if (timeLeft !== null) {
    timeLeft = Math.max(0, timeLeft - dt);
    if (timeLeft === 0) return loop.end(score, "Time's up", `You caught ${score}.`);
  }
}

class Play extends Phaser.Scene {
  constructor() { super("play"); }
  create() {
    this.cameras.main.setBackgroundColor("#1b2433");
    this.basket = this.add.rectangle(W / 2, BASKET.y, BASKET.w, BASKET.h, 0x4fb3ff);
    this.ground = this.add.rectangle(W / 2, H - 20, W, 4, 0x2f3d55);
    const aim = (p) => { if (loop.screen === "playing") targetX = p.worldX; };
    this.input.on("pointerdown", aim);
    this.input.on("pointermove", (p) => { if (p.isDown) aim(p); });
    this.acc = 0;
  }
  update() {
    // Real time from the clock, not Phaser's delta: Phaser smooths that and holds it at 1/60 s while the window is out
    // of focus or the frame rate is under 5 fps, which would play the rules in slow motion on a slow machine.
    const now = performance.now(), dt = this.clock ? Math.min((now - this.clock) / 1000, 0.25) : 0;
    this.clock = now;
    held.left = input.any("ArrowLeft", "KeyA");   // keys are read by src/input.js, not Phaser, so a test bot's keys work too
    held.right = input.any("ArrowRight", "KeyD");
    if (loop.screen === "playing") {
      this.acc += dt;
      while (this.acc >= STEP && loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP, this); this.acc -= STEP; } // ghostBot: the test bot, if attached
      for (const c of coins) c.shape.setPosition(c.x, c.y);
      this.basket.x = basketX;
      if (!REDUCED_MOTION) this.basket.y = BASKET.y + Math.sin(elapsed * 10) * (held.left || held.right ? 2 : 0);
    } else this.acc = 0;
    hud("score", `Score: ${score ?? 0}`);
    hud("lives", timeLeft !== null && timeLeft !== undefined ? `Lives: ${lives ?? LIVES} · Time: ${Math.ceil(timeLeft)}` : `Lives: ${lives ?? LIVES}`);
    hud("best", `Best: ${loop.best}`);
    frames++;
    ready = true;
  }
}

new Phaser.Game({
  type: Phaser.AUTO,
  parent: "game",
  width: W,
  height: H,
  backgroundColor: "#1b2433",
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  scene: [Play],
});

// Read-only debug output for the checks (and the Ghost Screenshots play test, which reads window.game).
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score ?? 0; }, get best() { return loop.best; },
  get lives() { return lives ?? LIVES; }, get timeLeft() { return timeLeft ?? null; }, get level() { return 1; },
  get player() { return { x: basketX ?? W / 2, y: BASKET.y }; }, get coins() { return coins?.length ?? 0; },
  get coinList() { return (coins ?? []).map((c) => ({ x: Math.round(c.x), y: Math.round(c.y) })); }, get stats() { return { ...stats }; },
  get frames() { return frames; }, get ready() { return ready; }, get size() { return { w: W, h: H }; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
