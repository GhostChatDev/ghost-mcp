// Runs numbered SQL files once each, in order, and remembers which ones ran. Needs only psql, no packages.
//   node scripts/migrate.mjs new add_phone_to_people [FOLDER]   makes the next empty file
//   DATABASE_URL=... node scripts/migrate.mjs status [FOLDER]   what ran, what waits, changes nothing
//   DATABASE_URL=... node scripts/migrate.mjs up [FOLDER]       runs what waits (FOLDER is "migrations" if you say nothing)
//   DATABASE_URL=... node scripts/migrate.mjs mark 0001_start.sql [FOLDER]   notes a file as done WITHOUT running it, for a
//                                                               database that has these tables already
//   node scripts/migrate.mjs demo OUT_FOLDER                    tries all of it on a throwaway PostgreSQL
// A file runs whole or not at all: it stands in one transaction together with its note in the table schema_migrations.
// A file whose first line is "-- no transaction" runs without one: for "create index concurrently" and filling in batches.
// Use the direct address of the database, not the one of a pooler: a pooler in transaction mode loses the lock below.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const LOCK_TIMEOUT = process.env.MIGRATE_LOCK_TIMEOUT || "3s"; // waiting longer would make every visitor wait behind us
const TRIES = 8;
const NAME = /^\d{4}_[a-z0-9_]+\.sql$/;
const TABLE = "create table if not exists public.schema_migrations (name text primary key, checksum text not null, ran_at timestamptz not null default now());";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// The address goes into the environment and not into the command line, where every program on the machine could read it
function settings() {
  if (!process.env.DATABASE_URL) {
    if (process.env.PGDATABASE && process.env.PGHOST) return {};
    throw new Error("DATABASE_URL is not set");
  }
  const u = new URL(process.env.DATABASE_URL), part = decodeURIComponent, ask = u.searchParams;
  if (u.port === "6543" || /pooler/.test(u.hostname)) console.error("Careful: this looks like the address of a pooler. Migrations want the direct (or session) one.");
  const env = { PGHOST: part(u.hostname), PGPORT: u.port || "5432", PGUSER: part(u.username), PGPASSWORD: part(u.password), PGDATABASE: part(u.pathname.slice(1)) };
  for (const [from, to] of [["sslmode", "PGSSLMODE"], ["sslrootcert", "PGSSLROOTCERT"], ["channel_binding", "PGCHANNELBINDING"]]) if (ask.has(from)) env[to] = ask.get(from);
  return env;
}

function psql(script, folder, env) {
  const r = spawnSync("psql", ["-XqAt", "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-f", "-"],
    { cwd: folder, input: script, encoding: "utf8", env: { ...process.env, PGCONNECT_TIMEOUT: "10", PGAPPNAME: "migrate", ...env }, maxBuffer: 1e8 });
  if (r.error) throw new Error(`psql does not start: ${r.error.message}`);
  return r;
}

function readFiles(folder) {
  if (!existsSync(folder)) throw new Error(`there is no folder ${folder}`);
  const all = readdirSync(folder).filter((f) => f.endsWith(".sql")).sort();
  const numbers = new Map();
  return all.map((name) => {
    if (!NAME.test(name)) throw new Error(`${name}: names look like 0007_add_phone.sql`);
    const number = name.slice(0, 4);
    if (numbers.has(number)) throw new Error(`${name} and ${numbers.get(number)} have the same number: give the newer one the next free number`);
    numbers.set(number, name);
    const text = readFileSync(join(folder, name), "utf8").replace(/\r\n/g, "\n");
    const alone = /^-- no transaction\b/.test(text);
    if (!alone && /^\s*(begin|commit|rollback|start transaction)\s*;/im.test(text)) throw new Error(`${name}: leave out begin and commit, this program puts them around the file`);
    if (!alone && /\bindex\s+concurrently\b/i.test(text)) throw new Error(`${name}: "concurrently" needs "-- no transaction" as the first line`);
    return { name, alone, sum: createHash("sha256").update(text).digest("hex").slice(0, 16) };
  });
}

function ranAlready(folder, env) {
  const r = psql("select to_regclass('public.schema_migrations') is not null as there \\gset\n\\if :there\nselect name, checksum, to_char(ran_at at time zone 'UTC', 'YYYY-MM-DD HH24:MI') from public.schema_migrations order by name;\n\\endif\n", folder, env);
  if (r.status !== 0) throw new Error(r.stderr.trim());
  return r.stdout.split("\n").filter(Boolean).map((l) => l.split("|"));
}

