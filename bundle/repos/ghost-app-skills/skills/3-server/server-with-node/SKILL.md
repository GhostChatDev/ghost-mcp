---
name: server-with-node
description: "Builds a small, safe server for an app: takes a request, checks it, answers, and stops cleanly. Use when somebody says 'I need a backend', 'make a server', 'my server hangs', 'it crashes when somebody sends rubbish', 'people get errors while I deploy', 'health check', 'request timeout' or 'body too large', and before writing a route in Next.js, Express or Fastify. Comes with a ready one and its tests."
---
# Server with Node

At the end you have a server where every request goes the same way: read, check the input, who is it, may they, do it, answer.
Nothing waits for ever, nothing too big gets in, and a new version replaces the old one without a lost request.

## Do it

1. **Start from the small one.** `node scripts/server.mjs demo my-server` makes a folder with `server.mjs`, `server.test.mjs` and `package.json`, and
   runs the 11 tests. It is a shared shopping list, about 130 lines, no packages. Keep the frame `createApp`, change `memoryStore`, `checkItem`
   and `routes`. Already have Next.js, Express, Fastify or Hono? Keep it, and check steps 2 to 8 there.
2. **One order for every request.** Cheap checks first, so that strangers cost nothing:

   | Step | Question | If not |
   |---|---|---|
   | route | is there such an address, with this method? | 404, 405 with `Allow` |
   | who | is the session known and not over? For changes with a cookie: does it come from our own page? | 401, 403 |
   | read | is it JSON, and at most 100 KB? | 415, 413, 400 |
   | check | is each field there, of the right kind, in its limits, and no field too many? | 422 with all fields |
   | may | is this list theirs? | 404, the same as "not there" |
   | do | one function that talks to the database | 409 |
   | answer | one shape, one `x-request-id`, one line in the log | 500 without the reason |

   A route is then only a row, so no step can be forgotten:
   ```js
   { method: "POST", path: /^\/v1\/lists\/(?<list>\w{1,40})\/items$/, may: member, input: checkItem,
     run: async (c) => ({ status: 201, body: await store.add(c.params.list, c.user, c.input.text, c.signal) }) },
   ```
   Without `open: true` a route needs a session. The safe way is the one you get when you write nothing.
3. **Go on only with what was checked.** `checkItem` gives back a new object `{ text }`, not the input. So `{ "text": "x", "by": "ben" }` can never write
   somebody else's name. The user comes from the session, never from the body (online the cookie is `__Host-session`, see `sign-in-and-sessions`). A library like zod does the same; keep the limits.
4. **Give every wait an end.** Node's own defaults are long (300 s for a whole request), and the `pg` pool waits for a free connection without end:

   | What | Value to begin with | Where |
   |---|---|---|
   | headers are there | 10 s | `headersTimeout` |
   | whole request is there | 20 s (uploads: their own route) | `requestTimeout` |
   | how often Node looks at both | 2 s (default 30 s) | `connectionsCheckingInterval` |
   | our work | 8 s, then 503 | `AbortController`, its `signal` goes to every call |
   | another service | 5 s | `fetch(url, { signal: AbortSignal.any([c.signal, AbortSignal.timeout(5000)]) })` |
   | a free database connection | 2 s (default: for ever) | `connectionTimeoutMillis` |
   | one query | 5 s | `statement_timeout` |
   | a transaction where nothing happens | 10 s | `idle_in_transaction_session_timeout` |
   | an open connection without a request | 65 s, longer than the proxy in front (often 60 s) | `keepAliveTimeout` |

   ```js
   const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 10, connectionTimeoutMillis: 2000,
     statement_timeout: 5000, idle_in_transaction_session_timeout: 10_000 });
   pool.on("error", (e) => console.error(e)); // without this line a lost idle connection ends the whole program
   ```
   `statement_timeout` stops the query in the database. The 503 alone only stops our waiting, the query would go on. Work over 5 seconds is a job:
   answer 202 and see `jobs-webhooks-and-emails`.
5. **Limit the body twice.** Refuse by `Content-Length` first, then count the bytes while reading, because the header can lie or be missing. Never `JSON.parse`
   before the limit. Files never come through this door, see `file-uploads-and-storage`.
