---
name: motion-ui
description: "Makes screens in a React or Vue app move well: a card grows into a page, panels come and go, lists make room. Use when someone builds with React, Next.js or Vue and wants smooth transitions, a menu or window that also closes nicely, a press effect, things that move to their new place, or says that parts just vanish, jump or stretch. Uses the free library Motion, with tested code to copy."
license: MIT
---
# Motion in React and Vue

You end with an app part whose moves can be broken off at any moment, that also leaves nicely, and that turns calm for people who asked for less motion.
How long and why things move is in `motion-for-apps-and-sites`; this skill is how to build it with the library Motion (it was called Framer Motion before).

## Do it

1. **Do you need it?** A press, a hover, a fade: plain CSS. Take the library for three things CSS does badly: a part that is **removed** and should still leave nicely, one thing that **grows into another**, and neighbours that **make room**.
2. **Install** the exact version: `npm install motion@15.0.3`, then in React `import { motion, AnimatePresence, MotionConfig } from 'motion/react'`. Without React: `import { animate, inView } from 'motion'`. Vue has its own package, `motion-v`.
3. **Set the times once** in `MotionConfig` around the app, in SECONDS here (CSS counts in milliseconds): press 0.09, small 0.18, place 0.28, big 0.38, leaving 0.22. `reducedMotion="user"` takes flying and growing away for people who asked for less; fades stay.
4. **Copy this**: a shelf of cards, each grows into its page and goes back into its row.

```jsx
import { useRef, useState } from 'react'
import { AnimatePresence, MotionConfig, motion } from 'motion/react'

const ARRIVE = [0.16, 1, 0.3, 1], LEAVE = [0.5, 0, 0.9, 0.4]          // one set of times and curves for the whole app
const books = [['Salt', '#c8553d'], ['The wet map', '#3f7d7a'], ['Nine stairs', '#b98b2f']]
// Only the empty coloured card travels (same layoutId in both places). The words stand on it, so they are never stretched.
const Card = ({ id }) => <motion.div className="card" layoutId={id}
  style={{ background: books.find(b => b[0] === id)[1], borderRadius: 14 }} />

export function Shelf() {
  const [open, setOpen] = useState(null), from = useRef(null)
  const close = () => { setOpen(null); from.current?.focus() }          // the keyboard goes back to the row it came from
  return (
    <MotionConfig reducedMotion="user" transition={{ duration: 0.38, ease: ARRIVE }}>
      {books.map(([title]) => (
        <motion.button key={title} className="row" whileTap={{ scale: 0.97 }} transition={{ duration: 0.09 }}
          onClick={e => { from.current = e.currentTarget; setOpen(title) }}>
          <Card id={title} /><span>{title}</span>
        </motion.button>
      ))}
      <AnimatePresence>
        {open && <motion.div key="shade" className="shade" onClick={close} initial={{ opacity: 0 }} animate={{ opacity: 0.45 }}
          exit={{ opacity: 0, transition: { duration: 0.22, ease: LEAVE } }} />}
      </AnimatePresence>
      {open && (
        <article className="page" role="dialog" aria-modal="true" aria-label={open} onKeyDown={e => e.key === 'Escape' && close()}>
          <Card id={open} />
          <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.12, duration: 0.28, ease: ARRIVE }}>
            <h2>{open}</h2><p>Second shelf, left of the window.</p><button autoFocus onClick={close}>Put it back</button>
          </motion.div>
        </article>
      )}
    </MotionConfig>
  )
}
```
```css
.row   { position: relative; display: block; width: 100%; min-height: 72px; border: 0; background: none; color: #fff; text-align: left }
.card  { position: absolute; inset: 0 }   .card ~ * { position: relative }
.shade { position: fixed; inset: 0; background: #000 }
.page  { position: fixed; inset: 140px 24px auto; height: 340px; padding: 24px; box-sizing: border-box; color: #fff }
```
5. **Leaving** works only if `AnimatePresence` itself stays on the page, the part inside is switched on and off, and it has a `key`.
6. **Making room**: `layout` on each row of a list: when one goes, the others glide up. With `mode="popLayout"` on `AnimatePresence` they start at once, without it when the row has gone. Text in it gets `layout="position"`, or it is stretched on the way.
7. **Without React**, the change from one screen to the next:

```js
import { animate } from 'motion'
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
async function swap(from, to) {
  await animate(from, { opacity: 0 }, { duration: calm ? 0 : 0.12, ease: 'linear' }).finished
  from.hidden = true; to.hidden = false
  animate(to, { opacity: [0, 1], y: calm ? 0 : [14, 0] }, { duration: calm ? 0.12 : 0.28, ease: [0.16, 1, 0.3, 1] })
}
```
8. **First change the state, then animate.** Never save, send or open something only when an animation has ended: a person who taps twice breaks it off.
9. **Keyboard**: the opened part gets the focus at once, Escape closes it, and afterwards the focus goes back to the row it came from. A focus ring stays visible. Things to touch are at least 44 px.

### Words to copy for whoever builds the app

- `When I remove a row, it fades to the side in 180 ms and the others glide up in 220 ms. If I tap Undo while they move, they turn round from where they are.`
- `The small picture in my list grows into the big one on the next page. Only the picture grows, the words fade in after 120 ms and are never stretched. Back is the same way, quicker. For people who asked for less motion: a fade.`

No tools? Then these words and the times of step 3 are the work.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| It comes nicely and vanishes hard | no `exit`, no `key`, or `AnimatePresence` is switched off together with the part | step 5 |
| Words are squeezed while a card grows | the words sit inside the thing that is scaled | let only an empty card travel, as in step 4 |
| The growing card is see-through | it lies inside the shade that fades | shade and page beside each other |
| Corners change shape on the way | the round corner stands in the CSS | `borderRadius` in `style` |
| It takes minutes | 380 instead of 0.38 | seconds in this library |
| Nothing moves, no error | `easing:` from an old example | the word is `ease` |
| Stutters | `width`, `height`, `top` in `animate` | `x`, `y`, `scale`, `opacity`, or `layout` |

## Look

Take pictures at 0, 60, 120, 200, 300 and 400 ms of opening AND of closing, once normal, once with less motion set. `frames.mjs` of `motion-for-apps-and-sites` sees the fades, not the growing cards, because this library moves those step by step itself: take plain screenshots at real times for them. Look for: words never stretched, nothing see-through that should be solid, the row in its place again afterwards. Then tap twice very fast.
Score: closes as well as it opens 3, words stay whole 2, can be broken off 2, less motion and keyboard 3. A 10: nobody notices a library. Mend the lowest first.

## Works well with

`motion-for-apps-and-sites` (what should move, how long), `motion-basics`, `animejs-motion` (drawn lines, long sequences), `frontend-design`, `mobile-native`, `webapp-testing`, `break-ui`.

Always: no flashing over 3 times a second, nothing that hurries people into buying. Motion has the MIT licence.

Tried here in December 2026: motion 15.0.3 with React 19.3.1 in Chromium at 390 x 700: the shelf, opening, closing and with less motion; the focus there and back, a list with `layout`; `swap()` on a plain page.
Not tried: Vue, Next.js, `popLayout`, Safari, a real phone.
