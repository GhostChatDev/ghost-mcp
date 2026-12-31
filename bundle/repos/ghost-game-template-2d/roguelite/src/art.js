// The art of the 2D action starters (the same file in all five; CI checks that): one world, two looks.
//   pixel    a 480 x 272 canvas shown with hard pixels: stamped sprites with a dark outline, flat palette, dithered sky
//   painted  a 960 x 544 canvas: soft gradients, painted parallax hills and buildings, glowing blades, rim light, haze
// Everything is drawn by code from a theme (colours and shapes) that each game passes in: no image files.
// Drawing never changes the rules: it reads the world and keeps its own particles (Math.random is fine here).
import { TILE, VIEW, SOLID } from "./action.js";

export const LOOKS = { pixel: "Pixel", painted: "Painted" };
const REDUCED = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
const rand = (seed) => () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
const hex = (c) => { const n = parseInt(c.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const mix = (a, b, k) => { const x = hex(a), y = hex(b); return `#${x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join("")}`; };
const shade = (c, k) => (k < 0 ? mix(c, "#000000", -k) : mix(c, "#ffffff", k));

// The default theme; a game passes only what it changes.
export const THEME = {
  sky: ["#141a33", "#3d3a66", "#c87a6a"], sun: { x: 0.72, y: 0.36, r: 30, color: "#ffd7a1" },
  layers: [
    { kind: "mountains", color: "#3a3d66", speed: 0.1, base: 0.62, height: 0.34 },
    { kind: "hills", color: "#2b2d4f", speed: 0.25, base: 0.78, height: 0.22 },
  ],
  haze: "#c87a6a", motes: "#ffe6b0", light: "#ffe7c4",
  tile: { top: "#7cbf6a", body: "#3b3350", dark: "#241f33", line: "#0f0c18", platform: "#9a7350", spike: "#d8dde6", accent: "#ffcf6a" },
  hero: { body: "#2e5fb8", trim: "#e8edf5", skin: "#f1c7a0", hair: "#1d1b2a", scarf: "#ff8a3d", blade: "#6ff7ff", line: "#0b0a14" },
  figures: {},
};
// What each enemy kind looks like (a game can change these in theme.figures).
const FIGURES = {
  hero: { h: 28, bulk: 5.5, head: 4.4, helmet: true, scarf: true, weapon: "saber" },
  grunt: { h: 27, bulk: 5.5, head: 4.2, helmet: true, weapon: "blade", colors: { body: "#7a3b4a", trim: "#d6b46a", skin: "#c99a7a", hair: "#2a1a22" } },
  gunner: { h: 27, bulk: 5.5, head: 4.2, helmet: true, weapon: "gun", colors: { body: "#4a5a3a", trim: "#c8b88a", skin: "#c99a7a", hair: "#202818" } },
  guard: { h: 28, bulk: 5.5, head: 4.2, turban: true, weapon: "sword", colors: { body: "#6a3a6a", trim: "#e0c070", skin: "#b98a68", hair: "#f0e6d0" } },
  brute: { h: 34, bulk: 9, head: 4.4, helmet: true, weapon: "club", colors: { body: "#5a4a3a", trim: "#a08a6a", skin: "#8a9a6a", hair: "#3a2a1a" } },
  boss: { h: 42, bulk: 8, head: 5.2, helmet: true, cape: true, weapon: "glaive", colors: { body: "#2a2a3a", trim: "#e05a4a", skin: "#8a8aa0", hair: "#e05a4a", blade: "#ff6a5a" } },
  flyer: { wings: true, colors: { body: "#5a3a6a", trim: "#c06ad0" } },
  turret: { box: true, colors: { body: "#55606e", trim: "#e0a040" } },
};

export function createArt(look, theme = {}) {
  const T = { ...THEME, ...theme, tile: { ...THEME.tile, ...theme.tile }, hero: { ...THEME.hero, ...theme.hero }, figures: { ...FIGURES, ...theme.figures } };
  const painted = look === "painted", S = painted ? 2 : 1;
  const canvas = document.createElement("canvas");
  canvas.width = VIEW.w * S; canvas.height = VIEW.h * S;
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingEnabled = painted;
  const sky = makeSky(T, S, painted), layers = T.layers.map((l, i) => makeLayer(l, i, T, S, painted));
  const tiles = makeTiles(T, S, painted);
  const parts = [], trails = new WeakMap(), ghosts = [];
  let flash = 0, frame = 0;

  // ---- particles from the world's events ----
  const add = (n, f) => { for (let i = 0; i < n && parts.length < 260; i++) parts.push(f(i)); };
  const R = Math.random;
  function react(events, world) {
    for (const e of events) {
      const x = e.x, y = e.y;
      if (e.type === "hit" || e.type === "spark" || e.type === "reflect" || e.type === "cut") add(e.type === "hit" ? 7 : 4, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 220, vy: (R() - 0.7) * 200, t: 0.25, c: e.type === "hit" ? "#ffffff" : T.tile.accent }));
      else if (e.type === "kill") { add(14, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 300, vy: (R() - 0.8) * 260, t: 0.45, c: R() < 0.5 ? "#fff1c0" : T.tile.accent })); add(6, () => ({ k: "smoke", x: x + (R() - 0.5) * 12, y, vx: (R() - 0.5) * 30, vy: -20 - R() * 30, t: 0.7, r: 4 + R() * 4 })); }
      else if (e.type === "land" && e.hard || e.type === "jump" || e.type === "walljump" || e.type === "roll") add(4, (i) => ({ k: "dust", x: x + (i - 1.5) * 4, y: y - 1, vx: (i - 1.5) * 30, vy: -10 - R() * 20, t: 0.35, r: 2 + R() * 2 }));
      else if (e.type === "dash" || e.type === "jump2") add(3, () => ({ k: "dust", x, y: y - 2, vx: (R() - 0.5) * 40, vy: -R() * 20, t: 0.3, r: 2 + R() * 2 }));
      else if (e.type === "shoot" || e.type === "bigshot" || e.type === "enemyshot") parts.push({ k: "flash", x, y, t: 0.06, r: e.type === "bigshot" ? 10 : 5 });
      else if (e.type === "crumble") add(6, () => ({ k: "chunk", x: x + (R() - 0.5) * 12, y, vx: (R() - 0.5) * 60, vy: -R() * 60, t: 0.9, c: T.tile.body }));
      else if (e.type === "block" || e.type === "parried") { add(6, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 260, vy: (R() - 0.5) * 260, t: 0.2, c: "#ffffff" })); parts.push({ k: "star", x, y, t: 0.18 }); }
      else if (e.type === "boom") { parts.push({ k: "blast", x, y, t: 0.3, r: e.r ?? 20 }); add(12, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 340, vy: (R() - 0.9) * 300, t: 0.5, c: R() < 0.5 ? "#ffd070" : "#ff7a3a" })); add(8, () => ({ k: "smoke", x: x + (R() - 0.5) * 16, y: y - R() * 8, vx: (R() - 0.5) * 40, vy: -30 - R() * 40, t: 0.9, r: 5 + R() * 5 })); }
      else if (e.type === "hurt") flash = 0.15;
      else if (e.type === "burst") add(e.n ?? 10, () => ({ k: "spark", x, y, vx: (R() - 0.5) * 200, vy: (R() - 0.8) * 200, t: 0.5, c: e.color ?? T.tile.accent }));
    }
    if (world?.p?.state === "dash" && frame % 3 === 0) ghosts.push({ x: world.p.x, y: world.p.y, face: world.p.face, t: 0.18, state: "dash", p: world.p });
  }

  // ---- one frame ----
  function draw(world, extra = {}) {
    frame++;
    const dt = extra.dt ?? 1 / 60, cam = world.camera, time = world.time;
    let sx = 0, sy = 0;
    if (world.shake > 0 && !REDUCED) { sx = (R() - 0.5) * world.shake * 6; sy = (R() - 0.5) * world.shake * 6; }
    const ox = Math.round(-cam.x + sx), oy = Math.round(-cam.y + sy);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(sky, 0, 0);
    // Parallax layers, far to near.
    layers.forEach((L, i) => {
      const sp = T.layers[i].speed, w = L.worldW;
      let x = (-(cam.x * sp) % w) * S; if (x > 0) x -= w * S;
      const y = Math.round(-(cam.y * sp * 0.4) * S);
      for (; x < canvas.width; x += w * S) ctx.drawImage(L, Math.round(x), y);
    });
    if (painted) motes(time, cam);
    ctx.setTransform(S, 0, 0, S, ox * S, oy * S);
    drawTiles(world, cam);
    for (const it of world.items) if (!it.taken) drawItem(it, time, world);
    extra.under?.(ctx, S);
    // Ghost images of a dash, enemies, the player, shots.
    for (const g of ghosts) { g.t -= dt; if (g.t > 0) figure(g.p, "hero", { alpha: g.t * 2.5, ghost: true, at: g }); }
    while (ghosts.length && ghosts[0].t <= 0) ghosts.shift();
    for (const e of world.enemies) if (e.alive || e.deadT === undefined || e.deadT > 0) drawEnemy(e, dt, time);
    const p = world.p;
    const blink = p.inv > 0 && p.alive && Math.floor(p.inv * 14) % 2 === 0;
    if (!blink || REDUCED) figure(p, "hero", { alpha: blink ? 0.5 : 1, charge: p.charge, gunAim: p.m.gun ? p.aim : null });
    for (const s of world.shots) drawShot(s, time);
    // Particles.
    for (const q of parts) {
      q.t -= dt; if (q.t <= 0) continue;
      q.x += (q.vx ?? 0) * dt; q.y += (q.vy ?? 0) * dt;
      if (q.k === "spark" || q.k === "chunk") q.vy += 500 * dt;
      if (q.k === "spark") line(q.x, q.y, q.x - (q.vx ?? 0) * 0.02, q.y - (q.vy ?? 0) * 0.02, 1.2, q.c, Math.min(1, q.t * 5));
      else if (q.k === "chunk") rect(q.x - 2, q.y - 2, 4, 4, q.c);
      else if (q.k === "dust" || q.k === "smoke") disc(q.x, q.y, (q.r ?? 3) * (q.k === "smoke" ? 1.6 - q.t : 1), q.k === "smoke" ? "#3a3440" : "#d8cbb8", Math.min(0.7, q.t * 2));
      else if (q.k === "flash") disc(q.x, q.y, q.r, "#fff6d0", 0.9);
      else if (q.k === "blast") { glow(true, "#ff9a3a", 16); disc(q.x, q.y, q.r * (1.2 - q.t * 1.5), "#ffb04a", Math.min(1, q.t * 4)); disc(q.x, q.y, q.r * (0.8 - q.t), "#fff4c0", Math.min(1, q.t * 4)); glow(false); }
      else if (q.k === "star") { line(q.x - 7, q.y, q.x + 7, q.y, 1.5, "#ffffff"); line(q.x, q.y - 7, q.x, q.y + 7, 1.5, "#ffffff"); }
    }
    for (let i = parts.length - 1; i >= 0; i--) if (parts[i].t <= 0) parts.splice(i, 1);
    extra.over?.(ctx, S);
    // Screen-space finish: haze and light (painted), a red flash when hurt.
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (painted) { ctx.globalAlpha = 1; ctx.drawImage(finish, 0, 0); }
    if (flash > 0) { flash -= dt; ctx.fillStyle = `rgba(255,40,40,${Math.max(0, flash) * 1.6})`; ctx.fillRect(0, 0, canvas.width, canvas.height); }
    if (extra.fade) { ctx.fillStyle = `rgba(0,0,0,${extra.fade})`; ctx.fillRect(0, 0, canvas.width, canvas.height); }
    ctx.globalAlpha = 1;
  }

  // ---- drawing helpers in world units (the transform scales them) ----
  function rect(x, y, w, h, c, a = 1) { ctx.globalAlpha = a; ctx.fillStyle = c; if (painted) ctx.fillRect(x, y, w, h); else ctx.fillRect(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h))); ctx.globalAlpha = 1; }
  function disc(x, y, r, c, a = 1) {
    ctx.globalAlpha = a; ctx.fillStyle = c;
    if (painted) { ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); }
    else { const R0 = Math.max(0.5, r); for (let yy = -Math.floor(R0); yy <= Math.floor(R0); yy++) { const w = Math.floor(Math.sqrt(R0 * R0 - yy * yy) + 0.35); ctx.fillRect(Math.round(x) - w, Math.round(y) + yy, w * 2 + 1, 1); } }
    ctx.globalAlpha = 1;
  }
  // A thick line: stamped squares in the pixel look (hard edges), a round-capped stroke when painted.
  function line(x0, y0, x1, y1, th, c, a = 1) {
    ctx.globalAlpha = a;
    if (painted) { ctx.strokeStyle = c; ctx.lineWidth = th; ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); }
    else {
      ctx.fillStyle = c;
      const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 1.5)), s = Math.max(1, Math.round(th)), h = Math.floor(s / 2);
      for (let i = 0; i <= n; i++) ctx.fillRect(Math.round(x0 + (x1 - x0) * i / n) - h, Math.round(y0 + (y1 - y0) * i / n) - h, s, s);
    }
    ctx.globalAlpha = 1;
  }
  function glow(on, color, blur) { if (!painted) return; ctx.shadowColor = on ? color : "transparent"; ctx.shadowBlur = on ? blur * S : 0; }

  // ---- tiles ----
  function drawTiles(world, cam) {
    const lv = world.lv;
    const c0 = Math.floor(cam.x / TILE) - 1, c1 = Math.ceil((cam.x + VIEW.w) / TILE) + 1, r0 = Math.floor(cam.y / TILE) - 1, r1 = Math.ceil((cam.y + VIEW.h) / TILE) + 1;
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
      if (c < 0 || c >= lv.W || r < 0 || r >= lv.H) continue;
      const t = lv.get(c, r);
      if (!t) continue;
      const x = c * TILE, y = r * TILE, v = (c * 7 + r * 13) & 3;
      let sprite;
      if (t === 1 || t === 4) sprite = SOLID(lv.get(c, r - 1)) || (r > 0 && lv.get(c, r - 1) === 6) ? tiles.inner[v] : tiles.top[v];
      else if (t === 2) sprite = tiles.platform; else if (t === 3) sprite = tiles.spike; else if (t === 5) sprite = tiles.gate; else if (t === 6) sprite = tiles.door;
      if (t === 4) { const l = world.loose.get(`${c},${r}`); const j = l && !REDUCED ? (R() - 0.5) * 1.5 : 0; ctx.drawImage(tiles.loose, x + j, y, TILE, TILE); continue; }
      ctx.drawImage(sprite, x, y, TILE, TILE);
      if (t === 1) {                                   // edges facing open space
        const open = (cc, rr) => !SOLID(lv.get(cc, rr)) && lv.get(cc, rr) !== 6;
        if (painted) {
          ctx.globalAlpha = 0.35; ctx.fillStyle = T.tile.line;
          if (open(c - 1, r)) ctx.fillRect(x, y, 1.5, TILE); if (open(c + 1, r)) ctx.fillRect(x + TILE - 1.5, y, 1.5, TILE);
          if (open(c, r + 1)) ctx.fillRect(x, y + TILE - 2, TILE, 2); ctx.globalAlpha = 1;
        } else {
          ctx.fillStyle = T.tile.line;
          if (open(c - 1, r)) ctx.fillRect(x, y, 1, TILE); if (open(c + 1, r)) ctx.fillRect(x + TILE - 1, y, 1, TILE);
          if (open(c, r + 1)) ctx.fillRect(x, y + TILE - 1, TILE, 1);
        }
      }
    }
  }

  // ---- items (by their letter; a game can draw its own in extra.under) ----
  function drawItem(it, time, world) {
    const x = it.x, y = it.y, bob = REDUCED ? 0 : Math.sin(time * 3 + it.c) * 1.5, A = T.tile.accent;
    switch (it.ch) {
      case "o": { const w = 3 + Math.abs(Math.sin(time * 4 + it.c)) * 2; glow(true, A, 6); poly([[x, y - 5 + bob], [x + w, y + bob], [x, y + 5 + bob], [x - w, y + bob]], A); glow(false); rect(x - 1, y - 3 + bob, 1, 2, "#ffffff"); break; }
      case "h": disc(x - 2, y - 1 + bob, 2.6, "#ff5a6a"); disc(x + 2, y - 1 + bob, 2.6, "#ff5a6a"); poly([[x - 4.5, y + bob], [x + 4.5, y + bob], [x, y + 5 + bob]], "#ff5a6a"); rect(x - 2, y - 2 + bob, 1, 1, "#ffd0d6"); break;
      case "w": rect(x - 6, y - 4 + bob, 12, 9, "#6a5236"); rect(x - 6, y - 4 + bob, 12, 2, "#9a7a4e"); rect(x - 2, y - 1 + bob, 4, 4, A); break;
      case "a": glow(true, "#9af7ff", 10); disc(x, y + bob, 5, "#9af7ff", 0.9); glow(false); disc(x - 1.5, y - 1.5 + bob, 1.6, "#ffffff"); break;
      case "k": disc(x - 3, y + bob, 2.6, A); rect(x - 1, y - 0.6 + bob, 7, 1.6, A); rect(x + 3.5, y + bob, 1.4, 3, A); break;
      case "c": rect(x - 1.5, y - 1, 3, 8, "#efe6d0"); glow(true, "#ffb040", 8); disc(x, y - 3 + (REDUCED ? 0 : Math.sin(time * 14 + it.c) * 0.5), 2, "#ffb040"); glow(false); break;
      case "p": rect(x - 7, y + 6, 14, 2, world.gatesT > 0 ? "#6a6a6a" : "#b0a080"); break;
      case "l": {                                              // a lantern on a post: dark until lit (it.on)
        rect(x - 1, y - 16, 2, 24, T.tile.dark); rect(x - 1, y - 16, 7, 1.5, T.tile.dark); rect(x + 4.5, y - 15, 1, 2, T.tile.line);
        rect(x + 2, y - 13, 6, 7, T.tile.line);
        if (it.on) { glow(true, A, 14); rect(x + 3, y - 12, 4, 5, A); glow(false); disc(x + 5, y - 9.5, 1.2, "#ffffff", 0.8); }
        else rect(x + 3, y - 12, 4, 5, T.tile.body);
        break;
      }
      case "E": { rect(x - 9, y - 26 + 8, 18, 26, T.tile.dark); rect(x - 7, y - 24 + 8, 14, 24, "#0a0812"); glow(true, A, 10); rect(x - 7, y - 24 + 8, 14, 2, A); glow(false); break; }
      case "C": rect(x - 1, y - 14, 2, 22, "#d0d0d0"); poly([[x + 1, y - 14], [x + 10, y - 11], [x + 1, y - 8]], it.on ? A : "#7a8aa0"); break;
      case "S": glow(true, "#8af0ff", 8); poly([[x, y - 14 + bob], [x + 5, y - 4 + bob], [x, y + 6 + bob], [x - 5, y - 4 + bob]], "#8af0ff"); glow(false); rect(x - 7, y + 6, 14, 2, T.tile.dark); break;
      case "H": rect(x - 4, y - 6, 8, 14, "#c8b090"); disc(x, y - 9, 3, "#e8c8a0"); line(x - 5, y - 2, x + 5, y + 2, 1, "#5a3a2a"); line(x - 5, y + 2, x + 5, y - 2, 1, "#5a3a2a"); break;
      case "F": rect(x - 1, y - 30 + 8, 2, 30, "#e8edf3"); rect(x + 1, y - 30 + 8, 12, 8, A); break;
      default: if (it.draw) it.draw(ctx, S, time);
    }
  }
  function poly(pts, c, a = 1) { ctx.globalAlpha = a; ctx.fillStyle = c; ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); ctx.fill(); ctx.globalAlpha = 1; }

  // ---- shots ----
  function drawShot(s, time) {
    if (s.kind === "bullet") { glow(true, T.hero.blade, 6); line(s.x - s.vx * 0.012, s.y - s.vy * 0.012, s.x, s.y, 2.2, "#fff6c0"); glow(false); }
    else if (s.kind === "big") { glow(true, T.hero.blade, 14); disc(s.x, s.y, 6 + Math.sin(time * 30) * 0.8, T.hero.blade, 0.9); disc(s.x, s.y, 3, "#ffffff"); glow(false); }
    else if (s.kind === "thrown") { const a = s.spin; for (const k of [0, Math.PI / 2]) line(s.x - Math.cos(a + k) * 5, s.y - Math.sin(a + k) * 5, s.x + Math.cos(a + k) * 5, s.y + Math.sin(a + k) * 5, 2, "#d8dde6"); disc(s.x, s.y, 1.5, T.tile.accent); }
    else if (s.kind === "arrow") { line(s.x - Math.sign(s.vx) * 7, s.y, s.x, s.y, 1.4, "#e0d0b0"); rect(s.x - 1, s.y - 1, 2, 2, "#ffffff"); }
    else if (s.kind === "grenade") { disc(s.x, s.y, 2.5, "#4a5a3a"); rect(s.x - 0.5, s.y - 4, 1, 2, "#d0d0d0"); }
    else if (s.kind === "wave") { glow(true, "#ff7a3a", 10); poly([[s.x - 5, s.y + 8], [s.x, s.y - 10 - Math.sin(time * 40) * 2], [s.x + 5, s.y + 8]], "#ff9a4a", 0.9); glow(false); }
    else { glow(true, "#ff5a3a", 8); disc(s.x, s.y, s.r, "#ff7a4a"); disc(s.x, s.y, s.r * 0.45, "#fff0c0"); glow(false); }
  }

  // ---- figures: a small skeleton posed by state, drawn as stamped pixel limbs or painted strokes ----
  function drawEnemy(e, dt, time) {
    if (!e.alive) { e.deadT = (e.deadT ?? 0.5) - dt; if (e.deadT <= 0) return; }
    if (e.k.boss && !e.awake && !e.alive) return;
    const spec = T.figures[e.k.look ?? e.kind] ?? T.figures.grunt;
    const a = e.alive ? 1 : Math.max(0, e.deadT * 2);
    if (spec.wings) return bat(e, spec, time, a);
    if (spec.box) return turret(e, spec, a);
    if (spec.vehicle) return vehicle(e, spec, time, a);
    figure(e, e.k.look ?? e.kind, { alpha: a, white: e.hitT > 0 });
  }
  function bat(e, spec, time, a) {
    const c = e.hitT > 0 ? "#ffffff" : spec.colors.body, flap = REDUCED ? 0.5 : Math.sin(time * 18 + e.id) * 0.5 + 0.5, x = e.x, y = e.y - e.h / 2;
    for (const s of [-1, 1]) { poly([[x, y], [x + s * 9, y - 6 + flap * 9], [x + s * 5, y + 2]], painted ? spec.colors.trim : c, a); line(x, y, x + s * 9, y - 6 + flap * 9, 1.2, T.hero.line, a); }
    disc(x, y, 4, c, a); rect(x + e.face * 1.5 - 0.5, y - 1.5, 1.2, 1.2, "#ffe0a0", a);
  }
  function turret(e, spec, a) {
    const c = e.hitT > 0 ? "#ffffff" : spec.colors.body, x = e.x, y = e.y;
    const ang = Math.atan2((lastPlayer.y - 14) - (y - 9), lastPlayer.x - x);
    rect(x - 7, y - 8, 14, 8, T.hero.line, a); rect(x - 6, y - 7, 12, 7, c, a);
    disc(x, y - 9, 5, c, a); line(x, y - 9, x + Math.cos(ang) * 10, y - 9 + Math.sin(ang) * 10, 3, T.hero.line, a); line(x, y - 9, x + Math.cos(ang) * 9, y - 9 + Math.sin(ang) * 9, 1.6, spec.colors.trim, a);
  }
  // A tank (or any vehicle): hull, turning treads, a turret whose barrel follows the player.
  function vehicle(e, spec, time, a) {
    const c = e.hitT > 0 ? "#ffffff" : spec.colors.body, tr = spec.colors.trim, L = T.hero.line, x = e.x, y = e.y, w = e.w, h = e.h;
    const roll = REDUCED ? 0 : (e.x * 0.6) % 6;
    rect(x - w / 2 - 1, y - h * 0.38 - 1, w + 2, h * 0.38 + 1, L, a);                              // treads
    rect(x - w / 2, y - h * 0.38, w, h * 0.38, shade(spec.colors.body, -0.45), a);
    for (let k = -w / 2 + 3; k < w / 2 - 2; k += 6) disc(x + k + (roll % 6) * 0, y - h * 0.19, 2.6, shade(spec.colors.body, -0.15), a);
    for (let k = -w / 2; k < w / 2; k += 3) rect(x + k + (roll % 3), y - 1.5, 1.5, 1.5, shade(spec.colors.body, -0.6), a);
    poly([[x - w / 2 - 2, y - h * 0.38], [x + w / 2 + 2, y - h * 0.38], [x + w / 2 - 4, y - h * 0.66], [x - w / 2 + 6, y - h * 0.66]], L, a);   // hull
    poly([[x - w / 2, y - h * 0.4], [x + w / 2, y - h * 0.4], [x + w / 2 - 5, y - h * 0.64], [x - w / 2 + 7, y - h * 0.64]], c, a);
    if (painted) poly([[x - w / 2 + 7, y - h * 0.64], [x + w / 2 - 5, y - h * 0.64], [x + w / 2 - 6, y - h * 0.58], [x - w / 2 + 8, y - h * 0.58]], shade(spec.colors.body, 0.3), a * 0.8);
    rect(x - w / 2 + 4, y - h * 0.5, w - 8, 1.5, tr, a);
    const tx = x + 2, ty = y - h * 0.74, ang = Math.atan2((lastPlayer.y - 12) - ty, lastPlayer.x - tx), A = Math.max(Math.PI * 0.75, Math.min(Math.PI * 1.15, ang < 0 ? ang + Math.PI * 2 : ang));
    line(tx, ty, tx + Math.cos(A) * 26, ty + Math.sin(A) * 26, 5.5, L, a); line(tx, ty, tx + Math.cos(A) * 25, ty + Math.sin(A) * 25, 3.5, shade(spec.colors.body, -0.1), a);
    disc(tx, ty, 9.5, L, a); disc(tx, ty, 8.5, c, a); rect(tx - 6, ty - 1, 12, 1.5, tr, a);
    if (painted) disc(tx - 2.5, ty - 3.5, 3, shade(spec.colors.body, 0.35), a * 0.6);
    if (e.flash > 0) { glow(true, "#ffd070", 14); disc(tx + Math.cos(A) * 28, ty + Math.sin(A) * 28, 5, "#fff0b0", a); glow(false); }
  }
  let lastPlayer = { x: 0, y: 0 };
  function figure(b, kind, o = {}) {
    if (kind === "hero") lastPlayer = b;
    const spec = { h: 26, bulk: 5, head: 4, weapon: "blade", ...T.figures[kind] };
    const col = kind === "hero" ? { ...T.hero, ...spec.colors } : { ...T.hero, ...spec.colors };
    const at = o.at ?? b, face = at.face ?? b.face ?? 1, H = spec.h ?? b.h, bulk = spec.bulk ?? 4;
    const state = o.ghost ? "dash" : b.state ?? "idle";
    const P = pose(b, state, H, spec);
    const X = (dx) => at.x + dx * face, Y = (dy) => at.y + dy;
    const pt = (j) => [X(j[0]), Y(j[1])];
    const white = o.white, ghost = o.ghost;
    const C = (c) => (white ? "#ffffff" : ghost ? T.hero.blade : c);
    ctx.globalAlpha = o.alpha ?? 1;
    const alpha = o.alpha ?? 1;
    // Ground shadow.
    if (!ghost && b.onGround !== false && state !== "ledge" && state !== "climb") { ctx.globalAlpha = 0.25 * alpha; ctx.fillStyle = "#000"; if (painted) { ctx.beginPath(); ctx.ellipse(at.x, at.y, H * 0.32, 1.6, 0, 0, Math.PI * 2); ctx.fill(); } else ctx.fillRect(Math.round(at.x - H * 0.3), Math.round(at.y), Math.round(H * 0.6), 1); }
    ctx.globalAlpha = 1;
    // A scarf, hair or cape that trails behind (visual only).
    if ((spec.scarf || spec.cape || spec.tail) && !ghost) cloth(b, at, P, spec, col, face, alpha);
    const seg = (a, z, th, c) => [pt(a), pt(z), th, c];
    const groups = [
      [seg(P.sh, P.elB, bulk - 1, shade(col.body, -0.25)), seg(P.elB, P.haB, bulk - 1.5, C(col.skin)), seg(P.hip, P.knB, bulk, shade(col.body, -0.3)), seg(P.knB, P.ftB, bulk - 0.5, shade(col.trim, -0.35))],
      [seg(P.hip, P.knF, bulk, col.body), seg(P.knF, P.ftF, bulk - 0.5, col.trim), seg(P.hip, P.sh, bulk + 1.5, col.body)],
      [seg(P.sh, P.elF, bulk - 1, shade(col.body, 0.08)), seg(P.elF, P.haF, bulk - 1.5, C(col.skin))],
    ];
    const outline = col.line ?? "#0b0a14";
    groups.forEach((g, gi) => {
      for (const [a, z, th] of g) line(a[0], a[1], z[0], z[1], th + (painted ? 1.4 : 2), ghost ? T.hero.blade : outline, alpha * (ghost ? 0.5 : 1));
      for (const [a, z, th, c] of g) {
        line(a[0], a[1], z[0], z[1], th, C(c), alpha);
        if (painted && !white && !ghost) line(a[0] - 0.4, a[1] - 0.5, z[0] - 0.4, z[1] - 0.5, th * 0.35, shade(c, 0.35), alpha * 0.7);
      }
      if (gi === 1) head(pt(P.head), spec, col, face, C, alpha, outline, ghost);
      if (gi === 1 && !ghost) weaponBack(b, spec, col, pt, P, face, alpha);
    });
    if (!ghost) weapon(b, spec, col, pt, P, face, alpha, o);
    if (painted && !white && !ghost) {                          // rim light on the side toward the light
      ctx.globalAlpha = 0.35 * alpha; ctx.strokeStyle = T.light; ctx.lineWidth = 0.8; ctx.beginPath();
      const [hx, hy] = pt(P.head); ctx.arc(hx, hy, spec.head + 0.3, -Math.PI * 0.9, -Math.PI * 0.2); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
  function head([hx, hy], spec, col, face, C, alpha, outline, ghost) {
    const r = spec.head;
    disc(hx, hy, r + (painted ? 0.7 : 1), ghost ? T.hero.blade : outline, alpha * (ghost ? 0.5 : 1));
    disc(hx, hy, r, C(col.skin), alpha);
    if (ghost) return;
    if (spec.helmet) { ctx.globalAlpha = alpha; ctx.fillStyle = C(col.body); ctx.beginPath(); ctx.arc(hx, hy, r + 0.2, Math.PI * 0.95, Math.PI * 2.05); ctx.fill(); rect(hx - r, hy - 0.6, r * 2, 1.2, C(col.trim), alpha); if (painted) disc(hx - face * 0.8, hy - r * 0.55, r * 0.35, shade(col.body, 0.4), alpha * 0.6); }
    else if (spec.turban) { ctx.globalAlpha = alpha; ctx.fillStyle = C(col.hair); ctx.beginPath(); ctx.arc(hx, hy - 0.6, r + 0.8, Math.PI, Math.PI * 2); ctx.fill(); rect(hx - r - 0.5, hy - 1.2, r * 2 + 1, 1.4, C(col.trim), alpha); }
    else { ctx.globalAlpha = alpha; ctx.fillStyle = C(col.hair); ctx.beginPath(); ctx.arc(hx, hy - 0.3, r + 0.3, Math.PI * 1.05, Math.PI * 2.0); ctx.fill(); }
    rect(hx + face * (r * 0.45) - 0.5, hy - 0.2, 1, 1.3, spec.eyes ?? (spec.helmet && spec.cape ? "#ff6a5a" : "#14101c"), alpha);
    ctx.globalAlpha = 1;
  }
  function cloth(b, at, P, spec, col, face, alpha) {
    let tr = trails.get(b);
    const [nx, ny] = [at.x + P.sh[0] * face - face * 1, at.y + P.sh[1] + 1];
    const n = spec.cape ? 5 : 7, segL = spec.cape ? 4 : 3;
    if (!tr || Math.abs(tr[0].x - nx) > 40 || Math.abs(tr[0].y - ny) > 40) { tr = Array.from({ length: n }, (_, i) => ({ x: nx - face * i * segL, y: ny })); trails.set(b, tr); }
    tr[0].x = nx; tr[0].y = ny;
    for (let i = 1; i < n; i++) {
      const q = tr[i], pr = tr[i - 1];
      q.y += REDUCED ? 0.4 : 0.6 + Math.sin(performance.now() / 160 + i) * 0.15; q.x -= face * 0.25;
      const dx = q.x - pr.x, dy = q.y - pr.y, d = Math.hypot(dx, dy) || 1;
      q.x = pr.x + dx / d * segL; q.y = pr.y + dy / d * segL;
    }
    const c = spec.cape ? col.trim : col.scarf ?? col.trim;
    if (painted) {
      ctx.globalAlpha = alpha; ctx.strokeStyle = shade(c, -0.25); ctx.lineCap = "round"; ctx.lineJoin = "round";
      for (let i = 1; i < n; i++) { ctx.lineWidth = (spec.cape ? 7 : 3) * (1 - i / n * 0.6); ctx.beginPath(); ctx.moveTo(tr[i - 1].x, tr[i - 1].y); ctx.lineTo(tr[i].x, tr[i].y); ctx.stroke(); }
      ctx.strokeStyle = c;
      for (let i = 1; i < n; i++) { ctx.lineWidth = (spec.cape ? 5.5 : 2) * (1 - i / n * 0.6); ctx.beginPath(); ctx.moveTo(tr[i - 1].x, tr[i - 1].y - 0.4); ctx.lineTo(tr[i].x, tr[i].y - 0.4); ctx.stroke(); }
    } else {
      for (let i = 1; i < n; i++) line(tr[i - 1].x, tr[i - 1].y, tr[i].x, tr[i].y, (spec.cape ? 5 : 2) + 2, col.line ?? "#0b0a14", alpha);
      for (let i = 1; i < n; i++) line(tr[i - 1].x, tr[i - 1].y, tr[i].x, tr[i].y, spec.cape ? 5 : 2, c, alpha);
    }
    ctx.globalAlpha = 1;
  }
  function weaponBack() { /* room for sheathed weapons */ }
  function weapon(b, spec, col, pt, P, face, alpha, o) {
    const [hx, hy] = pt(P.haF), [ex, ey] = pt(P.elF);
    const ang = Math.atan2(hy - ey, hx - ex);
    const w = spec.weapon, attacking = b.state === "attack" || b.state === "strike";
    const blade = col.blade ?? T.hero.blade;
    if (w === "saber" || w === "sword" || w === "blade" || w === "glaive") {
      const len = w === "glaive" ? 20 : w === "saber" ? 14 : 12;
      const a = attacking || b.state === "guard" || b.state === "windup" || b.state === "block" ? ang : Math.PI / 2 + face * 0.5;
      const tx = hx + Math.cos(a) * len, ty = hy + Math.sin(a) * len;
      const energy = w === "saber" || w === "glaive";
      if (energy) glow(true, blade, 8);
      line(hx, hy, tx, ty, energy ? 2.4 : 1.6, energy ? blade : "#dfe4ec", alpha);
      if (energy) line(hx, hy, tx, ty, 0.9, "#ffffff", alpha);
      glow(false);
      // The swing: a crescent where the blade has been.
      if (b === lastPlayer && b.attackT > 0 && b.m?.melee) slashArc(b, face, blade);
      if (b.state === "strike") slashArcEnemy(b, face);
    } else if (w === "gun" || (b === lastPlayer && b.m?.gun && !b.m?.melee)) {
      const aim = o.gunAim ?? [Math.cos(ang), Math.sin(ang)];
      const ax = b === lastPlayer ? hx : hx, ay = hy;
      const dx = b === lastPlayer ? aim[0] * (aim[0] || aim[1] ? 1 : face) : face, dy = b === lastPlayer ? aim[1] : 0;
      line(ax, ay, ax + dx * 9, ay + dy * 9, 3.2, col.line ?? "#111", alpha); line(ax, ay, ax + dx * 8, ay + dy * 8, 1.8, "#8a96a8", alpha);
    } else if (w === "club") line(hx, hy, hx + Math.cos(ang) * 14, hy + Math.sin(ang) * 14, 4, "#6a4a2a", alpha);
    else if (w === "whip" && b === lastPlayer) whip(b, hx, hy, face);
    if (b === lastPlayer && b.m?.gun && b.m?.melee && b.m.gun.charge && o.charge > 0.3) { glow(true, blade, 12); disc(hx, hy, 2 + Math.min(1, o.charge / b.m.gun.charge) * 4, blade, 0.5 + 0.3 * Math.sin(performance.now() / 40)); glow(false); }
  }
  function slashArc(b, face, color) {
    const m = b.m.melee, k = 1 - b.attackT / b.swing, [a0, a1] = m.active ?? [0.2, 0.7];
    if (k < a0 * 0.6 || k > a1 + 0.15) return;
    const cx = b.x + face * 3, cy = b.y - b.h * 0.55, r = m.reach + 4;
    const from = b.combo % 2 ? 1.1 : -1.4, to = b.combo % 2 ? -1.2 : 1.1, cur = from + (to - from) * Math.min(1, (k - a0 * 0.6) / (a1 - a0 * 0.6));
    const steps = 10;
    if (painted) {
      glow(true, color, 12);
      ctx.beginPath();
      for (let i = 0; i <= steps; i++) { const a = from + (cur - from) * i / steps; ctx.lineTo(cx + Math.cos(a) * r * face, cy + Math.sin(a) * r * 0.9); }
      for (let i = steps; i >= 0; i--) { const a = from + (cur - from) * i / steps; const rr = r * (0.55 + 0.35 * (i / steps)); ctx.lineTo(cx + Math.cos(a) * rr * face, cy + Math.sin(a) * rr * 0.9); }
      const g = ctx.createRadialGradient(cx, cy, r * 0.4, cx, cy, r); g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(0.75, color); g.addColorStop(1, "#ffffff");
      ctx.fillStyle = g; ctx.globalAlpha = 0.85; ctx.fill(); ctx.globalAlpha = 1; glow(false);
    } else {
      for (let i = 0; i <= steps * 2; i++) {
        const a = from + (cur - from) * i / (steps * 2), x = cx + Math.cos(a) * r * face, y = cy + Math.sin(a) * r * 0.9;
        const th = 1 + 2 * (i / (steps * 2));
        rect(x - th / 2, y - th / 2, th, th, i > steps * 1.6 ? "#ffffff" : color);
      }
    }
  }
  function slashArcEnemy(b, face) { const cx = b.x + face * 6, cy = b.y - b.h * 0.55; for (let i = 0; i <= 8; i++) { const a = -1 + i * 0.25; rect(cx + Math.cos(a) * 16 * face - 1, cy + Math.sin(a) * 14 - 1, 2, 2, "#ffd0a0", 0.8); } }
  function whip(b, hx, hy, face) {
    const m = b.m.melee, k = b.attackT > 0 ? 1 - b.attackT / b.swing : 0, [a0, a1] = m.active ?? [0.35, 0.7];
    if (b.attackT <= 0) return;
    const ext = k < a0 ? -0.3 : Math.min(1, (k - a0) / 0.12), len = m.reach * Math.max(0.15, ext);
    let px = hx, py = hy;
    const n = 9;
    for (let i = 1; i <= n; i++) {
      const s = i / n, x = hx + face * (ext < 0 ? -s * 10 : s * len), y = hy - (ext < 0 ? s * 10 : 0) + Math.sin(s * 6 + k * 20) * (1 - ext) * 3;
      line(px, py, x, y, 2.2, "#3a2a1a"); line(px, py, x, y, 1.1, "#c89a5a"); px = x; py = y;
    }
    if (ext >= 1) { glow(true, "#fff0a0", 6); disc(px, py, 1.8, "#fff0a0"); glow(false); }
  }
  // The pose: joints relative to the feet (x forward, y down), from the body's state and a clock.
  function pose(b, state, H, spec) {
    const leg = H * 0.46, th = leg * 0.52, sh = leg * 0.48, torso = H * 0.3, arm = H * 0.17, fore = H * 0.16;
    let lean = 0, hipY = -leg, tF = 0.05, sF = 0, tB = -0.05, sB = 0, aF = 0.2, fF = -0.35, aB = -0.15, fB = -0.3;
    const t = b.t ?? performance.now() / 1000;
    if (state === "run") {
      const ph = (b.runDist ?? t * 120) / (H * 0.95) * Math.PI;
      tF = Math.sin(ph) * 0.8; tB = -tF; sF = -Math.max(0, Math.cos(ph)) * 1.1 - 0.2; sB = -Math.max(0, -Math.cos(ph)) * 1.1 - 0.2;
      aF = -Math.sin(ph) * 0.9; aB = Math.sin(ph) * 0.9; fF = -1.2; fB = -1.2; lean = 0.18; hipY += Math.abs(Math.cos(ph)) * -1.2;
    } else if (state === "jump" || state === "jump2") { tF = 0.9; sF = -1.3; tB = -0.2; sB = -0.5; aF = -2.3; fF = -0.3; aB = -0.6; fB = -0.8; lean = 0.05; }
    else if (state === "fall") { tF = 0.4; sF = -0.4; tB = -0.3; sB = -0.3; aF = -1.9; fF = -0.6; aB = 1.4; fB = -0.4; }
    else if (state === "dash") { lean = 0.55; tF = 1.1; sF = -0.5; tB = -0.9; sB = -0.9; aF = -1.0; fF = -0.6; aB = -1.5; fB = -0.4; hipY += 3; }
    else if (state === "roll") { lean = 1.2; tF = 1.6; sF = -2.4; tB = 1.3; sB = -2.2; aF = 1.0; fF = -1.4; aB = 0.6; fB = -1.4; hipY += 8; }
    else if (state === "crouch") { lean = 0.35; tF = 1.4; sF = -2.0; tB = 0.9; sB = -1.6; aF = 0.9; fF = -0.6; aB = 0.3; fB = -0.6; hipY += leg * 0.42; }
    else if (state === "wall") { lean = -0.15; tF = 0.3; sF = -0.6; tB = 0.6; sB = -0.9; aF = -2.6; fF = 0.1; aB = -1.2; fB = -0.8; }
    else if (state === "ledge" || state === "climb") { const k = state === "climb" ? Math.min(1, 1 - (b.climbT ?? 0) / (b.m?.climbTime ?? 0.3)) : 0; aF = -2.9 + k * 1.5; fF = 0; aB = -2.8 + k * 1.3; fB = 0; tF = 0.1 + k; sF = -k * 1.5; tB = -0.1 + k * 0.6; sB = -0.2; hipY -= k * H * 0.5; }
    else if (state === "hurt" || state === "stagger") { lean = -0.4; aF = -2.0; fF = -0.5; aB = 1.2; fB = -0.3; tF = 0.3; tB = -0.4; }
    else if (state === "dead") { lean = -1.4; hipY += leg * 0.8; tF = 1.4; tB = 1.6; aF = -2.6; aB = -2.2; }
    else if (state === "attack") {
      const m = b.m?.melee, k = m ? 1 - b.attackT / b.swing : 0.5, odd = (b.combo ?? 0) % 2;
      const sw = odd ? 1.4 - k * 3.2 : -2.4 + k * 3.6;
      aF = sw; fF = -0.3; aB = -0.4; fB = -0.9; lean = 0.2 + k * 0.15; tF = 0.6; sF = -0.5; tB = -0.5; sB = -0.3;
      if (!b.onGround) { tF = 0.9; sF = -1.2; tB = -0.1; sB = -0.6; }
    } else if (state === "windup") { aF = -2.6; fF = -0.6; lean = -0.15; tF = 0.4; tB = -0.4; }
    else if (state === "strike") { aF = 0.9; fF = -0.1; lean = 0.35; tF = 0.8; sF = -0.4; tB = -0.6; }
    else if (state === "guard" || state === "block") { aF = state === "block" ? -2.0 : -1.2; fF = -1.0; aB = -0.3; fB = -0.8; tF = 0.5; sF = -0.3; tB = -0.4; sB = -0.1; lean = 0.1; }
    else if (state === "charge") { lean = 0.5; const ph = t * 14; tF = Math.sin(ph) * 0.8; tB = -tF; sF = -0.6; sB = -0.6; aF = 0.8; aB = -0.8; }
    else { hipY += Math.sin(t * 2.4) * 0.5; aF = 0.25 + Math.sin(t * 2.4) * 0.05; }
    // Holding a gun: both arms along the aim (angle 0 points down, PI / 2 forward, PI up; see L below).
    if (b.m?.gun && !b.m?.melee && state !== "dead" && state !== "roll" && state !== "ledge" && state !== "climb") { const a = Math.atan2(b.aim?.[1] ?? 0, Math.abs(b.aim?.[0] ?? 1) || 0.0001); aF = Math.PI / 2 - a; fF = 0; aB = Math.PI / 2 - a - 0.5; fB = 0.6; }
    if (spec.weapon === "gun" && b !== lastPlayer && state !== "dead") { aF = Math.PI / 2; fF = 0; aB = Math.PI / 2 - 0.5; fB = 0.6; }
    const hip = [0, hipY], L = (o, a, l) => [o[0] + Math.sin(a) * l, o[1] + Math.cos(a) * l];
    const knF = L(hip, tF, th), ftF = L(knF, tF + sF, sh), knB = L(hip, tB, th), ftB = L(knB, tB + sB, sh);
    const shp = [hip[0] + Math.sin(lean) * torso, hip[1] - Math.cos(lean) * torso];
    const head = [shp[0] + Math.sin(lean) * (spec.head + 1.5), shp[1] - Math.cos(lean) * (spec.head + 1.5)];
    const elF = L(shp, aF, arm), haF = L(elF, aF + fF, fore), elB = L(shp, aB, arm), haB = L(elB, aB + fB, fore);
    return { hip, knF, ftF, knB, ftB, sh: shp, head, elF, haF, elB, haB };
  }

  // ---- painted dust in the air ----
  function motes(time, cam) {
    if (!T.motes) return;
    ctx.fillStyle = T.motes;
    for (let i = 0; i < 26; i++) {
      const x = ((i * 97.3 + time * (6 + (i % 5) * 2) - cam.x * 0.6) % VIEW.w + VIEW.w) % VIEW.w, y = ((i * 53.7 + Math.sin(time * 0.6 + i) * 10 - cam.y * 0.3) % VIEW.h + VIEW.h) % VIEW.h;
      ctx.globalAlpha = 0.25 + 0.25 * Math.sin(time * 1.3 + i * 2); ctx.beginPath(); ctx.arc(x * S, y * S, (i % 3) * 0.6 + 0.8, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }
  const finish = painted ? makeFinish(T, canvas.width, canvas.height) : null;
  return { look, canvas, scale: S, draw, react, theme: T, get particles() { return parts.length; } };
}

// ---- pre-rendered pieces (made once per look) ---------------------------------------------------------------------
function makeCanvas(w, h) { const c = document.createElement("canvas"); c.width = Math.ceil(w); c.height = Math.ceil(h); return c; }
function makeSky(T, S, painted) {
  const c = makeCanvas(VIEW.w * S, VIEW.h * S), g = c.getContext("2d"), [a, b, h] = T.sky;
  if (painted) {
    const gr = g.createLinearGradient(0, 0, 0, c.height); gr.addColorStop(0, a); gr.addColorStop(0.62, b); gr.addColorStop(1, h ?? b);
    g.fillStyle = gr; g.fillRect(0, 0, c.width, c.height);
    if (T.sun) { const sx = T.sun.x * c.width, sy = T.sun.y * c.height, r = T.sun.r * S; const s = g.createRadialGradient(sx, sy, 0, sx, sy, r * 4); s.addColorStop(0, T.sun.color); s.addColorStop(0.18, T.sun.color + "cc"); s.addColorStop(0.3, T.sun.color + "33"); s.addColorStop(1, T.sun.color + "00"); g.fillStyle = s; g.fillRect(0, 0, c.width, c.height); }
    const rnd = rand(77);                                 // soft painted clouds
    for (let i = 0; i < 9; i++) { const x = rnd() * c.width, y = (0.12 + rnd() * 0.35) * c.height; for (let k = 0; k < 6; k++) { g.globalAlpha = 0.06 + rnd() * 0.06; g.fillStyle = mix(b, "#ffffff", 0.35); g.beginPath(); g.ellipse(x + (rnd() - 0.5) * 120, y + (rnd() - 0.5) * 16, 40 + rnd() * 60, 8 + rnd() * 10, 0, 0, Math.PI * 2); g.fill(); } }
    g.globalAlpha = 1;
  } else {
    // Bands with a dither between them, the way old consoles drew a gradient.
    const bands = 9;
    for (let i = 0; i < bands; i++) {
      const k = i / (bands - 1), col = k < 0.62 ? mix(a, b, k / 0.62) : mix(b, h ?? b, (k - 0.62) / 0.38), y0 = Math.floor(i * c.height / bands), y1 = Math.floor((i + 1) * c.height / bands);
      g.fillStyle = col; g.fillRect(0, y0, c.width, y1 - y0);
      if (i < bands - 1) { const k2 = (i + 1) / (bands - 1), next = k2 < 0.62 ? mix(a, b, k2 / 0.62) : mix(b, h ?? b, (k2 - 0.62) / 0.38); g.fillStyle = next; for (let x = 0; x < c.width; x += 2) { g.fillRect(x + ((y1 - 2) % 2), y1 - 2, 1, 1); g.fillRect(x + ((y1 - 1) % 2) + 1, y1 - 1, 1, 1); } }
    }
    if (T.sun) { const sx = Math.round(T.sun.x * c.width), sy = Math.round(T.sun.y * c.height), r = T.sun.r * 0.6; g.fillStyle = T.sun.color; for (let y = -r; y <= r; y++) { const w = Math.floor(Math.sqrt(r * r - y * y)); g.fillRect(sx - w, sy + y, w * 2 + 1, 1); } }
  }
  return c;
}
// One parallax layer: a panorama twice the view wide that repeats seamlessly.
function makeLayer(L, index, T, S, painted) {
  const W = VIEW.w * 2, H = VIEW.h, c = makeCanvas(W * S, H * S), g = c.getContext("2d"), rnd = rand(1000 + index * 97);
  g.scale(S, S);
  const base = L.base * H, top = (L.base - L.height) * H;
  const color = L.color;
  const shape = () => {
    g.beginPath();
    if (L.kind === "mountains" || L.kind === "hills" || L.kind === "dunes") {
      const n = L.kind === "mountains" ? 9 : 6, pts = [];
      for (let i = 0; i <= n; i++) pts.push([i * W / n, top + (L.kind === "mountains" ? rnd() * (base - top) * 0.75 : (base - top) * (0.3 + rnd() * 0.4))]);
      pts[n][1] = pts[0][1];
      g.moveTo(0, H);
      if (L.kind === "mountains") pts.forEach(([x, y], i) => { g.lineTo(x, y); if (i < n) g.lineTo(x + W / n / 2, y + (base - top) * (0.25 + rnd() * 0.3)); });
      else { g.lineTo(0, pts[0][1]); for (let i = 0; i < n; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; g.bezierCurveTo(x0 + W / n / 2, y0, x1 - W / n / 2, y1, x1, y1); } }
      g.lineTo(W, H); g.closePath();
    } else if (L.kind === "castle" || L.kind === "city" || L.kind === "palace") {
      g.moveTo(0, H); g.lineTo(0, base);
      let x = 0;
      while (x < W) {
        const w = L.kind === "city" ? 26 + rnd() * 40 : 18 + rnd() * 30, h = (base - top) * (0.35 + rnd() * 0.65), y = base - h;
        if (L.kind === "castle") { g.lineTo(x, y); for (let k = 0; k < w; k += 6) { g.lineTo(x + k, y - 4); g.lineTo(x + k + 3, y - 4); g.lineTo(x + k + 3, y); g.lineTo(Math.min(x + w, x + k + 6), y); } if (rnd() < 0.5) { g.lineTo(x + w * 0.5, y - 18 - rnd() * 14); } g.lineTo(x + w, y); g.lineTo(x + w, base - (base - top) * 0.25); }
        else if (L.kind === "palace") { g.lineTo(x, y); g.arc(x + w / 2, y, w / 2, Math.PI, 0); if (rnd() < 0.4) { g.lineTo(x + w, y - 26); g.lineTo(x + w + 3, y - 26); g.lineTo(x + w + 3, base - 10); } g.lineTo(x + w, base - (base - top) * 0.2); }
        else { g.lineTo(x, y); const broken = rnd() < 0.4; g.lineTo(x + w * 0.4, broken ? y + 8 : y); g.lineTo(x + w * 0.6, y - (broken ? 0 : 4)); g.lineTo(x + w, y); g.lineTo(x + w, base - 8); }
        x += w + rnd() * 10;
      }
      g.lineTo(W, base); g.lineTo(W, H); g.closePath();
    } else if (L.kind === "forest") {
      g.moveTo(0, H); g.lineTo(0, base);
      for (let x = 0; x < W; x += 14 + rnd() * 10) { const h = (base - top) * (0.5 + rnd() * 0.5); g.lineTo(x, base - h * 0.4); g.lineTo(x + 7, base - h); g.lineTo(x + 14, base - h * 0.4); }
      g.lineTo(W, base); g.lineTo(W, H); g.closePath();
    } else if (L.kind === "cave") {
      g.moveTo(0, 0);
      for (let x = 0; x <= W; x += 12 + rnd() * 16) { g.lineTo(x, top * 0.3 + rnd() * 10); g.lineTo(x + 6, top * 0.3 + 16 + rnd() * (L.height * H * 0.5)); }
      g.lineTo(W, 0); g.closePath();
      g.moveTo(0, H);
      for (let x = 0; x <= W; x += 14 + rnd() * 18) { g.lineTo(x, base); g.lineTo(x + 7, base - 10 - rnd() * (L.height * H * 0.4)); }
      g.lineTo(W, base); g.lineTo(W, H); g.closePath();
    }
  };
  if (painted) {
    const gr = g.createLinearGradient(0, top - 30, 0, H); gr.addColorStop(0, mix(color, T.haze, 0.35)); gr.addColorStop(0.5, color); gr.addColorStop(1, shade(color, -0.25));
    g.fillStyle = gr; if (index === 0) g.filter = "blur(1.5px)"; shape(); g.fill(); g.filter = "none";
    // Brush texture over the silhouette, and a light edge.
    g.save(); shape(); g.clip();
    for (let i = 0; i < 120; i++) { g.globalAlpha = 0.05 + rnd() * 0.05; g.fillStyle = rnd() < 0.5 ? shade(color, 0.25) : shade(color, -0.2); g.beginPath(); g.ellipse(rnd() * W, top + rnd() * (H - top), 6 + rnd() * 22, 2 + rnd() * 5, rnd() * 0.6 - 0.3, 0, Math.PI * 2); g.fill(); }
    if (L.kind === "castle" || L.kind === "city" || L.kind === "palace") for (let i = 0; i < 40; i++) { g.globalAlpha = 0.5 + rnd() * 0.4; g.fillStyle = T.tile.accent; g.fillRect(rnd() * W, top + rnd() * (base - top), 1.5, 2.5); }
    g.restore(); g.globalAlpha = 1;
  } else {
    g.fillStyle = color; shape(); g.fill();
    if (L.kind === "castle" || L.kind === "city" || L.kind === "palace") { g.fillStyle = T.tile.accent; for (let i = 0; i < 30; i++) g.fillRect(Math.round(rnd() * W), Math.round(top + rnd() * (base - top) * 0.9 + 6), 1, 2); }
    // Hard pixel edges: no half-transparent pixels in the pixel look.
    const img = g.getImageData(0, 0, c.width, c.height), d = img.data;
    for (let i = 3; i < d.length; i += 4) d[i] = d[i] > 110 ? 255 : 0;
    g.putImageData(img, 0, 0);
    // A lighter rim along the top edge.
    g.fillStyle = shade(color, 0.18);
    for (let x = 0; x < W; x++) for (let y = 0; y < H; y++) if (d[(x + y * W) * 4 + 3]) { if (y > 0) g.fillRect(x, y, 1, 1); break; }
  }
  c.worldW = W;
  return c;
}
function makeTiles(T, S, painted) {
  const size = TILE * S, t = T.tile;
  const mk = (f, seed) => { const c = makeCanvas(size, size), g = c.getContext("2d"); g.scale(S, S); f(g, rand(seed)); return c; };
  const body = (g, rnd) => {
    if (painted) {
      const gr = g.createLinearGradient(0, 0, 0, TILE); gr.addColorStop(0, shade(t.body, 0.06)); gr.addColorStop(1, shade(t.body, -0.12)); g.fillStyle = gr; g.fillRect(0, 0, TILE, TILE);
      for (let i = 0; i < 10; i++) { g.globalAlpha = 0.12; g.fillStyle = rnd() < 0.5 ? shade(t.body, 0.3) : t.dark; g.beginPath(); g.ellipse(rnd() * TILE, rnd() * TILE, 1.5 + rnd() * 3, 1 + rnd() * 2, rnd(), 0, Math.PI * 2); g.fill(); }
      g.globalAlpha = 0.25; g.strokeStyle = t.dark; g.lineWidth = 0.6; g.beginPath(); g.moveTo(0, 8 + rnd() * 2); g.lineTo(TILE, 8 + rnd() * 2); g.moveTo(4 + rnd() * 8, 0); g.lineTo(4 + rnd() * 8, 8); g.stroke(); g.globalAlpha = 1;
    } else {
      g.fillStyle = t.body; g.fillRect(0, 0, TILE, TILE);
      g.fillStyle = t.dark; g.fillRect(0, 8, TILE, 1); const k = 3 + Math.floor(rnd() * 9); g.fillRect(k, 0, 1, 8); g.fillRect((k + 8) % TILE, 9, 1, 7);
      g.fillStyle = shade(t.body, 0.15); for (let i = 0; i < 4; i++) g.fillRect(Math.floor(rnd() * 15), Math.floor(rnd() * 15), 1, 1);
    }
  };
  const top = (g, rnd) => {
    body(g, rnd);
    if (painted) {
      const gr = g.createLinearGradient(0, 0, 0, 6); gr.addColorStop(0, shade(t.top, 0.25)); gr.addColorStop(1, shade(t.top, -0.15)); g.fillStyle = gr; g.fillRect(0, 0, TILE, 4.5);
      g.fillStyle = shade(t.top, -0.1); for (let x = 0; x < TILE; x += 2) { g.beginPath(); g.moveTo(x, 4); g.quadraticCurveTo(x + 1, 6 + rnd() * 3, x + 2, 4); g.fill(); }
      g.strokeStyle = shade(t.top, 0.45); g.lineWidth = 0.6; g.beginPath(); g.moveTo(0, 0.4); g.lineTo(TILE, 0.4); g.stroke();
      for (let i = 0; i < 3; i++) { g.strokeStyle = shade(t.top, 0.15); g.beginPath(); const x = rnd() * TILE; g.moveTo(x, 1); g.lineTo(x + (rnd() - 0.5) * 2, -2 - rnd() * 2); g.stroke(); }
    } else {
      g.fillStyle = t.top; g.fillRect(0, 0, TILE, 4); g.fillStyle = shade(t.top, 0.3); g.fillRect(0, 0, TILE, 1);
      g.fillStyle = shade(t.top, -0.3); for (let x = 0; x < TILE; x += 3) g.fillRect(x + Math.floor(rnd() * 2), 4, 1, 1 + Math.floor(rnd() * 2));
    }
  };
  const tiles = {
    inner: [0, 1, 2, 3].map((v) => mk(body, 11 + v)), top: [0, 1, 2, 3].map((v) => mk(top, 31 + v)),
    platform: mk((g) => { g.fillStyle = t.line; g.fillRect(0, 0, TILE, 5); g.fillStyle = t.platform; g.fillRect(0, 0.5, TILE, 3.5); g.fillStyle = shade(t.platform, 0.3); g.fillRect(0, 0.5, TILE, 1); g.fillStyle = t.line; g.fillRect(3, 5, 1, 4); g.fillRect(12, 5, 1, 4); }, 5),
    spike: mk((g) => { for (let i = 0; i < 4; i++) { g.fillStyle = t.line; g.beginPath(); g.moveTo(i * 4 - 0.5, TILE); g.lineTo(i * 4 + 2, TILE - 9); g.lineTo(i * 4 + 4.5, TILE); g.fill(); g.fillStyle = t.spike; g.beginPath(); g.moveTo(i * 4 + 0.5, TILE); g.lineTo(i * 4 + 2, TILE - 7.5); g.lineTo(i * 4 + 3.5, TILE); g.fill(); g.fillStyle = "#ffffff"; g.fillRect(i * 4 + 1.6, TILE - 6.5, 0.8, 2); } }, 6),
    loose: mk((g, rnd) => { top(g, rnd); g.strokeStyle = t.line; g.lineWidth = painted ? 0.7 : 1; g.beginPath(); g.moveTo(3, 3); g.lineTo(7, 8); g.lineTo(5, 13); g.moveTo(11, 4); g.lineTo(9, 10); g.stroke(); }, 7),
    gate: mk((g) => { g.fillStyle = t.line; for (let x = 1; x < TILE; x += 5) g.fillRect(x, 0, 3, TILE); g.fillStyle = "#8a8f9a"; for (let x = 1.5; x < TILE; x += 5) g.fillRect(x, 0, 2, TILE); g.fillStyle = t.line; g.fillRect(0, 6, TILE, 2); }, 8),
    door: mk((g) => { g.fillStyle = "#4a2e1e"; g.fillRect(0, 0, TILE, TILE); g.fillStyle = "#6a4430"; g.fillRect(1, 1, 6, TILE - 2); g.fillRect(9, 1, 6, TILE - 2); g.fillStyle = t.accent; g.fillRect(7, 7, 2, 3); }, 9),
  };
  return tiles;
}
// The painted finish: a warm light from the sun's side and a soft vignette.
function makeFinish(T, w, h) {
  const c = makeCanvas(w, h), g = c.getContext("2d");
  const sx = (T.sun?.x ?? 0.7) * w, sy = (T.sun?.y ?? 0.3) * h;
  const l = g.createRadialGradient(sx, sy, 0, sx, sy, w * 0.9); l.addColorStop(0, (T.light ?? "#ffffff") + "26"); l.addColorStop(1, (T.light ?? "#ffffff") + "00");
  g.fillStyle = l; g.fillRect(0, 0, w, h);
  const v = g.createRadialGradient(w / 2, h / 2, h * 0.45, w / 2, h / 2, w * 0.72); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,0.42)");
  g.fillStyle = v; g.fillRect(0, 0, w, h);
  return c;
}
