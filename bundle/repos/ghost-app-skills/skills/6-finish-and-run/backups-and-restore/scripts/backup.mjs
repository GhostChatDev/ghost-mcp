// Saves a PostgreSQL database, locked with a public key, and proves that the copy can be brought back.
//   node scripts/backup.mjs demo OUT_FOLDER       a small app that is in use while it is saved, brought back on a new server, compared; then three broken copies
//   node scripts/backup.mjs save FOLDER           from DATABASE_URL (or PGHOST, PGUSER, ...). BACKUP_TO=age1... is the public key; --plain saves without a lock
//   node scripts/backup.mjs check FOLDER/shed-....json    brings the copy back into a new empty database at RESTORE_URL (another server!), compares, removes it
//                                                 BACKUP_KEY=/path/key.txt is the private key. It must not lie on the server that makes the copies.
//   node scripts/backup.mjs fresh FOLDER 26       ends with 1 when the newest copy is older than 26 hours: for the alarm
// Needs: pg_dump, pg_restore, psql (not older than the server) and age. Nothing old is ever deleted here.
import { spawn, spawnSync } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { closeSync, existsSync, mkdirSync, openSync, readdirSync, readFileSync, readSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { startPostgres } from "./pg-here.mjs";

// The address goes in as settings, never as a word of the command: other programs could read it there.
function place(url) {
  if (!url) return { ...process.env };
  let u; try { u = new URL(url); } catch { throw new Error("the address of the database must look like postgres://user:password@host:5432/name"); } // secret-ok: an example
  const d = decodeURIComponent, here = ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname), ssl = u.searchParams.get("sslmode") ?? (here ? null : "require"); // over a network never in the open; ?sslmode=verify-full is better still
  return { ...process.env, PGHOST: u.hostname, PGPORT: u.port || "5432", PGUSER: d(u.username), PGDATABASE: d(u.pathname.slice(1)) || d(u.username), ...(u.password && { PGPASSWORD: d(u.password) }), ...(ssl && { PGSSLMODE: ssl }) };
}
function run(program, args, env = process.env) {
  const r = spawnSync(program, args, { env, encoding: "utf8", maxBuffer: 1e8 });
  if (r.status !== 0) throw new Error(`${program}: ${(r.stderr || String(r.error)).trim().split("\n").slice(0, 4).join("\n  ")}`);
  return r.stdout.trim();
}
function sha(file) {                                                                    // in pieces: a copy may be larger than the memory
  const sum = createHash("sha256"), piece = Buffer.alloc(1 << 20), f = openSync(file, "r");
  try { for (let n; (n = readSync(f, piece)); ) sum.update(piece.subarray(0, n)); } finally { closeSync(f); }
  return sum.digest("hex");
}

/** One open connection to psql: ask(sql) gives the lines of the answer. It keeps the same view of the data until end(). */
function session(env) {
  const p = spawn("psql", ["-X", "-A", "-t", "-q", "-F", "\t", "-v", "ON_ERROR_STOP=1"], { env }), mark = "--" + randomBytes(8).toString("hex");
  let text = "", wrong = "", now = null;
  p.stderr.on("data", (d) => (wrong += d)); p.stdin.on("error", () => {});
  p.stdout.on("data", (d) => { text += d; const at = text.indexOf(mark); if (at >= 0 && now) { const lines = text.slice(0, at).split("\n").filter(Boolean); text = text.slice(at + mark.length + 1); now.yes(lines); now = null; } });
  p.on("error", (e) => now?.no(e)).on("close", () => now?.no(new Error("psql: " + wrong.trim())));
  const ask = (sql) => new Promise((yes, no) => { now = { yes, no }; p.stdin.write(`${sql};\n\\echo ${mark}\n`); });
  return { ask, end: () => p.stdin.end() };
}

