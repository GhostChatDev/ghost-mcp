// A PostgreSQL server of its own in one folder, for trying things. It is gone when the script ends.
//   node scripts/pg-here.mjs demo OUT_FOLDER      starts one, asks it a question, stops it
//   import { startPostgres } from "./pg-here.mjs"; const pg = await startPostgres("OUT/pg"); ... await pg.stop();
// It needs the PostgreSQL programs (initdb, postgres, psql). PG_BIN=/their/folder if they are not found.
// Everybody on this computer may open it (no password): made-up data only.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, realpathSync, rmSync, openSync, readFileSync } from "node:fs";
import { createServer } from "node:net";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export function findBin() {
  const old = "/usr/lib/postgresql";
  const places = [process.env.PG_BIN, ...(process.env.PATH ?? "").split(":")];
  if (existsSync(old)) places.push(...readdirSync(old).sort((a, b) => b - a).map((v) => join(old, v, "bin")));
  places.push("/opt/homebrew/opt/postgresql@17/bin", "/opt/homebrew/opt/postgresql@16/bin", "/usr/local/pgsql/bin");
  const found = places.find((p) => p && existsSync(join(p, "initdb")) && existsSync(join(p, "postgres")));
  if (!found) throw new Error("PostgreSQL's programs were not found. Install PostgreSQL or set PG_BIN.");
  return found;
}

const freePort = () => new Promise((yes) => {
  const s = createServer().listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => yes(port)); });
});

// PostgreSQL refuses to run as root. In a container where you are root, it is started as "nobody" in a user namespace.
const asNobody = (cmd, args) => process.getuid?.() === 0
  ? ["unshare", ["--user", "--map-user=65534", "--map-group=65534", cmd, ...args]] : [cmd, args];

export async function startPostgres(folder) {
  const bin = findBin(), data = join(resolve(folder), "data"), port = await freePort();
  rmSync(data, { recursive: true, force: true });
  mkdirSync(resolve(folder), { recursive: true });
  const made = spawnSync(...asNobody(join(bin, "initdb"), ["-D", data, "-A", "trust", "-U", "app", "-E", "UTF8", "--no-locale", "--no-sync"]), { encoding: "utf8" });
  if (made.status !== 0) throw new Error("initdb: " + (made.stderr || made.error));
  const log = openSync(join(folder, "server.log"), "w");
  const server = spawn(...asNobody(join(bin, "postgres"), ["-D", data, "-p", String(port), "-c", "listen_addresses=127.0.0.1",
    "-c", "unix_socket_directories=", "-c", "fsync=off", "-c", "max_connections=40"]), { stdio: ["ignore", log, log] });
  const kill = () => server.kill("SIGINT");
  process.on("exit", kill);
  const env = { ...process.env, PATH: bin + ":" + process.env.PATH, PGHOST: "127.0.0.1", PGPORT: String(port), PGUSER: "app", PGDATABASE: "postgres" };
  const until = Date.now() + 15000;
  while (spawnSync("pg_isready", ["-q"], { env }).status !== 0) {
    if (Date.now() > until || server.exitCode !== null) throw new Error("PostgreSQL did not start: " + readFileSync(join(folder, "server.log"), "utf8").slice(-600));
    await new Promise((r) => setTimeout(r, 50));
  }
  const run = (program, args = [], more = {}) => {
    const r = spawnSync(program, args, { env, encoding: "utf8", maxBuffer: 1e9, ...more });
    if (r.status !== 0 && !more.mayFail) throw new Error(`${program} ${args.join(" ").slice(0, 80)}: ${r.stderr || r.error}`);
    return r;
  };
  return {
    bin, port, env, run,
    url: (db) => `postgres://app@127.0.0.1:${port}/${db}`,
    sql: (text, db = "postgres") => run("psql", ["-X", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-d", db, "-f", "-"], { input: text }).stdout.trim(),
    stop: () => new Promise((yes) => {
      process.off("exit", kill);
      if (server.exitCode !== null || server.signalCode) return yes();
      server.once("exit", yes); kill();
    }),
  };
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [what, out] = process.argv.slice(2);
  if (what !== "demo" || !out) { console.log("say: demo OUT_FOLDER"); process.exit(2); }
  const pg = await startPostgres(join(out, "pg"));
  const said = pg.sql("select 6 * 7");
  await pg.stop();
  console.log(said === "42" ? "OK: PostgreSQL started, answered 42 and stopped" : "WRONG: it said " + said);
  process.exit(said === "42" ? 0 : 1);
}
