// A throwaway PostgreSQL in a folder, for trying SQL without touching a real database. No packages.
//   node scripts/temp-postgres.mjs demo OUT_FOLDER      starts one, asks it something, stops it, checks itself
// Needs the PostgreSQL programs on this computer (initdb, pg_ctl, psql). Not found? Set PG_BIN=/folder/with/initdb
// In a script of yours:
//   import { startPostgres, connect } from "./temp-postgres.mjs";
//   const pg = await startPostgres("out");            // listens only on 127.0.0.1, own free port, own password
//   pg.run("schema.sql");                              // a file with many statements, stops at the first mistake
//   const a = pg.session();                            // a connection that stays open; open two to play two people
//   const r = await a.ask("select 1 as one;");         // ONE statement: { rows: [["1"]], code: "00000", error: "", ms: 0.4 }
//   await pg.stop();
import { spawn, spawnSync } from "node:child_process";
import { chownSync, existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { randomBytes } from "node:crypto";
import { join, resolve } from "node:path";

function findPrograms() {
  const places = [process.env.PG_BIN];
  const debian = "/usr/lib/postgresql";
  if (existsSync(debian)) places.push(...readdirSync(debian).sort((a, b) => b - a).map((v) => join(debian, v, "bin")));
  for (const v of [18, 17, 16, 15]) places.push(`/opt/homebrew/opt/postgresql@${v}/bin`, `/usr/local/opt/postgresql@${v}/bin`);
  places.push(...(process.env.PATH || "").split(process.platform === "win32" ? ";" : ":"));
  const found = places.find((p) => p && (existsSync(join(p, "initdb")) || existsSync(join(p, "initdb.exe"))));
  if (!found) throw new Error("PostgreSQL programs not found. Install PostgreSQL 15 or newer, or set PG_BIN to the folder with initdb.");
  return found;
}

// PostgreSQL refuses to run as root. Then its programs run as the user postgres (or nobody).
function lowerUser() {
  if (process.getuid?.() !== 0) return { before: [], options: {} };
  const users = readFileSync("/etc/passwd", "utf8").split("\n").map((l) => l.split(":"));
  const user = users.find((u) => u[0] === "postgres") || users.find((u) => u[0] === "nobody");
  const [uid, gid] = [Number(user[2]), Number(user[3])];
  // setpriv lets that user walk through a parent folder that only root may open (reading only)
  const before = ["setpriv", `--reuid=${uid}`, `--regid=${gid}`, "--clear-groups", "--inh-caps=+dac_read_search", "--ambient-caps=+dac_read_search"];
  if (spawnSync(before[0], [...before.slice(1), "true"]).status === 0) return { before, options: {}, uid, gid };
  return { before: [], options: { uid, gid }, uid, gid };
}

const freePort = () => new Promise((yes, no) => {
  const s = createServer().once("error", no).listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => yes(port)); });
});

// psql with these settings; works for any database: connect({ PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE }, "psql")
export function connect(settings, psql = "psql") {
  const env = { ...process.env, PGCONNECT_TIMEOUT: "10", ...settings };
  const open = new Set();
  return {
    env, psql,
    run(fileOrSql, variables = {}) {
      const isFile = /\.sql$/.test(fileOrSql);
      const args = ["-XqAt", "-v", "ON_ERROR_STOP=1", ...Object.entries(variables).flatMap(([k, v]) => ["-v", `${k}=${v}`])];
      const r = spawnSync(psql, [...args, "-f", isFile ? fileOrSql : "-"], { env, encoding: "utf8", input: isFile ? undefined : fileOrSql, maxBuffer: 1e8 });
      if (r.status !== 0) throw new Error(`psql stopped: ${r.stderr || r.error}`);
      return r.stdout;
    },
    session() {
      const child = spawn(psql, ["-XqAt", "-F", "\x1f"], { env, stdio: ["pipe", "pipe", "pipe"] });
      let text = "", errors = "", waiting = null, before = Promise.resolve();
      open.add(child);
      child.stderr.on("data", (d) => { errors = (errors + d).slice(-2000); });
      child.stdout.setEncoding("utf8").on("data", (d) => {
        text += d;
        const at = waiting ? text.indexOf(waiting.mark) : -1, end = at < 0 ? -1 : text.indexOf(`${waiting.mark}end`, at);
        if (end < 0) return;
        const [code, ...message] = text.slice(at + waiting.mark.length, end).trim().split(" ");
        const body = text.slice(0, at).replace(/\n$/, ""), w = waiting;
        text = ""; waiting = null;
        w.yes({ rows: body ? body.split("\n").map((l) => l.split("\x1f")) : [], code, error: code === "00000" ? "" : message.join(" "), ms: performance.now() - w.from });
      });
      child.on("close", () => { open.delete(child); waiting?.no(new Error(`the connection closed: ${errors}`)); });
      return {
        ask(sql) {
          const go = () => new Promise((yes, no) => {
            if (child.exitCode !== null) return no(new Error(`the connection is closed: ${errors}`));
            waiting = { mark: `@${randomBytes(9).toString("hex")}@`, yes, no, from: performance.now() };
            child.stdin.write(`${sql}\n\\echo ${waiting.mark} :SQLSTATE :LAST_ERROR_MESSAGE\n\\echo ${waiting.mark}end\n`);
          });
          return (before = before.then(go, go));
        },
        close: () => new Promise((yes) => { if (child.exitCode !== null) return yes(); child.on("close", yes); child.stdin.end("\\q\n"); }),
      };
    },
    closeAll() { for (const c of open) c.kill(); },
  };
}

