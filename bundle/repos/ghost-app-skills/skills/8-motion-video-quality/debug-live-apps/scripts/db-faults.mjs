#!/usr/bin/env node
// Two database faults for real, in a throwaway PostgreSQL of its own:
//   queue:  a small change of a table waits for a forgotten transaction, and then every visitor waits behind it
//   double: two people book the same seat because the program first looks and then writes
//   node scripts/db-faults.mjs demo OUT_FOLDER
// Needs the PostgreSQL programs (15 or newer; set PG_BIN if they are somewhere unusual). Listens on 127.0.0.1 only, own password, deleted after.
import { spawn, spawnSync } from "node:child_process";
import { chownSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { randomBytes } from "node:crypto";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const [what, out] = process.argv.slice(2), here = dirname(fileURLToPath(import.meta.url));
if (what !== "demo" || !out) { console.error("node scripts/db-faults.mjs demo OUT_FOLDER"); process.exit(2); }
const sleep = (ms) => new Promise((yes) => setTimeout(yes, ms));

// ---- a throwaway server
const debian = "/usr/lib/postgresql";
const places = [process.env.PG_BIN, ...(existsSync(debian) ? readdirSync(debian).sort((a, b) => b - a).map((v) => join(debian, v, "bin")) : []), ...(process.env.PATH || "").split(":")];
const bin = places.find((p) => p && existsSync(join(p, "initdb")));
if (!bin) { console.error("PostgreSQL programs not found (initdb). Set PG_BIN to their folder."); process.exit(2); }
const home = join(resolve(out), "db-faults-pg"), data = join(home, "data"), secret = randomBytes(12).toString("hex");
if (existsSync(home)) { console.error(`${home} is there already. Is another one running? Look, then remove it.`); process.exit(2); }
mkdirSync(home, { recursive: true, mode: 0o700 }); writeFileSync(join(home, "pw"), secret, { mode: 0o600 });
let before = []; // PostgreSQL does not run as root: then it runs as the user "postgres" (or "nobody"), who may read through closed parent folders
if (process.getuid?.() === 0) {
  const users = readFileSync("/etc/passwd", "utf8").split("\n").map((l) => l.split(":")), user = users.find((u) => u[0] === "postgres") || users.find((u) => u[0] === "nobody");
  const caps = ["--inh-caps=+dac_read_search", "--ambient-caps=+dac_read_search"];
  before = ["setpriv", `--reuid=${user[2]}`, `--regid=${user[3]}`, "--clear-groups", ...caps];
  if (spawnSync(before[0], [...before.slice(1), "true"]).status !== 0) before = before.slice(0, 4);
  for (const f of [home, join(home, "pw")]) chownSync(f, Number(user[2]), Number(user[3]));
}
function tool(name, args) {
  const all = [...before, join(bin, name), ...args], r = spawnSync(all[0], all.slice(1), { cwd: "/", stdio: ["ignore", "ignore", "pipe"], encoding: "utf8" });
  if (r.status !== 0) throw new Error(`${name}: ${r.stderr || r.error}`);
}
let up = false; const open = new Set();
process.on("exit", () => { for (const c of open) c.kill("SIGKILL"); if (up) tool("pg_ctl", ["-D", data, "-m", "immediate", "-w", "stop"]); rmSync(home, { recursive: true, force: true }); });
for (const s of ["SIGINT", "SIGTERM"]) process.once(s, () => process.exit(130));
const port = await new Promise((yes) => { const s = createServer().listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => yes(port)); }); });
tool("initdb", ["-D", data, "-U", "postgres", "-A", "scram-sha-256", `--pwfile=${join(home, "pw")}`, "-E", "UTF8", "--locale=C", "--no-sync"]);
tool("pg_ctl", ["-D", data, "-w", "-l", join(home, "log"), "-o", `-p ${port} -c listen_addresses=127.0.0.1 -c unix_socket_directories= -c fsync=off`, "start"]); up = true;
const env = { ...process.env, PGHOST: "127.0.0.1", PGPORT: String(port), PGUSER: "postgres", PGPASSWORD: secret, PGDATABASE: "postgres" };

// ---- a connection that stays open, like one of an app's pool. ask() gives { code, rows, ms }; code 00000 means fine
function person(name) {
  const child = spawn(join(bin, "psql"), ["-XqAt"], { env: { ...env, PGAPPNAME: name }, stdio: ["pipe", "pipe", "ignore"] });
  open.add(child); child.on("close", () => open.delete(child));
  let text = "", wait = null, last = Promise.resolve();
  child.stdout.on("data", (d) => { text += d; const m = text.match(/@@(\w+)\n/); if (m && wait) { const w = wait; wait = null; w.yes({ code: m[1], rows: text.slice(0, m.index).trim().split("\n"), ms: Math.round(performance.now() - w.from) }); text = ""; } });
  return { ask: (sql) => (last = last.then(() => new Promise((yes) => { wait = { yes, from: performance.now() }; child.stdin.write(`${sql}\n\\echo @@:SQLSTATE\n`); }))) };
}
const inTime = (promise, ms) => Promise.race([promise, sleep(ms).then(() => ({ code: `no answer in ${ms} ms`, ms }))]);
const boss = person("setup"); let wrong = 0;
const check = (name, isRed, isGreen) => { if (!isRed || !isGreen) { wrong++; console.log(`WRONG: ${name}`); } };

