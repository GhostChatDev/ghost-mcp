// A playtest bot for voxel/: it plays through real key events like a keyboard player (Q / E to turn, R / F to look
// up and down, arrows to walk, Space to jump, J to dig, K to place). It picks the nearest glimmer, walks toward it,
// then aims at it and digs whatever is in the way along its line of sight. Stuck against a wall it digs through;
// stuck in a hole below its target it builds a pillar under itself (jump, look down, place) to climb out.
// tests/lib.mjs runs it before every fixed step. If it cannot find ten glimmers in time, look at the world first.
export default function bot(game, key, mem) {
  const p = game.player;
  if (!p) return;
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  mem.t = (mem.t ?? 0) + 1 / 60;
  const look = (yaw, pitch, tol = 0.015) => {
    const ey = wrap(yaw - p.yaw), ep = pitch - p.pitch;
    key("KeyQ", ey > tol); key("KeyE", ey < -tol);
    key("KeyR", ep > tol); key("KeyF", ep < -tol);
    return Math.max(Math.abs(ey), Math.abs(ep));
  };
  const walk = (on) => key("ArrowUp", on);

  // The target: keep the one chosen until it is dug out.
  // A target that takes over 30 s is given up for another one.
  mem.skip ??= new Set();
  const id = (k) => `${k.x},${k.y},${k.z}`;
  const near = game.near.filter((k) => !mem.skip.has(id(k)));
  if (mem.target && mem.t - mem.since > 30) mem.skip.add(id(mem.target));
  if (!mem.target || !near.some((k) => id(k) === id(mem.target))) { mem.target = near[0] ?? null; mem.since = mem.t; }
  const t = mem.target;
  if (!t) { walk(true); key("KeyJ", false); look(p.yaw, -0.2); return; }   // nothing in range: walk on
  const cx = t.x + 0.5, cy = t.y + 0.5, cz = t.z + 0.5;
  const hd = Math.hypot(cx - p.x, cz - p.z), eye = p.y + 1.6;
  const yaw = Math.atan2(-(cx - p.x), -(cz - p.z)), pitch = Math.max(-1.55, Math.min(1.55, Math.atan2(cy - eye, hd)));

  // Progress: horizontal distance to the target over the last second.
  if (mem.t - (mem.mark?.t ?? -9) > 1) {
    mem.stuck = mem.mark && hd > 1.5 && mem.mark.hd - hd < 0.3 && mem.mark.mode !== "dig";
    mem.mark = { t: mem.t, hd, mode: mem.mode };
  }

  // Close enough to reach it: aim and dig along the line of sight (blocks in the way go first).
  if (hd < 3.2 && cy < eye + 4) {
    mem.mode = "dig";
    // Nothing within reach along the line (the way is dug open): step toward it, into the hole if need be.
    const a = game.aim, open = !a || a.dist > 5.5;
    const err = look(yaw, pitch);
    walk(open && err < 0.3 && hd > 0.4);
    key("KeyJ", err < 0.06 && !open);
    key("Space", cy > eye + 2.5 && p.onGround && hd < 1.2);
    return;
  }
  // Stuck in a hole with the target above: pillar up (look straight down, jump, place a block under you), a block
  // at a time, then try walking again.
  if (mem.t < (mem.pillarUntil ?? 0) || (mem.stuck && cy > p.y + 1.2) || (hd < 3.2 && cy >= eye + 4)) {
    if (mem.mode !== "pillar") { mem.pillarUntil = mem.t + 4; mem.placedAt = null; }
    mem.mode = "pillar";
    walk(false); key("KeyJ", false); key("Digit1", false);
    look(p.yaw, -1.55, 0.05);
    const down = p.pitch < -1.4;
    key("Space", down && p.onGround && mem.placedAt === null);
    if (down && !p.onGround && p.vy < 3) { key.tap("KeyK"); mem.placedAt ??= mem.t; }
    if (mem.placedAt !== null && p.onGround && mem.t - mem.placedAt > 0.3) { mem.pillarUntil = 0; mem.stuck = false; mem.mark = null; }
    return;
  }
  key("Space", false);
  if (!mem.stuck) { key("ArrowLeft", false); key("ArrowRight", false); }
  // Stuck against a wall: dig through it, head height then feet.
  if (mem.stuck) {
    mem.mode = "tunnel";
    walk(true);
    const err = look(yaw, Math.floor(mem.t / 1.2) % 2 ? -0.75 : 0);
    const a = game.aim, open = !a || a.dist > 1.6;
    key("KeyJ", err < 0.08 && !open);
    // Nothing in front to dig, yet still not getting anywhere: a corner is in the way; step sideways and hop.
    const side = Math.floor(mem.t / 2) % 2 ? "ArrowLeft" : "ArrowRight";
    key("ArrowLeft", open && side === "ArrowLeft"); key("ArrowRight", open && side === "ArrowRight");
    key("Space", open && p.onGround);
    return;
  }
  // Walk toward it, looking a little ahead and down; digging through anything right in front.
  mem.mode = "walk";
  const err = look(yaw, hd < 6 ? Math.max(-0.6, pitch) : -0.15, 0.03);
  walk(err < 0.5);
  const a = game.aim;
  key("KeyJ", !!a && a.dist < 1.4 && a.id !== 9);
}
