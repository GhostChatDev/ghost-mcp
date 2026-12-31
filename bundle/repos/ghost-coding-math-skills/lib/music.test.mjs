import test from "node:test"; import assert from "node:assert/strict";
import { chord, melody, near, note, ROWS, SCALES, step } from "./music.mjs"; import { band } from "./band.mjs"; import { bass } from "./instruments.mjs"; import { facts, samples } from "./sound.mjs";
test("names and scales", () => { assert.equal(note("a4"), 69); assert.equal(note("c4"), 60); assert.deepEqual(chord(note("a2"), "minor", 0), [45, 48, 52]); assert.equal(step(45, "minor", 7), 57); assert.equal(step(45, "minor", -1), 43); });
test("chords stay near each other", () => { for (const row of Object.values(ROWS)) for (const d of row) for (const n of near(chord(45, "minor", d), 60)) assert.ok(Math.abs(n - 60) <= 6); });
test("a melody stays in its key, on the beat in its chord, and ends at home", () => {
  for (let seed = 1; seed <= 40; seed++) for (const scale of Object.keys(SCALES)) {
    const row = ROWS.drive, m = melody({ root: 69, scale, row, seed }); assert.ok(m.length > 10);
    for (const n of m) { assert.ok(SCALES[scale].includes((((n.note - 69) % 12) + 12) % 12)); assert.ok(n.note >= 50 && n.note <= 100, String(n.note)); assert.ok(n.beats > 0); if (n.beat % 2 === 0 && !(n.beat >= 30)) assert.ok(chord(69, scale, row[Math.floor(n.beat / 4) % 4]).some((c) => (c - n.note) % 12 === 0)); }
    assert.equal((m.at(-1).note - 69) % 12 === 0 || m.at(-1).beat < 30, true);
  }
});
test("a band keeps time and a loop has the length of its bars", () => { const b = band({ bpm: 120, bars: 2 }); for (let i = 0; i < 8; i++) { b.drum("kick", i); b.play("bass", bass, i, 1, 33); } const st = b.done({ bass: { pump: 0.6 } }, { loop: true }); assert.equal(st.L.length, samples(4)); assert.equal(facts(st).bad, 0); });