const OURS = "n.nspname not in ('pg_catalog', 'information_schema') and n.nspname !~ '^pg_(toast|temp)'";
/** What is in the database: rows and a sum over all contents for each table, the counters, and how many of each other thing. */
async function picture(ask) {
  await ask("set timezone = 'UTC'; set datestyle = 'ISO'; set intervalstyle = 'postgres'; set extra_float_digits = 1; set bytea_output = 'hex'");
  const tables = {}, counters = {};
  for (const name of await ask(`select format('%I.%I', n.nspname, c.relname) from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind = 'r' and ${OURS} order by 1`)) {
    const [line] = await ask(`select count(*), coalesce(sum(('x' || left(md5(t::text), 15))::bit(60)::bigint), 0) from only ${name} t`), [rows, sum] = line.split("\t");
    tables[name] = { rows: Number(rows), sum };
  }
  for (const l of await ask("select format('%I.%I', schemaname, sequencename), coalesce(last_value, 0) from pg_sequences order by 1")) { const [k, v] = l.split("\t"); counters[k] = Number(v); }
  const [things] = await ask(`select json_build_object(
    'indexes', (select count(*) from pg_index i join pg_class c on c.oid = i.indexrelid join pg_namespace n on n.oid = c.relnamespace where ${OURS}),
    'rules for columns', (select count(*) from pg_constraint c join pg_namespace n on n.oid = c.connamespace where ${OURS}),
    'views', (select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind in ('v', 'm') and ${OURS}),
    'functions', (select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace where ${OURS}),
    'triggers', (select count(*) from pg_trigger where not tgisinternal), 'row rules', (select count(*) from pg_policy),
    'tables with row rules on', (select count(*) from pg_class c where relrowsecurity), 'add-ons', (select count(*) from pg_extension))`);
  return { tables, counters, things: JSON.parse(things) };
}

export function differences(was, is) {
  const out = [];
  for (const [t, a] of Object.entries(was.tables)) {
    const b = is.tables[t];
    if (!b) out.push(`table ${t} is missing`);
    else if (a.rows !== b.rows) out.push(`table ${t}: ${b.rows} rows, not ${a.rows}`);
    else if (a.sum !== b.sum) out.push(`table ${t}: same number of rows, other contents`);
  }
  for (const [c, v] of Object.entries(was.counters)) if (!(is.counters[c] >= v)) out.push(`counter ${c} stands at ${is.counters[c]}, behind ${v}: new rows would fail`);
  for (const [k, v] of Object.entries(was.things)) if (is.things[k] !== v) out.push(`${k}: ${is.things[k]}, not ${v}`);
  return out;
}

export async function save(folder, { url = process.env.DATABASE_URL, key = process.env.BACKUP_TO, plain = false, more = [] } = {}) {
  if (!key && !plain) throw new Error("BACKUP_TO is missing: the public key (age-keygen -o key.txt shows it). Without a lock only with --plain.");
  const env = place(url), began = Date.now();
  if (!env.PGDATABASE) throw new Error("Which database? Set DATABASE_URL, or PGHOST, PGUSER and PGDATABASE.");
  const name = `${env.PGDATABASE.replace(/[^\w-]/g, "_")}-${new Date().toISOString().replace(/[:.]/g, "")}`;
  mkdirSync(folder, { recursive: true, mode: 0o700 });
  const dump = join(folder, name + ".dump"), s = session(env);
  try {
    await s.ask("begin isolation level repeatable read, read only");                 // counting and saving see the same moment, while people go on working
    const [moment] = await s.ask("select pg_export_snapshot()"), content = await picture(s.ask), [server] = await s.ask("show server_version");
    run("pg_dump", ["--format=custom", "--snapshot=" + moment, "--file=" + dump, ...more], env);
    run("pg_dumpall", ["--globals-only", "--no-role-passwords", "--file=" + join(folder, name + ".roles.sql")], env);
    let file = name + ".dump";
    if (key) { run("age", ["-r", key, "-o", dump + ".age", dump]); rmSync(dump); file += ".age"; }
    const about = join(folder, name + ".json");
    writeFileSync(about, JSON.stringify({ time: new Date(began).toISOString(), file, roles: name + ".roles.sql", server, bytes: statSync(join(folder, file)).size, sha256: sha(join(folder, file)), seconds: (Date.now() - began) / 1000, ...content }, null, 2));
    return about;
  } catch (e) { rmSync(dump, { force: true }); throw e; } finally { s.end(); }
}

