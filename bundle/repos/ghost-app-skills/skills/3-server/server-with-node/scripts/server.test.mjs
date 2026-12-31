// Tests of server.mjs over real connections: node --test (also: node scripts/server.test.mjs demo OUT, which only runs them)
import test from "node:test";
import assert from "node:assert/strict";
import net from "node:net";
import path from "node:path";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createApp, memoryStore } from "./server.mjs";

const HOME = "/v1/lists/list_home/items", ana = { cookie: "session=ana-secret" }, ben = { cookie: "session=ben-secret" };
async function up(t, more = {}) {
  const lines = [], app = createApp({ store: memoryStore(), log: (l) => lines.push(l), ...more });
  app.server.listen(0, "127.0.0.1"); await once(app.server, "listening");
  t.after(() => app.stop({ mostMs: 200 }));
  const port = app.server.address().port;
  const ask = async (method, to, headers = {}, body) => {
    const r = await fetch(`http://127.0.0.1:${port}${to}`, { method, headers: { ...(body !== undefined && { "content-type": "application/json" }), ...headers }, body: body === undefined || typeof body === "string" ? body : JSON.stringify(body) });
    return { status: r.status, headers: r.headers, body: await r.json() };
  };
  return { ...app, port, ask, lines };
}
/** Writes plain text into a connection and gives back all that came until it was closed. */
async function raw(port, text) {
  const s = net.connect(port, "127.0.0.1"); let got = ""; s.on("data", (d) => (got += d)); s.on("error", () => {});
  s.write(text); await once(s, "close"); return got;
}

