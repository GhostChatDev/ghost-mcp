// Twenty-one game sounds, each a few lines of numbers. Change a number, listen, keep what is better.
import { drive, fall, filter, finish, hz, mapped, mix, mono, noise, pluck, put, random, room, shaped, stage, tone } from "../../../../lib/sound.mjs";
import { command } from "../../../../lib/cli.mjs";
const vary = (r, x, by = 0.06) => x * (1 + (r() * 2 - 1) * by); // every seed a little different, so a hundred steps don't sound like one
const swish = (s, r, f0, f1, at = 0.35) => { const x = filter(noise(s, r), "band", (t) => f0 + (f1 - f0) * Math.sin(Math.PI * Math.min(1, t / s)), 1.6); return mapped(x, (v, t) => v * Math.exp(-(((t / s - at) / 0.2) ** 2))); };
const ring = (s, r, base, parts) => mix(...parts.map(([m, speed, vol]) => [fall(tone(s, vary(r, base, 0.02) * m), speed), vol])); // metal: tones that do not fit together
const thud = (s, from, to, speed) => fall(tone(s, (t) => to + (from - to) * Math.exp(-t * 28)), speed);
const notes = (list, step, len, o = {}) => mix(...list.map((m, i) => [fall(mix([tone(len, hz(m), { shape: "square", duty: 0.25 }), 0.35], [tone(len, hz(m)), 0.65]), o.speed ?? 9), 1, i * step]));
const big = (x, seconds, size, vol) => { const st = stage(seconds); put(st, x); return finish(room(st, { size, vol }), { out: 0.15 }); };

