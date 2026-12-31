---
name: quality-ten-of-ten
description: "Take an app or website from working to excellent: look, give marks out of 10, mend the weakest, look again. Use when someone says make it better, more professional, polished, it looks cheap, something feels off, is this good enough, check my site, or make it 10 out of 10. With a script that takes pictures on phone, tablet and computer and finds what is cut off, too small, too pale, broken or jumping."
---

# From working to ten out of ten

At the end a stranger with a phone understands the app, trusts it and finds nothing that annoys.
You have marks for eight parts with a reason for each, pictures from before and after, and three bigger ideas for the person to choose from.

## Do it

1. **Agree what it is for.** One sentence: who comes, what for, what should they have done after a minute? Take it from the project. Without it "better" means only "more".
2. **Look like a first visitor.** Open the app at 390 pixels, signed out, with nothing in the browser's memory. Do the main job once. Write down every place where you stop, guess, wait or read twice. Do this **before** you read the code; after it you know too much.
3. **Take the facts:**

   ```bash
   node scripts/look.mjs demo /tmp/look                              # a small page before and after, to see how it works
   node scripts/look.mjs page http://localhost:3000 /tmp/look/home   # yours
   node scripts/look.mjs page http://localhost:3000 /tmp/look/empty --type "Search=zzzz"     # other states
   node scripts/look.mjs page http://localhost:3000 /tmp/look/saved --press "Save"           # on a test copy: it presses three times, once per size
   ```

   Then open `sheet.png` (three sizes side by side), and `390-all.png`. Mend the hard facts first: they are quick and nobody argues about them.
4. **Look at every state, not only at the pretty one**: empty, one thing, very many, very long names, loading, no network, an error, just done, no right to see it. Most cheap-looking moments hide here. `break-ui` has the worst cases.
5. **Give eight marks** with the table below, each with one sentence of proof ("5: the price is found only after signing up"). No proof, no mark. A 10 is rare. When unsure, take the lower one.
6. **Mend the weakest mark**, one to three changes, not a new design. The order when two are equal: errors, clear, trust, access, speed, words, looks, joys.
7. **Look again**: same script, same pictures, same walk as in step 2. Mark again. Write a line:

   ```text
   round 2  weakest: errors 4  did: empty search says what to do, Undo instead of "Sure?"  now: errors 8, words 8
   ```

8. **Stop when two rounds in a row raise no mark**, or when all marks are 9 or more. Changing on is then only taste. If a mark stays low because of a decision (price, name, a missing feature), say so and ask.
9. **Offer three bigger ideas** (below), and wait. Do not build them unasked.

### The eight marks

| Part | What a 10 is | 5 is |
|---|---|---|
| **Clear** | After five seconds a stranger can say what it is, for whom, and what to press. One main button per screen | You find it out by trying |
| **Looks** | Could belong to no other product. Few sizes, few colors, all edges line up, at 390 and at 1280 | Neat, and seen a hundred times |
| **Speed** | Main content in under 2.5 s on a middling phone, each press answers in under 0.2 s, nothing jumps (under 0.10) | Fast here, a white page on the train |
| **Words** | People's words, short, every button says what happens. Nothing to read twice | Right, but speaks like the database |
| **Errors** | Every one says what happened, that nothing is lost, and what to do now. Most cannot happen at all | "Something went wrong" |
| **Trust** | Price, who is behind it, what happens to my data and how to leave: found before I ask | All true, in the small print |
| **Access** | The whole job with the keyboard alone, with a screen reader, at 200 percent letters, in sunlight | Most of it |
| **Small joys** | One or two moments people tell others about, and they help with the job | A confetti |

Total = the **lowest** mark, not the average. People remember the worst moment.

### Thirty small things people feel and cannot name

Go through them once per project, in the running app.

*Under the finger*
1. A press shows something at once, within 0.1 s, even if the answer takes longer.
2. The button that was pressed does the waiting: "Saving", same width, not to be pressed twice.
3. Nothing moves under the finger just before it lands. Room for late things is kept free.
4. What you can press is 44 pixels high, with 8 between two of them. The space around a word belongs to its button.
5. The right keyboard comes up: numbers for a code, `type="email"` for mail. The Enter key sends.
6. Letters in fields have 16 pixels, or an iPhone zooms in and stays there.
7. No gray flash and no marked text when you tap fast.

*Under the eye*
8. One left edge. If the eye finds three, one is wrong by 2 pixels.
9. Things that belong together stand closer than things that don't: 8 inside, 24 between.
10. No lonely word in the last line of a headline: `text-wrap: balance`, for text `pretty`.
11. Numbers in columns stand under each other: `font-variant-numeric: tabular-nums`, right-aligned.
12. An icon looks centered, which is often not where the numbers put it.
13. A corner inside a rounded corner is rounder by less: outer 14, distance 8, inner 6.
14. One kind of shadow, light from one side. One kind of icon, one line width.
15. Pictures keep their shape and their place from the first moment: `width` and `height`.
16. The tab has an icon and a title that begins with this page's name.

