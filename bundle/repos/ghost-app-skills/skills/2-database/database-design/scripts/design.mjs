// Proves a design: makes the booking tables in a throwaway database, tries good and bad rows, then runs both checks.
//   node scripts/design.mjs demo OUT_FOLDER       writes sentences.txt and report.md, ends with 1 if something is wrong
// For your own app: copy this file, change booking.sql to your schema and write your own "must not work" lines.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { startPostgres } from "./temp-postgres.mjs";

const [what, out] = process.argv.slice(2);
if (what !== "demo" || !out) { console.log("node scripts/design.mjs demo OUT_FOLDER"); process.exit(2); }
mkdirSync(out, { recursive: true });
const here = dirname(fileURLToPath(import.meta.url));

const FIRST_ROWS = `
insert into people (email, full_name) values ('mara@example.com', 'Mara Lind'), ('jo@example.com', 'Jo Pike'), ('sam@example.com', 'Sam Roe');
insert into places (owner_id, link_name, title, time_zone) values (1, 'mara-cuts', 'Mara Cuts', 'Europe/Berlin'), (3, 'other-place', 'Other Place', 'America/New_York');
insert into workers (place_id, full_name) values (1, 'Mara'), (1, 'Finn'), (2, 'Zoe');
insert into services (place_id, title, minutes, price_cents) values (1, 'Haircut', 45, 3250), (1, 'Colour', 120, 8900), (2, 'Haircut', 30, 4000);
insert into worker_services (place_id, worker_id, service_id) values (1, 1, 1), (1, 1, 2), (1, 2, 1);
insert into working_hours values (1, 1, '09:00', '17:00');`;
// 10 o'clock on the wall of the place, turned into a moment by the database
const book = (worker, service, day, from, to, customer = 2) => `insert into bookings (place_id, customer_id, worker_id, service_id, starts_at, ends_at, price_cents, currency)
  select 1, ${customer}, ${worker}, ${service}, timestamp '${day} ${from}' at time zone p.time_zone, timestamp '${day} ${to}' at time zone p.time_zone, 3250, p.currency from places p where p.id = 1;`;

const MUST_WORK = [
  ["a booking", book(1, 1, "2027-03-27", "10:00", "10:45")],
  ["the next one starts when the first ends", book(1, 1, "2027-03-27", "10:45", "11:30")],
  ["another worker at the same time", book(2, 1, "2027-03-27", "10:00", "10:45")],
  ["10 o'clock on the day the clocks change", book(1, 1, "2027-03-28", "10:00", "10:45")],
  ["cancel the first booking, by person 2", "with who as materialized (select set_config('app.person_id', '2', false) as p) update bookings set status = 'cancelled' from who where id = 1 and who.p = '2';"],
  ["the freed time is taken again", book(1, 1, "2027-03-27", "10:00", "10:45", 3)],
  ["the price list changes, old bookings do not", "update services set price_cents = 3600 where id = 1;"],
  ["a payment", "insert into payments (booking_id, amount_cents, outside_id) values (2, 3250, 'pay_1');"],
  ["part of it goes back", "insert into payments (booking_id, amount_cents, outside_id) values (2, -1000, 'back_1');"],
  ["forget a person, keep the booking", "update people set email = null, full_name = 'Former customer', erased_at = now() where id = 2;"],
];
const MUST_NOT_WORK = [ // [what, SQL, the code PostgreSQL must answer with]
  ["same email in capital letters", "insert into people (email, full_name) values ('MARA@example.com', 'Copy');", "23505"],
  ["a person without a name", "insert into people (email, full_name) values ('x@example.com', null);", "23502"],
  ["two bookings at once for one worker", book(1, 2, "2027-03-27", "11:00", "13:00"), "23P01"],
  ["a worker of another place", book(3, 1, "2027-03-29", "10:00", "10:45"), "23503"],
  ["a service of another place", book(1, 3, "2027-03-29", "10:00", "10:45"), "23503"],
  ["an end before the start", book(1, 1, "2027-03-29", "10:45", "10:00"), "23514"],
  ["a price below zero", "update services set price_cents = -1 where id = 1;", "23514"],
  ["a status that does not exist", "update bookings set status = 'canceled' where id = 2;", "23514"],
  ["the same payment message twice", "insert into payments (booking_id, amount_cents, outside_id) values (2, 3250, 'pay_1');", "23505"],
  ["delete a customer who has bookings", "delete from people where id = 2;", "23001"],
];
// The checker must also find something: a table with mistakes put in on purpose
const BAD_TABLES = `create schema if not exists public;
create table orders (id int primary key, user_id bigint, total double precision, created_at timestamp, status text, paid boolean, extra json);
create table users (email text);
create table lines (id bigint primary key, order_id int not null references orders);`;

