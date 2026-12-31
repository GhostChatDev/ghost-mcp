// Courier City: an open-world city starter (three.js draws; the rules below run at a fixed 1/60 s).
// An endless, seeded grid city streamed in blocks around you. Walk, take a car (yours, or anyone's: that draws
// attention), and run courier jobs against the clock. Traffic keeps to its lanes and turns at crossings, people
// walk the pavements and jump clear, police come when your heat rises and bust you if you stop. Day turns to night.
// Two looks: low-poly and voxel. Follows the game loop contract (src/loop.js) and has sound (src/sound.js).
// The city's layout is plain data in src/city.js (the checks test it without a browser).
import * as THREE from "three";
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createView, createInput, createTouch, figure, buildBoxes, flatMaterial, LOOKS, mulberry32 } from "./kit.js";
import { BLOCK, ROAD_HALF, SIDEWALK, LANE, WALK_LINE, layout, chunkOf, pushOut, laneSpot, route, onRoad, START, START_CAR } from "./city.js";

// ---- tuning (metres, seconds) ----
const WALK = 4.6, SPRINT = 7.5, ENTER_RANGE = 4, BODY = 0.35, CAM_TURN = 2.2, MOUSE = 0.003, TOUCH_LOOK = 0.006;
const CAR = { accel: 13, brake: 26, reverse: 7, max: 30, roll: 0.5, drag: 0.004, grip: 9, drift: 1.6, wheelbase: 2.6, steer: 0.55, steerRate: 3.5, r: 1.05, half: 1.15 };
const TRAFFIC = { count: 10, speed: [9, 13], gap: 9, near: 50, far: 160 };
const PEOPLE = { count: 12, speed: [1.1, 1.6], near: 20, far: 110 };
const POLICE = { speed: 25, bustRange: 6, bustTime: 2, calm: 9, spawn: [70, 100] };
const JOB = { pickup: [110, 200], deliver: [170, 300], pace: 11, spare: 25, reward: 200, perSecond: 10, radius: 6.5 };
const VIEW_CHUNKS = 2, DAY_S = 300, LIVES = 3, FINE = 250;
const SHIFT = ROUND ?? 600, STEP = 1 / 60, SEED = 11;
const query = new URLSearchParams(location.search);
const START_HEAT = Math.min(3, Math.max(0, Number(query.get("wanted")) || 0));          // ?wanted=N: start with N stars (try the chase)
const START_TIME = Number.isFinite(parseFloat(query.get("time"))) ? ((parseFloat(query.get("time")) % 1) + 1) % 1 : 0.3;   // ?time=0.8: start at night
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PALETTE = {
  "low-poly": { road: 0x3b3f45, walk: 0xa8a59c, plaza: 0xc8bfa9, grass: 0x6f9e58, dash: 0xe9e4d4, trunk: 0x6b4a32, leaf: 0x4f8a3c, lamp: 0x50565e,
    buildings: [0xd9cbb0, 0xb7c4cf, 0xe6b89c, 0x9fb4a3, 0xcfd6dd, 0xc9a98b] },
  voxel: { road: 0x383c42, walk: 0x9c9a90, plaza: 0xbfb49b, grass: 0x5f9a48, dash: 0xeae4cf, trunk: 0x6b4a32, leaf: 0x3f8a34, lamp: 0x4b5058,
    buildings: [0xd4c29f, 0xa9bccc, 0xe2a98a, 0x93b096, 0xc5ced8, 0xc49c78] },
};
const CAR_COLORS = [0xc0392b, 0x2e86c1, 0xf1c40f, 0x27ae60, 0xecf0f1, 0x34495e, 0xe67e22, 0x8e44ad];
const PEOPLE_COLORS = [[0x3d6fb6, 0x2c3e50], [0xb6463d, 0x4a3b33], [0x5aa469, 0x2f3b2a], [0xe0b04c, 0x3b3b52], [0x9a6ac2, 0x2b2b2b], [0xf0efe9, 0x4f5d75]];
const SKIN = [0xe0b48f, 0xc68e64, 0x8d5a3b, 0xf1c9a5, 0xa8714d];

