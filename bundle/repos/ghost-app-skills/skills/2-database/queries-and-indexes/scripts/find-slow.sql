-- Where does a real database lose its time? Reads only the statistics, changes nothing.
--   psql "$DATABASE_URL" -X -f scripts/find-slow.sql
-- The numbers count since the last reset of the statistics. After one day of real use they say something.
\pset footer off
select exists (select 1 from pg_extension where extname = 'pg_stat_statements') as has_statements \gset
\if :has_statements
\echo '1. The queries that took the most time in all'
select round(total_exec_time::numeric / 1000, 1) as all_seconds, calls, round(mean_exec_time::numeric, 1) as ms_each,
       shared_blks_hit / greatest(calls, 1) + shared_blks_read / greatest(calls, 1) as pages_each, rows / greatest(calls, 1) as rows_each,
       left(regexp_replace(query, '\s+', ' ', 'g'), 110) as query
from pg_stat_statements where dbid = (select oid from pg_database where datname = current_database())
order by total_exec_time desc limit 15;
\else
\echo '1. pg_stat_statements is off, so there is no list of slow queries. Turn it on at your database service, or'
\echo '   shared_preload_libraries = ''pg_stat_statements'', restart, then: create extension pg_stat_statements;'
\endif
\echo '2. Tables over 1,000 rows that are often read from start to end: an index may be missing'
select relname as table_name, n_live_tup as rows, seq_scan as whole_reads, idx_scan as index_reads, seq_tup_read / greatest(seq_scan, 1) as rows_each_time
from pg_stat_user_tables where n_live_tup > 1000 and seq_scan > 0 order by seq_tup_read desc limit 15;
\echo '3. Indexes that nobody used (not the ones that keep a rule): each one makes every insert slower'
select s.relname as table_name, s.indexrelname as index_name, pg_size_pretty(pg_relation_size(s.indexrelid)) as size
from pg_stat_user_indexes s join pg_index i using (indexrelid)
where s.idx_scan = 0 and not i.indisunique and not i.indisexclusion order by pg_relation_size(s.indexrelid) desc limit 15;
\echo '4. The same index twice, or one that is the beginning of another'
select a.indrelid::regclass as table_name, a.indexrelid::regclass as too_much, b.indexrelid::regclass as covers_it
from pg_index a join pg_index b on a.indrelid = b.indrelid and a.indexrelid <> b.indexrelid
join pg_class ca on ca.oid = a.indexrelid join pg_class cb on cb.oid = b.indexrelid and cb.relam = ca.relam
join pg_namespace n on n.oid = ca.relnamespace
where ca.relam = (select oid from pg_am where amname = 'btree') and not a.indisunique and n.nspname not in ('pg_catalog', 'pg_toast')
  and a.indexprs is null and b.indexprs is null and pg_get_expr(a.indpred, a.indrelid) is not distinct from pg_get_expr(b.indpred, b.indrelid)
  and (b.indkey::text || ' ') like (a.indkey::text || ' %') and (a.indkey::text <> b.indkey::text or a.indexrelid > b.indexrelid);
\echo '5. Who waits for whom right now'
select w.pid as waits, left(w.query, 60) as its_query, h.pid as holds, h.state, now() - h.xact_start as since, left(h.query, 60) as last_query
from pg_stat_activity w cross join unnest(pg_blocking_pids(w.pid)) p(pid) join pg_stat_activity h on h.pid = p.pid;
