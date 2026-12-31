// Music and effects for a browser game: unlock on the first press, cross-fade, two volumes and a mute that stay, quiet in a hidden tab. No library.
//   const sound = mixer({ music: { town: "town.ogg", cave: "cave.ogg" }, effects: { coin: "coin.wav" } });
//   for (const press of ["pointerdown", "pointerup", "keydown"]) addEventListener(press, sound.unlock);   // a finger only counts when it lifts
//   sound.music("town");  sound.music("cave", 2);  sound.effect("coin");  sound.set({ music: 0.4 });  sound.set({ mute: true });
// A file may also be an AudioBuffer. A file that does not load is told once in the console, and the game goes on without it.
// Looping without a gap: .ogg, .opus or .wav. An .mp3 has silence at both ends, one hears it at every turn.
const shelf = () => { try { return globalThis.localStorage; } catch { return null; } }; // where storage is forbidden even looking at it throws
export function mixer({ music = {}, effects = {} }, { key = "sound", store = shelf(), Context = globalThis.AudioContext, page = globalThis.document } = {}) {
  const kept = { music: 0.6, effects: 0.8, mute: false }; try { Object.assign(kept, JSON.parse(store.getItem(key))); } catch { /* first visit or a private window */ }
  let ctx, all, bus = {}, now = null, want = null; const loads = new Map(), live = new Map(), told = new Set();
  const level = (g, v, s = 0.03) => { const t = ctx.currentTime; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(v, t, s / 3); }; // never jump: a jump clicks
  const apply = () => { if (!ctx) return; level(all, kept.mute ? 0 : 1); for (const b of ["music", "effects"]) level(bus[b], kept[b] ** 2); }; // squared: half on the slider sounds like half
  const load = (file) => { if (!loads.has(file)) loads.set(file, typeof file !== "string" ? Promise.resolve(file) : fetch(file).then((r) => { if (!r.ok) throw new Error(`${r.status}`); return r.arrayBuffer(); }).then((b) => ctx.decodeAudioData(b)).catch((e) => { if (!told.has(file)) console.warn(`No sound from ${file}: ${e.message}`); told.add(file); return null; })); return loads.get(file); };
  const start = async (name, fade) => {
    const buffer = name && await load(music[name]); if (want !== name || (name && now?.name === name)) return; // it plays already, or another track was asked for while this one loaded
    const old = now; now = null; if (old) { level(old.gain, 0, fade); old.source.stop(ctx.currentTime + fade + 0.1); }
    if (!buffer) return; const source = ctx.createBufferSource(), gain = ctx.createGain(); source.buffer = buffer; source.loop = true; gain.gain.value = 0; source.connect(gain).connect(bus.music); source.start(); level(gain, 1, fade); now = { name, source, gain };
  };
  const self = {
    /** Give it to the first press. Browsers let no sound out before one. */
    unlock() {
      if (!ctx) { ctx = new Context(); all = ctx.createGain(); all.connect(ctx.destination); for (const b of ["music", "effects"]) { bus[b] = ctx.createGain(); bus[b].connect(all); } all.gain.value = kept.mute ? 0 : 1; bus.music.gain.value = kept.music ** 2; bus.effects.gain.value = kept.effects ** 2; for (const f of Object.values(effects)) load(f); if (want) start(want, 0.5); page?.addEventListener("visibilitychange", () => (page.hidden ? ctx.suspend() : ctx.resume())); }
      if (ctx.state === "suspended" && !page?.hidden) ctx.resume();
    },
    /** The same name again changes nothing, so every scene may ask for its music. music(null) fades out. */
    music(name, fade = 1) { if (name && !music[name]) throw new Error(`no music "${name}"`); if (want === name) return; want = name; if (ctx) start(name, fade); },
    async effect(name, { pitch = 1, most = 4 } = {}) {
      if (!effects[name]) throw new Error(`no effect "${name}"`); if (!ctx || ctx.state !== "running" || (live.get(name) || 0) >= most) return false; live.set(name, (live.get(name) || 0) + 1);
      const buffer = await load(effects[name]); if (!buffer) { live.set(name, live.get(name) - 1); return false; } const s = ctx.createBufferSource(); s.buffer = buffer; s.playbackRate.value = pitch; s.connect(bus.effects); s.onended = () => live.set(name, live.get(name) - 1); s.start(); return true;
    },
    set(change) { for (const [k, v] of Object.entries(change)) { if (!(k in kept)) throw new Error(`no setting "${k}"`); kept[k] = k === "mute" ? !!v : Math.min(1, Math.max(0, v)); } apply(); try { store.setItem(key, JSON.stringify(kept)); } catch { /* private window */ } },
    get settings() { return { ...kept }; }, get playing() { return now?.name ?? null; }, get context() { return ctx; }, get out() { return all; },
  };
  return self;
}