*Memory and manners*
17. Back goes back, to the same place in the list, with the same filter.
18. What was typed is still there after an error, after signing in again, after a reload.
19. Undo instead of "Are you sure?". The question only where nothing can be undone.
20. The field you need first has the cursor, on computers. On phones not: the keyboard would hide the page.
21. An address can be sent to somebody and shows them the same thing.
22. It remembers what I chose last time, and never asks what it knows.
23. After it is done, it says so where I am looking, with the next sensible step.

*Words and time*
24. Dates as people say them: "tomorrow", "Monday", and only from a week on "2 January". Never `2026-12-28T00:00`.
25. "1 file", "2 files", "no files yet". Never "1 file(s)", never `null`.
26. Money, dates and names in the way of the reader's country, by `Intl`, not by hand.
27. The button says what it does: "Take it", "Send 3 invitations". Not "Submit", not "OK".
28. An empty place says what will be here and has the button for it.
29. Under 0.3 s show no waiting sign, it only flickers. From 1 s on show the shape of what comes, from 10 s how much is left.
30. Movement is short (0.1 to 0.25 s), starts fast, comes from the thing pressed, and is off for people who switched it off.

### Three bigger ideas

When the rounds are done, think wider. Always three, each of another kind, two sentences and an honest size:

- **Take a step away**: which part of the job could people not do at all any more? ("The door code opens the shed and takes the tool out for you. About a week.")
- **Give them a reason to come back**: what does the app know that helps next week?
- **The one thing nobody else has**: what grows out of this subject only?

Say which one you would take and why. The person chooses.

### The example

`demo` looks at a page of an invented tool shed in two versions, `scripts/demo/before.html` and `after.html`.

| Round | Weakest | Done | What it brought |
|---|---|---|---|
| 1 | access, errors | labels, contrast, sizes, the dead link, the script that stopped, the table that slid sideways | 23 hard faults to 0 |
| 2 | clear, looks | The table became the tool board of a workshop: a tool that is gone leaves its painted outline. "5 of 8 tools hang in the shed" instead of "Welcome to Tool Management" | You see what is there without reading |
| 3 | small things | Looked at after a press: the list of own tools grew and pushed the board away under the finger. "Return it" moved onto the tile. An empty search left a yellow bar behind | Nothing moves; both faults were invisible to the script then |
| 4 | words | "until Sunday 27 December" became "until tomorrow" | One line instead of three |

Rounds 3 and 4 came from looking at pictures. The script alone would have stopped at round 1.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It looks cheap" | Six letter sizes, four grays, edges that almost line up | Three sizes, two grays, one left edge. Take away before you add |
| "It looks like all the others" | Rounded cards and a gradient, no thought about the subject | One idea from the product's own world, see `frontend-design` |
| "Nice, but what do I do?" | Three equal buttons | One full, the others quiet |
| "It feels slow" and it is not | Nothing happens on the press | Answer at once, work behind it |
| "I don't dare to press that" | It is not said what follows | Say it on the button: cost, who will see it, can it be undone |
| Every round makes it louder | More color, more movement, more boxes | Each round must also remove something |
| All marks are 9 and people still leave | You marked your own work kindly | Let three people who don't know it do the main job, and say nothing |

## Look

- `look.mjs` on each important page and each state: `No hard faults`. It has framed them in red in `*-marked.png`.
- Look at `sheet.png` small, from a distance: is the main thing still to be found? Then `390-all.png` slowly from top to bottom: anything that does not line up, any lonely word, any gap?
- Once with the Tab key only, once with letters at 200 percent, once with the network set to "Slow 4G" in the browser.
- Once with "reduce motion" switched on in the computer's settings (in Chrome also F12, Rendering). Does anything still travel? `motion-kit` has a script that finds it.
- Put before and after next to each other and show both to the person with the marks.
- The script can be wrong: text on a photo is only listed (`judge by eye`), and a mouse-only page part may be meant so. Say why you leave a finding.
- This skill's own work out of 10. **10**: every mark has a proof, the weakest part rose each round, somebody who never saw the app did the main job without help. **7**: clean and pleasant, nobody outside has tried it. **4**: only the script's list was mended.

## Works well with

`screens-and-flows` (before the first screen), `frontend-design` (the look), `break-ui` (worst data), `mobile-native`, `forms-that-work`, `fast-pages`, `landing-page-that-sells`, `motion-kit` (smooth and calm), `errors-and-logs`, `webapp-testing`, `code-review` and `security-best-practices` for what cannot be seen.

Any stack: the script needs only an address. Pages behind a sign-in: `--signed-in state.json`.

Tried with Node 22.24, Playwright 1.63 and Chromium on Linux: the example in three states, a page behind a sign-in cookie (`--signed-in`) and two other pages. Current on npm in December 2026: Playwright 1.66.
Not tried: Safari, Firefox and real phones (iPhone zoom and keyboards are from knowledge, not from a test here), a screen reader, and real people: how good the example is was judged by us only.
