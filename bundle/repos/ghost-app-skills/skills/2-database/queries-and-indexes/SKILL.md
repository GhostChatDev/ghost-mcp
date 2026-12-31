---
name: queries-and-indexes
description: "Make the database answer fast and right: joins, paging, search, counting, indexes, and two people at once. Use when somebody says 'the page loads slowly', 'the list takes ages', 'it was fast with test data', 'the last ticket was sold twice', 'numbers are wrong when many people use it', or when you write a list, a search field or a counter. Measures before and after on 100,000 rows and shows how to read EXPLAIN."
---

# Queries and indexes

At the end the slow question is known, measured before and after, and has the one index it needs.
What two people do in the same second comes out right, and there is a test for it.

## Do it

1. **Find the slow one, don't guess.** On the real database (this only reads):
   ```bash
   psql "$DATABASE_URL" -X -f scripts/find-slow.sql
   ```
   It lists the queries that took the most time in all (if `pg_stat_statements` is on), tables read from start to end, indexes nobody uses, and who waits for whom. No access? Log every query of one page view with its time.

2. **Count the questions of one page.** 50 orders and then one question for each customer is 51 trips. Tried here: 51 trips took 22 ms and one join 0.6 ms on the same computer; with 5 ms to the database that is about 277 against 6. Ask once:
   ```ts
   // a join, or a second question for all of them together
   await pool.query("select id, full_name from customers where id = any($1::bigint[])", [ids]);
   ```
   Any `await query` inside a `for` or `map` is a suspect. In Prisma it is `include`, in Drizzle `with`: turn on their query log and count.

3. **Read the plan** with real numbers, on a copy with as many rows as the real one:
   ```sql
   explain (analyze, buffers) select ...;   -- careful: analyze really runs it. For update or delete: begin; explain ...; rollback;
   ```
   Read from the innermost line outwards. Three things tell nearly everything:
   - `Seq Scan` with a big `Rows Removed by Filter`: it read 100,000 rows to keep 31. An index is missing.
   - `Buffers: shared hit=1108`: pages of 8 kB touched. Compare this number, it is the same on every computer. Milliseconds are not.
   - `rows=` guessed in the first bracket and real in the second far apart (100 times): run `analyze the_table;`.

4. **Make the index that fits the question.** Order of columns: first those with `=`, then the one you sort by, last the `id`.
   | Question | Index | Pages before, after |
   |---|---|---|
   | newest orders of one customer | `(customer_id, created_at desc, id desc)` | 1108, 31 |
   | email in any capitals | `(lower(email))`, and ask with `lower(email) = lower($1)` | 47, 3 |
   | the few open ones | `(created_at) where status = 'open'` | 1108, 33 |
   | a word inside a text, `ilike '%lamp%'` | `using gin (title gin_trgm_ops)` after `create extension pg_trgm` | 1108, 55 |
   | page 4,000 | `(created_at desc, id desc)` and paging by key | 1108, 4 |

   On a live table: `create index concurrently` (see `database-migrations`), otherwise nobody can write until it is done.

5. **Know when not.** No index for a column where most rows are wanted: summing up all "done" orders (99 of 100) read the same 1108 pages with and without it. None for tables of a few hundred rows, none that is the beginning of another one, none "to be safe": in the example the table weighs 9 MB and its indexes 14 MB, and every insert writes to all of them.
   An index is also ignored when the column is wrapped (`date(created_at) = ...`, `customer_id::text = ...`). Ask for a range: `created_at >= $1 and created_at < $2`.

6. **Page by key, not by offset.** `offset 79980` reads and throws away 79,980 rows, also with an index (1198 pages against 4), and when a row is added meanwhile, people see one twice. Give back the last row's place and ask from there:
   ```ts
   type Cursor = { at: string; id: string };
   async function ordersPage(customerId: string, after: Cursor | null, size = 20) {
     const { rows } = await pool.query(
       `select id, title, total_cents, created_at, created_at::text as at
          from orders
         where customer_id = $1 and ($2::timestamptz is null or (created_at, id) < ($2, $3::bigint))
         order by created_at desc, id desc limit $4`,
       [customerId, after?.at ?? null, after?.id ?? null, size + 1]);   // one more: is there a next page?
     const page = rows.slice(0, size), last = page.at(-1);
     return { page, next: rows.length > size && last ? { at: last.at, id: last.id } : null };
   }
   ```
   Keep the time as text. A JavaScript `Date` cuts off the microseconds: with it, 23 of 78 rows came back in our try, and nobody got a message. `customerId` comes from the session, never from the address of the page. Check `size` on the server (1 to 100).

