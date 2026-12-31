// Voices without a recording. A mouth is a buzzing sound (or breath) through three narrow filters: where they sit makes the vowel.
import { drive, echo, fall, filter, finish, mapped, mix, mono, noise, put, random, room, shaped, stage, tone } from "../../../../lib/sound.mjs";
import { command } from "../../../../lib/cli.mjs";
const VOWELS = { a: [800, 1200, 2600], e: [450, 2000, 2700], i: [300, 2300, 3000], o: [480, 850, 2500], u: [330, 700, 2400] }; // Hz of a grown person
const lerp = (a, b, k) => a + (b - a) * k;
// says: vowels one after another ("oa"). size: 1 a person, 0.7 a big monster, 1.5 something small.
export function voice(seconds, pitch, says, r, { size = 1, breath = 0.05, shake = 0, shape = "saw" } = {}) {
  const buzz = tone(seconds, (t) => pitch(t) * (1 + shake * Math.sin(38 * t + 3 * Math.sin(11 * t))), { shape }), air = noise(seconds, r), src = mapped(buzz, (v, t, i) => v * (1 - breath) + air[i] * breath);
  const at = (t, k) => { const x = Math.min(says.length - 1.001, (t / seconds) * says.length), i = Math.max(0, Math.floor(x)), next = Math.min(says.length - 1, i + 1); return lerp(VOWELS[says[i]][k], VOWELS[says[next]][k], Math.max(0, (x - i - 0.5) * 2)) * size; };
  return mix(...[1, 0.6, 0.3].map((vol, k) => [filter(src, "band", (t) => at(t, k), 7 + k * 3), vol]));
}
const LETTERS = "aeiou";
// Speech without words, as in many games: one short syllable for each letter, the mood in pitch and pace. Same text, same speech.
export function babble(text, { pitch = 220, pace = 0.075, size = 1.2, lively = 0.2, shape = "square", seed = 1 } = {}) {
  const r = random(seed), said = [...text.toLowerCase()], st = stage(said.length * pace + 0.4);
  said.forEach((c, i) => { if (!/[a-z0-9]/.test(c)) return; const end = i / said.length, up = text.trim().endsWith("?") ? 0.35 * end ** 3 : -0.12 * end, code = c.charCodeAt(0), f = pitch * (1 + lively * (((code * 7) % 11) / 5.5 - 1) + up); put(st, shaped(voice(pace * 1.25, () => f, LETTERS[code % 5], r, { size, shape }), { attack: 0.006, decay: 0.05, hold: 0.7, release: 0.02 }), i * pace); });
  return finish(st, { out: 0.03 });
}
const hall = (x, seconds, size, vol) => { const st = stage(seconds); put(st, x); return finish(room(st, { size, vol }), { out: 0.2 }); };

export const VOICES = {
  "robot-hello": (s) => { const r = random(s), x = voice(1.1, (t) => (t < 0.45 ? 110 : 138), "eou", r, { shape: "square" }); const st = stage(1.3); put(st, mapped(x, (v, t) => v * (0.55 + 0.45 * Math.sign(Math.sin(2 * Math.PI * 52 * t))))); return finish(echo(st, 0.011, { back: 0.55, vol: 0.7 }), { out: 0.1 }); },
  "robot-yes": (s) => { random(s); return mono(mix([shaped(tone(0.11, 740, { shape: "square" }), {}), 0.8], [shaped(tone(0.19, 1110, { shape: "square" }), {}), 0.8, 0.12])); },
  "robot-no": (s) => { random(s); return mono(mix([shaped(tone(0.14, 330, { shape: "square" }), {}), 0.8], [shaped(tone(0.34, (t) => 262 - 160 * t, { shape: "square" }), {}), 0.8, 0.16])); },
  "small-friend": (s) => babble("hello there my friend", { pitch: 420, size: 1.5, seed: s }),
  "old-man": (s) => babble("come closer and listen", { pitch: 115, pace: 0.095, size: 0.95, lively: 0.12, shape: "saw", seed: s }),
  question: (s) => babble("do you know the way?", { pitch: 240, seed: s }),
  growl: (s) => { const r = random(s); return hall(drive(shaped(voice(1.3, (t) => 62 - 14 * t + 6 * Math.sin(5 * t), "uou", r, { size: 0.72, breath: 0.25, shake: 0.16 }), { attack: 0.18, hold: 0.9, release: 0.4 }), 4), 1.6, 0.4, 0.25); },
  roar: (s) => { const r = random(s), env = (x) => shaped(x, { attack: 0.12, decay: 0.7, hold: 0.7, release: 0.9 }); return hall(drive(mix([env(voice(2.1, (t) => 95 + 70 * Math.exp(-(((t - 0.45) / 0.35) ** 2)) - 18 * t, "oaao", r, { size: 0.66, breath: 0.35, shake: 0.2 })), 1], [env(voice(2.1, (t) => 47 + 32 * Math.exp(-(((t - 0.45) / 0.35) ** 2)) - 8 * t, "uoou", r, { size: 0.5, breath: 0.3, shake: 0.12 })), 0.8]), 5), 3, 0.9, 0.45); },
  "monster-hurt": (s) => { const r = random(s); return mono(drive(shaped(voice(0.42, (t) => 260 * Math.exp(-t * 2.6), "ae", r, { size: 0.8, breath: 0.2, shake: 0.12 }), { attack: 0.01, release: 0.2 }), 3.5), { out: 0.05 }); },
  "monster-dies": (s) => { const r = random(s); return hall(drive(shaped(voice(1.9, (t) => 210 * Math.exp(-t * 0.95) + 5 * Math.sin(31 * t), "aou", r, { size: 0.75, breath: 0.35, shake: 0.14 }), { attack: 0.03, decay: 0.9, hold: 0.45, release: 0.8 }), 3.5), 2.6, 0.7, 0.4); },
  ghost: (s) => { const r = random(s); return hall(shaped(voice(2.6, (t) => 330 + 120 * Math.sin(1.9 * t) + 9 * Math.sin(33 * t), "uou", r, { breath: 0.12, shape: "triangle" }), { attack: 0.6, hold: 1, release: 1 }), 3.8, 1, 1.1); },
  slime: (s) => { const r = random(s); return mono(mix(...Array.from({ length: 6 }, (_, i) => { const f = 160 + r() * 260; return [fall(tone(0.13, (t) => f + 900 * t), 14), 0.8, i * 0.07 + r() * 0.03]; }))); },
};
command(import.meta.url, VOICES);
