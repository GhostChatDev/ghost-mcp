-- Requests hang: who waits for whom in PostgreSQL 15 or newer? Only reads, changes nothing, safe on a live database.
--   psql "$DATABASE_URL" -X -f scripts/who-blocks.sql
-- An ordinary user sees only the queries of its own name. To see all: a superuser, or  grant pg_read_all_stats to the user.
-- Queries are cut to 70 letters; they can still hold a name or an address, so look before you show them to anybody.
\set QUIET on
\pset pager off
\pset null ''

\echo '1. Who waits, and for whom. "first_in_line" is the one that everybody waits for in the end.'
with recursive waits as (
  select w.pid, unnest(pg_blocking_pids(w.pid)) as by_pid from pg_stat_activity w where cardinality(pg_blocking_pids(w.pid)) > 0
), chain as (
  select pid, by_pid, 1 as steps from waits
  union
  select c.pid, w.by_pid, c.steps + 1 from chain c join waits w on w.pid = c.by_pid where c.steps < 20
)
select w.pid as waits, round(extract(epoch from now() - w.query_start)::numeric, 1) as seconds, left(regexp_replace(w.query, '\s+', ' ', 'g'), 70) as wants,
       (select string_agg(distinct c.by_pid::text, ', ') from chain c where c.pid = w.pid and not exists (select 1 from waits x where x.pid = c.by_pid)) as first_in_line
from pg_stat_activity w where w.pid in (select pid from waits) order by w.query_start;

\echo '2. Open transactions, oldest first. "idle in transaction" means: the program took locks and went away to do something else.'
select pid, state, round(extract(epoch from now() - xact_start)::numeric, 1) as open_seconds, coalesce(nullif(application_name, ''), '(no name)') as program,
       left(regexp_replace(query, '\s+', ' ', 'g'), 70) as last_query
from pg_stat_activity where xact_start is not null and pid <> pg_backend_pid() and backend_type = 'client backend' order by xact_start limit 15;

\echo '3. Connections. Near the limit new requests cannot even start.'
select coalesce(state, '(other)') as state, count(*) as connections, current_setting('max_connections') as at_most
from pg_stat_activity where backend_type = 'client backend' group by state order by 2 desc;

-- To let go, only after a yes, and the soft way first:
--   select pg_cancel_backend(PID);      stops the running query, does nothing to one that is "idle in transaction"
--   select pg_terminate_backend(PID);   closes the connection, its open transaction is undone
