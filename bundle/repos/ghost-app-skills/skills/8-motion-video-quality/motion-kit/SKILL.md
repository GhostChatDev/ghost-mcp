---
name: motion-kit
description: "Ready motions for apps and sites in one CSS file and one small script: press, lists, sheet from below, dialog, page change, counting numbers, skeleton, toast, swipe away, success, error shake. Use when someone says make it feel smooth, add animations, it feels stiff, cheap or slow, make it like a real app, or it stutters. Has springs as numbers, respects less motion, and says when to take Motion or Anime.js."
---

# Motion kit

At the end the app answers every touch within a tenth of a second, things come from where they belong, and nothing stutters.
You have looked at every motion as a row of pictures at 390 pixels, and the app works the same for people who asked for less motion.

## Do it

1. **See all twelve first.**
   ```bash
   node scripts/check-motion.mjs demo /tmp/motion       # films them, tries every hand movement
   cd /tmp/motion && python3 -m http.server 8080        # then open localhost:8080. A double click on the file does not work, modules need a server
   ```
2. **Take two files**: [references/motion-kit.css](references/motion-kit.css) and [references/motion-kit.js](references/motion-kit.js), about 7 kB together when packed. They bring movement, no colors and no letters: give `.m-sheet`, `.m-dialog` and `.m-toast` a background and some padding, or the text lies on what is behind it. [references/demo.html](references/demo.html) is an invented bike repair shop that uses all of it: copy how things are wired, not how it looks.
3. **Decide what may move.** Movement answers one of three questions: did it hear me (press, shake), where did it come from or go (sheet, page, row), is it still working (skeleton). Anything else stays still. One lively thing on a screen, not five.
4. **Put them in**, from the top of this table down. The first four change most.

   | Motion | How | Time |
   |---|---|---|
   | 1 press | `class="m-press"` | 90 ms down, 160 back |
   | 2 appear | `class="m-appear"` | 240 ms, 14 px |
   | 3 list | `class="m-list"` on the parent, 35 ms from row to row, at most 8 rows wait. Changes: `moveList(ul, () => row.remove())` | 345, 301 ms |
   | 4 sheet | `<dialog class="m-sheet">` with a `.m-grip`: `openSheet(d)`, `close(d)` | 389 in, 200 out |
   | 5 dialog | `<dialog class="m-dialog">`: `openDialog(d)`, `close(d)` | 389 in, 140 out |
   | 6 page | `changePage(() => render())`, going back `{ back: true }` | 320 ms |
   | 7 number | `count(el, 200, { show: (n) => "€" + Math.round(n) })`, the first number stands in `data-value="184"` | 700 ms |
   | 8 skeleton | `whenSlow(promise, showBlocks)`, blocks with `m-skeleton` | only after 200 ms, then 400 at least |
   | 9 toast | `toast("Rosa: done", { action: "Undo", onAction })` | stays 3.5 s, with a button 6 s |
   | 10 swipe away | `swipeAway(row, () => remove(row))` | keeps the speed of the finger |
   | 11 success | `<span class="m-success" role="img" aria-label="Saved"><i></i><i></i></span>` | 641 ms |
   | 12 error | `shake(input)` | 380 ms |

5. **The smallest whole example:**
   ```html
   <!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Jobs</title>
   <link rel="stylesheet" href="motion-kit.css">
   <style>                                             /* the kit brings no looks: these lines are yours to change */
     body, button, input { font: 17px/1.4 system-ui; } button, input { padding: 10px 16px; margin: 4px 0; }
     .m-sheet { background: #fff; padding: 8px 20px 24px; border-radius: 20px 20px 0 0; }
     .m-toast { background: #14211f; color: #fff; padding: 12px 18px; border-radius: 10px; }
   </style>
   <button class="m-press" id="add">New job</button>
   <dialog class="m-sheet" id="new" aria-labelledby="t">
     <div class="m-grip"><h2 id="t">New job</h2></div>
     <form><label>Whose bike? <input name="who"></label><button class="m-press">Save</button></form>
   </dialog>
   <script type="module">
     import { openSheet, close, shake, toast } from "./motion-kit.js";
     const sheet = document.querySelector("#new"), who = sheet.querySelector("[name=who]");
     document.querySelector("#add").onclick = () => openSheet(sheet);
     sheet.querySelector("form").onsubmit = async (e) => {
       e.preventDefault();
       if (!who.value.trim()) return shake(who);      // and write the reason beside the field: see demo.html
       await close(sheet); toast(`${who.value}: saved`);
     };
   </script>
   ```