// One psql, one connection: take the lock, then ask again for each file whether it ran. So two servers that start together cannot both run it.
function script(files) {
  const start = `set client_min_messages = warning;
select pg_try_advisory_lock(hashtext('schema_migrations')) as mine \\gset
\\if :mine
\\else
\\echo @busy
\\q
\\endif
${TABLE}\n`;
  return start + files.map((f) => {
    const note = `insert into public.schema_migrations (name, checksum) values ('${f.name}', '${f.sum}');`;
    const run = f.alone ? `set lock_timeout = 0;\n\\i ${f.name}\n${note}` : `begin;\nset local lock_timeout = '${LOCK_TIMEOUT}';\n\\i ${f.name}\n${note}\ncommit;`;
    return `select coalesce((select checksum from public.schema_migrations where name = '${f.name}'), '') as was \\gset
select :'was' = '' as todo, :'was' not in ('', '${f.sum}') as changed \\gset
\\if :changed
\\echo @changed ${f.name}
\\q
\\endif
\\if :todo
\\echo @start ${f.name}
${run}
reset all;
set client_min_messages = warning;
\\echo @done ${f.name}
\\endif\n`;
  }).join("") + "select '@broken ' || indexrelid::regclass from pg_index where not indisvalid;\n\\echo @end\n";
}

async function up(folder) {
  const env = settings(), files = readFiles(folder), done = new Set();
  console.log(`Database ${env.PGDATABASE || process.env.PGDATABASE} on ${env.PGHOST || process.env.PGHOST}`);
  let busy = 0;
  for (let tried = 1; ;) {
    const r = psql(script(files), folder, env), said = r.stdout.split("\n").filter((l) => l.startsWith("@"));
    for (const l of said) if (l.startsWith("@done")) { done.add(l.slice(6)); console.log(`ran   ${l.slice(6)}`); }
    const changed = said.find((l) => l.startsWith("@changed"));
    if (changed) throw new Error(`${changed.slice(9)} ran already and was changed afterwards. Put it back as it was and write a new file.`);
    if (said.includes("@busy")) { if (++busy > 60) throw new Error("another migration holds the lock for over a minute"); await wait(1000); continue; }
    if (r.status === 0 && said.includes("@end")) {
      for (const l of said) if (l.startsWith("@broken")) console.log(`Careful: the index ${l.slice(8)} is broken (invalid). Drop it concurrently and make it again.`);
      return console.log(done.size ? `OK: ${done.size} new` : "OK: nothing to do");
    }
    const at = said.findLast((l) => l.startsWith("@start"))?.slice(7);
    if (/55P03/.test(r.stderr) && tried < TRIES) { console.log(`wait  ${at}: someone holds the table, try ${++tried} of ${TRIES}`); await wait(tried * 500); continue; }
    const alone = files.find((f) => f.name === at)?.alone;
    throw new Error(`${at || "start"} did not work, ${alone ? "it ran WITHOUT a transaction: look what is left of it" : "nothing of this file is in the database"}.\n${r.stderr.trim()}`);
  }
}

function status(folder) {
  const files = readFiles(folder), ran = new Map(ranAlready(folder, settings()).map(([n, sum, at]) => [n, { sum, at }]));
  const last = [...ran.keys()].at(-1) || "";
  for (const f of files) {
    const r = ran.get(f.name);
    console.log(r ? `${r.sum === f.sum ? "ran    " : "CHANGED"} ${f.name}  ${r.at} UTC` : `waits   ${f.name}${f.name < last ? "  (older than the last one that ran: fine only if they don't touch the same table)" : ""}`);
    ran.delete(f.name);
  }
  for (const n of ran.keys()) console.log(`MISSING ${n} ran, but the file is not here: is this the newest code?`);
}

function mark(name, folder) {
  const file = readFiles(folder).find((f) => f.name === name);
  if (!file) throw new Error(`${name} is not in ${folder}`);
  const r = psql(`${TABLE}\ninsert into public.schema_migrations (name, checksum) values ('${file.name}', '${file.sum}');\n`, folder, settings());
  if (r.status !== 0) throw new Error(r.stderr.trim());
  console.log(`noted as done, not run: ${name}`);
}

function make(name, folder) {
  if (!/^[a-z0-9_]+$/.test(name || "")) throw new Error("a name of small letters, digits and _, like add_phone_to_people");
  mkdirSync(folder, { recursive: true });
  const last = readdirSync(folder).filter((f) => NAME.test(f)).sort().at(-1);
  const file = join(folder, `${String(Number(last?.slice(0, 4) || 0) + 1).padStart(4, "0")}_${name}.sql`);
  writeFileSync(file, "-- What changes and why:\n-- Does the code that runs now still work after it? (it must)\n\n", { flag: "wx" });
  console.log(file);
}

