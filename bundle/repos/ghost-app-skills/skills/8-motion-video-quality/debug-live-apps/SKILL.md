---
name: debug-live-apps
description: "Something is broken in your live app or website: calm it first, then find the real cause and mend it for good. Use when people write that the site is down, a page hangs or stays white, a button does nothing, it fails only sometimes, only on phones, only for some people, only on the live site, since the last update, or slower every hour. Finds locks in PostgreSQL, growing memory and services that never answer."
---

# Find what is broken for real people

At the end people can work again, you know the one cause and can show it, and a test that was red is green.
The people who were hit got an honest message.

`diagnosing-bugs` has the general way: a check that fails, guesses you can test, one change. This skill adds what is special to a live app or site.

## Do it

### 1. Calm it first (the first 10 minutes)

1. **Write down four things**: what people see, since when, who (all, some, one), and what changed shortly before: an update, a setting, a price, a certificate, a big import, another service.
2. **Keep what a restart destroys**: the last 500 log lines, the output of `who-blocks.sql` (step 5), memory and processor numbers, one failing address with its time.
3. **Then take the pain away**, the mildest thing that works. Show the person what you will do and wait for a yes; only they know what a switch costs.

   | It began | Do |
   |---|---|
   | with an update | Go back to the version before, see `deploy-and-go-back`. Look first whether the new version changed the database: old code must still fit |
   | with one feature | Switch off this feature, leave the rest on |
   | with another service | Go on without it: the last known value, or "we send it later" |
   | with one hanging query | Cancel this one query, not the whole database |
   | with nothing you know | Restart once, after step 2. If it helps, the cause is still there |
   | and data is being damaged | Stop writing at once: a read-only page is better than wrong orders |

4. **Tell people** in the first half hour, see "Words" below.

Never try things out on the live app. "Maybe this helps" during a fault makes two faults.

### 2. Make the same case again

Ask for: the address, the time with time zone, the request id or a picture, phone or computer, signed in as whom. Then do exactly that on a test copy, with the same kind of account and the same amount of data. If it does not happen, change one difference at a time: account, data, browser, width, network, time zone, version, how many at once.

Never copy people's data to your computer for this. Copy the shape: 50,000 invented orders instead of 50,000 real ones.

### 3. Which part is it?

Ask each part alone. The first one that answers wrongly is where you look.

```bash
curl -sS -m 10 -o /dev/null -w '%{http_code} after %{time_total}s, first byte %{time_starttransfer}s\n' https://example.com/orders/812
curl -sS -m 10 -i https://example.com/health        # answers without the database
psql "$DATABASE_URL" -X -c 'select 1' -c '\timing on' -c 'select count(*) from orders where day = current_date'
```

| What you see | It is |
|---|---|
| The answer from the server is right, the page shows it wrong | the **page**: console, network list |
| Status 500, or the wrong answer already in `curl` | the **server**: log lines of this request id |
| Server waits, processor idle | the **database** or **somebody else's service**: what is the last log line? |
| `/health` fast, one page hangs | one call without a time limit |
| Nothing arrives at all | name, certificate, firewall, or the server is not running |

**Network list** (browser, F12, Network; in Playwright `page.on("response")` and `page.on("requestfailed")`): read it from the top and take the **first** red or odd line. Later ones are mostly results of it. Look at four things: status, type, time, size. A script with status 200 and type `text/html` is a page that stands in for a missing file.

**Logs by request id**: every request gets an id, it is in each log line and in the answer (`errors-and-logs` shows how). Then one line tells the story:

```bash
grep '"id":"knock-1"' app.log | cut -c1-200
# {"id":"knock-1","what":"start /price"}
# {"id":"knock-1","what":"ask rates"}         and nothing after it: this call never came back
```

### 4. Read a trace from the right end

```text
Error: order 812 cannot be shown
    at showOrder (src/app.ts:4:21)
  [cause]: TypeError: Cannot read properties of undefined (reading 'cents')
      at <anonymous> (src/order.ts:3:59)        <- here
      at Array.reduce (<anonymous>)
```

- Take the deepest `[cause]`, then the first line in it that is **your** file. Lines with `node:` or `node_modules` are the way there.
- "undefined (reading 'cents')" means: the thing **before** `.cents` is missing. Ask where it comes from, not how to silence it. A `?.` here shows a wrong total instead of an error.
- Line numbers in a built file mean nothing? Start with `node --enable-source-maps`. For the browser upload the source maps to your error tool, don't publish them.
- The server ends by itself with exit 1: a promise without `await` and without `catch`. One failed mail stops Node for everybody.

### 5. The special cases

```bash
node scripts/try-faults.mjs demo /tmp/faults     # five small broken programs: see it, find it, mend it
node scripts/db-faults.mjs demo /tmp/faults      # two in a throwaway PostgreSQL
```

