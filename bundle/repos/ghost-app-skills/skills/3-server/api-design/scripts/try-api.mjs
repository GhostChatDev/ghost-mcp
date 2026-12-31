// A small whole API that keeps every rule of the skill, in memory, with its own checks. Node 22, no packages.
//   node scripts/try-api.mjs demo OUT      starts it, asks it real requests, writes OUT/talk.txt (what was asked and answered)
//   node scripts/try-api.mjs serve 8787    leaves it running: curl -i localhost:8787/v1/tools -H "authorization: Bearer ana"
// The app: neighbours lend tools to each other. The two "tokens" (ana, ben) stand for a real sign-in, see sign-in-and-sessions.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createHash, randomUUID } from "node:crypto";

const tools = Array.from({ length: 25 }, (_, i) => ({
  id: `tool_${String(i + 1).padStart(3, "0")}`, name: `Tool ${i + 1}`,
  created_at: new Date(Date.UTC(2026, 0, 1, 0, Math.floor(i / 3))).toISOString(), // three share each time: paging must not lose one
}));
const loans = new Map(), kept = new Map(), counts = new Map();
const LIMIT = 40, WINDOW = 60_000; // requests for one person in one minute

class Problem extends Error {
  constructor(status, code, title, more = {}) { super(title); Object.assign(this, { status, code, title, more }); }
}
const toCursor = (row) => Buffer.from(JSON.stringify([row.created_at, row.id])).toString("base64url");
function fromCursor(text) {
  try {
    const got = JSON.parse(Buffer.from(text, "base64url").toString());
    if (Array.isArray(got) && got.length === 2 && got.every((x) => typeof x === "string")) return got;
  } catch { /* falls through to the answer below */ }
  throw new Problem(400, "bad_cursor", "This page link is not valid. Start again from the first page.");
}
function listTools(url) {
  const limit = Number(url.searchParams.get("limit") ?? 10);
  if (!Number.isInteger(limit) || limit < 1 || limit > 100)
    throw new Problem(400, "bad_limit", "limit must be a whole number from 1 to 100.");
  let rows = [...tools].sort((a, b) => (b.created_at + b.id > a.created_at + a.id ? 1 : -1));
  const after = url.searchParams.get("after");
  if (after) { const [at, id] = fromCursor(after); rows = rows.filter((r) => r.created_at < at || (r.created_at === at && r.id < id)); }
  const page = rows.slice(0, limit + 1), more = page.length > limit; // one more than asked says if there is a next page
  if (more) page.pop();
  return { status: 200, body: { data: page, next: more ? toCursor(page.at(-1)) : null } };
}
function checkLoan(input) {
  const errors = [];
  if (input === null || typeof input !== "object" || Array.isArray(input)) throw new Problem(400, "not_an_object", "Send a JSON object.");
  for (const name of Object.keys(input)) if (!["tool_id", "days"].includes(name)) errors.push({ field: name, code: "unknown", message: "This field is not known here." });
  if (typeof input.tool_id !== "string" || !input.tool_id) errors.push({ field: "tool_id", code: "missing", message: "Choose a tool." });
  if (!Number.isInteger(input.days) || input.days < 1 || input.days > 14) errors.push({ field: "days", code: "out_of_range", message: "Choose 1 to 14 days." });
  if (errors.length) throw new Problem(422, "check_your_input", "Some fields need a change.", { errors });
}
async function makeLoan(input, who) {
  await new Promise((ok) => setTimeout(ok, 30)); // stands for the database, long enough for a second click to arrive
  if (!tools.some((t) => t.id === input.tool_id)) throw new Problem(404, "tool_not_found", "This tool is not here any more.");
  if ([...loans.values()].some((l) => l.tool_id === input.tool_id && l.status === "out"))
    throw new Problem(409, "tool_is_out", "Somebody else has this tool right now.");
  const loan = { id: `loan_${randomUUID()}`, tool_id: input.tool_id, days: input.days, status: "out", borrower: who };
  loans.set(loan.id, loan);
  return { status: 201, body: loan, headers: { location: `/v1/loans/${loan.id}` } };
}
async function once(who, key, raw, work) {
  if (!key || key.length > 200) throw new Problem(400, "key_missing", "Send an Idempotency-Key header, a new random one for each new action.");
  const place = `${who} ${key}`, hash = createHash("sha256").update(raw).digest("hex"), old = kept.get(place);
  if (old) {
    if (old.hash !== hash) throw new Problem(422, "key_used_before", "This Idempotency-Key was used for a different request.");
    return { ...(await old.answer), again: true };
  }
  const answer = work(); // the promise is kept at once, so a second request in the same moment waits for the first
  kept.set(place, { hash, answer });
  answer.catch(() => kept.delete(place)); // it did not happen: the person may try again with the same key
  return answer;
}
async function readBody(req) {
  if (!/^application\/json\b/i.test(req.headers["content-type"] ?? "")) throw new Problem(415, "json_only", "Send content-type: application/json.");
  let size = 0; const parts = [];
  for await (const part of req) { size += part.length; if (size > 100_000) throw new Problem(413, "too_big", "This is more than 100 KB."); parts.push(part); }
  const raw = Buffer.concat(parts).toString("utf8");
  try { return { raw, input: JSON.parse(raw) }; } catch { throw new Problem(400, "not_json", "The body is not valid JSON."); }
}
function countUp(who, now = Date.now()) {
  const c = counts.get(who), fresh = !c || now - c.from >= WINDOW ? { from: now, n: 0 } : c;
  counts.set(who, fresh);
  if (++fresh.n > LIMIT) throw new Problem(429, "too_many", "Too many requests. Wait a moment, then try again.", { retry: Math.ceil((fresh.from + WINDOW - now) / 1000) });
}
async function route(req) {
  const url = new URL(`http://x${req.url}`), who = /^Bearer (ana|ben)$/.exec(req.headers.authorization ?? "")?.[1];
  if (!url.pathname.startsWith("/v1/")) throw new Problem(404, "no_such_route", "There is nothing at this address.");
  if (!who) throw new Problem(401, "sign_in", "Sign in first.");
  countUp(who);
  const allowed = (table) => { const f = table[req.method]; if (f) return f(); throw new Problem(405, "wrong_method", `Use ${Object.keys(table).join(" or ")} here.`, { allow: Object.keys(table).join(", ") }); };
  if (url.pathname === "/v1/tools") return allowed({ GET: () => listTools(url) });
  if (url.pathname === "/v1/loans") return allowed({ POST: async () => { const { raw, input } = await readBody(req); checkLoan(input); return once(who, req.headers["idempotency-key"], `${req.method} ${url.pathname}\n${raw}`, () => makeLoan(input, who)); } });
  const one = /^\/v1\/loans\/([\w-]{1,60})(\/return)?$/.exec(url.pathname);
  if (one) {
    const loan = loans.get(one[1]);
    const mine = () => { if (!loan || loan.borrower !== who) throw new Problem(404, "loan_not_found", "There is no such loan."); return loan; }; // the same answer for "not there" and "not yours"
    if (one[2]) return allowed({ POST: () => { mine().status = "back"; return { status: 200, body: loan }; } }); // twice gives the same result
    return allowed({ GET: () => ({ status: 200, body: mine() }) });
  }
  throw new Problem(404, "no_such_route", "There is nothing at this address.");
}
export const server = http.createServer(async (req, res) => {
  const id = randomUUID(); let out;
  try { out = await route(req); } catch (e) {
    const p = e instanceof Problem ? e : new Problem(500, "our_fault", "Something broke on our side. Try again in a minute.");
    if (!(e instanceof Problem)) console.error(id, e); // the real reason stays in our log, the person gets only the id
    const { retry, allow, ...more } = p.more;
    out = { status: p.status, type: "application/problem+json", body: { type: `/problems/${p.code}`, title: p.title, status: p.status, code: p.code, request_id: id, ...more }, headers: { ...(retry && { "retry-after": String(retry) }), ...(allow && { allow }), ...(p.status === 401 && { "www-authenticate": "Bearer" }), ...(p.status === 413 && { connection: "close" }) } };
  }
  res.writeHead(out.status, { "content-type": out.type ?? "application/json", "cache-control": "no-store", "x-request-id": id, ...(out.again && { "idempotent-replayed": "true" }), ...out.headers });
  res.end(JSON.stringify(out.body));
});

