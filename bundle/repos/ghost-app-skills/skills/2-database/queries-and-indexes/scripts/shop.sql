-- An invented shop with 100,000 orders, to measure queries on. No index yet besides the primary keys.
select setseed(0.42);
create table customers (id bigint generated always as identity primary key, email text not null, full_name text not null);
create table orders (
  id          bigint generated always as identity primary key,
  customer_id bigint not null references customers,
  title       text not null,
  status      text not null check (status in ('open', 'done')),
  total_cents bigint not null,
  created_at  timestamptz not null
);
insert into customers (email, full_name) select 'Person' || n || '@Example.com', 'Person ' || n from generate_series(1, 5000) n;
insert into orders (customer_id, title, status, total_cents, created_at)
select 1 + floor(random() * 5000)::int,
       case when n % 2000 = 0 then 'brass lamp no ' || n else (array['red','blue','green','small','large','old','round'])[1 + floor(random() * 7)::int] || ' ' ||
       (array['chair','table','shelf','mirror','carpet','clock','vase'])[1 + floor(random() * 7)::int] || ' no ' || n end,        -- 50 lamps to search for
       case when random() < 0.01 then 'open' else 'done' end,
       (500 + floor(random() * 20000))::bigint,
       timestamptz '2027-01-01 00:00Z' + n * interval '3 minutes'
from generate_series(1, 100000) n;
vacuum analyze customers;
vacuum analyze orders;
