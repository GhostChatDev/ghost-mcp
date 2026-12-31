// Places that play for hours: each one a loop without a seam, with small things that happen at random moments.
import { drive, fall, filter, looped, loudest, mapped, mix, noise, put, random, room, shaped, stage, tone } from "../../../../lib/sound.mjs";
import { command } from "../../../../lib/cli.mjs";
const LEN = 12, TAIL = 3;
// A slow wave that comes back to where it began after LEN seconds: only whole turns fit in the loop.
const slow = (r, turns = [1, 2, 3, 5]) => { const p = turns.map(() => r() * 6.283); return (t) => turns.reduce((n, k, i) => n + Math.sin((2 * Math.PI * k * t) / LEN + p[i]) / (i + 1), 0) / 2; };
// Noise that goes round: its last second is faded over its first.
function around(r, shape) { const x = shape(noise(LEN + 1, r)), n = LEN * 44100, out = x.slice(0, n); for (let i = 0; i < 44100; i++) { const a = i / 44100; out[i] = x[i] * Math.sqrt(a) + x[n + i] * Math.sqrt(1 - a); } return out; }
function place(seed, build, { size = 0.4, vol = 0.2, peak = 0.6 } = {}) { const st = stage(LEN + TAIL), r = random(seed); build(st, r); if (vol) room(st, { size, vol }); return loudest(looped(st, LEN), peak); }
const often = (r, perSecond, f) => { for (let t = 0; t < LEN; t += -Math.log(1 - r()) / perSecond) f(t); };

export const PLACES = {
  rain: (s) => place(s, (st, r) => { for (const pan of [-0.9, 0.9]) put(st, around(r, (x) => filter(filter(x, "high", 1100), "low", 8500)), 0, 0.5, pan); often(r, 26, (t) => put(st, fall(filter(noise(0.03, r), "band", 1800 + r() * 4500, 3), 130), t, 0.5 + r(), r() * 2 - 1)); }, { vol: 0.1 }),
  storm: (s) => place(s, (st, r) => { const g = slow(r); for (const pan of [-0.9, 0.9]) put(st, mapped(around(r, (x) => filter(x, "band", 1500, 0.4)), (v, t) => v * (0.7 + 0.4 * g(t))), 0, 0.7, pan);
    for (const [t, far] of [[1.5 + r() * 2, 0.5], [7 + r() * 2, 1]]) put(st, mapped(filter(noise(4.5, r), "low", (u) => 90 + 700 * Math.exp(-u * 3)), (v, u) => v * Math.min(1, u * 12) * Math.exp(-u * 0.9) * (0.6 + 0.4 * Math.sin(u * 9 + Math.sin(u * 23)))), t, 3.2 * far, r() - 0.5); }, { size: 1, vol: 0.3, peak: 0.8 }),
  wind: (s) => place(s, (st, r) => { for (const pan of [-0.8, 0.8]) { const g = slow(r), w = slow(r, [2, 3, 7]); put(st, mapped(around(r, (x) => filter(x, "band", (t) => 380 + 210 * w(t % LEN), 3.5)), (v, t) => v * (0.55 + 0.5 * g(t))), 0, 1, pan); } }, { vol: 0.15 }),
  sea: (s) => place(s, (st, r) => { for (let k = 0; k < 3; k++) { const at = k * 4 + r() * 0.8, pan = r() * 1.2 - 0.6; put(st, mapped(filter(noise(5.5, r), "low", (t) => 300 + 3800 * Math.exp(-(((t - 2.1) / 0.9) ** 2))), (v, t) => v * Math.exp(-(((t - 2.2) / 1.1) ** 2))), at, 1, pan); } put(st, around(r, (x) => filter(x, "low", 260)), 0, 0.5); }, { vol: 0.12 }),
  fire: (s) => place(s, (st, r) => { put(st, around(r, (x) => filter(x, "low", 420)), 0, 1.1); often(r, 11, (t) => put(st, fall(filter(noise(0.03, r), "band", 900 + r() * 3800, 1.2), 160 + r() * 120), t, r() ** 3 * 5, r() * 1.2 - 0.6)); }, { size: 0.15 }),
  cave: (s) => place(s, (st, r) => { put(st, around(r, (x) => filter(x, "low", 130)), 0, 0.5); often(r, 0.9, (t) => { const f = 700 + r() * 400; put(st, fall(tone(0.14, (u) => f + 620 * Math.exp(-u * 60)), 32), t, 0.25 + r() * 0.4, r() * 2 - 1); }); }, { size: 1, vol: 1.1 }),
  "forest-day": (s) => place(s, (st, r) => { put(st, around(r, (x) => filter(x, "band", 900, 0.4)), 0, 0.09); const birds = Array.from({ length: 4 }, () => ({ f: 2300 + r() * 2300, up: r() * 1600 - 500, n: 2 + Math.floor(r() * 4), pan: r() * 1.8 - 0.9 }));
    often(r, 1.3, (t) => { const b = birds[Math.floor(r() * 4)]; for (let i = 0; i < b.n; i++) put(st, shaped(tone(0.09, (u) => b.f + b.up * (u / 0.09) + 260 * Math.sin(u * 190)), { attack: 0.015, release: 0.04 }), t + i * 0.13, 0.35, b.pan); }); }, { size: 0.6, vol: 0.3, peak: 0.5 }),
  "night-crickets": (s) => place(s, (st, r) => { for (let k = 0; k < 5; k++) { const f = 3900 + r() * 1300, pan = r() * 2 - 1, beats = 9 + Math.floor(r() * 9), vol = 0.2 + r() * 0.4; for (let i = 0; i < beats; i++) for (let j = 0; j < 3; j++) put(st, shaped(tone(0.028, f), { attack: 0.006, release: 0.014 }), (i * LEN) / beats + j * 0.045, vol, pan); } put(st, around(r, (x) => filter(x, "low", 300)), 0, 0.18); }, { size: 0.5, vol: 0.2, peak: 0.45 }),
  "machine-room": (s) => place(s, (st, r) => { const f = 48 + Math.floor(r() * 5) * 2; put(st, drive(mix([tone(LEN, f, { shape: "saw" }), 0.6], [tone(LEN, f * 2.5), 0.4]), 2), 0, 0.5); put(st, around(r, (x) => filter(x, "band", 480, 1.5)), 0, 0.5); for (let i = 0; i < LEN * 2; i++) put(st, fall(filter(noise(0.1, r), "band", i % 4 ? 1500 : 2300, 4), 34), i / 2, 0.9, i % 2 ? 0.5 : -0.5); }, { size: 0.7, vol: 0.4 }),
};
command(import.meta.url, PLACES, { loops: true });
