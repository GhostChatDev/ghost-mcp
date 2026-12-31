---
name: app-for-android-and-iphone
description: "Bring a website or idea to Android and iPhone: as an installable web page, wrapped for the stores, or native. Helps to choose, then icons, signing, permissions, links that open the app, buying inside the app, store texts, review and a test list for real phones. Use when someone says: put my app in the App Store or Google Play, make an APK, iPhone app, Capacitor, TWA, React Native, or why was my app rejected."
---

# From a web app to an app for phones

At the end you know which of three ways fits, and the project has its phone parts, checked texts and pictures, and links that open the app.
You also have a list of what only the owner can do: accounts, contracts, signing keys, sending it to review.

## Do it

1. **Choose the way.** Take the first row that is enough: each row further down costs more time and more upkeep.

   | Way | Take it when | You give up |
   |---|---|---|
   | Installable web page (`installable-app-and-offline`) | it needs no store; people get a link | store search, some phone functions |
   | Wrapper for Android only (TWA, tool: Bubblewrap) | the site is already good as an installable page and must be in Google Play | the iPhone; the app is your live site |
   | Wrapper for both (Capacitor) | one web app, both stores, plus camera, push, sharing | very heavy graphics; Apple wants more than a website |
   | Native feeling from one code (React Native with Expo) | many lists, gestures, much offline | the web pages are written again |
   | Native twice (Kotlin, Swift) | camera, sound or games at the limit, widgets, watches | two code bases, two teams |

   Apple's rule 4.2: an app that is only a repackaged website is refused. Before you wrap, name two things that the app does better than the site, for example pictures from the camera and reminders.

2. **Ask the owner early**, it takes days or weeks: developer accounts at both makers (fees and papers: see their pages), a name that is free, privacy page, help page, a page where people can ask for deleting their account.
   A new personal Google Play account must first run a closed test with at least 12 people for 14 days in a row. Plan two to three weeks.

3. **Wrap the web app** (tried with Capacitor 9.2.1, which wants Node 24):
   ```bash
   npm install @capacitor/core @capacitor/cli @capacitor/android @capacitor/ios @capacitor/app
   npx cap init "Leaf Log" com.yourdomain.leaflog --web-dir www   # www = the built files with index.html
   npx cap add android
   npx cap add ios
   npx cap sync            # after every web build
   npx cap open android    # needs Android Studio;  ios needs a Mac with Xcode
   ```
   - The id (`com.yourdomain.leaflog`) is for ever. It can't be changed after the first upload.
   - The pages lie inside the app, so Next.js needs `output: 'export'`, or a separate small front end. Everything with a secret stays on your server, reached by its full `https://` address. Every phone can open the app file: **no key inside, ever**.
   - Do not register the service worker inside the wrapper: the files are already there, and it can keep an old set after an update.
   - Do not point the wrapper at your live site instead of packing files. It breaks without net, and review calls it a website.
   - Sign-in with another company (Google and others) must open the phone's own browser window, not the web view inside the app. It comes back by a link, and another app may catch that link: use the kind with PKCE and check `state`; the sign-in service's own package for phones does both.
   - The pages inside the app come from `https://localhost` (Android) and `capacitor://localhost` (iPhone). A server that only takes requests from its own website refuses them. Let exactly these two in, never `*`, and only for calls that bring the person's token in the `authorization` header, not a cookie.

4. **Permissions.** Ask in the moment of use, never at the start. Say what for, with an example. The app goes on when the answer is no, with a way to the settings.
   For one picture use the system's photo picker: no permission needed. "This app needs the camera" gets refused; "Take a picture of a leaf and add it to your note" is fine. On the iPhone a missing sentence makes the app crash when it asks.

5. **Links that open the app.** Fill in `store.json` (the demo writes one) and run
   ```bash
   node scripts/app-ready.mjs demo /tmp/store                    # look at store.json there, copy it, change it
   node scripts/app-ready.mjs links store.json out/
   ```
   `out/.well-known/` goes to the website, the two other files are snippets for the Android and iPhone project.
   - Both files: https, status 200, no redirect, no sign-in, `content-type: application/json` (the iPhone one has no `.json` in its name).
     `curl -sI https://your-site/.well-known/assetlinks.json`
   - Fingerprint: with Play App Signing take the SHA-256 from the Play Console (App signing), not only the one of your own key. This is the usual reason why Android links do not work.
   - In the app, look at the address before going there:
     ```ts
     App.addListener('appUrlOpen', ({ url }) => {        // from @capacitor/app
       const u = new URL(url)
       if (u.protocol === 'https:' && u.host === 'leaf.example') router.push(u.pathname.replace(/^\/+/, '/') + u.search)
     })
     ```
     The `replace` matters: `https://leaf.example//bad.example` would otherwise send people to a foreign site.
   - A link may show something. It must not do something (delete, pay, join) without a tap.

