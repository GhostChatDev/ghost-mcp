create table people (
  id int generated always as identity primary key,
  name text not null,
  token_hash text not null unique
);
create table tools (
  id int generated always as identity primary key,
  owner_id int not null references people,
  name text not null
);
create table loans (
  id int generated always as identity primary key,
  tool_id int not null references tools on delete cascade,
  person_id int not null references people,
  due date not null,
  returned date
);
-- one tool, one open loan: the database says so, not only the code
create unique index one_open_loan on loans (tool_id) where returned is null;