7. **Counting.** "38,412 results" reads everything each time. Show "1,000+" with `select count(*) from (select 1 from orders where ... limit 1001) t`, or a guess for a whole table: `select reltuples::bigint from pg_class where relname = 'orders'`.

8. **Search.** Up to some 100,000 rows PostgreSQL is enough: `pg_trgm` for parts of words and names (from 3 letters on), `create index on orders using gin (to_tsvector('english', title))` for whole texts with word forms: `where to_tsvector('english', title) @@ websearch_to_tsquery('english', $1)` finds "lamp" for "lamps". In `ilike`, put a `\` before `%`, `_` and `\` in what the person typed, and still give it as a parameter.

9. **Two people at once.** "Look, then write" is wrong, also inside `begin ... commit`: one seat, two tickets sold. What holds:
   | Case | Way |
   |---|---|
   | take one from a stock | `update events set seats_left = seats_left - 1 where id = $1 and seats_left > 0 returning seats_left`; 0 rows means sold out |
   | thinking between looking and writing | `select ... for update` first, in one transaction |
   | a form open for minutes | `update ... set version = version + 1 where id = $1 and version = $2`; 0 rows: "someone changed this" |
   | workers sharing a list of tasks | `for update skip locked limit 1` |
   | "only one of these may exist" | a `unique` or `exclude` rule (`database-design`) |

   Lock rows always in the same order (small id first), or PostgreSQL stops one of the two with `40P01`. Run such a transaction again from the top, up to 3 times:
   ```ts
   async function inTransaction<T>(work: (db: PoolClient) => Promise<T>, tries = 3): Promise<T> {
     const db = await pool.connect();                      // the SAME connection for all steps, not pool.query
     try {
       for (let n = 1; ; n++) {
         try { await db.query("begin"); const r = await work(db); await db.query("commit"); return r; }
         catch (e: any) {
           await db.query("rollback");
           if (n >= tries || !["40P01", "40001"].includes(e.code)) throw e;
         }
       }
     } finally { db.release(); }
   }
   ```
   No email, payment or other web request inside: it may run twice, and everybody waits for it (`jobs-webhooks-and-emails`).

## Try the scripts

```bash
node scripts/measure.mjs demo out      # 100,000 orders, 8 slow questions, before and after: result.md and plans.txt, about 8 s
node scripts/two-people.mjs demo out   # two connections step by step: the double sale, the four ways that hold, a deadlock
```
Node 22 and the PostgreSQL programs, no server, no account. For your own query add a line to `CASES` in `measure.mjs`.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| Fast with 20 rows, 8 s after a year | whole table read | step 3 and 4, test with 100,000 rows |
| Every row of a list adds time | N+1 | one join, or `= any($1)` |
| Page 200 is slower than page 1 | offset | by key |
| An item twice or missing while scrolling | sorted only by time, or time as `Date` | sort by time and `id`, time as text |
| Totals too high after a join | two "many" tables joined, rows multiply | sum each one in its own subquery, then join |
| Sold twice | look, then write | one `update` with the condition |
| All stand still for a while | a long transaction holds a row | make it short, see part 5 of `find-slow.sql` |
| An index and still slow | wrapped column, or most rows wanted | write the question so that it fits, or leave the index out |

## Look

Put three lines into the pull request: the question, pages and time before, pages and time after, from `explain (analyze, buffers)` on at least 100,000 rows. Same rows as before? Compare both answers. Then open the page at 390 and 1280 pixels, scroll through three pages of the list and count the questions in the log: under 10 for one view.

Score out of 10: 3 for pages touched near the number of rows shown, 2 for no N+1, 2 for the two-people test, 2 for same rows as before, 1 for no useless index. A 10 is: the list feels the same with 100 and with 100,000 rows. Mend the weakest first and measure again.

## Works well with

`database-design`, `database-migrations` to bring an index to the live app, `dashboards-and-tables`, `fast-pages`, `jobs-webhooks-and-emails`, `diagnosing-bugs`.

Tried here: PostgreSQL 16.16, Node 22.24.0, `pg` 8.23.1, 100,000 rows that fit into memory.
Not tried: Prisma and Drizzle, tables larger than the memory, copies for reading, other PostgreSQL versions.
