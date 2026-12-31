---
name: fast-pages
description: "Find out why a website is slow and make it fast on a cheap phone: pictures, fonts, scripts, caching, jumping layout. Use when someone says my site is slow, loads forever, the page jumps, the button reacts late, bad Lighthouse or PageSpeed score, Core Web Vitals, or before a launch. Measures in a slowed-down browser, compares with a budget in kB and ms, and says what to mend first."
---

# Fast pages

At the end you have numbers from before and after, a page that is there within 2.5 seconds on a slow phone,
and a budget that turns red when somebody makes it heavy again.

## Do it

1. **Measure first, guess never.** On your fast computer every page feels fast. The script opens it like a cheap phone: slow 4G (1.6 Mbit/s, 150 ms), a processor 4 times slower, nothing in memory.

   ```bash
   node scripts/measure.mjs demo /tmp/fast                            # a slow and a fast page side by side (needs playwright)
   npm run build && npm start                                         # never measure "npm run dev": it is always slow
   node scripts/measure.mjs page http://localhost:3000 /tmp/fast --click "#menu"
   node scripts/measure.mjs folder dist /tmp/fast                     # a finished folder without a server
   ```

   A page behind a sign-in: save the cookies once with Playwright (`await context.storageState({ path: "state.json" })`) as a test person and add `--signed-in state.json`. That file opens the account: never in git, delete it afterwards.

   It writes `report.md` with a list "to mend, most useful first", and what a person sees after 1 s, after 2.5 s and at the end. No picture means: still white.
2. **The budget.** The first three are the limits Google calls good; there they count for 75 of 100 visits. The kB are ours, for the first screen, as sent over the network.

   | | At most | Asks |
   |---|---|---|
   | LCP | 2500 ms | When is the biggest thing there? |
   | CLS | 0.1 | How much does the page jump? |
   | INP (`--click` tries one press) | 200 ms | How fast does a press answer? |
   | Page is busy | 200 ms | How long do scripts block it? |
   | All / pictures / scripts | 500 / 250 / 170 kB | |
   | Fonts / styles / requests | 100 kB / 30 kB / 30 | |

   Other limits: `--budget budget.json` with, for example, `{ "script_kB": 120 }`. The script ends with 1 when a limit is broken, so it can stand in your checks before every merge.
3. **Mend in this order**, one thing at a time, and measure again after each. Usually pictures, then scripts, then the server.
4. **Pictures.** Not wider than shown times 2. AVIF or WebP. Always `width` and `height`. The big one in the first screen: `fetchpriority="high"`, never lazy. All below: `loading="lazy"`.

   ```js
   import sharp from "sharp";   // tried with sharp 0.35; start from a picture at least 1440 wide
   for (const width of [480, 960, 1440]) {
     await sharp("hill.png").rotate().resize({ width, withoutEnlargement: true }).avif({ quality: 50 }).toFile(`hill-${width}.avif`);
     await sharp("hill.png").rotate().resize({ width, withoutEnlargement: true }).webp({ quality: 72 }).toFile(`hill-${width}.webp`);
   }
   ```
   ```html
   <picture>
     <source type="image/avif" srcset="hill-480.avif 480w, hill-960.avif 960w, hill-1440.avif 1440w" sizes="(min-width: 60rem) 50vw, 100vw">
     <img src="hill-960.webp" srcset="hill-480.webp 480w, hill-960.webp 960w, hill-1440.webp 1440w" sizes="(min-width: 60rem) 50vw, 100vw"
          width="960" height="720" alt="Green hills in the morning" fetchpriority="high">
   </picture>
   ```
   Here a PNG of 435 kB became an AVIF of 21 kB at 960 wide. In CSS: `img { max-width: 100%; height: auto }`.
5. **Scripts.** Each kB costs twice: loading and running. Ask of every package: what does it do for this page? Load maps, editors and charts when they are needed: `const { draw } = await import("./chart.js")`. Use `defer` or `type="module"`, never a plain `<script src>` in the head. Chat windows, trackers and tag managers: ask the person which are really used, remove the rest, load the others after the first press or when the page is idle.
6. **Answer a press at once, then work in pieces.** In the test the press went from 3120 ms to 32 ms:

   ```js
   const pause = () => globalThis.scheduler?.yield ? scheduler.yield() : new Promise(r => setTimeout(r));
   button.onclick = async () => {
     out.textContent = "Counting";                                         // 1. the answer
     await new Promise(r => requestAnimationFrame(() => setTimeout(r)));   // 2. let it be painted
     let since = performance.now();
     for (const item of items) {                                           // 3. the work, 30 ms at a time
       work(item);
       if (performance.now() - since > 30) { await pause(); since = performance.now(); }
     }
     out.textContent = "Done";
   };
   ```