async function demo(folder) {
  fs.mkdirSync(folder, { recursive: true });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  const base = `http://127.0.0.1:${server.address().port}`, talk = [], bad = [];
  const ask = async (method, to, { who = "ana", body, key, raw } = {}) => {
    const r = await fetch(base + to, { method, headers: { ...(who && { authorization: `Bearer ${who}` }), ...((body || raw) && { "content-type": "application/json" }), ...(key && { "idempotency-key": key }) }, body: raw ?? (body && JSON.stringify(body)) });
    const got = await r.json(); talk.push(`${method} ${to} ${raw ?? (body ? JSON.stringify(body) : "")}\n  ${r.status} ${JSON.stringify(got).slice(0, 260)}`);
    return { status: r.status, headers: r.headers, body: got };
  };
  const check = (what, ok) => { talk.push(`  ${ok ? "ok " : "BAD"} ${what}`); if (!ok) bad.push(what); };
  let seen = [], next = null;
  do { const p = await ask("GET", `/v1/tools?limit=10${next ? `&after=${next}` : ""}`); seen.push(...p.body.data.map((t) => t.id)); next = p.body.next; } while (next);
  check("3 pages give all 25 tools, each once", seen.length === 25 && new Set(seen).size === 25);
  check("limit=1000 is refused", (await ask("GET", "/v1/tools?limit=1000")).status === 400);
  check("a made-up cursor is refused", (await ask("GET", "/v1/tools?after=hello")).body.code === "bad_cursor");
  const want = { tool_id: "tool_004", days: 3 };
  const five = await Promise.all([1, 2, 3, 4, 5].map(() => ask("POST", "/v1/loans", { body: want, key: "k-1" })));
  check("the same request five times at once makes one loan", five.every((r) => r.status === 201 && r.body.id === five[0].body.id) && loans.size === 1);
  check("the same key for something else is refused", (await ask("POST", "/v1/loans", { body: { ...want, days: 4 }, key: "k-1" })).body.code === "key_used_before");
  check("a tool that is out gives 409", (await ask("POST", "/v1/loans", { who: "ben", body: want, key: "k-2" })).status === 409);
  const wrong = await ask("POST", "/v1/loans", { body: { days: 99, price: 0 }, key: "k-3" });
  check("all wrong fields are named in one answer", wrong.status === 422 && wrong.body.errors.map((e) => e.field).join() === "price,tool_id,days");
  check("broken JSON gives 400", (await ask("POST", "/v1/loans", { raw: "{", key: "k-4" })).status === 400);
  const mine = `/v1/loans/${five[0].body.id}`;
  check("my loan can be read", (await ask("GET", mine)).status === 200);
  check("somebody else gets 404, not 403", (await ask("GET", mine, { who: "ben" })).status === 404);
  check("not signed in gives 401", (await ask("GET", mine, { who: null })).status === 401);
  check("the wrong method gives 405 and says which is right", (await ask("DELETE", "/v1/tools")).headers.get("allow") === "GET");
  check("giving back twice is fine", (await ask("POST", `${mine}/return`)).status === 200 && (await ask("POST", `${mine}/return`)).status === 200);
  let last; for (let i = 0; i <= LIMIT; i++) last = await ask("GET", "/v1/tools?limit=1");
  check("a strange address gives 404, not 500", (await ask("GET", "//")).status === 404);
  check("too many requests give 429 and a time to wait", last.status === 429 && Number(last.headers.get("retry-after")) > 0);
  check("the limit of ana does not stop ben", (await ask("GET", "/v1/tools", { who: "ben" })).status === 200);
  server.close(); server.closeAllConnections();
  fs.writeFileSync(path.join(folder, "talk.txt"), talk.join("\n") + "\n");
  console.log(talk.filter((l) => /^ {2}(ok|BAD)/.test(l)).join("\n")); console.log(bad.length ? `${bad.length} wrong` : `OK, all asked and answered in ${path.join(folder, "talk.txt")}`);
  process.exitCode = bad.length ? 1 : 0;
}
if (import.meta.filename === fs.realpathSync(process.argv[1] ?? ".")) {
  const [what, arg] = process.argv.slice(2);
  if (what === "demo" && arg) await demo(arg);
  else if (what === "serve") server.listen(Number(arg ?? 8787), "127.0.0.1", () => console.log(`http://127.0.0.1:${server.address().port}/v1/tools`));
  else { console.error("node try-api.mjs demo OUT | serve PORT"); process.exitCode = 2; }
}
