// Puts notes on a time line and mixes the tracks: band(bpm, bars) -> play, drums, done.
import { echo, finish, looped, loudest, put, random, room, stage, samples } from "./sound.mjs";
import { DRUMS } from "./instruments.mjs";
export function band({ bpm, bars, seed = 1, tail = 3 }) {
  const beat = 60 / bpm, seconds = bars * 4 * beat, tracks = {}, r = random(seed + 77), kept = new Map(), kicks = [];
  const track = (name) => (tracks[name] ??= stage(seconds + tail));
  return {
    beat, seconds, r,
    // instrument: a function of instruments.mjs. The same note of the same length is made once and used again.
    play(name, instrument, at, beats, note, { vol = 1, pan = 0, ...o } = {}) { const s = beats * beat, key = `${name}|${instrument.name}|${note}|${samples(s)}|${JSON.stringify(o)}`; if (!kept.has(key)) kept.set(key, instrument(s, note, r, o)); put(track(name), kept.get(key), at * beat, vol * (0.93 + r() * 0.07), pan); },
    drum(kind, at, vol = 1, pan = 0) { if (kind === "kick" || kind === "taiko") kicks.push(at * beat); put(track("drums"), DRUMS[kind](r), at * beat, vol * (0.9 + r() * 0.1), pan); },
    // One bar in 16 letters: x hit, o soft hit, . nothing.
    pattern(kind, bar, letters, vol = 1, pan = 0) { [...letters.replace(/ /g, "")].forEach((c, i) => c !== "." && this.drum(kind, bar * 4 + (i * 4) / letters.replace(/ /g, "").length, vol * (c === "o" ? 0.45 : 1), pan)); },
    // levels: { name: { vol, pump, echo, room } }. pump: how far the track ducks at each kick, what makes synthwave breathe.
    done(levels = {}, { loop = false, peak = 0.85 } = {}) {
      const out = stage(seconds + tail);
      for (const [name, st] of Object.entries(tracks)) {
        const l = { vol: 1, ...levels[name] };
        if (l.pump) { const g = new Float64Array(st.L.length).fill(1), w = samples(beat * 0.75); for (const k of kicks) { const s = samples(k); for (let i = 0; i < w && s + i < g.length; i++) g[s + i] = Math.min(g[s + i], 1 - l.pump * (1 - i / w) ** 2); } for (let i = 0; i < g.length; i++) { st.L[i] *= g[i]; st.R[i] *= g[i]; } }
        if (l.echo) echo(st, beat * 0.75, { back: 0.45, vol: l.echo }); if (l.room) room(st, { size: l.size ?? 0.6, vol: l.room });
        for (let i = 0; i < out.L.length; i++) { out.L[i] += st.L[i] * l.vol; out.R[i] += st.R[i] * l.vol; }
      }
      return loop ? loudest(looped(out, seconds), peak) : finish(out, { peak, fade: 0.01, out: Math.min(2, tail * 0.7), warm: 1.5 });
    },
  };
}
