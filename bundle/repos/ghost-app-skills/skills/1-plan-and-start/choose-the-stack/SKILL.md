---
name: choose-the-stack
description: "Picks the tools an app or website is built with: one clear default for a website, shop, app with accounts, live chat, phone app, tool for a team, or only a file. Says when to leave the default, what makes the bill grow, and what not to add yet. Use when someone asks \"what should I build this with\", \"Next.js or something else\", \"which database\", \"what will it cost to run\", or before a new project starts."
---
# Choose the stack

At the end there is a file `STACK.md` of about 20 lines: what we use, why, what makes the bill grow, and what must happen before
something is added. It is decided in one sitting and then nobody talks about it for months.

## Do it

1. **A project is there already? Then its stack is chosen.** Read `package.json`, the lock file and the folders. Stay with it.
   Changing tools is a project of its own and needs a yes from the person.
2. **Answer five questions from the plan**, ask the person only if the plan does not say:
   - Do two people, or two devices, need the same data? No: only a file. This one question saves the most work.
   - Must a person sign in?
   - Must others see a change within a second?
   - Must it work with the screen locked, or be found in a phone's store?
   - Does money change hands?
3. **Take the default of the first row that fits.** Do not compare five tools. The default is boring on purpose: many people use it,
   so there are answers when something breaks, and an AI agent has seen it often.

| You make | Default | Leave it when |
|---|---|---|
| Only a file (calculator, list, small tool for one person) | one `.html` file with its style and code inside, data in the browser, a button that saves a copy | a second person or device needs the same data: row "app with accounts" |
| Website (words, pictures, a contact form) | plain HTML and CSS files on a host for files | more than about 10 pages, or someone who writes no code changes the words: Astro. Accounts come soon: Next.js |
| App with accounts | Next.js, TypeScript, PostgreSQL. Supabase runs the database, the sign-in and the files | the data must stay on your own computers: the same with your own PostgreSQL |
| Shop, up to about 30 things | app with accounts, and the paying happens on Stripe's own page | sizes, stock in two places, parcels, returns: take a ready shop service, do not build one |
| Live chat, live board | app with accounts. A message is saved first, then told to the others with Supabase Realtime | many changes a second, like drawing together, or your own server: plain Node with WebSocket |
| Phone app | the web app, made so that it can be installed | it must be in a store, run in the background, or use Bluetooth, NFC or widgets: Expo |
| Tool for a team | first ask: does a shared spreadsheet with a form do it? If not, app with accounts, sign-in only by invitation | the team has a tool with forms and tables already |

   Another language is fine: Django, Laravel or Rails with PostgreSQL do the "app with accounts" row as well. What the person or the
   team knows beats this table.
4. **Look the versions up now**, not from memory, and read the maker's start page of that version:

```bash
node --version && npm view next version engines.node && npm view expo version
npx create-next-app@latest my-app --ts --biome --app --src-dir --tailwind --use-npm --yes   # app with accounts, shop, chat
npx create-expo-app@latest my-app                                                          # phone app in a store
```

   For Node take a version marked LTS on nodejs.org. Write exact versions into `STACK.md`.
5. **Write what makes the bill grow.** Never write a price from memory. Write "free to start, check the price page", the link, the date you looked, and
   what is counted:

| Part | What is counted | What to do first |
|---|---|---|
| Host | traffic, and time that code runs | small pictures, pages made once and kept |
| Database | size on disk, hours it is awake | keep what a screen shows, delete old rows |
| Files | size, and every download | make pictures small before saving them |
| Emails, SMS | each one, SMS far more than email | email by default |
| Payments | a part of every payment | nothing, but tell the person |
| AI | words in and words out | a limit per person and day |
| Stores | a yearly or one-time fee to be in them, a part of what is sold | a web app first |
| Name | the address, every year | one name, renewed by itself, in the person's own account |

   Then a sum with round numbers: 2,000 people x 10 pages x 0.5 MB = 10 GB of traffic a month. A million short messages take
   roughly 0.2 GB in PostgreSQL with their indexes (worked out by hand, not measured).
   Set a spending limit and a warning by email on day one. Ask what happens at the limit: does it stop, or does it cost?
   All accounts belong to the person, never to the agent or a helper.
