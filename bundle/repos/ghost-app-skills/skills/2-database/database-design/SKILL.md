---
name: database-design
description: "Plan the tables of an app: turn plain sentences into tables, keys, links and rules that keep bad data out. Use when somebody says 'I need a database', 'what tables do I need', 'where do I save users, orders or bookings', 'two people got the same appointment' or 'prices are off by a cent', and before a new app saves anything. Covers money, times, deleting, owners and history, with a full booking app in SQL."
---

# Database design

At the end you have one SQL file that makes the tables, a list of plain sentences the person can say yes or no to,
and a test that proves that bad rows are refused by the database itself, not only by the form.

## Do it

1. **Write sentences first**, with the person, 8 to 20 of them, in their own words: "A customer books a service with a worker at a time." "A worker cannot be in two bookings at once." Ask only what changes the tables: can there be more than one? may it be empty? what happens when it is deleted? who may see it?

2. **Turn sentences into tables.**
   | In the sentence | In the database |
   |---|---|
   | a thing (customer, service) | a table, plural name, small letters and `_` |
   | "has a name, a price" | a column with `not null` unless "may be empty" was said |
   | "belongs to one place" | `place_id bigint not null references places` on the side of the many |
   | "many workers do many services" | a table between them, both ids together are its key |
   | "never two the same" | `unique`, or a unique index on `lower(email)` |
   | "only these four states" | `text` with `check (status in (...))` |
   | "between 5 and 600 minutes" | `check (minutes between 5 and 600)` |
   | "never at the same time" | an `exclude` rule over a time range |

3. **Keys.** `id bigint generated always as identity primary key` in every table. Ids that leave the house (links in emails, public pages) get a second column `public_code uuid not null unique default gen_random_uuid()`. A hard to guess id does not replace the check whose row it is. With Supabase the person's key is the `uuid` from `auth.users`.

4. **Links.** Every link has `references` and an index that begins with its columns. PostgreSQL makes the index for a primary key and `unique`, but not for a link. Say what happens on delete:
   | `on delete` | For |
   |---|---|
   | `restrict` | money and anything with a history: refuse |
   | `cascade` | parts that mean nothing alone, like the lines of a list |
   | `set null` | "who changed it", when the note must stay |

   Two links that must fit together (a worker OF THIS place) are one link over two columns:
   ```sql
   -- in workers:   unique (place_id, id)
   -- in bookings:
   foreign key (place_id, worker_id) references workers (place_id, id)
   ```

5. **Money** is `bigint` in the smallest coin: 32.50 is `3250`, next to it `currency` as three letters. Not every currency has two places after the point (yen has none), so ask the payment service how many. Copy the price into the order or booking: tomorrow's price list must not change yesterday's bill. Payments are one row for each movement, money back is a minus row, the balance is the sum. Round once for each line, then add up the rounded lines.

6. **Times.** A moment ("booked at", "starts at") is `timestamptz`. A birthday is `date`. A clock on the wall ("open Mondays at 9") is `time`, with the zone name of the place, `Europe/Berlin`, never `+01:00`, because summer time moves it. The database turns one into the other:
   ```sql
   select timestamp '2027-03-28 10:00' at time zone 'Europe/Berlin';  -- 08:00 UTC, one day earlier it was 09:00 UTC
   ```

7. **Who owns a row?** For each table there is a way of links to one person or team. Write it down: `payments -> bookings -> places -> owner_id`. More than two steps: put the `place_id` into the table too, with the double link of step 4. All later safety checks need this column.

8. **Deleting.** Decide for each table, not once for all:
   - Really delete: drafts, lists, likes. Simple and what people expect.
   - Hide (`left_at`, `hidden_at timestamptz`): old rows still name it. Then every list needs `where hidden_at is null`, and the unique rule becomes `create unique index ... where hidden_at is null`.
   - Forget a person: empty the email, change the name to "Former customer", keep the booking and the money. What has to be kept, and for how long, is a question for the law of their country. Say so, do not guess.