/** Gives { wrong: [...], seconds, rows }. It makes a database of its own and removes only that one. */
export async function check(aboutFile, { url = process.env.RESTORE_URL, key = process.env.BACKUP_KEY } = {}) {
  if (!url) throw new Error("RESTORE_URL is missing: a server for trying, not the live one");
  const live = process.env.DATABASE_URL && place(process.env.DATABASE_URL), other = place(url);
  if (live && live.PGHOST === other.PGHOST && live.PGPORT === other.PGPORT) throw new Error("RESTORE_URL is the same server as DATABASE_URL: take another one");
  const about = JSON.parse(readFileSync(aboutFile, "utf8"));
  if (![about.file, about.roles].every((f) => typeof f === "string" && f === basename(f))) throw new Error("this .json was not made by save");
  if (about.file.endsWith(".age") && !key) throw new Error("BACKUP_KEY is missing: the file with the private key");
  const folder = dirname(aboutFile), db = "restore_try_" + randomBytes(4).toString("hex"), began = Date.now();
  const env = place(url), trying = { ...env, PGDATABASE: db }, file = join(folder, about.file), open = file.endsWith(".age") ? join(folder, db + ".dump") : file;
  if (sha(file) !== about.sha256) return { wrong: ["the file is not the one that was written: damaged or changed"], seconds: 0 };
  let made = false;
  try {
    if (open !== file) run("age", ["-d", "-i", key ?? "", "-o", open, file]);
    // The file with the roles is not locked, and psql could start programs from it. So only the plain lines that make roles get through, never a superuser.
    const roles = readFileSync(join(folder, about.roles), "utf8").split("\n").filter((l) => /^(CREATE ROLE|ALTER ROLE|GRANT) [^\\]*;$/.test(l) && !/;.*;/.test(l)).map((l) => l.replace(/\bSUPERUSER\b/, "NOSUPERUSER"));
    spawnSync("psql", ["-X", "-q", "-f", "-"], { env, input: roles.join("\n") });     // "role is here already" does not matter
    run("createdb", ["--template=template0", db], env); made = true;
    run("pg_restore", ["--dbname=" + db, "--no-owner", "--exit-on-error", "--jobs=2", open], env);
    const s = session(trying);
    try {
      const is = await picture(s.ask);
      await s.ask("analyze");
      return { wrong: differences(about, is), seconds: (Date.now() - began) / 1000, rows: Object.values(is.tables).reduce((n, t) => n + t.rows, 0) };
    } finally { s.end(); }
  } catch (e) { return { wrong: [e.message], seconds: (Date.now() - began) / 1000 }; } finally {
    if (open !== file) rmSync(open, { force: true });
    if (made) run("dropdb", ["--force", db], env);
  }
}

function fresh(folder, hours) {
  const last = readdirSync(folder).filter((f) => f.endsWith(".json")).map((f) => JSON.parse(readFileSync(join(folder, f), "utf8")))
    .filter((a) => statSync(join(folder, a.file), { throwIfNoEntry: false })?.size === a.bytes).map((a) => Date.parse(a.time)).sort((a, b) => b - a)[0];
  const old = last ? (Date.now() - last) / 3_600_000 : Infinity;
  console.log(last ? `The newest copy is ${old.toFixed(1)} hours old.` : "There is no copy at all.");
  return old <= hours;
}

const SHED = `create role shed_app; create schema shed; create table shed.people (id int generated always as identity primary key, name text not null, born date, extra jsonb);
create table shed.loans (id bigserial primary key, person_id int not null references shed.people, cents int not null check (cents >= 0), rate float8, made timestamptz not null default now(), note text);
create index on shed.loans (person_id, made); create view shed.debts as select person_id, sum(cents) from shed.loans group by 1;
alter table shed.loans enable row level security; create policy own on shed.loans to shed_app using (person_id = current_setting('shed.me', true)::int);
insert into shed.people (name, born, extra) select 'Person Ä ' || i, date '1980-01-01' + i, jsonb_build_object('n', i) from generate_series(1, 2000) i;
insert into shed.loans (person_id, cents, rate, note) select 1 + i % 2000, i % 900, i / 7.0, repeat('hammer ', i % 9) from generate_series(1, 100000) i;`;

