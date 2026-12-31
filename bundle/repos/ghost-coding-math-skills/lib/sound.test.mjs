import test from "node:test"; import assert from "node:assert/strict";
import * as S from "./sound.mjs";
const pitch = (x, lo, hi) => { const n = 16384, a = x.length >> 2; let best = [0, 0]; for (let lag = Math.floor(S.RATE / hi); lag <= S.RATE / lo; lag++) { let c = 0; for (let i = 0; i < n; i++) c += x[a + i] * x[a + i + lag]; if (c > best[1]) best = [lag, c]; } return S.RATE / best[0]; };
test("notes are in tune, the string too", () => {
  assert.equal(S.hz(69), 440);
  for (const shape of ["sine", "saw", "square", "triangle"]) assert.ok(Math.abs(pitch(S.tone(1.6, 220, { shape }), 150, 300) - 220) < 1.2, shape);
  for (const m of [45, 57, 64]) { const f = S.hz(m), got = pitch(S.pluck(2, f, S.random(3)), f * 0.8, f * 1.25); assert.ok(Math.abs(1200 * Math.log2(got / f)) < 12, `${m}: ${got} for ${f}`); }
});
test("the same seed gives the same bytes, another seed others", () => {
  const make = (s) => Buffer.from(S.wav(S.mono(S.fall(S.noise(0.2, S.random(s)), 9)))).toString("base64");
  assert.equal(make(1), make(1)); assert.notEqual(make(1), make(2));
});
test("a filter takes away what it says", () => {
  const e = (x) => x.slice(4000).reduce((n, v) => n + v * v, 0);
  assert.ok(e(S.filter(S.tone(0.5, 4000), "low", 400)) < e(S.tone(0.5, 4000)) / 1000);
  assert.ok(e(S.filter(S.tone(0.5, 100), "high", 1000)) < e(S.tone(0.5, 100)) / 1000);
});
test("a finished sound never clips, starts and ends silent, and is a real WAV", () => {
  const st = S.stage(1); S.put(st, S.tone(1, 100, { shape: "saw" }), 0, 5, -0.5); S.room(S.echo(st, 0.1), { size: 1 }); S.finish(st);
  const f = S.facts(st); assert.ok(f.peak <= 0.851 && f.peak > 0.8 && f.bad === 0 && f.clip === 0 && f.ends < 0.001, JSON.stringify(f));
  const w = Buffer.from(S.wav(st)); assert.equal(w.toString("latin1", 0, 4) + w.toString("latin1", 8, 12), "RIFFWAVE"); assert.equal(w.readUInt32LE(40), S.RATE * 4);
});
test("a loop has no seam", () => {
  const st = S.stage(2.5); S.put(st, S.shaped(S.tone(2.5, 110), { attack: 0.3, release: 0.5 }));
  const l = S.looped(st, 2), jump = Math.abs(l.L[0] - l.L.at(-1)); assert.equal(l.L.length, S.samples(2)); assert.ok(jump < 0.06, String(jump));
});
