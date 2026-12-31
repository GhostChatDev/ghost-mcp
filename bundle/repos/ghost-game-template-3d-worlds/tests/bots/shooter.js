// A playtest bot for shooter/: it plays through real key events like a keyboard player (Q / E to turn, arrows to
// move, Space to fire, R to reload). It walks the map's cells toward the objective (the core, the switch, the
// exit), turns to face anyone it can see and fires once its aim is close. tests/lib.mjs runs it before every fixed
// step. If it cannot win a mission, a player with only keys may not either: look at the map before the bot.
export default function bot(game, key, mem) {
  const p = game.player;
  if (!p) return;
  const C = game.cell, m = game.map;
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  const yawTo = (x, z) => Math.atan2(-(x - p.x), -(z - p.z));
  const turnTo = (yaw, tol) => {
    const err = wrap(yaw - p.yaw);
    key("KeyQ", err > tol); key("KeyE", err < -tol);
    return Math.abs(err);
  };
  const stop = () => { for (const k of ["ArrowUp", "ArrowLeft", "ArrowRight", "ArrowDown"]) key(k, false); };
  if (!p.alive) { stop(); key("Space", false); key("KeyQ", false); key("KeyE", false); return; }
  mem.t = (mem.t ?? 0) + 1 / 60;

  // 1. Someone (or a target) to shoot?
  let aim = null;
  if (game.mode === "range") {
    let best = Infinity;
    for (const t of game.targets) if (t.up) { const e = Math.abs(wrap(yawTo(t.x, t.z) - p.yaw)); if (e < best) { best = e; aim = t; } }
  } else {
    let best = Infinity;
    for (const f of game.figures) if (f.team !== "kestrel" && f.alive && f.seen) { const d = Math.hypot(f.x - p.x, f.z - p.z); if (d < best) { best = d; aim = f; } }
  }
  if (aim) {
    const err = turnTo(yawTo(aim.x, aim.z), 0.012);
    key("Space", err < 0.03 && game.round?.phase !== "freeze");
    stop();
    mem.fighting = true;
    return;
  }
  key("Space", false);
  if (game.ammo.mag < 12 && !game.ammo.reloading && game.ammo.reserve > 0) key.tap("KeyR");
  mem.fighting = false;

  // 2. Walk toward the objective along the cells (doors open by themselves; a locked one only after the switch).
  const goal = game.mode === "range" ? null : game.objective;
  if (!goal) { stop(); turnTo(0, 0.05); return; }
  const W = m[0].length, H = m.length, cell = (v) => Math.floor(v / C);
  const walk = (c, r) => c >= 0 && r >= 0 && c < W && r < H && !"#c".includes(m[r][c]) && (m[r][c] !== "L" || game.switchOn);
  const from = cell(p.z) * W + cell(p.x), to = cell(goal.z) * W + cell(goal.x);
  if (mem.pathTo !== to || !mem.path?.length || mem.t - (mem.pathAt ?? 0) > 2) {
    const prev = new Map([[from, from]]), q = [from];
    for (let h = 0; h < q.length && !prev.has(to); h++) {
      const i = q[h], c = i % W, r = (i / W) | 0;
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const n = (r + dr) * W + c + dc;
        if (!walk(c + dc, r + dr) || prev.has(n) || (dc && dr && (!walk(c + dc, r) || !walk(c, r + dr)))) continue;
        prev.set(n, i); q.push(n);
      }
    }
    mem.path = [];
    if (prev.has(to)) for (let i = to; i !== from; i = prev.get(i)) mem.path.unshift(i);
    mem.pathTo = to; mem.pathAt = mem.t;
  }
  while (mem.path.length) {
    const i = mem.path[0], x = (i % W) * C + C / 2, z = ((i / W) | 0) * C + C / 2;
    if (Math.hypot(x - p.x, z - p.z) > 0.7) break;
    mem.path.shift();
  }
  const next = mem.path[0];
  if (next === undefined) { stop(); turnTo(game.mode === "rounds" ? 0 : p.yaw, 0.05); return; }
  const nx = (next % W) * C + C / 2, nz = ((next / W) | 0) * C + C / 2;
  const err = turnTo(yawTo(nx, nz), 0.05);
  key("ArrowUp", err < 0.6);
  // Stuck against something (a teammate, a closing door): side-step for a moment.
  if (mem.t - (mem.movedAt ?? 0) > 1.2) { mem.side = mem.side === "ArrowLeft" ? "ArrowRight" : "ArrowLeft"; mem.sideUntil = mem.t + 0.5; mem.movedAt = mem.t; }
  if (Math.hypot(p.x - (mem.lx ?? 0), p.z - (mem.lz ?? 0)) > 0.3) { mem.lx = p.x; mem.lz = p.z; mem.movedAt = mem.t; }
  key("ArrowLeft", mem.side === "ArrowLeft" && mem.t < mem.sideUntil);
  key("ArrowRight", mem.side === "ArrowRight" && mem.t < mem.sideUntil);
}
