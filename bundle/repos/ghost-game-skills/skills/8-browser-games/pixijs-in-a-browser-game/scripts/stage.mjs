// PixiJS 8 draws, your code rules: one application, one loop, a world that a camera moves, a pool, and keys, mouse and touch as one thing.
//   import { stage } from "./stage.mjs"; import * as PIXI from "pixi.js";
//   const s = await stage(PIXI, { wide: 960, high: 540 });  s.start({ step(dt, input) { rules }, draw(part) { move the sprites } });
// The rules run 60 times a second on every screen; draw(part) puts the pictures between two steps (part 0..1).
export async function stage(PIXI, { wide = 960, high = 540, room = document.body, back = "#141826" } = {}) {
  const app = new PIXI.Application(); // init() is asynchronous since version 8; options in the constructor do nothing
  await app.init({ background: back, resizeTo: room === document.body ? window : room, antialias: true, resolution: Math.min(2, devicePixelRatio || 1), autoDensity: true, preference: "webgl" });
  room.appendChild(app.canvas); app.canvas.style.touchAction = "none"; app.canvas.style.display = "block";
  const world = new PIXI.Container({ label: "world" }), hud = new PIXI.Container({ label: "hud" }); app.stage.addChild(world, hud);
  const eye = { x: wide / 2, y: high / 2 }; let fit = 1;
  const place = () => { const { width, height } = app.screen; fit = Math.min(width / wide, height / high); world.scale.set(fit); world.position.set(width / 2 - eye.x * fit, height / 2 - eye.y * fit); hud.scale.set(fit); hud.position.set((width - wide * fit) / 2, (height - high * fit) / 2); };
  // ---- input: `go` is -1..1 each way, `hit` is true for one step after a press
  const keys = new Set(), input = { go: { x: 0, y: 0 }, hit: false, at: null }; let press = false, finger = null;
  const WAYS = { ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0], ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1] };
  const on = (what, name, f) => { what.addEventListener(name, f); off.push(() => what.removeEventListener(name, f)); }, off = [];
  on(window, "keydown", (e) => { if (e.code in WAYS || e.code === "Space") e.preventDefault(); if (!e.repeat && (e.code === "Space" || e.code === "Enter")) press = true; keys.add(e.code); }); on(window, "keyup", (e) => keys.delete(e.code)); on(window, "blur", () => { keys.clear(); finger = null; }); // else he runs on for ever
  on(app.canvas, "pointerdown", (e) => { finger ??= { id: e.pointerId, x: e.clientX, y: e.clientY, now: [e.clientX, e.clientY] }; press = true; } /* the first finger steers, a second one only presses */); on(window, "pointermove", (e) => { if (finger?.id === e.pointerId) finger.now = [e.clientX, e.clientY]; }); for (const n of ["pointerup", "pointercancel"]) on(window, n, (e) => { if (finger?.id === e.pointerId) finger = null; });
  const read = () => { let x = 0, y = 0; for (const k of keys) if (WAYS[k]) { x += WAYS[k][0]; y += WAYS[k][1]; } if (finger) { x = (finger.now[0] - finger.x) / 48; y = (finger.now[1] - finger.y) / 48; } const long = Math.max(1, Math.hypot(x, y)); input.go = { x: x / long, y: y / long }; input.hit = press; press = false; return input; };
  const api = { app, world, hud, eye, input, paused: false,
    start({ step, draw = () => {} }) { let rest = 0; app.ticker.add((t) => { if (!api.paused) { rest = Math.min(rest + t.elapsedMS / 1000, 0.1); while (rest >= 1 / 60) { step(1 / 60, read()); rest -= 1 / 60; } } draw(rest * 60); place(); }); }, // elapsedMS is real time; deltaTime counts in sixtieths
    /** Sprites that come and go (shots, sparks): get() gives a hidden one back to life, put(it) hides it. Nothing is made while playing. */
    pool(make, room = world) { const rest = []; return { live: new Set(), get() { const it = rest.pop() ?? room.addChild(make()); it.visible = true; this.live.add(it); return it; }, put(it) { if (this.live.delete(it)) { it.visible = false; rest.push(it); } }, get made() { return rest.length + this.live.size; } }; },
    destroy() { for (const f of off) f(); app.destroy({ removeView: true }, { children: true, texture: true }); } }; // on leaving the page of a single-page app, else the old loop runs on
  place(); return api;
}
/** Do two boxes { x, y, w, h } touch? PixiJS has no collisions: these two are enough for most small games. */
export const touch = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
export const near = (a, b, far) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2 <= far * far;
