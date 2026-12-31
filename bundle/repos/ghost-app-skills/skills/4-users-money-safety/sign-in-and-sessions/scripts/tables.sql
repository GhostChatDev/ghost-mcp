-- Tables for auth.mjs in PostgreSQL 15 or newer, with a try-out at the end.
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f tables.sql       makes the tables (schema auth_app), then tries them and rolls the try-out back
-- Copy the part above the line "TRY" into a migration of your app. Keep the schema of its own: with Supabase the browser can
-- ask the schema public, and these are the last tables a stranger should see.
create schema if not exists auth_app;
set search_path = auth_app;
create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  email text not null check (email = lower(email) and length(email) <= 254),
  hash text,                                             -- null: signs in with a passkey or another service only
  made_at timestamptz not null default now()
);
create unique index if not exists users_email on users (email);
create table if not exists sessions (
  id uuid primary key default gen_random_uuid(),
  hash text not null unique,                             -- sha256 of the token, never the token
  user_id uuid not null references users on delete cascade,
  agent text not null default '',
  made_at timestamptz not null default now(),
  used_at timestamptz not null default now()
);
create index if not exists sessions_user on sessions (user_id);
create table if not exists links (                       -- one open link for an address
  email text primary key,
  hash text not null unique,
  until timestamptz not null
);
create table if not exists hits (key text primary key, n int not null, until timestamptz not null);

-- hit: count and read in one step, so 100 requests at the same moment are 100 tries. $1 key, $2 span
prepare hit (text, interval) as
  insert into hits as h (key, n, until) values ($1, 1, now() + $2)
  on conflict (key) do update set n = case when h.until <= now() then 1 else h.n + 1 end,
                                  until = case when h.until <= now() then now() + $2 else h.until end
  returning n;
-- addLink: the new link takes the place of the old one. $1 email, $2 hash, $3 span
prepare add_link (text, text, interval) as
  insert into links (email, hash, until) values ($1, $2, now() + $3)
  on conflict (email) do update set hash = excluded.hash, until = excluded.until;
-- takeLink: read and delete in one step, so a link works once. $1 hash
prepare take_link (text) as delete from links where hash = $1 returning email, until > now() as good;
-- who: one query on every request. $1 hash
prepare who (text) as
  select u.id, u.email, s.id as session_id, s.made_at > now() - interval '10 minutes' as fresh
  from sessions s join users u on u.id = s.user_id
  where s.hash = $1 and s.used_at > now() - interval '30 days' and s.made_at > now() - interval '90 days';
-- touch: a session in use lives on, at most one write an hour. Without it everybody is signed out 30 days after signing in. $1 hash
prepare touch (text) as update sessions set used_at = now() where hash = $1 and used_at < now() - interval '1 hour';
-- dropSession: the user is part of the query, so nobody ends a session of somebody else. $1 user, $2 session
prepare drop_session (uuid, uuid) as delete from sessions where user_id = $1 and id = $2;
-- dropSessions: all, or all but one. $1 user, $2 the one to keep, or null
prepare drop_sessions (uuid, uuid) as delete from sessions where user_id = $1 and id is distinct from $2;

-- TRY ---------------------------------------------------------------------------------------------------------------
begin;
insert into users (id, email) values ('00000000-0000-0000-0000-00000000000a', 'mina@example.com'), ('00000000-0000-0000-0000-00000000000b', 'ravi@example.com');
insert into sessions (hash, user_id, used_at) values ('phone', '00000000-0000-0000-0000-00000000000a', now() - interval '29 days'), ('old', '00000000-0000-0000-0000-00000000000a', now() - interval '31 days'),
                                                     ('ravi', '00000000-0000-0000-0000-00000000000b', now());
execute hit ('pair:x', '15 minutes'); execute hit ('pair:x', '15 minutes');
execute add_link ('mina@example.com', 'one', '30 minutes'); execute add_link ('mina@example.com', 'two', '30 minutes');
execute take_link ('one'); execute take_link ('two'); execute take_link ('two');
execute who ('phone'); execute who ('old'); execute touch ('phone');
do $$ begin assert (select used_at = now() from sessions where hash = 'phone'), 'a session in use lives on'; end $$;
execute drop_sessions ('00000000-0000-0000-0000-00000000000a', null);
do $$ begin
  assert (select n from hits where key = 'pair:x') = 2, 'both tries are counted';
  assert (select count(*) from links) = 0, 'the link is gone after its use';
  assert (select string_agg(hash, ',') from sessions) = 'ravi', 'only the sessions of this person are over';
  begin insert into users (email) values ('Mina@example.com'); raise exception 'capital letters were taken'; exception when check_violation then null; end;
end $$;
rollback;
-- From time to time, as a job: old rows out.
delete from sessions where used_at < now() - interval '30 days' or made_at < now() - interval '90 days';
delete from links where until < now(); delete from hits where until < now();
\echo OK
