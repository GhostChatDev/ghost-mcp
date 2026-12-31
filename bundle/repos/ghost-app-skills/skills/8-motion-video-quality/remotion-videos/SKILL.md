---
name: remotion-videos
description: "Make videos from code with React and Remotion: product clips, ads, stories for phones, a year or week in review, one video per customer. Use when someone says make a video, a promo clip, an animated ad, an explainer, captions on a video, a video from our data, or render an mp4. Covers timing in frames, springs, sound, captions, props, rendering, the Player in a site, the licence, and a free way without Remotion."
---

# Videos with Remotion

At the end there is an mp4 made from code and data, with sound that fits the pictures, and a second one made from different data to prove that it holds.
You have looked at it as a sheet of pictures, not only at the code.

## Do it

1. **The licence first, before any work.** Remotion is not plain open source. It is free, also for paid work, for single people, for companies of up to 3 employees, for non-profits, and for trying it out. Bigger companies need a paid licence. That is what LICENSE.md in version 4.0.551 says; it announces changes for version 5. Tell the person this in one sentence and have them read [remotion.dev/license](https://www.remotion.dev/license) before they earn money with it. If it does not fit, use the free way below.
2. **Write the plan in five lines** and show it: who watches and where (phone story 1080 x 1920, site 1920 x 1080, square 1080 x 1080), what they know at the end, the one thing to do, the scenes with seconds, the sound. 10 to 20 seconds are enough for most. The strongest fact stands in the first second.
3. **Start from the tried project** in [references/starter](references/starter). It is a week in review for an invented garden app:
   ```bash
   cp -r references/starter my-video && cd my-video && npm install
   node make-sound.mjs            # music and drops, made from numbers, no licence question
   npx remotion studio src/index.ts     # look and scrub in the browser
   node render.mjs one            # out/WeekRecap.mp4
   ```
   All `remotion` and `@remotion/*` packages must have exactly the same version. Look it up: `npm view remotion version`.
4. **Know the four words.** A *composition* is one video: name, size, frames a second, length in frames. A *component* draws one frame. `useCurrentFrame()` says which. A *sequence* moves a part to its place in time and starts its frame count at 0.
   ```tsx
   const Hello = () => {
     const frame = useCurrentFrame();                                   // 0, 1, 2 ... inside this sequence
     const { fps } = useVideoConfig();
     const land = spring({ frame, fps, config: { stiffness: 170, damping: 19, mass: 1 } });   // 0 to 1, has weight
     const fade = interpolate(frame, [70, 80], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
     return <h1 style={{ transform: `translateY(${(1 - land) * 200}px)`, opacity: fade }}>Thursday was dry</h1>;
   };
   // <Sequence from={30} durationInFrames={80}><Hello /></Sequence>
   ```
   Without `clamp` the value runs on past the end: 1, 0, -1, -2.
5. **Everything comes from the frame number.** No CSS `transition` or `animation`, no `setTimeout`, no `Date.now()`, no `Math.random()`: frames are drawn by several tabs in any order, so those flicker. Chance comes from Remotion's `random("name")`.
6. **All times in one place**, in frames, and tied to the music: at 30 frames a second and 100 beats a minute one beat is 18 frames. `plan()` in `src/data.ts` gives every scene its start and length and grows with the data; `calculateMetadata` hands the total to Remotion.
7. **Good timing in numbers** (30 frames a second): a line of text comes in 12 to 18 frames, fast first and soft at the end. Things in a list follow each other after 6 to 9 frames, one per beat for names. What must be read stands still for 0.3 s per word, 1.2 s at least. A change of scene takes 15 to 25 frames, and something carries over: here the water rises over the title and sinks into the earth of the next scene. The last picture stands 1.5 to 2.5 s.
8. **Letters**: load the font file with `loadFont` from `@remotion/fonts`, so that the render waits for it. A font that is only on your machine is missing on the server. The two files in `src/look.ts` have the letters of Łukasz and Ayşe, but no Greek, Cyrillic or Arabic ones: take another font for those. `fit()` there counts letters to choose the size; after a change of font try a name of only W. On a 1080 wide phone video no text under 44 px, headlines 110 px and more. Keep words out of the top 220 and the bottom 340 px, where phone apps put their buttons.
9. **Sound**: `<Audio>` from `@remotion/media`, files in `public/`, `staticFile("music.wav")`. Volume can be a function of the frame, for the fade at the end. With a voice, music goes down to 0.25. Use only music you may use. Aim for -14 to -18 LUFS and 1 dB free at the top.
10. **Captions**: many people watch without sound. `@remotion/captions` (MIT) turns words with times into short pages, see `src/Captions.tsx`. The times come from a tool that writes down speech, or from an `.srt` file with `parseSrt`. Read names and numbers through yourself.
11. **Data as props, checked.** Write a zod schema with limits (`max(28)` letters for a name). Version 4 only *warns* when data does not fit and renders on, so call `recapSchema.parse(props)` in `calculateMetadata`, as the starter does. Then try three sets: normal, longest names with biggest numbers, and nearly empty.
12. **One video per customer**: `node render.mjs all` reads `customers.json`, builds the bundle once, renders one after the other, and leaves out broken entries with the reason for each (exit code 1 at the end). Never put a customer's text into a file name or a command; the script allows only `a-z`, `0-9` and `-`. Render in a background job, never inside a web request (`jobs-webhooks-and-emails`), and give each person only a link to their own file.
13. **A picture for the preview**: `node render.mjs still` renders frame 48. Set it as the cover where you upload.
14. **In a site**: if people only watch, put the mp4 in a `<video>` with a poster. If the data changes while they look, use the Player, see `src/InSite.tsx`. Let it start by a press. If it must start by itself, then without sound, and not for people with `prefers-reduced-motion: reduce`: they get the poster. `acknowledgeRemotionLicense` in that file only hides a reminder in the console; it stands for having done step 1. In Next.js that file needs `"use client"`; if the build still complains, load it only in the browser with `next/dynamic` and `ssr: false`.
15. **On a server**: `BROWSER=/path/to/chrome-headless-shell node render.mjs one` uses a browser that is there. Without it Remotion downloads one. Count on 300 MB of memory for each `CORES`.

### The free way, without Remotion

One HTML file, photographed picture by picture with Playwright and put together by ffmpeg. Good for clips up to about 20 seconds. You give up the studio, the Player and ready parts.

```bash
node scripts/film-page.mjs demo /tmp/clip          # writes dry-bed.html and dry-bed.mp4: start from this page
node scripts/film-page.mjs film clip.html clip.mp4 --seconds 6 --size 1080x1920 --sound music.wav
```

The page moves with CSS animations, or with its own `window.show(seconds)` that draws that moment. The sound fades out at the end by itself.

## Good and bad: what makes a video look cheap

| What people notice | Why | Mend it |
|---|---|---|
| Looks like slides | Every scene: text fades in, waits, fades out | Let one thing of the scene lead into the next |
| Everything floats | The same soft fade on all parts, no weight | Springs for things, a quick line for text, and stillness between |
| Wobbles like jelly | Damping too low everywhere | Damping 18 or more at stiffness 170; let only one thing swing |
| Nobody can follow | Three things move at once | One move at a time, the next one 6 frames later |
| Generic | Purple glow, particles, stock music, a logo first | Colors and shapes from the thing itself, the fact first |
| Music and picture don't meet | Cuts at any time | Put the changes on the beat |
| Falls apart with real names | Only tried with "Anna" and 42 | Step 11: long, big, empty |
| Flicker or jumps | Time from the clock or from chance | Step 5 |
| Pale colors, black in some players | `yuvj420p` or `yuv444p` | `colorSpace: "bt709"` in `renderMedia`, as in `render.mjs` |

## Look

```bash
node scripts/check-video.mjs look out/WeekRecap.mp4 /tmp/look --seconds 14.4
```

It finds an empty first picture, a flat color for over half a second, standstill for over 3 seconds, a last picture that goes too soon, silence, clipping and wrong colors, and writes a sheet of 24 pictures.

1. Open the sheet. Cover all but one picture: is it a good poster by itself? Can you say what the video is about from the first two?
2. Take one picture at 390 pixels wide, the size of a phone: `ffmpeg -ss 2 -i out/WeekRecap.mp4 -frames:v 1 -vf scale=390:-1 phone.png`. Every word readable?
3. Do the same with the video of the most difficult customer. In our tries it showed plants growing out of their beds, a name of wide letters cut off at the edge, and "still needs somebody" without a day.
4. Ask a person to watch it with sound. A script can't hear whether music is nice.
5. Points out of 10. **10**: the fact comes in the first second, each change is led by something in the picture, all can be read without sound, nothing breaks with long data. **7**: clean but could be for any product. **4**: moving slides. Mend the weakest scene first, render again, look again.

## Works well with

`frontend-design` (colors and shapes), `motion-kit` (movement in the app itself), `landing-page-that-sells` (where the clip stands), `fast-pages` (a video that does not slow the page), `jobs-webhooks-and-emails` (rendering for many), `break-ui` (difficult data).

Tried in December 2026 with Remotion 4.0.551, React 19.3.1, zod 4.6.7, TypeScript 7.1.2, Node 22.24, on Linux with 4 busy cores: the 3-second composition in 12 to 20 s, the whole video of 14.4 s in 34 to 65 s, two customers, difficult data and broken entries, a still, the command line renderer, the Player in a page at 390 px, and both scripts.
Not tried: the studio by hand, a real voice, Remotion Lambda, the Player inside Next.js, Mac and Windows.
