---
name: row-rules-and-supabase
description: "Make sure people see only their own data in Supabase or PostgreSQL: row level security, keys, file rules. Use when somebody says 'can others see my users' data', 'is my Supabase safe', 'RLS', 'new row violates row-level security policy', 'permission denied for table', 'my query gives back nothing', or before an app with Supabase goes live. Rules for each table, a test as a stranger, a list of the usual holes."
---

# Row rules and Supabase

At the end every table and every folder of files has a rule for who may read and write it, and a test that walks
in as a visitor, a stranger, a member and the owner. The stranger comes out with nothing.

With Supabase the browser asks the database directly. The key in the browser is public, everybody can copy it and send any question. So the rules in the database are not an extra, they are the only lock.

## Do it

1. **See what is open now.** Reads only:
   ```bash
   psql "$DATABASE_URL" -X -f scripts/find-holes.sql      # or paste it into the SQL editor of the project
   ```
   Every line with `hole` is mended before anything else. Supabase has its own list too, the security advisor in the dashboard. Look at both.

2. **Know the keys.**
   | Key | Where | What it can do |
   |---|---|---|
   | publishable (`sb_publishable_...`), older: `anon` | browser and app, public | only what grants and rules allow |
   | secret (`sb_secret_...`), older: `service_role` | only on the server | everything, no rule stops it |
   | database address with password | only server and migrations | everything |

   In Next.js the secret one never has a name that begins with `NEXT_PUBLIC_`. After a build, search what the browser gets: `grep -rlE "sb_secret_|service_role" .next/static dist` must find nothing. That does not find an older secret key, which is a long text beginning with `eyJ`: compare those with the dashboard. Was a secret key in the browser or in git? Make a new one and switch the old one off, deleting the line is not enough (`secrets-and-keys`).

3. **Write down who may do what**, one line for each table, before any SQL: "Books: members of the club read and add, only who added it changes it, that person or an owner deletes it."

4. **Two locks for every table, in the migration that makes it.** The grant says which kind of person may do what, and with which columns. The policy says with which rows.
   ```sql
   alter table books enable row level security;
   revoke all on books from anon, authenticated;                      -- older projects gave everything away by default
   grant select, delete on books to authenticated;
   grant insert (club_id, title, note) on books to authenticated;     -- added_by is filled in: default auth.uid()
   grant update (title, note) on books to authenticated;              -- club_id cannot be changed

   create policy "books of my clubs" on books for select to authenticated
     using (club_id = any (array(select private.my_clubs())));
   create policy "add to my clubs" on books for insert to authenticated
     with check (club_id in (select private.my_clubs()) and added_by = (select auth.uid()));
   ```
   `using` looks at the row that is there, `with check` at the row as it will be. One policy for each of select, insert, update, delete. Update and delete need a select policy too, or they find no row. Since autumn 2026 new tables in `public` have no grants for the Data API; a request then gives `42501`, and the mend is the right `grant`, not switching off the rules.

5. **Membership goes through a helper.** A rule on `club_members` that asks `club_members` ends in "infinite recursion detected in policy" (`42P17`). Put the question into a function in a schema the browser cannot reach:
   ```sql
   create function private.my_clubs() returns setof bigint language sql stable security definer set search_path = ''
     as $$ select club_id from public.club_members where user_id = (select auth.uid()) $$;
   revoke execute on function private.my_clubs() from public;
   grant execute on function private.my_clubs() to authenticated;
   ```
   Such a function runs with the rights of its owner. It answers only about `auth.uid()`, never about an id that was handed in. New functions can be called by everybody until you revoke it.

6. **Columns people must not set themselves** (`role`, `plan`, `credits`, `paid`) are left out of the grant. Only the server writes them, after the payment service said so. Roles never come from `user_metadata`: people can change that themselves. `app_metadata` they cannot, but it is old until the sign-in is renewed, so a table is better.

7. **Views and functions.** A view shows everything past the rules, unless it is made with `create view ... with (security_invoker = true)` (PostgreSQL 15 and newer). Materialized views have no rules: keep them out of `public`.

