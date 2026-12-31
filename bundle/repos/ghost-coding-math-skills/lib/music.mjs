// Writing a tune with rules: a key, chords, a small idea that comes back, sections. The instruments are in instruments.mjs.
import { random } from "./sound.mjs";
export const SCALES = { minor: [0, 2, 3, 5, 7, 8, 10], major: [0, 2, 4, 5, 7, 9, 11], dorian: [0, 2, 3, 5, 7, 9, 10], phrygian: [0, 1, 3, 5, 7, 8, 10], harmonic: [0, 2, 3, 5, 7, 8, 11] };
const NAMES = { c: 0, "c#": 1, d: 2, "d#": 3, e: 4, f: 5, "f#": 6, g: 7, "g#": 8, a: 9, "a#": 10, b: 11 };
export const note = (name) => { const m = /^([a-g]#?)(\d)$/i.exec(name); return 12 * (Number(m[2]) + 1) + NAMES[m[1].toLowerCase()]; }; // "a2" = 45
// The note `step` of a scale above a root: step 7 is the root one octave up, -1 the one below it.
export const step = (root, scale, n) => root + 12 * Math.floor(n / 7) + SCALES[scale][((n % 7) + 7) % 7];
export const chord = (root, scale, degree, size = 3) => Array.from({ length: size }, (_, i) => step(root, scale, degree + 2 * i));
// Chords near each other: every note goes to the closest place, so the hands hardly move.
export function near(notes, middle) { return notes.map((n) => { while (n - middle > 6) n -= 12; while (middle - n > 6) n += 12; return n; }).sort((a, b) => a - b); }
// Chord rows that have carried thousands of songs, as degrees of the scale (0 = home).
export const ROWS = { drive: [0, 5, 2, 6], hope: [5, 6, 0, 0], sad: [0, 3, 5, 4], march: [0, 0, 5, 6], calm: [0, 3, 0, 4], float: [5, 3, 0, 4] };
// A melody of `bars` bars, 8 half beats each: an idea of one bar, said again on the next chord, then changed, then brought home.
export function melody({ root, scale, row, bars = 8, seed = 1, busy = 0.6, jump = 2 }) {
  const r = random(seed), rhythm = Array.from({ length: 8 }, (_, i) => (i === 0 ? true : r() < (i % 2 ? busy * 0.7 : busy))), idea = []; let at = Math.floor(r() * 3) * 2;
  for (let i = 0; i < 8; i++) { idea.push(at); at += Math.round((r() * 2 - 1) * jump); at = Math.max(-2, Math.min(9, at)); }
  const out = [];
  for (let b = 0; b < bars; b++) {
    const home = row[b % row.length], answer = b % 4 === 3, other = b % 4 === 2, tones = [0, 2, 4].map((d) => home + d);
    for (let i = 0; i < 8; i++) {
      if (!rhythm[i] || (answer && i > 4)) continue;
      let n = idea[(other ? 7 - i : i)] + (home > 4 ? home - 7 : home);
      if (i % 4 === 0) n = [...tones, ...tones.map((t) => t + 7), ...tones.map((t) => t - 7)].reduce((a, t) => (Math.abs(t - n) < Math.abs(a - n) ? t : a)); // on the beat: a note of the chord
      if (b === bars - 1 && i >= 4) n = 0; // the last word is home
      let len = 1; while (i + len < 8 && !rhythm[i + len] && !(answer && i + len > 4)) len++;
      out.push({ beat: b * 4 + i / 2, beats: answer && i === 4 ? 2 : len / 2, note: step(root, scale, n) });
    }
  }
  return out;
}
