// A price moves from "price" (12.34) to "price_cents" (1234) in a table with 200,000 rows while the shop stays open.
//   node scripts/live-change.mjs demo OUT_FOLDER     writes report.md, ends with 1 if a customer sees a mistake or a cent is lost
// Old code and new code ask the database all the time, as during a deploy. We measure the longest time anyone had to wait,
// then do the same in one step, and at last show what one slow reader does to a change without lock_timeout.
import { spawn } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { startPostgres } from "./temp-postgres.mjs";

const [what, out] = process.argv.slice(2);
if (what !== "demo" || !out) { console.log("node scripts/live-change.mjs demo OUT_FOLDER"); process.exit(2); }
const here = dirname(fileURLToPath(import.meta.url)), folder = join(resolve(out), "migrations");
if (existsSync(folder)) { console.log(`${folder} is there already, give an empty folder`); process.exit(2); }
mkdirSync(folder, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const pg = await startPostgres(out), lines = [], wrong = [];
const say = (ok, text) => { const l = `- ${ok ? "ok" : "WRONG"}: ${text}`; lines.push(l); console.log(l); if (!ok) wrong.push(text); };

// Customers: they read a product and change its price, again and again, until stop()
function customers(name, read, write) {
  const db = pg.session(), seen = { name, asked: 0, longest: 0, errors: [] };
  let go = true;
  const work = (async () => {
    while (go) {
      const id = 1 + Math.floor(Math.random() * 200000);
      for (const sql of [read(id), write(id)]) {
        const r = await db.ask(sql);
        seen.asked++; seen.longest = Math.max(seen.longest, r.ms);
        if (r.error || (r.rows.length && !(Number(r.rows[0][0]) >= 0 && r.rows[0][0] !== ""))) seen.errors.push(r.error || `empty price in product ${id}`);
      }
      await wait(2);
    }
  })();
  return { seen, stop: async () => { go = false; await work; await db.close(); return seen; } };
}
const oldCode = () => customers("old code", (id) => `select price from products where id = ${id};`, (id) => `update products set price = price + 0.01 where id = ${id};`);
const newCode = () => customers("new code", (id) => `select price_cents from products where id = ${id};`, (id) => `update products set price_cents = price_cents + 1 where id = ${id};`);
const about = (s) => `${s.name}: ${s.asked} questions, ${s.errors.length} mistakes, longest wait ${s.longest.toFixed(0)} ms`;

const files = readdirSync(join(here, "example")).sort();
const migrate = (number) => new Promise((yes, no) => { // puts the next file into the folder and runs it, as a release does
  copyFileSync(join(here, "example", files[number - 1]), join(folder, files[number - 1]));
  const env = { ...pg.env, DATABASE_URL: `postgres://postgres:${pg.env.PGPASSWORD}@127.0.0.1:${pg.port}/postgres`, MIGRATE_LOCK_TIMEOUT: "200ms" };
  const c = spawn(process.execPath, [join(here, "migrate.mjs"), "up", folder], { env });
  let text = "";
  for (const s of [c.stdout, c.stderr]) s.on("data", (d) => { text += d; });
  c.on("close", (code) => (code ? no(new Error(text)) : yes(text)));
});
try {
  const db = pg.session(), one = async (sql) => { const r = await db.ask(sql); if (r.error) throw new Error(r.error); return r.rows[0]?.[0]; };
  await migrate(1);
  await db.ask("vacuum analyze products;");
  const old = oldCode();
  await wait(300);
  for (const n of [2, 3, 4, 5]) await migrate(n);
  const fresh = newCode();              // the new code goes live, the old one still runs on the other server
  await wait(500);
  const oldSeen = await old.stop();     // the last old server is gone
  say(await one("select count(*) from products where price_cents <> round(price * 100);") === "0", "after filling, both columns say the same in all 200,000 rows");
  const before = await one("select count(*) || ' ' || (select attnotnull from pg_attribute where attrelid = 'products'::regclass and attname = 'price_cents') from products;");
  say(before === "200000 true", "no row is lost and the new column cannot be empty");
  await migrate(6);
  await wait(300);
  const newSeen = await fresh.stop();
  say(!oldSeen.errors.length && oldSeen.asked > 100, about(oldSeen) + (oldSeen.errors[0] ? ` (${oldSeen.errors[0]})` : ""));
  say(!newSeen.errors.length && newSeen.asked > 100, about(newSeen) + (newSeen.errors[0] ? ` (${newSeen.errors[0]})` : ""));
  const small = Math.max(oldSeen.longest, newSeen.longest);

  // The same in one step, on a copy of the start
  await db.ask("drop table products;");
  pg.run(join(here, "example", files[0]));
  await db.ask("vacuum analyze products;");
  const again = oldCode();
  await wait(300);
  await db.ask("alter table products alter column price type bigint using round(price * 100);");
  await wait(300);
  const crash = await again.stop();
  say(crash.longest > small, `in one step instead: everybody stood still for ${crash.longest.toFixed(0)} ms (six steps: ${small.toFixed(0)} ms), it grows with the table, and the old code now shows 12.34 as 1234`);

  // One slow report reads the table for 1.5 seconds. A quick "add column" queues behind it, and everybody else behind that.
  for (const [timeout, name] of [["0", "without lock_timeout"], ["100ms", "with lock_timeout 100 ms and trying again"]]) {
    const report = pg.session(), change = pg.session(), guests = oldCode();
    await report.ask("begin;"); await report.ask("select count(*) from products;");
    await change.ask(`set lock_timeout = '${timeout}';`);
    const changing = (async () => { for (let i = 0; i < 20; i++) { if (!(await change.ask(`alter table products add column if not exists note_${timeout} text;`)).error) return; await wait(300); } throw new Error("never got the lock"); })();
    await wait(1500);
    await report.ask("commit;");
    await changing;
    const g = await guests.stop();
    say(timeout === "0" ? g.longest > 1000 : g.longest < 600, `a slow report and a change ${name}: customers waited up to ${g.longest.toFixed(0)} ms`);
  }
} catch (e) { say(false, e.message); } finally { await pg.stop(); }
writeFileSync(join(out, "report.md"), `# A change while the shop is open\n\n${lines.join("\n")}\n`);
console.log(wrong.length ? `WRONG: ${wrong.length}` : `OK: ${lines.length} checks`);
process.exit(wrong.length ? 1 : 0);