export const SOUNDS = {
  "sword-light": (s) => { const r = random(s); return mono(mix([swish(0.22, r, 900, vary(r, 5200)), 1], [ring(0.5, r, 2300, [[1, 13, 1], [1.47, 16, 0.6], [2.09, 22, 0.4]]), 0.28, 0.1])); },
  "sword-heavy": (s) => { const r = random(s); return mono(mix([swish(0.42, r, 250, vary(r, 1900)), 1.3], [ring(1.1, r, 820, [[1, 5, 1], [1.52, 6, 0.7], [2.31, 9, 0.5], [3.87, 14, 0.3]]), 0.4, 0.24], [thud(0.3, 170, 55, 14), 0.8, 0.24])); },
  "sword-clash": (s) => { const r = random(s); return big(mix([fall(filter(noise(0.08, r), "high", 2500), 60), 1.2], [ring(1.3, r, 1650, [[1, 5, 1], [1.41, 6, 0.8], [1.93, 7, 0.6], [2.76, 9, 0.5], [3.71, 12, 0.35]]), 0.6]), 1.5, 0.3, 0.3); },
  revolver: (s) => { const r = random(s); return big(mix([fall(filter(noise(0.25, r), "low", 6500), 32), 2], [thud(0.4, vary(r, 260), 48, 13), 1.5], [fall(filter(noise(0.8, r), "band", 700, 0.8), 7), 0.7, 0.02]), 1.4, 0.5, 0.4); },
  laser: (s) => { const top = vary(random(s), 1900, 0.12); return mono(fall(tone(0.32, (t) => 160 + top * Math.exp(-t * 14), { shape: "square", duty: 0.3 }), 9)); },
  coin: (s) => { const r = random(s), d = Math.floor(r() * 3); return mono(mix([shaped(notes([83 + d], 0, 0.08, { speed: 2 }), { release: 0.01 }), 1], [notes([88 + d], 0, 0.55, { speed: 7 }), 1, 0.075])); },
  chest: (s) => { const r = random(s); return big(mix([fall(filter(tone(0.35, (t) => 70 + 60 * t + 14 * Math.sin(90 * t), { shape: "saw" }), "band", 900, 2), 4), 0.8], [thud(0.2, 140, 70, 18), 1, 0.33], [notes([72, 76, 79, 84, 88], 0.09, 0.7, { speed: 5 }), 0.55, 0.42]), 2, 0.4, 0.35); },
  heal: (s) => { const r = random(s); return big(mix(...[67, 71, 74, 79, 83, 86].map((m, i) => [shaped(tone(0.9, (t) => hz(m) * (1 + 0.004 * Math.sin(35 * t + i))), { attack: 0.05, decay: 0.3, hold: 0.2, release: 0.4 }), 0.5, i * 0.07]), [filter(noise(1, r), "high", 7000), 0.03]), 2, 0.7, 0.5); },
  spell: (s) => { const r = random(s); return big(mix([swish(0.8, r, 300, 4200, 0.6), 0.8], [mix(...Array.from({ length: 14 }, (_, i) => [fall(tone(0.35, hz(76 + [0, 3, 7, 10, 12, 15, 19][Math.floor(r() * 7)])), 11), 0.25, 0.25 + i * 0.045])), 1], [fall(tone(0.7, (t) => 110 + 330 * t), 3), 0.4]), 1.9, 0.6, 0.45); },
  "step-grass": (s) => { const r = random(s); return mono(mix([fall(filter(noise(0.16, r), "band", vary(r, 2600, 0.2), 0.8), 30), 1], [fall(filter(noise(0.1, r), "high", 5000), 45), 0.5, 0.03 + r() * 0.02]), { peak: 0.5 }); },
  "step-stone": (s) => { const r = random(s); return mono(mix([thud(0.12, vary(r, 330, 0.15), 120, 45), 1], [fall(filter(noise(0.07, r), "band", vary(r, 3400, 0.2), 1.4), 70), 1.2], [fall(filter(noise(0.05, r), "high", 6000), 90), 0.4, 0.045]), { peak: 0.5 }); },
  "step-wood": (s) => { const r = random(s), f = vary(r, 190, 0.12); return mono(mix([fall(tone(0.2, f), 26), 1], [fall(tone(0.15, f * 2.43), 40), 0.5], [fall(filter(noise(0.05, r), "low", 2500), 80), 0.7]), { peak: 0.5 }); },
  jump: (s) => { const r = random(s), f = vary(r, 230); return mono(shaped(tone(0.24, (t) => f + 1500 * t, { shape: "square", duty: 0.4 }), { decay: 0.1, hold: 0.4, release: 0.08 }), { peak: 0.6 }); },
  land: (s) => { const r = random(s); return mono(mix([thud(0.22, 150, 52, 20), 1], [fall(filter(noise(0.18, r), "low", 1400), 26), 0.8])); },
  dash: (s) => { const r = random(s); return mono(swish(0.3, r, 500, vary(r, 3400), 0.28), { peak: 0.7 }); },
  "hit-body": (s) => { const r = random(s); return mono(drive(mix([thud(0.25, vary(r, 210), 60, 19), 1], [fall(filter(noise(0.1, r), "band", 1300, 0.9), 42), 1.4]), 2.2)); },
  hurt: (s) => { const f = vary(random(s), 420); return mono(drive(fall(tone(0.35, (t) => f * Math.exp(-t * 4), { shape: "saw" }), 8), 3), { peak: 0.7 }); },
  "explosion-small": (s) => { const r = random(s); return mono(mix([fall(filter(noise(0.7, r), "low", (t) => 3800 * Math.exp(-t * 6) + 160), 6), 1.5], [thud(0.5, 170, 42, 8), 1]), { out: 0.1 }); },
  "explosion-big": (s) => { const r = random(s); const crackle = mapped(noise(2.4, r), (v, t) => (r() < 0.0025 * Math.exp(-t) ? v * 6 : 0)); return big(drive(mix([fall(filter(noise(2.4, r), "low", (t) => 5200 * Math.exp(-t * 3.2) + 90), 1.7), 1.8], [thud(1.6, 130, 31, 2.8), 1.3], [filter(crackle, "band", 1800, 0.7), 1]), 1.8), 3, 0.8, 0.35); },
  "menu-click": (s) => { const r = random(s); return mono(mix([fall(tone(0.06, 1500), 80), 1], [fall(filter(noise(0.02, r), "high", 4000), 200), 0.5]), { peak: 0.45 }); },
  win: (s) => { const up = Math.floor(random(s)() * 3); return big(mix([notes([72, 76, 79].map((m) => m + up), 0.12, 0.25, { speed: 8 }), 0.8], [mix(...[72, 76, 79, 84].map((m) => [notes([m + up], 0, 1.3, { speed: 2.4 }), 0.35])), 1, 0.38]), 2.2, 0.5, 0.35); },
};
command(import.meta.url, SOUNDS);
