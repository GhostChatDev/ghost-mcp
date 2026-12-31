// Instruments from numbers. Each: (seconds, midi note, random, options) => a wave. Drums: (random) => a wave.
import { drive, fall, filter, hz, mapped, mix, noise, pluck, shaped, tone } from "./sound.mjs";
const saw3 = (s, f, spread = 0.006) => mix(...[-1, 0, 1].map((k) => [tone(s, f * (1 + k * spread), { shape: "saw", phase: (k + 1) * 0.31 }), 0.34]));
export const bass = (s, m) => filter(shaped(mix([tone(s, hz(m), { shape: "saw" }), 0.7], [tone(s, hz(m)), 0.5]), { attack: 0.004, decay: 0.12, hold: 0.45, release: 0.03 }), "low", (t) => 260 + 1500 * Math.exp(-t * 14), 1.4);
export const pad = (s, m, r, { open = 1500 } = {}) => filter(shaped(saw3(s, hz(m), 0.008), { attack: Math.min(0.5, s / 3), hold: 1, release: Math.min(0.7, s / 3) }), "low", (t) => open * (0.6 + 0.4 * Math.sin((t / s) * Math.PI)), 0.8);
export const lead = (s, m, r, { shape = "saw", glide = 0 } = {}) => filter(shaped(tone(s, (t) => hz(m) * (1 + 0.005 * Math.min(1, t * 3) * Math.sin(35 * t)) * (glide ? 2 ** ((glide / 12) * Math.exp(-t * 40)) : 1), { shape }), { attack: 0.012, decay: 0.15, hold: 0.65, release: 0.07 }), "low", 4200, 0.9);
export const arp = (s, m) => filter(shaped(tone(s, hz(m), { shape: "square", duty: 0.35 }), { attack: 0.002, decay: 0.07, hold: 0.15, release: 0.03 }), "low", 3200);
export const chip = (s, m, r, { duty = 0.25 } = {}) => shaped(tone(s, hz(m), { shape: "square", duty }), { attack: 0.002, decay: 0.05, hold: 0.6, release: 0.01 });
export const chipBass = (s, m) => shaped(mapped(tone(s, hz(m), { shape: "triangle" }), (v) => Math.round(v * 7) / 7), { attack: 0.002, hold: 0.9, release: 0.01 }); // 16 steps, as the old machines had
export const string = (s, m, r, o) => pluck(s, hz(m), r, o);
export const keys = (s, m) => fall(mix([tone(s, hz(m)), 0.8], [fall(tone(s, hz(m) * 2), 5), 0.25], [fall(tone(s, hz(m) * 7), 22), 0.12]), 1.6); // soft electric piano
export const bell = (s, m) => mix(...[[1, 2.2, 0.6], [2.76, 4, 0.3], [5.4, 7, 0.18]].map(([k, sp, v]) => [fall(tone(s, hz(m) * k), sp), v]));
export const strings = (s, m, r, { sharp = false } = {}) => filter(shaped(mapped(saw3(s, hz(m), 0.005), (v, t) => v * (1 + 0.12 * Math.sin(37 * t))), sharp ? { attack: 0.015, decay: 0.09, hold: 0.3, release: 0.05 } : { attack: 0.18, hold: 1, release: 0.3 }), "low", sharp ? 3600 : 2600);
export const brass = (s, m) => filter(shaped(saw3(s, hz(m), 0.004), { attack: 0.05, decay: 0.3, hold: 0.75, release: 0.12 }), "low", (t) => 500 + 2600 * Math.min(1, t * 9) * Math.exp(-t * 0.8), 1.1);
export const choir = (s, m) => { const x = shaped(saw3(s, hz(m), 0.009), { attack: 0.35, hold: 1, release: 0.5 }); return mix([filter(x, "band", 620, 5), 1], [filter(x, "band", 1080, 7), 0.6], [filter(x, "band", 2500, 8), 0.2]); };
export const DRUMS = {
  kick: () => fall(mix([tone(0.32, (t) => 46 + 120 * Math.exp(-t * 34)), 1], [fall(tone(0.02, 1800), 200), 0.25]), 8),
  snare: (r) => mix([fall(filter(noise(0.24, r), "high", 1300), 17), 0.75], [fall(tone(0.14, (t) => 180 + 70 * Math.exp(-t * 60)), 24), 0.7]),
  bigSnare: (r) => mapped(mix([filter(noise(0.42, r), "band", 2100, 0.5), 1], [fall(tone(0.2, 175), 18), 0.9]), (v, t) => v * (t < 0.2 ? 0.9 : 0.9 * Math.exp(-(t - 0.2) * 32))), // the snare of the eighties: big, then cut off
  hat: (r) => fall(filter(noise(0.06, r), "high", 7500), 75),
  open: (r) => fall(filter(noise(0.3, r), "high", 7000), 13),
  rim: (r) => fall(mix([tone(0.05, 1700), 0.6], [filter(noise(0.05, r), "band", 2500, 2), 0.7]), 70),
  tom: () => fall(tone(0.35, (t) => 95 + 90 * Math.exp(-t * 22)), 8),
  taiko: (r) => drive(mix([fall(tone(0.9, (t) => 52 + 50 * Math.exp(-t * 18)), 4.5), 1], [fall(filter(noise(0.2, r), "low", 900), 20), 0.9]), 1.8),
  crash: (r) => fall(filter(noise(2, r), "high", 4200), 2.4),
};
