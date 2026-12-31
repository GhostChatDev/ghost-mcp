// Makes the four sounds of the video from numbers: node make-sound.mjs   (writes public/*.wav, no recording, no licence question)
import { mkdirSync, writeFileSync } from "node:fs";

const RATE = 44100, BEAT = 0.6; // seconds: 100 beats a minute, 18 frames at 30 frames a second
const note = (n) => 440 * 2 ** ((n - 69) / 12);

function save(name, seconds, value, loudest) { // value(second) gives left and right
  const n = Math.round(seconds * RATE), pcm = new Float32Array(n * 2);
  let top = 0;
  for (let i = 0; i < n; i++) { const [l, r] = value(i / RATE); pcm[2 * i] = l; pcm[2 * i + 1] = r; top = Math.max(top, Math.abs(l), Math.abs(r)); }
  const out = Buffer.alloc(44 + n * 4);
  out.write("RIFF", 0); out.writeUInt32LE(36 + n * 4, 4); out.write("WAVEfmt ", 8); out.writeUInt32LE(16, 16); out.writeUInt16LE(1, 20);
  out.writeUInt16LE(2, 22); out.writeUInt32LE(RATE, 24); out.writeUInt32LE(RATE * 4, 28); out.writeUInt16LE(4, 32); out.writeUInt16LE(16, 34);
  out.write("data", 36); out.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n * 2; i++) out.writeInt16LE(Math.round((pcm[i] / top) * loudest * 32767), 44 + i * 2);
  writeFileSync(`public/${name}.wav`, out);
}

// A wooden pluck: three partials, the high ones die first.
const pluck = (t, f, long) => t < 0 ? 0 : Math.min(1, t / 0.004) * (Math.sin(2 * Math.PI * f * t) * Math.exp(-t / long)
  + 0.45 * Math.sin(2 * Math.PI * f * 3.98 * t) * Math.exp(-t / (long * 0.3)) + 0.12 * Math.sin(2 * Math.PI * f * 9.1 * t) * Math.exp(-t / (long * 0.1)));

// Eight bars, four chords. Every note is [beat, pitch, loudness, side from -1 to 1]. The end rings on into the start, so the loop has no gap.
const chords = [[53, 57, 60, 64], [48, 55, 60, 64], [50, 57, 60, 65], [46, 53, 58, 62]], notes = [];
for (let bar = 0; bar < 8; bar++) {
  const c = chords[bar % 4], up = bar >= 4 ? 12 : 0;
  notes.push([bar * 4, c[0] - 12, 0.62, 0], [bar * 4 + 2.5, c[0] - 12, 0.45, 0]);
  [0, 2, 1, 3, 2, 3, 1, 2].forEach((k, i) => notes.push([bar * 4 + i / 2, c[k] + 12 + (i % 4 === 3 ? up : 0), i % 2 ? 0.28 : 0.42, i % 2 ? 0.5 : -0.5]));
}
const long = 32 * BEAT;
mkdirSync("public", { recursive: true });
save("music", long, (t) => {
  let l = 0, r = 0;
  for (const [beat, pitch, loud, side] of notes) {
    const age = (t - beat * BEAT + long) % long;
    if (age > 1.6) continue;
    const v = loud * pluck(age, note(pitch), pitch < 55 ? 0.5 : 0.26);
    l += v * (1 - side * 0.6); r += v * (1 + side * 0.6);
  }
  return [l, r];
}, 0.7);
const drop = (low) => (t) => { const v = Math.sin(2 * Math.PI * (low * t + low * 2.2 * t * t)) * Math.exp(-t / 0.05) * Math.min(1, t / 0.002); return [v, v]; };
save("drop-low", 0.35, drop(520), 0.45);
save("drop-high", 0.35, drop(780), 0.45);
save("thud", 0.5, (t) => { const v = Math.sin(2 * Math.PI * (52 * t + 9 * (1 - Math.exp(-t / 0.03)) / 6)) * Math.exp(-t / 0.09) + 0.2 * Math.sin(2 * Math.PI * 610 * t) * Math.exp(-t / 0.03); return [v, v]; }, 0.5);
console.log("public/: music.wav, drop-low.wav, drop-high.wav, thud.wav");
