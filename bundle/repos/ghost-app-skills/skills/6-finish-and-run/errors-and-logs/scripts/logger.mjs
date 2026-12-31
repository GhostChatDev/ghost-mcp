// A small logger and error handling for a Node server: one JSON line for each thing, one number for each request, nothing private.
//   node scripts/logger.mjs demo OUT_FOLDER     a small server, six requests, app.log and error-page.html, and a check of both
// Copy it into your project (without the demo part at the end):
//   import { createLogger, withRequest, ForPerson } from "./logger.mjs";
//   const log = createLogger({ base: { version: process.env.APP_VERSION } });
//   createServer(withRequest(log, async (req, res) => { ...; if (tooLong) throw new ForPerson(422, "The name is too long. 40 letters are the most."); }));
import { AsyncLocalStorage } from "node:async_hooks";
import { randomInt } from "node:crypto";

const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };
// Fields with these words in their name are never written. Add the words of your own app, such as "diagnosis" or "salary".
const HIDE = /passw|passphrase|passcode|^pass$|pwd|secret|token|credential|authori[sz]ation|signature|cookie|session|(api|access|private)[_-]?key|e?mail|phone|address|birth|iban|card|cvc|^(ip|otp|pin|name|(user|first|last|full|display)[_-]?name|body|headers)$/i;
// Private things inside texts, for example in the message of an error.
const IN_TEXT = [
  [/[\w.+-]+@[\w-]+\.[\w.-]+/g, "[email]"],
  [/\b(bearer|basic)\s+[\w.~+/=-]+/gi, "$1 [hidden]"],
  [/\beyJ[\w-]+\.[\w-]+\.[\w-]*/g, "[token]"],
  [/\b(sk|pk|rk|whsec|ghp|github_pat|xox[abp])[_-][\w-]{8,}/g, "[key]"],
  [/([a-z][a-z0-9+.-]*:\/\/)[^\s/@:]+:[^\s/@]+@/gi, "$1[hidden]@"],                 // postgres://user:password@host // secret-ok: an example
  [/([?&][\w.-]+=)[^&\s"']+/g, "$1[hidden]"],
  [/\b(?:\d[ -]?){13,19}\b/g, "[number]"],
];
const around = new AsyncLocalStorage();
// /reset/9fK2... is a key in the path. A long part is hidden, a UUID stays. Are your keys shorter or UUIDs? Then set req.route = "/reset/:key" yourself.
export const cleanPath = (url) => url.split("?")[0].replace(/\/(?![0-9a-f]{8}-[0-9a-f]{4}-)[\w.~%-]{20,}(?=\/|$)/gi, "/[long]");

export const cleanText = (s, most = 500) => {
  let t = String(s);
  if (t.length > 4000) t = t.slice(0, 4000);                                         // very long texts would keep the patterns below busy for a second
  for (const [what, put] of IN_TEXT) t = t.replace(what, put);
  return t.length > most ? t.slice(0, most) + `... (${String(s).length} letters)` : t;
};

export function clean(value, depth = 0) {
  if (value instanceof Error) return cleanError(value, depth);
  if (typeof value === "string") return cleanText(value);
  if (typeof value === "bigint") return String(value);
  if (value === null || typeof value !== "object") return typeof value === "function" ? "[function]" : value;
  if (value instanceof Date) return Number.isNaN(+value) ? "[no date]" : value.toISOString();
  if (depth >= 4) return "[deeper]";
  if (Array.isArray(value)) return [...value.slice(0, 20).map((v) => clean(v, depth + 1)), ...(value.length > 20 ? [`${value.length - 20} more`] : [])];
  return Object.fromEntries(Object.entries(value).slice(0, 50).map(([k, v]) => [k, hidden(k, v) ? "[hidden]" : clean(v, depth + 1)]));
}
const hidden = (k, v) => v != null && HIDE.test(k) && !(typeof v === "number" && /tokens$/i.test(k));      // "inputTokens": 812 is a count

// PostgreSQL's e.detail is left out on purpose: it repeats what the person typed.
function cleanError(e, depth = 0) {
  const out = { kind: e.name, message: cleanText(e.message), code: e.code, constraint: e.constraint };
  const lines = String(e.stack ?? "").split("\n").filter((l) => /^\s+at /.test(l));
  const own = lines.filter((l) => !/node:|node_modules/.test(l));                       // the project's own files say the most
  out.at = (own.length ? own : lines).slice(0, 6).map((l) => cleanText(l.trim().slice(3)));
  if (e.cause && depth < 3) out.cause = e.cause instanceof Error ? cleanError(e.cause, depth + 1) : clean(e.cause, depth + 1);
  return out;
}

export function createLogger({ write = (line) => process.stdout.write(line), level = process.env.LOG_LEVEL ?? "info", base = {} } = {}) {
  const least = LEVELS[level] ?? 20;
  const at = (name) => (what, fields = {}) => {
    if (LEVELS[name] < least) return;
    const line = { time: new Date().toISOString(), level: name, what: cleanText(what), ...base, ...around.getStore()?.fields };
    try { write(JSON.stringify({ ...line, ...clean(fields instanceof Error ? { error: fields } : fields), ...line }) + "\n"); }
    catch (e) { write(JSON.stringify({ ...line, logFailed: String(e.message) }) + "\n"); }                 // a log line never stops the app
  };
  return { debug: at("debug"), info: at("info"), warn: at("warn"), error: at("error") };
}

/** Adds fields to every later line of this request: note({ userId: 12 }) after sign-in is known. */
export const note = (fields) => Object.assign(around.getStore()?.fields ?? {}, clean(fields));
export const requestId = () => around.getStore()?.fields.requestId;

/** A mistake that the person can mend. Its words are shown as they are; nobody is woken up. */
export class ForPerson extends Error {
  constructor(status, say, fields) { super(say); this.name = "ForPerson"; this.status = status; this.fields = fields; }
}

// 8 signs that can be read out on the phone: no 0 O 1 I L
const newId = () => Array.from({ length: 8 }, (_, i) => (i === 4 ? "-" : "") + "23456789ABCDEFGHJKMNPQRSTUVWXYZ"[randomInt(31)]).join("");
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

export const errorPage = ({ title, say, id, lang = "en" }) => `<!doctype html><html lang="${lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>${esc(title)}</title><style>
body{margin:0;min-height:100dvh;display:grid;align-content:center;font:18px/1.55 system-ui,sans-serif;color:#1f2430;background:#f7f5f0}
main{max-width:520px;margin:0 auto;padding:32px 20px}h1{font-size:30px;line-height:1.2;margin:0 0 12px}p{margin:0 0 20px}
nav{display:flex;flex-wrap:wrap;gap:12px;margin:0 0 28px}a{min-height:48px;padding:0 22px;border-radius:10px;display:inline-flex;align-items:center;
background:#25396b;color:#fff;text-decoration:none}a+a{background:none;color:#25396b;box-shadow:inset 0 0 0 1.5px #25396b}
small{font-size:15px;color:#565d6d}b{font-family:ui-monospace,monospace;color:#1f2430;user-select:all}</style>
<main><h1>${esc(title)}</h1><p>${esc(say)}</p><nav><a href="">Try again</a><a href="/">Start page</a></nav>
<small>If you write to us, this number helps us to find it: <b>${esc(id)}</b></small></main></html>`;

/** Wraps the handler of a server: number, one line at the end, a kind answer when something breaks. */
export function withRequest(log, work) {
  return (req, res) => around.run({ fields: { requestId: newId() } }, async () => {
    const began = performance.now(), id = requestId();
    res.setHeader("x-request-id", id);
    let over = false;
    const end = (gone) => {
      if (over) return;
      over = true;
      const status = gone ? 499 : res.statusCode;                                      // 499: the person went away before the answer
      log[status >= 500 ? "error" : "info"]("request", { method: req.method, path: req.route ?? cleanPath(req.url), status, ms: Math.round(performance.now() - began) });
    };
    res.on("finish", AsyncLocalStorage.bind(() => end(false))).on("close", AsyncLocalStorage.bind(() => end(!res.writableFinished)));
    try { await work(req, res); }
    catch (e) {
      const known = e instanceof ForPerson, status = known ? e.status : 500;
      if (!known) log.error("crash", { error: e });
      if (res.headersSent) return void res.destroy();
      const say = known ? e.message : "This is our mistake, not yours. Please try again in a minute.";
      const page = req.method === "GET" && /text\/html/.test(req.headers.accept ?? "");
      res.writeHead(status, { "content-type": page ? "text/html; charset=utf-8" : "application/json", "cache-control": "no-store" });
      res.end(page ? errorPage({ title: status === 404 ? "This page is not here" : "That did not work", say, id }) : JSON.stringify({ error: say, fields: e.fields, requestId: id }));
    }
  });
}

/** When nobody caught it: write it down, then stop. The host starts the app again; a half broken one gives wrong answers. */
export function stopOnUnknown(log) {
  for (const kind of ["uncaughtException", "unhandledRejection"])
    process.on(kind, (e) => { log.error(kind, { error: e instanceof Error ? e : new Error(String(e)) }); process.exitCode = 1; setTimeout(() => process.exit(1), 200); });
}

// ---------------------------------------------------------------- the demo: leave it out in your project
if (process.argv[1]?.endsWith("logger.mjs") && process.argv[2] === "demo" && process.argv[3]) {
  const { mkdirSync, writeFileSync } = await import("node:fs");
  const { createServer } = await import("node:http");
  const { spawnSync } = await import("node:child_process");
  const out = process.argv[3], lines = [], bad = [];
  mkdirSync(out, { recursive: true });
  const log = createLogger({ write: (l) => lines.push(l), level: "info", base: { version: "3f9c2a1" } });
  const server = createServer(withRequest(log, async (req, res) => {
    note({ userId: 12, plan: "free" });
    if (req.url.startsWith("/ok")) { log.info("tool lent", { toolId: 7, email: "ada@example.com", username: "ada_l", newPassword2: "Kite-88", person: { phone: "+49 30 1234567" } }); return res.end("fine"); }
    if (req.url === "/form") throw new ForPerson(422, "Please write the day as 5.3.2027.", { day: "not a day" });
    if (req.url === "/slow") return;                                                    // the person goes away
    throw new Error("no answer for ada@example.com with Bearer abc.def.ghi at postgres://app:hunter2@db/shed?x=1",
      { cause: Object.assign(new Error("duplicate key"), { code: "23505", detail: "Key (email)=(ada@example.com) already exists." }) });
  }));
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const at = `http://127.0.0.1:${server.address().port}`, ask = (path, headers = {}) => fetch(at + path, { headers });
  const check = (right, what) => { console.log(`  ${right ? "ok   " : "WRONG"} ${what}`); if (!right) bad.push(what); };

  const ok = await ask("/ok?email=ada@example.com&code=9931", { cookie: "session=tops3cret" });
  const form = await ask("/form"), said = await form.json();
  await ask("/ok/reset/9fK2mQ7xLw3ZpT5vB8nR1cY6");
  const crash = await ask("/crash"), told = await crash.json();
  const html = await (await ask("/crash", { accept: "text/html" })).text();
  await fetch(at + "/slow", { signal: AbortSignal.timeout(100) }).catch(() => {});
  await Promise.all(Array.from({ length: 20 }, () => ask("/ok")));
  for (const end = Date.now() + 2000; Date.now() < end && !lines.some((l) => l.includes(":499")); ) await new Promise((r) => setTimeout(r, 10));
  server.closeAllConnections(); server.close();
  const all = lines.map((l) => JSON.parse(l)), of = (id) => all.filter((l) => l.requestId === id);
  writeFileSync(`${out}/app.log`, lines.join(""));
  writeFileSync(`${out}/error-page.html`, html);
  const leaks = ["ada@", "9931", "tops3cret", "abc.def", "hunter2", "1234567", "9fK2", "ada_l", "Kite-88"].filter((w) => lines.join("").includes(w));
  check(!leaks.length, `nothing private in ${all.length} lines ${leaks}`);
  check(form.status === 422 && said.error.includes("5.3.2027") && said.fields.day && !of(said.requestId).some((l) => l.level === "error"), "a mistake of the person: kind words, no alarm");
  check(crash.status === 500 && !/duplicate|Bearer|at /.test(told.error), `a crash: the person reads "${told.error}"`);
  check(of(told.requestId).map((l) => l.what).join() === "crash,request" && told.requestId === crash.headers.get("x-request-id"), `the number ${told.requestId} finds both lines of that crash`);
  check(of(told.requestId)[0].error.cause.code === "23505" && of(told.requestId)[0].error.at[0].includes("logger.mjs"), "the line has the place in the code and the first cause");
  check(all.some((l) => l.status === 499), "somebody who went away is 499, not 500");
  check(new Set(all.filter((l) => l.what === "request").map((l) => l.requestId)).size === 26, "26 requests, 26 numbers, not mixed up");
  check(of(ok.headers.get("x-request-id")).every((l) => l.userId === 12), "note() puts the person's number on every later line");
  const died = spawnSync(process.execPath, ["--input-type=module", "-e", `import { createLogger, stopOnUnknown } from ${JSON.stringify(import.meta.url)};
    stopOnUnknown(createLogger()); setInterval(() => {}, 1000); Promise.reject(new Error("nobody caught me"));`], { encoding: "utf8", timeout: 5000 });
  check(died.status === 1 && died.stdout.includes("nobody caught me"), "an error that nobody caught is written, then the app stops with 1");
  console.log(bad.length ? "WRONG" : `OK: ${out}/app.log and ${out}/error-page.html`);
  process.exit(bad.length ? 1 : 0);
}
