-- ADD: the new column, empty, at once, whatever the size of the table. The old code does not notice.
alter table products add column price_cents bigint;

-- From now on both columns follow each other, whoever writes: the old code, the new code, a person by hand.
create function products_keep_both_prices() returns trigger language plpgsql as $$
begin
  if tg_op = 'INSERT' then
    if new.price_cents is null then new.price_cents := round(new.price * 100); else new.price := new.price_cents / 100.0; end if;
  elsif new.price_cents is distinct from old.price_cents and new.price_cents is not null then
    new.price := new.price_cents / 100.0;            -- the new code wrote
  else
    new.price_cents := round(new.price * 100);       -- the old code wrote, or the filling touches the row
  end if;
  return new;
end $$;
create trigger products_keep_both_prices before insert or update on products
  for each row execute function products_keep_both_prices();
