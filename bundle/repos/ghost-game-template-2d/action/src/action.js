// The action core of the 2D action starters (the same file in action/, run-gun/, metroidvania/, roguelite/ and
// cinematic/): tile levels, the player's moves, enemies, shots, hits and the camera. Plain JavaScript with no engine
// and no page: data in, data out, at a fixed step. Each game turns moves on and off in `moves` and adds its own rules
// around stepWorld() in its src/main.js. CI checks that the five copies are identical: change all five or none.
//
// Units are the pixels of the 480 x 272 view (the pixel look draws them 1:1, the painted look at 2x). y grows down;
// a body's x is its centre and y is its feet.
export const TILE = 16, VIEW = { w: 480, h: 272 };

// ---- levels ---------------------------------------------------------------------------------------------------
// One character per tile:
//   #  solid     =  one-way platform (jump up through it; Down + Jump drops through)     ^  spikes
//   L  loose floor (shakes, then falls once stood on)    |  gate (opens while a plate is held open)    D  locked door (a key opens it)
// Any other character is a mark the game reads (start, enemies, items); its tile is empty.
const CODE = { "#": 1, "=": 2, "^": 3, L: 4, "|": 5, D: 6 };
export const SOLID = (t) => t === 1 || t === 4 || t === 5 || t === 6;
export function parseLevel(rows) {
  const W = Math.max(...rows.map((r) => r.length)), H = rows.length;
  const t = new Uint8Array(W * H), marks = [];
  rows.forEach((row, r) => { for (let c = 0; c < W; c++) { const ch = row[c] ?? " "; if (CODE[ch]) t[c + r * W] = CODE[ch]; else if (ch !== " ") marks.push({ ch, c, r }); } });
  return {
    W, H, t, marks, rows,
    get(c, r) { return c < 0 || c >= W ? 1 : r < 0 || r >= H ? 0 : t[c + r * W]; },
    set(c, r, v) { if (c >= 0 && c < W && r >= 0 && r < H) t[c + r * W] = v; },
    find(ch) { return marks.filter((m) => m.ch === ch); },
  };
}
export const feetOf = (m) => ({ x: m.c * TILE + TILE / 2, y: (m.r + 1) * TILE });

// Move a body (x centre, y feet, w, h) by dx, dy against the tiles, an axis at a time, in short sub-steps so nothing
// passes through a tile. One-way platforms hold a body that comes down onto them from above (unless b.drop).
export function moveBody(lv, b, dx, dy) {
  const hit = { x: 0, y: 0 };
  const n = Math.max(1, Math.ceil(Math.max(Math.abs(dx), Math.abs(dy)) / 6));
  for (let i = 0; i < n; i++) {
    const sx = dx / n, sy = dy / n;
    if (sx && !hit.x) {
      b.x += sx;
      const edge = sx > 0 ? b.x + b.w / 2 : b.x - b.w / 2, c = Math.floor(edge / TILE);
      for (let r = Math.floor((b.y - b.h) / TILE); r <= Math.floor((b.y - 0.01) / TILE); r++) if (SOLID(lv.get(c, r))) {
        b.x = sx > 0 ? c * TILE - b.w / 2 - 0.01 : (c + 1) * TILE + b.w / 2 + 0.01; hit.x = Math.sign(sx); break;
      }
    }
    if (sy && !hit.y) {
      const before = b.y;
      b.y += sy;
      const r = sy > 0 ? Math.floor(b.y / TILE) : Math.floor((b.y - b.h) / TILE);
      for (let c = Math.floor((b.x - b.w / 2) / TILE); c <= Math.floor((b.x + b.w / 2 - 0.01) / TILE); c++) {
        const t = lv.get(c, r);
        const oneway = t === 2 && sy > 0 && !b.drop && before <= r * TILE + 0.01;
        if (SOLID(t) || oneway) { b.y = sy > 0 ? r * TILE : (r + 1) * TILE + b.h + 0.01; hit.y = Math.sign(sy); break; }
      }
    }
  }
  return hit;
}
// Standing on something right now (a solid tile or a one-way platform under the feet)?
export function grounded(lv, b) {
  const r = Math.floor((b.y + 0.5) / TILE);
  if (Math.abs(b.y - r * TILE) > 0.6) return false;
  for (let c = Math.floor((b.x - b.w / 2) / TILE); c <= Math.floor((b.x + b.w / 2 - 0.01) / TILE); c++) {
    const t = lv.get(c, r);
    if (SOLID(t) || (t === 2 && !b.drop)) return true;
  }
  return false;
}
const touches = (lv, b, side) => {
  const c = Math.floor((b.x + side * (b.w / 2 + 1)) / TILE);
  for (let r = Math.floor((b.y - b.h + 2) / TILE); r <= Math.floor((b.y - 2) / TILE); r++) if (SOLID(lv.get(c, r))) return true;
  return false;
};
export const overlap = (a, b) => Math.abs(a.x - b.x) * 2 < a.w + b.w && a.y - a.h < b.y && b.y - b.h < a.y;

