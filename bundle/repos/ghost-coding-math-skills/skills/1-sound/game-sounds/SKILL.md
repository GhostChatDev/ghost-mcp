---
name: game-sounds
description: "Makes game sound effects from numbers alone, as WAV files: swords, guns, lasers, coins, chests, steps on grass, stone and wood, jumps, dashes, hits, explosions, menu clicks and wins. Free, no recordings, no licences. Use when a game or app needs sound effects, or when someone says \"make a sound for\", \"add sfx\", \"rusty sword sound\"."
---
# Game sounds

**Needs:** Node 20 or newer, nothing to install. Copy the script together with `lib/sound.mjs` and `lib/cli.mjs` of this repository and keep the folders as they are.

```bash
node skills/1-sound/game-sounds/scripts/sounds.mjs list
node skills/1-sound/game-sounds/scripts/sounds.mjs make sword-heavy sword.wav 3   # 3 is the seed: another number, a slightly different sword
node skills/1-sound/game-sounds/scripts/sounds.mjs all sounds/
node skills/1-sound/game-sounds/scripts/sounds.mjs check                          # none silent, broken, clicking or double
```

## Do it

1. **Write the list first.** Go through one minute of the game and note every moment that deserves a sound: what, how heavy, how often.
2. **Take the nearest one** and make 4 seeds of everything heard often (steps, blows, shots). The game picks one at random and never the same twice running.
3. **Change it by its parts.** Nearly every sound is three layers. Say which one is wrong, change only that one:

| Layer | What it is | Turn this |
|---|---|---|
| the knock | 5 to 30 ms of noise, says "it happened now" | `fall(noise, 60)`: a bigger number is shorter and harder |
| the body | a low tone that slides down, says how heavy | `thud(seconds, from, to, speed)`: 45 to 60 Hz is heavy, 150 light |
| the tail | ringing metal, room or crackle, says of what and where | `ring(...)`, `room(st, { size })` |

4. **A new one in five lines:** a wooden box that breaks.

```js
"box-break": (s) => { const r = random(s); return mono(mix(
  [fall(filter(noise(0.05, r), "high", 2000), 70), 1.2],                                    // the knock
  [thud(0.25, 220, 80, 16), 1],                                                             // the body
  ...Array.from({ length: 7 }, () => [fall(tone(0.12, 300 + r() * 900), 34), 0.4, 0.03 + r() * 0.25]))); }, // splinters fall
```

5. **Fit the volumes** with the skill `mixing-and-loudness`, then put them in: web `new Audio("sword.wav").play()`, for quick ones the Web Audio API with `decodeAudioData` once at the start; Godot: `AudioStreamPlayer`, and `AudioStreamRandomizer` for the seeds.

## What makes it good

- Metal is several tones that do NOT fit together (1, 1.41, 1.93, 2.76). Tones that fit together sound like a bell or a tune: right for coins and wins.
- Heavier means lower, longer and a little later: the blow at 0.24 s in `sword-heavy`, at 0.10 s in `sword-light`.
- The sound starts on the picture where it hits, never before. In a slow game 30 ms late is still fine, early never.
- Quiet things stay quiet. A step as loud as a sword makes every fight small.

**Not proven:** the numbers are checked (loudness, clicks, seeds), the taste is not. Listen to each on a phone speaker, where everything under about 200 Hz is gone: if the blow vanishes there, add more knock.
