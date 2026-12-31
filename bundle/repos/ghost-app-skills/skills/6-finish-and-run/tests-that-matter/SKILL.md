---
name: tests-that-matter
description: "Write the first five tests of an app: money rule, main path, stranger, double press, one way through the browser. Use when somebody says 'add tests', 'is it safe to change this?', 'it broke again', 'tests are slow or fail only sometimes', or before the first launch. Also proves that the tests can fail, by breaking the code on purpose in a copy."
---

# Tests that matter

At the end the app has a few fast tests that go red when something people pay for, trust or need every day is broken.
And you have seen each of them red once, so green means something.

## Do it

1. **Read what is there.** `package.json` (which test program, which script), the folder of tests, the rules in AGENTS.md or README. Use the project's
   own test program. If there is none: `node --test`, it is part of Node. Run the tests once before you change anything and note the time.
2. **Ask or decide: what would hurt most?** Money counted wrong, somebody sees another person's data, the main thing does not work. Write those down in
   one line each. They are the first five tests, in this order:

   | # | Test | Example in a small app for lending tools | With |
   |---|---|---|---|
   | 1 | The rule that costs money or trust | the late fee: one free day, 50 cents a day, never over 10 euros | a plain function, a table |
   | 2 | The main path through the server | borrow, see it in the list, bring it back, pay the fee | real requests, real database |
   | 3 | The stranger | Eve is signed in but cannot delete Ada's saw; signed out gives 401 | the same |
   | 4 | Twice at the same moment | ten people press Borrow, one gets it, nine get a kind no | the same |
   | 5 | One way through the page | Ben borrows the ladder at 390 pixels | a real browser |

   Then stop. After that, every bug that people meet gets a test first: red, mend, green. Leave out tests of the framework, of colours and of getters.
3. **Pull the rules out.** A rule that sits inside a page or a query is hard to test. Make it a function that gets plain values and gives a plain value.
   No clock, no database inside. Money in whole cents. Test the edges: just before, exactly at, just after, the highest, nonsense.
   ```js
   import assert from "node:assert/strict";
   import { test } from "node:test";
   import { lateFee } from "../rules.mjs";

   test("late fee", async (t) => {
     for (const [name, due, returned, cents] of [
       ["one day late is free", "2027-03-10", "2027-03-11", 0],
       ["two days late costs one day", "2027-03-10", "2027-03-12", 50],
       ["over the change to summer time", "2027-03-27", "2027-03-30", 100],
       ["never more than 10 euros", "2027-03-10", "2027-12-10", 1000],
     ]) await t.test(name, () => assert.equal(lateFee(due, returned), cents));
   });
   ```
4. **Test the server with the real database program.** A pretended database says yes to things PostgreSQL refuses: unique rows, foreign keys, wrong types,
   two at once. Each test file makes its own empty database (`create database test_ab12cd`), loads the real migrations or `schema.sql`, starts the app on
   port 0 (a free one), and drops the database at the end. That took 0.2 seconds here. See `scripts/example/tests/helpers.mjs`.
   The helper refuses any server that is not on this computer, so tests can never empty the real database.
5. **Look at the row, not only at the answer.** After the stranger got 404, read the table: nothing changed. And let the owner do the same thing with success,
   or the test also passes when the address is simply wrong.
6. **Send the ten requests together:** `await Promise.all(people.map((p) => p.ask("POST", path)))`. Expect one 201 and nine 409. What makes this green is a
   unique index in the database. A check in the code ("is it free?") before the insert is not enough.
7. **One way through the browser.** Playwright, 390 x 844, the main thing only. Find things as people do: `getByRole("button", { name: "Borrow" })`.
   Collect `pageerror` and expect none. Three such tests are plenty for a small app.
8. **No sleeping.** Never `setTimeout(2000)` or `waitForTimeout`. Wait for the thing itself: the words on the page (`locator.waitFor()`), or a row, with
   `until("one loan in the database", async () => ...)` from the helper, which looks every 20 ms and says what was missing. Days and hours come in from
   outside: `createApp({ pool, today })`, so the test sets the day.
