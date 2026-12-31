// Two people press the button at the same moment: shows what goes wrong and four ways that hold.
//   node scripts/two-people.mjs demo OUT_FOLDER       writes two-people.md, ends with 1 if one of them does not hold
// Two connections, A and B, are walked through step by step, so the bad moment happens every time and not by luck.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { startPostgres } from "./temp-postgres.mjs";

const [what, out] = process.argv.slice(2);
if (what !== "demo" || !out) { console.log("node scripts/two-people.mjs demo OUT_FOLDER"); process.exit(2); }
mkdirSync(out, { recursive: true });
const pg = await startPostgres(out, ["deadlock_timeout=200ms"]);
const lines = [], wrong = [];
const say = (ok, text) => { lines.push(`- ${ok ? "ok" : "WRONG"}: ${text}`); if (!ok) wrong.push(text); };
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  pg.run(`create table events (id int primary key, seats_left int not null, version int not null default 1, title text not null default 'Concert');
    create table tickets (id bigint generated always as identity primary key, event_id int not null references events, person text not null);
    create table tasks (id int primary key, done_by text);`);
  const a = pg.session(), b = pg.session();
  const both = async (sql) => { for (const s of [a, b]) { const r = await s.ask(sql); if (r.error) throw new Error(r.error); } };
  const fresh = () => a.ask("with x as (delete from tickets) insert into events (id, seats_left) values (1, 1), (2, 1) on conflict (id) do update set seats_left = 1, version = 1, title = 'Concert';");
  const one = async (sql) => (await a.ask(sql)).rows[0]?.[0];
  const sold = () => one("select count(*) from tickets;");
  const buy = (who) => `insert into tickets (event_id, person) values (1, '${who}');`;

  // 1. Wrong: look first, write later. Both see one free seat.
  await fresh();
  await both("begin;");
  const seen = [await a.ask("select seats_left from events where id = 1;"), await b.ask("select seats_left from events where id = 1;")].map((r) => r.rows[0][0]);
  await a.ask(buy("A")); await a.ask("update events set seats_left = 0 where id = 1;"); await a.ask("commit;");
  await b.ask(buy("B")); await b.ask("update events set seats_left = 0 where id = 1;"); await b.ask("commit;");
  say(seen.join() === "1,1" && await sold() === "2", `look, then write: 1 seat, ${await sold()} tickets sold. This is the bug, also inside a transaction`);

  // 2. Right: one update that looks and writes. The second one waits, looks again and changes 0 rows.
  await fresh();
  await both("begin;");
  const take = "update events set seats_left = seats_left - 1 where id = 1 and seats_left > 0 returning seats_left;";
  const first = await a.ask(take); await a.ask(buy("A"));
  const waiting = b.ask(take); // no await: B stands still until A is through
  await pause(150);
  const isWaiting = await pg.session().ask("select count(*) from pg_stat_activity where wait_event_type = 'Lock';");
  await a.ask("commit;");
  const second = await waiting;
  await b.ask("rollback;");
  say(first.rows.length === 1 && second.rows.length === 0 && isWaiting.rows[0][0] === "1" && await sold() === "1", "one update with the condition in it: B waits, gets 0 rows, 1 ticket sold");

  // 3. Right: lock the row first, when there is thinking to do between looking and writing.
  await fresh();
  await both("begin;");
  await a.ask("select seats_left from events where id = 1 for update;");
  const locked = b.ask("select seats_left from events where id = 1 for update;");
  await a.ask(buy("A")); await a.ask("update events set seats_left = 0 where id = 1;"); await a.ask("commit;");
  const now = (await locked).rows[0][0];
  await b.ask("rollback;");
  say(now === "0" && await sold() === "1", `select ... for update: B waits and then sees ${now} seats, 1 ticket sold`);

  // 4. Right: a form that was open for minutes. Save only if nobody saved in between.
  await fresh();
  const save = (title) => `update events set title = '${title}', version = version + 1 where id = 1 and version = 1 returning version;`;
  const [x, y] = [await a.ask(save("Evening concert")), await b.ask(save("Big concert"))];
  say(x.rows.length === 1 && y.rows.length === 0 && await one("select title from events where id = 1;") === "Evening concert", "a version number in the update: the second save changes 0 rows, the app says \"someone changed this, look again\"");

  // 5. Workers that share a list of tasks: each takes the next free one, nobody waits.
  await a.ask("insert into tasks (id) values (1), (2), (3);");
  await both("begin;");
  const next = "select id from tasks where done_by is null order by id limit 1 for update skip locked;";
  const [p, q] = [await a.ask(next), await b.ask(next)];
  await both("rollback;");
  say(p.rows[0][0] === "1" && q.rows[0][0] === "2", "for update skip locked: A takes task 1, B task 2 at once");

  // 6. Each holds what the other wants. PostgreSQL stops one of them with 40P01.
  await fresh();
  const add = (id) => `update events set seats_left = seats_left + 1 where id = ${id};`;
  await both("begin;");
  await a.ask(add(1)); await b.ask(add(2));
  const results = await Promise.all([a.ask(add(2)), b.ask(add(1))]);
  await both("rollback;");
  say(results.filter((r) => r.code === "40P01").length === 1, "rows locked in a different order: a deadlock, one of the two gets 40P01 and must start again");
  await both("begin;");
  await a.ask(add(1));
  const later = b.ask(add(1));
  await a.ask(add(2)); await a.ask("commit;");
  const codes = [(await later).code, (await b.ask(add(2))).code, (await b.ask("commit;")).code];
  say(codes.every((c) => c === "00000"), "both lock in the same order (small id first): one waits, both get through");
  say(await one("select sum(seats_left) from events;") === "6", "and nothing is lost: 1 + 1 seats and four times one more is 6");
} finally { await pg.stop(); }
writeFileSync(join(out, "two-people.md"), `# Two people at the same moment\n\n${lines.join("\n")}\n`);
console.log(`${lines.join("\n")}\n${wrong.length ? `WRONG: ${wrong.length}` : `OK: ${lines.length} checks`}`);
process.exit(wrong.length ? 1 : 0);
