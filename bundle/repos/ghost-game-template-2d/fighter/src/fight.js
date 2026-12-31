// The rules of Dusk Duel: two fighters on one stage, at a fixed step, with no engine and no page (data in, data out).
// Moves: walk, jump, a three-cut combo (the third launches), a slow heavy blow that breaks a guard, a jumping cut,
// a held block (raised just in time it is a parry: the attacker reels and is open to a counter), and a dodge that
// nothing can touch for most of its length. A blow that would end the duel ends it in slow motion. The duel AI at the
// bottom plays the rival with the same moves and the same keys a player has (a ctl object), and nothing more.
//
// Units are the pixels of the 480 x 272 view. x is a fighter's centre, y its feet; y grows down.
export const VIEW = { w: 480, h: 272 }, FLOOR = 236, STAGE = { left: 28, right: 452 };

export const MOVES = {
  hp: 100, walk: 112, back: 88, jump: 400, gravity: 1350, w: 16, h: 54,
  // Attacks: startup (the wind-up), active (it can hit), recover; reach from the body's edge; push on hit; stun: how
  // long a hit stops the other fighter. A cut's stun is longer than the step into the next cut of its chain and
  // shorter than its own recovery plus a fresh cut, so only the chain combos: no endless cuts.
  light: [
    { name: "cut", damage: 5, reach: 30, startup: 0.08, active: 0.07, recover: 0.16, push: 50, stun: 0.22 },
    { name: "slash", damage: 6, reach: 32, startup: 0.08, active: 0.07, recover: 0.18, push: 60, stun: 0.24 },
    { name: "rising", damage: 11, reach: 36, startup: 0.11, active: 0.09, recover: 0.32, push: 170, stun: 0.6, launch: true },
  ],
  heavy: { name: "heavy", damage: 15, reach: 38, startup: 0.34, active: 0.09, recover: 0.38, push: 190, stun: 0.65, breaks: true, launch: true },
  air: { name: "air", damage: 8, reach: 30, startup: 0.06, active: 0.14, recover: 0.12, push: 80, stun: 0.34 },
  chain: 0.32,                                  // after a cut lands or is blocked, press again this soon for the next
  parry: 0.14,                                  // a block raised this recently turns a blow aside
  reel: 0.7, guardBreak: 0.75, blockstun: 0.16,
  dodge: { time: 0.34, speed: 250, cool: 0.55, safe: [0.02, 0.28] },
  counter: 1.3,                                 // damage x this on a fighter reeling from a parry
};