6. **Write what does not come yet**, with the sign that it is needed:

| Not yet | Comes when |
|---|---|
| Redis or another cache | a query is still slow after its index is right |
| A queue service | jobs in a PostgreSQL table are no longer enough |
| Several servers (microservices), Kubernetes | separate teams stand in each other's way |
| A search service | PostgreSQL's own text search gives bad answers for real questions |
| GraphQL | several apps from several teams need very different data |
| State library, form library | the third screen where plain React hurts |
| Many languages, dark mode, own icons | the first version is in use |

7. **Test the choice with the riskiest thing only**, in an empty project, before the rest is built: the message that appears on a second
   phone, the payment in test mode, the file that is uploaded. One evening is cheaper than a wrong stack.
8. **Later, look what crept in.** It reads `package.json` and the code and changes nothing:

```bash
node scripts/extras.mjs .                 # packages nobody imports, two packages for one job
node scripts/extras.mjs demo /tmp/extras  # a small project with three planted extras
```

### Whole example: STACK.md

```markdown
# Stack of the bike repair desk (looked up on 26 December 2026)
Kind: app with accounts. Customers need none, the shop has one sign-in.
- Next.js 16.5.3, TypeScript, Node 24 LTS
- PostgreSQL and sign-in at Supabase. Free to start, check the price page
- Emails through one mail service. Free to start, check the price page
Leaves the default? No.
Bill grows with: traffic (300 people x 3 pages x 0.4 MB = 0.4 GB a month), emails (about 150 a month). Limit set, warning goes to the shop.
Not yet: payments (when 1 in 10 booked bikes is never brought), live updates (the list loads again every 60 seconds), a cache, a store app.
Way out: all data comes out with pg_dump, files with one script. Tried on: (date)
```

"Way out" belongs in every one: how do we get the data out if this service ends or gets dear?

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| A page of text loads slowly on a phone | an app framework for a page that never changes | plain files. An empty Next.js page sent 143 KB of packed JavaScript here, an empty Vite and React page 69 KB, a plain page 0 |
| Installing breaks at once | newest versions that do not know each other yet | let the maker's start command pick them. On 26 December 2026 `typescript-eslint` refused TypeScript 7, so ESLint needs 6.0 or 5.9 |
| A bill nobody expected | no limit, big pictures, a loop that calls a service | limit and warning on day one, a sum in `STACK.md` |
| Two ways to do everything | each task brought its own library | `extras.mjs`, keep the one that is used most |
| Live updates work at home, not online | the host ends long connections | read the host's page on WebSocket and time limits before choosing |
| Nobody can change host | things only one host has are used everywhere | keep them in one file each, try the way out once |

## Look

1. Start the empty project, build it, open it at 390 and at 1280 pixels. `npm run build` ends without red.
2. Do step 7: two browsers side by side for live things, a payment in test mode, a phone for the phone app.
3. Put the site online empty. A stack that was never online is a guess.
4. `node scripts/extras.mjs .` finds nothing.

Score out of 10, two points each: the first fitting row was taken or the reason stands there; versions were looked up today; the bill
has a sum and a limit; the "not yet" list has signs; the riskiest thing ran once. A 10 is a stack a stranger understands in a minute
and can leave in a day. Mend the weakest first, then look again.

## Works well with

`app-idea-to-plan` before it, `project-setup` right after it, `row-rules-and-supabase`, `payments-with-stripe`, `server-with-node`,
`installable-app-and-offline` and `app-for-android-and-iphone` for the row you took, `deploy-and-go-back` for the first time online.

Tried here with Node 22.24: create-next-app 16.5.3 (made, built, 463 MB of packages on disk), create-vite 9.4.2 with React (made, built,
108 MB), create-expo-app 5.0.0 (only the files, not installed), and `extras.mjs` on all three.
Not tried: Supabase, Stripe, Astro, Expo on a phone, any host, any price.
