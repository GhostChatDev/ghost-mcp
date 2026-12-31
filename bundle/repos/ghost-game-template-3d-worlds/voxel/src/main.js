// Glimmer Dig: a voxel world starter (three.js draws; the rules below run at a fixed 1/60 s).
// An endless seeded world of blocks, streamed in chunks and drawn with greedy meshing (src/mesher.js, a few
// milliseconds of work a frame at most). Walk, jump, dig and build. Two modes: Glimmer hunt (dig out ten glowing
// glimmer blocks before time runs out; a fresh world each run) and Build (your own world: every block you dig or
// place is saved on this device). Two looks: flat colours or pixel-textured blocks.
// Follows the game loop contract (src/loop.js) and has sound (src/sound.js). The world is plain data in src/world.js.
import * as THREE from "three";
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createView, createInput, createTouch, warmUp, mulberry32 } from "./kit.js";
import { CS, H, B, NAMES, HARD, DROPS, TILES, createWorld, chunkReader, spawnPoint } from "./world.js";
import { meshChunk } from "./mesher.js";

// ---- tuning (blocks are 1 m; seconds) ----
const EYE = 1.6, HALF = 0.3, TALL = 1.8, WALK = 4.3, SPRINT = 6.2, GRAVITY = 26, JUMP = 8.2, MAX_FALL = 40, REACH = 6;
const TURN_KEYS = 2.2, PITCH_KEYS = 1.6, MOUSE = 0.0024, TOUCH_LOOK = 0.006, PITCH_MAX = 1.55;
const VIEW_R = 3, BUDGET_MS = 6, GOAL = 10, STEP = 1 / 60;
const LENGTH = { hunt: ROUND ?? 240, build: ROUND ?? 900 };
const SEEDS = { hunt: 1207, build: 4242 };
const HOTBAR = [B.DIRT, B.STONE, B.SAND, B.LOG, B.PLANK, B.LEAVES];
const KIT = { [B.DIRT]: 16, [B.PLANK]: 16 };              // what every run starts with
const MODES = { hunt: "Glimmer hunt", build: "Build (saved)" };
const LOOKS = { "low-poly": "Flat colours", voxel: "Pixel blocks" };
const SKY = 0x9cd0f0;
// Flat colours per texture tile (grass top, grass side, dirt, stone, sand, log, log top, leaves, glimmer, plank, bedrock).
const TILE_COLORS = [0x6fb64a, 0x7d8d48, 0x8a6a45, 0x8e9399, 0xe0cf94, 0x7a5634, 0xb08c5a, 0x3f8f3a, 0x5ff2ff, 0xc49a5a, 0x3a3d42];
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---- settings and saves ----
const SAVE = "glimmer-dig-save-v1", SETTINGS = "glimmer-dig-settings-v1", WORLD_SAVE = "glimmer-dig-world-v1";
const query = new URLSearchParams(location.search);
const readJSON = (k) => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } };
const settings = readJSON(SETTINGS) ?? {};
let mode = MODES[query.get("mode")] ? query.get("mode") : MODES[settings.mode] ? settings.mode : "hunt";
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[settings.look] ? settings.look : "voxel";
const keepSettings = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ mode, look })); } catch { /* private mode */ } };

