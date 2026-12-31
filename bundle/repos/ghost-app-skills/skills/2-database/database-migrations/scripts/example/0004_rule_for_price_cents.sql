-- The rule holds for every new row from here on. "not valid" means: the old rows are not looked at yet, so this is quick.
alter table products add constraint price_cents_there check (price_cents is not null and price_cents >= 0) not valid;
