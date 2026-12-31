// A playtest bot for city/: it walks to its own van (never someone else's car), gets in with E, and drives each
// courier job along the road grid (along a road to a crossing, turn, along the next), slowing for corners and for
// cars ahead, backing up when stuck. Real key events only (tests/lib.mjs runs it before every fixed step).
export default function bot(game, key, mem) {
  const p = game.player, B = game.block, dt = 1 / 60;
  mem.t = (mem.t ?? 0) + dt;
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  const yawTo = (x, z) => Math.atan2(-(x - p.x), -(z - p.z));
  const dist = (a) => Math.hypot(a.x - p.x, a.z - p.z);
  const keys = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"];
  const press = (on) => { for (const k of keys) key(k, !!on[k]); };

  if (!p.inCar) {
    const mine = game.cars.filter((c) => c.kind === "mine" || c.kind === "loose").sort((a, b) => dist(a) - dist(b))[0];
    if (!mine) return press({});
    const dx = mine.x - p.x, dz = mine.z - p.z, d = Math.hypot(dx, dz);
    if (d < 3) { press({}); key.tap("KeyE"); return; }
    // Move in the camera's frame: forward is where the camera looks.
    const c = game.camYaw, fwd = -dx * Math.sin(c) - dz * Math.cos(c), side = dx * Math.cos(c) - dz * Math.sin(c);
    return press({ ArrowUp: fwd > 0.3 * d, ArrowDown: fwd < -0.3 * d, ArrowRight: side > 0.3 * d, ArrowLeft: side < -0.3 * d });
  }

  // The route: the same rule the police use (along this road to a crossing, across, then along to the goal).
  const job = game.job, goal = `${job.x},${job.z}`;
  if (mem.goal !== goal || !mem.path?.length || mem.t - mem.pathAt > 4) {
    const near = (v) => Math.round(v / B);
    const ew = (q) => Math.abs(q.z - near(q.z) * B) < Math.abs(q.x - near(q.x) * B);
    const to = { x: job.x, z: job.z };
    let path;
    if (ew(p)) {
      const j = near(p.z), i = near(to.x);
      path = ew(to) && near(to.z) === j ? [to] : ew(to) ? [{ x: i * B, z: j * B }, { x: i * B, z: near(to.z) * B }, to] : [{ x: i * B, z: j * B }, to];
    } else {
      const i = near(p.x), j = near(to.z);
      path = !ew(to) && near(to.x) === i ? [to] : ew(to) ? [{ x: i * B, z: j * B }, to] : [{ x: i * B, z: j * B }, { x: near(to.x) * B, z: j * B }, to];
    }
    mem.path = path; mem.goal = goal; mem.pathAt = mem.t;
  }
  while (mem.path.length > 1 && dist(mem.path[0]) < 7) mem.path.shift();
  const wp = mem.path[0];
  const d = dist(wp), err = wrap(yawTo(wp.x, wp.z) - p.yaw);
  let target = mem.path.length > 1 ? (d < 28 ? 8 : 19) : d < 25 ? 7 : 19;
  if (Math.abs(err) > 0.5) target = Math.min(target, 7);
  // Something in front (a car, a person on the road): slow down and edge left of it.
  let nudge = 0;
  for (const c of game.cars) {
    if (c.mine) continue;
    const dd = dist(c), rel = wrap(yawTo(c.x, c.z) - p.yaw);
    if (dd < 16 && Math.abs(rel) < 0.35) { target = Math.min(target, dd < 8 ? 2 : 6); nudge = rel > 0 ? -0.3 : 0.3; }
  }
  for (const q of game.people) { const dd = dist(q), rel = wrap(yawTo(q.x, q.z) - p.yaw); if (!q.down && dd < 12 && Math.abs(rel) < 0.25) target = Math.min(target, 2); }
  // Stuck against something: back up with the wheel turned the other way.
  if (mem.backUntil > mem.t) return press({ ArrowDown: true, ArrowLeft: err < 0, ArrowRight: err > 0 });
  if (Math.abs(p.speed) < 0.8 && mem.pushing) { mem.stuck = (mem.stuck ?? 0) + dt; if (mem.stuck > 1.5) { mem.backUntil = mem.t + 1.1; mem.stuck = 0; } } else mem.stuck = 0;
  const steer = err + nudge;
  mem.pushing = p.speed < target - 1;
  press({ ArrowUp: mem.pushing, ArrowDown: p.speed > target + 2.5, ArrowLeft: steer > 0.04, ArrowRight: steer < -0.04 });
}
