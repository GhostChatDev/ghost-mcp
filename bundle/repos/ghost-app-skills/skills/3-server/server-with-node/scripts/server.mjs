// A small server that does every request in the same order. Node 22, no packages.
//   node server.mjs                      starts it: PORT (8787), HOST (127.0.0.1; 0.0.0.0 in a container)
//   node --test                          runs server.test.mjs beside it
//   node scripts/server.mjs demo OUT     puts server, tests and package.json into OUT and runs the tests there
// The app: a shared shopping list. The store is a list in memory; put your database behind the same five functions.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createHash, randomUUID } from "node:crypto";
import { spawnSync } from "node:child_process";

const hashed = (text) => createHash("sha256").update(text).digest("hex");
export class Problem extends Error {
  constructor(status, code, title, more = {}) { super(title); Object.assign(this, { status, code, title, more }); }
}

/** The store of this example. Each function gets a signal and must stop when it fires. */
export function memoryStore() {
  const items = new Map(), lists = new Map([["list_home", new Set(["ana"])], ["list_work", new Set(["ben"])]]);
  const sessions = new Map([[hashed("ana-secret"), { user: "ana", until: Infinity }], [hashed("ben-secret"), { user: "ben", until: Infinity }], [hashed("old-secret"), { user: "ana", until: 0 }]]);
  return {
    async ping() {},
    async userOf(token) { const s = sessions.get(hashed(token)); return s && s.until > Date.now() ? s.user : null; }, // only the hash is kept
    async isMember(list, user) { return lists.get(list)?.has(user) ?? false; },
    async items(list) { return [...items.values()].filter((i) => i.list === list).slice(0, 100); },
    async add(list, user, text) { const i = { id: randomUUID(), list, text, by: user }; items.set(i.id, i); return i; },
    async close() {},
  };
}

/** Text of a cookie, or null. */
function cookie(req, name) {
  for (const part of (req.headers.cookie ?? "").split(";")) { const [k, ...v] = part.trim().split("="); if (k === name) return v.join("="); }
  return null;
}
async function readJson(req, most) {
  if (!/^application\/json\b/i.test(req.headers["content-type"] ?? "")) throw new Problem(415, "json_only", "Send content-type: application/json.");
  const tooBig = () => new Problem(413, "too_big", `More than ${Math.floor(most / 1000)} KB is not taken.`);
  if (Number(req.headers["content-length"]) > most) throw tooBig(); // said honestly: refuse before reading
  const parts = []; let size = 0;
  for await (const part of req) { if ((size += part.length) > most) throw tooBig(); parts.push(part); } // not said: count
  try { return JSON.parse(Buffer.concat(parts).toString("utf8")); } catch { throw new Problem(400, "not_json", "The body is not valid JSON."); }
}
function checkItem(input) {
  if (input === null || typeof input !== "object" || Array.isArray(input)) throw new Problem(400, "not_an_object", "Send a JSON object.");
  const errors = Object.keys(input).filter((k) => k !== "text").map((field) => ({ field, message: "This field is not known here." }));
  const text = typeof input.text === "string" ? input.text.trim() : "";
  if (!text || text.length > 200) errors.push({ field: "text", message: "Write 1 to 200 letters." });
  if (errors.length) throw new Problem(422, "check_your_input", "Some fields need a change.", { errors });
  return { text }; // only what was checked goes on
}

