---
name: animejs-motion
description: "Builds sequences in a web page with one timeline: a line that draws itself, letters that rise one by one, a title. Use when someone wants an animated logo or title in the browser, drawn lines or icons, text that comes in letter by letter, many things in turn, or an intro of several steps that stay in time. Uses the free library Anime.js, with a tested page to copy that can also be filmed."
license: MIT
---
# Sequences with Anime.js

You end with one web page in which several moves follow each other on one clock: it plays, can be skipped, stands still for people who asked for less motion, and can be saved as a video.

Take something simpler if you can: one hover or fade is plain CSS; menus and pages in React are `motion-ui`; whole videos with captions are `explainer-video-by-code`.

## Do it

1. **Write the table of times first**, as in `motion-basics`: what, from, to, why. For the example: line 200 to 1300, letters 900 to 1800, small line 1900, steam 2100 to 3500, rest until 4600. The next thing starts while the last one still moves.
2. **Start from the example** `scripts/line-title.html`. Copy it into an empty folder and lay the library beside it:

```
npm install animejs@5.1.0
cp node_modules/animejs/dist/bundles/anime.umd.min.js .      # then open the page
```
   In a project with a build step: `import { animate, createTimeline, stagger, splitText, svg } from 'animejs'`.
3. **Know the five words** (all times are milliseconds):

```js
const tl = createTimeline({ autoplay: false })
tl.add('.card', { opacity: [0, 1], y: [14, 0], duration: 280, ease: 'out(4)' }, 0)     // from, to; the last number is the place in time
  .add('.row',  { opacity: [0, 1], duration: 250, delay: stagger(40) }, 200)           // one after another, 40 ms apart
  .add(svg.createDrawable('.line'), { draw: ['0 0', '0 1'], duration: 1100, ease: 'inOut(3)' }, 400)   // draws like a pen
tl.play()                                                                               // also pause(), seek(ms), revert()
```
   Letters: `splitText('h1 span', { chars: true }).chars` gives them as a list for `.add()`.
4. **Curves**: `out(4)` for things that arrive, `in(3)` for things that leave, `inOut(3)` for a drawn line and things that travel, `linear` for fading. Nothing bounces that is bigger than a thumb.
5. **Lines that draw themselves.** The drawing must be a line, not a filled shape: in SVG `fill: none` and a `stroke`. One path with several pieces draws them all at once; make separate paths if they should come in turn. 0.8 to 1.4 s for a whole picture. Good subjects: a kettle, a bridge, a signature, a route, a plant that grows. `['0 0', '0 1', '1 1']` draws a line and lets it leave at the other end: steam, a shooting star, a thought.
6. **The page is finished without the script.** The CSS shows the end; only the script hides and moves. So nobody sees an empty page if it fails.
7. **Less motion and skipping**: if `prefers-reduced-motion` is set, `tl.seek(tl.duration)` at once. Else one tap or key does the same. Nobody waits for an intro twice.
8. **For readers with a screen reader**: the full words in `aria-label` on the heading, the split letters inside with `aria-hidden="true"`. Split a text once; `revert()` when the page part goes away.
9. **Save it as video**: the page offers `window.film` with `seek`, so the tool of `titles-and-text-motion` films it:
   `node film.mjs sheet line-title.html look.png`, then `node film.mjs film line-title.html title.mp4 --size 1920x1080`. No chance (`random`) in it, or each picture differs.

### Words to copy for whoever builds it

- `The name of my shop, "Second Thread", is sewn: one thread runs through all letters from left to right in 1.4 seconds, pulls tight, and the word gets 3 percent narrower. Then nothing moves. One tap skips it.`
- `A plant grows beside the heading while the page opens: the stem draws itself in 900 ms, each leaf unfolds 60 ms after the stem has passed it. Only once a visit. For people who asked for less motion it is simply there.`
- `Three steps of an instruction come in turn, each only after the arrow to it has been drawn. 1.2 seconds a step, 1 second of rest between them.`

No tools? Then the table of step 1 and these words are the work.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "I just want to read it" | an intro without a way out, or on each visit | skip with one tap, show it once |
| Nothing happens, an error in the console | code for version 3: `anime({...})`, `anime.timeline()` | `animate()`, `createTimeline()` |
| A step waits forever | times in seconds | milliseconds: `600`, not `0.6` |
| The line is there from the start | a filled shape, or the path has no stroke | `fill: none`, `stroke`, then `createDrawable` |
| Letters break in the middle of a word | each letter is a box of its own | split `words` too, or keep the title on one line |
| Stutters on a phone | width, height, top or blur is animated | `x`, `y`, `scale`, `opacity`, drawn lines |
| Everything drips in slowly | 80 letters times 40 ms | all of a group inside 400 to 900 ms, else whole words |

## Look

Make the sheet of 16 pictures. Look for: a picture in which only half the line is there, letters in different heights, one second of rest at the end, and nothing hidden that should be seen. Then switch on less motion and load it again: the finished page, at once.
Score: the drawing means something 3, order and rest 3, can be skipped and works without motion 2, words can be read 2. A 10: people load it again to see it draw. Mend the lowest first, then look again.

## Works well with

`motion-basics` (times, weight), `titles-and-text-motion` (what to write, filming), `logo-motion-and-loops` (ideas for shops), `motion-for-apps-and-sites`, `motion-ui`, `frontend-design`.

Always: a logo only with its owner's yes, no more than 3 flashes in one second. Anime.js has the MIT licence: keep its notice with the file.

Tried here in December 2026: animejs 5.1.0 in Chromium: the example page, filmed as a sheet, the same picture for the same second.
Not tried: scroll and drag functions of the library, Safari, Firefox, a real phone.