test("a member adds something and sees it", async (t) => {
  const { ask } = await up(t);
  const made = await ask("POST", HOME, ana, { text: "  Bread  " });
  assert.equal(made.status, 201); assert.equal(made.body.text, "Bread");
  assert.deepEqual((await ask("GET", HOME, ana)).body.data.map((i) => i.text), ["Bread"]);
});
test("no session, an old session and a wrong one all give 401", async (t) => {
  const { ask } = await up(t);
  for (const h of [{}, { cookie: "session=old-secret" }, { cookie: "session=guess" }]) assert.equal((await ask("GET", HOME, h)).status, 401);
});
test("somebody else's list looks as if it was not there, also for writing", async (t) => {
  const { ask } = await up(t);
  const other = await ask("GET", HOME, ben), none = await ask("GET", "/v1/lists/nothing/items", ben);
  assert.equal(other.status, 404); assert.equal(other.body.title, none.body.title);
  assert.equal((await ask("POST", HOME, ben, { text: "x" })).status, 404);
  assert.equal((await ask("GET", HOME, ana)).body.data.length, 0);
});
test("wrong input names every field, and nothing is saved", async (t) => {
  const { ask } = await up(t);
  const r = await ask("POST", HOME, ana, { text: "", by: "ben" });
  assert.equal(r.status, 422); assert.deepEqual(r.body.errors.map((e) => e.field), ["by", "text"]);
  assert.equal((await ask("POST", HOME, ana, "{")).status, 400); assert.equal((await ask("POST", HOME, ana, "null")).status, 400);
  assert.equal((await ask("POST", HOME, { ...ana, "content-type": "text/plain" }, "x")).status, 415);
  assert.equal((await ask("GET", HOME, ana)).body.data.length, 0);
});
test("a change from another website is refused", async (t) => {
  const { port } = await up(t), body = '{"text":"x"}';
  const got = await raw(port, `POST ${HOME} HTTP/1.1\r\nHost: x\r\nCookie: session=ana-secret\r\nSec-Fetch-Site: cross-site\r\nContent-Type: application/json\r\nContent-Length: ${body.length}\r\nConnection: close\r\n\r\n${body}`);
  assert.match(got, /^HTTP\/1\.1 403 /);
});
test("too big is refused, with and without a stated size", async (t) => {
  const { ask, port } = await up(t, { bodyLimit: 1000 });
  assert.equal((await ask("POST", HOME, ana, { text: "x".repeat(2000) })).status, 413);
  const head = `POST ${HOME} HTTP/1.1\r\nHost: x\r\nCookie: session=ana-secret\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\n`;
  assert.match(await raw(port, head + "400\r\n" + "x".repeat(1024) + "\r\n"), /^HTTP\/1\.1 413 /);
});
test("a caller who never ends the headers is cut off", async (t) => {
  const { port } = await up(t, { limits: { headersTimeout: 300, requestTimeout: 600, connectionsCheckingInterval: 100 } }), began = Date.now();
  assert.match(await raw(port, "GET / HTTP/1.1\r\nHost: x\r\n"), /^HTTP\/1\.1 408 /); assert.ok(Date.now() - began < 3000);
});
test("a database that hangs gives 503 in time, and is told to stop", async (t) => {
  let told = false; const store = { ...memoryStore(), items: (_, signal) => new Promise(() => signal.addEventListener("abort", () => (told = true))) };
  const { ask } = await up(t, { store, workMs: 150 }); const r = await ask("GET", HOME, ana);
  assert.equal(r.status, 503); assert.equal(r.body.code, "too_slow"); assert.ok(told);
});
test("a broken database: the answer says nothing about it, the log says all", async (t) => {
  const store = { ...memoryStore(), ping: async () => { throw new Error("no route to 10.0.0.7"); }, items: async () => { throw new Error("password for db_admin is wrong"); } };
  const { ask, lines } = await up(t, { store }); const r = await ask("GET", HOME, ana);
  assert.equal(r.status, 500); assert.doesNotMatch(JSON.stringify(r.body), /db_admin/);
  const line = lines.find((l) => l.id === r.body.request_id); assert.match(line.error, /db_admin/);
  assert.equal((await ask("GET", "/health/live")).status, 200); assert.equal((await ask("GET", "/health/ready")).status, 503);
  assert.match(lines.at(-1).error, /10\.0\.0\.7/);
});
test("unknown address 404, wrong method 405", async (t) => {
  const { ask } = await up(t); assert.equal((await ask("GET", "/nope")).status, 404);
  const r = await ask("DELETE", HOME, ana); assert.equal(r.status, 405); assert.equal(r.headers.get("allow"), "GET, POST");
});
test("SIGTERM: the running request is finished, new ones are refused, exit code 0", { skip: process.platform === "win32" }, async () => {
  const p = spawn(process.execPath, [path.join(import.meta.dirname, "server.mjs")], { env: { ...process.env, PORT: "0" }, stdio: ["ignore", "pipe", "inherit"] });
  let out = ""; p.stdout.on("data", (d) => (out += d)); const ended = once(p, "exit");
  const until = async (word) => { while (!out.includes(word)) await new Promise((ok) => setTimeout(ok, 10)); };
  await until("ready"); const port = JSON.parse(out.split("\n")[0]).port, body = '{"text":"Milk"}';
  const s = net.connect(port, "127.0.0.1"); let got = ""; s.on("data", (d) => (got += d)); const closed = once(s, "close");
  s.write(`POST ${HOME} HTTP/1.1\r\nHost: x\r\nCookie: session=ana-secret\r\nContent-Type: application/json\r\nContent-Length: ${body.length}\r\n\r\n${body.slice(0, 5)}`); // half of it
  await new Promise((ok) => setTimeout(ok, 100)); p.kill("SIGTERM"); await until("stopping"); await new Promise((ok) => setTimeout(ok, 50));
  await assert.rejects(fetch(`http://127.0.0.1:${port}/health/live`)); // nobody new comes in
  s.write(body.slice(5)); await closed; assert.match(got, /^HTTP\/1\.1 201 /);
  assert.deepEqual(await ended, [0, null]); assert.match(out, /"stopped"/);
});
