-- "Shelf", an invented app: reading clubs keep a list of books. All tables, grants and row rules.
-- For a Supabase project this is one migration. Two locks on every door: GRANT says which kind of person may do what
-- with a table (and with which columns), POLICY says with which rows.
begin;
create table profiles (
  id           uuid primary key references auth.users on delete cascade,
  display_name text not null check (length(display_name) between 1 and 80),
  plan         text not null default 'free' check (plan in ('free', 'pro'))  -- only the server may change this
);
create table clubs (
  id    bigint generated always as identity primary key,
  title text not null check (length(title) between 1 and 120)
);
create table club_members (
  club_id bigint not null references clubs on delete cascade,
  user_id uuid not null references auth.users on delete cascade,
  role    text not null default 'member' check (role in ('owner', 'member')),
  primary key (user_id, club_id)          -- begins with user_id, because every rule asks "which clubs am I in?"
);
create index club_members_of_club on club_members (club_id);
create table books (
  id       bigint generated always as identity primary key,
  club_id  bigint not null references clubs on delete cascade,
  added_by uuid not null default auth.uid() references auth.users on delete cascade,
  title    text not null check (length(title) between 1 and 300),
  note     text not null default ''
);
create index books_of_club on books (club_id);
create index books_added_by on books (added_by);
create table news (id bigint generated always as identity primary key, title text not null, published_at timestamptz);
create table payment_events (id text primary key, body jsonb not null);   -- for the server only

-- 1. Lock everything. Without a policy nobody but the server gets a row.
alter table profiles enable row level security;
alter table clubs enable row level security;
alter table club_members enable row level security;
alter table books enable row level security;
alter table news enable row level security;
alter table payment_events enable row level security;
revoke all on all tables in schema public from anon, authenticated;       -- older projects granted everything by default. Tables there already? Name only the new ones

-- 2. Helpers that may look past the rules, in a schema the browser cannot call. They answer only about the person who asks.
--    Without them the rule of club_members would ask club_members again: "infinite recursion detected in policy" (42P17).
create schema private;
grant usage on schema private to authenticated;
create function private.my_clubs() returns setof bigint language sql stable security definer set search_path = ''
  as $$ select club_id from public.club_members where user_id = (select auth.uid()) $$;
create function private.clubs_i_own() returns setof bigint language sql stable security definer set search_path = ''
  as $$ select club_id from public.club_members where user_id = (select auth.uid()) and role = 'owner' $$;
revoke execute on all functions in schema private from public;
grant execute on all functions in schema private to authenticated;

-- 3. Grants and rules, one table after the other, one rule for each action. "(select auth.uid())" is asked once, not for each row.
grant select on profiles to authenticated;
grant update (display_name) on profiles to authenticated;                 -- not "plan"
create policy "people in my clubs, and me" on profiles for select to authenticated
  using (id = (select auth.uid()) or id in (select m.user_id from club_members m where m.club_id in (select private.my_clubs())));
create policy "only my own" on profiles for update to authenticated
  using (id = (select auth.uid())) with check (id = (select auth.uid()));

grant select, delete on clubs to authenticated;
grant update (title) on clubs to authenticated;
create policy "my clubs" on clubs for select to authenticated using (id in (select private.my_clubs()));
create policy "owners rename" on clubs for update to authenticated
  using (id in (select private.clubs_i_own())) with check (id in (select private.clubs_i_own()));
create policy "owners delete" on clubs for delete to authenticated using (id in (select private.clubs_i_own()));

grant select, insert, delete on club_members to authenticated;            -- no update: a member cannot become an owner
create policy "members of my clubs" on club_members for select to authenticated using (club_id in (select private.my_clubs()));
-- Careful: an owner can add anybody whose id they know, and then sees that person's name. Do people have to say yes first? Then no
-- insert grant here, but an invitation that they accept through a function (see roles-and-teams).
create policy "owners add" on club_members for insert to authenticated with check (club_id in (select private.clubs_i_own()));
create policy "owners remove, I leave" on club_members for delete to authenticated
  using (club_id in (select private.clubs_i_own()) or user_id = (select auth.uid()));

grant select, delete on books to authenticated;
grant insert (club_id, title, note) on books to authenticated;            -- added_by is filled in by the database
grant update (title, note) on books to authenticated;                     -- a book cannot be moved into another club
-- "= any (array(...))" says the same as "in (...)" but lets PostgreSQL use the index: worth it on the biggest tables
create policy "books of my clubs" on books for select to authenticated using (club_id = any (array(select private.my_clubs())));
create policy "add to my clubs" on books for insert to authenticated
  with check (club_id in (select private.my_clubs()) and added_by = (select auth.uid()));
create policy "change my own" on books for update to authenticated
  using (added_by = (select auth.uid()) and club_id in (select private.my_clubs()))
  with check (added_by = (select auth.uid()) and club_id in (select private.my_clubs()));
create policy "delete my own, owners all" on books for delete to authenticated
  using ((added_by = (select auth.uid()) and club_id in (select private.my_clubs())) or club_id in (select private.clubs_i_own()));

grant select on news to anon, authenticated;                              -- the one table for everybody, and only what is published
create policy "published news" on news for select to anon, authenticated using (published_at <= now());

-- 4. Two rows that belong together: a club and its first owner. One function instead of a gap between two requests.
create function create_club(title text) returns bigint language plpgsql security definer set search_path = '' as $$
declare new_id bigint;
begin
  if (select auth.uid()) is null then raise exception 'sign in first' using errcode = '42501'; end if;
  insert into public.clubs (title) values (create_club.title) returning id into new_id;
  insert into public.club_members (club_id, user_id, role) values (new_id, (select auth.uid()), 'owner');
  return new_id;
end $$;
revoke execute on function create_club(text) from public, anon;           -- PostgreSQL lets everybody call a new function
grant execute on function create_club(text) to authenticated;

-- 5. Files: private bucket, path "CLUB_ID/photo.jpg". The first folder decides who may.
insert into storage.buckets (id, name, public) values ('club-photos', 'club-photos', false);
create policy "see photos of my clubs" on storage.objects for select to authenticated
  using (bucket_id = 'club-photos' and (storage.foldername(name))[1] in (select c::text from private.my_clubs() c));
create policy "add photos to my clubs" on storage.objects for insert to authenticated
  with check (bucket_id = 'club-photos' and (storage.foldername(name))[1] in (select c::text from private.my_clubs() c));
create policy "delete my own photos" on storage.objects for delete to authenticated
  using (bucket_id = 'club-photos' and owner_id = (select auth.uid())::text and (storage.foldername(name))[1] in (select c::text from private.my_clubs() c));
commit;
