// Foes that decide: a state machine for simple ones, a small behaviour tree for the rest. No library.  node scripts/brain.mjs  tests it.
// Both only read and write one plain object (the blackboard), so they are tested without a picture.

/** states: { name: { enter?(b), step(b, dt) -> name of the next state or nothing } }. any(b): a state that wins from everywhere (dead, stunned). */
export function machine(states, first, any = () => undefined) {
  const m = { state: null, time: 0, go(to, b) { if (!states[to]) throw new Error(`no state "${to}"`); m.state = to; m.time = 0; b.time = 0; states[to].enter?.(b); },
    step(b, dt) { if (!m.state) m.go(first, b); const must = any(b); if (must && must !== m.state) return m.go(must, b); m.time += dt; b.time = m.time; const to = states[m.state].step(b, dt); if (to && to !== m.state) m.go(to, b); } };
  return m;
}

// A node is (b, dt) => "yes" | "no" | "busy".
export const when = (test) => (b) => (test(b) ? "yes" : "no");
export const act = (f) => (b, dt) => f(b, dt) ?? "yes";
/** One after the other until one says no; all yes = yes. Checked from the front each time: an early "no" breaks off what was busy. */
export const all = (...kids) => (b, dt) => { for (const k of kids) { const r = k(b, dt); if (r !== "yes") return r; } return "yes"; };
/** The first that does not say no. */
export const first = (...kids) => (b, dt) => { for (const k of kids) { const r = k(b, dt); if (r !== "no") return r; } return "no"; };
export const not = (k) => (b, dt) => ({ yes: "no", no: "yes" })[k(b, dt)] ?? "busy";
/** At most once every so many seconds, for each foe by itself (the clock is on the blackboard). */
export const every = (seconds, k, name = `every${++count}`) => (b, dt) => { if (!Number.isFinite(b.now)) throw new Error("every() needs the time on the blackboard: b.now += dt before each call"); b.clocks ??= {}; if ((b.clocks[name] ?? 0) > b.now) return "no"; const r = k(b, dt); if (r === "yes") b.clocks[name] = b.now + seconds; return r; };
let count = 0;

/** Sight: near enough, inside the cone, nothing between. blocked(x1, y1, x2, y2) asks the game's walls: costly, so it comes last. */
export function sees(foe, hero, { far = 260, cone = 1.9, blocked = () => false } = {}) {
  const dx = hero.x - foe.x, dy = hero.y - foe.y, d = Math.hypot(dx, dy); if (d > far) return false;
  let a = Math.abs(Math.atan2(dy, dx) - foe.look); a = Math.min(a, 2 * Math.PI - a);
  return a <= cone / 2 && !blocked(foe.x, foe.y, hero.x, hero.y);
}

/** Example: a guard who walks his way, notices, warns for half a second, strikes, and gives up fairly. Copy it and change the numbers. */
export const guard = () => machine({
  walk: { step(b, dt) { const to = b.way[b.leg ??= 0]; toward(b.foe, to, 50, dt); if (Math.hypot(to.x - b.foe.x, to.y - b.foe.y) < 4) b.leg = (b.leg + 1) % b.way.length; return b.sees ? "chase" : undefined; } },
  chase: { enter(b) { b.last = { ...b.hero }; b.lost = 0; }, step(b, dt) { if (b.sees) { b.last = { ...b.hero }; b.lost = 0; } else b.lost = (b.lost || 0) + dt; toward(b.foe, b.last, 90, dt); if (b.lost > 2) return "walk"; if (b.sees && dist(b) < 40) return "warn"; } }, // gives up two seconds after he lost sight
  warn: { step: (b) => (b.time >= 0.5 ? "strike" : undefined) }, // the player has half a second to get away
  strike: { enter(b) { b.hit = dist(b) < 48; }, step: (b) => (b.time >= 0.7 ? "chase" : undefined) },
  dead: { step() {} },
}, "walk", (b) => (b.health <= 0 ? "dead" : undefined));
const dist = (b) => Math.hypot(b.hero.x - b.foe.x, b.hero.y - b.foe.y);
function toward(o, to, speed, dt) { const dx = to.x - o.x, dy = to.y - o.y, d = Math.hypot(dx, dy); if (d < 1e-6) return; const go = Math.min(d, speed * dt); o.x += (dx / d) * go; o.y += (dy / d) * go; o.look = Math.atan2(dy, dx); }

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("brain.mjs")) {
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } };
  const b = { foe: { x: 0, y: 0, look: 0 }, hero: { x: 900, y: 0 }, way: [{ x: 100, y: 0 }, { x: 0, y: 0 }], health: 3 }, m = guard(), log = [];
  const run = (s, each = () => {}) => { for (let i = 0; i < s * 60; i++) { each(); b.sees = sees(b.foe, b.hero); m.step(b, 1 / 60); if (log.at(-1) !== m.state) log.push(m.state); } };
  run(3); is(m.state === "walk" && b.leg === 1, "walks his way"); b.foe.look = 0; b.hero = { x: b.foe.x + 200, y: 0 }; b.foe.look = 0; b.leg = 0; b.way[0].x = 5000;
  run(1.6, () => {}); is(log.join() === "walk,chase" , `sees and runs: ${log}`); run(1.2); is(log.slice(0, 4).join() === "walk,chase,warn,strike" && b.hit, `warns before he strikes: ${log}`);
  b.hit = false; run(4, () => { if (m.state === "warn") b.hero.x = b.foe.x + 120; }); is(!b.hit, "who steps back in time is not hit");
  b.hero = { x: -5000, y: 0 }; run(4); is(m.state === "walk", "gives up"); b.health = 0; run(0.1); is(m.state === "dead", "dies from every state"); b.hero = { ...b.foe }; run(1); is(m.state === "dead", "and stays dead");
  const g = guard(), one = { foe: { x: 0, y: 0, look: 0 }, hero: { x: 90, y: 0 }, way: [{ x: 50, y: 0 }], health: 1, sees: true }; g.step(one, 0.02); one.sees = false; g.step(one, 0.02); is(g.state === "chase" && one.foe.x > 0, "seen for one step only: he goes and looks");
  is(!sees({ x: 0, y: 0, look: 0 }, { x: -50, y: 0 }) && !sees({ x: 0, y: 0, look: 0 }, { x: 50, y: 0 }, { blocked: () => true }) && sees({ x: 0, y: 0, look: 3.1 }, { x: -50, y: 4 }), "back, wall, and the seam at 180 degrees");
  const said = [], tree = first(all(when((x) => x.health < 2), act((x) => void said.push("flee"))), all(when((x) => x.near), every(1, act(() => void said.push("bite")))), act((x) => (said.push("roam"), "busy")));
  const c = { health: 3, near: false, now: 0 }; is(tree(c, 0) === "busy", "roams"); c.near = true; tree(c, 0); tree(c, 0); c.now = 1.1; tree(c, 0); c.health = 1; tree(c, 0); is(said.join() === "roam,bite,roam,bite,flee", `the tree: ${said}`);
  console.log("PASS: walks, notices, warns, strikes, misses who steps back, gives up, dies; the tree picks by order and by the clock");
}