9. **History.** Where people ask "who changed that?", let a trigger write old and new values into a table of changes. The server says who it is inside the transaction: `select set_config('app.person_id', $1, true)`.

10. **Write the file.** Start from `scripts/booking.sql` (9 tables, every rule of this page, runs as it is). Then run on a try-out database, never the real one:
    ```bash
    psql "$TRY_DATABASE_URL" -X -v ON_ERROR_STOP=1 -f schema.sql
    psql "$TRY_DATABASE_URL" -X -f scripts/schema-check.sql     # what usually hurts later: links without index, money with a point
    psql "$TRY_DATABASE_URL" -XAt -f scripts/read-back.sql      # the tables as plain sentences
    ```
    Give the sentences to the person: "Each row of bookings belongs to exactly one row of people." A "no" here costs minutes, after launch it costs days.

11. **The rule catches it, the app explains it.** Do not ask "is it free?" and then write. Write, and turn the refusal into a sentence (tried with `pg` 8.23.1):
    ```ts
    try { await pool.query("insert into bookings (...) values ($1, $2, ...)", values); }
    catch (e: any) {
      if (e.code === "23P01") return { problem: "Somebody was faster. Please choose another time." };
      if (e.code === "23505") return { problem: "This email is already used." };
      throw e;
    }
    ```
    `23P01` is an `exclude` rule, `23505` unique, `23503` a link, `23502` empty, `23514` a check.

In Node with `pg`, `bigint`, `numeric`, `count(*)` and `sum()` arrive as text (`"3250"`), so `"3250" + 100` is `"3250100"`. Turn cents into a number at one place, right after reading.
MySQL and SQLite have no `exclude`; there the check stands in a transaction with a lock (`queries-and-indexes`).

## Try the scripts

```bash
node scripts/design.mjs demo out          # makes the booking app, 10 good rows, 10 bad ones, both checks: about 2 seconds
node scripts/temp-postgres.mjs demo out2  # only the helper: a throwaway PostgreSQL in a folder
```
They need Node 22 and the PostgreSQL programs on the computer (`initdb`, `psql`), but no running server and no account.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| Two customers at 10:00 | the app looked first and wrote later | `exclude using gist (worker_id with =, tstzrange(starts_at, ends_at) with &&)` |
| The bill is 0.01 off | price as `float` | whole cents in `bigint` |
| Appointments jump an hour in March | saved without zone, or `+01:00` | `timestamptz`, and the zone name of the place |
| Two accounts for Anna@ and anna@ | unique on the text as typed | unique index on `lower(email)` |
| Old bills change with the price list | price only in `services` | copy it into the booking |
| "Unknown worker" in old bookings | worker really deleted | hide with `left_at` |
| Tags as `"red,blue"` in one column | list pressed into text | a table between, one row for each tag |
| 60 columns, most of them empty | two things in one table | split: one table for each sentence |
| Everything in one `jsonb` | no rule can hold there | columns for what you search, join or count; `jsonb` for the odd rest |

## Look

Proof is a list of refused rows, not a drawing. Copy `scripts/design.mjs`, put your schema in, and write at least one "must not work" line for each rule with the code it must give. Then read `sentences.txt` next to the sentences of step 1 and tick them off. When a page exists, open it at 390 and 1280 pixels wide with the longest allowed name and the highest price.

Score out of 10: 2 for every sentence having its table or rule, 2 for bad rows refused, 2 for money and times as above, 2 for a clear owner of each row, 1 for deleting decided table by table, 1 for an empty `schema-check.sql`. A 10 is when the person says yes to all sentences and no bad row gets in with plain SQL. Mend the weakest first, then run it again.

## Works well with

`app-idea-to-plan` before it, `database-migrations` to change it later, `queries-and-indexes` when it gets slow, `row-rules-and-supabase` and `roles-and-teams` for who may see what, `forms-that-work` for the messages.

Tried here: PostgreSQL 16.16, Node 22.24.0, `pg` 8.23.1 on Linux.
Not tried: PostgreSQL 15, 17 and 18, macOS and Windows, a real booking app with visitors.
