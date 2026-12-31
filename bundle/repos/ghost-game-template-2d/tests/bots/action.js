// The playtest bot for action/ (Arc Blade). It reads window.game and the level text and plays with real keys, the way
// a player would: run right, jump steps and pits, cross spikes on the stepping stones, wall-jump up sheer cliffs,
// slash what is close, shoot what is in line, and fight the Warden with charged shots, jumping its dashes and waves.
// A stage it cannot finish has a jump or a fight a player cannot manage either (or one the bot was never taught:
// teach it, and say so in the stage notes). Keys: arrows, Space jump, J slash, K dash, L shoot (hold to charge).
export default function bot(game, key, mem) {
  const T = game.tile, m = game.map, p = game.player, W = m[0].length, H = m.length;
  const ch = (c, r) => (r < 0 || r >= H ? " " : c < 0 || c >= W ? "#" : m[r][c]);
  const door = (c, r) => game.bossLocked && c === game.door.c && game.door.rows.includes(r);
  const solid = (c, r) => ch(c, r) === "#" || door(c, r);
  const stand = (c, r) => !solid(c, r) && ch(c, r) !== "^" && (solid(c, r + 1) || ch(c, r + 1) === "=");
  const col = Math.floor(p.x / T), row = Math.floor((p.y - 1) / T);
  mem.t = (mem.t ?? 0) + 1;

  // Jump: a fresh press of Space, held for `hold` steps (a held jump goes highest).
  if (mem.space > 0 && --mem.space === 0) key("Space", false);
  const jump = (hold = 24) => { if (mem.space > 0) return false; key("Space", true); mem.space = hold; return true; };
  const tap = (code) => key.tap(code);

  if (!p.alive || game.screen !== "playing") { for (const k of ["ArrowRight", "ArrowLeft", "KeyL", "Space"]) key(k, false); mem.space = 0; return; }
  if (game.lives !== mem.lives) { mem.deaths = (mem.deaths ?? -1) + 1; mem.lives = game.lives; }

  const boss = game.boss, fight = boss?.awake && boss.alive;
  let dir = 1;

  // ---- the Warden: keep a distance, charge shots, jump its dash and its floor waves ----
  if (fight) {
    mem.mode = "boss";
    const dx = boss.x - p.x, far = Math.abs(dx);
    dir = far < 110 ? -Math.sign(dx) : far > 170 ? Math.sign(dx) : 0;
    if (dir && solid(col + dir, row)) dir = -dir;                   // backed into a wall: go the other way
    // Its dash crosses the room at 240 px/s: jump when it is 50..110 px away, so it passes under the top of the jump.
    const coming = boss.state === "dash" && Math.sign(boss.vx || boss.face) === -Math.sign(dx);
    const wave = game.shots.some((s) => s.from === "enemy" && s.kind === "wave" && Math.abs(s.x - p.x) < 40 && Math.sign(p.x - s.x) === Math.sign(s.vx));
    if (p.onGround && ((coming && far > 45 && far < 110) || wave)) jump(30);
    if (coming && !p.onGround) dir = Math.sign(dx);                // over it, not back down onto it
    // Shots from its leap: slash them back.
    if (game.shots.some((s) => s.from === "enemy" && s.kind !== "wave" && Math.hypot(s.x - p.x, s.y - (p.y - 14)) < 34) && !p.attacking) { if (!dir) dir = Math.sign(dx); key.tap("KeyJ"); }
    // Face the boss to shoot: a short tap toward it when standing still.
    if (!dir && Math.sign(dx) !== p.face) dir = Math.sign(dx);
    // Charge: hold L, let go when charged and facing the boss.
    if (p.charge >= 0.95 && p.face === Math.sign(dx)) key("KeyL", false); else key("KeyL", true);
    key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0);
    return;
  }
  key("KeyL", false);

  // ---- enemies: slash what is close, shoot what is in line ahead ----
  let near = null, best = 1e9;
  for (const e of game.enemies) { const d = Math.hypot(e.x - p.x, (e.y - 12) - (p.y - 12)); if (d < best) { best = d; near = e; } }
  if (near) {
    const dx = near.x - p.x, dy = near.y - p.y;
    if (Math.abs(dx) < 38 && Math.abs(dy) < 30 && !p.attacking) { if (Math.sign(dx) !== p.face && dx) dir = Math.sign(dx); tap("KeyJ"); }
    else if (dx > 0 && dx < 230 && Math.abs((near.y - 10) - (p.y - 16)) < 12 && mem.t % 10 === 0) tap("KeyL");
  }
  // Shots coming at the face: slash them back.
  if (game.shots.some((s) => s.from === "enemy" && Math.abs(s.x - p.x) < 30 && s.y > p.y - 30 && s.y < p.y && Math.sign(p.x - s.x) === Math.sign(s.vx)) && !p.attacking) tap("KeyJ");

  // ---- the ground ahead ----
  if (p.onGround) {
    mem.mode = "run";
    const front = Math.floor((p.x + dir * (p.w / 2 + 6)) / T);
    // A wall: count how tall it is.
    let tall = 0; while (tall < 12 && solid(front, row - tall)) tall++;
    if (tall > 0) { mem.mode = tall > 3 ? "climb" : "step"; jump(tall > 1 ? 24 : 12); }
    else if (!stand(front, row)) {
      // Pit or spikes: find where to land, then jump at the edge (a dash-jump for long ones).
      let land = 0;
      for (let k = 1; k <= 14 && !land; k++) for (let r = row - 3; r <= row + 5; r++) if (stand(col + dir * k, r)) { land = k; break; }
      const edge = dir > 0 ? (col + 1) * T - p.x : p.x - col * T;
      if (edge < 9 || !stand(col, row)) {
        mem.mode = "gap"; mem.why = `gap ${land}`;
        if (land > 5 || !land) { tap("KeyK"); mem.dashJump = 2; }
        else jump(24);
      }
    }
  } else if (p.wall === dir && p.vy > -60) {                    // sliding down a wall: kick off it, then come back
    mem.mode = "climb";
    if (mem.space <= 0) jump(20);
  }
  if (mem.dashJump > 0 && --mem.dashJump === 0) jump(24);        // the step after the dash: jump with its speed

  // Stuck for a while (a brute in the way, a missed ledge): jump and slash.
  if (mem.t % 120 === 0) { if (Math.abs(p.x - (mem.lastX ?? -99)) < 8) { jump(24); tap("KeyJ"); } mem.lastX = p.x; }

  key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0);
}
