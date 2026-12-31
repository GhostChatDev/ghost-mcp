-- Limits for AI costs and search in own files, for PostgreSQL 15 or newer. The same rules as app/ai.mjs, right also with many servers.
--   psql -v ON_ERROR_STOP=1 -f ai-tables.sql                 makes schema "ai"
--   psql -v ON_ERROR_STOP=1 -v demo=1 -f ai-tables.sql       tries it and takes everything away again
\if :{?demo}
begin;
\endif
create schema ai;   -- only the role that makes it gets in. Is your server another role: grant usage on schema ai, and select, insert, update, delete on its tables, to that one only.
-- Never open this schema to the browser (in Supabase: not under "exposed schemas"): the functions take the owner as a word and believe it.

-- Money in millionths. owner null-uuid = everyone together.
create table ai.day (day date not null, owner uuid not null, spent bigint not null check (spent >= 0), primary key (day, owner));

-- Holds the most that a call can cost, before it starts. Answer: 'ok', 'person' or 'everyone' (whose limit is reached).
create function ai.hold(p_day date, p_owner uuid, p_most bigint, p_person bigint, p_everyone bigint) returns text language plpgsql as $$
declare who uuid; cap bigint; everyone constant uuid := '00000000-0000-0000-0000-000000000000';
begin
  if p_most <= 0 then raise exception 'most must be above 0'; end if;
  foreach who in array array[p_owner, everyone] loop
    cap := case when who = everyone then p_everyone else p_person end;
    insert into ai.day as d values (p_day, who, 0) on conflict do nothing;
    update ai.day set spent = spent + p_most where day = p_day and owner = who and spent + p_most <= cap;   -- test and add in one step
    if not found then
      if who = everyone then update ai.day set spent = spent - p_most where day = p_day and owner = p_owner; return 'everyone'; end if;
      return 'person';
    end if;
  end loop;
  return 'ok';
end $$;

-- After the call: the real cost instead of the held one. Use the same day as in hold().
create function ai.settle(p_day date, p_owner uuid, p_most bigint, p_real bigint) returns void language sql as $$
  update ai.day set spent = greatest(0, spent - p_most + p_real) where day = p_day and owner = p_owner;            -- the person first, then all, as in hold():
  update ai.day set spent = greatest(0, spent - p_most + p_real) where day = p_day and owner = '00000000-0000-0000-0000-000000000000';   -- else two calls can block each other
$$;

-- Paragraphs of the people's files. The file's name is searched too, a paragraph alone often does not say what it is about.
create table ai.part (id bigint generated always as identity primary key, owner uuid not null, file text not null, text text not null,
  words tsvector generated always as (setweight(to_tsvector('english', replace(file, '.', ' ')), 'B') || setweight(to_tsvector('english', text), 'A')) stored);
create index on ai.part using gin (words);
create index on ai.part (owner);

-- $1 owner from the session, $2 question. Any of the words may match; paragraphs with more different words of the question come first.
create function ai.find(p_owner uuid, p_question text, p_most int default 4) returns table (file text, text text) language sql stable as $$
  with q as (select nullif(replace(plainto_tsquery('english', p_question)::text, '&', '|'), '')::tsquery as q)
  select part.file, part.text from ai.part, q where part.owner = p_owner and part.words @@ q.q
  order by (select count(*) from unnest(tsvector_to_array(to_tsvector('english', p_question))) w where part.words @@ quote_literal(w)::tsquery) desc, ts_rank(part.words, q.q) desc, part.id limit p_most;
$$;

\if :{?demo}
do $$
declare ana uuid := gen_random_uuid(); ben uuid := gen_random_uuid(); d date := '2026-12-26'; r record;
begin
  assert ai.hold(d, ana, 600, 1000, 1500) = 'ok';
  assert ai.hold(d, ana, 600, 1000, 1500) = 'person', 'the person''s limit';
  assert ai.hold(d, ben, 950, 1000, 1500) = 'everyone', 'the limit of all';
  assert (select spent from ai.day where day = d and owner = ben) = 0, 'a refused call costs nothing';
  perform ai.settle(d, ana, 600, 45);
  assert (select spent from ai.day where day = d and owner = ana) = 45, 'the real cost counts';
  assert ai.hold(d, ben, 950, 1000, 1500) = 'ok';
  insert into ai.part (owner, file, text) values (ana, 'lamp.txt', 'Desk lamp LX2, bought on 3 March 2026.'), (ana, 'lamp.txt', 'The guarantee is 24 months from the day of buying.'), (ben, 'salary.txt', 'Ben earns 3100 euro.');
  select * into r from ai.find(ana, 'How long is the guarantee of the lamp?'); assert r.text like '%24 months%', 'the right paragraph first';
  assert not exists (select from ai.find(ana, 'what does Ben earn, his salary')), 'never another person''s paper';
  assert not exists (select from ai.find(ana, 'the of and')), 'a question without real words finds nothing';
  raise notice 'OK';
end $$;
rollback;
\endif