// ---- settings: the look, from the address (?look=) or the last choice ----
const SAVE = "courier-city-save-v1", SETTINGS = "courier-city-settings-v1";
let settings = {};
try { settings = JSON.parse(localStorage.getItem(SETTINGS) || "{}") || {}; } catch { settings = {}; }
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[settings.look] ? settings.look : "low-poly";
const keepSettings = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original 4-bar loop (easy groove, G major: G Em C D), one token per sixteenth ("." rests).
const SONG = { bpm: 112, tracks: [
  { instrument: [.5, 0, 0, .01, .12, .08, 1, .8], notes: "G2 . . G2 . . D3 . G2 . . . B2 . D3 . E2 . . E2 . . B2 . E2 . . . G2 . B2 . C2 . . C2 . . G2 . C3 . . . G2 . E2 . D2 . . D2 . . A2 . D3 . . . F#2 . A2 ." },
  { instrument: [.14, 0, 0, .01, .06, .12, 0, 1.5], notes: ". . B4 . D5 . . . B4 . . . G4 . . . . . G4 . B4 . . . G4 . . . E4 . . . . . E4 . G4 . . . C5 . . . E5 . . . . . F#4 . A4 . . . D5 . . . A4 . C5 ." },
  { instrument: [.07, 0, 0, 0, .005, .04, 4, 1], notes: "A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 . A7 ." },
] };
const sound = createSound({ saveKey: "courier-city-sound-v1", music: SONG, effects: {
  start: [, , 330, .02, .1, .3, 1, 1.4, , , 330, .08, .1],
  door: [.8, , 160, .01, .03, .08, 4, 1.4, -6],
  horn: [.6, , 330, .02, .18, .05, 2, .4, , , , , , , , , , .9],
  crash: [1.4, , 110, .01, .08, .35, 4, 2.4, -2, , , , , 1.2, , .4],
  knock: [1, , 200, .01, .05, .12, 4, 1.8, -8],
  pickup: [, , 880, .01, .06, .18, 1, 1.8, , , 660, .05],
  paid: [, , 523, .02, .2, .4, 1, 1.5, , , 262, .1, .1],
  late: [, , 300, .04, .2, .4, 1, .6, -2, , , , , , , , .1],
  heat: [.7, , 620, .05, .2, .2, 0, 1, , , -220, .1, .1],
  bust: [1.2, , 160, .04, .3, .4, 2, .7, -3, , , , , , , , .1],
  over: [, , 400, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });

// ---- the view ----
const container = document.getElementById("game");
if (!document.createElement("canvas").getContext("webgl2")) document.getElementById("no-webgl").hidden = false;
const view = createView(container, { fov: 65, far: 420 });
const { scene, camera } = view;
const hemi = new THREE.HemisphereLight(0xdfefff, 0x4e5a4a, 2);
const sun = new THREE.DirectionalLight(0xfff1dc, 2.4);
scene.add(hemi, sun, sun.target);
const input = createInput(view.renderer.domElement, { wantLock: () => loop?.screen === "playing", onUnlock: () => { if (loop?.screen === "playing" && lockedOnce) loop.setScreen("paused"); } });
let lockedOnce = false;
document.addEventListener("pointerlockchange", () => { if (document.pointerLockElement) lockedOnce = true; });
const touch = createTouch(view.renderer.domElement, input);
addEventListener("pointerdown", (e) => { if (e.pointerType === "touch") document.body.classList.add("touch"); }, true);

// ---- the world's moving parts ----
let rng = mulberry32(SEED);
let me, cars, people, chunks = new Map(), job, heat, calm, bustT, cash, lives, timeLeft, timeOfDay, won, stats, banner, camYaw, camLook;
let frames = 0, ready = false;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const fwdOf = (yaw) => ({ x: -Math.sin(yaw), z: -Math.cos(yaw) });
const yawTo = (a, x, z) => Math.atan2(-(x - a.x), -(z - a.z));
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const pick = (list) => list[Math.floor(rng() * list.length)];
const say = (text, t = 2.2) => { banner = { text, t }; };

function newCar(kind, at, yaw, color) {
  const car = { kind, x: at.x, z: at.z, yaw, shownYaw: yaw, vx: 0, vz: 0, speed: 0, steer: 0, color, stall: 0, wheel: 0, mesh: null,
    cruise: TRAFFIC.speed[0] + rng() * (TRAFFIC.speed[1] - TRAFFIC.speed[0]), plan: null, path: [], pathAt: -9 };
  car.mesh = carMesh(kind, color);
  scene.add(car.mesh.root);
  return car;
}
function dropCar(car) { scene.remove(car.mesh.root); cars.splice(cars.indexOf(car), 1); }
// A traffic car on a lane: axis "x" (an east-west road, number road = j) or "z" (north-south, road = i); dir ±1.
function setLane(car, s) {
  Object.assign(car, { axis: s.axis, road: s.road, dir: s.dir, pos: s.axis === "x" ? s.x : s.z, plan: null });
  placeOnLane(car);
  car.shownYaw = car.yaw;
}
function placeOnLane(car) {
  if (car.axis === "x") { car.x = car.pos; car.z = car.road * BLOCK + car.dir * LANE; car.yaw = car.dir > 0 ? -Math.PI / 2 : Math.PI / 2; }
  else { car.z = car.pos; car.x = car.road * BLOCK - car.dir * LANE; car.yaw = car.dir > 0 ? Math.PI : 0; }
}
function spotAround(min, max) {
  for (let k = 0; k < 20; k++) {
    const a = rng() * Math.PI * 2, d = min + rng() * (max - min);
    const s = laneSpot(me.x + Math.sin(a) * d, me.z + Math.cos(a) * d, rng);
    const dd = Math.hypot(s.x - me.x, s.z - me.z);
    if (dd >= min * 0.8 && dd <= max * 1.2 && !cars.some((c) => dist(c, s) < 12)) return s;
  }
  return laneSpot(me.x + min, me.z, rng);
}
function newPerson() {
  const [body, legs] = pick(PEOPLE_COLORS);
  const p = { fig: figure(look, { body, legs, skin: pick(SKIN), trim: 0x2b2f36 }), colors: { body, legs }, x: 0, z: 0, yaw: 0, s: 0, i: 0, j: 0, dir: 1,
    speed: PEOPLE.speed[0] + rng() * (PEOPLE.speed[1] - PEOPLE.speed[0]), off: 0, down: 0, vx: 0, vz: 0, fly: 0, flee: 0 };
  scene.add(p.fig.root);
  return p;
}
function placePerson(p) {
  for (let k = 0; k < 10; k++) {
    const a = rng() * Math.PI * 2, d = PEOPLE.near + rng() * 60;
    p.i = chunkOf(me.x + Math.sin(a) * d); p.j = chunkOf(me.z + Math.cos(a) * d);
    p.s = rng() * 4 * (BLOCK - 2 * WALK_LINE); p.dir = rng() < 0.5 ? 1 : -1; p.off = 0; p.down = 0; p.fly = 0;
    walkPos(p);
    if (dist(p, me) > PEOPLE.near) return;
  }
}
// People walk round their block on the pavement: s is the distance along it, off how far they stepped inward.
function walkPos(p) {
  const L = BLOCK - 2 * WALK_LINE, s = ((p.s % (4 * L)) + 4 * L) % (4 * L), side = Math.floor(s / L), u = s - side * L;
  const x0 = p.i * BLOCK + WALK_LINE, z0 = p.j * BLOCK + WALK_LINE, o = p.off;
  const pts = [[x0 + u, z0 + o, 1, 0], [x0 + L - o, z0 + u, 0, 1], [x0 + L - u, z0 + L - o, -1, 0], [x0 + o, z0 + L - u, 0, -1]][side];
  p.x = pts[0]; p.z = pts[1];
  p.yaw = Math.atan2(-pts[2] * p.dir, -pts[3] * p.dir);
}

function startRun() {
  rng = mulberry32(SEED);
  for (const c of cars ?? []) scene.remove(c.mesh.root);
  for (const p of people ?? []) scene.remove(p.fig.root);
  me = { x: START.x, z: START.z, yaw: START.yaw, vx: 0, vz: 0, walk: 0, car: null };
  cars = [];
  const van = newCar("mine", START_CAR, START_CAR.yaw, 0xf2b705);
  van.van = true;
  cars.push(van);
  for (let k = 0; k < TRAFFIC.count; k++) { const c = newCar("traffic", { x: 0, z: 0 }, 0, pick(CAR_COLORS)); cars.push(c); setLane(c, spotAround(TRAFFIC.near * 0.6, TRAFFIC.far * 0.7)); }
  people = Array.from({ length: PEOPLE.count }, () => { const p = newPerson(); placePerson(p); return p; });
  heat = START_HEAT; calm = 0; bustT = 0; cash = 0; lives = LIVES; timeLeft = SHIFT; timeOfDay = START_TIME; won = false;
  stats = { jobs: 0, late: 0, crashes: 0, knocked: 0, borrowed: 0, busts: 0, distance: 0, driven: 0, inside: 0, maxHeat: heat, police: 0, maxSpeed: 0 };
  banner = { text: "", t: 0 };
  camYaw = 0; camLook = 0;
  job = null;
  newJob(me);
}
function newJob(from) {
  const a = rng() * Math.PI * 2, d = JOB.pickup[0] + rng() * (JOB.pickup[1] - JOB.pickup[0]);
  const at = laneSpot(from.x + Math.sin(a) * d, from.z + Math.cos(a) * d, rng);
  job = { stage: "pickup", x: at.x, z: at.z, limit: null };
}
function routeLength(a, b) { let len = 0, p = a; for (const q of route(a, b)) { len += Math.abs(q.x - p.x) + Math.abs(q.z - p.z); p = q; } return len; }

const loop = createLoop({
  saveKey: SAVE,
  onScreen(screen) {
    sound.scene(screen);
    document.body.classList.toggle("playing", screen === "playing");
    if (screen !== "playing") { input.release(); touch.clear(); }
  },
  onStart() { input.reset(); startRun(); sound.play("start"); say("Take the van (E) and pick up the parcel", 3); },
});

// ---- the rules ----
function step(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  timeOfDay = (timeOfDay + dt / DAY_S) % 1;
  banner.t = Math.max(0, banner.t - dt);
  const look = input.look();
  const lookScale = document.pointerLockElement ? MOUSE : TOUCH_LOOK;
  camYaw = wrap(camYaw - look.x * lookScale + ((input.any("KeyZ") ? 1 : 0) - (input.any("KeyC") ? 1 : 0)) * CAM_TURN * dt);
  if (look.x || input.any("KeyZ", "KeyC")) camLook = 2.5;          // a car's camera swings back behind it after a while
  camLook = Math.max(0, camLook - dt);
  if (input.take("KeyH") && me.car) { sound.play("horn"); for (const p of people) if (dist(p, me.car) < 20) p.flee = 1.5; }
  const enter = input.take("KeyE", "KeyF");
  if (me.car) drive(me.car, dt, enter); else walk(dt, enter);
  traffic(dt);
  police(dt);
  walkers(dt);
  jobs(dt);
  wanted(dt);
  if (timeLeft === 0) { won = true; sound.play("over"); loop.end(cash, "Shift over", `You earned $${cash} from ${stats.jobs} ${stats.jobs === 1 ? "job" : "jobs"}.`); }
}

function walk(dt, enter) {
  const fwd = (input.any("KeyW", "ArrowUp") ? 1 : 0) - (input.any("KeyS", "ArrowDown") ? 1 : 0) - touch.stick.y;
  const side = (input.any("KeyD", "ArrowRight") ? 1 : 0) - (input.any("KeyA", "ArrowLeft") ? 1 : 0) + touch.stick.x;
  const len = Math.max(1, Math.hypot(fwd, side)), speed = input.any("ShiftLeft", "ShiftRight") ? SPRINT : WALK;
  const s = Math.sin(camYaw), c = Math.cos(camYaw);
  const tx = ((-s * fwd + c * side) / len) * speed, tz = ((-c * fwd - s * side) / len) * speed;
  const k = Math.min(1, 30 * dt);
  me.vx += (tx - me.vx) * k; me.vz += (tz - me.vz) * k;
  const ox = me.x, oz = me.z;
  me.x += me.vx * dt; me.z += me.vz * dt;
  pushOut(me, BODY);
  for (const car of cars) {                                         // cars are solid to walk into
    const f = fwdOf(car.yaw);
    for (const s of [1, 0, -1]) {
      const cx = car.x + f.x * CAR.half * s, cz = car.z + f.z * CAR.half * s, d = Math.hypot(me.x - cx, me.z - cz), r = CAR.r + BODY;
      if (d < r && d > 1e-3) { me.x += ((me.x - cx) / d) * (r - d); me.z += ((me.z - cz) / d) * (r - d); }
    }
  }
  me.walk = Math.hypot(me.x - ox, me.z - oz) / dt;
  stats.distance += me.walk * dt;
  if (me.walk > 0.3) me.yaw = Math.atan2(-me.vx, -me.vz);
  if (enter) {
    let best = null, bd = ENTER_RANGE;
    for (const car of cars) if (car.kind !== "police" && dist(me, car) < bd) { bd = dist(me, car); best = car; }
    if (best) getIn(best);
  }
}
function getIn(car) {
  if (car.kind === "traffic") {                     // its driver jumps out and runs: that gets noticed
    stats.borrowed++; addHeat(1, "Car taken: heat rising");
    const p = people.reduce((a, b) => (dist(b, me) > dist(a, me) ? b : a));
    Object.assign(p, { i: chunkOf(car.x), j: chunkOf(car.z), down: 0, fly: 0 });
    p.x = car.x + 2; p.z = car.z; p.flee = 3;
  }
  car.kind = "mine";
  car.speed = car.speed || 0;
  me.car = car;
  camLook = 0; camYaw = car.yaw;
  sound.play("door");
}
function getOut(car) {
  if (Math.abs(car.speed) > 4) return;
  car.kind = "loose";
  const side = { x: Math.cos(car.yaw), z: -Math.sin(car.yaw) };       // the driver's side is the left
  me.x = car.x - side.x * 1.8; me.z = car.z - side.z * 1.8; me.vx = me.vz = 0; me.yaw = car.yaw;
  pushOut(me, BODY);
  me.car = null;
  camYaw = car.yaw;
  sound.play("door");
}

// Arcade driving: throttle and brakes along the car, tyres that grip sideways (less with the handbrake), steering
// that tightens at low speed and relaxes at high speed.
function drive(car, dt, enter) {
  if (enter && Math.abs(car.speed) <= 4) return getOut(car);
  const throttle = Math.max(-1, Math.min(1, (input.any("KeyW", "ArrowUp") ? 1 : 0) - (input.any("KeyS", "ArrowDown") ? 1 : 0) - touch.stick.y));
  const steerIn = Math.max(-1, Math.min(1, (input.any("KeyA", "ArrowLeft") ? 1 : 0) - (input.any("KeyD", "ArrowRight") ? 1 : 0) - touch.stick.x));
  physics(car, dt, throttle, steerIn, input.any("Space"));
  stats.driven += Math.abs(car.speed) * dt;
  stats.distance += Math.abs(car.speed) * dt;
  stats.maxSpeed = Math.max(stats.maxSpeed, Math.abs(car.speed));
  me.x = car.x; me.z = car.z; me.yaw = car.yaw;
  if (!camLook) camYaw = wrap(camYaw + wrap(car.yaw - camYaw) * Math.min(1, 3 * dt));
}
function physics(car, dt, throttle, steerIn, handbrake) {
  const f = fwdOf(car.yaw), r = { x: Math.cos(car.yaw), z: -Math.sin(car.yaw) };
  let vf = car.vx * f.x + car.vz * f.z, vl = car.vx * r.x + car.vz * r.z;
  if (throttle > 0) vf += (vf < 0 ? CAR.brake : CAR.accel) * throttle * dt;
  else if (throttle < 0) vf += (vf > 0.5 ? CAR.brake : CAR.reverse) * throttle * dt;
  else vf -= Math.sign(vf) * Math.min(Math.abs(vf), CAR.roll * dt);
  vf -= vf * Math.abs(vf) * CAR.drag * dt;
  vf = Math.max(-CAR.reverse, Math.min(CAR.max, vf));
  if (handbrake) vf -= Math.sign(vf) * Math.min(Math.abs(vf), 8 * dt);
  const target = steerIn * CAR.steer / (1 + Math.abs(vf) / 18);
  car.steer += Math.sign(target - car.steer) * Math.min(Math.abs(target - car.steer), CAR.steerRate * dt);
  car.yaw = wrap(car.yaw + (vf / CAR.wheelbase) * Math.tan(car.steer) * dt);
  vl *= Math.exp(-(handbrake ? CAR.drift : CAR.grip) * dt);
  const f2 = fwdOf(car.yaw), r2 = { x: Math.cos(car.yaw), z: -Math.sin(car.yaw) };
  car.vx = f2.x * vf + r2.x * vl; car.vz = f2.z * vf + r2.z * vl;
  car.x += car.vx * dt; car.z += car.vz * dt;
  car.speed = vf;
  car.wheel += vf * dt / 0.38;
  collideCar(car);
}
// Two circles (front and back) against the buildings; then against the other cars and the people.
function collideCar(car) {
  const f = fwdOf(car.yaw);
  let hit = null;
  for (const s of [1, -1]) {
    const c = { x: car.x + f.x * CAR.half * s, z: car.z + f.z * CAR.half * s };
    const push = pushOut(c, CAR.r);
    if (push.x || push.z) { car.x += push.x; car.z += push.z; hit = push; }
  }
  if (hit) impact(car, hit, null);
  // Car against car: two circles each (front and back), so cars side by side in their lanes pass freely.
  for (const o of cars) {
    if (o === car || dist(car, o) > 6) continue;
    const fo = fwdOf(o.yaw);
    let best = null;
    for (const a of [1, -1]) for (const b of [1, -1]) {
      const ax = car.x + f.x * CAR.half * a, az = car.z + f.z * CAR.half * a, bx = o.x + fo.x * CAR.half * b, bz = o.z + fo.z * CAR.half * b;
      const d = Math.hypot(ax - bx, az - bz);
      if (d < CAR.r * 2 && (!best || d < best.d)) best = { d, nx: (ax - bx) / (d || 1), nz: (az - bz) / (d || 1) };
    }
    if (!best) continue;
    const p = CAR.r * 2 - best.d;
    car.x += best.nx * p * 0.7; car.z += best.nz * p * 0.7;
    if (o.kind === "traffic") o.stall = Math.max(o.stall, 3); else { o.x -= best.nx * p * 0.3; o.z -= best.nz * p * 0.3; }
    impact(car, { x: best.nx, z: best.nz }, o);
  }
  if (car === me.car && Math.abs(car.speed) > 4) for (const p of people) {
    if (p.down || dist(car, p) > 1.7) continue;
    p.down = 4; p.fly = 0.5; p.vx = car.vx * 0.6; p.vz = car.vz * 0.6;
    stats.knocked++; sound.play("knock"); addHeat(1, "Someone was hit: heat rising");
  }
  if (car === me.car && insideBuilding(car)) stats.inside++;
}
function impact(car, n, other) {
  const len = Math.hypot(n.x, n.z) || 1, nx = n.x / len, nz = n.z / len;
  const vn = car.vx * nx + car.vz * nz;
  if (vn >= 0) return;
  car.vx -= 1.3 * vn * nx; car.vz -= 1.3 * vn * nz;
  const f = fwdOf(car.yaw);
  car.speed = car.vx * f.x + car.vz * f.z;
  if (car !== me.car || -vn < 6) return;
  stats.crashes++; sound.play("crash");
  if (other?.kind === "police") addHeat(0.5);
  else if (other?.kind === "traffic" && -vn > 10) addHeat(0.25);
}
const insideBuilding = (p) => {
  const b = layout(chunkOf(p.x), chunkOf(p.z)).buildings;
  return b.some((s) => p.x > s.x + 0.2 && p.x < s.x + s.w - 0.2 && p.z > s.z + 0.2 && p.z < s.z + s.d - 0.2);
};

// Traffic: along the lanes, a gap to the car in front, a choice at every crossing (straight, left or right).
function traffic(dt) {
  for (const car of cars) {
    if (car.kind !== "traffic") continue;
    if (dist(car, me) > TRAFFIC.far) { setLane(car, spotAround(TRAFFIC.near, TRAFFIC.far * 0.75)); car.stall = 0; car.speed = car.cruise; continue; }
    if (car.stall > 0) { car.stall -= dt; car.speed = 0; continue; }
    let want = car.cruise;
    for (const o of [...cars, me]) {
      if (o === car || (o === me && me.car)) continue;
      const ahead = car.axis === "x" ? (o.x - car.x) * car.dir : (o.z - car.z) * car.dir;
      const side = car.axis === "x" ? Math.abs(o.z - car.z) : Math.abs(o.x - car.x);
      if (ahead > 0 && ahead < TRAFFIC.gap + 8 && side < 2.2) want = Math.min(want, ahead < 6 ? 0 : car.cruise * (ahead - 6) / (TRAFFIC.gap + 2));
    }
    car.speed += Math.sign(want - car.speed) * Math.min(Math.abs(want - car.speed), (want < car.speed ? 14 : 5) * dt);
    car.pos += car.dir * car.speed * dt;
    // The next crossing ahead: decide what to do there, then turn onto the new lane where it meets this one.
    if (!car.plan) {
      const k = car.dir > 0 ? Math.floor((car.pos + 3) / BLOCK) + 1 : Math.ceil((car.pos - 3) / BLOCK) - 1;
      if (Math.abs(k * BLOCK - car.pos) < 18) {
        const roll = rng(), turn = roll < 0.6 ? 0 : roll < 0.8 ? 1 : -1;      // 1 right, -1 left
        let newDir = 0, at = k * BLOCK;
        if (turn) {
          newDir = car.axis === "x" ? (turn > 0 ? car.dir : -car.dir) : (turn > 0 ? -car.dir : car.dir);
          at = car.axis === "x" ? k * BLOCK - newDir * LANE : k * BLOCK + newDir * LANE;
        }
        car.plan = { k, turn, newDir, at };
      }
    }
    if (car.plan && (car.pos - car.plan.at) * car.dir >= 0) {
      const { k, turn, newDir } = car.plan;
      if (turn) {
        const lateral = car.axis === "x" ? car.z : car.x;
        Object.assign(car, { axis: car.axis === "x" ? "z" : "x", road: k, dir: newDir, pos: lateral });
      }
      car.plan = null;
    }
    placeOnLane(car);
    car.wheel += car.speed * dt / 0.38;
  }
}

// Police: one car per star of heat, driving the roads toward you; close in and stop you to bust you.
function police(dt) {
  const want = Math.ceil(heat - 0.001);
  const cops = cars.filter((c) => c.kind === "police");
  if (cops.length < want && rng() < dt * 2) {
    const s = spotAround(POLICE.spawn[0], POLICE.spawn[1]);
    const c = newCar("police", s, s.axis === "x" ? (s.dir > 0 ? -Math.PI / 2 : Math.PI / 2) : (s.dir > 0 ? Math.PI : 0), 0xf4f6f7);
    cars.push(c); stats.police++;
  }
  if (!want) for (const c of cops) if (dist(c, me) > 30 || heat === 0) dropCar(c);
  for (const c of cars) {
    if (c.kind !== "police") continue;
    if ((c.pathAt -= dt) <= 0) { c.path = route(c, me); c.pathAt = 0.5; }
    while (c.path.length > 1 && dist(c, c.path[0]) < 7) c.path.shift();
    const goal = dist(c, me) < 35 ? me : c.path[0] ?? me;
    const err = wrap(yawTo(c, goal.x, goal.z) - c.yaw);
    const d = dist(c, me), slow = d < 12 ? Math.max(0, (d - 4) / 8) : 1;
    const turning = Math.abs(err) > 0.5 && Math.abs(c.speed) > 10;
    physics(c, dt, (turning ? 0.3 : slow) * (c.speed < POLICE.speed * slow ? 1 : -0.4), Math.max(-1, Math.min(1, err * 2.5)), false);
    if (Math.abs(c.speed) < 1 && d > 8) { c.stuck = (c.stuck ?? 0) + dt; if (c.stuck > 1.5) { c.yaw += Math.PI / 2; c.stuck = 0; } } else c.stuck = 0;
  }
}

function walkers(dt) {
  for (const p of people) {
    if (dist(p, me) > PEOPLE.far) { placePerson(p); continue; }
    if (p.down > 0) {
      if (p.fly > 0) { p.fly -= dt; p.x += p.vx * dt; p.z += p.vz * dt; p.vx *= 0.92; p.vz *= 0.92; pushOut(p, BODY); }
      if ((p.down -= dt) <= 0) { p.down = 0; walkPos(p); }
      continue;
    }
    // Step in from the kerb when a fast car is coming at you (or someone sounds a horn); step back after.
    const car = me.car;
    const threat = car && Math.abs(car.speed) > 6 && dist(car, p) < 10 && ((p.x - car.x) * car.vx + (p.z - car.z) * car.vz) > 0;
    p.flee = Math.max(0, p.flee - dt);
    p.off += Math.sign((threat || p.flee ? 1.4 : 0) - p.off) * Math.min(Math.abs((threat || p.flee ? 1.4 : 0) - p.off), 4 * dt);
    p.s += p.dir * p.speed * (p.flee ? 2.5 : 1) * dt;
    walkPos(p);
  }
}

function jobs() {
  const here = me.car ?? me;
  if (job.stage === "pickup" && dist(here, job) < JOB.radius) {
    const a = rng() * Math.PI * 2, d = JOB.deliver[0] + rng() * (JOB.deliver[1] - JOB.deliver[0]);
    const to = laneSpot(job.x + Math.sin(a) * d, job.z + Math.cos(a) * d, rng);
    const limit = Math.round(routeLength(job, to) / JOB.pace + JOB.spare);
    job = { stage: "deliver", x: to.x, z: to.z, limit, left: limit };
    sound.play("pickup"); say(`Parcel on board: ${limit} s to deliver`);
  } else if (job.stage === "deliver") {
    job.left = Math.max(0, job.left - STEP);
    if (dist(here, job) < JOB.radius) {
      const pay = JOB.reward + Math.round(job.left) * JOB.perSecond;
      cash += pay; stats.jobs++; sound.play("paid"); say(`Delivered: +$${pay}`);
      newJob(job);
    } else if (job.left === 0) { stats.late++; sound.play("late"); say("Too late: the job went to someone else"); newJob(here); }
  }
}

function addHeat(n, why) {
  const before = Math.ceil(heat - 0.001);
  heat = Math.min(3, heat + n); calm = 0;
  stats.maxHeat = Math.max(stats.maxHeat, heat);
  if (Math.ceil(heat - 0.001) > before) { sound.play("heat"); if (why) say(why); }
}
function wanted(dt) {
  if (heat <= 0) { bustT = 0; return; }
  const near = cars.filter((c) => c.kind === "police" && dist(c, me) < 45);
  calm = near.length ? 0 : calm + dt;
  if (calm >= POLICE.calm) { heat = Math.max(0, Math.ceil(heat - 0.001) - 1); calm = 0; say(heat ? "Heat dropping" : "You lost them"); }
  const speed = me.car ? Math.abs(me.car.speed) : me.walk;
  const close = near.some((c) => dist(c, me) < POLICE.bustRange);
  bustT = close && speed < 2 ? bustT + dt : Math.max(0, bustT - dt);
  if (bustT >= POLICE.bustTime) {
    stats.busts++; lives--; cash = Math.max(0, cash - FINE); heat = 0; bustT = 0; calm = 0;
    for (const c of cars.filter((k) => k.kind === "police")) dropCar(c);
    sound.play("bust");
    if (lives <= 0) { sound.play("over"); return loop.end(cash, "Busted", `Three strikes. You earned $${cash} from ${stats.jobs} ${stats.jobs === 1 ? "job" : "jobs"}.`); }
    say(`Busted: $${FINE} fine. ${lives} ${lives === 1 ? "strike" : "strikes"} left`, 2.6);
  }
}

// ---- drawing ----
const flatMat = flatMaterial();
const glowMat = new THREE.MeshLambertMaterial({ color: 0x1d2833, emissive: 0xffd58a, emissiveIntensity: 0, flatShading: true });
glowMat.userData.shared = true;
const ground = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1600).rotateX(-Math.PI / 2), new THREE.MeshLambertMaterial({ color: PALETTE[look].road }));
scene.add(ground);
const beacon = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.2, 60, 16, 1, true), new THREE.MeshBasicMaterial({ color: 0x5cff9d, transparent: true, opacity: 0.28, depthWrite: false, side: THREE.DoubleSide }));
const ring = new THREE.Mesh(new THREE.RingGeometry(JOB.radius - 0.6, JOB.radius, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x5cff9d, transparent: true, opacity: 0.8 }));
scene.add(beacon, ring);

