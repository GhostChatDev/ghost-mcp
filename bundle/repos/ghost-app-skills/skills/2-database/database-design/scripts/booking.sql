-- The database of "Nook", an invented app where small salons take bookings. PostgreSQL 15 or newer.
--   createdb nook_try && psql -d nook_try -v ON_ERROR_STOP=1 -f scripts/booking.sql
-- Every line answers one sentence about the app. Copy the shape, change the names.
begin;

create extension if not exists btree_gist;  -- lets "same worker" and "times overlap" stand in one rule

-- "A person has an email. Two people never share one." Capital letters do not make a new person.
create table people (
  id         bigint generated always as identity primary key,
  email      text check (email like '%_@_%' and length(email) <= 254),
  full_name  text not null check (length(full_name) between 1 and 200),
  created_at timestamptz not null default now(),
  erased_at  timestamptz,                    -- asked to be forgotten: email empty, name "Former customer", bookings stay
  check ((erased_at is null) = (email is not null))
);
create unique index people_email_once on people (lower(email));

-- "A place belongs to one person." The owner cannot be deleted while the place is there.
create table places (
  id         bigint generated always as identity primary key,
  owner_id   bigint not null references people on delete restrict,
  link_name  text not null unique check (link_name ~ '^[a-z0-9-]{3,40}$'),
  title      text not null check (length(title) between 1 and 120),
  time_zone  text not null,                  -- a name like Europe/Berlin, never "+01:00": summer time moves the clock
  currency   text not null default 'EUR' check (currency ~ '^[A-Z]{3}$'),
  created_at timestamptz not null default now()
);
create index places_of_owner on places (owner_id);

-- "A place has workers." A worker who leaves is hidden, not deleted: old bookings still name them.
create table workers (
  id        bigint generated always as identity primary key,
  place_id  bigint not null references places on delete cascade,
  full_name text not null check (length(full_name) between 1 and 200),
  left_at   timestamptz,
  unique (place_id, id)                      -- so that others can point at "this worker OF THIS place"
);

-- "A place offers services with a length and a price." Money: whole cents, never a comma.
create table services (
  id          bigint generated always as identity primary key,
  place_id    bigint not null references places on delete cascade,
  title       text not null check (length(title) between 1 and 120),
  minutes     int not null check (minutes between 5 and 600),
  price_cents bigint not null check (price_cents >= 0),
  hidden_at   timestamptz,
  unique (place_id, id)
);
create unique index services_title_once on services (place_id, lower(title)) where hidden_at is null;

-- "A worker can do many services, a service can be done by many workers." Many to many: a table between.
create table worker_services (
  place_id   bigint not null,
  worker_id  bigint not null,
  service_id bigint not null,
  primary key (place_id, worker_id, service_id),
  foreign key (place_id, worker_id)  references workers  (place_id, id) on delete cascade,
  foreign key (place_id, service_id) references services (place_id, id) on delete cascade
);
create index worker_services_service on worker_services (place_id, service_id);

-- "Anna works Mondays from 9 to 17." A clock on the wall, not a moment: so no time zone here, the place has it.
create table working_hours (
  worker_id bigint not null references workers on delete cascade,
  weekday   int not null check (weekday between 1 and 7),        -- 1 is Monday, as in extract(isodow from ...)
  opens     time not null,
  closes    time not null,
  primary key (worker_id, weekday, opens),
  check (opens < closes)
);

-- "A customer books a service with a worker at a moment."
create table bookings (
  id          bigint generated always as identity primary key,
  public_code uuid not null unique default gen_random_uuid(),   -- goes into links and emails, cannot be guessed
  place_id    bigint not null references places on delete restrict,
  customer_id bigint not null references people on delete restrict,
  worker_id   bigint not null,
  service_id  bigint not null,
  starts_at   timestamptz not null,
  ends_at     timestamptz not null,
  price_cents bigint not null check (price_cents >= 0),         -- copied: tomorrow's new price must not change old bookings
  currency    text not null check (currency ~ '^[A-Z]{3}$'),
  status      text not null default 'booked' check (status in ('booked', 'done', 'missed', 'cancelled')),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  check (ends_at > starts_at and ends_at <= starts_at + interval '12 hours'),
  foreign key (place_id, worker_id)  references workers  (place_id, id),
  foreign key (place_id, service_id) references services (place_id, id),
  -- "Nobody is booked twice at the same time." Also true when two people press the button in the same second.
  constraint worker_is_free exclude using gist (worker_id with =, tstzrange(starts_at, ends_at) with &&) where (status <> 'cancelled')
);
create index bookings_of_place on bookings (place_id, starts_at);
create index bookings_of_customer on bookings (customer_id, starts_at desc);
create index bookings_of_worker on bookings (place_id, worker_id);
create index bookings_of_service on bookings (place_id, service_id);

-- "Money comes and goes back." One row for each movement, never a changed sum. Minus is money back.
create table payments (
  id           bigint generated always as identity primary key,
  booking_id   bigint not null references bookings on delete restrict,
  amount_cents bigint not null check (amount_cents <> 0),
  outside_id   text not null unique,         -- the number of the payment service: the same message twice counts once
  paid_at      timestamptz not null default now()
);
create index payments_of_booking on payments (booking_id);

-- "Who moved my appointment?" The history is written by the database, so no part of the app can forget it.
create table booking_changes (
  id         bigint generated always as identity primary key,
  booking_id bigint not null references bookings on delete cascade,
  changed_at timestamptz not null default now(),
  changed_by bigint references people on delete set null,       -- empty: the app itself did it
  before     jsonb not null,
  after      jsonb not null
);
create index booking_changes_of_booking on booking_changes (booking_id, changed_at);
create index booking_changes_by_person on booking_changes (changed_by);

create function note_booking_change() returns trigger language plpgsql as $$
begin
  new.updated_at := now();
  if (old.status, old.starts_at, old.ends_at, old.worker_id, old.price_cents)
     is distinct from (new.status, new.starts_at, new.ends_at, new.worker_id, new.price_cents) then
    insert into booking_changes (booking_id, changed_by, before, after)
    values (old.id, nullif(current_setting('app.person_id', true), '')::bigint,
            jsonb_build_object('status', old.status, 'starts_at', old.starts_at, 'worker_id', old.worker_id, 'price_cents', old.price_cents),
            jsonb_build_object('status', new.status, 'starts_at', new.starts_at, 'worker_id', new.worker_id, 'price_cents', new.price_cents));
  end if;
  return new;
end $$;
create trigger bookings_note_change before update on bookings for each row execute function note_booking_change();

commit;
