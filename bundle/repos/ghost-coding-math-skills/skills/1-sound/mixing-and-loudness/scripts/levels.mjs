// How loud sounds are to an ear, and making a whole folder fit together. Measures as broadcasters do (ITU-R BS.1770, in LUFS).
//   node levels.mjs measure <folder or file.wav> ...       node levels.mjs fit <in> <out>       node levels.mjs demo <folder>
import fs from "node:fs"; import path from "node:path"; import { pathToFileURL } from "node:url";
import { finish, hz, mapped, noise, put, random, RATE, shaped, stage, tone, wav } from "../../../../lib/sound.mjs";
// How loud each kind should be, by its name. Music sits under everything, what the player must hear on top.
export const PLAN = [[/music|song|theme/i, -20], [/rain|wind|storm|sea|fire|cave|forest|night|room|ambien/i, -28], [/voice|hello|question|friend|speak|yes|no$/i, -17], [/step|click|hover/i, -26], [/explosion|roar|boss/i, -13], [/./, -18]];
export const wanted = (name) => PLAN.find(([re]) => re.test(name))[1];
export function readWav(file) {
  const b = fs.readFileSync(file); if (b.toString("latin1", 0, 4) !== "RIFF") throw new Error(`${file} is not a WAV file`);
  let at = 12, f = null; while (at + 8 <= b.length) { const id = b.toString("latin1", at, at + 4), len = b.readUInt32LE(at + 4); if (id === "fmt ") f = { kind: b.readUInt16LE(at + 8), ch: b.readUInt16LE(at + 10), rate: b.readUInt32LE(at + 12), bits: b.readUInt16LE(at + 22) }; if (id === "data") { if (!f || f.kind !== 1 || f.bits !== 16 || f.ch > 2) throw new Error(`${file}: save it as 16 bit WAV, one or two sides`); const n = Math.floor(Math.min(len, b.length - at - 8) / 2 / f.ch), L = new Float64Array(n), R = new Float64Array(n); for (let i = 0; i < n; i++) { L[i] = b.readInt16LE(at + 8 + i * 2 * f.ch) / 32768; R[i] = f.ch === 2 ? b.readInt16LE(at + 10 + i * 4) / 32768 : L[i]; } return { L, R, rate: f.rate }; } at += 8 + len + (len % 2); }
  throw new Error(`${file} holds no sound`);
}
const pass = (x, [b0, b1, b2, a1, a2]) => { const y = new Float64Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const v = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; } return y; };
function ear(rate) { // the head makes high notes louder, very low ones are hardly heard
  let K = Math.tan((Math.PI * 1681.974450955533) / rate); const Q = 0.7071752369554196, Vh = 10 ** (3.999843853973347 / 20), Vb = Vh ** 0.4996667741545416, a = 1 + K / Q + K * K;
  const shelf = [(Vh + (Vb * K) / Q + K * K) / a, (2 * (K * K - Vh)) / a, (Vh - (Vb * K) / Q + K * K) / a, (2 * (K * K - 1)) / a, (1 - K / Q + K * K) / a];
  K = Math.tan((Math.PI * 38.13547087602444) / rate); const q = 0.5003270373238773, d = 1 + K / q + K * K; return [shelf, [1, -2, 1, (2 * (K * K - 1)) / d, (1 - K / q + K * K) / d]];
}
export function loudness({ L, R, rate = RATE }) { // LUFS: 0.4 second windows, silence left out
  const [a, b] = ear(rate), l = pass(pass(L, a), b), r = pass(pass(R, a), b), win = Math.round(0.4 * rate), hop = Math.round(0.1 * rate), parts = [];
  for (let s = 0; s === 0 || s + win <= l.length; s += hop) { let e = 0; const end = Math.min(l.length, s + win); for (let i = s; i < end; i++) e += l[i] * l[i] + r[i] * r[i]; parts.push(e / win); }
  const db = (e) => -0.691 + 10 * Math.log10(e || 1e-12), mean = (p) => p.reduce((n, v) => n + v, 0) / p.length, first = parts.filter((p) => db(p) > -70); if (!first.length) return -Infinity;
  const gate = db(mean(first)) - 10; return db(mean(first.filter((p) => db(p) > gate)));
}
export function toLoudness(st, goal, top = 0.89) { // louder until the goal, but no peak over the top: then the peaks are rounded a little
  const k = 10 ** ((goal - loudness(st)) / 20), soft = (v) => { const a = Math.abs(v); return a <= top * 0.7 ? v : Math.sign(v) * (top * 0.7 + top * 0.3 * Math.tanh((a - top * 0.7) / (top * 0.3))); };
  return { ...st, L: mapped(st.L, (v) => soft(v * k)), R: mapped(st.R, (v) => soft(v * k)) };
}
// Music steps back while something important is heard: `over` is the voice or blow, `down` how far (0.35 = to about a third).
export function duck(music, over, { down = 0.35, quick = 0.03, back = 0.4 } = {}) {
  let e = 0; const up = 1 - Math.exp(-1 / (quick * RATE)), off = 1 - Math.exp(-1 / (back * RATE)), g = mapped(music.L, (_, t, i) => { const a = Math.min(1, Math.abs(over.L[i] ?? 0) * 6); e += (a - e) * (a > e ? up : off); return 1 - (1 - down) * Math.min(1, e * 1.6); });
  return { L: mapped(music.L, (v, t, i) => v * g[i]), R: mapped(music.R, (v, t, i) => v * g[i]) };
}
const files = (p) => (fs.statSync(p).isDirectory() ? fs.readdirSync(p).filter((f) => f.endsWith(".wav")).sort().map((f) => path.join(p, f)) : [p]);
if (process.argv[1] && pathToFileURL(fs.realpathSync(process.argv[1])).href === import.meta.url) {
  const [what, ...a] = process.argv.slice(2);
  if (what === "measure" && a.length) for (const f of a.flatMap(files)) { const l = loudness(readWav(f)), w = wanted(path.basename(f, ".wav")); console.log(`${path.basename(f).padEnd(24)} ${l.toFixed(1)} LUFS   wanted ${w}   ${Math.abs(l - w) <= 2 ? "fits" : l > w ? "too loud" : "too soft"}`); }
  else if (what === "fit" && a.length === 2) { if (path.resolve(a[0]) === path.resolve(a[1])) throw new Error("Give another folder for the result: the first ones stay as they are"); fs.mkdirSync(a[1], { recursive: true }); for (const f of files(a[0])) { const st = readWav(f); if (st.rate !== RATE) { console.log(`${path.basename(f)}: ${st.rate} Hz, left out (this script writes ${RATE})`); continue; } const o = toLoudness(st, wanted(path.basename(f, ".wav"))); fs.writeFileSync(path.join(a[1], path.basename(f)), wav(o)); console.log(`${path.basename(f).padEnd(24)} ${loudness(st).toFixed(1)} -> ${loudness(o).toFixed(1)} LUFS`); } }
  else if (what === "demo" && a[0]) { fs.mkdirSync(a[0], { recursive: true }); const m = stage(6), v = stage(6), r = random(1); for (let i = 0; i < 24; i++) put(m, shaped(tone(0.5, hz([45, 52, 57, 60][i % 4]), { shape: "saw" }), { hold: 0.3 }), i / 4, 0.3, i % 2 ? 0.4 : -0.4); put(v, shaped(noise(1.4, r), { attack: 0.1, release: 0.3 }), 2.2, 0.5); const d = duck(m, v), out = stage(6); put(out, d.L, 0, 1, -1); put(out, d.R, 0, 1, 1); put(out, v.L); finish(out); fs.writeFileSync(path.join(a[0], "music-steps-back.wav"), wav(out)); console.log("music-steps-back.wav: the music makes room at 2 seconds"); }
  else console.log("measure <folder or files>, fit <in> <out>, demo <folder>");
}