// ---- the player's moves ---------------------------------------------------------------------------------------
// A game passes only what it changes. 0 / false / null turns a move off.
export const MOVES = {
  w: 12, h: 26, hp: 5, iframes: 1.2,
  run: 150, accel: 1500, airAccel: 1100, airControl: 1, gravity: 1100, jump: 360, maxFall: 420, cut: 3,
  coyote: 0.1, buffer: 0.12,
  dash: 0, dashTime: 0.22, dashCool: 0.15, airDash: 0,      // dash speed (0: none); air dashes before landing
  roll: 0, rollTime: 0.36, rollCool: 0.3,                    // a roll: low, quick, and nothing hurts you during it
  wallJump: false, wallSlide: 70,
  doubleJump: false,
  ledge: false, climbTime: 0.32,                             // grab a ledge while falling past it; Up or Jump climbs
  crouch: false,
  fallHurt: 0, fallKill: 0,                                  // landing from this many tiles hurts / kills (0: never)
  careful: 0,                                                // walking slower than this crosses spikes unhurt (0: never)
  spikes: 1,                                                 // damage from spikes (a big number kills)
  melee: null,     // { reach, height, time, active: [from, to] share of time, combo: [damage...], window, knock, reflect, cut }
  gun: null,       // { speed, rate, damage, aim8, spread: [angles], charge: seconds, bigDamage, life, ammo }
  thrown: null,    // { speed, up, damage, cost, kind, boom } a sub-weapon thrown in an arc (Special); boom: it explodes (radius)
  parry: 0,        // seconds a parry (Up, or Dash while a guard is near) stays up
};
export function createPlayer(lv, at, moves) {
  const m = { ...MOVES, ...moves };
  return {
    m, x: at.x, y: at.y, vx: 0, vy: 0, w: m.w, h: m.h, face: 1, hp: m.hp, maxHp: m.hp, alive: true,
    onGround: true, coyote: 0, buffer: 0, jumpHeld: false, jumps: 0, airDashes: m.airDash, dashT: 0, dashCool: 0, dashJump: false,
    rollT: 0, wall: 0, wallLock: 0, ledge: null, climbT: 0, crouch: false, drop: false,
    attackT: 0, combo: 0, comboT: 0, swing: 0, hitList: null, shootCool: 0, charge: 0, aim: [1, 0], parryT: 0,
    inv: 0, hurtT: 0, fallFrom: at.y, state: "idle", t: 0, runDist: 0, ammo: m.gun?.ammo ?? Infinity,
  };
}

// ---- enemies --------------------------------------------------------------------------------------------------
// Kinds a level places by letter (a game may change any number in `kinds`, or add a kind with its own think()).
export const KINDS = {
  grunt: { letter: "g", w: 12, h: 24, hp: 3, speed: 40, touch: 1, sight: 90, windup: 0.45, lunge: 170, slash: 1, score: 100 },
  gunner: { letter: "s", w: 12, h: 24, hp: 2, speed: 0, touch: 1, sight: 230, rate: 1.7, shot: 150, damage: 1, score: 150 },
  flyer: { letter: "b", w: 14, h: 10, hp: 1, speed: 55, touch: 1, sight: 200, fly: true, score: 80 },
  turret: { letter: "t", w: 14, h: 14, hp: 4, speed: 0, touch: 1, sight: 240, rate: 2.2, shot: 130, damage: 1, still: true, aimed: true, score: 200 },
  brute: { letter: "B", w: 20, h: 32, hp: 9, speed: 26, touch: 2, sight: 150, charge: 210, heavy: true, score: 400 },
  guard: { letter: "G", w: 12, h: 26, hp: 4, speed: 34, touch: 0, sight: 120, windup: 0.55, slash: 1, duel: true, block: 0.03, score: 300 },
  boss: { letter: "K", w: 24, h: 38, hp: 40, speed: 60, touch: 2, sight: 400, heavy: true, boss: true, rate: 1.1, shot: 170, damage: 2, score: 3000 },
};
export function spawnEnemy(world, kind, x, y) {
  const k = { ...KINDS[kind], ...world.kinds[kind] };
  const e = { kind, k, x, y, x0: x, w: k.w, h: k.h, vx: 0, vy: 0, hp: k.hp, maxHp: k.hp, face: -1, alive: true, state: "idle", t: 0, cd: 0.6 + world.rnd() * 0.8,
    hitT: 0, home: { x, y }, phase: 0, id: world.nextId++ };
  world.enemies.push(e);
  return e;
}

