// The playtest bot for run-gun/ (Iron Rain). It plays with real keys: run right with the trigger held, aim up or on a
// diagonal at drones and turrets, jump walls, pits and wire, crouch under the tank's machine gun, step away from its
// shells, and throw grenades at heavies and the tank. A stage it cannot finish is a stage to fix (or a trick to teach
// it). Keys: arrows, Space jump, J fire, K grenade.
export default function bot(game, key, mem) {
  const T = game.tile, m = game.map, p = game.player, W = m[0].length, H = m.length;
  const ch = (c, r) => (r < 0 || r >= H ? " " : c < 0 || c >= W ? "#" : m[r][c]);
  const solid = (c, r) => ch(c, r) === "#";
  const stand = (c, r) => !solid(c, r) && ch(c, r) !== "^" && (solid(c, r + 1) || ch(c, r + 1) === "=");
  const col = Math.floor(p.x / T), row = Math.floor((p.y - 1) / T);
  mem.t = (mem.t ?? 0) + 1;
  if (mem.space > 0 && --mem.space === 0) key("Space", false);
  const jump = (hold = 24) => { if (mem.space > 0) return false; key("Space", true); mem.space = hold; return true; };
  if (!p.alive || game.screen !== "playing") { for (const k of ["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "KeyJ", "Space"]) key(k, false); mem.space = 0; return; }

  let dir = 1, up = false, down = false;
  key("KeyJ", true);                                              // the trigger stays down
  const ahead = game.enemies.filter((e) => e.x > p.x - 20 && e.x - p.x < 260);
  const tank = game.boss?.awake && game.boss.alive ? game.boss : null;

  if (tank) {
    mem.mode = "tank";
    const dx = tank.x - p.x;
    // Keep 150..230 px from it; step away from a shell coming down near us; crouch under the machine gun.
    dir = dx < 150 ? -1 : dx > 230 ? 1 : 0;
    // Where each shell comes down (it falls at 520 px/s², the game's shell gravity): get out from under it.
    const lands = (s) => { const g = 520, dy = (p.y - 8) - s.y, t = (-s.vy + Math.sqrt(Math.max(0, s.vy * s.vy + 2 * g * dy))) / g; return s.x + s.vx * t; };
    const shell = game.shots.find((s) => s.kind === "shell" && Math.abs(lands(s) - p.x) < 36);
    if (shell) { const x = lands(shell); dir = x > p.x ? -1 : 1; if (dir < 0 && solid(col - 2, row)) dir = 1; }
    // Its machine gun sweeps at standing height: a sure hit, so crouching under it comes first.
    const mg = game.shots.some((s) => s.from === "enemy" && s.kind === "enemy" && s.vx < 0 && s.x - p.x > -10 && s.x - p.x < 110 && Math.abs(s.y - (p.y - 22)) < 8);
    if (mg && p.onGround) { down = true; dir = 0; }
    if (game.grenades > 0 && dx < 200 && mem.t % 40 === 0) key.tap("KeyK");
    if (p.face < 0 && !shell && !down && dir <= 0) dir = dx > 150 ? 1 : dir;   // turn back to face it when there is time
  } else {
    mem.mode = "run";
    // Aim at what is above: drones and turrets on pillars.
    const high = ahead.find((e) => (e.y - e.h / 2) < p.y - 40 && Math.abs(e.x - p.x) < 140);
    if (high) { up = true; if (Math.abs(high.x - p.x) < 24) dir = 0; }
    // Heavies take a grenade or two.
    const heavy = ahead.find((e) => e.kind === "brute" && e.x - p.x < 120 && e.x > p.x && Math.abs(e.y - p.y) < 30);
    if (heavy && game.grenades > 2 && mem.t % 30 === 0) key.tap("KeyK");
    // Stand and shoot what is in front at our height rather than walk into it.
    const front = ahead.find((e) => e.x > p.x && e.x - p.x < 150 && Math.abs(e.y - p.y) < 20 && e.kind !== "flyer");
    const steady = solid(col - 1, row + 1) && solid(col + 1, row + 1);   // not on a narrow span over a pit
    if (front && front.x - p.x < 90 && steady) dir = 0;
    if (front && front.kind === "brute" && front.x - p.x < 60) dir = -1;
    // Bullets coming at us at standing height: jump them.
    const bullet = game.shots.find((s) => s.from === "enemy" && Math.abs(s.x - p.x) < 50 && Math.sign(p.x - s.x) === Math.sign(s.vx) && s.y > p.y - p.h && s.y < p.y);
    if (bullet && p.onGround) jump(18);
  }

  // The ground ahead: walls, pits, wire.
  if (p.onGround && dir !== 0) {
    const frontC = Math.floor((p.x + dir * (p.w / 2 + 6)) / T);
    let tall = 0; while (tall < 6 && solid(frontC, row - tall)) tall++;
    if (tall > 0) jump(tall > 1 ? 24 : 12);
    else if (!stand(frontC, row)) {
      const edge = dir > 0 ? (col + 1) * T - p.x : p.x - col * T;
      if (edge < 9 || !stand(col, row)) jump(24);
    }
  }
  if (mem.t % 120 === 0) { if (Math.abs(p.x - (mem.lastX ?? -99)) < 6 && !tank && dir) jump(24); mem.lastX = p.x; }
  key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0); key("ArrowUp", up); key("ArrowDown", down);
}
