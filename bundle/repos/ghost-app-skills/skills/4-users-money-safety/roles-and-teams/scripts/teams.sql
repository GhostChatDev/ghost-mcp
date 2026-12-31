-- Teams, members and invitations in PostgreSQL 15 or newer. Two owners who leave at the same moment cannot leave a team without one.
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f teams.sql      makes schema team_app, tries it, rolls the try-out back
-- Copy the part above the line "TRY" into a migration. users stands for your own table of people.
-- Keep the schema of its own: with Supabase the browser can ask the schema public, see row-rules-and-supabase.
create schema if not exists team_app;
set search_path = team_app;
create table if not exists users (id uuid primary key default gen_random_uuid(), email text not null unique);
create table if not exists teams (id uuid primary key default gen_random_uuid(), name text not null);
create table if not exists members (
  team_id uuid not null references teams on delete cascade,
  user_id uuid not null references users on delete cascade,
  role text not null check (role in ('owner', 'member', 'guest')),
  since timestamptz not null default now(),
  primary key (team_id, user_id)
);
create index if not exists members_user on members (user_id);          -- "my teams"
create table if not exists invites (
  hash text primary key,                                               -- sha256 of the token in the mail
  team_id uuid not null references teams on delete cascade,
  email text not null check (email = lower(email)),
  role text not null check (role in ('owner', 'member', 'guest')),
  by_user uuid not null references users on delete cascade,
  until timestamptz not null default now() + interval '7 days',
  unique (team_id, email)
);

-- p_role null means: out of the team. Says 'ok', 'last owner' or 'not a member'. Ask can() BEFORE you call it.
create or replace function set_member(p_team uuid, p_user uuid, p_role text) returns text language plpgsql set search_path = team_app as $$
declare old_role text;
begin
  perform 1 from teams where id = p_team for update;                   -- one at a time for each team: this line is the whole trick
  select role into old_role from members where team_id = p_team and user_id = p_user;
  if old_role is null then return 'not a member'; end if;
  if old_role = 'owner' and p_role is distinct from 'owner' and not exists
     (select 1 from members where team_id = p_team and role = 'owner' and user_id <> p_user) then return 'last owner'; end if;
  if p_role is null then
    delete from members where team_id = p_team and user_id = p_user;
    delete from invites where team_id = p_team and by_user = p_user;
  else update members set role = p_role where team_id = p_team and user_id = p_user; end if;
  return 'ok';
end $$;
-- p_email must be the PROVEN address of the person who is signed in. Says 'ok', 'over' or 'other address'.
create or replace function accept_invite(p_hash text, p_user uuid, p_email text) returns text language plpgsql set search_path = team_app as $$
declare i invites;
begin
  select * into i from invites where hash = p_hash for update;
  if i.hash is null or i.until <= now() then return 'over'; end if;
  if i.email <> lower(p_email) then return 'other address'; end if;
  if not exists (select 1 from members where team_id = i.team_id and user_id = i.by_user and role = 'owner') then return 'over'; end if;
  delete from invites where hash = p_hash;
  insert into members (team_id, user_id, role) values (i.team_id, p_user, i.role) on conflict do nothing;   -- a role one has stays
  return 'ok';
end $$;

-- TRY ---------------------------------------------------------------------------------------------------------------
begin;
do $$
declare t uuid; ana uuid; ben uuid;
begin
  insert into teams (name) values ('Plant Club') returning id into t;
  insert into users (email) values ('ana@example.com') returning id into ana;
  insert into users (email) values ('ben@example.com') returning id into ben;
  insert into members values (t, ana, 'owner');
  insert into invites (hash, team_id, email, role, by_user) values ('h1', t, 'ben@example.com', 'member', ana);
  assert accept_invite('h1', ben, 'eve@example.com') = 'other address', 'only the invited address';
  assert accept_invite('h1', ben, 'Ben@example.com') = 'ok', 'ben joins';
  assert accept_invite('h1', ben, 'ben@example.com') = 'over', 'once only';
  assert set_member(t, ana, null) = 'last owner', 'the last owner stays';
  assert set_member(t, ana, 'member') = 'last owner', 'and stays an owner';
  assert set_member(t, ben, 'owner') = 'ok' and set_member(t, ana, null) = 'ok', 'with a second one she may go';
  assert set_member(t, ben, 'guest') = 'last owner', 'now ben is the last one';
  assert set_member(t, ana, 'member') = 'not a member', 'ana is out';
end $$;
rollback;
\echo OK
