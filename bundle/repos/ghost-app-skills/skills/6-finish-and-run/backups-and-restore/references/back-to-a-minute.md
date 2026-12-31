# Back to a minute, and back to a few rows

## Somebody deleted a few rows: do not bring everything back

Bring the copy back into a database beside the live one, take only the missing rows, and put them in without touching newer ones:
```bash
age -d -i key.txt -o try.dump shed-....dump.age
createdb rescue
pg_restore -d rescue --no-owner -t loans try.dump
psql -d rescue -c "\copy (select * from loans where id between 5 and 9) to 'rows.csv' csv"
psql -d shed -v ON_ERROR_STOP=1 -c "begin" -c "create temp table back (like loans)" -c "\copy back from 'rows.csv' csv" \
  -c "insert into loans overriding system value select * from back on conflict (id) do nothing" -c "commit"
dropdb rescue; rm try.dump rows.csv
```
`overriding system value` is needed for ids that the database gives by itself. Rows that point to others: first the parents, then the children.
Look at `rows.csv` and show the person how many rows come back before the live step.

## Back to a minute (point in time)

A nightly copy loses up to a day. If that is too much, the database also has to save its log of changes all the time. Then it can be brought to any moment, for example one
second before the wrong `delete`.

**At a hosted database** this is a setting, often called point-in-time recovery or PITR. Look up how many days back it reaches and what it costs, turn it on, and practise it once:
bring yesterday 12:00 back into a NEW database, never over the live one.

**On a server of your own** use a tool made for it, pgBackRest or WAL-G. What they do underneath, tried here by hand with PostgreSQL 16.16:

`postgresql.conf` of the live server (then a restart), so that every piece of the log is copied away, at the latest after 60 seconds:
```
archive_mode = on
archive_command = 'test ! -f /backup/arch/%f && cp %p /backup/arch/%f'
archive_timeout = 60
```
Every night one whole copy, and look whether it is complete:
```bash
pg_basebackup -D /backup/base -X stream -c fast
pg_verifybackup /backup/base
```
After the accident: a copy of the base folder, three lines more in its `postgresql.conf`, an empty file, another port, start:
```
port = 5644
archive_mode = off
restore_command = 'cp /backup/arch/%f %p'
recovery_target_time = '2027-03-05 12:28:19+00'
```
```bash
touch /restore/recovery.signal && pg_ctl -w -D /restore start
psql -p 5644 -d shed -c "select count(*) from loans"        # it waits at that moment and can be read
psql -p 5644 -d shed -c "select pg_wal_replay_resume()"      # yes, this is the right moment: make it writable
```
Seen here: 1,000 rows, a base copy, one more row, then `delete from loans`. The copy brought to the second before had all 1,001 rows, also the one that came after the base copy.

Watch `select failed_count, last_archived_time from pg_stat_archiver`. If copying the log fails, the pieces stay on the live server until its disk is full.
In real life the archive must lie on another machine, not in a folder beside the database.
