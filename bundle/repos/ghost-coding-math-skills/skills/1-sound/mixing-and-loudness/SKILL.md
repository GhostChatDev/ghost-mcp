---
name: mixing-and-loudness
description: "Makes a folder of sounds fit together: measures loudness as broadcasters do (LUFS), sets steps, blows, voices, music and explosions to the right level, and lets the music step back when someone speaks. Use when sounds are too loud or too soft, before a release, for \"mix the audio\", \"normalize\", or a voice nobody can hear."
---
# Mixing and loudness

**Needs:** Node 20 or newer, nothing to install. Copy the script together with `lib/sound.mjs` and `lib/cli.mjs` of this repository and keep the folders as they are.

```bash
node skills/1-sound/mixing-and-loudness/scripts/levels.mjs measure sounds/        # what fits, what is too loud
node skills/1-sound/mixing-and-loudness/scripts/levels.mjs fit sounds/ ready/     # a new folder, the first one stays
node skills/1-sound/mixing-and-loudness/scripts/levels.mjs demo out/              # hear how music makes room
```

It goes by the file's name (`PLAN` at the top of the script). Name files by what they are: `step-stone-2.wav`, `music-boss.wav`.

| Kind | LUFS | Why |
|---|---|---|
| explosions, roars | -13 | rare, and meant to shake you |
| voices | -17 | must always be understood |
| blows, shots, coins | -18 | the game itself |
| music | -20 | under everything |
| steps, clicks | -26 | heard a thousand times |
| places | -28 | missed only when they stop |

For a video to upload: mix everything first, then the whole film to about -14.

## Do it

1. `measure`, then `fit` into a new folder. Listen to the loudest minute of the game, not to single files.
2. **Too much at once?** Turn down, never up. At most 8 sounds at a time, of the same kind at most 3: the oldest one ends.
3. **Voice or big blow over music:** `duck(music, over)`. In Godot a compressor on the music bus with the voice bus as sidechain does the same live.
4. **Three knobs for people:** sounds, music, all. Saved, and 0 is really silent.
5. Try it on a phone speaker, then with headphones.

**Proven:** the numbers of `measure` were compared with ffmpeg's `ebur128` on six files and were equal to one decimal. It reads and writes 16 bit WAV at 44,100 Hz; other files: `ffmpeg -i in.mp3 -ar 44100 -c:a pcm_s16le out.wav`.