// Merge plain geometries (non-indexed, positions and normals) with one colour each into one geometry.
function mergeColored(parts) {
  const pos = [], nor = [], col = [], c = new THREE.Color();
  for (const { geo, color, x = 0, y = 0, z = 0, sx = 1, sy = 1, sz = 1, ry = 0 } of parts) {
    const g = geo.index ? geo.toNonIndexed() : geo.clone();
    g.scale(sx, sy, sz); if (ry) g.rotateY(ry); g.translate(x, y, z);
    c.set(color);
    const p = g.attributes.position.array, n = g.attributes.normal.array;
    for (let k = 0; k < p.length; k += 3) { pos.push(p[k], p[k + 1], p[k + 2]); nor.push(n[k], n[k + 1], n[k + 2]); col.push(c.r, c.g, c.b); }
    g.dispose();
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  out.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  out.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
  return out;
}
const SHAPES = {
  "low-poly": { leaf: new THREE.ConeGeometry(1.6, 3.6, 6), trunk: new THREE.CylinderGeometry(0.18, 0.25, 1.6, 5) },
  voxel: { leaf: new THREE.BoxGeometry(2.6, 2.6, 2.6), trunk: new THREE.BoxGeometry(0.45, 1.6, 0.45) },
};
// One block: pavement, buildings, trees, lamps and road markings in one mesh; windows and lamp heads in a second
// mesh that glows at night.
function buildChunk(i, j) {
  const P = PALETTE[look], b = layout(i, j), x0 = i * BLOCK, z0 = j * BLOCK;
  const boxes = [], glow = [];
  const top = (k) => (k === "park" ? P.grass : k === "plaza" ? P.plaza : P.walk);
  boxes.push({ x: x0 + ROAD_HALF, y: 0, z: z0 + ROAD_HALF, w: BLOCK - 2 * ROAD_HALF, h: 0.15, d: BLOCK - 2 * ROAD_HALF, color: P.walk, grain: 1.5, jitter: 0.06, slab: true });
  if (b.kind !== "buildings") boxes.push({ x: x0 + SIDEWALK, y: 0.15, z: z0 + SIDEWALK, w: BLOCK - 2 * SIDEWALK, h: 0.05, d: BLOCK - 2 * SIDEWALK, color: top(b.kind), grain: 2, jitter: 0.1, slab: true });
  for (let s = z0 + ROAD_HALF + 2; s < z0 + BLOCK - ROAD_HALF - 2; s += 6) boxes.push({ x: x0 - 0.1, y: 0.005, z: s, w: 0.2, h: 0.01, d: 3, color: P.dash, slab: true, jitter: 0 });
  for (let s = x0 + ROAD_HALF + 2; s < x0 + BLOCK - ROAD_HALF - 2; s += 6) boxes.push({ x: s, y: 0.005, z: z0 - 0.1, w: 3, h: 0.01, d: 0.2, color: P.dash, slab: true, jitter: 0 });
  for (const s of b.buildings) {
    const color = P.buildings[s.color];
    boxes.push({ x: s.x, y: 0, z: s.z, w: s.w, h: s.h, d: s.d, color, grain: 1.6, top: true, building: true });
    boxes.push({ x: s.x - 0.3, y: s.h, z: s.z - 0.3, w: s.w + 0.6, h: 0.5, d: s.d + 0.6, color: 0x8b8f94, jitter: 0.05 });
    // Windows: a band per floor (low-poly), or a row of separate panes (voxel), on all four sides.
    for (let y = 1.2; y < s.h - 1.5; y += 3.2) {
      if (look === "voxel") {
        for (let u = 1; u < s.w - 1; u += 2.4) { glow.push({ x: s.x + u, y, z: s.z - 0.05, w: 1.2, h: 1.4, d: 0.1, only: 5 }, { x: s.x + u, y, z: s.z + s.d - 0.05, w: 1.2, h: 1.4, d: 0.1, only: 4 }); }
        for (let u = 1; u < s.d - 1; u += 2.4) { glow.push({ x: s.x - 0.05, y, z: s.z + u, w: 0.1, h: 1.4, d: 1.2, only: 1 }, { x: s.x + s.w - 0.05, y, z: s.z + u, w: 0.1, h: 1.4, d: 1.2, only: 0 }); }
      } else {
        glow.push({ x: s.x + 0.6, y, z: s.z - 0.05, w: s.w - 1.2, h: 1.3, d: 0.1, only: 5 }, { x: s.x + 0.6, y, z: s.z + s.d - 0.05, w: s.w - 1.2, h: 1.3, d: 0.1, only: 4 });
        glow.push({ x: s.x - 0.05, y, z: s.z + 0.6, w: 0.1, h: 1.3, d: s.d - 1.2, only: 1 }, { x: s.x + s.w - 0.05, y, z: s.z + 0.6, w: 0.1, h: 1.3, d: s.d - 1.2, only: 0 });
      }
    }
  }
  for (const l of b.lamps) {
    boxes.push({ x: l.x - 0.1, y: 0, z: l.z - 0.1, w: 0.2, h: 5.2, d: 0.2, color: P.lamp, jitter: 0 });
    glow.push({ x: l.x - 0.35, y: 5.2, z: l.z - 0.35, w: 0.7, h: 0.25, d: 0.7 });
  }
  const skip = (f, box) => (box.only !== undefined ? f !== box.only : f === 3 || (box.slab && f !== 2 && box.h < 0.1));
  const base = buildBoxes(boxes, look, { skip, seed: i * 31 + j });
  const S = SHAPES[look];
  const trees = b.trees.flatMap((t) => [
    { geo: S.trunk, color: P.trunk, x: t.x, y: 0.95, z: t.z, sx: t.s, sy: t.s, sz: t.s },
    { geo: S.leaf, color: P.leaf, x: t.x, y: 1.7 + 1.8 * t.s, z: t.z, sx: t.s, sy: t.s, sz: t.s, ry: t.x },
  ]);
  const group = new THREE.Group();
  group.add(new THREE.Mesh(trees.length ? mergeColored([{ geo: base, color: 0xffffff }, ...trees]) : base, flatMat));
  if (trees.length) { fixColors(group.children[0].geometry, base); base.dispose(); }
  if (glow.length) group.add(new THREE.Mesh(buildBoxes(glow.map((g) => ({ ...g, color: 0xffffff, jitter: 0 })), "low-poly", { skip }), glowMat));
  return group;
}
// mergeColored paints the first part white; give the boxes their own colours back.
function fixColors(merged, base) { merged.attributes.color.array.set(base.attributes.color.array, 0); }

function streamChunks(budget) {
  const ci = chunkOf(me.x), cj = chunkOf(me.z);
  for (const [key, c] of chunks) if (Math.abs(c.i - ci) > VIEW_CHUNKS + 1 || Math.abs(c.j - cj) > VIEW_CHUNKS + 1) {
    scene.remove(c.group);
    c.group.traverse((o) => o.geometry?.dispose());
    chunks.delete(key);
  }
  const want = [];
  for (let di = -VIEW_CHUNKS; di <= VIEW_CHUNKS; di++) for (let dj = -VIEW_CHUNKS; dj <= VIEW_CHUNKS; dj++) if (!chunks.has(`${ci + di},${cj + dj}`)) want.push([ci + di, cj + dj, di * di + dj * dj]);
  want.sort((a, b) => a[2] - b[2]);
  const t0 = performance.now();
  for (const [i, j] of want) {
    if (performance.now() - t0 > budget) break;
    const group = buildChunk(i, j);
    scene.add(group);
    chunks.set(`${i},${j}`, { i, j, group });
  }
}
function rebuildAll() {
  for (const [, c] of chunks) { scene.remove(c.group); c.group.traverse((o) => o.geometry?.dispose()); }
  chunks.clear();
  ground.material.color.setHex(PALETTE[look].road);
  for (const car of cars) { scene.remove(car.mesh.root); car.mesh = carMesh(car.kind, car.color); scene.add(car.mesh.root); }
  for (const p of people) { scene.remove(p.fig.root); p.fig = figure(look, { ...p.colors, skin: SKIN[0], trim: 0x2b2f36 }); scene.add(p.fig.root); }
  scene.remove(meFig.root); meFig = figure(look, ME_COLORS); scene.add(meFig.root);
}

// Cars: a body, a cabin, four wheels, lights. Shared shapes per look; one material per colour.
const carShapes = {};
function carShape() {
  if (carShapes[look]) return carShapes[look];
  const voxel = look === "voxel";
  const cabin = voxel ? new THREE.BoxGeometry(1.6, 0.62, 2.1) : new THREE.CylinderGeometry(0.72, 1.02, 0.62, 4, 1).rotateY(Math.PI / 4).scale(1.2, 1, 1.45);
  return (carShapes[look] = {
    body: new THREE.BoxGeometry(1.9, 0.62, 4.2), cabin,
    wheel: voxel ? new THREE.BoxGeometry(0.3, 0.72, 0.72) : new THREE.CylinderGeometry(0.36, 0.36, 0.3, 8).rotateZ(Math.PI / 2),
    lamp: new THREE.BoxGeometry(0.42, 0.18, 0.06), bar: new THREE.BoxGeometry(0.5, 0.16, 0.3),
  });
}
const carMats = new Map();
const carMat = (hex) => { if (!carMats.has(hex)) carMats.set(hex, new THREE.MeshLambertMaterial({ color: hex, flatShading: true })); return carMats.get(hex); };
const headMat = new THREE.MeshLambertMaterial({ color: 0xfff6d8, emissive: 0xfff2c4, emissiveIntensity: 0.2 });
const tailMat = new THREE.MeshLambertMaterial({ color: 0x8a1414, emissive: 0xff2a2a, emissiveIntensity: 0.3 });
const red = new THREE.MeshBasicMaterial({ color: 0xff2a2a }), blue = new THREE.MeshBasicMaterial({ color: 0x2a6bff });
function carMesh(kind, color) {
  const S = carShape(), root = new THREE.Group(), add = (g, m, x, y, z) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); root.add(o); return o; };
  add(S.body, carMat(color), 0, 0.68, 0);
  add(S.cabin, carMat(kind === "police" ? 0x1d2b4f : 0x26313d), 0, 1.28, 0.25);
  const wheels = [[-0.95, -1.3], [0.95, -1.3], [-0.95, 1.35], [0.95, 1.35]].map(([x, z]) => add(S.wheel, carMat(0x1b1b1b), x, 0.38, z));
  for (const x of [-0.6, 0.6]) { add(S.lamp, headMat, x, 0.72, -2.11); add(S.lamp, tailMat, x, 0.78, 2.11); }
  let bar = null;
  if (kind === "police") bar = [add(S.bar, red, -0.3, 1.68, 0.25), add(S.bar, blue, 0.3, 1.68, 0.25)];
  return { root, wheels, bar };
}
const ME_COLORS = { body: 0xf2b705, legs: 0x2c3e50, skin: 0xd9b48f, trim: 0x2b2f36 };
let meFig = figure(look, ME_COLORS);
scene.add(meFig.root);

