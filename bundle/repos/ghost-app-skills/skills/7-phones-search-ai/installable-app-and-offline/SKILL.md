---
name: installable-app-and-offline
description: "Turn a website into an app on the home screen that opens without internet and sends later what was written. Manifest, icons, a service worker that never keeps people on an old version, an outbox, a good moment for the install hint. Use when someone says: make it installable, PWA, add to home screen, works offline, bad connection, or people still see the old version."
---

# A web app on the home screen, also without net

At the end you have an app with its own icon and window. It opens in a tunnel, keeps what the person writes there, and sends it once when the net is back.
A new version reaches everyone, and there is a way back if the offline part ever goes wrong.

## Do it

1. **Decide what works without net.** Write three lines: what opens (the last notes), what can be made (a new note), what can't (paying, searching everything). Not every site needs this. A shop window only needs the manifest and the icons: stop after step 3.

2. **Look at the whole small example first.**
   ```bash
   node scripts/offline-app.mjs demo /tmp/leaf          # makes the app, checks files and server
   node scripts/try-offline.mjs demo /tmp/leaf          # tries it in Chromium, 17 checks, 6 pictures (needs Playwright)
   node scripts/offline-app.mjs serve /tmp/leaf/public  # http://localhost:4310
   ```
   The files to copy are in `scripts/app/`: `sw.js`, `outbox.js`, `app.js`, `offline.html`, `sw-off.js`. Plain JavaScript, fits any framework.

3. **Manifest and icons.** `manifest.webmanifest` with `id`, `name`, `short_name` (12 letters or fewer), `start_url`, `scope`, `display: "standalone"`, `theme_color`, `background_color`, `icons`.
   - PNG 192 and 512 with `purpose: "any"`, and one 512 with `purpose: "maskable"`: colour to the edge, the mark in the middle 80 %.
   - For the iPhone `<link rel="apple-touch-icon">`, 180 x 180, no see-through parts, no round corners of your own.
   - `node scripts/offline-app.mjs icons OUT "#1f5c43"` makes stand-ins. Real ones come from the app's own mark.
   - In Next.js the manifest is `app/manifest.ts` and `sw.js` goes into `public/`.
   - Never change `id` later: the phone would think it is another app.

4. **Service worker: three rules, no more.**
   | What | Rule | Why |
   |---|---|---|
   | `/api/`, anything not GET, other sites | leave alone | private data does not belong in this store |
   | files with a hash in the name (`/_next/static/`, `/assets/`) | saved one first | they never change |
   | pages and all the rest | net first, saved one after 3 seconds or without net | nobody stays on an old version |

   Pages with private data send `cache-control: private, no-store`; `sw.js` then does not save them. Pages with a `?` in the address are not saved either: keys to reset a password stand there.

5. **New versions.** These four together prevent "I still see the old one":
   - The server sends `sw.js` with `cache-control: no-cache`, never with days or a year. Look: `curl -sI https://your-site/sw.js`. Some hosts and CDNs set a long time by themselves.
   - After every build: `node scripts/offline-app.mjs stamp PUBLIC`. It writes a version made from the content of the files, so a changed file is always a new version.
     Next.js: `next build && node offline-app.mjs stamp public .next/BUILD_ID`; the pages are saved when they are opened with net.
   - The page asks for a new version when it comes back to the front and once an hour. A phone app stays open for days.
   - Do not write `skipWaiting()` into `install`: it swaps files under an open page. Show "A new version is ready. Use it now", and only the tap switches and loads anew.

6. **Sending later.** First save on the phone, then send, the same way with and without net. So there is one path, and it is used all day.
   ```js
   await outbox.add('/api/notes', { text }, me.id)   // IndexedDB, with an id made on the phone
   await outbox.send(me.id)                          // in order; again on start, on "online", on coming back, every 30 seconds
   ```
   `me.id` keeps two people on one phone apart: only the person who wrote it sends it. The example has no sign-in and leaves it out.
   The server keeps the id unique, so a request that arrives twice saves once:
   ```sql
   insert into notes (id, owner, text) values ($1, $2, $3) on conflict (id) do nothing;
   ```
   `$2` comes from the session, never from the body. If nothing was inserted, read the row with `id` and `owner`: found means "already saved", not found means the id is someone else's: answer 409.
   | Answer | What the outbox does |
   |---|---|
   | no net, 408, 429, 5xx | keeps it, tries later |
   | 401 | keeps it, asks to sign in |
   | other 4xx | shows it as "Not saved" with the reason; the person decides |

   Changing something that others change too: send the version number that the phone had. The server answers 409 if it is older, and the app shows both.
   Paying, deleting and booking the last seat do not go into the outbox: say "needs internet".