6. **Springs are two numbers.** Stiffness pulls, damping brakes. `spring({ stiffness: 300, damping: 32 })` gives a duration and an easing that the browser runs by itself. Damping under 2 x the square root of stiffness swings past the end.

   | Name | Stiffness, damping | For |
   |---|---|---|
   | snappy | 520, 42 | rows, things that jump back |
   | soft | 300, 32 | sheets, dialogs, toasts |
   | bouncy | 380, 19 | one small happy thing: the success mark |

   Other numbers? Change `SPRINGS` in the script, run `node scripts/check-motion.mjs springs`, and put the lines into the CSS. After a throw, give the finger's speed along as `velocity`.
7. **Five rules when you write your own.** Move only `transform` and `opacity`: `height`, `top` or `box-shadow` make the browser do the layout or the paint again in every frame. Coming in is slower than leaving. Start where the thing is now, not where it was planned (`go(el, { transform, opacity })` does that). Under 400 ms for what people do often, never over 700. Input works during the movement.
8. **Less motion is a setting of the phone or computer.** The kit asks `prefers-reduced-motion`: then nothing travels, sheets and dialogs fade in 100 ms, numbers stand there at once. In your own CSS use the same `@media` block, in your own script `calm()`.
9. **Each gesture needs a button that does the same** (the round "done" button in the demo), and what is swiped away needs "Undo".
10. **In React or Next.js**: import the CSS once in the root layout. Call the script in event handlers and `useEffect`, from a file with `"use client"`. `moveList` wants the change to be done when its function returns: `moveList(ul, () => flushSync(() => setJobs(next)))`. Let React own the rows: don't remove them by hand there.

## When a library is better

Look at the current version and its page first: `npm view motion version`.

- **Motion** (`motion` 15.0.3, MIT, import from `motion/react`): take it when a React app has many things that leave (`AnimatePresence`), change size and place together (`layout`), or are dragged between lists. About 31 kB packed for `animate` and `stagger` alone in our build.
- **Anime.js** (`animejs` 5.1.0, MIT): take it for a staged scene without React: timelines, drawings in SVG, movement tied to scrolling. About 17 kB packed for `animate` and `stagger`.
- Stay with this kit when the twelve are enough. Don't mix two systems on one element.
- A film instead of an interface: `remotion-videos`.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It feels slow" | 500 ms fades on everything | Press 90, leave 160, come 240. Take half of the motions out |
| It stutters on cheap phones | `height`, `left`, `filter` or shadows move | `transform` and `opacity` only, run the `page` check |
| Things pop out of nowhere | They fade in where they stand | Let them come from their button, edge or old place |
| The sheet jumps when I grab it | The movement starts from the planned place | `go()` starts from the present place |
| The skeleton flashes | Shown for 80 ms | `whenSlow`: after 200 ms, for 400 at least |
| The list is there late | Every row waits, also number 40 | 35 ms a row, 8 rows at most |
| A number trembles while counting | Digits of different width | `class="m-count"` |
| Shaking, but what is wrong? | The motion is the only message | Words beside the field, `aria-invalid` |
| Feels sick | Big things slide, although less motion was asked for | Step 8 |

## Look

1. `node scripts/check-motion.mjs demo /tmp/motion` must end with `DEMO OK`. It throws the sheet with the finger, lets it come back, closes it while it opens, swipes, undoes, and does all again with less motion.
2. Your own page: `node scripts/check-motion.mjs page http://localhost:3000 /tmp/mine --press "#menu"`. It names what moves more than `transform` and `opacity`, takes over 700 ms, or ignores less motion, and presses only what you name with `--press`.
3. Open the sheets. In each row: does the first picture already show a change? Can you tell from pictures 2 and 3 alone where it comes from? Is the last picture clean, with nothing left half clear?
4. Then use it with your own hand on a real phone. Pictures don't show whether a throw feels right.
5. Points out of 10. **10**: every touch is answered at once, you never wait for a movement, and you would miss it if it were gone. **7**: smooth, but some things move for no reason. **4**: everything fades. Mend the most used motion first, then film again.

## Works well with

`frontend-design` (the look), `mobile-native` (phones), `forms-that-work` (words beside the shake), `break-ui`, `fast-pages`, `webapp-testing`, `remotion-videos`.

Tried in December 2026 with Node 22.24, Playwright 1.63 and Chromium 159 on Linux, with a mouse as finger, at 390 px, the demo page also at 1280: all twelve motions, both libraries with one small move each; step 10 with React 19.3 (a list that is sorted, swiped and added to), without Next.js.
Not tried: a real phone, Safari and Firefox, step 10 inside Next.js, a screen reader. Written for older browsers but not tried there: pages change without movement where View Transitions are missing, springs become a plain curve, toasts lie under an open sheet.