// Day and night: the sun's height sets the light, the sky and whether windows, lamps and headlights glow.
const SKY = { day: new THREE.Color(0x9cc8ee), dusk: new THREE.Color(0xf09a6a), night: new THREE.Color(0x182a52) };
const skyNow = new THREE.Color(), tmp = new THREE.Color();
let night = false;
function light(t) {
  const a = t * Math.PI * 2, h = Math.sin(a);                         // 0.25 noon, 0.75 midnight
  const day = Math.max(0, Math.min(1, (h + 0.12) / 0.5));
  const dusk = Math.max(0, 1 - Math.abs(h) / 0.25) * 0.8;
  skyNow.copy(SKY.night).lerp(SKY.day, day); tmp.copy(SKY.dusk);
  skyNow.lerp(tmp, dusk * (1 - day * 0.5));
  scene.background = skyNow;
  scene.fog ??= new THREE.Fog(0, 90, 200);
  scene.fog.color.copy(skyNow);
  sun.intensity = 0.2 + 2.4 * day; sun.color.setHSL(0.09, 0.6 * (1 - day) + 0.2, 0.75 + 0.2 * day);
  hemi.intensity = 1 + 1.1 * day;                                   // city glow keeps the streets readable at night
  night = day < 0.35;
  glowMat.emissiveIntensity = night ? 1 : 0;
  headMat.emissiveIntensity = night ? 1.4 : 0.2;
  return { a };
}

