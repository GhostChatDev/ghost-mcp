-- The same board from PostgreSQL. Run it in an empty test database: psql -v ON_ERROR_STOP=1 -f numbers.sql
-- $1, $2 ... are parameters. shop_id stands for "whose data": it comes from the signed-in user, never from the address.
create table repairs (
  no         bigint generated always as identity primary key,
  shop_id    bigint not null,
  who        text   not null,
  what       text   not null,
  price_cent integer not null check (price_cent >= 0),
  came_at    timestamptz not null,
  promised   date   not null,
  done_at    timestamptz,
  status     text   not null check (status in ('waiting', 'working', 'ready', 'collected'))
);
create index on repairs (shop_id, promised, no);
create index on repairs (shop_id, done_at);
insert into repairs (shop_id, who, what, price_cent, came_at, promised, done_at, status)
select 1 + i % 2, 'Customer ' || i, 'Flat tire', 1950 + i % 9 * 100, now() - (400 - i) * interval '4 hours', (now() - (400 - i) * interval '4 hours')::date + 5,
       case when i < 370 then now() - (400 - i) * interval '4 hours' + interval '2 days' end, case when i < 350 then 'collected' when i < 370 then 'ready' else 'working' end
from generate_series(1, 400) i;

-- 1. Four numbers in one question, so they all belong to the same moment. The day begins at midnight in the shop, not in London.
prepare numbers(bigint, text) as
with t as (select (now() at time zone $2)::date as today)
select count(*) filter (where done_at is null and promised < today)                               as late,
       count(*) filter (where status <> 'collected')                                              as in_shop,
       percentile_cont(0.5) within group (order by extract(epoch from done_at - came_at) / 86400)
         filter (where done_at >= now() - interval '28 days')                                     as middle_days,
       coalesce(sum(price_cent) filter (where done_at >= now() - interval '28 days'), 0)          as cents_28_days
from repairs, t where shop_id = $1;

-- 2. Twelve weeks with the empty ones: the list of weeks comes first, the repairs are joined to it.
prepare weeks(bigint, text) as
with w as (select generate_series(date_trunc('week', now() at time zone $2) - interval '11 weeks', date_trunc('week', now() at time zone $2), interval '1 week') as monday)
select monday::date, count(r.no) as finished, monday = max(monday) over () as not_over_yet
from w left join repairs r on r.shop_id = $1 and r.done_at >= monday at time zone $2 and r.done_at < (monday + interval '1 week') at time zone $2
group by monday order by monday;

-- 3. One page of the list and the total. The order cannot be a parameter: choose it in code from a fixed list of columns,
--    and always put the number last, or rows with the same date jump between pages. Escape % _ \ in the search word.
prepare page(bigint, text, integer) as
select no, who, what, price_cent, promised, status, count(*) over () as total
from repairs
where shop_id = $1 and status <> 'collected' and ($2 = '' or who ilike '%' || regexp_replace($2, '([\\%_])', '\\\1', 'g') || '%')
order by promised, no
limit 10 offset ($3 - 1) * 10;

execute numbers(1, 'Europe/Amsterdam');
execute weeks(1, 'Europe/Amsterdam');
execute page(1, '', 1);
execute page(1, '%', 1); -- nobody has a % in the name: no rows

do $$ begin -- counted again in another way
  assert (select count(*) from repairs where shop_id = 1 and status in ('waiting', 'working') and promised < (now() at time zone 'Europe/Amsterdam')::date)
       = (select count(*) filter (where done_at is null and promised < (now() at time zone 'Europe/Amsterdam')::date) from repairs where shop_id = 1), 'late';
end $$;
