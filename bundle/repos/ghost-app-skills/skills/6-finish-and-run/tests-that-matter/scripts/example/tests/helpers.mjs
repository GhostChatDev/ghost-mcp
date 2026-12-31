// Every test file gets a database of its own, made from schema.sql, so files can run side by side and leave nothing behind.
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { fileURLToPath } from "node:url";
import { createApp, hash } from "../app.mjs";
import { Pool } from "../db.mjs";

const server = new URL(process.env.TEST_DATABASE_URL ?? "postgres://app@127.0.0.1:5432/postgres");
if (!["127.0.0.1", "localhost"].includes(server.hostname)) throw new Error("Tests run only against a database on this computer, not " + server.hostname);

function psql(db, ...args) {
  const r = spawnSync("psql", ["-X", "-q", "-w", "-v", "ON_ERROR_STOP=1", "-h", server.hostname, "-p", server.port || "5432", "-U", server.username, "-d", db, ...args],
    { encoding: "utf8", env: { ...process.env, PGPASSWORD: decodeURIComponent(server.password) } });
  if (r.status !== 0) throw new Error(r.stderr || String(r.error));
}

/** A running app with an empty database: { pool, url, day, person(), tool(), stop() } */
export async function startShed() {
  const db = "test_" + randomBytes(6).toString("hex");
  psql("postgres", "-c", `create database ${db}`);
  psql(db, "-f", fileURLToPath(new URL("../schema.sql", import.meta.url)));
  const at = new URL(server); at.pathname = "/" + db;
  const pool = new Pool({ connectionString: String(at), max: 5 });
  const shed = { pool, day: "2027-03-01" };                                    // the test sets the day, nobody waits a week
  const app = createApp({ pool, today: () => shed.day }).listen(0, "127.0.0.1");   // port 0: a free one
  await once(app, "listening");
  shed.url = `http://127.0.0.1:${app.address().port}`;
  shed.person = async (name) => {
    const token = randomBytes(16).toString("hex");
    const { rows } = await pool.query("insert into people (name, token_hash) values ($1, $2) returning id", [name, hash(token)]);
    const ask = async (method, path) => {
      const r = await fetch(shed.url + path, { method, headers: { cookie: "session=" + token } }), said = await r.text();
      return { status: r.status, body: said ? JSON.parse(said) : null };
    };
    return { id: rows[0].id, token, ask };
  };
  shed.tool = async (owner, name) => (await pool.query("insert into tools (owner_id, name) values ($1, $2) returning id", [owner.id, name])).rows[0].id;
  shed.stop = async () => { app.closeAllConnections(); app.close(); await pool.end(); psql("postgres", "-c", `drop database ${db} with (force)`); };
  return shed;
}

/** Waits until something is true, and says what was missing. Never a fixed sleep. */
export async function until(what, isTrue, ms = 3000) {
  for (const end = Date.now() + ms; Date.now() < end; await new Promise((r) => setTimeout(r, 20))) if (await isTrue()) return;
  throw new Error(`after ${ms} ms still not: ${what}`);
}
