// The pictures of Dusk Duel, drawn in code from the duel's state (no image files), in three looks from the same rules:
//   shadow   ink-black silhouettes against a dusk sky, only the blades' trails and the sparks in colour (2x, smooth)
//   pixel    a 480 x 272 canvas shown with hard pixels: limbs stamped square by square, a banded, dithered sky (1x)
//   painted  soft strokes with rim light, gradients and mist (2x)
// Drawing never changes the rules: it reads the duel and keeps its own particles and blade trails.
import { VIEW, FLOOR } from "./fight.js";

export const LOOKS = { shadow: "Shadow", pixel: "Pixel", painted: "Painted" };
const REDUCED = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
const rand = (seed) => () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
const LIMB = { thigh: 13, shin: 13, torso: 17, upper: 10, lower: 10, blade: 24, head: 5.4 };

// Poses: absolute angles from straight down (0), turning toward the way the fighter faces (+). Keys: lean (torso),
// tF sF (front thigh, shin), tB sB (back), uF lF (front upper and lower arm: the sword arm), uB lB, bl (blade), low.
const STANCE = { lean: 0.12, tF: 0.42, sF: 0.05, tB: -0.42, sB: -0.2, uF: 0.75, lF: 1.65, uB: -0.25, lB: 0.5, bl: 2.35, low: 1 };
// Attacks: the pose at the end of the wind-up, at the end of the swing, and settling back; the stance comes between.
const SWINGS = {
  cut: [{ uF: 0.6, lF: 1.1, bl: 1.45, lean: 0.02 }, { uF: 1.55, lF: 1.6, bl: 1.6, lean: 0.32, tF: 0.8, sF: 0.2, low: 3 }],
  slash: [{ uF: 2.6, lF: 3.0, bl: 3.4, lean: -0.05 }, { uF: 1.15, lF: 0.85, bl: 0.55, lean: 0.38, tF: 0.75, low: 3 }],
  rising: [{ uF: 0.35, lF: 0.15, bl: -0.35, lean: 0.3, low: 6, tF: 0.8, sF: -0.3 }, { uF: 2.8, lF: 3.0, bl: 3.15, lean: -0.12, tB: -0.2 }],
  heavy: [{ uF: 3.35, lF: 3.7, bl: 4.0, lean: -0.3, tF: 0.25 }, { uF: 1.0, lF: 0.55, bl: 0.25, lean: 0.55, low: 7, tF: 0.95, sF: 0.1, tB: -0.7 }],
  air: [{ uF: 2.9, lF: 3.2, bl: 3.4, tF: 0.9, sF: -0.6, tB: 0.3, sB: -0.9 }, { uF: 0.7, lF: 0.4, bl: 0.15, lean: 0.4, tF: 0.9, sF: -0.6, tB: 0.3, sB: -0.9 }],
};
const mix = (a, b, k) => { const o = { ...a }; for (const key in b) o[key] = (a[key] ?? STANCE[key]) + (b[key] - (a[key] ?? STANCE[key])) * k; return o; };
const ease = (k) => k * k * (3 - 2 * k);