- **Queries that hang.** `psql "$DATABASE_URL" -X -f scripts/who-blocks.sql` only reads. Look at `first_in_line`: often a program with `idle in transaction`, which opened a transaction and went off to send a mail. An `alter table` that waits for it makes every later visitor wait too. After a yes: `pg_cancel_backend(pid)`, and if it is idle in transaction `pg_terminate_backend(pid)`. For good: no mails or web calls inside a transaction, `lock_timeout` before each change of a table, and for the app's user `alter role app set idle_in_transaction_session_timeout = '30s'` and the same with `statement_timeout = '15s'` (both count from the next connection on). Nobody waits, but it is slow? That is `queries-and-indexes`.
- **Only sometimes.** Mostly two at the same moment, a full pool, or an old answer from a cache. Raise the rate until it fails every time: `node scripts/knock.mjs ask http://localhost:3000/orders --times 200 --at-once 20`. "Look, then write" in two steps is the usual cause: let the database keep the rule (`unique`, or one `update ... where left > 0`).
- **Only on phones.** Take the same width **and height** (390 x 664, the browser's bars are open), touch on. Ask what lies on the button: `document.elementFromPoint(x, y)`. Other usual ones: shown only on hover, `100vh` under the browser's bar, a field below the keyboard, dates that Safari reads differently, no memory for a 12 megapixel picture. A real iPhone needs a Mac or a rented phone; say so if you had none.
- **Works here, not there.** Print the same six lines in both places and compare: `node -v`, the time zone (`Intl.DateTimeFormat().resolvedOptions().timeZone`), `git rev-parse HEAD`, the **names** of the environment variables (never the values), database version and last migration, big and small letters in file names (Linux tells `Logo.png` from `logo.png`).
- **After an update.** Somebody still has the old page open. Keep the old files of the last releases, answer 404 for a missing file instead of the start page, and let old and new code live with the same database for one release. An old service worker: see `installable-app-and-offline`.
- **Memory that grows.** Warm up, then measure three times with equal work. A rise that ends is a cache, a rise each time is a leak. On a test copy: `node --heapsnapshot-signal=SIGUSR2 server.mjs`, `kill -USR2 PID`, work, `kill -USR2 PID`, then `node scripts/heap-diff.mjs compare FIRST SECOND` names what became more. Usual: a `Map` without a limit, a listener added per request, a timer never cleared. A snapshot holds people's data: delete it after.
- **Somebody else's service.** Look at its status page, then in your log how long its calls take. Every call out gets a limit: `fetch(url, { signal: AbortSignal.timeout(3000) })`, and a plan for "no answer". A payment that got no answer may have gone through: ask for its state with the same key before you try again.

### 6. Mend it

1. Say the cause as one sentence that can be wrong: "If the open report transaction is the cause, the page answers as soon as it ends."
2. Write the test that shows it. **See it red.** A test that was never red proves nothing.
3. Change **one** thing. Test again. No help? Take the change out before the next one.
4. Look for the same mistake in the rest of the code: `grep -rn "await fetch(" src | grep -v signal`.
5. Out to a few people first if you can, then all. Watch the number that was bad for an hour.

### 7. Words, and what is learned

First message, before you know the cause:

> Since 14:10 orders cannot be opened. Your orders are safe, and new ones are being saved. We are on it and write again at 15:00.

Write "safe" only if you looked. After it: what happened, whom it hit, whether they have to do something, and what they get back if they lost something. No "some users may have experienced". Was personal data seen by the wrong person? Then stop and get the person in charge today; in many countries there is a deadline of days.

Then five lines in the project, for example in `docs/faults.md`: when and how long, who noticed first (we or they?), cause, what we changed, what would have shown it in 5 minutes. The last line is the next task.

## Good and bad

| What people notice | First look | Often it is |
|---|---|---|
| Page stays white | Console, first red line | A script error, or HTML instead of a script |
| Button does nothing | Network list while pressing. No line at all? `elementFromPoint` | Something lies on it, or an error before the call |
| Turns and turns | `/health`, then last log line of the request | A call without a time limit, a lock |
| All slow at once, processor idle | `who-blocks.sql` | Lock queue, all connections taken |
| All slow at once, processor full | Which address came more often? | One new query without an index, a robot |
| Fails now and then | `knock.mjs` with `--at-once 20` | Look-then-write, pool too small |
| Only some people | What do their accounts share? | Old data, an empty field, a right, a language |
| Signed out all the time | Cookie in the network list | Changed secret, wrong domain, clock |
| Wrong day or hour | Time zone in both places | A date formatted without `timeZone` |
| Since the update, better after loading again | Type and status of the scripts | Old page, new files |
| Slower every hour | Memory after equal work, three times | A list that only grows |
| Broken since today, no update | Certificate, expired key, full disk, changed service | A date that came |
| Restart helps for a day | Save step 1.2 before the next one | A leak: memory, connections, files |

## Look

- Run the red test on the old version once more, and on the new one. Show both outputs.
- Do the case from step 2 again by hand, on a phone width of 390 and at 1280, and make a picture of each.
- `node scripts/knock.mjs ask URL --times 200 --at-once 20` on the test copy: one kind of answer, all 200.
- After a lock: `who-blocks.sql` shows no row under 1.
- Take the debug lines out again.
- Points out of 10. **10**: people could work again within minutes, the cause is one sentence with proof, the test was red and is green, same mistake searched elsewhere, people told, and next time an alarm rings before a person writes. **7**: mended and tested, but nobody would notice it sooner next time. **3**: restarted, and it works again for now. Mend the weakest part first, then look again.

## Works well with

`diagnosing-bugs`, `errors-and-logs`, `deploy-and-go-back`, `queries-and-indexes`, `tests-that-matter`, `webapp-testing`, `fast-pages`, `backups-and-restore`, `security-best-practices`.

Another stack: parts 1 to 3, 6 and 7 and the SQL stay the same; for memory use the tool of your language (Python `tracemalloc`, Java heap dump, Go `pprof`).

Tried with Node 22.24, PostgreSQL 16.16, Playwright 1.63 with Chromium on Linux: seven faults (silent service, time zone, old files, memory, covered button, lock queue, double booking), each from red to green with one change.
Not tried: a real iPhone or Safari, macOS and Windows, a real live app under load, the certificate, sign-in and cache cases, error tools with uploaded source maps.
