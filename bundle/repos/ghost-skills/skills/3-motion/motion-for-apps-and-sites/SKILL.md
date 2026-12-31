---
name: motion-for-apps-and-sites
description: "Gives apps and websites good motion: presses, lists, sheets, page changes, loading and scrolling. Use when an app or site feels dead, slow, jumpy or cheap, when someone wants nice animations, smooth transitions, a bottom sheet, a loading state or scroll effects, or when it must run well on older phones and for people who asked for less motion. With an example app and a tool that takes pictures at set times."
---
# Motion for apps and sites

You end with an app where every tap is answered at once, every change shows where things went, and nobody waits for an animation.
Plus a sheet of pictures at exact times that shows it, also for people who asked for less motion.

## Do it

1. **Count how often it is seen.** 100 times a day (typing, tabs, shortcuts): no motion, or under 100 ms. A few times a day (open, close, sheet): 180 to 380 ms. Once (first start, a finished goal): here you may spend a full second.
2. **Set four times and three curves for the whole app**, as CSS variables, and use nothing else:

```css
:root { --press: 90ms; --small: 180ms; --place: 280ms; --big: 380ms;
  --arrive: cubic-bezier(.16, 1, .3, 1); --leave: cubic-bezier(.5, 0, .9, .4); --travel: cubic-bezier(.65, 0, .35, 1); }
```

3. **Build the everyday moves with these recipes.** Going away is always shorter than coming.

| Move | Recipe |
|---|---|
| Press | on finger down: `scale(.97)` in 90 ms; back in 180 ms. Small icon buttons `.92` |
| List comes in | first visit only: 14 px up and fade, 280 ms, rows 40 ms apart, at most 6 rows, the rest is just there |
| Row opens to a page | the touched picture grows into its new place, 380 ms; the old page fades in 120 ms; the new words start at 120 ms, so two texts never lie on each other |
| Back | page fades 24 px to the side in 120 ms, the list is there after 280 ms, at the same scroll place |
| Sheet | comes up in 380 ms `arrive`, goes in 220 ms `leave`; behind it 45 percent dark in 280 ms; it follows the finger 1 to 1 while dragged |
| Switch | knob 180 ms `travel`, colour at the same time; it switches at the tap, not after the server |
| Delete a row | row fades and goes to the side in 180 ms, the others move up in 220 ms; offer Undo for 5 s |
| Message | in 280 ms, stands 4 s, out 180 ms; never over the button that is used next |
| Number changes | the new digits come from below when more, from above when less, 180 ms |

4. **Waiting**: under 300 ms show nothing. 0.3 to 1 s: a small wheel inside the button, which keeps its size. Over 1 s: grey shapes in the real places. Over 10 s: a true progress bar and words about what is happening. A thing that worked says so for at least 0.6 s.
5. **Scrolling**: the page belongs to the finger. Never slow it down or take it over. At most one scroll effect on a page. Content must be visible without the script: start hidden only when the script really runs, and show it when 15 percent is in view, once.
6. **Cheap for phones.** Animate only `transform` and `opacity`. Not width, height, top, left, margin, shadow, blur. For growing things use `scale` or a cut (`clip-path`) on one small thing. Everything can be tapped while it moves, and a new tap starts from where the thing is now.
7. **Less motion.** Many people get dizzy, and set this on their phone. Then: no flying, no zoom, no rows in turn; the same change as a fade of 120 ms. Not simply nothing: the wheel and the tick must still tell what happens.

```js
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches
function move(e, frames, time, curve) {
  if (calm()) { frames = frames.map(f => ({ opacity: f.opacity ?? 1 })); time = 120; curve = 'linear' }
  return e.animate(frames, { duration: time, easing: curve, fill: 'backwards' })   // 'both' would hold the thing and kill the press effect
}
```

8. **Take pictures at set times**:

```
export NODE_PATH=$(npm root -g)          # if playwright is installed globally
node scripts/frames.mjs demo OUT                                             # the seed app, all moves
node scripts/frames.mjs load my.html load.png
node scripts/frames.mjs tap my.html open.png --tap '#card' --at 0,60,120,200,300,400
node scripts/frames.mjs tap my.html sheet.png --before '#card' --tap '#ask' --calm
node scripts/frames.mjs press http://localhost:3000 press.png --tap '#save'
```
   It stops the clock of all CSS and Web Animations, and warns about costly properties, moves over 700 ms, even speed, and things that still fly for people who asked for less.

### Words to copy for whoever builds the app

- `When I tap a row, its own picture grows into the big picture of the next page in 380 ms. The list fades out in 120 ms, the words come after that, 40 ms apart. Back is quicker: 280 ms in all. Only transform and opacity. For people who asked for less motion: a fade of 120 ms.`
- `The save button answers on finger down. If saving takes longer than 300 ms, a small wheel replaces the word, and the button keeps its size. When it worked, draw a tick in 280 ms and leave it for 0.6 s. When it failed, bring the word back and say below it what to do.`
- `Go through every motion in this app. List what it tells the person, how often it is seen and how long it takes. Take out each one that tells nothing or is seen more than 50 times a day.`

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "The app is slow" | 500 ms for things done all day | cut times in half, start fast |
| Tap feels dead | answer only after letting go or after the server | press effect on finger down |
| Press effect never shows | an earlier animation still holds the thing (`fill: both`) | `fill: backwards`, or cancel it at the end |
| Two texts lie on each other | old and new page fade at the same time | old one out first, 120 ms |
| Page jumps while loading | the wheel or picture has another size | keep the place free |
| Stutters on an older phone | height, shadow or blur is animated | transform and opacity |
| Everything floats in while scrolling | an effect on each block | one, or none |
| Blank page | hidden until a script shows it | visible without the script |

## Look

For each move, one sheet with 0, 60, 120, 200, 300 and 400 ms, once normal and once with `--calm`. Look for: a change you can see at 60 ms; no picture where two texts lie on each other; the touched thing never lost; the last picture is the plain page. Then use it on a real older phone for two minutes: pictures at set times do not show stutter.

Score: answers at once 3, you know where things went 2, nothing in the way 2, less motion 2, cheap 1. A 10: nobody says a word about the animation, but without it the app feels broken. Mend the lowest first, then take the pictures again.

## Works well with

`motion-basics`, `frontend-design` (look of the page), `mobile-native` (touch, edges, keyboard), `webapp-testing`, `break-ui`, `logo-motion-and-loops` (small loops), `app-website-and-game-ideas`.

Always: no flashing over 3 times a second, no motion that hurries people into buying, no fake progress.

Tried here: the seed app and the tool with Node 22 and Playwright 1.63.0 (its Chromium, 390 x 844, once 1280 x 800); the pictures caught a dead press, a lost wheel and overlapping texts, all mended.
Not tried: a real phone, Safari, Firefox, dragging a sheet, and the recipes for delete, message, numbers and scrolling, which are not in the example app.