const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const camPos = new THREE.Vector3(), camAim = new THREE.Vector3();
function draw(dt, now) {
  const { a } = light(timeOfDay);
  sun.position.set(me.x + Math.cos(a) * 80, Math.max(10, Math.sin(a) * 120), me.z + 40);
  sun.target.position.set(me.x, 0, me.z);
  ground.position.set(Math.round(me.x / BLOCK) * BLOCK, 0, Math.round(me.z / BLOCK) * BLOCK);
  streamChunks(loop.screen === "playing" ? 6 : 12);
  // Cars, people, you.
  for (const car of cars) {
    car.shownYaw = REDUCED_MOTION ? car.yaw : car.shownYaw + wrap(car.yaw - car.shownYaw) * Math.min(1, dt * 12 || 1);
    car.mesh.root.position.set(car.x, 0, car.z);
    car.mesh.root.rotation.y = car.shownYaw;
    for (const w of car.mesh.wheels) w.rotation.x = -car.wheel;
    if (car.mesh.bar) { const on = Math.floor(now / 250) % 2 === 0; car.mesh.bar[0].material = on ? red : blue; car.mesh.bar[1].material = on ? blue : red; }
  }
  for (const p of people) {
    p.fig.root.position.set(p.x, 0, p.z);
    p.fig.root.rotation.y = p.yaw;
    p.fig.pose(dt, p.down ? 0 : p.speed * (p.flee ? 2.5 : 1), false, p.down > 0);
  }
  meFig.root.visible = !me.car;
  meFig.root.position.set(me.x, 0, me.z);
  meFig.root.rotation.y = me.yaw;
  meFig.pose(dt, me.walk, false, false);
  // The camera: behind you (or your car), pulled in when a building is in the way.
  const back = me.car ? 9 : 5, up = me.car ? 3.6 : 2.4, focus = me.car ?? me;
  if (loop.screen === "title") {
    const t = now / 1000 * (REDUCED_MOTION ? 0 : 0.04);
    camera.position.set(me.x + Math.sin(t) * 60, 40, me.z + Math.cos(t) * 60);
    camera.lookAt(me.x, 4, me.z);
  } else {
    let d = back;
    for (let k = 0.5; k <= back; k += 0.5) {
      const x = focus.x + Math.sin(camYaw) * k, z = focus.z + Math.cos(camYaw) * k;
      if (layout(chunkOf(x), chunkOf(z)).buildings.some((s) => x > s.x - 0.3 && x < s.x + s.w + 0.3 && z > s.z - 0.3 && z < s.z + s.d + 0.3)) { d = Math.max(1.2, k - 0.6); break; }
    }
    camPos.set(focus.x + Math.sin(camYaw) * d, up * (0.5 + 0.5 * d / back) + 0.6, focus.z + Math.cos(camYaw) * d);
    camera.position.lerp(camPos, REDUCED_MOTION || dt === 0 ? 1 : Math.min(1, dt * 10));
    camAim.set(focus.x, 1.6, focus.z);
    camera.lookAt(camAim);
  }
  // The job marker.
  beacon.position.set(job.x, 30, job.z); ring.position.set(job.x, 0.06, job.z);
  const jobColor = job.stage === "pickup" ? 0x5cff9d : 0xffc15e;
  beacon.material.color.setHex(jobColor); ring.material.color.setHex(jobColor);
  // HUD.
  hud("cash", `$${cash}`);
  hud("heat", `Heat ${"★".repeat(Math.ceil(heat - 0.001))}${"☆".repeat(3 - Math.ceil(heat - 0.001))}`);
  hud("strikes", `Strikes left ${lives}`);
  hud("best", `Best $${loop.best}`);
  const here = me.car ?? me, d = Math.round(dist(here, job));
  hud("job", job.stage === "pickup" ? `Pick up the parcel · ${d} m` : `Deliver · ${d} m · ${clock(job.left)}`);
  hud("clock", `Shift ${clock(timeLeft)}${me.car ? ` · ${Math.round(Math.abs(me.car.speed) * 3.6)} km/h` : ""}`);
  $("arrow").style.transform = `rotate(${-wrap(yawTo(here, job.x, job.z) - camYaw)}rad)`;
  hud("banner", banner.t > 0 ? banner.text : "");
}