async function demo(out) {
  const { startPostgres } = await import("./temp-postgres.mjs");
  const folder = join(resolve(out), "migrations"), me = fileURLToPath(import.meta.url), lines = [];
  if (existsSync(folder)) throw new Error(`${folder} is there already, give an empty folder`);
  mkdirSync(folder, { recursive: true });
  const put = (name, text) => writeFileSync(join(folder, name), text);
  const pg = await startPostgres(out);
  let bad = 0;
  const say = (ok, text) => { if (!ok) bad++; lines.push(text); console.log(`${ok ? "ok" : "WRONG"}: ${text}`); };
  try {
    const { spawn } = await import("node:child_process");
    const env = { ...pg.env, DATABASE_URL: `postgres://postgres:${pg.env.PGPASSWORD}@127.0.0.1:${pg.port}/postgres`, MIGRATE_LOCK_TIMEOUT: "300ms" };
    const run = (...args) => new Promise((yes) => { const c = spawn(process.execPath, [me, ...args, folder], { env }); let text = ""; c.stdout.on("data", (d) => { text += d; }); c.stderr.on("data", (d) => { text += d; }); c.on("close", (code) => yes({ code, text })); });
    const db = pg.session(), one = async (sql) => (await db.ask(sql)).rows[0]?.join(" ");
    put("0001_people.sql", "create table people (id bigint generated always as identity primary key, email text not null);\ninsert into people (email) select 'p' || n || '@example.com' from generate_series(1, 20000) n;\n");
    put("0002_phone.sql", "alter table people add column phone text;\n");
    put("0003_email_index.sql", "-- no transaction\ndrop index concurrently if exists people_email;\ncreate index concurrently people_email on people (email);\n");
    const [a, b] = await Promise.all([run("up"), run("up")]);
    const ran = (a.text + b.text).match(/^ran /gm)?.length;
    say(a.code === 0 && b.code === 0 && ran === 3 && await one("select count(*) from people;") === "20000", `two servers start at once: 3 files, each ran once (${ran})`);
    say(/nothing to do/.test((await run("up")).text), "a second time there is nothing to do");
    put("0004_broken.sql", "alter table people add column nick text;\nalter table peple add column oops text;\n");
    const broken = await run("up");
    say(broken.code === 1 && await one("select count(*) from information_schema.columns where table_name = 'people' and column_name = 'nick';") === "0", "a mistake in line 2 takes line 1 back too");
    put("0004_broken.sql", "alter table people add column nick text;\n");
    const other = pg.session();
    await other.ask("begin;"); await other.ask("select count(*) from people;");
    const patient = run("up");
    await wait(900); await other.ask("commit;");
    const p = await patient;
    say(p.code === 0 && /wait .*try 2/.test(p.text), "someone reads the table for 0.9 s: the change gives up after 0.3 s, lets the others through, tries again and gets in");
    put("0002_phone.sql", "alter table people add column phone text not null;\n");
    const changed = await run("up");
    say(changed.code === 1 && /0002_phone.sql ran already/.test(changed.text), "a file that ran and was changed afterwards is refused");
    const s = await run("status");
    say(/CHANGED 0002/.test(s.text) && /ran +0004/.test(s.text), `status says so:\n${s.text.trim()}`);
    // a database made by hand, before there were migrations: its state becomes 0001, noted there and run in a new database
    pg.run("create database made_by_hand;"); pg.run("create database fresh;");
    const old = join(resolve(out), "old"), url = (name) => ({ ...env, DATABASE_URL: env.DATABASE_URL.replace(/postgres$/, name) });
    mkdirSync(old);
    spawnSync(pg.psql, ["-Xq", "-c", "create table notes (id bigint primary key, text text); insert into notes values (1, 'keep me')"], { env: { ...pg.env, PGDATABASE: "made_by_hand" } });
    writeFileSync(join(old, "0001_start.sql"), spawnSync(pg.psql.replace(/psql(.exe)?$/, "pg_dump$1"), ["--schema-only", "--no-owner", "made_by_hand"], { env: pg.env, encoding: "utf8" }).stdout);
    writeFileSync(join(old, "0002_day.sql"), "alter table notes add column day date;\n");
    const go = (db, ...args) => spawnSync(process.execPath, [me, ...args, old], { env: url(db), encoding: "utf8" });
    const m = go("made_by_hand", "mark", "0001_start.sql"), h = go("made_by_hand", "up"), f = go("fresh", "up");
    say(m.status === 0 && /^OK: 1 new/m.test(h.stdout) && /^OK: 2 new/m.test(f.stdout), "an old database: 0001 is marked, only 0002 runs; a new database runs both");
  } finally { await pg.stop(); }
  writeFileSync(join(out, "report.txt"), `${lines.join("\n")}\n`);
  console.log(bad ? `WRONG: ${bad}` : `OK: ${lines.length} checks`);
  if (bad) process.exitCode = 1;
}

const [what, x, y] = process.argv.slice(2);
try {
  if (what === "up") await up(resolve(x || "migrations"));
  else if (what === "status") status(resolve(x || "migrations"));
  else if (what === "mark") mark(x, resolve(y || "migrations"));
  else if (what === "new") make(x, resolve(y || "migrations"));
  else if (what === "demo" && x) await demo(x);
  else { console.log("node migrate.mjs new NAME | mark FILE | status | up [FOLDER], or demo OUT_FOLDER"); process.exitCode = 2; }
} catch (e) { console.error(`Stopped: ${e.message}`); process.exitCode = 1; }
