---
name: database-migrations
description: "Change the tables of a live app without stopping it and without losing data: add, fill, switch, remove. Use when somebody says 'add a column', 'rename this field', 'split the name', 'change the type', 'the deploy broke the database', 'the site hung while the database was updated', or before any ALTER TABLE on real data. With a small migration runner in Node and a try-out with live visitors."
---

# Database migrations

At the end every change of the tables is a numbered SQL file that ran once in each database, in the same order.
The app stayed open while it ran, the old code kept working beside the new, and no value was lost.

## Do it

1. **Use what the project has.** Look for `prisma/migrations`, `drizzle`, `supabase/migrations`, `db/migrate` or `alembic`. If there is one, write the file its way and read the SQL it makes before it runs: some tools make "drop column, add column" out of a rename, which deletes the data. Nothing there? Copy `scripts/migrate.mjs` into the project (one file, needs only `psql`):
   ```bash
   node scripts/migrate.mjs new add_phone_to_people   # makes migrations/0007_add_phone_to_people.sql
   node scripts/migrate.mjs status                    # what ran, what waits
   node scripts/migrate.mjs up                        # runs what waits; DATABASE_URL comes from the environment
   ```
   Nobody changes tables by hand in the web page of the database any more. An old database made by hand gets its present state as `0001_start.sql` (`pg_dump --schema-only --no-owner`), and there, once, `node scripts/migrate.mjs mark 0001_start.sql`: it is noted as done and not run. New databases run it.

2. **Never edit a file that ran.** Write a new one. The runner keeps a checksum and refuses.

3. **Ask one question of each file: does the code that runs NOW still work after it?** During a deploy old and new code run side by side for minutes, and phones keep old pages for days. If the answer is no, cut the change into pieces:

   | Step | Database | Code |
   |---|---|---|
   | 1 add | new column, may be empty; a trigger keeps old and new the same | old |
   | 2 fill | old rows, 5,000 at a time, commit after each | old |
   | 3 prove | `check (...) not valid`, then `validate`, then `not null` | old |
   | 4 switch | nothing | new code reads and writes only the new column |
   | 5 remove | days later: trigger and old column away | nobody uses the old one |

   A whole example that runs is in `scripts/example/0001` to `0006`: a price moves from `12.34` to whole cents. The same five steps do for a rename, a new type, splitting a name, or moving a column into another table.

4. **Know what is quick.** Tried on PostgreSQL 16 with 300,000 rows. "Rewrites" means: the whole table is written new, and nobody can read or write until it is done.

   | Change | What happens | On a big live table |
   |---|---|---|
   | add a column, also `not null default 5` or `default now()` | at once | fine |
   | add a column with `default gen_random_uuid()`, `generated ... stored`, or `as identity` | rewrites | add it empty, set the default, fill |
   | `varchar(50)` to `varchar(100)` or `text` | at once | fine |
   | `int` to `bigint`, longer to shorter `varchar` | rewrites | the five steps |
   | `set not null`, `add check (...)` | reads all rows, all others wait | `not valid` first, then `validate` |
   | `add foreign key` | reads all rows, writers wait on both tables | `not valid` first, then `validate` |
   | `create index` | writers wait | `create index concurrently` |
   | drop or rename a column | at once | breaks the old code: only as step 5 |

5. **Never wait long for a lock.** A slow report reads the table, your quick `alter table` waits behind it, and then every visitor waits behind you. In our try they stood still for 1,505 ms, as long as the report. With `set local lock_timeout = '3s'` the change gives up, lets the others through and tries again. The runner does that for each file, 8 tries.

6. **`create index concurrently` cannot stand in a transaction.** Give it a file of its own:
   ```sql
   -- no transaction
   drop index concurrently if exists orders_of_customer;
   create index concurrently orders_of_customer on orders (customer_id, created_at desc);
   ```
   If it breaks off, a broken index stays behind that is used by nobody and slows every insert. That is why the first line drops it. The runner names broken ones at the end.

7. **Fill in pieces.** One `update` of 5 million rows holds all of them until the end. `scripts/example/0003_fill_price_cents.sql` walks along the primary key, 5,000 rows, commit, a short pause, and can be started again at any time because it takes only empty rows.

8. **Order with the code.** Adding: database first, then code. Removing: code first, then database. Run migrations as one step of the deploy, before the new code starts, not from each server on its own at start (the runner has a lock for that case). Use the direct address of the database, not the pooler's.

9. **Before it touches real data:**
   - Run it on a copy made from last night's backup, with the real number of rows, and note how long it took.
   - Make a fresh backup and know how to get it back (`backups-and-restore`).
   - Show the person the file and the plan in two sentences. Anything with `drop`, `delete`, `truncate` or a type change on real data runs only after a clear yes to exactly this change.

10. **Going back.** Until step 5 it is easy: put the old code back, the database fits both. After a `drop` there is no way back except the backup, and that loses what came in since. So don't write "down" files for production, write the next file that mends it. If a file failed:
    - in a transaction (the normal case): nothing of it is there. Mend the file, run `up` again.
    - `-- no transaction`: look what is there, make the file able to run twice, run `up` again.
    - it worked but the app is broken: old code back first, then think.

## Try the scripts

```bash
node scripts/migrate.mjs demo out        # two runners at once, a mistake, a locked table, a changed file, an old database: about 6 s
node scripts/live-change.mjs demo out2   # 200,000 prices move to cents while old and new code ask all the time: about 12 s
```
What came out here: six steps, 1,656 questions of the old code and 512 of the new, 0 mistakes, longest wait 27 ms. In one step (`alter column type`): everybody stood still for 322 ms with 200,000 rows, and it grows with the table.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| The site hangs for a minute after a deploy | `alter table` waited for a lock, all others behind it | `lock_timeout` and try again |
| Errors for five minutes, then fine | column gone before the last old server was | code first, remove days later |
| "column does not exist" in one place only | somebody changed that database by hand | everything through files, `status` shows it |
| Names are empty after a rename | the tool made drop and add | read the SQL first, use the five steps |
| Two people both made `0012` | branches | the newer one takes the next number before merging |
| The update never ends | millions of rows in one go | pieces of 5,000 with a commit |
| The index is there and is not used | broken off halfway, invalid | drop it concurrently, make it again |
| Tests are green, live fails | tests start with empty tables | try it on a copy of the real data |

## Look

Three proofs: `status` says the same in the try-out and the live database; the old code's tests pass on the NEW tables (check out the last release, run them); counts before and after agree, for example `select count(*), count(price_cents) from products`. While it runs, watch who waits: part 5 of `find-slow.sql` in `queries-and-indexes`. After it, open the three most used pages at 390 and 1280 pixels and save something once.

Score out of 10: 3 for old code working after every file, 2 for tried on a copy with real size, 2 for no lock over 3 seconds, 2 for a backup that was really read back, 1 for the removal planned with a date. A 10 is: nobody noticed. Mend the weakest first, before it runs.

## Works well with

`database-design`, `deploy-and-go-back`, `backups-and-restore`, `queries-and-indexes`, `row-rules-and-supabase` (a new table needs its rules in the same file), `errors-and-logs`.

Tried here: PostgreSQL 16.16 and its psql, Node 22.24.0, on Linux, both demos several times.
Not tried: a hosted database with a pooler, tables over 300,000 rows, Prisma, Drizzle, Supabase CLI and other migration tools, other PostgreSQL versions.
