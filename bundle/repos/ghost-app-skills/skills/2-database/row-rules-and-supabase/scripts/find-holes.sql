-- Lists the usual holes in row rules of the schema public. Reads only, changes nothing. No rows: none of these was found.
--   psql "$DATABASE_URL" -X -f scripts/find-holes.sql       (or paste it into the SQL editor of Supabase)
-- "hole": a stranger can probably read or write something. "look": a person or an agent has to decide.
-- It cannot know what your app MEANS: a rule that lets the wrong member in is found only by tests like those in rules.mjs.
with people(r) as (values ('anon'), ('authenticated')),
tabs as (select c.oid, c.relname, c.relkind, c.relrowsecurity, coalesce(array_to_string(c.reloptions, ','), '') as options
  from pg_class c where c.relnamespace = 'public'::regnamespace and c.relkind in ('r', 'p', 'v', 'm')
    and not exists (select 1 from pg_depend d where d.objid = c.oid and d.deptype = 'e')),
may as (select t.*, (select string_agg(r || ' ' || lower(p), ', ' order by r, p) from people, unnest(array['SELECT', 'INSERT', 'UPDATE', 'DELETE']) p
  where has_table_privilege(r, t.oid, p) or (p <> 'DELETE' and has_any_column_privilege(r, t.oid, p))) as rights from tabs t),
rules as (select p.*, regexp_replace(coalesce(p.qual, '') || ' ' || coalesce(p.with_check, ''), '\s+', ' ', 'g') as body from pg_policies p where p.schemaname in ('public', 'storage')),
funcs as (select f.oid, f.oid::regprocedure::text as name, coalesce(array_to_string(f.proconfig, ','), '') as config from pg_proc f
  where f.pronamespace = 'public'::regnamespace and f.prosecdef and not exists (select 1 from pg_depend d where d.objid = f.oid and d.deptype = 'e')),
found as (
  select 'hole' as level, relname::text as place, 'row rules are OFF, open for: ' || rights as what from may where relkind in ('r', 'p') and not relrowsecurity and rights is not null
  union all select 'look', relname, 'row rules are off (no grant to the browser roles yet): enable row level security' from may where relkind in ('r', 'p') and not relrowsecurity and rights is null
  union all select 'hole', relname, 'a view without security_invoker = true shows rows past the rules, open for: ' || rights
    from may where relkind = 'v' and rights is not null and options !~* 'security_invoker=(true|on|1)'
  union all select 'hole', relname, 'a materialized view has no row rules at all, open for: ' || rights from may where relkind = 'm' and rights is not null
  union all select 'hole', tablename || ': ' || policyname, 'everybody may write (' || lower(cmd) || ' with "true")'
    from rules where cmd <> 'SELECT' and (qual = 'true' or with_check = 'true') and roles && array['public', 'anon', 'authenticated']::name[]
  union all select 'look', tablename || ': ' || policyname, 'everybody with this role reads every row: right only for public things'
    from rules where cmd = 'SELECT' and qual = 'true' and roles && array['public', 'anon', 'authenticated']::name[]
  union all select case cmd when 'SELECT' then 'look' else 'hole' end, tablename || ': ' || policyname, 'asks only "is somebody signed in", so everybody with an account may ' || lower(cmd)
    from rules where btrim(coalesce(with_check, qual), '( )') ~* '^(SELECT )?(auth\.uid\(\)( AS uid)?\)? IS NOT NULL|\(?auth\.role\(\)( AS role)?\)? = ''authenticated''(::text)?)$'
  union all select 'hole', tablename || ': ' || policyname, 'trusts user_metadata, which people can change themselves' from rules where body ~ 'user_meta'
  union all select 'hole', tablename || ': ' || policyname, 'has "auth.uid() is null" in it: true for every visitor' from rules where body ~* 'auth\.uid\(\)( AS uid\))? IS NULL'
  union all select 'look', tablename || ': ' || policyname, 'has no "to authenticated": it counts for visitors too' from rules where 'public' = any (roles)
  union all select 'look', tablename || ': ' || policyname, 'asks auth.uid() again for each row: write (select auth.uid())' from rules
    where regexp_replace(body, 'SELECT auth\.(uid|jwt)\(\)', '', 'gi') ~ 'auth\.(uid|jwt)\(\)'
  union all select 'look', relname, 'has grants (' || rights || ') but no rule: nobody gets a row. Forgotten?' from may t
    where relkind in ('r', 'p') and relrowsecurity and rights is not null and not exists (select 1 from rules r where r.schemaname = 'public' and r.tablename = t.relname)
  union all select 'look', relname, 'visitors who are not signed in hold a right to write: ' || rights from may where relkind in ('r', 'p') and rights ~ 'anon (insert|update|delete)'
  union all select 'look', t.relname || '.' || a.attname, 'people can write this column themselves (if a rule lets them at the row)'
    from tabs t join pg_attribute a on a.attrelid = t.oid and a.attnum > 0 and not a.attisdropped
    where t.relkind in ('r', 'p') and a.attname ~ '^(role|plan|is_admin|admin|credits|balance|paid|verified|status)$' and has_column_privilege('authenticated', t.oid, a.attnum, 'UPDATE')
  union all select 'hole', name, 'security definer without "set search_path": can be tricked into other tables' from funcs where config !~ 'search_path'
  union all select 'hole', name, 'runs with the rights of its owner and visitors may call it: revoke execute from public, anon' from funcs where has_function_privilege('anon', oid, 'EXECUTE')
)
select level, place, what from found order by level, place, what;
