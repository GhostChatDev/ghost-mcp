// The 3D kit shared by the starters (identical in shooter/, city/ and voxel/): the renderer with a frame-rate guard,
// keys + mouse + touch input, the two looks (low-poly and voxel) for level geometry and people, and seeded random.
// Everything is drawn from code: no models, no textures to download.
import * as THREE from "three";

export const LOOKS = { "low-poly": "Low poly", voxel: "Voxel" };

// ---- renderer ---------------------------------------------------------------------------------------------------
// One WebGL2 renderer that fills the screen. The pixel ratio drops when frames get slow (a phone, a software GPU)
// and climbs back when there is room, so the game keeps its frame rate instead of freezing.
export function createView(container, { fov = 70, near = 0.05, far = 400 } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: "high-performance" });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.append(renderer.domElement);
  renderer.domElement.setAttribute("aria-hidden", "true");
  const camera = new THREE.PerspectiveCamera(fov, 1, near, far);
  camera.rotation.order = "YXZ";
  const scene = new THREE.Scene();
  // A software GPU (SwiftShader, llvmpipe: no graphics chip, as on a CI machine or a locked-down PC) stays at the
  // lowest ratio. Changing the ratio resizes the drawing buffer, and on such a GPU that stalls the page for a few
  // hundred ms while it catches up: better to start where the guard would end up than to drop (or climb) mid-run.
  const gl = renderer.getContext(), info = gl.getExtension("WEBGL_debug_renderer_info");
  const gpu = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? "");
  const software = /swiftshader|llvmpipe|softpipe|software|basic render/i.test(gpu);
  const maxRatio = software ? 0.5 : Math.min(devicePixelRatio || 1, 2);
  let ratio = Math.min(maxRatio, 1), slow = 0, fast = 0;
  const size = () => {
    const w = innerWidth, h = innerHeight;
    renderer.setPixelRatio(ratio);
    renderer.setSize(w, h, true);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };
  addEventListener("resize", size);
  size();
  return {
    renderer, camera, scene,
    get ratio() { return ratio; },
    software, gpu,
    // Call once a frame with the frame's length in seconds.
    guard(dt) {
      if (dt > 1 / 30) { slow++; fast = 0; } else if (dt < 1 / 55) { fast++; slow = 0; }
      if (slow > 20 && ratio > 0.5) { ratio = Math.max(0.5, ratio - 0.25); slow = 0; size(); }
      if (fast > 240 && ratio < maxRatio) { ratio = Math.min(maxRatio, ratio + 0.25); fast = 0; size(); }
    },
    render() { renderer.render(scene, camera); },
  };
}

// ---- input --------------------------------------------------------------------------------------------------------
// held: keys and mouse buttons down now ("Mouse0" left, "Mouse2" right); take(code): once per press; look(): mouse
// or finger movement since the last call, in pixels. The mouse is captured (pointer lock) by a click on the game
// while playing; losing it (Esc) calls onUnlock so the game can pause.
export function createInput(canvas, { wantLock = () => false, onUnlock = () => {} } = {}) {
  const held = new Set(), pressed = new Set();
  const look = { x: 0, y: 0 };
  const down = (code) => { if (!held.has(code)) pressed.add(code); held.add(code); };
  const up = (code) => held.delete(code);
  addEventListener("keydown", (e) => { if (!e.repeat) pressed.add(e.code); held.add(e.code); });
  addEventListener("keyup", (e) => held.delete(e.code));
  addEventListener("blur", () => held.clear());
  canvas.addEventListener("mousedown", (e) => {
    if (!wantLock()) return;
    if (document.pointerLockElement !== canvas && canvas.requestPointerLock) {
      try { const p = canvas.requestPointerLock(); p?.catch?.(() => {}); } catch { /* not allowed here: keys still work */ }
    }
    down(`Mouse${e.button}`);
  });
  addEventListener("mouseup", (e) => up(`Mouse${e.button}`));
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  addEventListener("mousemove", (e) => { if (document.pointerLockElement === canvas) { look.x += e.movementX; look.y += e.movementY; } });
  document.addEventListener("pointerlockchange", () => { if (document.pointerLockElement !== canvas) { held.delete("Mouse0"); held.delete("Mouse2"); onUnlock(); } });
  return {
    held,
    any: (...codes) => codes.some((c) => held.has(c)),
    take(...codes) { let hit = false; for (const c of codes) if (pressed.delete(c)) hit = true; return hit; },
    hold(code, on) { if (on) down(code); else up(code); },
    addLook(x, y) { look.x += x; look.y += y; },
    look() { const out = { x: look.x, y: look.y }; look.x = 0; look.y = 0; return out; },
    reset() { pressed.clear(); look.x = 0; look.y = 0; },
    release() { if (document.pointerLockElement) document.exitPointerLock?.(); },
  };
}