async function demo(out) {
  const bad = [], ok = (right, what) => { console.log(`  ${right ? "ok   " : "WRONG"} ${what}`); if (!right) bad.push(what); };
  const copies = join(resolve(out), "copies"), keys = join(resolve(out), "keys"), locked = spawnSync("age", ["--version"]).status === 0;
  for (const f of [copies, keys]) { rmSync(f, { recursive: true, force: true }); mkdirSync(f, { recursive: true, mode: 0o700 }); }
  const makeKey = (n) => { run("age-keygen", ["-o", join(keys, n)]); return run("age-keygen", ["-y", join(keys, n)]); };
  const key = locked ? makeKey("key.txt") : undefined, keyFile = join(keys, "key.txt");
  if (!locked) console.log("  NOT TRIED: age is not installed, so this copy is not locked");
  const live = await startPostgres(join(out, "live")), second = await startPostgres(join(out, "second"));
  process.env.PATH = live.env.PATH;
  try {
    live.sql("create database shed"); live.sql(SHED, "shed");
    const busy = spawn("psql", ["-X", "-q", "-d", "shed"], { env: live.env, stdio: ["pipe", "ignore", "ignore"] });      // people go on working meanwhile
    busy.stdin.on("error", () => {}); busy.stdin.end("insert into shed.loans (person_id, cents) values (1, 1); select pg_sleep(0.002);\n".repeat(20000));
    await new Promise((r) => setTimeout(r, 300));
    const from = { url: live.url("shed"), key, plain: !locked }, about = await save(copies, from), said = JSON.parse(readFileSync(about, "utf8"));
    const without = await save(copies, { ...from, more: ["--exclude-table-data=shed.people", "--exclude-table-data=shed.loans"] });
    const after = Number(live.sql("select count(*) from shed.loans", "shed")); busy.kill();
    ok(after > said.tables["shed.loans"].rows, `saved ${said.tables["shed.loans"].rows} loans in ${said.seconds.toFixed(1)} s, ${(said.bytes / 1e6).toFixed(1)} MB, while people went on (now ${after})`);
    await live.stop();                                                                 // the live server is gone
    const to = { url: second.url("postgres"), key: keyFile }, r = await check(about, to);
    ok(!r.wrong.length, `brought back on a new server in ${r.seconds.toFixed(1)} s and compared: ${r.rows} rows, the same ${r.wrong}`);
    const w = await check(without, to);
    ok(w.wrong.some((x) => x.includes("shed.people: 0 rows, not 2000")), `a copy without its rows is found out: ${w.wrong[0]}`);
    if (locked) {
      ok(!readFileSync(join(copies, said.file)).includes("PGDMP"), "the file is locked");
      makeKey("other.txt"); const o = await check(about, { ...to, key: join(keys, "other.txt") });
      ok(o.wrong.length === 1 && /age/.test(o.wrong[0]), `the wrong key does not open it: ${o.wrong[0].split("\n")[0]}`);
    }
    const rolesFile = join(copies, said.roles), roles = readFileSync(rolesFile, "utf8"), trap = join(resolve(out), "trap");
    writeFileSync(rolesFile, roles + `\n\\! touch ${trap}\nCREATE ROLE evil SUPERUSER;\n`); await check(about, to); writeFileSync(rolesFile, roles);
    ok(!existsSync(trap) && second.sql("select rolsuper from pg_roles where rolname = 'evil'") === "f", "a file with roles that somebody changed starts no program and makes no superuser");
    const f = join(copies, said.file), whole = readFileSync(f); writeFileSync(f, whole.subarray(0, whole.length * 0.9 | 0));
    ok((await check(about, to)).wrong[0].includes("damaged"), "a file that was cut off is found out"); writeFileSync(f, whole);
    ok(second.sql("select count(*) from pg_database where datname like 'restore_try%'") === "0" && !readdirSync(copies).some((x) => x.startsWith("restore_try")), "nothing is left behind by trying");
    ok(fresh(copies, 26) && !fresh(keys, 26), "an old or missing copy rings the alarm");
  } finally { await live.stop().catch(() => {}); await second.stop(); }
  console.log(bad.length ? "WRONG" : "OK");
  return !bad.length;
}

const [what, a, b] = process.argv.slice(2);
process.umask(0o077);                                                                  // files that only you can read
try {
  if (what === "demo" && a) process.exitCode = await demo(a) ? 0 : 1;
  else if (what === "save" && a) { const about = await save(a, { plain: b === "--plain" }); console.log(`saved: ${about} sha256 ${JSON.parse(readFileSync(about, "utf8")).sha256}`); }
  else if (what === "check" && a) { const r = await check(a); console.log(r.wrong.length ? "THIS COPY IS NO GOOD:\n  " + r.wrong.join("\n  ") : `The same as when it was saved: ${r.rows} rows, back in ${r.seconds.toFixed(1)} s.`); process.exitCode = r.wrong.length ? 1 : 0; }
  else if (what === "fresh" && a) process.exitCode = fresh(a, Number(b) || 26) ? 0 : 1;
  else { console.log("say: demo OUT_FOLDER | save FOLDER [--plain] | check FOLDER/NAME.json | fresh FOLDER HOURS"); process.exitCode = 2; }
} catch (e) { console.error(e.message); process.exitCode = 1; }
