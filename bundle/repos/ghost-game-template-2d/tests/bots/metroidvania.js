// The playtest bot for metroidvania/ (Gloam Keep). It explores like a player who knows the way: fetch the relic, use
// the double jump to reach the key, open the door, beat the Gargoyle. To get anywhere it plans a route over the tile
// map (walk, drop, jump: up to 3 tiles, 5 with the relic) and follows it with real keys, whipping what gets close.
// A goal it cannot plan a route to is a castle a player cannot cross either. Keys: arrows, Space jump, J whip, K axe.
export default function bot(game, key, mem) {
  const T = game.tile, m = game.tiles, p = game.player, W = m[0].length, H = m.length;
  const t = (c, r) => (c < 0 || c >= W ? "1" : r < 0 || r >= H ? "0" : m[r][c]);
  const solid = (c, r) => "1456".includes(t(c, r));
  const floor = (c, r) => solid(c, r) || t(c, r) === "2";
  const stand = (c, r) => !solid(c, r) && !solid(c, r - 1) && t(c, r) !== "3" && floor(c, r + 1);
  mem.t = (mem.t ?? 0) + 1;
  if (mem.space > 0 && --mem.space === 0) key("Space", false);
  // A jump needs a fresh press: if Space is still held from the last one, let go now and press on the next step.
  const jump = (hold = 22, now = false) => {
    if (mem.space > 0) { if (now && mem.pressedAt < mem.t - 1) { key("Space", false); mem.space = 0; mem.again = hold; } return false; }
    key("Space", true); mem.space = hold; mem.pressedAt = mem.t; return true;
  };
  if (mem.again) { jump(mem.again); mem.again = 0; }
  if (!p.alive || game.screen !== "playing") { for (const k of ["ArrowRight", "ArrowLeft", "Space"]) key(k, false); mem.space = 0; mem.path = null; return; }

  // ---- where to go next ----
  const item = (ch) => game.items.find((i) => i.ch === ch);
  const door = game.map.findIndex((row) => row.includes("D")), doorC = door >= 0 ? game.map[door].indexOf("D") : -1;
  const doorShut = doorC >= 0 && solid(doorC, door);
  let goal;
  if (!game.relic && item("a")) { goal = item("a"); mem.mode = "relic"; }
  else if (!game.keyFound && item("k")) { goal = item("k"); mem.mode = "key"; }
  else if (doorShut) { goal = { x: doorC * T + 8, y: (door + 3) * T - 8 }; mem.mode = "door"; } // walk into it: the key opens it
  else { const b = game.boss; goal = b?.alive ? { x: b.x, y: b.y - 8 } : null; mem.mode = "boss"; }
  if (!goal) return;
  const gc = Math.floor(goal.x / T), gr = Math.floor(goal.y / T);

  // ---- the route: breadth-first over cells the hero can stand in ----
  const up = game.relic ? 5 : 3, col = Math.floor(p.x / T), row = Math.floor((p.y - 1) / T);
  const plan = () => {
    const key2 = (c, r) => r * W + c, from = new Map(), q = [[col, row]];
    if (!stand(col, row)) return null;
    from.set(key2(col, row), null);
    let found = null;
    const target = (c, r) => Math.abs(c - gc) <= 1 && r === gr;
    while (q.length && !found) {
      const [c, r] = q.shift();
      const next = [];
      for (const d of [-1, 1]) {
        if (stand(c + d, r)) next.push([c + d, r, "walk"]);
        else if (!solid(c + d, r) && !solid(c + d, r - 1)) { for (let rr = r + 1; rr < Math.min(H, r + 14); rr++) { if (solid(c + d, rr)) break; if (stand(c + d, rr)) { next.push([c + d, rr, "drop"]); break; } } }
      }
      for (let dc = -5; dc <= 5; dc++) for (let dr = -up; dr <= 1; dr++) {
        if (!dc && dr >= 0) continue;
        const c2 = c + dc, r2 = r + dr;
        if (!stand(c2, r2) || (Math.abs(dc) <= 1 && !dr)) continue;
        // How far across a jump carries: a 3-tile climb leaves time for 2 tiles, a level jump for 4 (more with the
        // relic's second jump). The body (2 tiles tall) needs the take-off column open up to the landing height and
        // the cells it passes over open at the landing height; a level or falling jump arcs a tile above the start.
        const reach = game.relic ? (dr <= -4 ? 3 : 4) : dr <= -3 ? 2 : dr === -2 ? 3 : 4;
        let clear = Math.abs(dc) <= reach;
        for (let rr = Math.min(r2 - 1, r - 2); rr < r && clear; rr++) if (solid(c, rr)) clear = false;
        const s = Math.sign(dc);
        for (let cc = c + s; s && cc !== c2 + s && clear; cc += s) for (const rr of dr < 0 ? [r2 - 1, r2] : [r - 2, r - 1]) if (solid(cc, rr)) clear = false;
        if (clear) next.push([c2, r2, "jump"]);
      }
      for (const [c2, r2, how] of next) {
        const k = key2(c2, r2);
        if (from.has(k)) continue;
        from.set(k, [c, r, how]);
        if (target(c2, r2)) { found = [c2, r2]; break; }
        q.push([c2, r2]);
      }
    }
    if (!found) return null;
    const path = [];
    for (let at = found; at; ) { const f = from.get(key2(at[0], at[1])); if (!f) break; path.unshift({ c: at[0], r: at[1], how: f[2] }); at = [f[0], f[1]]; }
    return path;
  };
  const there = Math.abs(col - gc) <= 1 && row === gr;
  if (there) mem.path = null;
  else if (p.onGround && (!mem.path || mem.t % 15 === 0 || mem.planFor !== `${gc},${gr}` || (mem.path[0] && mem.path[0].r === row && mem.path[0].c === col))) {
    mem.path = plan(); mem.planFor = `${gc},${gr}`; mem.noRoute = mem.path ? 0 : (mem.noRoute ?? 0) + 1;
  }

  // ---- follow it ----
  let dir = 0;
  const path = mem.path;
  if (path?.length) {
    let i = 0;
    while (i < path.length - 1 && path[i].c === col && path[i].r === row) i++;
    const n = path[i];
    const tx = n.c * T + 8;
    dir = Math.abs(tx - p.x) > 3 ? Math.sign(tx - p.x) : 0;
    if (p.onGround && n.how === "jump" && (n.r < row || Math.abs(n.c - col) > 1)) {
      // Jump from right under (or next to) where we are going; to a ledge above, from one tile out.
      if (Math.abs(n.c - col) <= 3 || n.r >= row) { jump(n.r < row - 2 || Math.abs(n.c - col) > 2 ? 26 : 16); mem.air = n; }
    }
    if (!p.onGround && mem.air) {
      const a = mem.air, ax = a.c * T + 8;
      dir = Math.abs(ax - p.x) > 2 ? Math.sign(ax - p.x) : 0;
      if (p.y - 2 > (a.r + 1) * T && Math.abs(ax - p.x) < 26 && !solid(Math.floor(p.x / T), a.r) && p.vy < 12 && Math.abs(ax - p.x) > 12) dir = 0; // rising beside a ledge: wait until above it
      if (game.relic && p.jumps < 2 && p.vy > -30 && p.y - 4 > (a.r + 1) * T && mem.space <= 0) jump(22);
    }
    if (p.onGround && mem.air && Math.floor((p.y - 1) / T) === mem.air.r) mem.air = null;
  } else if (there || (!path && p.onGround)) dir = Math.abs(goal.x - p.x) > 2 ? Math.sign(goal.x - p.x) : 0;

  // ---- fights: whip what is close; the Gargoyle with a distance and the axe ----
  let near = null, best = 1e9;
  for (const e of game.enemies) { const d = Math.hypot(e.x - p.x, (e.y - e.h / 2) - (p.y - 14)); if (d < best) { best = d; near = e; } }
  if (near && !game.boss?.awake) {
    const dx = near.x - p.x, dy = (near.y - near.h / 2) - (p.y - 14);
    if (Math.abs(dx) < 46 && Math.abs(dy) < 22 && !p.attacking && (near.kind !== "boss" || Math.abs(dx) > 20)) { if (Math.sign(dx) !== p.face) dir = Math.sign(dx); key.tap("KeyJ"); }
    else if (near.kind === "gunner" && Math.abs(dx) < 150 && dy < -10 && game.hearts > 0 && mem.t % 50 === 0 && Math.sign(dx) === p.face) key.tap("KeyK");
  }
  // The Gargoyle, move by move: double-jump its dash, hop its ground waves, run out from under its leap and volley,
  // and step in to whip it while it stands, winds up a slam or lands.
  const b = game.boss;
  if (b?.awake && b.alive) {
    mem.mode = "boss"; mem.air = null; mem.path = null;
    const dx = b.x - p.x, far = Math.abs(dx), toward = Math.sign(dx) || 1;
    const comingAt = (s) => Math.sign(p.x - s.x) === Math.sign(s.vx);
    const wave = game.shots.find((s) => s.from === "enemy" && s.kind === "wave" && comingAt(s) && Math.abs(s.x - p.x) < 34);
    const bolts = game.shots.some((s) => s.from === "enemy" && s.kind !== "wave" && Math.hypot(s.x - p.x, s.y - (p.y - 14)) < 70);
    if (b.state !== mem.bs) { mem.bs = b.state; mem.bsT = mem.t; }
    const since = (mem.t - mem.bsT) / 60, windup = b.hp < b.maxHp / 2 ? 0.35 : 0.6;
    if (b.state === "dash-windup") {
      // Far off: wait on the ground and jump it as it comes. Close: it would arrive before a jump gets high, so go up
      // just before it leaves and keep the second jump for when it passes under.
      dir = far < 90 ? -toward : 0;
      if (far < 70 && since > windup - 0.17 && p.onGround) jump(30, true);
    }
    else if (b.state === "dash") {
      // Go up as it comes (its head is 44 px up: leave at 75 px), and use the second jump to stay over it.
      dir = 0;
      if (p.onGround && far < 75 && Math.sign(b.vx) === toward * -1) jump(30, true);
      if (!p.onGround && p.jumps < 2 && p.vy > -60 && far < 60) jump(24, true);
      if (!p.onGround && far < 50) dir = -Math.sign(b.vx) || toward;   // drift against its run, to land behind it
    } else if (b.state === "leap" || b.state === "leap-windup" || bolts) {
      dir = -toward;                                          // out from under it
      if (solid(col + dir, row) || solid(col + 2 * dir, row)) dir = toward;
      if (bolts && p.onGround && mem.t % 20 === 0) jump(14);
    } else {
      dir = far > 38 ? toward : far < 26 ? -toward : 0;      // whip range: past its touch, inside our reach
      if (!dir && Math.sign(dx) !== p.face) dir = toward;
      if (far < 42 && !p.attacking && Math.sign(dx) === p.face) key.tap("KeyJ");
      else if (game.hearts > 0 && far > 70 && far < 170 && mem.t % 30 === 0 && Math.sign(dx) === p.face) key.tap("KeyK");
      if (b.state === "slam-windup" && since > windup - 0.12 && p.onGround) jump(20);   // in the air as the waves leave
    }
    if (wave && p.onGround) jump(12);
    // A bolt about to arrive at whip height: turn to it and strike it from the air (the whip is out 0.16-0.26 s after
    // the press, 4-44 px in front).
    for (const sh of game.shots) {
      if (sh.from !== "enemy" || sh.kind === "wave" || p.attacking) continue;
      const ax = sh.x - p.x, sp = Math.abs(sh.vx);
      if (Math.sign(sh.vx) !== -Math.sign(ax) || sp < 20) continue;
      const tt = (Math.abs(ax) - 24) / sp, yy = sh.y + sh.vy * tt;
      if (tt > 0.12 && tt < 0.3 && yy > p.y - 20 && yy < p.y + 2) { dir = Math.sign(ax) !== p.face ? Math.sign(ax) : 0; if (!dir) key.tap("KeyJ"); break; }
    }
  }
  if (mem.t % 120 === 0) { if (Math.abs(p.x - (mem.lastX ?? -99)) < 4 && Math.abs(p.y - (mem.lastY ?? -99)) < 4 && !b?.awake) { jump(24); mem.path = null; } mem.lastX = p.x; mem.lastY = p.y; }
  key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0);
}