9. **Replace only what is not yours:** the payment company, the mail sender, an AI model. Give the app a small object with the same calls and note what it
   was asked. The company's test mode is tried by hand once before launch.
10. **See each test fail.** Break the code on purpose in a copy. The tool does it for a list of breaks:
    ```bash
    node scripts/can-it-fail.mjs run ./my-app breaks.json /tmp/try
    ```
    ```json
    { "test": ["npm", "test"], "breaks": [
      { "name": "anybody can delete a tool", "file": "app.mjs", "find": "and owner_id = $2", "put": "or $2::int > 0", "seenBy": "stranger" } ] }
    ```
    Answers: `noticed`, `NOBODY NOTICED` (no test guards this line), `WRONG TEST RED`, `CANNOT TRY` (the text is not there exactly once).
    The copy holds everything in your project, also `.env`, so it is deleted at the end. Is there a real key or database in `.env`: put test ones there first.
    `test` is run as it stands, so give it what it needs, such as `TEST_DATABASE_URL`, in the surroundings.
11. **Let them run by themselves** on every pull request (see `deploy-and-go-back`), under 3 minutes for all. Slower than that and people stop waiting.

The whole example, with its own throwaway PostgreSQL:
```bash
node scripts/can-it-fail.mjs demo /tmp/shed     # five tests, five breaks, then the same breaks with only test 1 left
```
`scripts/example/db.mjs` is a small stand-in for the package `pg`, so that nothing must be installed. In a project use `pg`; the example ran with it unchanged.

With Next.js: the rules and the database functions are tested the same way. Call the route handler directly (`await POST(new Request(...))`) or start the built
app once for all server tests. With Supabase: run its local stack and sign in as two different people, or the row rules are never tried.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| All green, and the app is broken | The tests check pretended parts | Real database, real requests; break it on purpose (step 10) |
| Red today, green tomorrow | A fixed wait, a real clock, or rows shared between tests | Wait for the thing, hand in the time, one database per file |
| Fails only when all run together | Two files use the same rows or the same port | Database per file, port 0 |
| Every small change turns 30 tests red | Tests know the inside: class names, private functions, big snapshots | Ask what a person or another program sees |
| Nobody understands the red line | `expected true, got false` | Name the test as a sentence, compare whole values |
| Tests take 12 minutes | Everything goes through the browser | Move rules to step 3, keep one to three ways through the browser |
| Somebody wrote `skip` and forgot it | No time to mend it | Delete the test or mend it the same day; skipped is not green |
| Money is wrong by one cent or one day | Decimals for money, time zones for days | Whole cents, days as `2027-03-05`, test the change to summer time |

## Look

1. Run all tests ten times: `for i in $(seq 10); do npm test || break; done`. One red run in ten is a red test.
2. Run `can-it-fail.mjs` with one break for each of the five. Every line must say `noticed`.
3. After the run no test database is left: `select datname from pg_database where datname like 'test\_%'` gives nothing.
4. Open the picture that the browser test saved (390 pixels) and look: is it really the page after the main action, with real words, and not an error page?

Score out of 10. 10 is: the five tests are there, each was seen red for its own break, ten runs green, all under a minute on this computer, nothing skipped,
and a new person can read the names and tell what the app promises. Take 3 points off for a break that nobody noticed, 2 for a fixed wait, 2 for a pretended
database. Mend the lowest first, then look again.

## Works well with

`database-design` (the unique index behind test 4), `roles-and-teams` (more strangers), `payments-with-stripe`, `diagnosing-bugs` (a bug gets a red test first),
`webapp-testing` (driving a page by hand), `deploy-and-go-back`, `code-review`.

Tried here: Node 22.24, PostgreSQL 16.16, Playwright 1.63 with Chromium, pg 8.23.1, and `can-it-fail.mjs` also with Vitest 5.1.2.

Not tried: Jest, macOS and Windows, a Next.js or a Supabase project.
