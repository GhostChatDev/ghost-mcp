---
name: screens-and-flows
description: "Plans the screens of an app before they are built: a list of screens, what each shows when it is empty, loading, broken, full or closed to you, the shortest way to the goal, button words and the menu. A script draws it as a picture and finds dead ends. Use when someone says \"which pages do I need\", \"how do people get from A to B\", \"users get lost\", \"what goes in the menu\", or before building several screens."
---
# Screens and flows

At the end there are `flow.json` and `flow.svg`: every screen, every state and every button of the first version on one picture,
with no dead ends and the shortest way to the goal drawn thick.

## Do it

1. **Name the start and the goal.** Start: where most people really come from (a search, a link in a message, the icon). Goal: the
   screen that proves the one job is done, such as "Booked". There is one goal for a drawing. A second kind of user gets a second drawing.
2. **Walk backwards from the goal.** What must be known before it? One screen for one decision. Merge two screens if the second asks
   for only one thing. Aim for 4 taps or fewer, typing not counted.
3. **Ask for sign-in as late as possible**: to keep something or to see private things, not at the door. After it the person comes back to
   where they were, with everything they typed.
4. **Give every screen its states.** A screen is not one picture but up to five:

| State | When | What stands there |
|---|---|---|
| `loading` | waiting for data | the shape of what comes, nothing for the first 0.3 seconds, after 10 seconds a sentence |
| `empty` | nothing there yet, or nothing found | why it is empty and the button that fills it. New people see this one first |
| `error` | no network, server down, wrong input | what happened, what is safe, a button to try again. What was typed stays |
| `denied` | signed out, not theirs, blocked | what is needed and the way to it. Never say that someone else's thing exists |
| `full` | 1,000 rows, a name with 60 letters | how many at a time, what is cut, in which order |

   Screens that send something need `sending` (button off, so that it is not sent twice), `error` and `denied`.
5. **Write the words now.** A button says what happens: "Book Tuesday 9:00", not "OK". The next screen repeats the word: "Booked".
   One strong button on a screen. Deleting names the thing: "Delete this repair", with "Keep it" beside it.
6. **The menu.** Only places people come back to, 3 to 5, each a word or two, the most used first. "New" is a button, not a place.
   Phone: a bar at the bottom, icon and word, 48 px high or more. Computer, from about 800 px: the same places, in the same order, at the left or the top.
   In a sign-in or a payment the menu is hidden and "Back" stays.
7. **Every screen has its own address**, so that a link, the back button and a reload work. Someone who opens it from a message has no
   screen before it: "Back" must then go to the list.
8. **Write `flow.json` and draw it:**

```bash
node scripts/flow.mjs flow.json flow.svg    # says each fault, exit 1 if there is one
node scripts/flow.mjs demo /tmp/flow        # a good flow with 9 screens, and the same one broken in 6 places
```

### Whole small example

```json
{ "app": "Bike repair desk", "start": "days", "goal": "booked", "max_taps": 3,
  "menu": ["days", "help"], "from_message": ["booked"],
  "screens": {
    "days": { "title": "Free days", "kind": "data", "go": { "Use this day": "bike" }, "states": {
      "loading": { "say": "Looking for free days" },
      "empty": { "say": "All days are taken for 3 weeks.", "go": { "Call the shop": "outside" } },
      "error": { "say": "The days did not load. Check your connection.", "go": { "Try again": "again" } },
      "denied": { "say": "Online booking is closed today.", "go": { "Call the shop": "outside" } },
      "full": { "say": "3 weeks, free days first" } } },
    "bike": { "title": "Your bike", "kind": "form", "menu": false, "go": { "Book this day": "booked", "Back": "back" }, "states": {
      "sending": { "say": "Booking your day" },
      "error": { "say": "Someone just took this day. Your words are kept.", "go": { "Pick another day": "days" } },
      "denied": { "say": "This phone number cannot book online.", "go": { "Call the shop": "outside" } } } },
    "booked": { "title": "Booked", "kind": "done", "go": { "Cancel this booking": "cancel", "See free days": "days" } },
    "cancel": { "title": "Cancel?", "kind": "form", "menu": false, "go": { "Cancel the booking": "days", "Keep it": "booked" }, "states": {
      "sending": { "say": "Cancelling" },
      "error": { "say": "Not cancelled, the shop did not answer.", "go": { "Try again": "again", "Call the shop": "outside" } },
      "denied": { "say": "This link is old.", "go": { "Call the shop": "outside" } } } },
    "help": { "title": "Help", "kind": "plain", "go": { "Call the shop": "outside", "See free days": "days" } } } }
```