6. **Two health pages.** `/health/live`: the program answers. No database here, else a short database break makes the host restart all servers.
   `/health/ready`: may I get visitors? Asks the database, gives 503 when it is away or when we are stopping. Neither tells a version or a reason;
   the reason is in the log.
7. **Stop cleanly.** The host sends `SIGTERM` at every new version. Then: `/health/ready` says 503, wait `DRAIN_MS` (0 at home, 5000 behind a load balancer),
   take no new connections, let running requests end (at most 10 s), close the database, exit 0. The host must wait longer than both together
   before it kills, see `deploy-and-go-back`. In a container start with `CMD ["node", "server.mjs"]`, not with `npm start`: here a SIGTERM to
   `npm` ended npm, and the server behind it ran on and never heard of it.
8. **On an unknown error, stop.** An error inside a request gives 500 and the server goes on. An `uncaughtException` means nobody knows the state: write it down,
   stop as in step 7, exit 1, let the host start a new one. Never catch it and go on.
9. **Settings at the start.** Read every setting once, check it, and end with one clear sentence if it is missing. Better no start than an error at
   the first visitor. Keys: `secrets-and-keys`. Listen on `127.0.0.1` at home and `HOST=0.0.0.0` in a container; HTTPS is made by the host in front.
10. **Test over a real connection.** `createApp` takes the store and the limits, so a test can hand in a database that hangs or breaks. Port 0 gives a free
    port. Run `node --test`; while you work, `node --watch server.mjs`.

TypeScript: Node 22.18 and newer run a `.ts` file directly if it has only types, no `enum`. It does not check the types, so also run `tsc --noEmit`.
Next.js: the same order inside `route.ts` or a server action; the host does steps 6 and 7. Python or Go: other names, the same table.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| all pages hang, the server looks fine | the 10 database connections wait for each other | `connectionTimeoutMillis`; `client.release()` in `finally` |
| errors for some seconds at each release | killed in the middle, or `npm start` swallowed the signal | step 7 |
| "502" now and then for no reason | the proxy used a connection the server just closed | `keepAliveTimeout` longer than the proxy's |
| crash after one strange request | an `await` without `try`, `null` as body, a caller who hangs up in the middle, or `new URL(req.url, ...)` with the address `//` | one place that catches all, a check for "is it an object" |
| the page shows `relation "users" does not exist` | the error text went out | general words out, the reason into the log |
| restarts again and again | the live page asks the database | step 6 |
| somebody changes data from another website | cookie without a check where the request comes from | `SameSite=Lax` cookie and `Sec-Fetch-Site`, step 2 |

## Look

`node scripts/server.mjs demo out/` must end with `OK`. Then for your own routes, against the running server:

1. `curl -i` without a cookie, with an old one, with somebody else's: 401, 401, 404.
2. `curl -i -d '{' -H 'content-type: application/json' ...`, `null`, an unknown field, 1 MB: 400, 400, 422, 413.
3. Stop the database, ask: an answer within 8 s, no name of a table or machine in it, the full reason in the log under the same id. Start it again: works
   without a restart.
4. Ask 20 times a second while you send SIGTERM: every request that was taken gets its answer, `echo $?` says 0.
5. Open the page that uses it at 390 and 1280 pixels while the server is off: a sentence and a button "Try again", not an empty page.

Score out of 10, 2 points each: order kept in every route; limits on time and size; nobody reads or writes what is not theirs; stops cleanly; tests for the
bad cases too. 10 means all five were tried on this server today. Mend the weakest first, then look again.

## Works well with
`api-design`, `sign-in-and-sessions`, `roles-and-teams`, `queries-and-indexes`, `errors-and-logs`, `deploy-and-go-back`, `tests-that-matter`, `security-best-practices`

Tried: Node 22.24 with 11 tests, among them a slow caller, a hanging store and SIGTERM in the middle of a request; the three `pg` 8.23.1 limits on PostgreSQL 16.16;
`npm start` with npm 10.9. Not tried: Next.js, Express, Fastify, a real load balancer, Windows, many visitors at once.
