-- A queue for work that is done later, for PostgreSQL 15 or newer. Put it into a migration as it is.
-- Try it: node scripts/worker.mjs demo OUT     The worker in worker.mjs uses these functions.
-- A job is: ready -> running -> done, or back to ready with a longer wait, or failed after the last try.

create table jobs (
  id          bigint generated always as identity primary key,
  kind        text not null check (length(kind) between 1 and 60),
  payload     jsonb not null default '{}',              -- ids, no passwords and no whole files
  state       text not null default 'ready' check (state in ('ready', 'running', 'done', 'failed')),
  run_at      timestamptz not null default now(),
  tries       int not null default 0,
  max_tries   int not null default 6 check (max_tries between 1 and 50),
  unique_key  text unique,                              -- 'daily-report:2026-12-26' goes in only once, whoever adds it
  lease       uuid,                                     -- says which worker has it right now
  lease_until timestamptz,                              -- after this moment the worker counts as dead
  last_error  text,
  created_at  timestamptz not null default now(),
  finished_at timestamptz
);
create index jobs_next on jobs (run_at, id) where state = 'ready';
create index jobs_lost on jobs (lease_until) where state = 'running';

-- Only the owner of the table gets in. Needed where tables can be reached from outside, as in Supabase.
alter table jobs enable row level security;

-- Call this in the same transaction as the change it belongs to: both are saved, or neither.
-- Gives the id, or null if a job with this unique_key was there already.
create function add_job(p_kind text, p_payload jsonb default '{}', p_unique_key text default null,
                        p_run_at timestamptz default now(), p_max_tries int default 6) returns bigint
language sql as $$
  insert into jobs (kind, payload, unique_key, run_at, max_tries)
  values (p_kind, p_payload, p_unique_key, p_run_at, p_max_tries)
  on conflict (unique_key) do nothing returning id
$$;

-- Takes up to p_most jobs. "skip locked": workers that ask at the same moment don't wait for each other and never get the same job.
create function claim_jobs(p_kinds text[], p_most int default 1, p_lease_seconds int default 60) returns setof jobs
language plpgsql as $$
begin
  -- a job that took its worker down each time must not come back for ever
  update jobs set state = 'failed', lease = null, finished_at = now(), last_error = coalesce(last_error, 'the worker died while doing it')
   where id in (select id from jobs where state = 'running' and lease_until < now() and tries >= max_tries for update skip locked);
  return query
  with picked as materialized (
    select j.id from jobs j
     where j.kind = any (p_kinds)
       and ((j.state = 'ready' and j.run_at <= now()) or (j.state = 'running' and j.lease_until < now()))
     order by j.run_at, j.id limit p_most
     for update skip locked)
  update jobs j set state = 'running', tries = j.tries + 1, lease = gen_random_uuid(), lease_until = now() + make_interval(secs => p_lease_seconds)
    from picked where j.id = picked.id
  returning j.*;
end $$;

-- These three give false when the job is not yours any more (you were too slow and another worker has it).
create function finish_job(p_id bigint, p_lease uuid) returns boolean language plpgsql as $$
begin
  update jobs set state = 'done', finished_at = now(), lease = null, lease_until = null, last_error = null
   where id = p_id and lease = p_lease and state = 'running';
  return found;
end $$;

create function extend_job(p_id bigint, p_lease uuid, p_lease_seconds int default 60) returns boolean language plpgsql as $$
begin
  update jobs set lease_until = now() + make_interval(secs => p_lease_seconds) where id = p_id and lease = p_lease and state = 'running';
  return found;
end $$;

-- Waits about 20 s, 40 s, 80 s ... at most 6 hours, each between half and one and a half times that, so that not all come back at once.
-- p_give_up: trying again cannot help (the address does not exist, the input is wrong).
create function fail_job(p_id bigint, p_lease uuid, p_error text, p_give_up boolean default false) returns boolean language plpgsql as $$
begin
  update jobs set last_error = left(p_error, 2000), lease = null, lease_until = null,
         state = case when p_give_up or tries >= max_tries then 'failed' else 'ready' end,
         finished_at = case when p_give_up or tries >= max_tries then now() end,
         run_at = now() + make_interval(secs => least(10 * power(2, least(tries, 20)), 21600) * (0.5 + random()))
   where id = p_id and lease = p_lease and state = 'running';
  return found;
end $$;

-- Webhooks that came in. The primary key makes "only once" true, also when the same one comes twice in the same moment.
create table webhook_events (
  source text not null, event_id text not null check (length(event_id) <= 200), came_at timestamptz not null default now(),
  primary key (source, event_id)
);
alter table webhook_events enable row level security;

-- true: new, and a job for it is in the queue. false: had it already, answer 200 and do nothing.
create function take_event(p_source text, p_event_id text, p_kind text, p_payload jsonb) returns boolean language plpgsql as $$
begin
  insert into webhook_events (source, event_id) values (p_source, p_event_id) on conflict do nothing;
  if not found then return false; end if;
  perform add_job(p_kind, p_payload);
  return true;
end $$;

-- Clean up, once a day (30 days; an event must stay longer than its sender tries again, often 3 days):
--   delete from jobs where state = 'done' and finished_at < now() - interval '30 days';
--   delete from webhook_events where came_at < now() - interval '30 days';
-- How is the queue? The age of the oldest waiting job is the number to watch:
--   select kind, state, count(*), max(now() - run_at) filter (where state = 'ready') as waits from jobs group by 1, 2 order by 1, 2;
-- Try a failed one again, after its cause is mended:
--   update jobs set state = 'ready', tries = 0, run_at = now(), finished_at = null where id = 123 and state = 'failed';
