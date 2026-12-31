---
name: api-design
description: "Plans the addresses, answers and errors an app and its server use to talk to each other (an API). Use when somebody says 'make an API', 'connect my app to the server', 'which routes do I need', 'the button made two orders', 'the list is slow or skips things', 'the error message says nothing', 'block people who send too much', or when an old app must keep working after a change."
---
# API design

At the end you have a short table of routes, one shape for every answer and every error, lists with pages, limits for each person,
and requests that can safely arrive twice. It is written down in one file that a script checks.

Example in this skill: neighbours lend tools to each other. How the server code around it looks: `server-with-node`.

## Do it

1. **Write what people do, then name the things.** "Ana looks for a drill, borrows it for 3 days, brings it back." Things: `tools`,
   `loans`. A route is a thing, in the plural, in small letters. The method is the verb.

   | What a person does | Route | Good answer | What can go wrong |
   |---|---|---|---|
   | look at tools | `GET /v1/tools?limit=20&after=...` | 200 `{ data, next }` | 400 |
   | open one | `GET /v1/tools/{id}` | 200 the tool | 404 |
   | borrow | `POST /v1/loans` | 201 the loan, `Location` header | 404, 409 tool is out, 422 |
   | change the note | `PATCH /v1/loans/{id}` | 200 the loan | 404, 422 |
   | bring back | `POST /v1/loans/{id}/return` | 200 the loan | 404 |
   | delete a tool | `DELETE /v1/tools/{id}` | 204 nothing | 404, 409 still lent |

   Every route can also answer 401, 429 and 500. A step that is more than "change a field" gets its own small route (`/return`),
   because it has its own rules. No `/getTools`, no `/loans/create`. At most one thing inside another: `/tools/{id}/loans`.
2. **Decide if you need routes at all.** One Next.js app that only talks to itself can use server functions. Make routes when a phone
   app, a partner, a webhook or a script also asks. The rules below for input, owner and "twice" are the same in both.
3. **Use few status codes, always with the same meaning.**

   | Code | Means | The app does |
   |---|---|---|
   | 200, 201, 204 | done, made, done with nothing to show | go on |
   | 202 | taken, done later; the answer has an address to ask for the state | show "working on it" (`jobs-webhooks-and-emails`) |
   | 400 | cannot be read: broken JSON, bad `limit` | a bug in the app, log it |
   | 401 | not signed in | go to the sign-in page |
   | 403 | signed in, may see it, may not do this | say who can |
   | 404 | not there, **or not theirs** | say it is gone |
   | 409 | the state does not allow it: tool is already out | load again, explain |
   | 413, 415 | too big, wrong kind | say the limit |
   | 422 | readable, but a field is wrong | show the text beside the field |
   | 429 | too many requests, with `Retry-After` in seconds | wait that long |
   | 500, 503 | our fault, busy | try again, waiting longer each time |

   Never 200 with `{ "error": ... }` inside: monitors, caches and retries believe the number.
4. **One shape for all errors**, `content-type: application/problem+json` (the standard RFC 9457, plus our own `code`,
   `request_id` and `errors`):
   ```json
   { "type": "/problems/check_your_input", "title": "Some fields need a change.", "status": 422,
     "code": "check_your_input", "request_id": "0da528f3-...",
     "errors": [{ "field": "days", "code": "out_of_range", "message": "Choose 1 to 14 days." }] }
   ```
   The app decides by `code`, never by the text. Name all wrong fields in one answer, not one by one. The text says what to do next.
   Never send a database message, a file path or a stack. Those go to the log with the same `request_id` (`errors-and-logs`).
5. **Lists always have pages.** `limit` from 1 to 100, 20 if nothing is said. The answer is `{ "data": [...], "next": "..." }`, and `next` is
   `null` at the end. The cursor `next` holds the last row's sort values, so new rows don't push others onto the next page twice:
   ```sql
   select id, name, created_at, created_at::text as at from tools
   where $1::timestamptz is null or (created_at, id) < ($1::timestamptz, $2::uuid)
   order by created_at desc, id desc
   limit $3;  -- ask for limit + 1: the extra row says if there is a next page
   ```
   Put `at` (the text) into the cursor, not a JavaScript `Date`. A `Date` keeps only thousandths of a second, PostgreSQL keeps millionths. In
   our test with 100 rows written close together, the `Date` cursor lost one row, the text cursor none. Index: `(created_at desc, id desc)`.
   The cursor is not a secret and not a proof: check it like any input, and filter by owner in the query as always.
