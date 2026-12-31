-- The start: a shop that saved prices as 12.34, with 200,000 products.
create table products (
  id    bigint generated always as identity primary key,
  title text not null,
  price numeric(10, 2) not null
);
insert into products (title, price) select 'Product ' || n || repeat(' words', 10), (100 + n % 9000) / 100.0 from generate_series(1, 200000) n;