function pose(f, time) {
  let P = { ...STANCE };
  const s = f.state, t = f.t;
  if (s === "idle") P.low += Math.sin(time * 4 + (f.id === "you" ? 0 : 2)) * 0.8;
  else if (s === "walk") { const ph = f.x * 0.11 * f.face; P = mix(P, { tF: 0.42 + Math.sin(ph) * 0.45, tB: -0.42 - Math.sin(ph) * 0.45, sF: 0.05 - Math.max(0, Math.cos(ph)) * 0.5, sB: -0.2 - Math.max(0, -Math.cos(ph)) * 0.5, lean: 0.18 }, 1); }
  else if (s === "jump") P = mix(P, { tF: 0.9, sF: -0.5, tB: 0.2, sB: -1.0, uF: 1.6, lF: 2.4, bl: 2.9, lean: 0.05 }, 1);
  else if (s === "block") P = mix(P, { uF: 1.25, lF: 2.45, bl: 3.05, lean: 0.02, low: 4, tF: 0.55, tB: -0.55 }, Math.min(1, t / 0.05));
  else if (s === "dodge") P = mix(P, { lean: -0.55, low: 9, tF: 0.9, sF: -0.4, tB: -0.2, sB: -1.1, uF: -0.4, lF: 0.3, bl: 1.0 }, Math.min(1, t / 0.06));
  else if (s === "hurt") P = mix(P, { lean: -0.5, uF: -0.5, lF: 0.2, uB: -1.2, lB: -0.6, bl: 0.6, tF: 0.6, tB: -0.2 }, Math.min(1, t / 0.05));
  else if (s === "reel") P = mix(P, { lean: -0.35 + Math.sin(t * 18) * 0.08, uF: -0.9, lF: -0.3, uB: -1.6, lB: -1.0, bl: -0.2, low: 3 }, Math.min(1, t / 0.06));
  else if (s === "attack" && f.move) {
    const [wind, hit] = SWINGS[f.move.name] ?? SWINGS.cut, m = f.move, k = f.moveT;
    const wound = mix(P, wind, 1), struck = mix(wound, hit, 1);
    if (k < m.startup) P = mix(P, wind, ease(k / m.startup));
    else if (k < m.startup + m.active) P = mix(wound, hit, ease((k - m.startup) / m.active));
    else P = mix(struck, STANCE, ease(Math.min(1, (k - m.startup - m.active) / m.recover)) * 0.8);
  }
  return P;
}
// Joints from a pose: feet on the ground at (x, y), facing face. Returns points and the roll of the whole body.
function joints(f, P) {
  const face = f.face, L = LIMB, at = (o, a, len) => [o[0] + Math.sin(a) * len * face, o[1] + Math.cos(a) * len];
  const legH = L.thigh + L.shin;
  const hip = [f.x - Math.sin(P.lean) * 2 * face, f.y - legH + P.low + (f.state === "jump" ? 6 : 0)];
  const chest = [hip[0] + Math.sin(P.lean) * L.torso * face, hip[1] - Math.cos(P.lean) * L.torso];
  const neck = [chest[0] + Math.sin(P.lean) * 3 * face, chest[1] - 3];
  const head = [neck[0] + Math.sin(P.lean) * 3 * face, neck[1] - L.head - 1];
  const kF = at(hip, P.tF, L.thigh), fF = at(kF, P.sF, L.shin), kB = at(hip, P.tB, L.thigh), fB = at(kB, P.sB, L.shin);
  const eF = at(chest, P.uF, L.upper), hF = at(eF, P.lF, L.lower), eB = at(chest, P.uB, L.upper), hB = at(eB, P.lB, L.lower);
  const tip = at(hF, P.bl, L.blade), guard = at(hF, P.bl, 3);
  return { hip, chest, neck, head, kF, fF, kB, fB, eF, hF, eB, hB, tip, guard };
}

