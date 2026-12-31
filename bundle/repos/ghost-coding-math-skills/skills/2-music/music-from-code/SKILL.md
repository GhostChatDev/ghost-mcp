---
name: music-from-code
description: "Makes game and app music from numbers alone, as WAV files: a calm menu loop, a fast battle loop, a quiet exploring loop and a victory jingle. Free, no recordings, no licences. Use when a game, app or video needs background music, or when someone says \"make music for my game\", \"a song for the menu\", \"battle music\"."
---
# Music from code

**Needs:** Node 20 or newer, nothing to install. Copy the script with the `lib/` folder and keep the folders as they are.

```bash
node skills/2-music/music-from-code/scripts/music.mjs list
node skills/2-music/music-from-code/scripts/music.mjs make battle battle.wav 7   # 7 is the seed: another number, another tune
node skills/2-music/music-from-code/scripts/music.mjs check
```

`menu`, `battle` and `explore` are loops without a seam. `victory` is played once.

## Do it

1. Pick the piece nearest to the moment and try five seeds. Keep the one whose tune you can hum.
2. To change it, edit its line in the script: `bpm` speed, `key` and `scale` mood (`major` bright, `minor` serious, `dorian` in between),
   `row` the chords (`lib/music.mjs`, `ROWS`), `tune` the instrument (`lib/instruments.mjs`), `drums` 16 letters for one bar.
3. Fit it to the sound effects with `mixing-and-loudness`: music sits well under the effects.

**Not proven:** the numbers are checked (loudness, clicks, seeds). Whether a tune is good is for ears to say. Never copy a known tune.
