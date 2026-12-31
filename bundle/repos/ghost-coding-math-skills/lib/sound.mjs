// The sound engine of these skills: plain Node or browser, no packages, no recordings. Everything is numbers between -1 and 1.
// The same seed always gives the same sound.
export const RATE = 44100;
export const hz = (midi) => 440 * 2 ** ((midi - 69) / 12); // 69 = the A of a tuning fork, 60 = middle C
export function random(seed = 1) { // mulberry32
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
export const samples = (seconds) => Math.max(1, Math.round(seconds * RATE));

// ---- Making a wave ----
const edge = (p, dt) => (p < dt ? ((p /= dt), p + p - p * p - 1) : p > 1 - dt ? ((p = (p - 1) / dt), p * p + p + p + 1) : 0); // rounds a hard edge, or high notes whistle
export const SHAPES = {
  sine: (p) => Math.sin(2 * Math.PI * p),
  triangle: (p) => 1 - 4 * Math.abs(Math.round(p - 0.25) - (p - 0.25)),
  saw: (p, dt) => 2 * p - 1 - edge(p, dt),
  square: (p, dt, duty = 0.5) => (p < duty ? 1 : -1) + edge(p, dt) - edge((p + 1 - duty) % 1, dt),
};
// freq: a number, or (seconds) => a number for slides and vibrato.
export function tone(seconds, freq, { shape = "sine", duty = 0.5, phase = 0 } = {}) {
  const n = samples(seconds), out = new Float64Array(n), f = typeof freq === "function" ? freq : () => freq, wave = SHAPES[shape];
  let p = phase % 1;
  for (let i = 0; i < n; i++) { const dt = Math.min(0.49, f(i / RATE) / RATE); out[i] = wave(p, dt, duty); p = (p + dt) % 1; }
  return out;
}
export function noise(seconds, r) { const out = new Float64Array(samples(seconds)); for (let i = 0; i < out.length; i++) out[i] = r() * 2 - 1; return out; }
// A string: a short burst of noise that runs round in a loop and gets softer.
export function pluck(seconds, freq, r, { damp = 0.996, bright = 0.5 } = {}) {
  const n = samples(seconds), out = new Float64Array(n), len = Math.max(2, Math.floor(RATE / freq - 0.5)), loop = new Float64Array(len);
  for (let i = 0; i < len; i++) loop[i] = r() * 2 - 1;
  const frac = Math.min(0.99, Math.max(0.01, RATE / freq - 0.5 - len)), c = (1 - frac) / (1 + frac); // a tiny delay tunes it exactly
  let at = 0, last = 0, x1 = 0, y1 = 0;
  for (let i = 0; i < n; i++) { const x = loop[at], y = c * x + x1 - c * y1; x1 = x; y1 = y; out[i] = y; loop[at] = damp * (bright * y + (1 - bright) * last); last = y; at = (at + 1) % len; }
  return out;
}

// ---- Shaping it ----
export const mapped = (x, f) => Float64Array.from(x, (v, i) => f(v, i / RATE, i));
export const fall = (x, speed) => mapped(x, (v, t) => v * Math.exp(-speed * t)); // speed 3 = long, 30 = a click
export function shaped(x, { attack = 0.005, decay = 0.1, hold = 0.7, release = 0.1 } = {}) {
  const end = x.length / RATE;
  return mapped(x, (v, t) => v * Math.min(1, t / Math.max(attack, 1e-4)) * (t < attack ? 1 : hold + (1 - hold) * Math.exp(-(t - attack) / Math.max(decay, 1e-4))) * Math.min(1, Math.max(0, (end - t) / Math.max(release, 1e-4))));
}
// kind: low, high or band. freq may be a function of time. q: 0.7 smooth, 5 whistles.
export function filter(x, kind, freq, q = 0.7) {
  const out = new Float64Array(x.length), f = typeof freq === "function" ? freq : null; let a1, a2, b0, b1, b2, x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  const set = (hzNow) => {
    const w = (2 * Math.PI * Math.min(RATE * 0.45, Math.max(15, hzNow))) / RATE, al = Math.sin(w) / (2 * q), c = Math.cos(w), a0 = 1 + al;
    [b0, b1, b2] = kind === "low" ? [(1 - c) / 2, 1 - c, (1 - c) / 2] : kind === "high" ? [(1 + c) / 2, -1 - c, (1 + c) / 2] : [al, 0, -al];
    b0 /= a0; b1 /= a0; b2 /= a0; a1 = (-2 * c) / a0; a2 = (1 - al) / a0;
  };
  set(f ? f(0) : freq);
  for (let i = 0; i < x.length; i++) { if (f && i % 32 === 0) set(f(i / RATE)); const y = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = y; out[i] = y; }
  return out;
}
export const drive = (x, amount) => mapped(x, (v) => Math.tanh(v * amount) / Math.tanh(amount)); // warm at 2, broken at 10
export function mix(...parts) { // [wave, volume, start in seconds]
  const n = Math.max(...parts.map(([x, , at = 0]) => x.length + Math.round(at * RATE))), out = new Float64Array(n);
  for (const [x, vol = 1, at = 0] of parts) { const s = Math.round(at * RATE); for (let i = 0; i < x.length; i++) out[s + i] += x[i] * vol; }
  return out;
}

// ---- Two sides, room, end ----
export const stage = (seconds) => ({ L: new Float64Array(samples(seconds)), R: new Float64Array(samples(seconds)) });
export function put(st, x, at = 0, vol = 1, pan = 0) { // pan: -1 left, 1 right
  const s = Math.round(at * RATE), l = vol * Math.cos(((pan + 1) * Math.PI) / 4) * Math.SQRT2, r = vol * Math.sin(((pan + 1) * Math.PI) / 4) * Math.SQRT2;
  for (let i = Math.max(0, -s); i < x.length && s + i < st.L.length; i++) { st.L[s + i] += x[i] * l; st.R[s + i] += x[i] * r; }
}
export function echo(st, time, { back = 0.4, vol = 0.3 } = {}) { // jumps from side to side
  const d = samples(time), l = Float64Array.from(st.L), r = Float64Array.from(st.R);
  for (let i = d; i < l.length; i++) { l[i] += r[i - d] * back; r[i] += l[i - d] * back; }
  for (let i = d; i < l.length; i++) { st.L[i] += r[i - d] * vol; st.R[i] += l[i - d] * vol; }
  return st;
}
export function room(st, { size = 0.5, vol = 0.25 } = {}) { // size 0.1 a box, 0.5 a hall, 1 a cathedral
  const wet = (x, shift) => {
    const out = new Float64Array(x.length);
    for (const ms of [29.7, 37.1, 41.1, 43.7]) { const d = Math.round(((ms * (0.5 + size) + shift) / 1000) * RATE), g = 0.7 + 0.25 * size, buf = new Float64Array(d); let low = 0; for (let i = 0, k = 0; i < x.length; i++, k = (k + 1) % d) { const y = buf[k]; low = y * 0.6 + low * 0.4; buf[k] = x[i] + low * g; out[i] += y / 4; } }
    for (const ms of [5, 1.7]) { const d = Math.round((ms / 1000) * RATE), buf = new Float64Array(d); for (let i = 0, k = 0; i < x.length; i++, k = (k + 1) % d) { const y = buf[k] - 0.7 * out[i]; buf[k] = out[i] + 0.7 * y; out[i] = y; } }
    return out;
  };
  const l = wet(st.L, 0), r = wet(st.R, 0.6);
  for (let i = 0; i < l.length; i++) { st.L[i] += l[i] * vol; st.R[i] += r[i] * vol; }
  return st;
}
// The end of every sound: soft at both ends (no click), the loudest point at `peak`.
export function finish(st, { peak = 0.85, fade = 0.005, out = 0.02, warm = 1.2 } = {}) {
  const n = st.L.length, a = samples(fade), z = Math.min(n, samples(out)); let m = 1e-9;
  for (const k of ["L", "R"]) st[k] = filter(st[k], "high", 20); // a wave that leans to one side of zero clicks and wastes room
  for (const c of [st.L, st.R]) for (const v of c) m = Math.max(m, Math.abs(v));
  for (const c of [st.L, st.R]) for (let i = 0; i < n; i++) c[i] = (Math.tanh((c[i] / m) * warm) / Math.tanh(warm)) * peak * Math.min(1, i / a, (n - 1 - i) / z);
  return st;
}
export const mono = (x, o) => { const st = { L: Float64Array.from(x), R: Float64Array.from(x) }; return finish(st, o); };
// A loop without a seam: what rings on after `seconds` is added to the start.
export function looped(st, seconds) {
  const n = samples(seconds), cut = (x) => { const o = x.slice(0, n); for (let i = n; i < x.length; i++) o[i % n] += x[i]; return o; };
  return { L: cut(st.L), R: cut(st.R) };
}
export function loudest(st, peak = 0.85) { // for loops: louder or softer, the ends stay as they fit together
  let m = 1e-9; for (const c of [st.L, st.R]) for (const v of c) m = Math.max(m, Math.abs(v)); for (const c of [st.L, st.R]) for (let i = 0; i < c.length; i++) c[i] *= peak / m; return st; }

export function wav(st) { // 16 bit, two sides: every game engine and browser plays it
  const n = st.L.length, b = new Uint8Array(44 + n * 4), v = new DataView(b.buffer), s = (at, t) => [...t].forEach((c, i) => (b[at + i] = c.charCodeAt(0)));
  s(0, "RIFF"); v.setUint32(4, 36 + n * 4, true); s(8, "WAVEfmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 2, true); v.setUint32(24, RATE, true); v.setUint32(28, RATE * 4, true); v.setUint16(32, 4, true); v.setUint16(34, 16, true); s(36, "data"); v.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { v.setInt16(44 + i * 4, Math.max(-1, Math.min(1, st.L[i])) * 32767, true); v.setInt16(46 + i * 4, Math.max(-1, Math.min(1, st.R[i])) * 32767, true); }
  return b;
}
// What an ear would complain about, as numbers.
export function facts(st) {
  const n = st.L.length; let peak = 0, sum = 0, dc = 0, bad = 0, clip = 0, side = 0;
  for (let i = 0; i < n; i++) { const l = st.L[i], r = st.R[i]; if (!Number.isFinite(l + r)) bad++; const a = Math.max(Math.abs(l), Math.abs(r)); peak = Math.max(peak, a); if (a > 0.999) clip++; sum += (l * l + r * r) / 2; dc += l + r; side += Math.abs(l - r); }
  return { seconds: +(n / RATE).toFixed(3), peak: +peak.toFixed(3), loud: +Math.sqrt(sum / n).toFixed(4), dc: +(dc / n / 2).toFixed(4), side: +(side / n).toFixed(4), bad, clip, ends: +Math.max(Math.abs(st.L[0]), Math.abs(st.L[n - 1])).toFixed(4) };
}