export function mulberry32(seed) {
  return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
export function createFighter(id, x, face, hp = MOVES.hp) {
  return {
    id, x, y: FLOOR, vx: 0, vy: 0, face, w: MOVES.w, h: MOVES.h, hp, maxHp: hp, state: "idle", t: 0,
    move: null, moveT: 0, moveId: 0, landed: false, chain: 0, chainT: 0, queued: null, blockT: 0, dodgeT: 0, dodgeCool: 0,
    stun: 0, combo: 0, comboT: 0, onGround: true, alive: true, reeling: false,
    stats: { hits: 0, damage: 0, blocks: 0, parries: 0, dodges: 0, counters: 0, guardBreaks: 0, bestCombo: 0, swings: 0 },
  };
}
export function createDuel({ seed = 1, hp = [MOVES.hp, MOVES.hp] } = {}) {
  return { a: createFighter("you", 150, 1, hp[0]), b: createFighter("rival", 330, -1, hp[1]), time: 0, hitstop: 0, shake: 0, slowmo: 0, events: [], rnd: mulberry32(seed), over: null };
}

// ctl: { dir (-1..1), jump, light, heavy (pressed this step), block (held), dodge (pressed) }
export function stepDuel(duel, ctlA, ctlB, dt) {
  duel.events.length = 0;
  if (duel.hitstop > 0) {                       // a few still frames on a hit; presses made now are kept for after
    duel.hitstop = Math.max(0, duel.hitstop - dt);
    for (const [f, c] of [[duel.a, ctlA], [duel.b, ctlB]]) for (const k of ["light", "heavy", "dodge", "jump"]) if (c[k]) f.queued = f.queued ?? k;
    return;
  }
  // Slow motion after the last blow: the rules run at a third of the speed for a moment.
  const sdt = duel.slowmo > 0 ? dt * 0.3 : dt;
  duel.slowmo = Math.max(0, duel.slowmo - dt);
  duel.time += sdt;
  duel.shake = Math.max(0, duel.shake - dt * 2.5);
  stepFighter(duel, duel.a, duel.b, duel.over ? {} : ctlA, sdt);
  stepFighter(duel, duel.b, duel.a, duel.over ? {} : ctlB, sdt);
  strike(duel, duel.a, duel.b); strike(duel, duel.b, duel.a);
  // Bodies do not pass through each other on the ground; the stage has walls.
  const { a, b } = duel, gap = Math.abs(a.x - b.x), min = (a.w + b.w) / 2 + 2;
  if (gap < min && a.y > FLOOR - 30 && b.y > FLOOR - 30) { const push = (min - gap) / 2, s = Math.sign(a.x - b.x) || -a.face; a.x += s * push; b.x -= s * push; }
  for (const f of [a, b]) f.x = Math.max(STAGE.left, Math.min(STAGE.right, f.x));
}

const say = (duel, type, f, extra) => duel.events.push({ type, x: f.x, y: f.y - f.h * 0.6, who: f.id, ...extra });
const busy = (f) => ["attack", "hurt", "reel", "down", "ko", "dodge"].includes(f.state);
function setState(f, s) { if (f.state !== s) { f.state = s; f.t = 0; } }

function stepFighter(duel, f, foe, ctl, dt) {
  f.t += dt;
  f.chainT = Math.max(0, f.chainT - dt); f.dodgeCool = Math.max(0, f.dodgeCool - dt); f.comboT = Math.max(0, f.comboT - dt);
  if (!f.comboT) f.combo = 0;
  const m = MOVES;
  // Gravity and ground.
  if (!f.onGround || f.vy < 0) {
    f.vy += m.gravity * dt; f.y += f.vy * dt;
    if (f.y >= FLOOR && !f.onGround) {
      f.y = FLOOR; f.vy = 0; f.onGround = true;
      say(duel, "land", f, { hard: f.launched || f.state === "ko" });
      if (f.launched && f.state === "hurt") { setState(f, "down"); f.stun = 0.5; f.launched = false; f.reeling = false; }   // a launch ends on the ground
      if (f.state === "attack" && f.move.name === "air") { f.move = null; setState(f, "idle"); }
    } else if (f.y >= FLOOR) { f.y = FLOOR; f.vy = 0; }
  }
  f.x += f.vx * dt;
  if (f.state === "ko") { f.vx *= Math.pow(0.05, dt); return; }
  if (f.onGround && !busy(f)) f.face = Math.sign(foe.x - f.x) || f.face;
  const q = (k) => { const v = ctl[k] || f.queued === k; if (v && f.queued === k) f.queued = null; return v; };

  if (f.state === "hurt" || f.state === "reel") {
    f.vx *= Math.pow(0.02, dt);
    f.stun -= dt;
    if (f.stun <= 0 && f.onGround) { f.reeling = false; setState(f, f.y >= FLOOR && f.launched ? "down" : "idle"); f.stun = f.launched ? 0.45 : 0; f.launched = false; }
    return;
  }
  if (f.state === "down") { f.vx *= Math.pow(0.02, dt); f.stun -= dt; if (f.stun <= 0) { setState(f, "idle"); f.safeT = 0.3; say(duel, "getup", f); } return; }
  f.safeT = Math.max(0, (f.safeT ?? 0) - dt);
  if (f.state === "dodge") {
    f.dodgeT += dt;
    f.vx = f.dodgeDir * m.dodge.speed * (1 - f.dodgeT / m.dodge.time);
    if (f.dodgeT >= m.dodge.time) { f.vx = 0; setState(f, "idle"); }
    return;
  }
  if (f.state === "attack") {
    const mv = f.move, total = mv.startup + mv.active + mv.recover;
    f.moveT += dt;
    if (f.onGround) f.vx *= Math.pow(0.001, dt);
    if (f.moveT < mv.startup && f.onGround) f.vx = f.face * (mv.name === "heavy" ? 30 : 60);     // a step into it
    // The next cut of the chain, pressed (or held from earlier) once this one has landed or been blocked.
    const next = q("light");
    if (next) f.queuedLight = true;
    if (f.queuedLight && f.landed && mv.chain !== undefined && mv.chain < 2 && f.moveT >= mv.startup + mv.active) { f.queuedLight = false; return startAttack(duel, f, m.light[mv.chain + 1], mv.chain + 1); }
    if (f.moveT >= total) { f.move = null; f.queuedLight = false; setState(f, f.onGround ? "idle" : "jump"); }
    return;
  }

  // Free to act: dodge, attacks, block, jump, walk.
  if (q("dodge") && f.dodgeCool <= 0 && f.onGround) {
    f.dodgeDir = ctl.dir ? Math.sign(ctl.dir) : -f.face; f.dodgeT = 0; f.dodgeCool = m.dodge.time + m.dodge.cool; f.blockT = 0;
    setState(f, "dodge"); say(duel, "dodge", f); return;
  }
  if (q("heavy") && f.onGround) return startAttack(duel, f, m.heavy);
  if (q("light")) return startAttack(duel, f, f.onGround ? m.light[0] : m.air, f.onGround ? 0 : undefined);
  if (ctl.block && f.onGround) { if (f.state !== "block") { setState(f, "block"); f.blockT = 0; } f.blockT += dt; f.vx = 0; return; }
  if (f.state === "block") setState(f, "idle");
  if (q("jump") && f.onGround) { f.vy = -m.jump; f.onGround = false; f.vx = (ctl.dir || 0) * m.walk; setState(f, "jump"); say(duel, "jump", f); return; }
  if (!f.onGround) { setState(f, "jump"); return; }
  const dir = ctl.dir || 0;
  f.vx = dir * (Math.sign(dir) === f.face ? m.walk : m.back);
  setState(f, dir ? "walk" : "idle");
}
function startAttack(duel, f, mv, chain) {
  f.move = { ...mv, chain }; f.moveT = 0; f.landed = false; f.moveId++; f.chainT = 0;
  f.stats.swings++;
  setState(f, "attack"); f.t = 0;
  say(duel, "swing", f, { move: mv.name });
}

// One blow, once, while its active part lasts: dodged, parried, guard broken, blocked or landed.
function strike(duel, f, foe) {
  if (f.state !== "attack" || f.landed) return;
  const mv = f.move;
  if (f.moveT < mv.startup || f.moveT > mv.startup + mv.active) return;
  const dx = foe.x - f.x;
  if (Math.sign(dx) !== f.face && Math.abs(dx) > 4) return;
  if (Math.abs(dx) > f.w / 2 + mv.reach + foe.w / 2) return;
  if (foe.y < f.y - 46 || foe.y - foe.h > f.y) return;                        // over the blade, or under it
  if (foe.state === "ko" || foe.state === "down") return;                    // the blade passes over a fallen fighter
  if (foe.launched && !foe.onGround) return;                                 // and one launch is one hit: no juggling
  if (foe.state === "dodge" && foe.dodgeT >= MOVES.dodge.safe[0] && foe.dodgeT <= MOVES.dodge.safe[1] || foe.safeT > 0) {
    if (f.dodgedBy !== f.moveId) { f.dodgedBy = f.moveId; foe.stats.dodges++; say(duel, "evade", foe); }
    return;
  }
  f.landed = true;
  const facing = foe.face === -f.face || Math.sign(f.x - foe.x) === foe.face;
  if (foe.state === "block" && facing) {
    if (foe.blockT <= MOVES.parry) {                                           // a parry: the attacker reels
      foe.stats.parries++;
      f.move = null; f.stun = MOVES.reel; f.reeling = true; f.vx = -f.face * 70; setState(f, "reel");
      duel.hitstop = 0.09; duel.shake = Math.max(duel.shake, 0.35);
      say(duel, "parry", foe, { at: (f.x + foe.x) / 2 });
      return;
    }
    if (mv.breaks) {                                                          // a heavy blow breaks the guard
      f.stats.guardBreaks++;
      foe.stun = MOVES.guardBreak; foe.vx = f.face * 90; foe.blockT = 0; foe.reeling = true; setState(foe, "reel");
      duel.hitstop = 0.08; duel.shake = Math.max(duel.shake, 0.5);
      say(duel, "guardbreak", foe);
      return;
    }
    foe.stats.blocks++;
    foe.vx = f.face * mv.push * 0.6; foe.blockT = MOVES.parry + 0.01;           // held on: no parry from a held block
    duel.hitstop = 0.04;
    say(duel, "block", foe, { at: (f.x + foe.x) / 2 });
    return;
  }
  // A clean hit.
  const counter = foe.reeling;
  const damage = Math.round(mv.damage * (counter ? MOVES.counter : 1));
  foe.hp = Math.max(0, foe.hp - damage);
  f.stats.hits++; f.stats.damage += damage; if (counter) f.stats.counters++;
  f.combo = (foe.state === "hurt" || foe.state === "reel") && f.comboT > 0 ? f.combo + 1 : 1; f.comboT = 0.9;   // a combo: hits on a foe who has not recovered
  f.stats.bestCombo = Math.max(f.stats.bestCombo, f.combo);
  foe.move = null; foe.blockT = 0; foe.queued = null; foe.reeling = false;
  foe.stun = mv.stun; foe.vx = f.face * mv.push;
  if (mv.launch) { foe.vy = -260; foe.onGround = false; foe.launched = true; }
  setState(foe, "hurt");
  duel.hitstop = mv.launch ? 0.1 : 0.05; duel.shake = Math.max(duel.shake, mv.launch ? 0.6 : 0.25);
  say(duel, "hit", foe, { damage, combo: f.combo, counter, move: mv.name, from: f.id });
  if (foe.hp <= 0) {
    foe.alive = false; setState(foe, "ko"); foe.vy = -300; foe.onGround = false; foe.vx = f.face * 160;
    duel.over = f.id; duel.slowmo = 1.4; duel.shake = 1; duel.hitstop = 0.14;
    say(duel, "ko", foe, { by: f.id });
  }
}

// ---- the duel AI: it reads what the other fighter does (its state, its move and how far into it) after a reaction
// delay, and answers with a block, a parry, a dodge or a counter. It presses the same controls a player does. ----
// level: { react (seconds to see a swing), block, parry, dodge (chances to answer a swing), aggression (attacks per
// second when in reach), combo (chance to press on into the next cut), spacing (the distance it likes) }
export function think(duel, me, foe, lv, mem) {
  const ctl = { dir: 0, jump: false, light: false, heavy: false, block: false, dodge: false };
  const r = duel.rnd, dx = foe.x - me.x, far = Math.abs(dx), toward = Math.sign(dx) || me.face;
  mem.wait = Math.max(0, (mem.wait ?? 0.8) - 1 / 60);
  if (duel.over || mem.wait > 0 || me.state === "ko") return ctl;
  const reach = me.w / 2 + 32 + foe.w / 2;
  // A swing coming: decide once per swing, after the reaction time, what to do about it.
  if (foe.state === "attack" && foe.move) {
    const id = `${foe.moveId}`;
    if (mem.seen !== id) { mem.seen = id; mem.answer = null; mem.at = foe.moveT + lv.react * (0.8 + r() * 0.4); }
    const hitsAt = foe.move.startup, inReach = far < foe.w / 2 + foe.move.reach + me.w / 2 + 20;
    if (!mem.answer && foe.moveT >= mem.at && inReach && !["hurt", "reel", "down", "attack"].includes(me.state)) {
      const roll = r();
      mem.answer = foe.move.breaks ? (roll < lv.dodge * 1.4 ? "dodge" : roll < lv.dodge * 1.4 + 0.15 ? "block" : "none")
        : roll < lv.parry ? "parry" : roll < lv.parry + lv.block ? "block" : roll < lv.parry + lv.block + lv.dodge ? "dodge" : "none";
      mem.stats = mem.stats ?? { answers: {} }; mem.stats.answers[mem.answer] = (mem.stats.answers[mem.answer] ?? 0) + 1;
    }
    if (mem.answer === "dodge" && me.state !== "dodge" && me.dodgeCool <= 0) { ctl.dodge = true; ctl.dir = -toward; return ctl; }
    if (mem.answer === "block") { ctl.block = true; return ctl; }
    // A parry is a block raised in the last moment before the blow.
    if (mem.answer === "parry") { if (foe.moveT >= hitsAt - MOVES.parry * 0.6) ctl.block = true; return ctl; }
  } else mem.answer = null;
  if (me.state === "block" && foe.state !== "attack") ctl.block = false;
  // The other fighter reels or lies open: counter at once.
  if ((foe.state === "reel" || foe.state === "down" && foe.stun < 0.25) && far < reach + 16) {
    if (far > reach - 4) ctl.dir = toward;
    if (me.state !== "attack") ctl.light = true;
    else if (r() < lv.combo) ctl.light = true;
    mem.countering = true;
    return ctl;
  }
  // Pressing on with a chain that is landing.
  if (me.state === "attack" && me.landed && me.move?.chain !== undefined && r() < lv.combo) ctl.light = true;
  // Spacing: hold off at its liking, step in to attack at its own pace (more heavies against a fighter who blocks a
  // lot), back off now and then, jump in rarely.
  mem.cool = Math.max(0, (mem.cool ?? 0.3) - 1 / 60);
  if (!mem.go && mem.cool <= 0 && far < lv.spacing + 40 && r() < lv.aggression / 60) mem.go = true;
  if (mem.go && !["attack", "dodge", "hurt", "reel", "down"].includes(me.state)) {
    if (far > reach - 2) ctl.dir = toward;
    else {
      const heavyChance = foe.state === "block" ? 0.6 : 0.18;
      if (r() < heavyChance) ctl.heavy = true; else ctl.light = true;
      mem.go = false; mem.cool = 0.25 + r() * 0.6;
    }
    return ctl;
  }
  // In reach and free: a guard stance, raised (or not) for a moment at a time, more often for a careful rival.
  if (far < reach + 12 && ["idle", "walk", "block"].includes(me.state)) {
    mem.guardT = (mem.guardT ?? 0) - 1 / 60;
    if (mem.guardT <= 0) { mem.guard = r() < lv.block * 1.5; mem.guardT = 0.25 + r() * 0.35; }
    if (mem.guard) { ctl.block = true; return ctl; }
  }
  const want = lv.spacing;
  if (far > want + 10) ctl.dir = toward; else if (far < want - 14) ctl.dir = -toward;
  if (far > 120 && r() < 0.004 * lv.aggression) ctl.jump = true;
  // Jumping blows from above: get out from under them.
  if (!foe.onGround && far < 50 && foe.vy > 0 && me.dodgeCool <= 0 && r() < lv.dodge * 0.05) { ctl.dodge = true; ctl.dir = -toward; }
  return ctl;
}