export function createDraw(look, theme) {
  const smooth = look !== "pixel", S = smooth ? 2 : 1, shadow = look === "shadow", painted = look === "painted";
  const canvas = document.createElement("canvas");
  canvas.width = VIEW.w * S; canvas.height = VIEW.h * S;
  const ctx = canvas.getContext("2d");
  const T = theme[look];
  const bg = background();
  const parts = [], trails = new Map(), cloth = new Map();
  let frame = 0, flash = 0;

  // ---- particles from the duel's events ----
  const R = Math.random;
  const add = (n, f) => { for (let i = 0; i < n && parts.length < 300; i++) parts.push(f(i)); };
  function react(events) {
    for (const e of events) {
      const x = e.x, y = e.y, col = e.who === "you" ? T.rival : T.you;     // the sparks of a blow take the striker's colour
      if (e.type === "hit") { add(e.move === "heavy" || e.move === "rising" ? 16 : 9, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 320, vy: (R() - 0.7) * 260, t: 0.35, c: R() < 0.5 ? "#ffffff" : col })); parts.push({ k: "slashmark", x, y, a: R() * Math.PI, t: 0.18, c: col }); if (e.counter) parts.push({ k: "ring", x, y, r: 4, t: 0.3, c: "#ffd060" }); }
      else if (e.type === "block") { add(6, () => ({ k: "spark", x: e.at, y, vx: (R() - 0.5) * 240, vy: (R() - 0.6) * 200, t: 0.2, c: "#cfe8ff" })); parts.push({ k: "ring", x: e.at, y, r: 3, t: 0.15, c: "#cfe8ff" }); }
      else if (e.type === "parry") { add(14, () => ({ k: "spark", x: e.at, y, vx: (R() - 0.5) * 380, vy: (R() - 0.5) * 380, t: 0.3, c: "#ffe9a0" })); parts.push({ k: "star", x: e.at, y, t: 0.25 }); parts.push({ k: "ring", x: e.at, y, r: 6, t: 0.35, c: "#ffffff" }); }
      else if (e.type === "guardbreak") { add(12, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 300, vy: (R() - 0.8) * 260, t: 0.4, c: "#ffb060" })); parts.push({ k: "ring", x, y, r: 6, t: 0.3, c: "#ff8040" }); }
      else if (e.type === "ko") { add(30, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 520, vy: (R() - 0.7) * 420, t: 0.8, c: R() < 0.5 ? "#ffffff" : col })); flash = 0.12; }
      else if (e.type === "land" || e.type === "dodge" || e.type === "jump") add(e.type === "land" && e.hard ? 8 : 4, (i) => ({ k: "dust", x: x + (i - 2) * 4, y: FLOOR - 1, vx: (i - 2) * 30, vy: -10 - R() * 20, t: 0.4, r: 2 + R() * 2 }));
      else if (e.type === "evade") parts.push({ k: "ring", x, y, r: 10, t: 0.2, c: "#a0c8ff" });
    }
  }

  // ---- helpers ----
  const px = (v) => (smooth ? v : Math.round(v));
  function limb(a, b, w, color) {
    if (smooth) { ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); return; }
    // Pixel look: stamp a square brush along the segment.
    ctx.fillStyle = color;
    const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]))), h = Math.floor(w / 2);
    for (let i = 0; i <= n; i++) ctx.fillRect(Math.round(a[0] + (b[0] - a[0]) * i / n) - h, Math.round(a[1] + (b[1] - a[1]) * i / n) - h, w, w);
  }
  function disc(x, y, r, color, alpha = 1) {
    ctx.globalAlpha = alpha; ctx.fillStyle = color;
    if (smooth) { ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); }
    else { const R2 = r * r; for (let dy = -Math.ceil(r); dy <= Math.ceil(r); dy++) { const w = Math.floor(Math.sqrt(Math.max(0, R2 - dy * dy))); ctx.fillRect(Math.round(x) - w, Math.round(y) + dy, w * 2 + 1, 1); } }
    ctx.globalAlpha = 1;
  }

  // ---- the stage: a stone bridge over a valley at dusk, drawn once ----
  function background() {
    const c = document.createElement("canvas"); c.width = VIEW.w * S; c.height = VIEW.h * S;
    const g = c.getContext("2d"), rnd = rand(7);
    g.scale(S, S);
    const B = theme[look];
    // Sky: a smooth gradient, or bands with a checker dither between them.
    if (look === "pixel") {
      const bands = B.sky, bh = Math.ceil(FLOOR / bands.length);
      bands.forEach((col, i) => { g.fillStyle = col; g.fillRect(0, i * bh, VIEW.w, bh); });
      for (let i = 1; i < bands.length; i++) { g.fillStyle = bands[i]; for (let y = i * bh - 3; y < i * bh; y++) for (let x = (y % 2); x < VIEW.w; x += 2) g.fillRect(x, y, 1, 1); }
    } else {
      const sky = g.createLinearGradient(0, 0, 0, FLOOR);
      B.sky.forEach((col, i) => sky.addColorStop(i / (B.sky.length - 1), col));
      g.fillStyle = sky; g.fillRect(0, 0, VIEW.w, VIEW.h);
    }
    // The low sun, cut by a band of cloud.
    const sx = VIEW.w * 0.64, sy = FLOOR - 70;
    if (look !== "pixel") { const halo = g.createRadialGradient(sx, sy, 10, sx, sy, 150); halo.addColorStop(0, B.sunGlow); halo.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = halo; g.fillRect(0, 0, VIEW.w, VIEW.h); }
    g.fillStyle = B.sun; g.beginPath(); g.arc(sx, sy, 46, 0, Math.PI * 2); g.fill();
    g.fillStyle = B.cloud; for (let i = 0; i < 3; i++) g.fillRect(sx - 80 + i * 22, sy - 14 + i * 16, 150 - i * 30, 3 + i);
    // Ridges, far to near.
    B.ridges.forEach((col, i) => {
      g.fillStyle = col; g.beginPath(); g.moveTo(0, FLOOR);
      const base = FLOOR - 70 + i * 26, amp = 46 - i * 12;
      for (let x = 0; x <= VIEW.w; x += 12) g.lineTo(x, base - Math.abs(Math.sin(x * (0.011 + i * 0.006) + i * 2)) * amp - rnd() * 6);
      g.lineTo(VIEW.w, FLOOR); g.closePath(); g.fill();
    });
    // A watchtower on the far ridge, and pines on the near one.
    g.fillStyle = B.ridges[1]; g.fillRect(84, FLOOR - 118, 12, 60); g.beginPath(); g.moveTo(78, FLOOR - 118); g.lineTo(90, FLOOR - 134); g.lineTo(102, FLOOR - 118); g.fill();
    g.fillStyle = B.ridges.at(-1);
    for (let i = 0; i < 14; i++) { const x = rnd() * VIEW.w, h = 14 + rnd() * 18, y = FLOOR - 24 - rnd() * 10; g.beginPath(); g.moveTo(x - h * 0.3, y); g.lineTo(x, y - h); g.lineTo(x + h * 0.3, y); g.fill(); }
    // Mist over the valley (smooth looks).
    if (look !== "pixel") for (let i = 0; i < 4; i++) { g.globalAlpha = 0.12; g.fillStyle = B.mist; g.beginPath(); g.ellipse(rnd() * VIEW.w, FLOOR - 30 - rnd() * 40, 120, 10, 0, 0, Math.PI * 2); g.fill(); }
    g.globalAlpha = 1;
    // The bridge: deck, rail and posts.
    g.fillStyle = B.deck; g.fillRect(0, FLOOR, VIEW.w, VIEW.h - FLOOR);
    g.fillStyle = B.deckTop; g.fillRect(0, FLOOR, VIEW.w, 2);
    if (look !== "shadow") { g.fillStyle = B.deckLine; for (let x = 0; x < VIEW.w; x += 24) g.fillRect(x + ((x / 24) % 2) * 12, FLOOR + 10, 1, 8); g.fillRect(0, FLOOR + 18, VIEW.w, 1); }
    g.fillStyle = B.rail; g.fillRect(0, FLOOR - 22, VIEW.w, 3);
    for (let x = 6; x < VIEW.w; x += 52) { g.fillRect(x, FLOOR - 26, 6, 26); g.fillRect(x - 1, FLOOR - 28, 8, 3); }
    return c;
  }

  // ---- one fighter ----
  function fighter(f, time, spec) {
    const P = pose(f, time), J = joints(f, P);
    const body = shadow ? T.ink : spec.body, dark = shadow ? T.ink : spec.dark, line = T.line;
    // Down or out: the whole body tips over its feet.
    let roll = 0;
    if (f.state === "down") roll = -f.face * Math.PI / 2 * Math.min(1, f.t / 0.15);
    else if (f.state === "ko") roll = -f.face * Math.min(Math.PI / 2, f.t * 5);
    else if (f.state === "hurt" && f.launched) roll = -f.face * Math.min(0.9, f.t * 4);
    ctx.save();
    if (roll) { ctx.translate(f.x, f.y); ctx.rotate(roll); ctx.translate(-f.x, -f.y); }
    // Ground shadow.
    if (!shadow) { ctx.globalAlpha = 0.3; ctx.fillStyle = "#000"; ctx.fillRect(px(f.x - 12), FLOOR, 24, 2); ctx.globalAlpha = 1; }
    const w = smooth ? 4.6 : 4, wt = smooth ? 6 : 5;
    // Outline pass (pixel and painted), then the limbs far to near, the blade in the front hand.
    const pass = (o, c1, c2) => {
      limb(J.hip, J.kB, w + o, c2); limb(J.kB, J.fB, w + o - 0.5, c2);
      limb(J.chest, J.eB, w - 0.6 + o, c2); limb(J.eB, J.hB, w - 1 + o, c2);
      limb(J.hip, J.chest, wt + o, c1); limb(J.chest, J.neck, w - 1 + o, c1);
      limb(J.hip, J.kF, w + o, c1); limb(J.kF, J.fF, w - 0.5 + o, c1);
    };
    if (!shadow) pass(2, line, line);
    pass(0, body, dark);
    if (!shadow) disc(J.head[0], J.head[1], LIMB.head + 1, line);
    disc(J.head[0], J.head[1], LIMB.head, shadow ? T.ink : spec.skin);
    if (!shadow) { disc(J.head[0] + f.face * 1.6, J.head[1] - 0.6, 1, line); }
    // Headgear and the cloth tail that streams behind (a sash or a hood's tail), drawn as a short chain.
    headgear(f, J, spec, body);
    tail(f, J, spec, body);
    // Sword arm in front, then the blade.
    if (!shadow) { limb(J.chest, J.eF, w + 1.4, line); limb(J.eF, J.hF, w + 1, line); }
    limb(J.chest, J.eF, w - 0.6, body); limb(J.eF, J.hF, w - 1, body);
    blade(f, J, spec);
    if (painted) { ctx.globalAlpha = 0.35; limb([J.chest[0] + f.face, J.chest[1]], [J.hip[0] + f.face, J.hip[1]], 1.2, T.rim); ctx.globalAlpha = 1; }
    ctx.restore();
    // Trail: the blade's sweep, while it can hit and just after.
    const tr = trails.get(f) ?? []; trails.set(f, tr);
    const m = f.move, swinging = f.state === "attack" && m && f.moveT >= m.startup * 0.7 && f.moveT <= m.startup + m.active + 0.05;
    if (swinging && !roll) tr.push({ a: J.guard, b: J.tip, t: 0.14 });
  }
  function headgear(f, J, spec, body) {
    const [hx, hy] = J.head, r = LIMB.head, face = f.face;
    ctx.fillStyle = shadow ? T.ink : spec.hat ?? body;
    if (spec.gear === "hood") { ctx.beginPath(); ctx.moveTo(hx - face * (r + 3), hy + 2); ctx.lineTo(hx - face * 2, hy - r - 4); ctx.lineTo(hx + face * (r + 1), hy - 1); ctx.closePath(); ctx.fill(); }
    else if (spec.gear === "knot") disc(hx - face * 2, hy - r - 1.5, 2.6, shadow ? T.ink : spec.hat);
    else if (spec.gear === "brim") { ctx.fillRect(px(hx - r - 5), px(hy - r + 1), r * 2 + 10, 2); ctx.beginPath(); ctx.moveTo(hx - r, hy - r + 1); ctx.lineTo(hx, hy - r - 5); ctx.lineTo(hx + r, hy - r + 1); ctx.fill(); }
  }
  function tail(f, J, spec, body) {
    let c = cloth.get(f);
    const anchor = [J.head[0] - f.face * 4, J.head[1] - 1];
    if (!c) { c = Array.from({ length: 6 }, (_, i) => [anchor[0] - f.face * i * 3, anchor[1] + i]); cloth.set(f, c); }
    c[0] = anchor;
    for (let i = 1; i < c.length; i++) {
      const p = c[i], q = c[i - 1], wind = REDUCED ? 0 : Math.sin(frame * 0.15 + i) * 0.6;
      p[0] += (-f.face * 0.8 - (f.vx ?? 0) * 0.004) + wind * 0.3; p[1] += 0.35 + wind * 0.2;
      const dx = p[0] - q[0], dy = p[1] - q[1], d = Math.hypot(dx, dy) || 1;
      p[0] = q[0] + dx / d * 3.4; p[1] = q[1] + dy / d * 3.4;
    }
    for (let i = 1; i < c.length; i++) limb(c[i - 1], c[i], Math.max(1, 3 - i * 0.4), shadow ? T.ink : spec.sash);
  }
  function blade(f, J, spec) {
    const col = shadow ? (f.id === "you" ? T.you : T.rival) : spec.blade;
    if (smooth && (shadow || painted)) { ctx.shadowColor = col; ctx.shadowBlur = shadow ? 8 * S : 4 * S; }
    limb(J.guard, J.tip, smooth ? 1.8 : 1, col);
    ctx.shadowBlur = 0;
    limb([J.hF[0] - (J.tip[0] - J.hF[0]) * 0.12, J.hF[1] - (J.tip[1] - J.hF[1]) * 0.12], J.guard, smooth ? 2.4 : 2, shadow ? T.ink : spec.hilt);
  }

  // ---- one frame ----
  function draw(duel, extra = {}) {
    frame++;
    const dt = extra.dt ?? 1 / 60, specs = extra.specs, time = duel.time;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = smooth;
    ctx.drawImage(bg, 0, 0);
    let sx = 0, sy = 0;
    if (duel.shake > 0 && !REDUCED) { sx = (R() - 0.5) * duel.shake * 8; sy = (R() - 0.5) * duel.shake * 6; }
    ctx.setTransform(S, 0, 0, S, Math.round(sx * S), Math.round(sy * S));
    // Trails under the fighters: ribbons from hilt to tip that fade in a moment.
    for (const [f, tr] of trails) {
      for (const p of tr) p.t -= dt;
      while (tr.length && tr[0].t <= 0) tr.shift();
      const col = shadow ? (f.id === "you" ? T.you : T.rival) : look === "pixel" ? "#ffffff" : (f.id === "you" ? T.you : T.rival);
      for (let i = 1; i < tr.length; i++) {
        const a = tr[i - 1], b = tr[i];
        ctx.globalAlpha = Math.max(0, b.t / 0.14) * (shadow ? 0.75 : 0.55);
        ctx.fillStyle = col;
        ctx.beginPath(); ctx.moveTo(a.a[0], a.a[1]); ctx.lineTo(a.b[0], a.b[1]); ctx.lineTo(b.b[0], b.b[1]); ctx.lineTo(b.a[0], b.a[1]); ctx.closePath(); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    // Afterimages of a dodge.
    for (const f of [duel.b, duel.a]) if (f.state === "dodge" && !REDUCED) { ctx.globalAlpha = 0.25; fighter({ ...f, x: f.x - f.vx * 0.06 }, time, specs[f.id]); ctx.globalAlpha = 1; }
    fighter(duel.b, time, specs.rival);
    fighter(duel.a, time, specs.you);
    // Particles.
    for (const p of parts) {
      p.t -= dt;
      if (p.k === "spark") { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 600 * dt; ctx.globalAlpha = Math.min(1, p.t * 4); limb([p.x, p.y], [p.x - p.vx * 0.02, p.y - p.vy * 0.02], smooth ? 1.4 : 1, p.c); }
      else if (p.k === "dust") { p.x += p.vx * dt; p.y += p.vy * dt; disc(p.x, p.y, p.r, shadow ? "#2a1a24" : T.dust, Math.min(0.6, p.t * 2)); }
      else if (p.k === "ring") { p.r += dt * 120; ctx.globalAlpha = Math.max(0, p.t * 3); ctx.strokeStyle = p.c; ctx.lineWidth = smooth ? 1.5 : 1; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.stroke(); }
      else if (p.k === "star") { ctx.globalAlpha = Math.max(0, p.t * 4); const r = 14 * (1 - p.t * 2); ctx.fillStyle = "#ffffff"; ctx.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, rr = i % 2 ? r * 0.3 : r; ctx.lineTo(p.x + Math.cos(a) * rr, p.y + Math.sin(a) * rr); } ctx.fill(); }
      else if (p.k === "slashmark") { ctx.globalAlpha = Math.max(0, p.t * 5); limb([p.x - Math.cos(p.a) * 12, p.y - Math.sin(p.a) * 12], [p.x + Math.cos(p.a) * 12, p.y + Math.sin(p.a) * 12], smooth ? 2 : 1, "#ffffff"); }
      ctx.globalAlpha = 1;
    }
    for (let i = parts.length - 1; i >= 0; i--) if (parts[i].t <= 0) parts.splice(i, 1);
    // Slow motion: the edges darken and the frame closes to a letterbox.
    ctx.setTransform(S, 0, 0, S, 0, 0);
    if (duel.slowmo > 0) {
      const k = Math.min(1, duel.slowmo * 2);
      ctx.fillStyle = "#000"; ctx.fillRect(0, 0, VIEW.w, 22 * k); ctx.fillRect(0, VIEW.h - 22 * k, VIEW.w, 22 * k);
      if (smooth) { const v = ctx.createRadialGradient(VIEW.w / 2, VIEW.h / 2, 80, VIEW.w / 2, VIEW.h / 2, 300); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, `rgba(0,0,0,${0.5 * k})`); ctx.fillStyle = v; ctx.fillRect(0, 0, VIEW.w, VIEW.h); }
    }
    if (flash > 0) { ctx.globalAlpha = REDUCED ? 0 : flash * 5; ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, VIEW.w, VIEW.h); ctx.globalAlpha = 1; flash -= dt; }
  }
  return { look, canvas, react, draw, get particles() { return parts.length; } };
}