// Music: an original 4-bar loop (calm, C major / A minor: C Am F G), one token per sixteenth ("." rests).
const SONG = { bpm: 92, tracks: [
  { instrument: [.45, 0, 0, .02, .2, .2, 0, 1], notes: "C3 . . . G3 . . . C3 . . . E3 . . . A2 . . . E3 . . . A2 . . . C3 . . . F2 . . . C3 . . . F2 . . . A2 . . . G2 . . . D3 . . . G2 . . . B2 . . ." },
  { instrument: [.12, 0, 0, .03, .1, .3, 0, 1.6], notes: "E5 . . . . . G5 . . . . . E5 . D5 . C5 . . . . . E5 . . . . . A4 . . . A4 . . . . . C5 . . . . . F5 . E5 . D5 . . . . . B4 . . . . . G4 . . ." },
] };
const sound = createSound({ saveKey: "glimmer-dig-sound-v1", music: SONG, effects: {
  start: [, , 392, .02, .1, .3, 1, 1.4, , , 392, .08, .1],
  dig: [.7, , 220, , .02, .04, 4, 2, , , , , , .5, , .1],
  break: [1, , 160, .01, .04, .14, 4, 1.6, -8],
  place: [.8, , 300, .01, .02, .08, 1, 1.6, -4],
  glimmer: [, , 1046, .01, .1, .3, 0, 1.6, , , 523, .06, .06],
  jump: [.5, , 260, .01, .03, .08, 1, 1.4, 6],
  win: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });

// ---- the view ----
const container = document.getElementById("game");
if (!document.createElement("canvas").getContext("webgl2")) document.getElementById("no-webgl").hidden = false;
const view = createView(container, { fov: 72, near: 0.05, far: 160 });
const { scene, camera } = view;
scene.background = new THREE.Color(SKY);
scene.add(camera);
const input = createInput(view.renderer.domElement, { wantLock: () => loop?.screen === "playing", onUnlock: () => { if (loop?.screen === "playing" && lockedOnce) loop.setScreen("paused"); } });
let lockedOnce = false;
document.addEventListener("pointerlockchange", () => { if (document.pointerLockElement) lockedOnce = true; });
const touch = createTouch(view.renderer.domElement, input);
addEventListener("pointerdown", (e) => { if (e.pointerType === "touch") document.body.classList.add("touch"); }, true);

// A 4 x 4 atlas of 16 px tiles, painted from code with a seeded random (the "Pixel blocks" look).
function paintAtlas() {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d"), rnd = mulberry32(99);
  const hex = (n) => `#${n.toString(16).padStart(6, "0")}`;
  const shade = (n, k) => { const r = Math.min(255, ((n >> 16) & 255) * k) | 0, gg = Math.min(255, ((n >> 8) & 255) * k) | 0, b = Math.min(255, (n & 255) * k) | 0; return `rgb(${r},${gg},${b})`; };
  const speckle = (ox, oy, base, spread) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { g.fillStyle = shade(base, 1 - spread / 2 + rnd() * spread); g.fillRect(ox + x, oy + y, 1, 1); } };
  const tile = (t) => [(t % 4) * 16, Math.floor(t / 4) * 16];
  let [x, y] = tile(0); speckle(x, y, 0x6fb64a, 0.3);
  [x, y] = tile(1); speckle(x, y, 0x8a6a45, 0.3); for (let i = 0; i < 16; i++) { g.fillStyle = shade(0x6fb64a, 0.85 + rnd() * 0.3); g.fillRect(x + i, y, 1, 3 + Math.floor(rnd() * 3)); }
  [x, y] = tile(2); speckle(x, y, 0x8a6a45, 0.35);
  [x, y] = tile(3); speckle(x, y, 0x8e9399, 0.25); g.fillStyle = shade(0x8e9399, 0.7); for (let i = 0; i < 6; i++) g.fillRect(x + Math.floor(rnd() * 14), y + Math.floor(rnd() * 15), 3, 1);
  [x, y] = tile(4); speckle(x, y, 0xe0cf94, 0.15);
  [x, y] = tile(5); for (let i = 0; i < 16; i++) { g.fillStyle = shade(0x7a5634, i % 4 === 0 ? 0.75 : 0.95 + rnd() * 0.15); g.fillRect(x + i, y, 1, 16); }
  [x, y] = tile(6); speckle(x, y, 0xb08c5a, 0.1); g.strokeStyle = shade(0x7a5634, 1); g.strokeRect(x + 2.5, y + 2.5, 11, 11); g.strokeRect(x + 5.5, y + 5.5, 5, 5);
  [x, y] = tile(7); speckle(x, y, 0x3f8f3a, 0.45);
  [x, y] = tile(8); speckle(x, y, 0x8e9399, 0.2); g.fillStyle = hex(0x5ff2ff); for (const [a, b] of [[3, 4], [9, 2], [6, 9], [11, 11], [2, 12]]) { g.fillRect(x + a, y + b, 3, 3); g.fillStyle = hex(0xd8fdff); g.fillRect(x + a, y + b, 1, 1); g.fillStyle = hex(0x5ff2ff); }
  [x, y] = tile(9); speckle(x, y, 0xc49a5a, 0.12); g.fillStyle = shade(0xc49a5a, 0.7); for (const r of [0, 4, 8, 12]) g.fillRect(x, y + r, 16, 1);
  [x, y] = tile(10); speckle(x, y, 0x3a3d42, 0.6);
  const tex = new THREE.CanvasTexture(c);
  tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.generateMipmaps = false; tex.flipY = false; tex.colorSpace = THREE.NoColorSpace;
  return tex;
}
const rgb = (n) => [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
const material = new THREE.ShaderMaterial({
  uniforms: {
    atlas: { value: paintAtlas() }, pixel: { value: look === "voxel" ? 1 : 0 }, colors: { value: TILE_COLORS.flatMap(rgb) },
    sunDir: { value: new THREE.Vector3(0.45, 0.8, 0.35).normalize() }, fogColor: { value: new THREE.Vector3(...rgb(SKY)) },
    fogNear: { value: (VIEW_R - 0.5) * CS * 0.75 }, fogFar: { value: (VIEW_R + 0.5) * CS },
  },
  vertexShader: `
    attribute float tile;
    varying vec3 vWorld; varying vec3 vNormal; varying float vTile; varying float vDepth;
    void main() {
      vec4 w = modelMatrix * vec4(position, 1.0);
      vWorld = w.xyz; vNormal = normal; vTile = tile;
      vec4 mv = viewMatrix * w; vDepth = -mv.z;
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: `
    uniform sampler2D atlas; uniform float pixel; uniform vec3 colors[${TILES}]; uniform vec3 sunDir;
    uniform vec3 fogColor; uniform float fogNear; uniform float fogFar;
    varying vec3 vWorld; varying vec3 vNormal; varying float vTile; varying float vDepth;
    float hash(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
    void main() {
      vec3 n = vNormal, a = abs(n);
      vec2 uv = a.y > 0.5 ? vWorld.xz : (a.x > 0.5 ? vec2(vWorld.z * n.x, vWorld.y) : vec2(-vWorld.x * n.z, vWorld.y));
      vec2 f = clamp(fract(uv), 0.002, 0.998);
      int t = int(vTile + 0.5);
      vec3 cell = floor(vWorld - n * 0.5);
      vec3 base = pixel > 0.5 ? texture2D(atlas, (vec2(mod(vTile, 4.0), floor(vTile / 4.0)) + vec2(f.x, 1.0 - f.y)) / 4.0).rgb
                              : colors[t] * (0.9 + 0.2 * hash(cell));
      float side = a.y > 0.5 ? (n.y > 0.0 ? 1.0 : 0.55) : (a.x > 0.5 ? 0.82 : 0.7);
      vec3 lit = base * (0.5 * side + 0.62 * max(dot(n, sunDir), 0.0));
      if (t == 8) lit = base * 1.15;                       // glimmer glows
      gl_FragColor = vec4(mix(lit, fogColor, smoothstep(fogNear, fogFar, vDepth)), 1.0);
    }`,
});

// ---- the world and you ----
let world, me, inv, sel, crystals, score, timeLeft, won, dig, stats, lastEdit, banner, saveAt = 0, dirty = false;
let frames = 0, ready = false;
const meshes = new Map(), queue = new Set();
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const r2 = (v) => +v.toFixed(2);
const say = (text, t = 2.2) => { banner = { text, t }; };

function loadBuild() {
  const s = readJSON(WORLD_SAVE);
  return s && s.v === 1 ? s : null;
}
function saveBuild() {
  if (mode !== "build" || !world) return;
  try {
    localStorage.setItem(WORLD_SAVE, JSON.stringify({ v: 1, edits: [...world.edits], inv, at: { x: me.x, y: me.y, z: me.z, yaw: me.yaw }, lastEdit }));
    dirty = false;
  } catch { say("Could not save: the browser's storage is full or off"); }
}
addEventListener("pagehide", saveBuild);
document.addEventListener("visibilitychange", () => { if (document.hidden) saveBuild(); });

function startRun() {
  for (const [, m] of meshes) { scene.remove(m); m.geometry.dispose(); }
  meshes.clear(); queue.clear();
  const saved = mode === "build" ? loadBuild() : null;
  world = createWorld(SEEDS[mode], new Map(saved?.edits ?? []));
  const at = saved?.at ?? spawnPoint(world);
  me = { x: at.x, y: at.y, z: at.z, vx: 0, vy: 0, vz: 0, yaw: saved?.at?.yaw ?? 0, pitch: 0, onGround: false, turnHeld: 0, pitchHeld: 0 };
  inv = { ...KIT, ...(saved?.inv ?? {}) };
  sel = 0; crystals = 0; score = 0; timeLeft = LENGTH[mode]; won = false; dig = null; banner = { text: "", t: 0 };
  lastEdit = saved?.lastEdit ?? null;
  stats = { dug: 0, placed: 0, jumps: 0, distance: 0, stuck: 0, deepest: me.y };
  stream(true);
}

const loop = createLoop({
  saveKey: SAVE,
  onScreen(screen) {
    sound.scene(screen);
    document.body.classList.toggle("playing", screen === "playing");
    if (screen !== "playing") { input.release(); touch.clear(); saveBuild(); }
  },
  onStart() { input.reset(); startRun(); sound.play("start"); say(mode === "hunt" ? `Dig out ${GOAL} glimmers: follow the signal` : "Your world: everything you dig or build is saved", 3); },
});

// ---- the rules ----
const solid = (x, y, z) => world.get(Math.floor(x), Math.floor(y), Math.floor(z)) !== B.AIR;
// Does your box at (px, py, pz) overlap a block? (inset > 0 shrinks it: the "inside a block" measure for the checks)
function boxHits(px, py, pz, inset = 0) {
  const r = HALF - inset;
  for (let x = Math.floor(px - r); x <= Math.floor(px + r - 1e-6); x++)
    for (let y = Math.floor(py + inset); y <= Math.floor(py + TALL - inset - 1e-6); y++)
      for (let z = Math.floor(pz - r); z <= Math.floor(pz + r - 1e-6); z++) if (world.get(x, y, z) !== B.AIR) return true;
  return false;
}
// Move one axis at a time; stop at the first block face. Returns true when that axis was blocked.
function moveAxis(axis, d) {
  if (!d) return false;
  me[axis] += d;
  if (!boxHits(me.x, me.y, me.z)) return false;
  if (axis === "y") me.y = d < 0 ? Math.floor(me.y) + 1 : Math.floor(me.y + TALL) - TALL - 1e-4;
  else me[axis] = d > 0 ? Math.floor(me[axis] + HALF) - HALF - 1e-4 : Math.floor(me[axis] - HALF) + 1 + HALF + 1e-4;
  return true;
}
// The block under the crosshair (voxel walk from the eye), and the face it was entered through.
function aim() {
  const dx = -Math.sin(me.yaw) * Math.cos(me.pitch), dy = Math.sin(me.pitch), dz = -Math.cos(me.yaw) * Math.cos(me.pitch);
  let x = Math.floor(me.x), y = Math.floor(me.y + EYE), z = Math.floor(me.z);
  const sx = Math.sign(dx), sy = Math.sign(dy), sz = Math.sign(dz);
  const tdx = dx ? Math.abs(1 / dx) : Infinity, tdy = dy ? Math.abs(1 / dy) : Infinity, tdz = dz ? Math.abs(1 / dz) : Infinity;
  const ox = me.x, oy = me.y + EYE, oz = me.z;
  let tx = dx > 0 ? (x + 1 - ox) / dx : dx < 0 ? (ox - x) / -dx : Infinity;
  let ty = dy > 0 ? (y + 1 - oy) / dy : dy < 0 ? (oy - y) / -dy : Infinity;
  let tz = dz > 0 ? (z + 1 - oz) / dz : dz < 0 ? (oz - z) / -dz : Infinity;
  let n = [0, 0, 0], t = 0;
  while (t <= REACH) {
    const id = world.get(x, y, z);
    if (id !== B.AIR && t > 0) return { x, y, z, id, nx: n[0], ny: n[1], nz: n[2], dist: t };
    if (tx < ty && tx < tz) { x += sx; t = tx; tx += tdx; n = [-sx, 0, 0]; }
    else if (ty < tz) { y += sy; t = ty; ty += tdy; n = [0, -sy, 0]; }
    else { z += sz; t = tz; tz += tdz; n = [0, 0, -sz]; }
  }
  return null;
}
function edit(x, y, z, id) {
  world.set(x, y, z, id);
  lastEdit = { x, y, z, id };
  dirty = true;
  // Re-mesh this chunk now, and a neighbour when the block is on the edge.
  const cx = Math.floor(x / CS), cz = Math.floor(z / CS), lx = x - cx * CS, lz = z - cz * CS;
  const redo = [[cx, cz]];
  if (lx === 0) redo.push([cx - 1, cz]); if (lx === CS - 1) redo.push([cx + 1, cz]);
  if (lz === 0) redo.push([cx, cz - 1]); if (lz === CS - 1) redo.push([cx, cz + 1]);
  for (const [a, b] of redo) if (meshes.has(`${a},${b}`)) buildMesh(a, b);
}

function step(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  banner.t = Math.max(0, banner.t - dt);
  // Looking: mouse or finger, or Q / E to turn and R / F to look up and down (slow at first, for fine aim).
  const lk = input.look(), scale = document.pointerLockElement ? MOUSE : TOUCH_LOOK;
  const turn = (input.any("KeyQ") ? 1 : 0) - (input.any("KeyE") ? 1 : 0), tilt = (input.any("KeyR") ? 1 : 0) - (input.any("KeyF") ? 1 : 0);
  // The key-turn speed ramps up while one direction is held, and starts slow again when the direction changes.
  me.turnHeld = turn && turn === me.turnDir ? me.turnHeld + dt : 0; me.pitchHeld = tilt && tilt === me.tiltDir ? me.pitchHeld + dt : 0;
  me.turnDir = turn; me.tiltDir = tilt;
  me.yaw = wrap(me.yaw - lk.x * scale + turn * TURN_KEYS * Math.min(1, 0.3 + me.turnHeld * 4) * dt);
  me.pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, me.pitch - lk.y * scale + tilt * PITCH_KEYS * Math.min(1, 0.3 + me.pitchHeld * 4) * dt));
  // Walking, relative to where you look; jumping; gravity.
  const fwd = (input.any("KeyW", "ArrowUp") ? 1 : 0) - (input.any("KeyS", "ArrowDown") ? 1 : 0) - touch.stick.y;
  const side = (input.any("KeyD", "ArrowRight") ? 1 : 0) - (input.any("KeyA", "ArrowLeft") ? 1 : 0) + touch.stick.x;
  const len = Math.max(1, Math.hypot(fwd, side)), speed = input.any("ShiftLeft", "ShiftRight") ? SPRINT : WALK;
  const s = Math.sin(me.yaw), c = Math.cos(me.yaw);
  const tx = ((-s * fwd + c * side) / len) * speed, tz = ((-c * fwd - s * side) / len) * speed;
  const k = Math.min(1, (me.onGround ? 20 : 6) * dt);
  me.vx += (tx - me.vx) * k; me.vz += (tz - me.vz) * k;
  if (me.onGround && input.any("Space")) { me.vy = JUMP; me.onGround = false; stats.jumps++; sound.play("jump"); }
  me.vy = Math.max(-MAX_FALL, me.vy - GRAVITY * dt);
  const ox = me.x, oz = me.z;
  const bx = moveAxis("x", me.vx * dt), bz = moveAxis("z", me.vz * dt);
  // Auto-jump: walking into a one-block step climbs it (as on a phone, where there is no spare thumb).
  if ((bx || bz) && me.onGround && Math.hypot(tx, tz) > 0.5) {
    const ax = me.x + Math.sign(me.vx) * (HALF + 0.3) * (bx ? 1 : 0), az = me.z + Math.sign(me.vz) * (HALF + 0.3) * (bz ? 1 : 0);
    if (!solid(ax, me.y + 1.01, az) && !solid(ax, me.y + 2.01, az) && !solid(me.x, me.y + 2.01, me.z)) { me.vy = JUMP; stats.jumps++; }
  }
  me.onGround = false;
  if (moveAxis("y", me.vy * dt)) { if (me.vy < 0) me.onGround = true; me.vy = 0; }
  stats.distance += Math.hypot(me.x - ox, me.z - oz);
  stats.deepest = Math.min(stats.deepest, me.y);
  if (boxHits(me.x, me.y, me.z, 0.02)) { stats.stuck++; stats.stuckAt ??= { x: r2(me.x), y: r2(me.y), z: r2(me.z), vy: r2(me.vy), placed: stats.placed, dug: stats.dug }; }
  // The hotbar.
  for (let i = 0; i < HOTBAR.length; i++) if (input.take(`Digit${i + 1}`)) sel = i;
  if (input.take("KeyB")) sel = (sel + 1) % HOTBAR.length;
  // Digging: hold on a block until it breaks (harder blocks take longer). Placing: put the chosen block on a face.
  const hit = aim();
  if (hit && input.any("KeyJ", "Mouse0")) {
    if (!dig || dig.x !== hit.x || dig.y !== hit.y || dig.z !== hit.z) dig = { x: hit.x, y: hit.y, z: hit.z, t: 0, tick: 0 };
    dig.t += dt;
    if ((dig.tick -= dt) <= 0) { dig.tick = 0.22; sound.play("dig"); }
    if (dig.t >= HARD[hit.id]) {
      edit(hit.x, hit.y, hit.z, B.AIR);
      stats.dug++;
      puff(hit, hit.id);
      if (hit.id === B.CRYSTAL) {
        crystals++; score += 100; sound.play("glimmer"); say(`Glimmer ${crystals} of ${GOAL}`, 1.4);
        if (mode === "hunt" && crystals >= GOAL) {
          won = true; score += Math.round(timeLeft) * 5; sound.play("win");
          return loop.end(score, `${GOAL} glimmers`, `Dug out with ${Math.round(timeLeft)} s to spare. Score ${score}.`);
        }
      } else { sound.play("break"); if (DROPS[hit.id]) inv[DROPS[hit.id]] = (inv[DROPS[hit.id]] ?? 0) + 1; }
      dig = null;
    }
  } else dig = null;
  if (hit && input.take("KeyK", "Mouse2")) {
    const id = HOTBAR[sel], x = hit.x + hit.nx, y = hit.y + hit.ny, z = hit.z + hit.nz;
    const inside = x + 1 > me.x - HALF && x < me.x + HALF && z + 1 > me.z - HALF && z < me.z + HALF && y + 1 > me.y && y < me.y + TALL;
    if ((inv[id] ?? 0) > 0 && world.get(x, y, z) === B.AIR && !inside && y >= 1 && y < H) {
      edit(x, y, z, id); inv[id]--; stats.placed++; if (mode === "build") score++; sound.play("place");
    }
  }
  if (mode === "build" && dirty && performance.now() > saveAt) { saveBuild(); saveAt = performance.now() + 3000; }
  if (timeLeft === 0) {
    sound.play("over");
    if (mode === "hunt") return loop.end(score, "Time's up", `You dug out ${crystals} of ${GOAL} glimmers. Score ${score}.`);
    saveBuild(); won = true;
    return loop.end(score, "Day's end", `Your world is saved: ${world.edits.size} changes. You placed ${stats.placed} blocks today.`);
  }
}

// ---- streaming: chunk data and meshes near you, built a few at a time ----
function buildMesh(cx, cz) {
  const m = meshChunk(chunkReader(world, cx, cz));
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(m.positions, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(m.normals, 3));
  g.setAttribute("tile", new THREE.BufferAttribute(m.tiles, 1));
  g.setIndex(new THREE.BufferAttribute(m.indices, 1));
  g.computeBoundingSphere();
  const key = `${cx},${cz}`, old = meshes.get(key);
  if (old) { old.geometry.dispose(); old.geometry = g; return; }
  const mesh = new THREE.Mesh(g, material);
  mesh.position.set(cx * CS, 0, cz * CS);
  scene.add(mesh);
  meshes.set(key, mesh);
}
function stream(all) {
  const cx = Math.floor(me.x / CS), cz = Math.floor(me.z / CS);
  for (const [key, m] of meshes) {
    const [a, b] = key.split(",").map(Number);
    if (Math.abs(a - cx) > VIEW_R + 1 || Math.abs(b - cz) > VIEW_R + 1) { scene.remove(m); m.geometry.dispose(); meshes.delete(key); }
  }
  world.forget(cx, cz, VIEW_R + 3);
  const want = [];
  for (let a = -VIEW_R; a <= VIEW_R; a++) for (let b = -VIEW_R; b <= VIEW_R; b++) if (!meshes.has(`${cx + a},${cz + b}`)) want.push([cx + a, cz + b, a * a + b * b]);
  want.sort((p, q) => p[2] - q[2]);
  queue.clear();
  for (const w of want) queue.add(`${w[0]},${w[1]}`);
  const t0 = performance.now();
  for (const [a, b, d] of want) {
    if (!all && performance.now() - t0 > BUDGET_MS) break;
    if (all && d > 1) break;                     // at the start: your chunk and its four sides; the rest a few a frame
    buildMesh(a, b);
    queue.delete(`${a},${b}`);
  }
}

// ---- drawing: the highlight, bits, the block in your hand ----
const highlight = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(1.004, 1.004, 1.004)), new THREE.LineBasicMaterial({ color: 0x111111 }));
scene.add(highlight);
const crack = new THREE.Mesh(new THREE.BoxGeometry(1.01, 1.01, 1.01), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0, depthWrite: false }));
scene.add(crack);
const bits = Array.from({ length: 30 }, () => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.12, 0.12), new THREE.MeshBasicMaterial({ color: 0xffffff }));
  m.visible = false; m.userData = { t: 0, v: new THREE.Vector3() }; scene.add(m); return m;
});
let bitAt = 0;
const bitRnd = mulberry32(5);
function puff(at, id) {
  const color = TILE_COLORS[[0, 0, 2, 3, 4, 5, 7, 8, 9, 10][id]] ?? 0xffffff;
  for (let i = 0; i < (REDUCED_MOTION ? 2 : 8); i++) {
    const b = bits[bitAt++ % bits.length];
    b.position.set(at.x + 0.5, at.y + 0.5, at.z + 0.5); b.material.color.setHex(color); b.visible = true;
    b.userData.t = 0.5; b.userData.v.set((bitRnd() - 0.5) * 4, bitRnd() * 4, (bitRnd() - 0.5) * 4);
  }
}
const handMats = HOTBAR.map((id) => new THREE.MeshLambertMaterial({ color: TILE_COLORS[[0, 0, 2, 3, 4, 5, 7, 8, 9, 10][id]] }));
const hand = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.12, 0.12), handMats[0]);
hand.position.set(0.3, -0.24, -0.5);
camera.add(hand);
scene.add(new THREE.HemisphereLight(0xffffff, 0x666666, 2.5));
warmUp(view.renderer, scene, camera);                     // build every shader now (hidden bits too), not mid-play

const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
function nearest(n = 6) {
  const cx = Math.floor(me.x / CS), cz = Math.floor(me.z / CS), out = [];
  for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
    const c = world.chunks.get(`${cx + a},${cz + b}`);
    if (c) for (const k of c.crystals) out.push({ ...k, d: Math.hypot(k.x + 0.5 - me.x, k.y + 0.5 - me.y - 1, k.z + 0.5 - me.z) });
  }
  return out.sort((p, q) => p.d - q.d).slice(0, n);
}
let hotbarShown = "";
function draw(dt, now) {
  if (loop.screen === "playing") stream(false);
  const playing = loop.screen === "playing" || loop.screen === "paused";
  if (playing) { camera.position.set(me.x, me.y + EYE, me.z); camera.rotation.set(me.pitch, me.yaw, 0); }
  else {
    const t = now / 1000 * (REDUCED_MOTION ? 0 : 0.05);
    camera.position.set(me.x + Math.sin(t) * 26, me.y + 16, me.z + Math.cos(t) * 26);
    camera.lookAt(me.x, me.y, me.z);
  }
  hand.visible = playing;
  hand.material = handMats[sel];
  hand.rotation.y = 0.6; hand.rotation.x = dig && !REDUCED_MOTION ? Math.sin(now / 60) * 0.25 : 0.2;
  const hit = playing ? aim() : null;
  highlight.visible = !!hit;
  if (hit) highlight.position.set(hit.x + 0.5, hit.y + 0.5, hit.z + 0.5);
  crack.visible = !!(hit && dig);
  if (crack.visible) { crack.position.copy(highlight.position); crack.material.opacity = Math.min(0.6, (dig.t / HARD[hit.id]) * 0.6); }
  for (const b of bits) if (b.visible) {
    const u = b.userData;
    if ((u.t -= dt) <= 0) { b.visible = false; continue; }
    u.v.y -= 12 * dt; b.position.addScaledVector(u.v, dt);
  }
  // HUD.
  hud("goal", mode === "hunt" ? `Glimmer ${crystals} / ${GOAL}` : `Placed ${stats.placed}`);
  hud("clock", clock(timeLeft));
  hud("score", `Score ${score}`);
  hud("best", `Best ${loop.best}`);
  const near = mode === "hunt" ? nearest(1)[0] : null;
  hud("signal", near ? `Signal ${Math.round(near.d)} m${near.y < me.y - 1 ? " below" : near.y > me.y + 2 ? " above" : ""}` : "");
  if (near) $("arrow").style.transform = `rotate(${-wrap(Math.atan2(-(near.x + 0.5 - me.x), -(near.z + 0.5 - me.z)) - me.yaw)}rad)`;
  $("arrow").hidden = !near;
  const bar = HOTBAR.map((id, i) => `${i === sel ? "▸" : ""}${i + 1} ${NAMES[id]} ${inv[id] ?? 0}`).join("  ");
  if (bar !== hotbarShown) { hud("hotbar", bar); hotbarShown = bar; }
  hud("banner", banner.t > 0 ? banner.text : "");
}

// ---- mode and look buttons ----
function showChoices() {
  for (const b of document.querySelectorAll('button[data-action="mode"]')) b.textContent = `Mode: ${MODES[mode]}`;
  for (const b of document.querySelectorAll('button[data-action="look"]')) b.textContent = `Look: ${LOOKS[look]}`;
}
document.addEventListener("click", (e) => {
  const a = e.target.closest("button[data-action]")?.dataset.action;
  if (a === "mode") { const k = Object.keys(MODES); mode = k[(k.indexOf(mode) + 1) % k.length]; keepSettings(); showChoices(); startRun(); }
  if (a === "look") { const k = Object.keys(LOOKS); look = k[(k.indexOf(look) + 1) % k.length]; keepSettings(); showChoices(); material.uniforms.pixel.value = look === "voxel" ? 1 : 0; }
});
showChoices();
startRun();

// ---- the frame loop: fixed-step rules, then drawing ----
let last = performance.now(), acc = 0, steps = 0;   // steps: fixed rule steps run so far (the checks wait in game time)
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  view.guard(dt);
  if (loop.screen === "playing") {
    acc += Math.min(dt, 0.25);
    while (acc >= STEP && loop.screen === "playing") { globalThis.ghostBot?.(); step(STEP); steps++; acc -= STEP; } // ghostBot: the test bot, if one is attached
  } else { acc = 0; input.look(); if (meshes.size < (2 * VIEW_R + 1) ** 2) stream(false); }
  draw(loop.screen === "playing" ? dt : 0, now);
  view.render();
  frames++;
  ready = true;
}
requestAnimationFrame(frame);

// Read-only debug output for the checks, the bot (tests/bots/voxel.js) and the Ghost Screenshots play test.
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get mode() { return mode; }, get look() { return look; }, get saveKey() { return SAVE; }, get worldKey() { return WORLD_SAVE; },
  get timeLeft() { return r2(timeLeft); }, get won() { return won; }, get crystals() { return crystals; }, get goal() { return GOAL; },
  get player() { return { x: r2(me.x), y: r2(me.y), z: r2(me.z), yaw: r2(me.yaw), pitch: r2(me.pitch), onGround: me.onGround, vy: r2(me.vy) }; },
  get aim() { const h = aim(); return h ? { x: h.x, y: h.y, z: h.z, id: h.id, name: NAMES[h.id], face: [h.nx, h.ny, h.nz], dist: r2(h.dist) } : null; },
  get inventory() { return Object.fromEntries(Object.entries(inv).map(([id, n]) => [NAMES[id], n])); }, get selected() { return NAMES[HOTBAR[sel]]; },
  get near() { return nearest(8).map((k) => ({ x: k.x, y: k.y, z: k.z, d: r2(k.d) })); },
  get edits() { return world.edits.size; }, get lastEdit() { return lastEdit ? { ...lastEdit, now: world.get(lastEdit.x, lastEdit.y, lastEdit.z) } : null; },
  get chunks() { return meshes.size; }, get pending() { return queue.size; }, get stats() { return { ...stats, distance: Math.round(stats.distance), deepest: r2(stats.deepest) }; },
  get frames() { return frames; }, get steps() { return steps; }, get ready() { return ready; }, get pixelRatio() { return view.ratio; }, get softwareGpu() { return view.software; },
  get draws() { return view.renderer.info.render.calls; }, get programs() { return view.renderer.info.programs?.length ?? 0; }, get triangles() { return view.renderer.info.render.triangles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