// Touch: a stick on the left half of the screen (drag from where the thumb lands), looking on the right half, and
// on-screen buttons (<button data-key="Space">) that hold a key while pressed. stick.x / stick.y are -1..1.
export function createTouch(surface, input, { lookScale = 1 } = {}) {
  const stick = { x: 0, y: 0, id: null, ox: 0, oy: 0 };
  let lookId = null, lx = 0, ly = 0;
  const ring = document.getElementById("stick");
  const R = 56;
  surface.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse") return;
    if (e.clientX < innerWidth / 2 && stick.id === null) {
      Object.assign(stick, { id: e.pointerId, ox: e.clientX, oy: e.clientY, x: 0, y: 0 });
      if (ring) { ring.hidden = false; ring.style.transform = `translate(${e.clientX - R}px, ${e.clientY - R}px)`; }
    } else if (lookId === null) { lookId = e.pointerId; lx = e.clientX; ly = e.clientY; }
  });
  addEventListener("pointermove", (e) => {
    if (e.pointerId === stick.id) {
      const dx = e.clientX - stick.ox, dy = e.clientY - stick.oy, d = Math.hypot(dx, dy), k = d > R ? R / d : 1;
      stick.x = (dx * k) / R; stick.y = (dy * k) / R;
    } else if (e.pointerId === lookId) { input.addLook((e.clientX - lx) * lookScale, (e.clientY - ly) * lookScale); lx = e.clientX; ly = e.clientY; }
  });
  const end = (e) => {
    if (e.pointerId === stick.id) { Object.assign(stick, { id: null, x: 0, y: 0 }); if (ring) ring.hidden = true; }
    if (e.pointerId === lookId) lookId = null;
  };
  addEventListener("pointerup", end);
  addEventListener("pointercancel", end);
  for (const b of document.querySelectorAll("#touch button[data-key]")) {
    const key = b.dataset.key;
    b.addEventListener("pointerdown", (e) => { e.preventDefault(); e.stopPropagation(); input.hold(key, true); });
    for (const t of ["pointerup", "pointercancel", "pointerleave"]) b.addEventListener(t, () => input.hold(key, false));
  }
  return { stick, clear() { Object.assign(stick, { id: null, x: 0, y: 0 }); lookId = null; if (ring) ring.hidden = true; } };
}