const pg = await startPostgres(out), lines = [], wrong = [];
const say = (ok, text) => { lines.push(`- ${ok ? "ok" : "WRONG"}: ${text}`); if (!ok) wrong.push(text); };
try {
  pg.run(join(here, "booking.sql"));
  pg.run(FIRST_ROWS);
  const db = pg.session();
  for (const [name, sql] of MUST_WORK) { const r = await db.ask(sql); say(r.code === "00000", `works: ${name}${r.error && ` (${r.error})`}`); }
  // "restrict" answers 23001 from PostgreSQL 18 on, 23503 before
  for (const [name, sql, code] of MUST_NOT_WORK) { const r = await db.ask(sql); say(r.code === code || (code === "23001" && r.code === "23503"), `is refused: ${name} (${r.code}, ${r.error})`); }
  const one = async (sql) => (await db.ask(sql)).rows[0]?.join(" ");
  const hours = await one("select string_agg(to_char(starts_at at time zone 'UTC', 'HH24:MI'), ' ' order by starts_at) from bookings where worker_id = 1 and status = 'booked' and to_char(starts_at at time zone 'Europe/Berlin', 'HH24:MI') = '10:00';");
  say(hours === "09:00 08:00", `10 o'clock in Berlin is 09:00 UTC in winter time and 08:00 UTC a day later (${hours})`);
  const left = await one("select sum(amount_cents) from payments where booking_id = 2;");
  say(left === "2250", `paid 32.50, 10.00 back, 22.50 left, added up from the rows (${left})`);
  const history = await one("select changed_by, before->>'status', after->>'status' from booking_changes;");
  say(history === "2 booked cancelled", `the history knows who and what (${history})`);
  const old = await one("select b.price_cents, s.price_cents from bookings b join services s on s.id = b.service_id where b.id = 2;");
  say(old === "3250 3600", `the old booking keeps its price (${old})`);
  const good = pg.run(join(here, "schema-check.sql")).trim();
  say(good === "", `the checker finds nothing in booking.sql ${good}`);
  const sentences = pg.run(join(here, "read-back.sql"));
  writeFileSync(join(out, "sentences.txt"), sentences);
  say(sentences.includes("Each row of bookings belongs to exactly one row of people (customer_id)."), `${sentences.trim().split("\n").length} sentences in sentences.txt`);
  pg.run("drop schema public cascade;" + BAD_TABLES);
  const bad = pg.run(join(here, "schema-check.sql")).trim().split("\n");
  say(bad.length === 10, `the checker finds all 10 mistakes put in on purpose (${bad.length}):\n${bad.map((b) => `  - ${b}`).join("\n")}`);
} finally { await pg.stop(); }
writeFileSync(join(out, "report.md"), `# Does the design hold?\n\n${lines.join("\n")}\n`);
console.log(`${lines.join("\n")}\n${wrong.length ? `WRONG: ${wrong.length}` : `OK: ${lines.length} checks, report in ${join(out, "report.md")}`}`);
process.exit(wrong.length ? 1 : 0);
