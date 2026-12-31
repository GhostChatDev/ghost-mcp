// Meteor Dodge: a LittleJS starter that follows the game loop contract (src/loop.js).
// LittleJS runs a fixed 60 updates a second; the rules run only while playing. World units: the arena is 16 x 9.
import {
  engineInit, setShowSplashScreen, setInputPreventDefault, setCameraPos, setCameraScale, mainCanvasSize,
  keyIsDown, mouseIsDown, mousePos, vec2, rgb, drawRect, drawCircle,
} from "littlejsengine";
import { createLoop, mulberry32, ROUND } from "./loop.js";
import { createSound } from "./sound.js";

// ---- tuning ----
const ARENA = vec2(16, 9);
const SHIP = { r: 0.35, speed: 7 };
const ROUND_S = ROUND ?? 30;          // survive this long to win
const LIVES = 3;
const STEP = 1 / 60;
const INVULNERABLE_S = 1.2;           // after a hit
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Sound effects: ZzFX parameter lists (make them at https://killedbyapixel.github.io/ZzFX/). LittleJS has its own
// ZzFX too; src/sound.js is used so both starters mute, save and get checked the same way.
// Music: an original 4-bar loop (tense, Em C D Bm), one token per sixteenth note ("." rests). Change the notes, the
// instruments (ZzFX lists; the pitch is set per note) or the tempo; src/sound.js renders it once as a seamless loop.
const SONG = { bpm: 132, tracks: [
  { instrument: [.55, 0, 0, .01, .14, .08, 1, 1], notes: "E2 . . . . . E3 . E2 . . . . . B2 . C2 . . . . . C3 . C2 . . . . . G2 . D2 . . . . . D3 . D2 . . . . . A2 . B2 . . . . . B3 . B2 . . . . . F#3 ." },
  { instrument: [.2, 0, 0, .005, .02, .18, 2, .8], notes: "E4 . E4 . G4 . G4 . B4 . B4 . G4 . G4 . C4 . C4 . E4 . E4 . G4 . G4 . E4 . E4 . D4 . D4 . F#4 . F#4 . A4 . A4 . F#4 . F#4 . B4 . B4 . D5 . D5 . F#5 . F#5 . D5 . D5 ." },
  { instrument: [.06, 0, 0, 0, .005, .03, 4, 1], notes: ". . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 . . . A7 ." },
] };
const sound = createSound({ saveKey: "meteor-dodge-sound-v1", music: SONG, effects: {
  start: [, , 537, .02, .02, .22, 1, 1.59, -6.98, 4.97],
  hit: [1.5, , 90, .01, .08, .3, 4, 2, , , , , , 1.2, , .3],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
} });

let rng, score, lives, meteors, spawnIn, timeLeft, ship, safe, frames = 0, ready = false;
const hud = (id, text) => { const el = document.getElementById(id); if (el.textContent !== text) el.textContent = text; };

const loop = createLoop({
  onScreen: (screen) => sound.scene(screen),   // the music follows the screens
  saveKey: "meteor-dodge-save-v1",
  onStart() {
    rng = mulberry32(1);
    score = 0; lives = LIVES; meteors = []; spawnIn = 0.5; timeLeft = ROUND_S; safe = 0;
    ship = vec2(ARENA.x / 2, 1.2);
    sound.play("start");
  },
});

function step(dt) {
  // Ship: keys, or a held touch / mouse pulls it toward the pointer.
  let dx = (keyIsDown("ArrowRight") || keyIsDown("KeyD") ? 1 : 0) - (keyIsDown("ArrowLeft") || keyIsDown("KeyA") ? 1 : 0);
  let dy = (keyIsDown("ArrowUp") || keyIsDown("KeyW") ? 1 : 0) - (keyIsDown("ArrowDown") || keyIsDown("KeyS") ? 1 : 0);
  if (!dx && !dy && mouseIsDown(0)) {
    const d = mousePos.subtract(ship);
    if (d.length() > 0.1) { dx = d.x / d.length(); dy = d.y / d.length(); }
  }
  const len = Math.hypot(dx, dy) || 1;
  ship.x = Math.min(ARENA.x - SHIP.r, Math.max(SHIP.r, ship.x + (dx / len) * SHIP.speed * dt));
  ship.y = Math.min(ARENA.y * 0.45, Math.max(SHIP.r, ship.y + (dy / len) * SHIP.speed * dt));
  // Meteors fall faster as time goes on.
  const t = ROUND_S - timeLeft;
  spawnIn -= dt;
  if (spawnIn <= 0) {
    spawnIn = Math.max(0.18, 0.55 - t * 0.012);
    const r = 0.3 + rng() * 0.5;
    meteors.push({ x: r + rng() * (ARENA.x - 2 * r), y: ARENA.y + r, r, v: 3 + rng() * 2 + t * 0.12 });
  }
  safe = Math.max(0, safe - dt);
  for (let i = meteors.length - 1; i >= 0; i--) {   // backwards: removing one never skips the next
    const m = meteors[i];
    m.y -= m.v * dt;
    if (m.y < -m.r) { meteors.splice(i, 1); continue; }
    if (!safe && Math.hypot(m.x - ship.x, m.y - ship.y) < m.r + SHIP.r * 0.8) {
      meteors.splice(i, 1);
      safe = INVULNERABLE_S;
      if (--lives <= 0) { sound.play("over"); return loop.end(score, "Hit!", `You lasted ${score} s.`); }
      sound.play("hit");
    }
  }
  timeLeft = Math.max(0, timeLeft - dt);
  score = Math.floor(ROUND_S - timeLeft);
  if (timeLeft === 0) { sound.play("win"); loop.end(score, "You made it", `${ROUND_S} s without losing every life.`); }
}

function gameUpdate() {
  if (loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP); } // LittleJS calls this 60 times a second; ghostBot: the test bot, if attached
}
function gameUpdatePost() {
  // Fit the 16 x 9 arena in the window, whatever its shape.
  setCameraScale(Math.min(mainCanvasSize.x / ARENA.x, mainCanvasSize.y / ARENA.y));
  setCameraPos(ARENA.scale(0.5));
  hud("score", `Score: ${score ?? 0}`);
  hud("lives", `Lives: ${lives ?? LIVES} · Time: ${Math.ceil(timeLeft ?? ROUND_S)}`);
  hud("best", `Best: ${loop.best}`);
  frames++;
  ready = true;
}
function gameRender() {
  drawRect(ARENA.scale(0.5), ARENA, rgb(0.11, 0.14, 0.2));
  for (const m of meteors || []) drawCircle(vec2(m.x, m.y), m.r * 2, rgb(0.85, 0.45, 0.3));
  if (ship) {
    const blink = safe && !REDUCED_MOTION && Math.floor(safe * 10) % 2;
    if (!blink) drawCircle(ship, SHIP.r * 2, rgb(0.31, 0.7, 1));
  }
}

setShowSplashScreen(false);
// LittleJS cancels Tab and Space by default, which would keep keyboard players from reaching or pressing the
// Play and Pause buttons. Off: the page cannot scroll (body has overflow hidden), so nothing needs cancelling.
setInputPreventDefault(false);
loop.setScreen("title");
await engineInit(() => { ship = vec2(ARENA.x / 2, 1.2); }, gameUpdate, gameUpdatePost, gameRender, () => {}, [], document.getElementById("game"));

Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score ?? 0; }, get best() { return loop.best; },
  get lives() { return lives ?? LIVES; }, get timeLeft() { return timeLeft ?? ROUND_S; }, get level() { return 1; },
  get player() { return ship ? { x: +ship.x.toFixed(3), y: +ship.y.toFixed(3) } : null; }, get meteors() { return meteors?.length ?? 0; },
  get meteorList() { return (meteors ?? []).map((m) => ({ x: +m.x.toFixed(2), y: +m.y.toFixed(2), r: +m.r.toFixed(2), v: +m.v.toFixed(2) })); },
  get arena() { return { w: ARENA.x, h: ARENA.y }; },
  get frames() { return frames; }, get ready() { return ready; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