7. **Fonts.** The phone's own (`system-ui`) cost nothing. Your own: at most 2 files, WOFF2, only the letters you use, from your own server, `font-display: swap`. Use `preload` only for the one font of the headline.
8. **Styles.** One small file, no `@import`, no 200 kB of unused rules. Nothing is painted before they arrive.
9. **Nothing jumps.** Reserve the place: sizes on pictures, `aspect-ratio` on videos, `min-height` for things that come later. Never put a banner above text that is already being read.
10. **Caching and compression.**

    | What | `Cache-Control` |
    |---|---|
    | Files with a mark in the name, `app.3f9a21c4.js` | `public, max-age=31536000, immutable` |
    | The HTML page | `no-cache` (keep it, but ask each time), with an `ETag` |
    | Anything about a signed-in person | `private, no-store` |

    Never `public` for a page with somebody's name on it: the next visitor could get it. Send text with gzip or brotli.
11. **The server.** If it takes over 500 ms to begin, look at the database first (`queries-and-indexes`). Ask for things at the same time with `Promise.all`, not one after the other. Send the page ready made; a page that first loads a script, then asks for data, starts three trips late.
12. **In Next.js**: `next/image` does step 4, and `next/font` most of step 7. The big picture gets `preload` and `fetchPriority="high"` in version 16, `priority` before that. Keep `"use client"` on the small parts that move, not on the whole page. In every other framework the browser does not care who made the HTML: the same steps hold.
13. **After launch** measure real people: the package `web-vitals` sends LCP, CLS and INP from their phones to an address of yours. Send no names and no whole addresses with question marks in them.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| White for seconds | Scripts and styles in the head block it | Steps 5 and 8 |
| The text is there, the picture crawls | A 4000 px photo for a 390 px screen | Step 4 |
| I press and nothing happens | One long piece of work | Step 6 |
| I pressed the wrong thing, it moved | No sizes, a late banner | Step 9 |
| Slow every time, not only the first | No caching | Step 10 |
| The first screen's picture comes last | `loading="lazy"` on it | Take it away there |
| Score 100, people still complain | Only the home page was measured | Measure the list, the detail page, signed in |
| Got slow again after three months | Nobody looked | The budget in the checks |

## Look

- Run the script before and after on the same computer and put both tables into the pull request. One run wavers: it takes the middle of 3, `--runs 5` is steadier. Differences under 10 percent mean nothing.
- Look at `page-1s.jpg` and `page-2.5s.jpg`: is there text to read after 1 second, is the first screen whole after 2.5?
- Look at the second visit in the report: with good caching it is a small part of the first.
- Open the smaller pictures at full size: no blocks in the sky, small letters still sharp.
- Click through the page after each mend. A page that is fast because something is missing is not mended.
- Points out of 10. **10**: all inside the budget on the three busiest pages, text after 1 second, nothing jumps, and a check guards it. **7**: the home page is fast, the rest unknown. **4**: "it's fast on my laptop". Mend the first line of the list, then measure again.

It is a model of a phone. A real cheap phone on a train is the last word: try it there once.

## Works well with

`queries-and-indexes`, `file-uploads-and-storage` (make small copies of uploads), `installable-app-and-offline` (keep pages on the phone), `landing-page-that-sells`, `dashboards-and-tables`, `search-and-sharing`, `tests-that-matter`, `diagnosing-bugs`.

Tried with Node 22.24, Playwright 1.63, Chromium 159 and sharp 0.35 on Linux: the demo took about 14 seconds, its slow page 3.2 s to LCP and its fast page 0.6 s.
Not tried: a real phone, Safari and Firefox, converting fonts, `web-vitals` on a live site, and the lines about Next.js (the names `preload` and `priority` were read in the package of version 16.5).
