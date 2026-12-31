-- Tables for payments in PostgreSQL 15 or newer: each message once, each order delivered once.
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f payments.sql    makes schema pay_app, tries it, rolls the try-out back
-- Copy the part above the line "TRY" into a migration. team_id and orders stand for your own tables. Keep the schema of its own:
-- with Supabase the browser can ask the schema public, see row-rules-and-supabase.
create schema if not exists pay_app;
set search_path = pay_app;
create table if not exists stripe_events (id text primary key, type text not null, at timestamptz not null default now());
create table if not exists subscriptions (
  id text primary key,                       -- sub_...
  team_id uuid not null,
  customer text not null,                    -- cus_...
  status text not null,
  price text not null,
  period_end timestamptz not null,
  ends_at timestamptz,                       -- set when it is cancelled for later
  past_due_since timestamptz,
  read_at timestamptz not null default now() -- when we last asked Stripe
);
create index if not exists subscriptions_team on subscriptions (team_id);
create table if not exists orders (
  id uuid primary key default gen_random_uuid(),
  team_id uuid not null,
  amount bigint not null check (amount > 0), -- in the smallest coin: 1900 is 19.00. Never a number with a point
  currency char(3) not null check (currency = lower(currency)),   -- Stripe writes eur, not EUR
  paid_at timestamptz
);
create table if not exists jobs (id bigint generated always as identity primary key, kind text not null, about text not null, unique (kind, about));
create table if not exists trials (team_id uuid primary key, at timestamptz not null default now());   -- one trial for each team, for ever

-- The transaction for one message, step by step. A second delivery at the same moment WAITS at the first line until this one is done.
--   begin;
--   insert into stripe_events (id, type) values ($1, $2) on conflict do nothing returning id;     no row: seen before, rollback, answer 200
--   select pg_advisory_xact_lock(hashtextextended($3, 0));                                        $3: sub_... or cs_..., one at a time
--   ... ask Stripe for the subscription as it is now, then save it ...
--   commit;                                                                                       error: rollback, answer 500, it comes again
create or replace function mark_paid(p_order uuid) returns boolean language plpgsql set search_path = pay_app as $$
begin
  update orders set paid_at = now() where id = p_order and paid_at is null;
  if not found then return false; end if;
  insert into jobs (kind, about) values ('deliver', p_order::text);        -- with queue.sql of jobs-webhooks-and-emails: perform add_job('deliver', jsonb_build_object('order', p_order), 'deliver:' || p_order)
  return true;
end $$;
-- The same rule as STATES in webhook.mjs, for queries and row rules
create or replace function has_plan(p_team uuid) returns boolean language sql stable set search_path = pay_app as $$
  select exists (select 1 from subscriptions where team_id = p_team and
    (status in ('active', 'trialing') or (status = 'past_due' and past_due_since > now() - interval '7 days')))
$$;

-- TRY ---------------------------------------------------------------------------------------------------------------
begin;
do $$
declare t uuid := gen_random_uuid(); o uuid; n int;
begin
  insert into stripe_events (id, type) values ('evt_1', 'x') on conflict do nothing; get diagnostics n = row_count; assert n = 1, 'new message';
  insert into stripe_events (id, type) values ('evt_1', 'x') on conflict do nothing; get diagnostics n = row_count; assert n = 0, 'seen before';
  insert into orders (team_id, amount, currency) values (t, 1900, 'eur') returning id into o;
  assert mark_paid(o), 'first time'; assert not mark_paid(o), 'second time nothing'; assert (select count(*) from jobs where about = o::text) = 1, 'one delivery';
  assert not has_plan(t), 'no plan yet';
  insert into subscriptions values ('sub_1', t, 'cus_1', 'active', 'price_1', now() + interval '20 days'); assert has_plan(t), 'active';
  update subscriptions set status = 'past_due', past_due_since = now() - interval '6 days'; assert has_plan(t), 'a week to mend the card';
  update subscriptions set past_due_since = now() - interval '8 days'; assert not has_plan(t), 'then it is over';
  update subscriptions set status = 'canceled'; assert not has_plan(t), 'ended';
end $$;
rollback;
\echo OK
