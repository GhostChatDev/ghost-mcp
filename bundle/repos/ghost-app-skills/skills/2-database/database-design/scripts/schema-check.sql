-- Looks at every table in the schema public and lists what usually hurts later. Changes nothing.
--   psql "$DATABASE_URL" -X -f scripts/schema-check.sql
-- "mend" is nearly always a mistake. "look" needs a person or an agent to decide. No rows: nothing found.
with cols as (
  select c.oid as tab, c.relname, a.attnum, a.attname, format_type(a.atttypid, null) as typ, a.attnotnull
  from pg_class c join pg_attribute a on a.attrelid = c.oid and a.attnum > 0 and not a.attisdropped
  where c.relkind in ('r', 'p') and not c.relispartition and c.relnamespace = 'public'::regnamespace
    and not exists (select 1 from pg_depend d where d.objid = c.oid and d.deptype = 'e')
), found as (
  select 'mend' as level, relname::text as place, 'has no primary key: the same row can be there twice and nobody can point at it' as what
  from (select distinct tab, relname from cols) t
  where not exists (select 1 from pg_constraint k where k.conrelid = t.tab and k.contype = 'p')
  union all
  select 'mend', relname || '.' || attname, 'money as ' || typ || ': cents get lost, use bigint with whole cents'
  from cols where attname ~ '(price|amount|total|cost|fee|balance|salary|cents)' and typ in ('real', 'double precision', 'money')
  union all
  select 'mend', relname || '.' || attname, 'a moment without time zone: use timestamptz'
  from cols where typ = 'timestamp without time zone'
  union all
  select 'mend', k.conrelid::regclass::text || ' (' || string_agg(a.attname, ', ' order by u.n) || ')',
         'link to ' || k.confrelid::regclass || ' without an index: joins and deletes there get slow'
  from pg_constraint k cross join unnest(k.conkey) with ordinality u(num, n)
  join pg_attribute a on a.attrelid = k.conrelid and a.attnum = u.num
  where k.contype = 'f' and k.connamespace = 'public'::regnamespace and k.conparentid = 0
    -- good is an index whose first columns are the columns of the link, in any order
    and not exists (select 1 from pg_index i where i.indrelid = k.conrelid and i.indpred is null and i.indisvalid
      and (string_to_array(i.indkey::text, ' ')::int2[])[1:cardinality(k.conkey)] @> k.conkey)
  group by k.oid, k.conrelid, k.confrelid
  union all
  select 'look', relname || '.' || attname, 'looks like a link but has no "references": rows can point at nothing'
  from cols where attname ~ '_id$' and attname !~ '(outside|external|stripe|public|session|request|device)'
    and not exists (select 1 from pg_constraint k where k.conrelid = tab and k.contype in ('f', 'p') and attnum = any (k.conkey))
  union all
  select 'look', relname || '.' || attname, 'an email without a unique index: one person can sign up twice'
  from cols where attname = 'email'
    and not exists (select 1 from pg_index i where i.indrelid = tab and i.indisunique and pg_get_indexdef(i.indexrelid) ~ '\memail\M')
  union all
  select 'look', relname || '.' || attname, 'a status as free text: add check (' || attname || ' in (...))'
  from cols where attname ~ '(status|state|kind|role)$' and typ in ('text', 'character varying')
    and not exists (select 1 from pg_constraint k where k.conrelid = tab and k.contype in ('c', 'f') and attnum = any (k.conkey))
  union all
  select 'look', relname || '.' || attname, 'yes or no that can also be empty: add not null and a default'
  from cols where typ = 'boolean' and not attnotnull
  union all
  select 'look', relname || '.' || attname, 'type json: jsonb can be searched and indexed'
  from cols where typ = 'json'
  union all
  select 'look', relname || '.' || attname, 'an integer id ends at 2.1 billion: bigint costs nothing now'
  from cols join pg_constraint k on k.conrelid = tab and k.contype = 'p' and k.conkey = array[attnum]
  where typ in ('integer', 'smallint')
)
select level, place, what from found order by level desc, place, what;