// ---- 1. the queue
await boss.ask("create table orders (id int primary key, cups int not null); insert into orders select n, 2 from generate_series(1, 100) n;");
async function changeTable(sql, look) {
  const report = person("monthly-report"), update = person("release-42"), visitor = person("web");
  await report.ask("begin; select count(*) from orders;"); // and then it writes a mail for ten minutes, the transaction still open
  const change = update.ask(sql); await sleep(200);
  const visit = visitor.ask("select cups from orders where id = 7;"); await sleep(300);
  if (look) console.log(spawnSync(join(bin, "psql"), ["-X", "-f", join(here, "who-blocks.sql")], { env, encoding: "utf8" }).stdout.trim());
  const seen = await inTime(visit, 1500);
  await report.ask("commit;"); await change; await visit;
  return { visitor: seen.code === "00000" ? `answer after ${seen.ms} ms` : seen.code, good: seen.code === "00000" && seen.ms < 1000, change: (await change).code };
}
console.log("== queue\npeople say:  Since the update started, every page with orders hangs. The server's processor has nothing to do.\nfirst look:  who-blocks.sql\n");
const red = await changeTable("alter table orders add column note text;", true);
await boss.ask("alter table orders drop column note;");
console.log(`\nit is:       the report holds a small lock, the update waits for it, and all visitors queue behind the update\ntest before: ${red.good ? "GREEN" : "RED"}    a visitor: ${red.visitor}\none change:  set lock_timeout = '500ms' before the alter table, and try again later`);
const green = await changeTable("set lock_timeout = '500ms'; alter table orders add column note text;");
console.log(`test after:  ${green.good ? "GREEN" : "RED"}  a visitor: ${green.visitor}; the update gave up with ${green.change} (lock_not_available) so the wait was short`);
check("queue", !red.good, green.good && green.change === "55P03");
const second = await boss.ask("set lock_timeout = '500ms'; alter table orders add column note text;");
console.log(`             tried again when the report was done: ${second.code === "00000" ? "it went through" : second.code}`); check("second try", true, second.code === "00000");
await boss.ask("reset lock_timeout;");

// ---- 2. the double booking
const ann = person("web-1"), ben = person("web-2");
async function book(who, seat, pause) { // what the program does: look, think, write
  const free = (await who.ask(`select count(*) from bookings where seat = ${seat};`)).rows[0] === "0";
  if (!free) return "taken";
  await sleep(pause); const r = await who.ask(`insert into bookings (seat, who) values (${seat}, 'x');`);
  return r.code === "00000" ? "booked" : r.code === "23505" ? "taken" : r.code;
}
async function rush(rounds, together) {
  await boss.ask("truncate bookings;"); let taken = 0;
  for (let seat = 1; seat <= rounds; seat++) {
    const said = together ? await Promise.all([book(ann, seat, Math.random() * 4), book(ben, seat, Math.random() * 4)]) : [await book(ann, seat, 0), await book(ben, seat, 0)];
    taken += said.filter((s) => s === "taken").length;
  }
  return { twice: Number((await boss.ask("select count(*) from (select 1 from bookings group by seat having count(*) > 1) x;")).rows[0]), taken };
}
await boss.ask("create table bookings (id int generated always as identity primary key, seat int not null, who text not null);");
const alone = await rush(40, false), both = await rush(40, true);
console.log(`\n== double\npeople say:  Now and then two people have the same seat. We cannot make it happen.\nfirst look:  40 seats, two people one after the other: ${alone.twice} given twice. The same at the same moment: ${both.twice} given twice`);
console.log("it is:       both look, both see a free seat, both write. Only at busy times\ntest before: " + (both.twice ? "RED" : "GREEN") + `    ${both.twice} of 40 seats given twice\none change:  the database keeps the rule: alter table bookings add unique (seat); the program says "taken" at error 23505`);
await boss.ask("truncate bookings; alter table bookings add unique (seat);");
const after = await rush(40, true);
console.log(`test after:  ${after.twice ? "RED" : "GREEN"}  ${after.twice} given twice, ${after.taken} people were told "taken"`);
check("double", alone.twice === 0 && both.twice > 0, after.twice === 0 && after.taken === 40);
console.log(wrong ? "\nWRONG" : "\nOK: 2 of 2 database faults shown, found and mended");
process.exit(wrong ? 1 : 0);
