---
name: landing-page-that-sells
description: "Write and build the page that makes a visitor try or buy your app: headline, proof, how it works, price, questions. Use when someone says make me a landing page, a home page, a sales page or a website for my product, nobody signs up, people do not understand what we do, or make this page better. Words come before design, one button, and no invented reviews, numbers or countdowns."
---

# A landing page that sells honestly

At the end there is one page that a stranger understands in five seconds and that asks for one thing.
Every sentence on it is true, and it was looked at on a phone and on a wide screen.

## Do it

1. **Ask, or find in the project, five facts.** Who is it for (a job, not "everyone")? What annoys them today? What is different after the app? What does it cost? What is the one next step? If a fact is missing, write `[ask: price]` in the draft and ask. Never fill the hole with something invented.
2. **Collect proof before you write.** Use the best you really have, from the top of this list down:
   - a real customer's words, with full name, place and month, and a written yes from that person
   - a number from your own database, with the date ("412 firings since March")
   - the product itself: a small working piece on the page, or a real screenshot with realistic data
   - plain facts a visitor can check: you can take your data out, what it does not do, who answers the mail

   A new app has only the last two, and that is enough. Do not write stars, "trusted by", "3 places left", a clock that starts again, or logos of firms that did not agree. In many countries that is also against the law.
3. **Write all words in a plain text file first**, no colors yet. Fill this in and have the person read it:

   ```text
   HEADLINE   12 words or fewer. What is different for the reader.   Every potter knows when their pots are out.
   UNDER IT   One sentence: what it is, for whom, what it does.      Kilnbell keeps the firing list of your shared studio and ...
   BUTTON     A verb and the thing they get.                         Set up your kiln
   NEXT TO IT What stops people: cost, card, time.                   Free for one kiln. No card needed.
   PROOF      What you found in step 2.
   HOW        3 steps, seen from the user's side.
   PRICE      The number, what is in it, tax, how to stop.
   QUESTIONS  5 real ones, the uncomfortable ones too.               What happens to our list when we stop?
   ```

   Test the headline: put a rival's name in front of it. If it is still true, it says nothing yet. "Work smarter together" fits everybody. "Every potter knows when their pots are out" fits one.
4. **Cut.** Read it aloud. Take out words such as seamless, powerful, all-in-one, next-level. Sentences under 25 words. "You" more often than "we".
5. **Choose one action.** The same words and the same address on every main button: first screen, after the price, at the end. Everything else is a plain link. No menu with eight entries on this page.
6. **Now design.** Use `frontend-design` for the look: take colors, shapes and the picture from the world of the product. Order of the page: first screen, proof, how it works, price, questions, button again.
7. **Build phone first.** Body text 16 px or more, buttons 44 px high or more, one column to about 900 px. The headline, the sentence and the button stand in the first screen at 390 x 844. Start from the example, a whole page in one HTML file without packages or outside requests:

   ```bash
   node scripts/check-page.mjs demo /tmp/landing     # writes example.html and 4 pictures of it
   ```

   The page itself is [references/example.html](references/example.html). Take over its order and its way of showing the product. Do not take over its colors, its sentences or its kiln.
8. **In Next.js** the page is a server component, `app/page.tsx`, with no `"use client"` at the top. Only the small piece that moves gets a client file of its own. The title and description go into `export const metadata`. In every other framework: send ready HTML, not an empty page that fills itself.
9. **Mark the main buttons** with `class="main"` or `data-main` and run the check on your page:

   ```bash
   node scripts/check-page.mjs page http://localhost:3000 /tmp/landing
   ```

10. **Count one thing after launch**: of 100 visitors, how many press the button, and how many finish the sign-up. Under a few hundred visitors, five talks with real people tell you more than numbers.

### The first screen, smallest version

```html
<main>
  <h1>Every potter knows when their pots are out.</h1>
  <p>Kilnbell keeps the firing list of your shared studio and writes to each member when the kiln is open.</p>
  <a class="main" href="/sign-up">Set up your kiln</a>
  <p>Free for one kiln. No card needed.</p>
</main>
```

### A page that exists and does not work

Change in this order, one thing a week, so you know what helped: the headline, the button's words, the proof, the price's place, then the looks.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "I don't get what this is" | The headline speaks of feelings | Say what is different for whom, in the user's words |
| "Sounds like every other one" | Empty words, a gradient, stock photos | Show the product at work, with names from its world |
| "Is this real?" | Reviews without names, round numbers | Real quote with a yes, or no quote and a thing to try |
| They scroll and leave | Three different buttons | One action, same words everywhere |
| They ask for the price by mail | The price is hidden | Write it. "From" only with an example of a whole price |
| The button is under the fold on phones | A big picture stands first | Words and button first, picture after |
| Text jumps while loading | Pictures without a size | `width` and `height` on every picture, see `fast-pages` |
| Questions praise the app | They were invented by the seller | Take them from mails: cost, data, stopping, who helps |
| Sections all look the same | Every part is three cards | A table for price, a list for steps, open and close for questions |

## Look

- Run `page` as in step 9. It finds empty words, pressure, a missing price, quotes without names, two different main buttons, pale or tiny text, a page that slides sideways, and a button below the first screen. It must end with `OK`.
- If it stops at a number of users or at stars and these are true, tell the person where the number comes from, then run with `--proved`.
- Open `page-390-first.png` for five seconds and close it. Say what is sold, for whom, and what to press. If you can't, step 3 again.
- Open both `-all.png` pictures: spaces even, no lonely word in a big headline, no empty column, the price table readable at 390.
- Try the page with the Tab key, and press every link once.
- Give points out of 10. **10**: a stranger can repeat what it is, every claim has a source, one action, the picture could belong to no other product, it loads in under 2.5 seconds on a slow phone. **7**: clear but could be anybody's. **4**: pretty and unclear. Mend the weakest thing first, then look again.

A script can't tell whether a claim is true. Go through the page with the person, sentence by sentence, before it goes live.

## Works well with

`app-idea-to-plan` (who it is for), `frontend-design` (the look), `forms-that-work` (the sign-up behind the button), `fast-pages`, `search-and-sharing` (title, preview picture), `payments-with-stripe`, `break-ui`.

Tried with Node 22.24, Playwright 1.63 and Chromium 159 on Linux: the example and its broken copy, at 390 and 1280. Current on npm in December 2026: Next.js 16.5, Playwright 1.66.
Not tried: Safari and Firefox, a real phone, step 8 inside a Next.js project, and whether the example sells anything; Kilnbell is invented.