6. **Signing.** The upload key is made once and kept in two safe places that belong to the owner, never in git and never in a chat:
   ```bash
   keytool -genkeypair -keystore upload.jks -alias upload -keyalg RSA -keysize 4096 -validity 10000   # asks for a password
   keytool -list -v -keystore upload.jks -alias upload | grep SHA256
   ```
   Add `*.jks` and `keystore.properties` to `.gitignore`. On the iPhone let Xcode manage the signing. In CI the keys lie in the secret store (`secrets-and-keys`).

7. **Selling.** Read the current rules of both stores and of each country before you build it; they changed several times in 2025 and 2026.
   | What is sold | How |
   |---|---|
   | Digital: more functions, coins, a subscription | as a rule the store's own purchase. Some countries allow links or other payment, with conditions and fees |
   | Things and services outside the phone: shoes, a haircut, a taxi | normal payment (`payments-with-stripe`), not the store's purchase |
   | Bought earlier on your website | signing in may open it; what the app may say about buying differs by store and country |

   The server decides who has paid: it checks the receipt at the store and listens to the store's messages (renewed, given back). Never believe the phone. A button "Restore purchases" is needed.

8. **Texts and pictures.** `node scripts/app-ready.mjs check store.json` until it says OK.
   | | Apple | Google |
   |---|---|---|
   | Name | 30 letters, subtitle 30, keywords 100 | 30 letters, short text 80 |
   | Icon | 1024 x 1024, no see-through parts | 512 x 512, up to 1024 KB |
   | More | up to 10 pictures; the first 3 count | picture 1024 x 500 for the top |

   The first picture shows the main thing with real-looking content, not a welcome page.

9. **What the reviewers look for.**
   - Everything works, no "coming soon"; a test account that works, with something in it, and the server running.
   - With accounts: delete the account inside the app; Google also wants a web page for it.
   - Sign-in only through Google, Facebook or the like: Apple also wants one that keeps the mail address private (rule 4.8).
   - People can post: filter, report, block, and an address to reach you (rule 1.2).
   - Personal data goes to an AI service: say so and ask first (rule 5.1.2).
   - The privacy answers in both stores match what the app and its packages really send.
   - Built with recent tools. In December 2026: Xcode 26 or newer for Apple; Android target level 36 or higher for Google. Look at the makers' pages for today's numbers.

10. **Go out slowly.** First TestFlight and Google's internal test, then a part of the people (Google 10 %, Apple phased release). You can't take an app back in minutes as on the web: keep a switch on the server that turns a function off, and an answer "please update" for versions that are too old.

Sending to review, prices and contracts are the owner's click. Prepare everything and stop there.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| White screen after the start | wrong `--web-dir`, or files asked for at `/api` of the phone | look into the console by cable, use full addresses for the server |
| The heading lies under the clock | the web view goes to the edge | `viewport-fit=cover` and `env(safe-area-inset-*)`, see `mobile-native` |
| Back button closes the app | nobody handles it | listen for `backButton`, go back in the app first |
| A link opens the browser | fingerprint, redirect, or the file came after the installing | step 5, install anew |
| Refused: 4.2 | a website in a frame | add the two things from step 1 |
| Signed out after each start | cookie of another site | sign in through the phone's browser, keep the token in the phone's safe store |
| Paid, but nothing opens | the server never heard of it | store messages on the server, "Restore purchases" |

## Look

On real phones, one old cheap Android and one iPhone. A simulator is not enough.
1. Install from the test channel, not by cable. Start: something useful in under 3 seconds.
2. Flight mode; then bad net; then a phone call in the middle of typing.
3. Say no to every permission. Then yes in the settings.
4. Largest text size, dark mode, turned sideways, small phone.
5. Keyboard open: is the button still visible? Back button and back swipe on every screen.
6. A link from a chat: app installed, app closed, app not installed.
7. Update from the older version with data in it. Nothing is lost.
8. Buy, cancel, restore with the stores' test accounts. Delete the account.

Score out of 10. 10 is: all eight without a note, the check says OK, and a friend can't say that it is a web page. 5 is: it starts and looks right, but no flight mode and no update were tried. Mend the weakest thing first.

## Works well with

`installable-app-and-offline` first, `mobile-native` for the feeling, `sign-in-and-sessions`, `payments-with-stripe`, `secrets-and-keys`, `api-design`, `errors-and-logs`, `break-ui`.

Tried: Node 24.24 with Capacitor 9.2.1: init, add android, add ios, sync, a plugin; keytool of Java 21; the script on Node 22. Makers' rules read in December 2026, partly through search results.
Not tried: building an app file, Android Studio, Xcode, real phones, Bubblewrap, Expo, links on a phone, buying, sending to a store.