// ---- seeded random --------------------------------------------------------------------------------------------------
export function mulberry32(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// A stable 0..1 number for integer coordinates (colour grain, chunk layouts).
export function hash3(x, y, z, seed = 0) {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(z | 0, 2147483647) ^ Math.imul(seed | 0, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

// ---- level geometry in two looks -------------------------------------------------------------------------------
// boxes: [{ x, y, z (the low corner), w, h, d, color, grain }] -> one geometry with flat normals and vertex colours
// (one draw call for a whole level). look "voxel" splits each face into grain-sized squares, each its own shade, so
// walls read as stacked blocks; "low-poly" keeps one shade per face, so they read as faceted shapes.
// skip(face, box) may drop hidden faces (face: 0 +x, 1 -x, 2 +y, 3 -y, 4 +z, 5 -z).
const FACES = [
  { n: [1, 0, 0], u: [0, 0, -1], v: [0, 1, 0], o: [1, 0, 1] },
  { n: [-1, 0, 0], u: [0, 0, 1], v: [0, 1, 0], o: [0, 0, 0] },
  { n: [0, 1, 0], u: [1, 0, 0], v: [0, 0, -1], o: [0, 1, 1] },
  { n: [0, -1, 0], u: [1, 0, 0], v: [0, 0, 1], o: [0, 0, 0] },
  { n: [0, 0, 1], u: [1, 0, 0], v: [0, 1, 0], o: [0, 0, 1] },
  { n: [0, 0, -1], u: [-1, 0, 0], v: [0, 1, 0], o: [1, 0, 0] },
];
const tmpColor = new THREE.Color();
export function buildBoxes(boxes, look, { skip = null, seed = 1 } = {}) {
  const pos = [], nor = [], col = [];
  for (const b of boxes) {
    const size = [b.w, b.h, b.d];
    FACES.forEach((f, fi) => {
      if (skip?.(fi, b)) return;
      const len = (axis) => Math.abs(axis[0]) * size[0] + Math.abs(axis[1]) * size[1] + Math.abs(axis[2]) * size[2];
      const ul = len(f.u), vl = len(f.v);
      const grain = look === "voxel" ? (b.grain ?? 0.5) : 0;
      const nu = grain ? Math.max(1, Math.round(ul / grain)) : 1, nv = grain ? Math.max(1, Math.round(vl / grain)) : 1;
      const o = [b.x + f.o[0] * b.w, b.y + f.o[1] * b.h, b.z + f.o[2] * b.d];
      const shadeFace = 1 + (hash3(b.x * 7, b.y * 5 + fi, b.z * 3, seed) - 0.5) * (b.jitter ?? 0.12);
      for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
        const s = grain ? 1 + (hash3(Math.floor(o[0] / grain + f.u[0] * i), Math.floor(o[1] / grain + f.v[1] * j + fi * 31), Math.floor(o[2] / grain + f.u[2] * i + f.v[2] * j), seed) - 0.5) * (b.jitter ?? 0.22) : shadeFace;
        tmpColor.set(b.color).multiplyScalar(s * (b.top && fi === 2 ? 1.12 : 1));
        const u0 = (i / nu) * ul, u1 = ((i + 1) / nu) * ul, v0 = (j / nv) * vl, v1 = ((j + 1) / nv) * vl;
        const p = (u, v) => [o[0] + f.u[0] * u + f.v[0] * v, o[1] + f.u[1] * u + f.v[1] * v, o[2] + f.u[2] * u + f.v[2] * v];
        const a = p(u0, v0), bb = p(u1, v0), c = p(u1, v1), d = p(u0, v1);
        for (const q of [a, bb, c, a, c, d]) { pos.push(...q); nor.push(...f.n); col.push(tmpColor.r, tmpColor.g, tmpColor.b); }
      }
    });
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
  g.computeBoundingSphere();
  return g;
}
export const flatMaterial = () => { const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true }); m.userData.shared = true; return m; };
// Build every material's shader now, hidden ones too (muzzle flashes, tracers, bits), and draw each of them once:
// a software GPU (a CI machine, some phones) builds a draw pipeline on the first draw, not when the shader compiles,
// so the first flash would otherwise freeze a frame for a few hundred ms in the middle of play. The everything-shown
// frame is drawn over at once by a normal one, so it is never seen.
export function warmUp(renderer, scene, camera) {
  const hidden = [], culled = [];
  scene.traverse((o) => {
    if (!o.visible) { hidden.push(o); o.visible = true; }
    if (o.frustumCulled) { culled.push(o); o.frustumCulled = false; }
  });
  renderer.compile(scene, camera);
  renderer.render(scene, camera);
  for (const o of hidden) o.visible = false;
  for (const o of culled) o.frustumCulled = true;
  renderer.render(scene, camera);
}
// Free what a rebuilt scene part made for itself (geometries and materials not marked shared).
export function disposeTree(root) {
  root.traverse((o) => {
    if (o.geometry && !o.geometry.userData.shared) o.geometry.dispose();
    for (const m of [o.material].flat()) if (m && !m.userData.shared) m.dispose();
  });
}

// ---- people in two looks ---------------------------------------------------------------------------------------
// figure(look, colors) -> a jointed person about 1.8 m tall standing at the origin, facing -z. Parts swing from
// the hips and shoulders, so pose(walk, aim, dead) animates any of them. colors: { body, legs, skin, trim }.
const shared = {};
function partGeometries(look) {
  if (shared[look]) return shared[look];
  const hang = (g, len) => { g.translate(0, -len / 2, 0); return g; };   // pivot at the top (hips, shoulders)
  const voxel = look === "voxel";
  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  shared[look] = voxel ? {
    torso: box(0.46, 0.6, 0.28), head: box(0.3, 0.3, 0.3), visor: box(0.24, 0.08, 0.04), pack: box(0.3, 0.36, 0.14),
    arm: hang(box(0.14, 0.62, 0.14), 0.62), leg: hang(box(0.17, 0.78, 0.18), 0.78), gun: box(0.08, 0.1, 0.62),
  } : {
    torso: new THREE.CylinderGeometry(0.25, 0.19, 0.6, 6), head: new THREE.IcosahedronGeometry(0.17, 0),
    visor: new THREE.BoxGeometry(0.22, 0.07, 0.05), pack: new THREE.CylinderGeometry(0.13, 0.13, 0.34, 5),
    arm: hang(new THREE.CylinderGeometry(0.075, 0.06, 0.62, 5), 0.62), leg: hang(new THREE.CylinderGeometry(0.095, 0.07, 0.78, 5), 0.78),
    gun: new THREE.CylinderGeometry(0.045, 0.05, 0.62, 5).rotateX(Math.PI / 2),
  };
  for (const g of Object.values(shared[look])) g.userData.shared = true;   // a level rebuild must not dispose these
  return shared[look];
}
const mats = new Map();
const mat = (hex, emissive = 0) => {
  const k = `${hex}:${emissive}`;
  if (!mats.has(k)) {
    const m = new THREE.MeshLambertMaterial({ color: hex, flatShading: true, emissive: emissive ? hex : 0, emissiveIntensity: emissive });
    m.userData.shared = true;
    mats.set(k, m);
  }
  return mats.get(k);
};
export function figure(look, colors) {
  const g = partGeometries(look);
  const root = new THREE.Group();
  const body = new THREE.Group();                 // everything above the feet; tips over when dead
  root.add(body);
  const add = (parent, geo, m, x, y, z) => { const mesh = new THREE.Mesh(geo, m); mesh.position.set(x, y, z); parent.add(mesh); return mesh; };
  const torso = add(body, g.torso, mat(colors.body), 0, 1.12, 0);
  add(body, g.pack, mat(colors.trim), 0, 1.16, 0.2);
  const head = add(body, g.head, mat(colors.skin), 0, 1.6, 0);
  add(head, g.visor, mat(colors.trim, 0.6), 0, 0.02, -0.15);
  const armL = add(body, g.arm, mat(colors.body), -0.33, 1.4, 0), armR = add(body, g.arm, mat(colors.body), 0.33, 1.4, 0);
  const legL = add(body, g.leg, mat(colors.legs), -0.13, 0.8, 0), legR = add(body, g.leg, mat(colors.legs), 0.13, 0.8, 0);
  const gun = add(armR, g.gun, mat(0x2b2f36), -0.05, -0.55, -0.22);
  let phase = 0, fall = 0;
  return {
    root, torso, head, gun,
    // walk: metres a second; aim: arms raised toward the front; dead: tip over.
    pose(dt, walk, aim, dead) {
      phase += dt * walk * 2.4;
      const swing = Math.min(1, walk / 4) * 0.7 * Math.sin(phase);
      legL.rotation.x = swing; legR.rotation.x = -swing;
      const armAim = aim ? -1.35 : 0;
      armR.rotation.x = aim ? armAim : -swing * 0.8; armL.rotation.x = aim ? armAim + 0.15 : swing * 0.8;
      armL.rotation.z = aim ? -0.35 : 0;
      fall = dead ? Math.min(1, fall + dt * 2.5) : 0;
      body.rotation.x = fall * fall * (Math.PI / 2 - 0.08);
      body.position.y = 0;
    },
  };
}
