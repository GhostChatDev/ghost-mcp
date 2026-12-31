-- Reads the tables back as plain sentences, so that a person who writes no SQL can say "yes" or "no, that is wrong".
--   psql "$DATABASE_URL" -XAt -f scripts/read-back.sql
with links as (
  select k.conrelid::regclass::text as tab, k.confrelid::regclass::text as target, k.confdeltype,
         (select string_agg(a.attname, ' and ' order by a.attnum) from pg_attribute a where a.attrelid = k.conrelid and a.attnum = any (k.conkey)) as cols,
         (select bool_and(a.attnotnull) from pg_attribute a where a.attrelid = k.conrelid and a.attnum = any (k.conkey)) as must
  from pg_constraint k where k.contype = 'f' and k.connamespace = 'public'::regnamespace and k.conparentid = 0
), said as (
  select tab, 1 as part, format('Each row of %s %s one row of %s (%s). %s', tab, case when must then 'belongs to exactly' else 'may belong to' end, target, cols,
    case confdeltype when 'c' then format('When that one is deleted, the row of %s goes too.', tab)
                     when 'n' then 'When that one is deleted, the row stays and the link is empty.'
                     else format('It cannot be deleted while rows of %s point at it.', tab) end) as line from links
  union all
  select conrelid::regclass::text, 2, format('In %s no two rows have the same %s.', conrelid::regclass,
    (select string_agg(a.attname, ' + ' order by a.attnum) from pg_attribute a where a.attrelid = conrelid and a.attnum = any (conkey)))
  from pg_constraint where contype = 'u' and connamespace = 'public'::regnamespace
  union all
  select i.indrelid::regclass::text, 2, format('In %s no two rows have the same %s%s.', i.indrelid::regclass,
    (select string_agg(pg_get_indexdef(i.indexrelid, n, true), ' + ' order by n) from generate_series(1, i.indnkeyatts) n),
    coalesce(', as long as ' || pg_get_expr(i.indpred, i.indrelid, true), ''))
  from pg_index i join pg_class c on c.oid = i.indexrelid and c.relnamespace = 'public'::regnamespace
  where i.indisunique and not exists (select 1 from pg_constraint k where k.conindid = i.indexrelid)
  union all
  select conrelid::regclass::text, 3, format('Rule of %s: %s', conrelid::regclass, pg_get_constraintdef(oid, true))
  from pg_constraint where contype in ('c', 'x') and conrelid <> 0 and connamespace = 'public'::regnamespace
)
select line from said order by tab, part, line;