export async function startPostgres(folder, settings = []) {
  const bin = findPrograms(), low = lowerUser(), home = join(resolve(folder), "temp-postgres"), data = join(home, "data");
  if (existsSync(home)) throw new Error(`${home} is there already. Is another one running? Look, then remove it.`);
  mkdirSync(home, { recursive: true, mode: 0o700 });
  const password = randomBytes(12).toString("hex"), passwordFile = join(home, "first-password");
  writeFileSync(passwordFile, password, { mode: 0o600 });
  if (low.uid !== undefined) { chownSync(home, low.uid, low.gid); chownSync(passwordFile, low.uid, low.gid); }
  const tool = (name, args) => {
    const all = [...low.before, join(bin, name), ...args];
    const r = spawnSync(all[0], all.slice(1), { ...low.options, cwd: "/", stdio: ["ignore", "ignore", "pipe"], encoding: "utf8" });
    if (r.status !== 0) throw new Error(`${name} did not work: ${r.stderr || r.error}`);
  };
  tool("initdb", ["-D", data, "-U", "postgres", "-A", "scram-sha-256", `--pwfile=${passwordFile}`, "-E", "UTF8", "--locale=C", "--no-sync"]);
  rmSync(passwordFile);
  const port = await freePort();
  const options = ["listen_addresses=127.0.0.1", "unix_socket_directories=", "fsync=off", "timezone=UTC", ...settings];
  writeFileSync(join(data, "postgresql.auto.conf"), options.map((o) => o.replace(/=(.*)$/s, (_, v) => ` = '${v}'`)).join("\n") + `\nport = ${port}\n`);
  tool("pg_ctl", ["-D", data, "-w", "-t", "20", "-l", join(home, "log.txt"), "start"]);
  const PATH = `${bin}${process.platform === "win32" ? ";" : ":"}${process.env.PATH || ""}`; // programs started with pg.env find the same psql
  const db = connect({ PATH, PGHOST: "127.0.0.1", PGPORT: String(port), PGUSER: "postgres", PGPASSWORD: password, PGDATABASE: "postgres" }, existsSync(join(bin, "psql")) ? join(bin, "psql") : "psql");
  let running = true;
  const halt = () => { if (!running) return; running = false; db.closeAll(); tool("pg_ctl", ["-D", data, "-m", "immediate", "-w", "stop"]); rmSync(home, { recursive: true, force: true }); };
  process.on("exit", halt);
  for (const s of ["SIGINT", "SIGTERM"]) process.once(s, () => process.exit(130));
  return { ...db, port, stop: async () => halt() };
}

if (process.argv[1] && import.meta.filename === realpathSync(process.argv[1])) {
  const [what, out] = process.argv.slice(2);
  if (what !== "demo" || !out) { console.log("node temp-postgres.mjs demo OUT_FOLDER"); process.exit(2); }
  const pg = await startPostgres(out), a = pg.session();
  const good = await a.ask("select 'hello', 2 + 2;"), wrong = await a.ask("select 1 / 0;"), after = await a.ask("select 'still here';");
  const version = pg.run("show server_version;").trim();
  await pg.stop();
  const ok = good.rows[0]?.join() === "hello,4" && wrong.code === "22012" && after.rows[0]?.[0] === "still here" && !existsSync(join(out, "temp-postgres"));
  console.log(ok ? `OK: PostgreSQL ${version} started, answered, reported a mistake as ${wrong.code} (${wrong.error}) and is gone again` : "WRONG");
  process.exit(ok ? 0 : 1);
}
