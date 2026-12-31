---
name: video-from-code
description: "Makes short MP4 videos drawn by code alone: a title intro, a moving bar chart or floating shapes, with music if you give a WAV. No video model, free. Use when someone wants a small intro, a chart that moves or a background loop without paying for a video model."
---
# Video from code

**Needs:** Node 20 or newer and ffmpeg (free). Copy the script with `lib/sound.mjs` and keep the folders.

```bash
node skills/4-video/video-from-code/scripts/video.mjs make title intro.mp4 4 "Cave Run"
node skills/4-video/video-from-code/scripts/video.mjs check
```

From code: `render("bars", "out.mp4", { values: [3, 7, 5], title: "SALES", seconds: 5, audio: "menu.wav" })`.
It never writes over a file that is there.

## Do it

1. Keep it short: 3 to 6 seconds for an intro.
2. Music: make a WAV with `music-from-code` and pass it as `audio`.
3. Watch it once with sound and once without before you give it to anyone.

**Not proven:** 640 x 360 and a small built-in letter set (A to Z, numbers, `! ? . -`). For longer or richer videos use Remotion or the video skills.
