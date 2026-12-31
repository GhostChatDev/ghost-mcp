// Measures the real frame times in the player's browser, chooses the quality, and checks colours and motion. No library.   node scripts/frames.mjs  tests it.
//   const meter = frames(); in the loop: meter.tick(time); console.log(meter.report()); const q = quality({ set: (level) => { ... } }); in the loop: q.tick(time)

/** report(): fps by the middle frame, slow = the time 1 frame in 100 is over, hitches = frames over 50 ms. An average hides the jerks one feels. */
export function frames(keep = 600) {
  const ms = []; let last; return { tick(t) { if (last !== undefined && t > last) { ms.push(t - last); if (ms.length > keep) ms.shift(); } last = t; }, reset() { ms.length = 0; last = undefined; },
    report() { if (ms.length < 30) return null; const s = [...ms].sort((a, b) => a - b), at = (q) => s[Math.min(s.length - 1, Math.floor(q * s.length))]; return { fps: Math.round(1000 / at(0.5)), slow: +at(0.99).toFixed(1), hitches: ms.filter((m) => m > 50).length, frames: ms.length }; } };
}
/** 2 high, 1 middle, 0 low. Goes down after three slow seconds, up only once after thirty good ones, so it does not flicker between two looks. set(level) turns shadows, pixel ratio and particles. */
export function quality({ start = 2, slowMs = 22, set = () => {} } = {}) {
  let level = start, n = 0, sum = 0, slow = 0, good = 0, last, lifted = false; set(level);
  return { get level() { return level; }, tick(t) { if (last !== undefined) { const d = t - last; if (d < 250) { sum += d; n++; } if (sum >= 1000) { const mean = sum / n; sum = n = 0; if (mean > slowMs) { slow++; good = 0; } else { good++; slow = 0; } if (slow >= 3 && level > 0) { set(--level); slow = 0; } if (good >= 30 && level < start && !lifted) { lifted = true; good = 0; set(++level); } } } last = t; } };
}
/** 1..21. Words need 4.5, large words and signs 3. contrast("#777", "#fff") */
export function contrast(a, b) {
  const light = (c) => { const h = c.replace("#", ""), f = h.length === 3 ? [...h].map((x) => x + x).join("") : h; const [r, g, l] = [0, 2, 4].map((i) => { const v = parseInt(f.slice(i, i + 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * l; };
  const [x, y] = [light(a), light(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05);
}
/** How two colours look to somebody who sees no red (or no green): are two teams still told apart? Give them a different shape too. */
export function apart(a, b, kind = "red") {
  const M = kind === "red" ? [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]] : [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]]; // Machado 2009, full strength
  const lin = (c) => [1, 3, 5].map((i) => (parseInt(c.slice(i, i + 2), 16) / 255) ** 2.2), see = (c) => { const v = lin(c); return M.map((r) => Math.max(0, Math.min(1, r[0] * v[0] + r[1] * v[1] + r[2] * v[2])) ** (1 / 2.2) * 255); }; const p = see(a), q = see(b); return Math.round(Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2])); // under about 60 they are taken for one another
}
/** The player's own wishes: the system's setting first, then what he chose in the game. */
export const calm = (chosen) => chosen ?? (globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches || false);

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("frames.mjs")) {
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } }, m = frames(); let t = 0; is(m.report() === null, "says nothing too early"); for (let i = 0; i < 300; i++) m.tick((t += i % 60 === 59 ? 80 : 16.67)); const r = m.report(); is(r.fps === 60 && r.hitches === 5 && r.slow === 80, `five jerks a minute are seen though the average is fine: ${JSON.stringify(r)}`);
  const run = (q, ms, s) => { for (let i = 0; i < (s * 1000) / ms; i++) q.tick((t += ms)); }; const said = [], q = quality({ set: (l) => said.push(l) }); run(q, 16.7, 20); is(q.level === 2, "a fast phone keeps the best look"); run(q, 33, 4); is(q.level === 1, "a slow one goes down after three seconds"); run(q, 16.7, 40); run(q, 33, 4); run(q, 16.7, 90); is(said.join() === "2,1,2,1", `up only once: ${said}`); t += 60000; q.tick(t); is(q.level === 1, "a pause is not a slow frame");
  is(Math.abs(contrast("#000", "#fff") - 21) < 0.01 && Math.abs(contrast("#777777", "#ffffff") - 4.48) < 0.01, "contrast as in the standard"); is(apart("#d03030", "#7a7a20") < 60 && apart("#3060d0", "#e0a020") > 120, `red and olive are one colour to many: ${apart("#d03030", "#7a7a20")}, blue and orange are not: ${apart("#3060d0", "#e0a020")}`);
  console.log("PASS: jerks are seen, quality goes down once and calmly, contrast and colour blindness are measured");
}
