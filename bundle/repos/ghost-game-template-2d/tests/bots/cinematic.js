// The playtest bot for cinematic/ (Lantern Halls). It plays like a careful player who knows the way: it plans a route
// over the tile map with the moves the halls allow (walk, a careful step over spikes, a drop of at most 3 tiles, a hop
// up 1-2 tiles, a jump at a wall of 3-4 tiles to catch and climb its ledge, a running jump over a gap of up to 3
// tiles) and follows it with real keys. A gate on the way: it stands on the plate first, then runs for it. A warden
// in reach: it waits for the wind-up, parries the strike, and cuts while the warden reels. The captain's key opens the
// door, and the way out ends the run. A goal it cannot plan a route to is a hall a player cannot cross either.
// Keys: arrows, Shift careful step, Space jump, Up climb, J sword, K parry.
export default function bot(game, key, mem) {
  const T = game.tile, m = game.tiles, map = game.map, p = game.player, W = m[0].length, H = m.length;
  const t = (c, r) => (c < 0 || c >= W ? "1" : r < 0 || r >= H ? "0" : m[r][c]);
  const gate = (c, r) => map[r]?.[c] === "|";
  // Planning sees gates as open (the plate opens them) and the door as open once the key is carried.
  const solid = (c, r) => { const v = t(c, r); return v === "1" || v === "4" || (v === "6" && !game.keyFound) || (v === "5" && !gate(c, r)); };
  const floor = (c, r) => solid(c, r) || t(c, r) === "2" || (t(c, r) === "6") || (t(c, r) === "5" && gate(c, r) && false);
  const spike = (c, r) => t(c, r) === "3";
  const stand = (c, r) => !solid(c, r) && !solid(c, r - 1) && floor(c, r + 1);
  mem.t = (mem.t ?? 0) + 1;
  if (mem.space > 0 && --mem.space === 0) key("Space", false);
  const jump = (hold = 24) => { if (mem.space > 0) return false; key("Space", true); mem.space = hold; return true; };
  const release = () => { for (const k of ["ArrowRight", "ArrowLeft", "ArrowUp", "ShiftLeft", "Space"]) key(k, false); mem.space = 0; };
  if (!p.alive || p.respawning || game.screen !== "playing") { release(); mem.path = null; mem.air = null; return; }
  const row = Math.floor((p.y - 1) / T);
  // The column we stand in: the middle one, or (hanging over an edge) the one under a foot.
  let col = Math.floor(p.x / T);
  for (const c of [col, Math.floor((p.x - p.w / 2 + 0.5) / T), Math.floor((p.x + p.w / 2 - 0.5) / T)]) if (stand(c, row)) { col = c; break; }

  // ---- where to go: the captain while he stands, then the way out ----
  const cap = game.captain, exit = game.items.find((i) => i.ch === "E");
  const goal = cap?.alive ? { c: Math.floor(cap.home.x / T), r: Math.floor((cap.home.y - 1) / T) } : { c: Math.floor(exit.x / T), r: Math.floor(exit.y / T) };

  // ---- the route: breadth-first over cells the hero can stand in ----
  const plan = (from, to, exact = false) => {
    const k2 = (c, r) => r * W + c, prev = new Map(), q = [from];
    if (!stand(...from)) return null;
    prev.set(k2(...from), null);
    let found = null;
    const hit = (c, r) => (exact ? c === to[0] : Math.abs(c - to[0]) <= 1) && r === to[1];
    while (q.length && !found) {
      const [c, r] = q.shift(), next = [];
      for (const d of [-1, 1]) {
        if (stand(c + d, r)) next.push([c + d, r, "walk"]);
        else if (!solid(c + d, r) && !solid(c + d, r - 1) && !floor(c + d, r + 1)) {
          // Walk off the edge: a drop of up to 3 tiles is safe (4 hurts, 8 kills), never onto spikes.
          for (let rr = r + 1; rr <= r + 3; rr++) { if (solid(c + d, rr)) break; if (stand(c + d, rr)) { if (!spike(c + d, rr)) next.push([c + d, rr, "drop"]); break; } }
          // A running jump over a gap of 1-3 tiles to the same floor height (a jump that lands lower falls too far).
          for (let n = 2; n <= 4; n++) {
            const c2 = c + d * n;
            if (!stand(c2, r) || spike(c2, r)) { if (solid(c2, r) || solid(c2, r - 1) || solid(c2, r - 2)) break; continue; }
            let ok = true;
            for (let k = 1; k < n && ok; k++) if (solid(c + d * k, r) || solid(c + d * k, r - 1) || solid(c + d * k, r - 2) || floor(c + d * k, r + 1)) ok = false;
            if (ok) { next.push([c2, r, "leap"]); break; }
          }
        } else if (solid(c + d, r)) {
          // A wall: 1-2 tiles is a hop, 3-4 a jump to its ledge and a climb.
          let h = 0; while (h < 5 && solid(c + d, r - h)) h++;
          const r2 = r - h;
          let room = true;
          for (let rr = r - 1; rr >= r2 - 1 && room; rr--) if (solid(c, rr)) room = false;
          if (h <= 4 && room && stand(c + d, r2)) next.push([c + d, r2, h <= 2 ? "hop" : "climb"]);
        }
      }
      for (const [c2, r2, how] of next) {
        const k = k2(c2, r2);
        if (prev.has(k)) continue;
        prev.set(k, [c, r, how]);
        if (hit(c2, r2)) { found = [c2, r2]; break; }
        q.push([c2, r2]);
      }
    }
    if (!found) return null;
    const path = [];
    for (let at = found; at; ) { const f = prev.get(k2(...at)); if (!f) break; path.unshift({ c: at[0], r: at[1], how: f[2] }); at = [f[0], f[1]]; }
    return path;
  };
  const busy = !p.onGround || p.ledge || p.climbing;
  if (!busy && (!mem.path || mem.t % 20 === 0 || mem.goalKey !== `${goal.c},${goal.r}`)) {
    mem.goalKey = `${goal.c},${goal.r}`;
    mem.path = plan([col, row], [goal.c, goal.r]) ?? [];
    mem.noRoute = mem.path.length ? 0 : (mem.noRoute ?? 0) + 1;
  }
  let path = mem.path ?? [];
  let i = 0;
  while (i < path.length && path[i].c === col && path[i].r === row) i++;
  // Did we already pass some nodes (a walk can skip one)? Start from the node after where we stand.
  const at = path.findIndex((n) => n.c === col && n.r === row);
  if (at >= 0) i = at + 1;

  // ---- a gate ahead: stand on its plate first, unless it is open long enough to reach it ----
  let route = path.slice(i);
  const [rw, rh] = game.roomSize, roomOf = (c, r) => `${Math.floor(c / rw)},${Math.floor(r / rh)}`, here = roomOf(col, row);
  const gi = route.findIndex((n) => (gate(n.c, n.r) || gate(n.c, n.r - 1)) && roomOf(n.c, n.r) === here);      // a gate in this room
  if (gi >= 0 && !busy) {
    let tiles = 0, climbs = 0, x = col;
    for (let k = 0; k <= gi; k++) { tiles += Math.abs(route[k].c - x); x = route[k].c; if (route[k].how === "climb") climbs++; }
    const need = tiles * 0.19 + climbs * 0.9 + 0.4;
    const plate = game.items.find((it) => it.ch === "p" && roomOf(Math.floor(it.x / T), Math.floor(it.y / T)) === here);      // its plate
    if (plate && game.gateOpen < need) {
      const pc = Math.floor(plate.x / T), pr = Math.floor(plate.y / T);
      if (col === pc && row === pr && Math.abs(plate.x - p.x) < 6) { route = []; mem.mode = "plate"; }    // on it: one step and it opens
      else { route = (plan([col, row], [pc, pr], true) ?? []).filter((n) => !(n.c === col && n.r === row)); mem.mode = "to plate"; if (!route.length) route = [{ c: pc, r: pr, how: "walk" }]; }
    } else mem.mode = "go";
  } else mem.mode = cap?.alive ? "to captain" : "out";

  // ---- follow the route ----
  let dir = 0, careful = false, up = false, nearSpike = false;
  for (let c = Math.floor((p.x - 14) / T); c <= Math.floor((p.x + 14) / T); c++) if (spike(c, row)) nearSpike = true;
  const n = route[0];
  if (p.ledge) { up = true; mem.air = null; }
  else if (!p.onGround && mem.air) {
    const a = mem.air, ax = a.c * T + 8;
    dir = Math.abs(ax - p.x) > 2 ? Math.sign(ax - p.x) : 0;
    if (a.how === "climb") dir = a.d;                          // keep pressing into the wall to catch its ledge
    if (a.how === "drop" && Math.abs(ax - p.x) < 7) dir = 0;   // past the edge: fall straight down
  } else if (n && p.onGround) {
    mem.air = null;
    const tx = n.c * T + 8, d = Math.sign(n.c - col) || Math.sign(tx - p.x);
    dir = Math.abs(tx - p.x) > 2 ? Math.sign(tx - p.x) : 0;
    // Careful near spikes: every step onto, over and off them.
    if (nearSpike) careful = true;
    if (n.how === "walk" && spike(n.c, n.r)) careful = true;
    if (n.how === "drop") { careful = false; mem.air = { ...n, d }; }
    else if (n.how === "leap") {
      careful = false;
      const edge = d > 0 ? (col + 1) * T : col * T;
      if (n.c !== col && (d > 0 ? p.x + p.w / 2 - edge : edge - (p.x - p.w / 2)) > 1 && Math.abs(p.vx) > 60) { jump(26); mem.air = { ...n, d }; }
      dir = d;
    } else if (n.how === "hop" || n.how === "climb") {
      const wall = d > 0 ? n.c * T : (n.c + 1) * T, gap = Math.abs(wall - p.x) - p.w / 2;
      dir = d;
      if (gap < (n.how === "climb" ? 1.5 : 6)) { jump(n.how === "climb" ? 40 : 20); mem.air = { ...n, d }; }
    }
  } else if (!n && p.onGround && mem.mode !== "plate" && !cap?.alive) dir = Math.sign(exit.x - p.x);
  if (mem.mode === "plate") { const plate = game.items.find((it) => it.ch === "p" && Math.abs(it.x - p.x) < 16); dir = plate && Math.abs(plate.x - p.x) > 3 ? Math.sign(plate.x - p.x) : 0; }

  // ---- a duel: wait for the wind-up, parry the strike, cut while the warden reels ----
  let foe = null, best = 1e9;
  for (const e of game.enemies) { const dx = Math.abs(e.x - p.x); if (Math.abs(e.y - p.y) < 20 && dx < 90 && dx < best) { best = dx; foe = e; } }
  if (foe && p.onGround && !p.ledge && !p.climbing) {
    const dx = foe.x - p.x, far = Math.abs(dx), toward = Math.sign(dx) || p.face, facing = foe.face === -toward;
    mem.duel = (mem.duel ?? 0) + 1;
    careful = nearSpike; mem.air = null;                       // on or by spikes even a duel is fought in careful steps
    if (foe.state === "windup" && facing) {
      dir = p.face !== toward ? toward : 0;
      if (foe.t <= 0.12 && !p.attacking && !p.parrying && far < 40) key.tap("KeyK");
    } else if (foe.state === "strike" && facing) {
      dir = p.face !== toward ? toward : 0;
      if (!p.attacking && !p.parrying) key.tap("KeyK");
    } else if (foe.state === "stagger") {
      dir = far > 26 ? toward : p.face !== toward ? toward : 0;
      if (far < 36 && !p.attacking && p.face === toward) key.tap("KeyJ");
    } else if (foe.state === "block") {
      dir = far < 26 ? -toward : 0;
    } else {
      dir = far > 32 ? toward : far < 24 ? -toward : p.face !== toward ? toward : 0;
      if (far < 34 && !p.attacking && p.face === toward && foe.cd > 0.3) key.tap("KeyJ");
    }
    if (dir && !careful && spike(col + dir, row)) careful = true;
  }

  // Unstuck: no progress in 3 s on the ground and no duel: hop.
  if (mem.t % 180 === 0) { if (Math.abs(p.x - (mem.lastX ?? -99)) < 3 && Math.abs(p.y - (mem.lastY ?? -99)) < 3 && p.onGround && !foe && mem.mode !== "plate") { jump(20); mem.path = null; mem.stuck = (mem.stuck ?? 0) + 1; } mem.lastX = p.x; mem.lastY = p.y; }
  key("ShiftLeft", careful); key("ArrowUp", up);
  key("ArrowRight", dir > 0); key("ArrowLeft", dir < 0);
}
