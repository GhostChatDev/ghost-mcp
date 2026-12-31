// Four pieces of music made from a key, a row of chords and a melody rule. Change a number, listen, keep what is better.
import { band } from "../../../../lib/band.mjs";
import { command } from "../../../../lib/cli.mjs";
import { bass, bell, keys, lead, pad, arp } from "../../../../lib/instruments.mjs";
import { chord, melody, near, note, ROWS, step } from "../../../../lib/music.mjs";
import { random } from "../../../../lib/sound.mjs";

function piece({ seed, bpm, bars, key, scale, row, tune, drums, padOpen = 1500, busy = 0.6, loop = true }) {
  const b = band({ bpm, bars, seed }), r = random(seed), root = note(key);
  for (let i = 0; i < bars; i++) {
    const degree = row[i % row.length];
    for (const n of near(chord(root + 12, scale, degree), root + 16)) b.play("pad", pad, i * 4, 4, n, { vol: 0.16, open: padOpen });
    for (let k = 0; k < 4; k++) b.play("bass", bass, i * 4 + k, 0.9, step(root - 12, scale, degree + (k === 3 && r() < 0.5 ? 4 : 0)), { vol: 0.4 });
    for (const [kind, letters] of Object.entries(drums)) b.pattern(kind, i, letters, kind === "hat" ? 0.25 : 0.55);
  }
  for (const m of melody({ root: root + 24, scale, row, bars, seed, busy })) b.play("tune", tune, m.beat, m.beats, m.note, { vol: 0.28, pan: 0.1 });
  return b.done({ pad: { room: 0.35 }, tune: { echo: 0.18, room: 0.2 } }, { loop });
}

export const TRACKS = {
  menu: (seed) => piece({ seed, bpm: 88, bars: 8, key: "c3", scale: "major", row: ROWS.calm, tune: keys, drums: { rim: "....x.......x..." }, busy: 0.45 }),
  battle: (seed) => piece({ seed, bpm: 132, bars: 8, key: "a2", scale: "minor", row: ROWS.drive, tune: lead, drums: { kick: "x.....x.x.......", snare: "....x.......x...", hat: "x.x.x.x.x.x.x.x." }, padOpen: 2400, busy: 0.7 }),
  explore: (seed) => piece({ seed, bpm: 74, bars: 8, key: "d3", scale: "dorian", row: ROWS.float, tune: bell, drums: {}, padOpen: 1100, busy: 0.3 }),
  victory: (seed) => piece({ seed, bpm: 120, bars: 2, key: "c3", scale: "major", row: [4, 0], tune: arp, drums: { kick: "x.......x.......", snare: "....x.......x..." }, busy: 0.8, loop: false }),
};
command(import.meta.url, TRACKS, { loops: true });
