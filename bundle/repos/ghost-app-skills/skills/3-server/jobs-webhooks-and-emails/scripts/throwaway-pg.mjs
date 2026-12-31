// Starts a PostgreSQL of its own in a folder, for tests, and stops it again. Needs the PostgreSQL programs (15 or newer) and Node 22.
//   node scripts/throwaway-pg.mjs demo OUT      starts one, asks for its version, stops it
//   PG_BIN=/path/to/postgresql/bin node ...     if the programs are not found
// In a test: const pg = await startPg("out/pg"); await pg.exec(sqlText); const rows = await pg.query("select $1::int as n", [1]); await pg.stop();
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import { execFile, execFileSync } from "node:child_process";
import { promisify } from "node:util";
import { randomBytes } from "node:crypto";
const run = promisify(execFile);

function findBin() {
  const from = [process.env.PG_BIN]; try { from.push(execFileSync("pg_config", ["--bindir"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim()); } catch { /* not there */ }
  for (const root of ["/usr/lib/postgresql", "/opt/homebrew/opt", "/usr/local/opt"]) if (fs.existsSync(root)) for (const d of fs.readdirSync(root).filter((x) => /^(\d+|postgresql(@\d+)?)$/.test(x)).sort().reverse()) from.push(path.join(root, d, "bin"));
  const got = from.find((d) => d && ["initdb", "pg_ctl", "psql"].every((p) => fs.existsSync(path.join(d, p))));
  if (!got) throw new Error("PostgreSQL programs (initdb, pg_ctl, psql) not found: install PostgreSQL or set PG_BIN");
  return got;
}
const freePort = () => new Promise((ok, no) => { const s = net.createServer().once("error", no).listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => ok(port)); }); });

export async function startPg(folder) {
  const bin = findBin(), data = path.resolve(folder), port = await freePort();
  if (fs.existsSync(data)) { // only ever remove what this script made
    if (!fs.existsSync(path.join(data, "throwaway"))) throw new Error(`${data} is there already and is not mine`);
    await run(path.join(bin, "pg_ctl"), ["-D", data, "-m", "immediate", "stop"]).catch(() => {}); fs.rmSync(data, { recursive: true });
  }
  fs.mkdirSync(path.dirname(data), { recursive: true });
  // PostgreSQL does not run as root. In a container, where we often are root, Linux can give it another number.
  const wrap = process.getuid?.() === 0 ? ["unshare", "-U", "--map-user=1000", "--map-group=1000"] : [];
  const tool = (name, ...args) => { const [cmd, ...all] = [...wrap, path.join(bin, name), ...args]; return run(cmd, all, { timeout: 30_000 }); };
  const password = randomBytes(12).toString("hex"), first = `${data}.first-password`; // so that no other person on this computer gets in
  fs.writeFileSync(first, password, { mode: 0o600 });
  await tool("initdb", "-D", data, "-U", "app", "-A", "scram-sha-256", `--pwfile=${first}`, "-N", "-E", "UTF8", "--locale=C").finally(() => fs.rmSync(first)); fs.writeFileSync(path.join(data, "throwaway"), "");
  await tool("pg_ctl", "-D", data, "-w", "-l", path.join(data, "log.txt"), "-o", `-p ${port} -c listen_addresses=127.0.0.1 -c unix_socket_directories='' -c fsync=off`, "start");
  const url = `postgres://app:${password}@127.0.0.1:${port}/postgres`, env = { ...process.env, PGHOST: "127.0.0.1", PGPORT: String(port), PGUSER: "app", PGPASSWORD: password, PGDATABASE: "postgres" };
  const psql = (text, set = []) => new Promise((ok, no) => {
    const p = execFile(path.join(bin, "psql"), ["-XqAt", "-v", "ON_ERROR_STOP=1", ...set], { env, maxBuffer: 1e8 }, (e, out, err) => (e ? no(new Error(err || e.message)) : ok(out.trim())));
    p.stdin.on("error", () => {}); p.stdin.end(text);
  });
  return {
    url, port, exec: (text) => psql(text),
    /** One select with $1, $2 ... as the package pg has it; gives the rows. Only for tests: it starts a psql each time. */
    async query(text, params = []) {
      const set = params.flatMap((v, i) => ["-v", `p${i + 1}=${Array.isArray(v) ? `{${v.map((x) => JSON.stringify(String(x))).join()}}` : v !== null && typeof v === "object" ? JSON.stringify(v) : v}`]);
      const body = text.replace(/\$(\d+)/g, (_, n) => (params[n - 1] == null ? "null" : `:'p${n}'`));
      return JSON.parse(await psql(`with q as (${body}) select coalesce(json_agg(q), '[]') from q;`, set));
    },
    async stop() { await tool("pg_ctl", "-D", data, "-m", "fast", "-w", "stop"); },
  };
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  if (process.argv[2] !== "demo" || !process.argv[3]) { console.error("node throwaway-pg.mjs demo OUT"); process.exit(2); }
  const pg = await startPg(path.join(process.argv[3], "pg"));
  try {
    const [row] = await pg.query("select $1::text as said, current_setting('server_version_num')::int as version", ["it's; here"]);
    console.log(row); const ok = row.said === "it's; here" && row.version >= 150000; console.log(ok ? "OK: PostgreSQL started, answered, and is stopped again" : "WRONG: needs PostgreSQL 15 or newer"); process.exitCode = ok ? 0 : 1;
  } finally { await pg.stop(); }
}