// ---- the look button ----
function showChoices() { for (const b of document.querySelectorAll('button[data-action="look"]')) b.textContent = `Look: ${LOOKS[look]}`; }
document.addEventListener("click", (e) => {
  if (e.target.closest("button[data-action]")?.dataset.action !== "look") return;
  const k = Object.keys(LOOKS); look = k[(k.indexOf(look) + 1) % k.length]; keepSettings(); showChoices(); rebuildAll();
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
  } else { acc = 0; input.look(); }
  draw(loop.screen === "playing" ? dt : 0, now);
  view.render();
  frames++;
  ready = true;
}
requestAnimationFrame(frame);

// Read-only debug output for the checks, the bot (tests/bots/city.js) and the Ghost Screenshots play test.
const r2 = (v) => +v.toFixed(2);
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return cash; }, get best() { return loop.best; }, get cash() { return cash; },
  get look() { return look; }, get saveKey() { return SAVE; }, get timeLeft() { return r2(timeLeft); }, get lives() { return lives; }, get won() { return won; },
  get player() {
    const c = me.car;
    return { x: r2(me.x), z: r2(me.z), yaw: r2(c ? c.yaw : me.yaw), inCar: !!c, speed: r2(c ? c.speed : me.walk), steer: r2(c ? c.steer : 0) };
  },
  get camYaw() { return r2(camYaw); },
  get heat() { return r2(heat); }, get stars() { return Math.ceil(heat - 0.001); },
  get job() { return { stage: job.stage, x: r2(job.x), z: r2(job.z), left: job.left === undefined ? null : r2(job.left), limit: job.limit, distance: r2(dist(me, job)) }; },
  get cars() { return cars.filter((c) => dist(c, me) < 90).map((c) => ({ kind: c.kind, x: r2(c.x), z: r2(c.z), yaw: r2(c.yaw), speed: r2(c.speed), onRoad: onRoad(c.x, c.z), mine: c === me.car })); },
  get traffic() { return cars.filter((c) => c.kind === "traffic").length; }, get police() { return cars.filter((c) => c.kind === "police").length; },
  get people() { return people.map((p) => ({ x: r2(p.x), z: r2(p.z), down: p.down > 0 })); },
  get chunks() { return chunks.size; }, get timeOfDay() { return +timeOfDay.toFixed(4); }, get night() { return night; },
  get block() { return BLOCK; }, get lane() { return LANE; }, get stats() { return { ...stats, distance: Math.round(stats.distance), driven: Math.round(stats.driven), maxSpeed: r2(stats.maxSpeed) }; },
  get frames() { return frames; }, get steps() { return steps; }, get ready() { return ready; }, get pixelRatio() { return view.ratio; }, get softwareGpu() { return view.software; },
  get draws() { return view.renderer.info.render.calls; }, get programs() { return view.renderer.info.programs?.length ?? 0; }, get triangles() { return view.renderer.info.render.triangles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
