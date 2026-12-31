// The playtest bot for roguelite/ (Hollow Descent). Every run is a new order of chunks, so it cannot learn a level: it
// plans a route over the tile map to the way down (walk, drop, jump: 3 tiles up, 5 with Wings, 5 across), follows it
// with real keys, cuts down what gets close, rolls through charges, bolts and waves (nothing hurts mid-roll), picks a
// boon after each floor, and fights the Warden move by move. Keys: arrows, Space jump, J sword, K roll, L knife, 1-3.
export default function bot(game, key, mem) {
  const T = game.tile, m = game.tiles, p = game.player, W = m[0].length, H = m.length;
  const t = (c, r) => (c < 0 || c >= W ? "1" : r < 0 || r >= H ? "0" : m[r][c]);
  const solid = (c, r) => "1456".includes(t(c, r));
  const floor = (c, r) => solid(c, r) || t(c, r) === "2";
  const stand = (c, r) => !solid(c, r) && !solid(c, r - 1) && t(c, r) !== "3" && floor(c, r + 1) && t(c, r + 1) !== "4";
  mem.t = (mem.t ?? 0) + 1;
  if (mem.space > 0 && --mem.space === 0) key("Space", false);
  // A jump needs a fresh press: if Space is still held from the last one, let go now and press on the next step.
  const jump = (hold = 22, now = false) => {
    if (mem.space > 0) { if (now && mem.pressedAt < mem.t - 1) { key("Space", false); mem.space = 0; mem.again = hold; } return false; }
    key("Space", true); mem.space = hold; mem.pressedAt = mem.t; return true;
  };
  const roll = (d) => { if (mem.t - (mem.rolled ?? -99) < 42 || !p.onGround) return false; mem.rolled = mem.t; mem.rollDir = d; return true; };
  if (mem.again) { jump(mem.again); mem.again = 0; }
  if (!p.alive || game.screen !== "playing") { for (const k of ["ArrowRight", "ArrowLeft", "Space"]) key(k, false); mem.space = 0; mem.path = null; return; }

  // ---- a boon: life first, then a sharper sword, then the rest ----
  if (game.picking) {
    for (const k of ["ArrowRight", "ArrowLeft", "Space"]) key(k, false);
    mem.space = 0; mem.path = null; mem.air = null;
    const order = ["vigor", "edge", "wings", "leech", "quiver", "fleet"];
    const best = game.picking.map((id, i) => [order.indexOf(id), i]).sort((a, b) => a[0] - b[0])[0][1];
    if (mem.t % 10 === 0) key.tap(`Digit${best + 1}`);
    return;
  }
  if (mem.floor !== game.floor) { mem.floor = game.floor; mem.path = null; mem.air = null; }

  // ---- where to go: the way down, or the Warden ----
  const exit = game.items.find((i) => i.ch === "E"), b = game.boss;
  const goal = exit ?? (b?.alive ? { x: b.x, y: b.y - 8 } : null);
  if (!goal) return;
  const gc = Math.floor(goal.x / T), gr = Math.floor(goal.y / T);
  const up = p.doubleJump ? 5 : 3, col = Math.floor(p.x / T), row = Math.floor((p.y - 1) / T);

  // ---- standing in spikes (knocked into a pit): jump out toward the goal at once ----
  if (t(col, row) === "3" && p.onGround) { jump(26, true); mem.lastDir = Math.sign(goal.x - p.x) || 1; key("ArrowRight", mem.lastDir > 0); key("ArrowLeft", mem.lastDir < 0); mem.path = null; return; }

  // ---- the route: breadth-first over cells the hero can stand in ----
  const plan = () => {
    const id = (c, r) => r * W + c, from = new Map(), q = [[col, row]];
    if (!stand(col, row)) return null;
    from.set(id(col, row), null);
    let found = null;
    while (q.length && !found) {
      const [c, r] = q.shift();
      const next = [];
      for (const d of [-1, 1]) {
        if (stand(c + d, r)) next.push([c + d, r, "walk"]);
        else if (!solid(c + d, r) && !solid(c + d, r - 1)) { for (let rr = r + 1; rr < H; rr++) { if (solid(c + d, rr)) break; if (stand(c + d, rr)) { next.push([c + d, rr, "drop"]); break; } } }
      }
      for (let dc = -5; dc <= 5; dc++) for (let dr = -up; dr <= 1; dr++) {
        if (!dc && dr >= 0) continue;
        const c2 = c + dc, r2 = r + dr;
        if (!stand(c2, r2) || (Math.abs(dc) <= 1 && !dr)) continue;
        // A 3-tile climb leaves time for 2 tiles across, a level jump for 5; the body needs the take-off column open
        // up to the landing height and the cells it passes over open at the landing height (or a tile above the start).
        const reach = p.doubleJump ? (dr <= -4 ? 3 : 5) : dr <= -3 ? 2 : dr === -2 ? 3 : dr === -1 ? 4 : 5;
        let clear = Math.abs(dc) <= reach;
        for (let rr = Math.min(r2 - 1, r - 2); rr < r && clear; rr++) if (solid(c, rr)) clear = false;
        const s = Math.sign(dc);
        for (let cc = c + s; s && cc !== c2 + s && clear; cc += s) for (const rr of dr < 0 ? [r2 - 1, r2] : [r - 2, r - 1]) if (solid(cc, rr)) clear = false;
        // Never jump where walking (or a short drop) gets there: a long hop over flat ground lands in trouble.
        if (clear && dr >= 0 && Math.abs(dc) > 1) { let flat = true; for (let cc = c + s; cc !== c2 && flat; cc += s) if (!stand(cc, r) && !stand(cc, r + 1)) flat = false; if (flat) clear = false; }
        if (clear) next.push([c2, r2, "jump"]);
      }
      for (const [c2, r2, how] of next) {
        const k = id(c2, r2);
        if (from.has(k)) continue;
        from.set(k, [c, r, how]);
        if (Math.abs(c2 - gc) <= 1 && r2 === gr) { found = [c2, r2]; break; }
        q.push([c2, r2]);
      }
    }
    if (!found) return null;
    const path = [];
    for (let at = found; at; ) { const f = from.get(id(at[0], at[1])); if (!f) break; path.unshift({ c: at[0], r: at[1], how: f[2] }); at = [f[0], f[1]]; }
    return path;
  };
  const awake = b?.awake && b.alive;                                     // the Warden's fight is its own (below)
  const there = awake || (Math.abs(col - gc) <= 1 && row === gr);
  if (there) mem.path = null;
  else if (p.onGround && (!mem.path || mem.t % 15 === 0 || mem.planFor !== `${gc},${gr}`)) { mem.path = plan(); mem.planFor = `${gc},${gr}`; }

  // ---- follow it ----
  let dir = 0;
  const path = mem.path;
  if (path?.length) {
    let i = 0;
    while (i < path.length - 1 && path[i].c === col && path[i].r === row) i++;
    const n = path[i], tx = n.c * T + 8;
    dir = Math.abs(tx - p.x) > 3 ? Math.sign(tx - p.x) : 0;
    if (p.onGround && n.how === "jump" && (n.r < row || Math.abs(n.c - col) > 1)) {
      // A long jump leaves from the far edge of the take-off tile, at full speed; a climb from close under the ledge.
      const far = Math.abs(n.c - col) >= 3 && n.r >= row - 1;
      const atEdge = !far || (dir > 0 ? p.x % T > 9 : p.x % T < 7) || !stand(col + dir, row);
      const wall = dir && (solid(col + dir, row) || solid(col + dir, row - 1));             // no run-up against a wall
      if (atEdge && (!far || Math.abs(p.vx) > 100 || wall)) { jump(n.r < row - 2 || Math.abs(n.c - col) > 2 ? 26 : 16); mem.air = n; mem.flying = false; }
    }
    if (!p.onGround) mem.flying = true;
    if (!p.onGround && mem.air) {
      const a = mem.air, ax = a.c * T + 8;
      dir = Math.abs(ax - p.x) > 2 ? Math.sign(ax - p.x) : 0;
      if (p.y - 2 > (a.r + 1) * T && Math.abs(ax - p.x) < 26 && !solid(Math.floor(p.x / T), a.r) && p.vy < 12 && Math.abs(ax - p.x) > 12) dir = 0;
      if (p.doubleJump && p.jumps < 2 && p.vy > -30 && p.y - 4 > (a.r + 1) * T && mem.space <= 0) jump(22);
    }
    if (p.onGround && mem.air && mem.flying) { mem.air = null; mem.path = null; }        // landed: plan again from here
    else if (!p.onGround && !mem.air) dir = mem.lastDir ?? dir;                              // a fall or knock: keep going
  } else if (!awake && !p.onGround) dir = mem.lastDir ?? 0;                                     // mid-air with no route: keep going
  else if (!awake && (there || (!path && p.onGround))) dir = Math.abs(goal.x - p.x) > 2 ? Math.sign(goal.x - p.x) : 0;

  // ---- fights on the way: keep a sword's length from what is close and cut it; roll through a brute's charge and
  //      through bolts (nothing hurts mid-roll); a knife for an archer that is out of reach ----
  if (!awake) {
    const body = (e) => ({ dx: e.x - p.x, dy: (e.y - e.h / 2) - (p.y - 13) });
    let near = null, best = 1e9;
    for (const e of game.enemies) { const { dx, dy } = body(e); const d = Math.abs(dx) + Math.abs(dy) * 2; if (Math.abs(dx) < 90 && Math.abs(dy) < 40 && d < best) { best = d; near = e; } }
    const coming = (s) => s.from === "enemy" && Math.sign(p.x - s.x) === Math.sign(s.vx) && Math.abs(s.x - p.x) < 34 + Math.abs(s.vx) * 0.05 && Math.abs(s.y - (p.y - 12)) < 18;
    const bolt = game.shots.find(coming);
    if (bolt && roll(dir || p.face)) {}
    else if (near) {
      const { dx, dy } = body(near), toward = Math.sign(dx) || p.face, far = Math.abs(dx);
      const level = Math.abs(dy) < 20;
      if (near.kind === "brute" && level && ((near.state === "charge" && Math.sign(near.vx) === -toward && far < 90) || (near.state === "windup" && far < 60))) {
        if (!roll(toward) && near.state === "charge" && far < 50) jump(26, true);             // over it if the roll is not ready
      } else if (level || (near.kind === "flyer" && Math.abs(dy) < 34)) {
        const reach = near.kind === "brute" ? [26, 40] : near.kind === "flyer" ? [0, 30] : [20, 34];
        const hot = near.kind === "brute" ? near.state === "charge" : false;
        if (far < 60 && !hot) {
          dir = far > reach[1] ? toward : far < reach[0] ? -toward : 0;
          if (dir && solid(col + dir, row)) dir = 0;
          if (!dir && toward !== p.face) dir = toward;                                         // turn to face it
          if (far <= reach[1] + 4 && toward === p.face && !p.attacking) key.tap("KeyJ");
          if (near.kind === "flyer" && dy < -16 && p.onGround && far < 26) jump(14);           // a bat above: hop and cut
        }
      }
      if (near.kind === "gunner" && level && far > 40 && far < 70 && game.knives > 0 && toward === p.face && mem.t - (mem.threw ?? -99) > 40) { key.tap("KeyL"); mem.threw = mem.t; }
    }
  }

  // ---- the Warden: rolls through what is about to land (a roll's grace covers the next 0.34 s), keeps clear of its
  //      wind-ups and leaps, and steps in to cut it while it stands ----
  if (awake) {
    mem.path = null; mem.air = null;
    const dx = b.x - p.x, far = Math.abs(dx), toward = Math.sign(dx) || 1;
    // When would this moving box (centre x, y, half sizes, speed) touch the hero if the hero stood still? (null: not soon)
    const contact = (x, y, hw, hh, vx, vy) => {
      for (let k = 0; k <= 24; k++) { const t = k / 60; if (Math.abs(x + vx * t - p.x) < hw + p.w / 2 && Math.abs(y + vy * t - (p.y - p.h / 2)) < hh + p.h / 2) return t; }
      return null;
    };
    let soon = null, wave = false;
    for (const sh of game.shots) if (sh.from === "enemy") { const t = contact(sh.x, sh.y, sh.ground ? 7 : 4, sh.ground ? 7 : 4, sh.vx, sh.vy); if (t !== null && (soon === null || t < soon)) { soon = t; wave = !!sh.ground; } }
    const bvy = mem.by === undefined ? 0 : (b.y - mem.by) * 60;
    mem.by = b.y;
    let body = false;                                                     // the Warden itself about to hit (a dash, a landing)
    if (b.state === "dash" || b.state === "leap") { const t = contact(b.x, b.y - 19, 12, 19, b.vx, bvy); if (t !== null && (soon === null || t < soon)) { soon = t; wave = false; body = true; } }
    const cornered = [1, 2, 3].some((k) => solid(col - toward * k, row));
    if (mem.bossState !== b.state) { mem.bossState = b.state; mem.bossSince = mem.t; }
    if (soon !== null && soon <= 0.12) {
      // No roll ready: hop a wave, otherwise run from it (a jump would hang in the air in front of the bolts).
      const way = body ? (b.state === "dash" || cornered ? toward : -toward) : dir || -toward;
      if (!roll(way)) { if ((wave || (body && b.state === "dash")) && p.onGround) jump(26, true); else dir = -toward; }
    }
    else if (b.state === "leap" || b.state === "leap-windup") dir = far < 110 ? -toward : 0;        // out from under it
    else if (b.state === "dash-windup" || b.state === "slam-windup") dir = far < 70 ? -toward : 0;  // clear of the wind-up
    else if (b.state === "dash" || b.state === "slam") dir = 0;
    else if (soon !== null && soon < 0.4) dir = -toward;                                           // bolts still coming
    else {
      dir = far > 38 ? toward : far < 28 ? -toward : 0;
      if (!dir && Math.sign(dx) !== p.face) dir = toward;
      if (far < 44 && !p.attacking && Math.sign(dx) === p.face) key.tap("KeyJ");
      else if (game.knives > 0 && far > 46 && far < 70 && mem.t - (mem.threw ?? -99) > 30 && Math.sign(dx) === p.face) { key.tap("KeyL"); mem.threw = mem.t; }
    }
    if (dir && solid(col + dir, row)) dir = 0;
  }
  if (mem.rolled === mem.t) { dir = mem.rollDir; key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0); key.tap("KeyK"); return; }
  if (mem.t % 120 === 0) { if (Math.abs(p.x - (mem.lastX ?? -99)) < 4 && Math.abs(p.y - (mem.lastY ?? -99)) < 4 && !awake) { jump(24); mem.path = null; } mem.lastX = p.x; mem.lastY = p.y; }
  mem.lastDir = dir;
  key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0);
}
