// Small retro sounds from numbers: jump, coin, hit, boom, menu, hurt. No library, no files, yours to use.
//   node scripts/sfx.mjs            tests all            node scripts/sfx.mjs OUT      also writes them as .wav to hear or to load in an engine
// In the browser: const sfx = player(); for (const press of ["pointerdown", "pointerup", "keydown"]) addEventListener(press, sfx.unlock); sfx.play("coin");
export const SOUNDS = { // wave, from Hz to Hz, seconds; hop: after this share of the time the tone jumps by this factor; noise 0..1; steps: how rough (bits)
  jump: { wave: "square", from: 220, to: 620, time: 0.16, loud: 0.5 }, coin: { wave: "square", from: 988, to: 988, time: 0.24, hop: [0.3, 1.335], loud: 0.4 }, menu: { wave: "triangle", from: 660, to: 660, time: 0.05, loud: 0.5 },
  hit: { wave: "saw", from: 300, to: 70, time: 0.14, noise: 0.6, loud: 0.8, steps: 5 }, boom: { wave: "saw", from: 110, to: 28, time: 0.6, noise: 0.85, loud: 0.95, steps: 4 }, hurt: { wave: "square", from: 330, to: 110, time: 0.22, wobble: [22, 0.12], loud: 0.65 } };
const WAVE = { square: (p) => (p < 0.5 ? 1 : -1) * 0.8, saw: (p) => 2 * p - 1, triangle: (p) => 1 - 4 * Math.abs(p - 0.5), sine: (p) => Math.sin(2 * Math.PI * p) };

/** One sound as samples -1..1. All are made equally loud for the ear (by their mean), then turned to `loud`. */
export function make(s, rate = 44100) {
  const n = Math.round(s.time * rate), out = new Float32Array(n); let phase = 0, hiss = 0, wait = 0, r = 12345;
  for (let i = 0; i < n; i++) {
    const t = i / n; let hz = s.from * (s.to / s.from) ** t; if (s.hop && t > s.hop[0]) hz *= s.hop[1]; if (s.wobble) hz *= 1 + s.wobble[1] * Math.sin((2 * Math.PI * s.wobble[0] * i) / rate);
    phase = (phase + hz / rate) % 1; if (--wait <= 0) { r = (Math.imul(r, 1103515245) + 12345) >>> 0; hiss = (r / 2147483648 - 1); wait = rate / Math.max(600, hz * 16); }
    let v = WAVE[s.wave](phase) * (1 - (s.noise || 0)) + hiss * (s.noise || 0); if (s.steps) v = Math.round(v * s.steps) / s.steps;
    out[i] = v * Math.min(1, i / (0.002 * rate)) * (1 - t) ** 1.6; // two thousandths to come in and a soft end: no click
  }
  const mean = Math.sqrt(out.reduce((a, v) => a + v * v, 0) / n), top = out.reduce((a, v) => Math.max(a, Math.abs(v)), 0), k = Math.min((0.22 * s.loud) / mean, 0.95 / top); return out.map((v) => v * k);
}
const shelf = () => { try { return globalThis.localStorage; } catch { return null; } }; // where storage is forbidden even looking at it throws
/** Plays them. The same sound at most three times at once and never twice in 30 ms; each time a little higher or lower. Volume and mute stay after a reload. */
export function player(sounds = SOUNDS, { key = "sfx", voices = 3, store = shelf() } = {}) {
  let ctx, out; const bank = {}, live = {}, before = {}, kept = (() => { try { return JSON.parse(store.getItem(key)); } catch { return null; } })() || { volume: 0.7, mute: false };
  const set = () => { if (out) out.gain.value = kept.mute ? 0 : kept.volume ** 2; try { store.setItem(key, JSON.stringify(kept)); } catch { /* private window: works, is not kept */ } };
  return {
    unlock() { ctx ??= new AudioContext(); if (ctx.state !== "running") ctx.resume(); if (!out) { out = ctx.createGain(); out.connect(ctx.destination); for (const [n, s] of Object.entries(sounds)) { const d = make(s, ctx.sampleRate); (bank[n] = ctx.createBuffer(1, d.length, ctx.sampleRate)).copyToChannel(d, 0); } set(); } },
    play(name, { pitch = 1, spread = 0.06 } = {}) {
      if (!sounds[name]) throw new Error(`no sound "${name}"`); if (!ctx || ctx.state !== "running") return false; // before the first press browsers allow none
      if ((live[name] || 0) >= voices || ctx.currentTime - (before[name] ?? -1) < 0.03) return false;
      const s = ctx.createBufferSource(); s.buffer = bank[name]; s.playbackRate.value = pitch * (1 + (Math.random() * 2 - 1) * spread); s.connect(out); live[name] = (live[name] || 0) + 1; before[name] = ctx.currentTime; s.onended = () => live[name]--; s.start(); return true;
    },
    get volume() { return kept.volume; }, set volume(v) { kept.volume = Math.min(1, Math.max(0, v)); set(); }, get mute() { return kept.mute; }, set mute(m) { kept.mute = !!m; set(); },
  };
}
/** The bytes of a .wav file, 16 bit, one channel. */
export function wav(d, rate = 44100) {
  const b = new DataView(new ArrayBuffer(44 + d.length * 2)), put = (at, t) => [...t].forEach((c, i) => b.setUint8(at + i, c.charCodeAt(0))); put(0, "RIFF"); b.setUint32(4, 36 + d.length * 2, true); put(8, "WAVEfmt "); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, rate, true); b.setUint32(28, rate * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); put(36, "data"); b.setUint32(40, d.length * 2, true);
  d.forEach((v, i) => b.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 32767, true)); return new Uint8Array(b.buffer);
}

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("sfx.mjs")) {
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } }; let bytes = 0; const out = process.argv[2], fs = await import("node:fs"); if (out) fs.mkdirSync(out, { recursive: true });
  for (const [n, s] of Object.entries(SOUNDS)) { const d = make(s), top = Math.max(...d.map(Math.abs)), jump = Math.max(Math.abs(d[0]), Math.abs(d.at(-1))), mean = Math.sqrt(d.reduce((a, v) => a + v * v, 0) / d.length);
    is(d.every(Number.isFinite) && top <= 0.951, `${n} is not cut off: ${top}`); is(jump < 0.01, `${n} does not click: ${jump}`); is(mean > 0.05 && mean < 0.25, `${n} is as loud as the others: ${mean.toFixed(3)}`); const w = wav(d); bytes += w.length; if (out) fs.writeFileSync(`${out}/${n}.wav`, w); }
  is(Buffer.compare(Buffer.from(wav(make(SOUNDS.boom))), Buffer.from(wav(make(SOUNDS.boom)))) === 0, "the same every time");
  console.log(`PASS: ${Object.keys(SOUNDS).length} sounds, none cut off, none clicks, equally loud, ${Math.round(bytes / 1024)} KB${out ? ` in ${out}` : ""}`);
}