// ---- the world ------------------------------------------------------------------------------------------------
export function mulberry32(seed) {
  return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
// rows: the level text; start: the mark letter where the player starts; camera: { room: [w, h] in tiles } snaps to
// rooms (flip-screen), { oneWay: true } never scrolls back.
export function createWorld({ rows, moves = {}, kinds = {}, seed = 1, start = "P", camera = {}, gateOpen = 6 }) {
  const lv = parseLevel(rows);
  const at = feetOf(lv.find(start)[0] ?? { c: 2, r: 2 });
  const world = { lv, kinds, rnd: mulberry32(seed), nextId: 1, time: 0, hitstop: 0, shake: 0, events: [], enemies: [], shots: [], items: [],
    camera: { x: 0, y: 0, ...camera }, gateOpen, gatesT: 0, loose: new Map(), keys: 0, stats: { kills: 0, hits: 0, hurts: 0, shots: 0, damage: 0 } };
  world.p = createPlayer(lv, at, moves);
  const byLetter = Object.fromEntries(Object.entries({ ...KINDS, ...kinds }).map(([name, k]) => [k.letter ?? KINDS[name]?.letter, name]));
  for (const m of lv.marks) {
    const f = feetOf(m);
    if (byLetter[m.ch]) spawnEnemy(world, byLetter[m.ch], f.x, f.y);
    else if (m.ch !== start) world.items.push({ ch: m.ch, c: m.c, r: m.r, x: f.x, y: f.y - TILE / 2, taken: false });
  }
  snapCamera(world);
  return world;
}

// ctl: { dir (-1..1), up, down, jump (pressed this step), jumpHeld, attack, dash, shoot (held), shootPressed, special }
export function stepWorld(world, ctl, dt) {
  world.events.length = 0;
  // A few still frames on a big hit. A press made during them is kept for the first step after, never dropped.
  const PRESSES = ["jump", "attack", "dash", "shootPressed", "special", "parry"];
  if (world.hitstop > 0) {
    world.hitstop = Math.max(0, world.hitstop - dt);
    for (const k of PRESSES) if (ctl[k]) (world.pending ??= {})[k] = true;
    return;
  }
  if (world.pending) { ctl = { ...ctl, ...world.pending }; world.pending = null; }
  world.time += dt;
  world.shake = Math.max(0, world.shake - dt * 3);
  stepPlayer(world, ctl, dt);
  stepShots(world, dt);
  for (const e of world.enemies) if (e.alive) stepEnemy(world, e, dt);
  stepTiles(world, dt);
  for (const it of world.items) if (!it.taken && world.p.alive && Math.abs(it.x - world.p.x) < 12 && it.y > world.p.y - world.p.h - 8 && it.y < world.p.y + 4) {
    world.events.push({ type: "item", item: it });             // the game decides what an item does (and sets taken)
  }
  followCamera(world, dt);
}
const say = (world, type, x, y, extra) => world.events.push({ type, x, y, ...extra });

function stepPlayer(world, ctl, dt) {
  const p = world.p, m = p.m, lv = world.lv;
  p.t += dt;
  if (!p.alive) { p.vy = Math.min(m.maxFall, p.vy + m.gravity * dt); p.vx *= 0.9; moveBody(lv, p, p.vx * dt, p.vy * dt); p.state = "dead"; return; }
  for (const k of ["inv", "hurtT", "dashCool", "wallLock", "comboT", "shootCool", "parryT"]) p[k] = Math.max(0, p[k] - dt);
  const control = p.hurtT <= 0;
  const dir = control ? ctl.dir : 0;
  if (dir && control && !p.attackT && p.dashT <= 0 && p.rollT <= 0) p.face = Math.sign(dir);
  p.buffer = ctl.jump ? m.buffer : Math.max(0, p.buffer - dt);
  p.jumpHeld = ctl.jumpHeld;

  // Hanging from a ledge: Up or Jump climbs on, Down lets go.
  if (p.ledge) {
    p.vx = 0; p.vy = 0;
    if (p.climbT > 0) {
      p.climbT -= dt;
      if (p.climbT <= 0) { p.x = p.ledge.x; p.y = p.ledge.y; p.ledge = null; p.onGround = true; say(world, "climb", p.x, p.y); }
      p.state = "climb"; return;
    }
    if ((ctl.up || p.buffer > 0) && control) { p.climbT = m.climbTime; p.buffer = 0; }
    else if (ctl.down) { p.ledge = null; p.fallFrom = p.y; p.wallLock = 0.2; }
    p.state = "ledge"; return;
  }

  // Dash and roll.
  if (ctl.dash && control && m.dash && p.dashCool <= 0 && p.dashT <= 0 && (p.onGround || p.airDashes > 0) && !p.crouch) {
    p.dashT = m.dashTime; p.dashCool = m.dashTime + m.dashCool; if (!p.onGround) p.airDashes--; p.vy = 0;
    if (dir) p.face = Math.sign(dir);
    say(world, "dash", p.x, p.y, { air: !p.onGround });
  }
  if (ctl.dash && control && m.roll && p.dashCool <= 0 && p.rollT <= 0 && p.onGround) {
    p.rollT = m.rollTime; p.dashCool = m.rollTime + m.rollCool; if (dir) p.face = Math.sign(dir); p.inv = Math.max(p.inv, m.rollTime);
    say(world, "roll", p.x, p.y);
  }
  // Parry: Up (or the parry key) raises the guard for a moment; a strike that lands on it is turned aside.
  if (m.parry && ctl.parry && control && p.parryT <= 0 && !p.attackT) { p.parryT = m.parry; say(world, "parry", p.x, p.y); }
  // Crouch (on the ground, Down held): lower and still. Down + Jump on a one-way platform drops through it.
  p.crouch = !!(m.crouch && ctl.down && p.onGround && p.dashT <= 0 && p.rollT <= 0);
  p.h = p.crouch || p.rollT > 0 ? Math.round(m.h * 0.6) : m.h;
  if (p.drop && (p.y > p.dropY + 4 || p.onGround === false && p.vy > 200)) p.drop = false;
  if (ctl.down && p.buffer > 0 && p.onGround && standingOnPlatform(lv, p)) { p.drop = true; p.dropY = p.y; p.buffer = 0; p.onGround = false; p.y += 1; }

  // Running. A ground dash carried into a jump keeps its speed in the air (dash-jump).
  let target = dir * (p.dashJump ? m.dash : m.run);
  if (p.crouch) target = 0;
  if (p.dashT > 0) { p.dashT -= dt; p.vx = p.face * m.dash; p.vy = 0; if (p.dashT <= 0 && p.onGround) p.vx = p.face * m.run; }
  else if (p.rollT > 0) { p.rollT -= dt; p.vx = p.face * m.roll; }
  else if (p.wallLock <= 0) {
    const a = p.onGround ? m.accel : m.airAccel * m.airControl;
    if (!p.onGround && m.airControl === 0) { /* committed jumps: keep the take-off speed */ }
    else p.vx += Math.sign(target - p.vx) * Math.min(Math.abs(target - p.vx), a * dt);
  }
  if (p.attackT > 0 && p.onGround && m.melee?.root !== false) p.vx *= 0.8;     // planting the feet to swing

  // Jumping: coyote time, buffered presses, wall jumps, a double jump, and a short hop when Jump is let go early.
  p.coyote = p.onGround ? m.coyote : Math.max(0, p.coyote - dt);
  if (p.buffer > 0 && !ctl.down && control && !p.crouch) {
    if (p.coyote > 0 || (p.dashT > 0 && p.onGround)) {
      p.vy = -m.jump; p.dashJump = !!(m.dash && (p.dashT > 0 || Math.abs(p.vx) > m.run + 1)); p.dashT = 0;
      p.coyote = 0; p.buffer = 0; p.onGround = false; p.jumps = 1; p.fallFrom = p.y; say(world, "jump", p.x, p.y);
    } else if (m.wallJump && p.wall) {                       // a short kick: holding toward the wall brings you back to it
      p.vy = -m.jump * 0.95; p.vx = -p.wall * m.run * 0.9; p.face = -p.wall; p.wallLock = 0.12; p.dashJump = !!(m.dash && ctl.dashHeld);
      if (p.dashJump) p.vx = -p.wall * m.dash;
      p.buffer = 0; p.fallFrom = p.y; say(world, "walljump", p.x, p.y);
    } else if (m.doubleJump && p.jumps < 2) {
      p.vy = -m.jump * 0.9; p.jumps = 2; p.buffer = 0; p.fallFrom = p.y; say(world, "jump2", p.x, p.y);
    }
  }
  if (!p.jumpHeld && p.vy < -m.jump / m.cut && p.wallLock <= 0) p.vy = -m.jump / m.cut;
  if (p.dashT <= 0) p.vy = Math.min(p.wall && p.vy > 0 && m.wallJump ? m.wallSlide : m.maxFall, p.vy + m.gravity * dt);
  if (p.vy < 0 || p.onGround) p.fallFrom = Math.min(p.fallFrom, p.y);

  // Move, then work out what we are touching.
  const wasGround = p.onGround, vyBefore = p.vy;
  const hit = moveBody(lv, p, p.vx * dt, p.vy * dt);
  if (hit.x) { p.vx = 0; if (p.dashT > 0) p.dashT = 0; if (world.keys > 0) unlock(world, p, hit.x); }
  if (hit.y) p.vy = 0;
  p.onGround = grounded(lv, p) && p.vy >= 0;
  if (p.onGround) {
    if (!wasGround) landed(world, p, vyBefore);
    p.airDashes = m.airDash; p.jumps = 0; p.dashJump = false; p.fallFrom = p.y;
  }
  p.wall = !p.onGround && m.wallJump && dir ? (touches(lv, p, dir) ? dir : 0) : 0;
  if (m.ledge && !p.onGround && p.vy > -40 && !p.ledge && p.wallLock <= 0) grabLedge(world, p, dir);
  if (p.onGround && Math.abs(p.vx) > 1) p.runDist += Math.abs(p.vx) * dt;

  // Attacks: a melee combo, a gun (with a charge shot), a thrown sub-weapon.
  if (m.melee) melee(world, p, ctl, dt);
  if (m.gun) gun(world, p, ctl, dt);
  if (m.thrown && ctl.special && control && world.p.ammo2 !== 0) {
    const cost = m.thrown.cost ?? 1;
    if ((p.ammo2 ?? Infinity) >= cost) {
      p.ammo2 = (p.ammo2 ?? Infinity) - cost;
      world.shots.push({ from: "player", kind: m.thrown.kind ?? "thrown", x: p.x + p.face * 6, y: p.y - p.h * 0.7, vx: p.face * m.thrown.speed + p.vx * 0.3, vy: -m.thrown.up,
        r: 5, damage: m.thrown.damage, gravity: m.gravity * 0.8, life: 2.5, pierce: !m.thrown.boom, boom: m.thrown.boom ?? 0, spin: 0, hit: new Set() });
      say(world, "throw", p.x, p.y);
    }
  }

  // Spikes, and the state the art draws.
  const c0 = Math.floor((p.x - p.w / 2 + 2) / TILE), c1 = Math.floor((p.x + p.w / 2 - 2) / TILE), rFeet = Math.floor((p.y - 1) / TILE);
  for (let c = c0; c <= c1; c++) if (lv.get(c, rFeet) === 3) {
    if (m.careful && Math.abs(p.vx) < m.careful && p.onGround) break;
    hurtPlayer(world, m.spikes, p.x - p.face, "spikes"); break;
  }
  p.state = p.dashT > 0 ? "dash" : p.rollT > 0 ? "roll" : p.hurtT > 0 ? "hurt" : p.attackT > 0 ? "attack" : p.wall && p.vy > 0 ? "wall"
    : !p.onGround ? (p.vy < 0 ? "jump" : "fall") : p.crouch ? "crouch" : Math.abs(p.vx) > 8 ? "run" : "idle";
}
// Walking into a locked door with a key opens the whole door (every door tile in that column) and uses the key.
function unlock(world, p, side) {
  const lv = world.lv, c = Math.floor((p.x + side * (p.w / 2 + 2)) / TILE);
  for (let r = Math.floor((p.y - p.h) / TILE); r <= Math.floor((p.y - 1) / TILE); r++) if (lv.get(c, r) === 6) {
    let top = r, bottom = r;
    while (lv.get(c, top - 1) === 6) top--;
    while (lv.get(c, bottom + 1) === 6) bottom++;
    for (let k = top; k <= bottom; k++) lv.set(c, k, 0);
    world.keys--;
    say(world, "unlock", c * TILE + TILE / 2, (bottom + 1) * TILE);
    return;
  }
}
function standingOnPlatform(lv, p) {
  const r = Math.floor((p.y + 0.5) / TILE);
  for (let c = Math.floor((p.x - p.w / 2) / TILE); c <= Math.floor((p.x + p.w / 2 - 0.01) / TILE); c++) if (lv.get(c, r) === 2) return true;
  return false;
}
function landed(world, p, vy) {
  const tiles = (p.y - p.fallFrom) / TILE, m = p.m;
  say(world, "land", p.x, p.y, { hard: vy > 380, tiles: +tiles.toFixed(1) });
  if (m.fallKill && tiles >= m.fallKill) hurtPlayer(world, 99, p.x, "fall");
  else if (m.fallHurt && tiles >= m.fallHurt) { hurtPlayer(world, 1, p.x, "fall", true); p.hurtT = 0.45; p.vx = 0; }
  // Loose floor under the feet starts to give.
  const r = Math.floor((p.y + 1) / TILE);
  for (let c = Math.floor((p.x - p.w / 2) / TILE); c <= Math.floor((p.x + p.w / 2 - 0.01) / TILE); c++) shakeLoose(world, c, r);
}
function shakeLoose(world, c, r) {
  if (world.lv.get(c, r) === 4 && !world.loose.has(`${c},${r}`)) { world.loose.set(`${c},${r}`, { c, r, t: 0.5 }); say(world, "loose", c * TILE + 8, r * TILE); }
}
function grabLedge(world, p, dir) {
  const lv = world.lv, face = dir || p.face;
  const c = Math.floor((p.x + face * (p.w / 2 + 2)) / TILE);
  const handY = p.y - p.h, r = Math.floor((handY + 4) / TILE);
  const top = r * TILE;
  if (Math.abs(handY - top) > 7) return;
  if (!SOLID(lv.get(c, r)) || SOLID(lv.get(c, r - 1)) || SOLID(lv.get(c, r - 2))) return;
  if (SOLID(lv.get(Math.floor(p.x / TILE), r - 1))) return;              // no room above our own head
  p.face = face; p.ledge = { x: c * TILE + TILE / 2, y: top, c, r };
  p.x = face > 0 ? c * TILE - p.w / 2 - 0.02 : (c + 1) * TILE + p.w / 2 + 0.02; p.y = top + p.h;
  p.vx = 0; p.vy = 0; p.dashJump = false;
  say(world, "grab", p.x, top);
}

function melee(world, p, ctl, dt) {
  const w = p.m.melee;
  if (ctl.attack && p.attackT <= 0 && p.hurtT <= 0 && p.rollT <= 0) {
    p.combo = p.comboT > 0 ? (p.combo + 1) % w.combo.length : 0;
    p.attackT = w.time * (p.combo === w.combo.length - 1 ? 1.25 : 1); p.swing = p.attackT; p.hitList = new Set(); p.comboT = 0;
    if (p.dashT > 0 && w.dashCut) p.dashT = 0;
    say(world, "swing", p.x, p.y, { combo: p.combo });
  }
  if (p.attackT <= 0) return;
  p.attackT -= dt;
  const k = 1 - p.attackT / p.swing, [a0, a1] = w.active ?? [0.2, 0.7];
  if (p.attackT <= 0) { p.attackT = 0; p.comboT = w.window ?? 0.3; return; }
  if (k < a0 || k > a1) return;
  const box = { x: p.x + p.face * (p.w / 2 + w.reach / 2 - 2), y: p.y - (p.crouch ? 0 : p.h * 0.15), w: w.reach, h: w.height ?? p.h * 1.1 };
  const damage = w.combo[p.combo] ?? 1;
  for (const e of world.enemies) if (e.alive && !p.hitList.has(e) && overlap(box, e)) {
    p.hitList.add(e);
    const backstab = w.backstab && e.face === p.face ? w.backstab : 1;
    damageEnemy(world, e, damage * backstab, p.face, w.knock ?? 90);
  }
  // reflect: enemy shots fly back for double damage; cut: they are struck from the air (never a ground wave).
  if (w.reflect || w.cut) for (const s of world.shots) if (s.from === "enemy" && s.life > 0 && !(w.cut && !w.reflect && s.ground) && Math.abs(s.x - box.x) < box.w / 2 + s.r && s.y > box.y - box.h - s.r && s.y < box.y + s.r) {
    if (w.reflect) { s.from = "player"; s.vx = -s.vx * 1.3; s.vy = -s.vy; s.damage = (s.damage ?? 1) * 2; say(world, "reflect", s.x, s.y); }
    else { s.life = 0; say(world, "cut", s.x, s.y); }
  }
  // Loose tiles and breakables (a game marks them as items with .breakable) break under a swing.
  for (const it of world.items) if (it.breakable && !it.taken && Math.abs(it.x - box.x) < box.w / 2 + 6 && it.y > box.y - box.h - 6 && it.y < box.y + 6) world.events.push({ type: "break", item: it });
}
function gun(world, p, ctl, dt) {
  const g = p.m.gun;
  // Aim: eight ways (Up, Down in the air, diagonals with a direction), or straight ahead.
  let ax = p.face, ay = 0;
  if (g.aim8) {
    if (ctl.up) { ay = -1; ax = ctl.dir ? Math.sign(ctl.dir) : 0; }
    else if (ctl.down && !p.onGround) { ay = 1; ax = ctl.dir ? Math.sign(ctl.dir) : 0; }
  }
  const len = Math.hypot(ax, ay) || 1;
  p.aim = [ax / len, ay / len];
  const fire = (damage, big) => {
    if (p.ammo <= 0) { p.ammo = Infinity; world.events.push({ type: "weapon", name: null }); return; }
    const muzzle = { x: p.x + p.aim[0] * 12, y: p.y - (p.crouch ? p.h * 0.55 : p.h * 0.62) + p.aim[1] * 10 };
    for (const off of big ? [0] : g.spread ?? [0]) {
      const a = Math.atan2(p.aim[1], p.aim[0]) + off;
      world.shots.push({ from: "player", kind: big ? "big" : "bullet", x: muzzle.x, y: muzzle.y, vx: Math.cos(a) * g.speed, vy: Math.sin(a) * g.speed,
        r: big ? 7 : 3, damage, life: g.life ?? 0.9, pierce: big, hit: big ? new Set() : null });
    }
    if (Number.isFinite(p.ammo)) p.ammo--;
    world.stats.shots++;
    say(world, big ? "bigshot" : "shoot", muzzle.x, muzzle.y);
  };
  if (g.charge) {
    if (ctl.shootPressed && p.shootCool <= 0 && p.hurtT <= 0) { fire(g.damage, false); p.shootCool = 1 / g.rate; }
    if (ctl.shoot) p.charge += dt;
    else { if (p.charge >= g.charge) { fire(g.bigDamage, true); p.shootCool = 0.25; } p.charge = 0; }
  } else if ((ctl.shoot || ctl.shootPressed) && p.shootCool <= 0 && p.hurtT <= 0 && p.rollT <= 0) { fire(g.damage, false); p.shootCool = 1 / g.rate; }   // a tap too quick for a frame still fires
}

export function hurtPlayer(world, damage, fromX, why = "hit", noKnock = false) {
  const p = world.p;
  if (!p.alive || (p.inv > 0 && why !== "fall" && why !== "pit")) return false;
  p.hp = Math.max(0, p.hp - damage);
  world.stats.hurts++; world.stats.damage += Math.min(damage, 99);
  p.inv = p.m.iframes; p.ledge = null; p.dashT = 0; p.rollT = 0; p.attackT = 0; p.charge = 0;
  if (!noKnock) { p.hurtT = 0.28; p.vx = Math.sign(p.x - fromX || -p.face) * 130; p.vy = -190; }
  world.shake = Math.max(world.shake, 0.5);
  say(world, "hurt", p.x, p.y, { why, damage });
  if (p.hp <= 0) { p.alive = false; say(world, "dead", p.x, p.y, { why }); }
  return true;
}
export function damageEnemy(world, e, damage, dirX, knock = 90) {
  if (!e.alive) return;
  if (e.k.duel && e.state === "block" && Math.sign(dirX) === -e.face) { say(world, "block", e.x, e.y - e.h / 2); e.vx = dirX * 60; return; }
  e.hp -= damage; e.hitT = 0.12; world.stats.hits++;
  if (!e.k.heavy) { e.vx = dirX * knock; if (!e.k.fly && !e.k.still) e.vy = -80; if (e.state === "windup" || e.state === "strike") { e.state = "stagger"; e.t = 0.3; } }
  world.hitstop = Math.max(world.hitstop, e.hp <= 0 ? 0.08 : 0.035);
  say(world, "hit", e.x, e.y - e.h / 2, { kind: e.kind, damage });
  if (e.hp <= 0) {
    e.alive = false; world.stats.kills++; world.shake = Math.max(world.shake, e.k.boss ? 1.2 : 0.3);
    say(world, "kill", e.x, e.y - e.h / 2, { kind: e.kind, score: e.k.score, enemy: e });
  }
}

// Enemy thinking: each kind is a small state machine. Everything they do is seeded and stepped like the player.
function stepEnemy(world, e, dt) {
  const p = world.p, k = e.k, lv = world.lv;
  e.t = Math.max(0, e.t - dt); e.cd = Math.max(0, e.cd - dt); e.hitT = Math.max(0, e.hitT - dt);
  const dx = p.x - e.x, dy = (p.y - p.h / 2) - (e.y - e.h / 2), dist = Math.hypot(dx, dy);
  const sees = p.alive && dist < k.sight && Math.abs(dy) < (k.fly ? k.sight : 60) && onScreen(world, e, 40);
  if (k.think) k.think(world, e, dt, { dx, dy, dist, sees });
  else if (k.boss) bossThink(world, e, dt, dx, sees);
  else if (k.duel) duelThink(world, e, dt, dx, sees);
  else if (k.fly) {
    if (sees) { e.face = Math.sign(dx) || e.face; const a = Math.atan2(dy, dx); e.vx += (Math.cos(a) * k.speed - e.vx) * dt * 2; e.vy += (Math.sin(a) * k.speed + Math.sin(world.time * 4 + e.id) * 40 - e.vy) * dt * 2; }
    else { e.vx *= 0.95; e.vy = Math.sin(world.time * 2 + e.id) * 14; }
  } else if (k.charge) {                                      // brute: walks, then charges when level with you
    if (e.state === "charge") { e.vx = e.face * k.charge; if (e.t <= 0) { e.state = "idle"; e.cd = 1.4; } }
    else if (e.state === "windup") { e.vx = 0; if (e.t <= 0) { e.state = "charge"; e.t = 0.9; say(world, "charge", e.x, e.y); } }
    else { patrol(world, e); if (sees && e.cd <= 0 && Math.abs(dy) < 20) { e.face = Math.sign(dx); e.state = "windup"; e.t = 0.6; } }
  } else if (k.rate) {                                        // gunner and turret: face you and fire
    if (!k.still) { e.vx = 0; }
    if (sees) {
      e.face = Math.sign(dx) || e.face;
      if (e.cd <= 0) {
        e.cd = k.rate * (0.8 + world.rnd() * 0.4);
        const a = k.aimed ? Math.atan2(dy, dx) : (dx > 0 ? 0 : Math.PI);
        world.shots.push({ from: "enemy", kind: "enemy", x: e.x + Math.cos(a) * 8, y: e.y - e.h * 0.6 + Math.sin(a) * 6, vx: Math.cos(a) * k.shot, vy: Math.sin(a) * k.shot, r: 3, damage: k.damage, life: 3 });
        say(world, "enemyshot", e.x, e.y - e.h * 0.6);
      }
    }
  } else {                                                    // grunt: patrol; wind up, then lunge and slash
    if (e.state === "windup") { e.vx = 0; if (e.t <= 0) { e.state = "strike"; e.t = 0.25; e.vx = e.face * k.lunge; say(world, "enemyswing", e.x, e.y); } }
    else if (e.state === "strike") { e.vx *= 0.9; if (Math.abs(dx) < 22 + p.w / 2 && Math.abs(dy) < 24 && Math.sign(dx) === e.face) strikePlayer(world, e, k.slash); if (e.t <= 0) { e.state = "idle"; e.cd = 0.9; } }
    else if (e.state === "stagger") { if (e.t <= 0) { e.state = "idle"; e.cd = 0.5; } }
    else { patrol(world, e); if (sees && e.cd <= 0 && Math.abs(dx) < 46 && Math.abs(dy) < 24) { e.face = Math.sign(dx) || e.face; e.state = "windup"; e.t = k.windup; } else if (sees) e.face = Math.sign(dx) || e.face; }
  }
  // Bodies: gravity (not for fliers and turrets), tiles, edges.
  if (!k.fly && !k.still) {
    e.vy = Math.min(420, e.vy + 1100 * dt);
    const hit = moveBody(lv, e, e.vx * dt, e.vy * dt);
    if (hit.y) e.vy = 0;
    if (hit.x && e.state !== "charge") e.face = -e.face;
    if (hit.x && e.state === "charge") { e.state = "idle"; e.cd = 1.2; world.shake = Math.max(world.shake, 0.4); say(world, "thud", e.x, e.y); }
    if (e.y - e.h > lv.H * TILE) { e.alive = false; }
    if (!e.k.heavy) e.vx *= Math.pow(0.02, dt);
  } else if (k.fly) { e.x += e.vx * dt; e.y += e.vy * dt; }
  // Touching hurts (a brute charging hurts more).
  if (k.touch && p.alive && overlap(e, p)) hurtPlayer(world, e.state === "charge" ? k.touch + 1 : k.touch, e.x);
}
function patrol(world, e) {
  const k = e.k, lv = world.lv;
  if (!k.speed) return;
  const ahead = Math.floor((e.x + e.face * (e.w / 2 + 2)) / TILE), row = Math.floor((e.y - 1) / TILE);
  if (SOLID(lv.get(ahead, row)) || !(SOLID(lv.get(ahead, row + 1)) || lv.get(ahead, row + 1) === 2) || Math.abs(e.x - e.home.x) > 90) {
    e.face = -e.face; if (Math.abs(e.x - e.home.x) > 90) e.face = Math.sign(e.home.x - e.x) || e.face;
  }
  e.vx = e.face * k.speed;
}
function strikePlayer(world, e, damage) {
  const p = world.p;
  if (p.parryT > 0 && p.face === -e.face) { e.state = "stagger"; e.t = 0.7; e.vx = -e.face * 90; p.parryT = 0; say(world, "parried", e.x, e.y - e.h / 2); world.hitstop = 0.06; return; }
  if (hurtPlayer(world, damage, e.x)) e.state = "idle";
}
// Sword duel (guards): close in, keep a sword's length, then strike or raise the blade to block your swings.
// block: the chance, each step at 60 a second, that a guard raises its blade against a swing it sees coming.
function duelThink(world, e, dt, dx, sees) {
  const k = e.k, dist = Math.abs(dx);
  if (e.state === "windup") { e.vx = 0; if (e.t <= 0) { e.state = "strike"; e.t = 0.22; say(world, "enemyswing", e.x, e.y); } return; }
  if (e.state === "strike") { e.vx = e.face * 40; if (dist < 30 && Math.abs(world.p.y - e.y) < 20) strikePlayer(world, e, k.slash); if (e.t <= 0) { e.state = "guard"; e.cd = 0.5 + world.rnd() * 0.6; } return; }
  if (e.state === "stagger") { if (e.t <= 0) { e.state = "guard"; e.cd = 0.3; } return; }
  if (e.state === "block") { e.vx = 0; if (e.t <= 0) { e.state = "guard"; e.cd = 0.2; } return; }
  if (!sees) { patrol(world, e); e.state = "idle"; return; }
  e.state = "guard"; e.face = Math.sign(dx) || e.face;
  e.vx = dist > 34 ? e.face * k.speed : dist < 24 ? -e.face * k.speed : 0;
  if (world.p.attackT > 0 && dist < 44 && world.rnd() < (k.block ?? 0.03) * dt * 60 && e.cd <= 0.2) { e.state = "block"; e.t = 0.35; return; }
  if (e.cd <= 0 && dist < 40) { e.state = "windup"; e.t = k.windup; }
}
// The boss: three moves in turn: a dash across the floor, a leap with a spread of shots, a ground slam with a wave.
function bossThink(world, e, dt, dx, sees) {
  const k = e.k;
  // Once awake it keeps fighting while you live, even from a doorway or the edge of the screen (no free hits).
  if (!sees && e.state === "idle" && (!e.awake || !world.p.alive)) { e.vx = 0; return; }
  e.awake = true;
  // In a castle of rooms the boss keeps to its own room.
  const room = world.camera.room;
  if (room) {
    const w = room[0] * TILE, left = Math.floor(e.x0 / w) * w + e.w / 2 + 1, right = left + w - e.w - 2;
    if (e.x < left) { e.x = left; e.vx = Math.max(0, e.vx); } else if (e.x > right) { e.x = right; e.vx = Math.min(0, e.vx); }
  }
  const enraged = e.hp < e.maxHp / 2;
  if (e.state === "idle") { e.vx = 0; e.face = Math.sign(dx) || e.face; if (e.cd <= 0) { e.phase = (e.phase + 1) % 3; e.state = ["dash", "leap", "slam"][e.phase] + "-windup"; e.t = enraged ? 0.35 : 0.6; say(world, "bosswarn", e.x, e.y); } return; }
  if (e.state === "dash-windup" && e.t <= 0) { e.state = "dash"; e.t = 0.75; say(world, "dash", e.x, e.y); }
  if (e.state === "dash") { e.vx = e.face * k.speed * 4; if (e.t <= 0) { e.state = "idle"; e.cd = enraged ? 0.5 : 0.9; } }
  if (e.state === "leap-windup" && e.t <= 0) { e.state = "leap"; e.vy = -460; e.vx = dx * 0.9; e.t = 0.45; }
  if (e.state === "leap" && e.t <= 0 && !e.fired) {
    e.fired = true;
    for (const a of enraged ? [-0.5, -0.25, 0, 0.25, 0.5] : [-0.35, 0, 0.35]) {
      const base = Math.atan2((world.p.y - 10) - (e.y - e.h / 2), world.p.x - e.x);
      world.shots.push({ from: "enemy", kind: "enemy", x: e.x, y: e.y - e.h / 2, vx: Math.cos(base + a) * k.shot, vy: Math.sin(base + a) * k.shot, r: 4, damage: k.damage, life: 3 });
    }
    say(world, "enemyshot", e.x, e.y);
  }
  if (e.state === "leap" && e.t <= 0 && grounded(world.lv, e)) { e.state = "idle"; e.fired = false; e.cd = enraged ? 0.5 : 0.9; e.vx = 0; }
  if (e.state === "slam-windup") { e.vx = 0; if (e.t <= 0) {
    e.state = "slam"; e.t = 0.4; world.shake = 1;
    for (const s of [-1, 1]) world.shots.push({ from: "enemy", kind: "wave", x: e.x + s * 14, y: e.y - 8, vx: s * 190, vy: 0, r: 7, damage: k.damage, life: 2.2, ground: true });
    say(world, "thud", e.x, e.y);
  } }
  if (e.state === "slam" && e.t <= 0) { e.state = "idle"; e.cd = enraged ? 0.6 : 1.1; }
}

function stepShots(world, dt) {
  const lv = world.lv, p = world.p;
  for (const s of world.shots) {
    if (s.life <= 0) continue;
    s.life -= dt;
    if (s.gravity) s.vy += s.gravity * dt;
    s.x += s.vx * dt; s.y += s.vy * dt; s.spin = (s.spin ?? 0) + dt * 14;
    const t = lv.get(Math.floor(s.x / TILE), Math.floor(s.y / TILE));
    if (SOLID(t) && !s.ground) { s.life = 0; say(world, "spark", s.x, s.y); continue; }
    if (s.ground && SOLID(lv.get(Math.floor((s.x + Math.sign(s.vx) * 6) / TILE), Math.floor((s.y - 4) / TILE)))) { s.life = 0; continue; }
    if (s.from === "player") {
      for (const e of world.enemies) if (e.alive && Math.abs(e.x - s.x) < e.w / 2 + s.r && s.y > e.y - e.h - s.r && s.y < e.y + s.r && !(s.hit?.has(e))) {
        damageEnemy(world, e, s.damage, Math.sign(s.vx) || 1, 60);
        if (s.pierce) s.hit.add(e); else { s.life = 0; break; }
      }
    } else if (p.alive && Math.abs(p.x - s.x) < p.w / 2 + s.r - 1 && s.y > p.y - p.h - s.r + 2 && s.y < p.y + s.r - 1) {
      if (p.parryT > 0 && Math.sign(s.vx) === -p.face) { s.from = "player"; s.vx = -s.vx; s.vy = -s.vy; say(world, "parried", s.x, s.y); continue; }
      if (hurtPlayer(world, s.damage ?? 1, s.x - s.vx)) s.life = 0;
    }
    if (s.x < world.camera.x - 80 || s.x > world.camera.x + VIEW.w + 80 || s.y > lv.H * TILE + 40) s.life = 0;
  }
  // A shot with a blast (a grenade) explodes where it ends: on a wall, the floor, an enemy, or at the end of its life.
  for (const s of world.shots) if (s.life <= 0 && s.boom && !s.boomed) {
    s.boomed = true; world.shake = Math.max(world.shake, 0.6);
    say(world, "boom", s.x, s.y, { r: s.boom });
    for (const e of world.enemies) if (e.alive && Math.hypot(e.x - s.x, (e.y - e.h / 2) - s.y) < s.boom + e.w / 2) damageEnemy(world, e, s.damage, Math.sign(e.x - s.x) || 1, 140);
  }
  world.shots = world.shots.filter((s) => s.life > 0);
}
// Loose floors fall; gates open while a plate ('p' item, stood on) has been pressed in the last few seconds.
function stepTiles(world, dt) {
  for (const [key, l] of world.loose) {
    l.t -= dt;
    if (l.t <= 0 && world.lv.get(l.c, l.r) === 4) { world.lv.set(l.c, l.r, 0); say(world, "crumble", l.c * TILE + 8, l.r * TILE + 8); world.loose.delete(key); }
  }
  const p = world.p;
  // Standing on loose floor (not only landing on it) also starts it.
  if (p.onGround) { const r = Math.floor((p.y + 1) / TILE); for (let c = Math.floor((p.x - p.w / 2) / TILE); c <= Math.floor((p.x + p.w / 2 - 0.01) / TILE); c++) shakeLoose(world, c, r); }
  const wasOpen = world.gatesT > 0;                     // before the plate: a press that opens the gates must change them
  const plate = world.items.find((it) => it.ch === "p" && Math.abs(it.x - p.x) < 10 && Math.abs(it.y + 8 - p.y) < 6 && p.onGround);
  if (plate) { if (world.gatesT <= 0) say(world, "gate", plate.x, plate.y, { open: true }); world.gatesT = world.gateOpen || Infinity; }
  world.gatesT = Math.max(0, world.gatesT - dt);
  const open = world.gatesT > 0;
  if (open !== wasOpen || !world.gatesInit) {
    world.gatesInit = true;
    for (let i = 0; i < world.lv.t.length; i++) {
      const c = i % world.lv.W, r = Math.floor(i / world.lv.W);
      if (world.lv.rows[r][c] !== "|") continue;
      const inside = Math.abs(c * TILE + 8 - p.x) < 8 + p.w / 2 && p.y > r * TILE && p.y - p.h < (r + 1) * TILE;
      world.lv.set(c, r, open || inside ? 0 : 5);
    }
    if (!open && wasOpen) say(world, "gate", p.x, p.y, { open: false });
  }
}

// ---- the camera ---------------------------------------------------------------------------------------------------
function followCamera(world, dt) {
  const c = world.camera, p = world.p, lv = world.lv;
  const maxX = Math.max(0, lv.W * TILE - VIEW.w), maxY = Math.max(0, lv.H * TILE - VIEW.h);
  if (c.room) { snapCamera(world); return; }
  const lead = p.face * 40;
  const tx = Math.min(maxX, Math.max(c.oneWay ? c.x : 0, p.x - VIEW.w / 2 + lead));
  c.x += (tx - c.x) * Math.min(1, dt * 5);
  if (c.oneWay) c.x = Math.max(c.x, c.left ?? 0);
  c.left = c.oneWay ? Math.max(c.left ?? 0, c.x) : 0;
  const ty = Math.min(maxY, Math.max(0, p.y - VIEW.h * 0.62));
  c.y += (ty - c.y) * Math.min(1, dt * 4);
  c.x = Math.min(maxX, Math.max(0, c.x)); c.y = Math.min(maxY, Math.max(0, c.y));
}
// Flip-screen rooms: the camera shows the whole room the player is in.
export function snapCamera(world) {
  const c = world.camera, p = world.p;
  if (!c.room) { c.x = Math.max(0, Math.min(world.lv.W * TILE - VIEW.w, world.p.x - VIEW.w / 2)); c.y = Math.max(0, Math.min(world.lv.H * TILE - VIEW.h, p.y - VIEW.h * 0.62)); return; }
  const [rw, rh] = c.room, cx = Math.floor(p.x / (rw * TILE)), cy = Math.floor((p.y - p.h / 2) / (rh * TILE));
  if (cx !== c.cx || cy !== c.cy) { c.cx = cx; c.cy = cy; world.events.push({ type: "room", cx, cy }); }
  c.x = cx * rw * TILE + (rw * TILE - VIEW.w) / 2; c.y = cy * rh * TILE + (rh * TILE - VIEW.h) / 2;
}
const onScreen = (world, e, pad) => e.x > world.camera.x - pad && e.x < world.camera.x + VIEW.w + pad && e.y > world.camera.y - pad && e.y - e.h < world.camera.y + VIEW.h + pad;