7. **Always say how it stands.** "All saved", "2 waiting", "No internet". One word for each waiting row. `navigator.onLine` only knows about the cable or Wi-Fi: judge by whether a request worked.

8. **Signing out** clears the outbox, the saved list and the saved pages. If something still waits, ask first: "2 notes are not sent yet".
   ```js
   await outbox.clear(); localStorage.removeItem('leaf-log-notes')
   navigator.serviceWorker.controller?.postMessage('signed-out')     // sw.js takes out every saved page that is not in its fixed list
   ```
   When somebody signs in and it is another person than last time, do the same first: a sign-in can also run out without a sign-out.

9. **The install hint** comes after something worked (first note saved), not on arrival. "Not now" is kept for 30 days. Never shown inside the installed app.
   - Chromium browsers send `beforeinstallprompt`: keep it, call `prompt()` on the tap.
   - iPhone and iPad have no such call: write "tap Share, then Add to Home Screen".

10. **The way back.** Keep `sw-off.js`. If the offline part does harm, serve it as `/sw.js`, take `register(...)` out of the page, and leave it there for months. Deleting `sw.js` alone frees nobody who already has it.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| Old version for days | saved page first, or `sw.js` with a long cache time | rule 3 of step 4, `no-cache` for `sw.js` |
| White page after an update | new page, old files | install one whole set of files, switch only on a tap |
| Nothing works offline, no error | one file of the list is missing, so the whole install failed | `offline-app.mjs check PUBLIC` |
| A note is there twice | sent again after a lost answer | id from the phone, unique on the server |
| A note is gone | a 4xx was thrown away, or two tabs | show refused ones, `navigator.locks` |
| Typed text disappears | the form is emptied after the saving, when the person already types on | empty it before the first `await` |
| Someone else's notes on a shared phone | sign-out kept the store | step 8 |
| Black corners on the iPhone icon | see-through PNG | 180 x 180 without alpha |
| The page loads again and again | `sw-off.js` and `register` chase each other | load anew only if something was deleted |

Know the limits: a browser may delete saved data when the phone is full, and Safari does so for sites that were not used for about a week (apps on the home screen are treated better; look up the current rule). The outbox is a waiting room, not the only copy for months. `await navigator.storage.persist()` asks to be spared.
Background Sync (sending while the app is closed) is only in Chromium browsers: a nice extra, never the only way.
A service worker needs https; `localhost` is allowed too.

## Look

- `node scripts/offline-app.mjs check PUBLIC` says OK for the real project.
- Do it by hand on the real address: open once, flight mode, close the app, open it, write two things, open it again, flight mode off. Both are on the server, once, in order.
- Stop the server instead of the net: the same must happen. The browser's "offline" switch alone hides mistakes.
- Release twice. The second version shows the bar, and one tap brings it.
- Pictures at 390 and 1280: online, offline with two waiting, a page never seen, the update bar. Is the state readable in one second? Does the bar cover a button?
- Score out of 10. 10 is: opens in under 1 second in flight mode, nothing lost and nothing twice after five tries, new version on the next visit, the state is always said in words. 5 is: it opens offline, but nobody knows what is saved. Mend the weakest thing first, then look again.

## Works well with

`mobile-native` for how it feels under the finger, `app-for-android-and-iphone` when it must be in a store, `forms-that-work`, `api-design` for ids and 409, `fast-pages`, `deploy-and-go-back`, `webapp-testing`.

Tried: Node 22.24, Playwright 1.63 with Chromium 159: offline, slow net, sending later, new version, way back, the hint with an iPhone's name. `sw.js` also in a built Next.js 16.5.3 site: start page and offline page without net.
Not tried: a real iPhone or Android phone, Safari, Firefox, the real install window, Background Sync, a host's own cache rules.