`kind` is `plain`, `data`, `form` or `done`. A button leads to a screen, or to `back`, `again` or `outside`. The script reports: a missing
state, a state without words or without a way out, a screen nobody reaches, a screen without a button, a circle nobody gets out of, a button to nothing, too
many taps. It only warns about vague words, more than 5 places in the menu, more than 6 buttons.

### The menu for phone and computer

```html
<nav aria-label="Main"><a href="/" aria-current="page">Days</a><a href="/repairs">Repairs</a><a href="/help">Help</a></nav>
<style>
  body { margin: 0; padding-bottom: calc(64px + env(safe-area-inset-bottom)) }
  nav { position: fixed; inset: auto 0 0 0; display: flex; background: #fff; border-top: 1px solid #ccd5d2; padding-bottom: env(safe-area-inset-bottom) }
  nav a { flex: 1; display: grid; place-items: center; min-height: 56px; color: #14211e; text-decoration: none }
  nav a[aria-current] { color: #0b6b58; font-weight: 700; box-shadow: inset 0 3px #0b6b58 }
  @media (min-width: 800px) {
    body { padding: 0 0 0 220px }
    nav { inset: 0 auto 0 0; width: 220px; flex-direction: column; border: 0; border-right: 1px solid #ccd5d2; box-sizing: border-box; padding: 16px 0 }
    nav a { flex: none; min-height: 48px; justify-items: start; padding: 0 20px }
    nav a[aria-current] { box-shadow: inset 3px 0 #0b6b58 }
  }
</style>
```

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "It is empty, is it broken?" | no empty state | say why, give the button that fills it |
| Stuck after paying or booking | the goal has no way on | "See my repair", and what happens next |
| They tap twice, two bookings | nothing changes after the first tap | `sending`: button off, words change at once |
| Typed text is gone after an error | the form was made new | keep it, show the error at the field |
| Sign-in throws them to the start page | the way back was forgotten | keep the address, allow only addresses of your own site |
| Different menu on phone and computer | designed one after the other | one list of places, two looks |
| Nobody finds a thing | it is only in a "more" menu | put it where it is needed, not only in the menu |

## Look

1. The script ends with 0 faults. Open `flow.svg` in a browser and read only the thick line: is it the one job?
2. In the built app put each state on the screen by hand, one after another: empty account, network off, signed out, 1,000 rows. Take a picture
   of each at 390 and at 1280 pixels. Nothing cut, one strong button, the menu does not cover the last row.
3. Count real taps from the first visit to the goal and compare with the number in the drawing.
4. Open every address in a private window. Each must show something sensible and a way on.
5. Ask one person: "Book a repair." Say nothing. Write down where they stop.

Score out of 10, two points each: no dead ends; all states have words and a button; taps to the goal as planned; button words say what happens;
menu the same in both sizes. A 10: someone new reaches the goal alone and never asks "and now?". Mend the weakest first, then look again.

## Works well with

`app-idea-to-plan` gives the three screens, `frontend-design` gives them a look, `forms-that-work` and `dashboards-and-tables` for single
screens, `roles-and-teams` for `denied`, `break-ui` for `full`, `mobile-native` for the phone, `webapp-testing` to click through it.

Tried here with Node 22.24 and headless Chrome: the example above, the demo with 9 screens, and the menu at 390 and 1280 pixels.
Not tried: a drawing with more than 9 screens, a test with real people, the bar on a phone with a notch.
