---
name: explainer-video-by-code
description: "Make an explainer video with code alone: drawn shapes, words and captions that move, saved as an MP4 file. Use when someone wants an animated video that explains how something works, a moving diagram, a video from a script or a voice recording, or exact text and arrows that a picture or video model gets wrong. One web page is filmed picture by picture; no paid service."
---
# Explainer video by code

At the end you have `video.mp4` with sound and captions, `captions.srt`, and `video.html`, one file that plays the same thing in any
browser. All text is sharp, all arrows point where you say, and changing one word costs a minute.

Take it for: how a thing works, steps, diagrams, comparisons. Not for faces, places and real materials: that is `video-shot-prompts`,
or `ghost-cinematics` for short three-dimensional scenes. Both can be one scene in the middle of this.

## Do it

1. **Script first.** Take the table of `explainer-script`: each row is one scene. No script, no drawing.
2. **Voice next, because the voice sets the time.** One sound file for each scene (`s1.wav`, `s2.wav`), see `voice-over-and-captions`. The film tool
   measures each file and makes the scene as long as the voice plus 0.35 s of breath. No voice yet: it counts 145 words a minute.
3. **Choose three colours that mean something**, and keep them. In the example coral is "loud", dark blue is "quiet", white is "what the
   headphones do". When the colour of the whole ground changes, the viewer feels the turn before the voice says it.
4. **Write `video.json`.** Things live on one long timeline, not on slides: a wave from scene 1 may still be there in scene 3. Times are
   written from the start of a scene (`"s2+0.5"` = half a second into scene 2), so nothing breaks when the voice gets longer.
   ```json
   {"size": [1280, 720], "fps": 30, "ground": [["s2-0.3", "#d9401f"], ["s2+0.3", "#14213d"]], "captionInk": "#ffffff",
    "scenes": [{"voice": "s1.wav", "say": "A kettle boils at one hundred degrees."},
               {"voice": "s2.wav", "say": "On a high mountain, at eighty-five."}],
    "items": [
     {"kind": "path", "stroke": "#ffffff", "stroke-width": 14, "d": "M180 600L640 120L1100 600", "draw": [["s2", 0], ["s2+0.9", 1]]},
     {"kind": "count", "x": 640, "y": 440, "font-size": 150, "font-weight": 800, "fill": "#ffffff", "after": "°",
      "value": [["s1", 20], ["s1+1.5", 100, "out"], ["s2+0.4", 100], ["s2+1.6", 85]]}]}
   ```
   | Kind | Own values | For |
   |---|---|---|
   | `text`, `count` | text; value, digits, before, after | names, numbers that run |
   | `circle`, `rect` | radius; w, h, round | dots, boxes, bars, a ground that opens like an iris |
   | `path` | d (as in SVG); `draw` 0 to 1 draws it like a pen | arrows, outlines, faces, routes |
   | `wave` | w, amp, length, speed, from, to | sound, light, water, a string |

   Everything can have x, y, scale, turn, show (0 to 1), fill, stroke and any other SVG value. Every value is a number or a list of keys
   `[time, value, how it arrives]` with `inout` (used if you say nothing), `out` for things that come in, `in` for things that leave, `back` for a small
   bounce, `lin` for things that turn or flow, `hold` for a jump. Before the first key and after the last one the value stands still, so a thing that waits needs
   two keys with the same value: `[["s1", 1], ["s3", 1], ["s3+0.3", 0]]`. Later items lie on top. The rest is SVG: a new kind is one line in
   `KINDS` in `player.html`.
5. **Move with sense.** Something comes in 0.1 to 0.3 s BEFORE its word is spoken. In: 0.4 to 0.6 s. Out: 0.2 to 0.3 s. One thing moves at a time, the rest
   waits. After the most important moment, 1 second of rest. Between scenes, let one thing stay and become the next thing.
6. **Look at single pictures while you build**, that takes 2 seconds: `node scripts/film.mjs video.json OUT --at 1.2,4,9.5`
7. **Film it:** `node scripts/film.mjs video.json OUT`. Try the whole way first with `node scripts/film.mjs demo OUT` (12 seconds: how headphones make a
   plane quiet, `references/noise-cancelling.json`). If playwright is installed globally, write `NODE_PATH="$(npm root -g)"` in front.
8. **The one law: a picture depends on `t` and on nothing else.** No `Date`, no `requestAnimationFrame`, no `Math.random`, no CSS animation or
   transition, no "add a little to where it was". Chance comes from a number made from the item's place, such as `Math.abs(Math.sin(i * 127.1) * 43758) % 1`.
   Then a slow computer makes the same film as a fast one. The film tool proves it: a second, fresh page is filmed backwards and compared.

Own page instead of the JSON: give it `window.seek(t)` and `window.FILM = {seconds, fps, size: [w, h]}` and call `film.mjs my-page.html OUT`.

Sizes: 1280x720 or 1920x1080 wide; 1080x1920 for phones, there keep words 13 % away from the top and 22 % from the bottom (`captionBottom` 22), and
nothing under 48 px. Captions 5 % of the shorter side or more (`captionSize`), at most 44 letters at a time (`captionLetters`), on a phone that makes two lines. `"sound"` is music or noise under the voice, `"soundVolume"` 0.1 to 0.2 under speech.

No tools at hand? Then write the JSON or the table of keys (what, from second, to second, where to) and give it to the person: any animation
program can follow it.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| It looks like slides | everything goes at each cut | carry one thing over, let the ground change behind it |
| "Too much at once" | three things move together | start them 0.3 s apart, or drop two |
| The picture limps after the voice | things come in on the word | start 0.2 s before the word |
| It jerks or runs at the wrong speed | the page uses the real clock | only `seek(t)`; the check names the seconds that differ |
| Nobody can read it on a phone | small text, or text on captions | 48 px and up; the tool prints LOOK when words leave the picture or lie on the captions |
| Words are in another font on the server | the font is not there | name a font file with `@font-face` in `player.html`, or accept the fallback and look again |
| Clean, but cold | nothing in it reacts | give it a face or a hand: in the example, the head frowns until the white wave arrives |

## Look

Open `sheet.png` (12 pictures over the whole length). Then five single pictures at full size: 0.5 s in, each turn, the last second. Ask: can I tell the story
from the 12 pictures without sound? Is something cut off? Is there a picture where nothing is new for more than 5 seconds? Then listen once
with eyes shut, and watch once without sound.
Score: story clear without sound 3, things arrive with the voice 2, nothing overlaps or is cut 2, colours mean something 1, one moment people will tell
others about 2. A 10 has all of them; under 8, mend the weakest and film again.

## Works well with

`explainer-script` (before), `voice-over-and-captions` and `sound-effects-and-mix` (sound), `motion-basics` and `titles-and-text-motion` (how things
move), `coding-lesson-video`, `charts-and-maps-that-move`, `picture-to-video` (a real picture inside), `one-look-for-a-whole-project`,
`ghost-cinematics`, `frontend-design` when the page itself goes on a website.

Always: a real person's voice, face or name only with their yes; brands and logos only with the owner's right; nothing sexual, nothing unfit with
children in it; if the voice is made by AI and the law or the place asks for it, write it under the video.

Tried: Node 22, playwright with its Chromium, ffmpeg 6.1, Linux: the 12 second example (360 pictures, 27 to 40 s to film on a busy machine), a tall one with two
sound files, and a page with a real clock, which is refused. Not tried: a real spoken voice (tones stood in for it), Windows, macOS.
