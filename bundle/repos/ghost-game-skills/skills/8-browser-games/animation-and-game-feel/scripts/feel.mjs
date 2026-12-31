// Movement and feedback that feel the same on a 30, 60 and 144 Hz screen. No library.  node scripts/feel.mjs  tests it.
// Rules run in fixed steps, drawing goes in between; shake, squash and hit stop never lock the keys.

/** const loop = fixedLoop(step, draw); requestAnimationFrame(function f(t) { loop(t); requestAnimationFrame(f); }) */
export function fixedLoop(step, draw, { hz = 60, most = 5 } = {}) {
  const dt = 1 / hz; let last, rest = 0, held = false;
  const loop = (ms) => {
    if (last === undefined) last = ms;
    rest = Math.min(rest + (ms - last) / 1000, most * dt); last = ms; // back from another tab: no hundred steps at once
    while (rest >= dt - 1e-9) { if (loop.stop > 0) { loop.stop--; held = true; } else { step(dt); held = false; } rest -= dt; }
    draw(held || loop.stop > 0 ? 1 : rest / dt); // 0..1: how far between the last step and the next one
  };
  loop.stop = 0;
  loop.hitStop = (steps = 4) => { loop.stop = Math.max(loop.stop, steps); }; // the world holds still for a blow
  return loop;
}

/** Toward a goal, the same on every screen. half: seconds until half of the way is done. */
export const ease = (from, to, half, dt) => to + (from - to) * 2 ** (-dt / half);

/** Shake from "trauma" 0..1: small hits stay small, it dies away by itself. calm = the player turned motion down. */
export function shaker({ far = 10, turn = 0.04, fade = 1.6, calm = false } = {}) {
  let trauma = 0, t = 0;
  return {
    hit(much) { trauma = Math.min(1, trauma + much); },
    step(dt) { t += dt; trauma = Math.max(0, trauma - fade * dt); const s = calm ? 0 : trauma * trauma; return { x: far * s * Math.sin(t * 71), y: far * s * Math.sin(t * 83 + 2), angle: turn * s * Math.sin(t * 59 + 4) }; },
  };
}

/** Squash that springs back: pop(-0.3) on landing, pop(0.25) on a jump. Draw with scale(s.x, s.y), the feet as the middle point. */
export function squash({ stiff = 320, damp = 18 } = {}) {
  let v = 0, a = 0;
  return { pop(much) { a = much; v = 0; }, step(dt) { v += (-stiff * a - damp * v) * dt; a += v * dt; return { x: 1 - a, y: 1 + a }; } };
}

/** A press just before it is allowed still counts. jump.press(); each step: if (jump.take(onGround, dt)) ... */
export function buffered({ early = 0.13, late = 0.1 } = {}) {
  let pressed = Infinity, since = Infinity;
  return {
    press() { pressed = 0; },
    take(allowed, dt) { since = allowed ? 0 : since + dt; const ok = pressed <= early && since <= late; pressed = ok ? Infinity : pressed + dt; if (ok) since = Infinity; return ok; },
  };
}

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("feel.mjs")) {
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } };
  const far = (hz) => { let x = 0, n = 0; const loop = fixedLoop((dt) => { x += 100 * dt; n++; }, () => {}); for (let i = 0; i <= hz; i++) loop((i * 1000) / hz); return x; };
  for (const hz of [30, 60, 144]) is(Math.abs(far(hz) - 100) < 2, `one second at ${hz} Hz goes ${far(hz)}`);
  let n = 0; const loop = fixedLoop(() => n++, () => {}); loop(0); loop(60000); is(n === 5, "a minute in another tab is not made up for");
  loop.hitStop(4); n = 0; for (let i = 1; i <= 10; i++) loop(60000 + (i * 1000) / 60); is(n === 6, `four steps of hit stop, then on: ${n}`);
  const parts = [], hold = fixedLoop(() => {}, (p) => parts.push(p)); for (let i = 0; i < 9; i++) { if (i === 2) hold.hitStop(3); hold((i * 1000) / 60 + 0.001); } is(parts.slice(2, 5).every((p) => p === 1), `the picture stands still in a hit stop, it does not jump back: ${parts.map((p) => p.toFixed(1))}`);
  const halves = [30, 144].map((hz) => { let v = 0; for (let i = 0; i < hz; i++) v = ease(v, 1, 0.2, 1 / hz); return v; }); is(Math.abs(halves[0] - halves[1]) < 1e-9, "easing is the same at 30 and 144 Hz");
  const s = shaker(); s.hit(0.5); let most = 0; for (let i = 0; i < 60; i++) most = Math.max(most, Math.abs(s.step(1 / 60).x)); is(most > 0.5 && s.step(1 / 60).x === 0, "shakes and stops");
  const calm = shaker({ calm: true }); calm.hit(1); is(calm.step(1 / 60).x === 0, "no shake for who turned it off");
  const q = squash(); q.pop(-0.3); is(q.step(1 / 60).x > 1.2, "lands wide"); let e; for (let i = 0; i < 90; i++) e = q.step(1 / 60); is(Math.abs(e.x - 1) < 0.01, "and springs back");
  const j = buffered(); j.press(); is(!j.take(false, 0.05) && j.take(true, 0.05) && !j.take(true, 0.05), "an early press counts once"); j.take(true, 0.05); j.take(false, 0.05); j.press(); is(j.take(false, 0.02), "a late press at the ledge counts");
  console.log("PASS: same speed at 30, 60 and 144 Hz, hit stop, shake, squash and forgiving presses");
}
