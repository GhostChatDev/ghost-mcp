-- REMOVE: only when no running server, job or report uses "price" any more, and after a backup. There is no way back.
drop trigger products_keep_both_prices on products;
drop function products_keep_both_prices();
alter table products drop column price;