export function createApp({ store, log = (line) => console.log(JSON.stringify(line)), bodyLimit = 100_000, workMs = 8_000, limits = {} }) {
  let stopping = false;
  const member = async (c) => { // may they? "not there" and "not yours" get the same answer
    if (!(await store.isMember(c.params.list, c.user, c.signal))) throw new Problem(404, "list_not_found", "There is no such list.");
  };
  const routes = [
    { method: "GET", path: /^\/health\/live$/, open: true, run: () => ({ body: { ok: true } }) },
    { method: "GET", path: /^\/health\/ready$/, open: true, run: async (c) => { if (stopping) throw new Problem(503, "stopping", "Stopping.");
      try { await store.ping(c.signal); } catch (cause) { throw Object.assign(new Problem(503, "not_ready", "Not ready."), { cause }); } return { body: { ok: true } }; } },
    { method: "GET", path: /^\/v1\/lists\/(?<list>\w{1,40})\/items$/, may: member, run: async (c) => ({ body: { data: await store.items(c.params.list, c.signal), next: null } }) },
    { method: "POST", path: /^\/v1\/lists\/(?<list>\w{1,40})\/items$/, may: member, input: checkItem, run: async (c) => ({ status: 201, body: await store.add(c.params.list, c.user, c.input.text, c.signal) }) },
  ];
  async function handle(req, c) {
    // 1 which route
    const here = routes.filter((r) => r.path.test(c.path)), route = here.find((r) => r.method === req.method);
    if (!here.length) throw new Problem(404, "no_such_route", "There is nothing at this address.");
    if (!route) throw new Problem(405, "wrong_method", "This method does not work here.", { allow: here.map((r) => r.method).join(", ") });
    c.params = { ...route.path.exec(c.path).groups };
    if (!route.open) {
      // 2 who is it (before reading the body: strangers cost nothing)
      const token = cookie(req, "session"); c.user = token && (await store.userOf(token, c.signal));
      if (!c.user) throw new Problem(401, "sign_in", "Sign in first.");
      // a cookie goes along from any page, so a change must come from our own one
      if (req.method !== "GET" && !["same-origin", "none", undefined].includes(req.headers["sec-fetch-site"])) throw new Problem(403, "wrong_page", "This request came from another website.");
    }
    if (route.input) c.input = route.input(await readJson(req, bodyLimit)); // 3 read and check
    if (route.may) await route.may(c); // 4 may they
    return route.run(c); // 5 do it
  }
  const server = http.createServer({ headersTimeout: 10_000, requestTimeout: 20_000, keepAliveTimeout: 65_000, connectionsCheckingInterval: 2_000, ...limits }, async (req, res) => {
    const began = performance.now(), id = randomUUID(), limit = new AbortController();
    const c = { id, path: req.url.split("?")[0], signal: limit.signal, user: null }; let out, why;
    const slow = new Promise((_, no) => { limit.signal.addEventListener("abort", () => no(limit.signal.reason), { once: true }); });
    const clock = setTimeout(() => limit.abort(new Problem(503, "too_slow", "This takes too long right now. Try again in a minute.")), workMs);
    res.once("close", () => { if (!res.writableEnded) limit.abort(new Problem(499, "went_away", "The caller went away.")); });
    slow.catch(() => {});
    try { out = await Promise.race([handle(req, c), slow]); } catch (e) {
      why = e; const p = e instanceof Problem ? e : new Problem(500, "our_fault", "Something broke on our side. Try again in a minute.");
      const { allow, ...more } = p.more;
      out = { status: p.status, type: "application/problem+json", headers: { ...(allow && { allow }), ...(!req.complete && { connection: "close" }) }, body: { type: `/problems/${p.code}`, title: p.title, status: p.status, code: p.code, request_id: id, ...more } };
    } finally { clearTimeout(clock); }
    // 6 answer
    if (!res.destroyed) {
      res.writeHead(out.status ?? 200, { "content-type": out.type ?? "application/json", "cache-control": "no-store", "x-content-type-options": "nosniff", "x-request-id": id, ...(stopping && { connection: "close" }), ...out.headers });
      res.end(JSON.stringify(out.body));
    }
    const line = { at: new Date().toISOString(), id, method: req.method, path: c.path, status: out.status ?? 200, ms: Math.round(performance.now() - began), user: c.user };
    const real = why instanceof Problem ? why.cause : why; if (real) line.error = real.stack ?? String(real); // the reason is for us, never for the answer
    if (!c.path.startsWith("/health/") || line.status >= 400) log(line);
  });
  /** Stop: no new requests, let the running ones end, then close the store. */
  async function stop({ drainMs = 0, mostMs = 10_000 } = {}) {
    if (stopping) return; stopping = true;
    if (drainMs) await new Promise((ok) => setTimeout(ok, drainMs)); // time for the load balancer to see 503 on /health/ready
    const force = setTimeout(() => server.closeAllConnections(), mostMs);
    await new Promise((ok) => server.close(ok)); // also closes connections that do nothing
    clearTimeout(force); await store.close();
  }
  return { server, stop };
}

function start() {
  const port = Number(process.env.PORT ?? 8787), host = process.env.HOST ?? "127.0.0.1";
  if (!Number.isInteger(port) || port < 0 || port > 65535) { console.error("PORT is not a port"); process.exit(1); } // wrong settings: say it at once
  const { server, stop } = createApp({ store: memoryStore() });
  server.listen(port, host, () => console.log(JSON.stringify({ at: new Date().toISOString(), say: "ready", port: server.address().port })));
  const end = async (why, code) => { console.log(JSON.stringify({ say: "stopping", why })); await stop({ drainMs: Number(process.env.DRAIN_MS ?? 0) }); console.log(JSON.stringify({ say: "stopped" })); process.exit(code); };
  process.once("SIGTERM", () => end("SIGTERM", 0)); process.once("SIGINT", () => end("SIGINT", 0));
  process.once("uncaughtException", (e) => { console.error(e); end("uncaughtException", 1); }); // unknown state: stop, let the host start a new one
}
function demo(folder) {
  const here = import.meta.dirname; fs.mkdirSync(folder, { recursive: true });
  for (const f of ["server.mjs", "server.test.mjs"]) fs.copyFileSync(path.join(here, f), path.join(folder, f));
  fs.writeFileSync(path.join(folder, "package.json"), JSON.stringify({ name: "small-server", private: true, type: "module", engines: { node: ">=22" }, scripts: { start: "node server.mjs", dev: "node --watch server.mjs", test: "node --test" } }, null, 2) + "\n");
  const got = spawnSync(process.execPath, ["--test", "--test-reporter=spec"], { cwd: folder, encoding: "utf8", timeout: 18_000 });
  console.log(got.stdout); if (got.status) console.error(got.stderr);
  console.log(got.status === 0 ? `OK: server with passing tests in ${folder}` : "WRONG: a test failed"); process.exitCode = got.status === 0 ? 0 : 1;
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) process.argv[2] === "demo" && process.argv[3] ? demo(process.argv[3]) : start();