8. **Files.** Private bucket, the first folder is the owner: `CLUB_ID/photo.jpg` or `USER_ID/photo.jpg`.
   ```sql
   create policy "add photos to my clubs" on storage.objects for insert to authenticated
     with check (bucket_id = 'club-photos' and (storage.foldername(name))[1] in (select c::text from private.my_clubs() c));
   ```
   Reading and listing need a `select` policy, `upsert: true` needs insert, select and update. In a public bucket everybody who has the path gets the file, whatever the rules say. A signed link works until it runs out, for everybody who has it: make it short, for example 10 minutes. Sizes and types: `file-uploads-and-storage`.

9. **Fast rules.** Write `(select auth.uid())`, not `auth.uid()`: asked once instead of for each row. Tried here with 100,000 rows and no index: 17 ms against 97 ms. Helper with `= any (array(select ...))` and an index on `club_id`: 0.9 ms; a rule with `exists (select ... where m.club_id = books.club_id)`: 181 ms. The app still filters itself (`.eq("club_id", id)`), rules are a lock, not a search.

10. **Test it as a stranger**, in every pull request that touches a table. Copy `scripts/rules.mjs`, put your migration and your people in. It says for each try how many rows come back or "refused", and it also goes through every table there is, so a table added next month without rules turns the test red.

The whole example (6 tables, helpers, files) is `scripts/rules.sql`. With your own PostgreSQL and no Supabase: `references/without-supabase.md`.

## Try the scripts

```bash
node scripts/rules.mjs demo out    # 29 tries as visitor, stranger, member, owner and server, then 12 holes made on purpose: 2 s
```
`scripts/stand-in.sql` gives a plain PostgreSQL the roles `anon`, `authenticated` and `service_role`, `auth.uid()` and `storage.objects`. It is only for tests on your computer, never for a real project.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| Somebody else's data in the answer | rules off, or `using (true)` | step 4, `find-holes.sql` |
| An empty list, no error | rule finds no row, or the request goes out without sign-in | read the `role` in the token, then try the rule as that person |
| "permission denied for table" (`42501`) | the grant is missing | grant exactly the action |
| "new row violates row-level security policy" | `with check` says no, or `added_by` is not the person | send the right `club_id`, let `added_by` be filled in |
| A person made themselves "pro" | update on the whole row | grant only the harmless columns |
| Update says OK and nothing changed | 0 rows matched | ask for the row back, 0 rows is a message to the person |
| Everybody with an account sees everything | the rule asks only `auth.uid() is not null` | ask whose row it is, step 4 |
| Works for you, open for all | tried with the secret key or in the SQL editor, where no rule counts | test as the roles |
| Saving a club, then "not found" | not yet a member when reading it back | one function for both rows, like `create_club` |
| Guests without an account write | anonymous sign-in also has the role `authenticated` | check `(select auth.jwt()->>'is_anonymous')` where it matters |

## Look

`rules.mjs` for your own tables with `OK`, `find-holes.sql` with no `hole` line, and every `look` line answered in a sentence. Then once for real: two accounts in two browser windows (390 and 1280 pixels). Copy the address and the id of a private thing from the first into the second. You must see "not found", not the thing. Ask the Data API without sign-in for each table with the publishable key: empty or refused.

Score out of 10: 3 for a stranger and a visitor seeing nothing in every table, 2 for writes refused, 2 for no secret key in the browser, 1 for safe columns, 1 for files, 1 for the test running in every pull request. Under 10 the app does not go live with real people's data. Mend the weakest first.

## Works well with

`database-design` (who owns a row), `database-migrations` (rules in the same file as the table), `roles-and-teams`, `sign-in-and-sessions`, `secrets-and-keys`, `file-uploads-and-storage`, `security-best-practices`.

Tried here: all SQL on plain PostgreSQL 16.16 with roles set up the way Supabase does it, Node 22.24.0. Names of keys, the change of grants and the file rules were compared with Supabase's public pages in December 2026: read them again, they change.
Not tried: a real Supabase project, its Data API, sign-in, storage service and Realtime.
