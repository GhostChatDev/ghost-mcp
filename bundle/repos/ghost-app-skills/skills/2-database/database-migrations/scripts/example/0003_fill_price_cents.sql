-- no transaction
-- FILL: the old rows, 5,000 at a time with a commit after each, so that nobody waits long for a row.
-- Stopped halfway? Run it again: it takes only rows that are still empty.
do $$
declare
  last bigint := 0;
  top  bigint;
begin
  loop
    select max(id) into top from (select id from products where id > last order by id limit 5000) t;
    exit when top is null;
    update products set price_cents = round(price * 100) where id > last and id <= top and price_cents is null;
    commit;
    last := top;
    perform pg_sleep(0.01);
  end loop;
end $$;
