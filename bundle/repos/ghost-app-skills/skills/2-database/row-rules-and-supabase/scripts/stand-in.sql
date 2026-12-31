-- A small stand-in for the parts of Supabase that row rules touch, for a plain PostgreSQL. Only for tests on your own computer.
-- NEVER run it on a real Supabase project: there all of this exists already.
--   psql -d EMPTY_DATABASE -v ON_ERROR_STOP=1 -v password=SOMETHING -f scripts/stand-in.sql
-- Not in here: the web address (Data API), sign-in itself, the storage service. It copies the roles and what the rules can ask.
create role anon nologin noinherit;                       -- a visitor who is not signed in
create role authenticated nologin noinherit;              -- somebody who is signed in
create role service_role nologin noinherit bypassrls;     -- the secret key on your server: no row rule stops it
create role authenticator login noinherit password :'password';
grant anon, authenticated, service_role to authenticator; -- the Data API connects as this one and then takes one of the three

create schema auth;
grant usage on schema auth to anon, authenticated, service_role;
create table auth.users (id uuid primary key default gen_random_uuid(), email text);
create function auth.jwt() returns jsonb language sql stable as $$ select nullif(current_setting('request.jwt.claims', true), '')::jsonb $$;
create function auth.uid() returns uuid language sql stable as $$ select (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')::uuid $$;

grant usage on schema public to anon, authenticated, service_role;
-- New tables: only the server gets them. Everything else has to be granted table by table, as in Supabase since autumn 2026.
alter default privileges in schema public grant all on tables to service_role;
alter default privileges in schema public grant all on sequences to service_role;

create schema storage;
grant usage on schema storage to anon, authenticated, service_role;
create table storage.buckets (id text primary key, name text not null unique, public boolean not null default false);
create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text references storage.buckets, name text, owner_id text, unique (bucket_id, name));
alter table storage.objects enable row level security;
alter table storage.buckets enable row level security;
grant all on storage.objects, storage.buckets to anon, authenticated, service_role;
-- 'a/b/photo.jpg' becomes {a,b}
create function storage.foldername(name text) returns text[] language sql immutable as $$ select (string_to_array(name, '/'))[1 : cardinality(string_to_array(name, '/')) - 1] $$;