6. **The same request twice does it once.** Phones lose the net after the server did the work, people click twice. For every POST that makes or
   pays something, the app makes one random key per intention (`crypto.randomUUID()` when the form opens, not on each click) and sends
   `Idempotency-Key`. The server keeps key and answer in the same transaction as the work:
   ```sql
   create table idempotency_keys (
     user_id text not null, key text not null check (length(key) <= 200), request_hash text not null,
     status int, answer jsonb, created_at timestamptz not null default now(), primary key (user_id, key));
   ```
   In one transaction: `insert ... on conflict do nothing`. One row inserted: do the work, save status and answer, commit. No row inserted: read the
   old row, compare the SHA-256 of method, address and body, send the old answer (or 422 `key_used_before` if it was another request). A second request
   in the same moment waits at the insert until the first is done. Something failed: roll back, the key is free again. Delete keys
   older than 24 to 72 hours. If the work calls another service (money, email), give it a key too, and don't hold the
   transaction open while you wait for it: save "wanted", let a job do it.
7. **Limits for each person.** Count by user id when signed in, by address (IP) only when not. Of an IPv6 address count the first 64 bits only, one person has all the rest. Start values: 100 requests a minute in general, 5
   sign-in tries in 15 minutes, 10 a minute for things that cost money (AI, SMS, email). Over it: 429 and `Retry-After`. A counter in the
   server's memory is only right with one server; with several, count in PostgreSQL or Redis, or use the host's own limiter.
   Behind a proxy take the address from the header your host documents, because anyone can write `X-Forwarded-For`.
8. **The server never believes these from the client:** `user_id`, `owner_id`, `role`, `price`, `created_at`. It takes the person from the
   session and the price from the database. Unknown fields get 422, not silence. Every text has a longest length, every list a most.
9. **Changes that don't break old apps.** Phones keep old versions for months. Allowed at any time: a new route, a new field in an answer, a new
   optional field in a request. Breaking: taking away or renaming a field, a new must-have field, a new meaning, a new value in a status
   list that old apps don't know. For breaking ones make `/v2` for that route, let both run, write `Deprecation` and `Sunset` headers on the old one,
   count who still uses it, and switch it off after a date you told people. Dates go out as `2026-01-31T09:30:00Z`, money as whole cents with a currency,
   ids as text.
10. **Write it down and check it.** Keep `openapi.json` in the repository (or have your framework make it), then:
    ```sh
    node scripts/check-api.mjs openapi.json        # verbs in addresses, lists without pages, tokens in links, missing 401 ...
    REDOCLY_TELEMETRY=off npx @redocly/cli bundle openapi.yaml -o openapi.json   # first, if yours is YAML
    ```
    `x-public: true` on a route says "no sign-in is meant", `x-idempotent: true` says "twice gives the same anyway".

The whole example runs without a database: `node scripts/try-api.mjs demo out/` (16 checks, every request and answer in `out/talk.txt`),
`node scripts/try-api.mjs serve 8787` to play with it. Copy its shapes, not its memory lists.

With another stack only the wrapping changes: in Next.js these are `app/v1/loans/route.ts` files, in FastAPI or Rails normal routes.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| two orders after one click | no key, or a new key on every click | step 6, the key belongs to the opened form |
| "Something went wrong" and nothing else | server text thrown away, or none sent | `code` and `title`, and the `request_id` to tell support |
| wrong fields appear one after the other | the check stops at the first | collect all, answer once |
| the same card twice while scrolling | pages by number while new rows come in | cursor, step 5 |
| old phones show an empty page after a release | a field was renamed | give both names until nobody asks for the old one |
| someone reads others' loans by changing the id | the query asks only for the id | `where id = $1 and borrower_id = $2`, answer 404 |
| the app hammers the server when it is down | tries again at once | wait 1, 2, 4, 8 s plus a random part, at most 5 times |

## Look

1. `node scripts/check-api.mjs openapi.json` finds nothing.
2. Send these against the running server and read the answers, not only the numbers: no session, somebody else's id, `{`, an empty object, a
   text of 1 MB, `limit=100000`, an unknown field, the same POST five times at once, 200 requests in a row.
3. Break the net after "send" in the browser (`break-ui`, `webapp-testing`), send again: one loan in the database.
4. At 390 and 1280 pixels: each error is seen beside its field, in words your neighbour understands.

Score out of 10, 2 points each: routes are things; one error shape; lists have limits and cursors; twice does it once; nobody sees what is not
theirs. 10 means every request of point 2 was sent and answered as in the table. Mend the weakest first, then send all again.

## Works well with
`server-with-node`, `queries-and-indexes`, `forms-that-work`, `sign-in-and-sessions`, `roles-and-teams`, `jobs-webhooks-and-emails`, `errors-and-logs`, `app-for-android-and-iphone`

Tried: both scripts with Node 22.24; steps 5 and 6 with PostgreSQL 16.16 and `pg` 8.23.1 (8 requests at once gave one loan); YAML with `@redocly/cli` 2.99.0.
Not tried: Redis, limits across several servers, the `Deprecation` and `Sunset` headers with a real client.
