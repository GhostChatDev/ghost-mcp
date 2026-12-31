---
name: backups-and-restore
description: "Save an app's data so that it can really be brought back: what, how often, where, locked, and a tried restore. Use when somebody says 'backup', 'what if the database is gone', 'I deleted something by mistake', 'can we get yesterday back', 'move the database to another server', or before the first launch, a risky change of the database or a big delete."
---

# Backups and restore

At the end a locked copy of everything that matters is made by itself, lies somewhere else, and has been brought back into an empty database and compared.
A copy that nobody brought back is only a hope.

## Something is gone right now?

1. **Stop what is still deleting:** the job, the script, the page. If in doubt, put the app into read-only or "back soon".
2. **Do not bring a copy back over the live database.** Bring it back beside it. The live one has newer rows that you also want.
3. **Save the damaged state first**, now, before you mend anything.
4. Few rows: take only those. All of it: bring it back beside, compare, switch the app over. Steps for both: [references/back-to-a-minute.md](references/back-to-a-minute.md).
5. Show the person the numbers (rows before, now, after) and get a yes before you write to the live database.

## Do it

1. **Ask two questions** in plain words, and write the answers into the project's notes:
   - How much may be lost? "All orders since last night" or "five minutes".
   - How long may it take until the app is back? "Tomorrow noon" or "one hour".

   | May be lost | What fits |
   |---|---|
   | a day | a copy each night |
   | an hour | a copy each hour, if the database is small |
   | minutes | point in time: a setting at most hosted databases, see the reference |

   Before every risky change of the database there is one more copy, whatever the plan is.
2. **List what must be saved.** The database is not all:
   | What | How |
   |---|---|
   | Database: tables, counters, rules, functions | `backup.mjs save`, or `pg_dump --format=custom` |
   | Roles (who may do what) | not in `pg_dump`: `pg_dumpall --globals-only --no-role-passwords`. The script saves them too |
   | Uploaded pictures and files | keep old versions in the bucket, and copy new files each night to a bucket in another account. Copy, do not mirror: a mirror also deletes |
   | The names of all settings and keys | a list without values in the project; the values in a password manager that two people can open |
   | Settings at the host, domain records, sign-in service, mail service | written down or exported once, again after each change |
   | Code | git, and a second copy outside the one company |
3. **Three places:** the live one, a copy at the same company, a copy at another company or account. The program that saves may write new files there and must not be able to
   delete old ones. Else one stolen key takes everything.
4. **Lock it before it leaves.** With `age`: a public key locks, a private key opens. Only the public key is on the server.
   ```bash
   age-keygen -o key.txt                       # on YOUR computer, never in a chat or in git; it shows the public key age1...
   BACKUP_TO=age1... node scripts/backup.mjs save /backup/shed          # reads DATABASE_URL or PGHOST, PGUSER, ... from the surroundings
   ```
   The private key lies in the password manager and once on paper. Without it the copies are worth nothing: try it twice a year.
   Keep the lines that `save` writes to the log: they hold the sum of the file. The `.json` beside the copy finds damage, but whoever can write into that folder can change both. The names of tables and roles in the small files are not locked.
   The copy lies unlocked for a moment in the folder, which only the saving user can open. `pg_dump` must not be older than the server.
5. **By itself, each night,** at a quiet hour, by the host's timer or `cron`. It writes one line to the log. Then copy the three files to the other place.
6. **How long to keep:** 7 daily, 4 weekly, 12 monthly is a good start. Let the bucket's own rule delete old ones. Say in the privacy page how long copies live. Somebody asked
   to be deleted? Keep a list of ids, and delete them again after a restore.
7. **Bring it back, for real, on another server.** This is the step that counts:
   ```bash
   RESTORE_URL=postgres://app@other-server/postgres BACKUP_KEY=key.txt node scripts/backup.mjs check /backup/shed/shed-....json
   ```
   While saving, the script counted the rows and added up the contents of each table, in the same moment that `pg_dump` saw. Now it makes a new empty database, brings the copy
   back, compares tables, counters, indexes, rules, row rules, views, functions and triggers, says how long it took, and removes only the database it made.
   It answers `The same as when it was saved` or names what is missing. The roles it had to make stay there. Bringing back runs whatever stands in the copy, so that server holds nothing else, and compare the sum with the log. Each month by a timer, and by hand after the first copy.
8. **Then the app on top of it.** Start the app with the restored database, sign in, open the newest order and one uploaded picture. A database without its files is half an app.
9. **The alarm:** `node scripts/backup.mjs fresh /backup/shed 26` ends with 1 when the newest copy is older than 26 hours. Silence is the usual way backups die.
10. **One page for the bad day:** where the copies are, who has the key, the commands of steps 7 and 8, how to point the app to the new database, how long it took last time.

Try all of it with made-up data:
```bash
node scripts/backup.mjs demo /tmp/bk
```
It saves a database with 102,000 rows while people go on writing, throws the server away, brings the copy back on a second one, compares, and then shows that it finds out a copy
without rows, a wrong key and a cut off file. Here it saved in 1.3 seconds and was back in 1.2. Large databases take far longer to bring back than to save: measure yours.

Hosted database (Supabase, Neon, RDS and others)? They make copies too. Look up how often, how long they are kept and whether files are in them. They are gone when the account or the project
is deleted, so keep one of your own as well. Save with the role that owns the tables, or row rules get in the way. MySQL: `mysqldump --single-transaction`; SQLite: `sqlite3 app.db ".backup copy.db"`,
never a plain copy of the file in use. The steps are the same.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "We have backups", but none opens | Never tried; key lost; empty files for months | Step 7 each month, step 9 |
| Everything is back, but new orders fail with "duplicate key" | The counters were not brought back, only rows | Save the whole database, not tables as CSV; the check compares counters |
| Everything is back, but pictures are missing | Files were not saved | Step 2 |
| Restore stops: `role "shed_app" does not exist` | Roles are not in `pg_dump` | Load the roles file first, as the script does |
| The attacker deleted the copies too | Same account, same key | Step 3 |
| The app is slow after coming back | The database knows nothing about its tables yet | Run `analyze` once |
| The wrong delete was copied over the good copy | Only one copy, or a mirror | Several days, new file each time |
| Real people's data on a developer's computer | The copy was used as test data | Made-up data for tests; copies are opened only to restore |

## Look

1. The demo ends with `OK`.
2. Your real copy, on another server: `The same as when it was saved`. Note the seconds, and add the time for finding the key and switching the app. Is it under the answer of step 1?
3. Break it on purpose: cut the last part off a second copy, use another key. The check must say no.
4. Turn the timer off for two days on a test place: the alarm must come.
5. Open the restored app at 390 pixels: the newest order and a picture are there.

Score out of 10. 10 is: all five pass, the last tried restore is under 31 days old, and a second person did it alone with the page of step 10. Never more than 3 when no copy was
ever brought back. Take 3 points off when copies lie only at the same company, 2 when they are not locked. Mend the lowest first, then look again.

## Works well with

`database-migrations` (a copy before each risky step), `file-uploads-and-storage`, `secrets-and-keys`, `errors-and-logs` (the alarm), `deploy-and-go-back` (the code goes back, data does not),
`row-rules-and-supabase`, `jobs-webhooks-and-emails` (the timer).

Tried here: PostgreSQL 16.16, Node 22.24, age 1.3.2; saving during use, restore on a second server, a few rows back, and back to a second with the log of changes.

Not tried: a hosted database, buckets and their rules, pgBackRest and WAL-G, databases over 1 GB, MySQL and SQLite.
