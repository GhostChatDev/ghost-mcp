-- no transaction
-- PROVE: reads the whole table, but reading and writing go on meanwhile. Fails if one row is still empty.
alter table products validate constraint price_cents_there;
-- PostgreSQL trusts the proven rule and does not read the table again.
set lock_timeout = '3s';
alter table products alter column price_cents set not null;
