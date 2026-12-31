---
name: web-pages-with-taste
description: "Makes a web page look art-directed instead of generated: the page of a game, a studio, a product or a tool. One idea shown on the first screen, the button where people are, letters, spacing, colour, honest words, motion on scrolling that never hides anything, and a measured check on phone and PC. Use when making or mending a landing page, a game's website, a press page or a portfolio, or when someone says the page looks like every other AI page, boring, crowded or cheap."
---

# Web pages with taste

At the end a stranger knows after five seconds what it is and what to press, remembers one picture, and the page passes a measured check.
Menus inside a game: `menus-with-taste` (its colour, state and motion tables hold here too). A 3D model on the page: `model-on-a-web-page`. The shop pages of Steam or itch: `steam-publish`, `itch-publish`.

![The same brief built twice by the same AI: left without this skill, right with it, each on PC and phone](example.png)

## Do it

1. **Write the page in five sentences, no design yet.** What it is. Who it is for. The one thing they should do. The one thing they shall remember.
   What we can prove today. What is missing for the one
   thing (an address, a price, a date)? Ask, or say it at the end; never invent it. Numbers, quotes, prizes and logos that do not exist stay out, also as "examples".
2. **Pick one gesture that comes from the product** and let it carry the whole page. A game about lamplight: the page is dark and the light shows it.
   A game about folding: the page folds. Say it in one line. Swap test: does the gesture still fit a page for tax software? Then look on.
   One gesture, done completely, beats five effects. It must come back at least twice further down, changed by what that part says. Only in the
   first screen, it is decoration, and the rest of the page is a template.
   **Then get the letters, before you lay anything out.** Where did letters stand in this world (a seed packet, a radio dial, a tram)? Take three candidates and look at the name in each:
   `node ../menus-with-taste/scripts/get_font.mjs fonts "Name one" "Name two" "Name three" 400,700`, then set the best one for headings and one quiet face for reading. A page in
   the browser's own letters looks unfinished however good the drawing is. Fonts for a page in one file: `--inline`, and put `fonts.css` into the page.
3. **First screen = the whole pitch.** In the order the eye takes them: the picture (big, cropped bravely, the product itself), the name, one sentence with
   a verb, THE button, and beside it what takes the fear away ("free, in the browser, 40 minutes"). Words lie on a calm part of the
   picture: no roof, face or lamp behind them. The button is on the first screen on every
   device, and again at the end; on a long phone page it may stay at the bottom edge.
4. **Then only what answers the next question.** Every thing you name with a price or "out now" gets its own way to it, a button or a plain "comes in spring". For a game: how does it play? what does it feel like? will it run here? what does it cost? Each
   section gets the form its content asks for: a thing you do is shown as a thing that happens (a loop, a small playable piece), a list is a
   list, one strong sentence stands alone. What looks like a shelf or a row of things names the things: numbers and blank labels promise something and tell nothing. No names known? Show fewer, or say so. If three sections in a row have picture left, text right, change one.
5. **Set a frame and break it once.** 12 columns on a PC, 4 on a phone, side margin at least 20 px. Text at most 65 letters wide. Left edge for
   text; centred only up to two lines. One element per page crosses the frame, and it is the important one.
6. **Letters:** two families, five sizes, far apart. Never let small text fall back to the browser's own serif beside a designed heading: that looks unfinished at
   once. No way to get a font? Then one family for both. Title `clamp(44px, 9vw, 120px)`, line height 0.95 to 1.05, a little closer together; text 18 px on a phone, 20 to 22 on a PC,
   line height 1.5, also in captions and small print never under 16. `text-wrap: balance` for headings, `pretty` for text. Font files lie beside the page with their licence, two at most, `font-display: swap`.
   What belongs to a number stands under or right beside it, not at the other edge of the screen: measure it, at most one line of its own height away.
7. **Space in two speeds:** close inside a thought (8 to 24), far between thoughts (96 to 160, on a phone 64 to 96). Not the same number everywhere.
8. **Colours from the product's picture:** ground, words, quiet words, one accent only for what can be pressed. A page may change its ground as the
   story goes (night to dawn) if the words are measured on each.
9. **Words:** short, with things in them. "Steer by lamplight" is good, "Immersive navigation experience" says nothing. The button says what happens: "Play in the browser".
10. **Motion last:** what comes on scrolling fades in over 12 to 20 px once, 500 ms, and is there anyway if the script does not run. Never take over scrolling.
    One bigger moment per page is allowed and is the gesture of step 2. For `prefers-reduced-motion` the page stands still and is complete.
11. **Build it right:** real `<h1>`, `<main>`, `<a>`; pictures with width, height and `alt`; first picture early, the others `loading="lazy"`; title, description
    and a 1200 x 630 sharing picture; works at 360 px width and with 200 % letters.
12. **Look, mark, mend the weakest, look again**, at least three rounds. The script lies in the neighbour skill and needs Node and playwright:

    ```bash
    node ../menus-with-taste/scripts/look_at_ui.mjs index.html out --long
    ```

    Mend every `MEND`. Then open `out/sheet.png` and look at the first screens alone before the whole page.

## Tried

One AI (Claude Sonnet 5.6) built the same pages with and without this skill; two other AIs judged each pair without knowing which was which, once in each order.
Game, radio shop, game studio, seed shop. The radio shop and the seed shop first split the votes, both for small text in the browser's own letters. Since getting the letters is a step of
its own, both won both votes, with 32 of 40 each time against 24 to 28. What the judges still name as weakest: small print. Not tried: people as judges, Safari, a real phone.

## Habits that give it away

| Habit | Why it hurts | Instead |
|---|---|---|
| badge, giant centred title, two buttons, three cards with icons, logos, price, big closing band | everybody's order, nobody's story | the order of a visitor's questions |
| a small label over every heading ("How it works") | says nothing twice | a heading that says it |
| a card round everything | nothing stands out | space and one line; a box only for what can be moved or pressed |
| purple to blue, glow, floating blobs, grid of dots | decoration without a source | light that comes from something in the picture |
| cream ground, thin serif, italics for one word | the new default of "good taste" | the product's own colours and face |
| picture left, picture right, picture left | a rhythm that puts to sleep | change size, crop and ground |
| empty at the start, everything flies in | robots, slow phones and hasty people see nothing | complete first, then motion |
| "10,000+ happy players" on day one | a lie, and it shows | what is true: free, 40 minutes, made by two people |

## Look

1. Five seconds, then cover it: what is it, what would you press, what do you remember? Better ask somebody who has not seen it.
2. The squinted first screen: picture, name, button, in this order, nothing else.
3. Scroll fast on the phone picture. Where do you stop? That place must be worth it. Where is it all the same? Cut or change that.
4. On a PC, sit back: is the text still easy to read, and does each screenful hold something to look at? A dark field with three small lines is not calm, it is empty.
5. Take one thing away. Not missed? Leave it out, and try the next.

Out of 10. **10:** somebody sends the link on because of the page. **7:** clean, true, a bit like others: the gesture is not carried through. **4:** a template with the words changed.

Learned from, in our own words: Meng To's [Skills](https://github.com/MengTo/Skills) (one idea for picture, letters and motion; honest proof; what to take away) and Emil
Kowalski's [skills](https://github.com/emilkowalski/skills) (motion). Both MIT, nothing copied.
