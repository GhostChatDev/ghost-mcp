#!/usr/bin/env node
// Makes small broken programs, shows for each what a person notices and what the first look says, then changes ONE thing
// and runs the same test again. Every test must be red before and green after, or this script ends with 1.
//   node scripts/try-faults.mjs demo OUT_FOLDER            all of them
//   node scripts/try-faults.mjs demo OUT_FOLDER memory     only one: other-service, time-zone, old-files, memory, phone
// The programs stay in OUT_FOLDER/<fault>/broken and /mended: read them, start them, break them again.
// "phone" needs playwright with Chromium and is left out without it. The database faults are in db-faults.mjs.
import { execFileSync, spawn } from "node:child_process";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";
import { knock } from "./knock.mjs";
import { compare } from "./heap-diff.mjs";

const sleep = (ms) => new Promise((yes) => setTimeout(yes, ms));
const freePort = () => new Promise((yes) => { const s = createServer().listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => yes(port)); }); });
const running = new Set();
process.on("exit", () => { for (const c of running) c.kill("SIGKILL"); });

async function start(folder, { env = {}, flags = [], args = [] } = {}) {
  const port = await freePort();
  const child = spawn(process.execPath, [...flags, "app.mjs", ...args], { cwd: folder, env: { ...process.env, PORT: port, ...env }, stdio: ["ignore", "pipe", "pipe"] });
  running.add(child); child.on("close", () => running.delete(child));
  const app = { url: `http://127.0.0.1:${port}`, pid: child.pid, log: "", stop: () => new Promise((yes) => { child.on("close", yes); child.kill("SIGKILL"); }) };
  child.stdout.on("data", (d) => { app.log += d; }); child.stderr.on("data", (d) => { app.log += d; });
  for (let i = 0; i < 100; i++) { try { await fetch(`${app.url}/health`); return app; } catch { await sleep(50); } }
  throw new Error(`the program in ${folder} does not start: ${app.log}`);
}
const server = (body) => `import { createServer } from "node:http";\n${body}\n`;

const faults = {
  "other-service": {
    notice: "The price page turns and turns. Everything else is fast.",
    where: "somebody else's service: the exchange rates never answer and we wait for ever",
    file: server(`import { randomUUID } from "node:crypto";
const log = (id, what) => console.log(JSON.stringify({ at: new Date().toISOString(), id, what }));
let last = { rate: 1.08, day: "yesterday" };
createServer(async (q, a) => {
  if (q.url === "/health") return a.end("ok");
  const id = q.headers["x-request-id"] || randomUUID(); a.setHeader("x-request-id", id);
  log(id, "start " + q.url);
  try {
    log(id, "ask rates");
    last = await (await fetch(process.env.RATES)).json();
    log(id, "rates answered");
  } catch (e) { log(id, "rates did not answer: " + e.name); }
  a.end("A cup costs $" + (20 * last.rate).toFixed(2) + ", rate of " + last.day); log(id, "end");
}).listen(process.env.PORT, "127.0.0.1");`),
    change: ["fetch(process.env.RATES)", "fetch(process.env.RATES, { signal: AbortSignal.timeout(800) })"],
    async test(folder, look) {
      const silent = createServer(() => {}); await new Promise((yes) => silent.listen(0, "127.0.0.1", yes)); // takes the call, says nothing
      const app = await start(folder, { env: { RATES: `http://127.0.0.1:${silent.address().port}/` } });
      const r = await knock(`${app.url}/price`, { times: 1, wait: 2000 }), health = await knock(`${app.url}/health`, { times: 1 });
      await sleep(50); await app.stop(); silent.close();
      look(`/health answers ${health.kinds[0].status} in ${health.slowest} ms, so the server lives. The log of request knock-1 ends with: "${JSON.parse(app.log.trim().split("\n").filter((l) => l.includes("knock-1")).at(-1)).what}"`);
      return [r.kinds[0].status === 200, `/price: ${r.kinds[0].status}, ${r.kinds[0].example}`];
    } },
  "time-zone": {
    notice: "On my computer the class is on Sunday, on the live site on Saturday.",
    where: "works here and not there: the server lives in another time zone than the studio",
    file: server(`const starts = new Date("2026-03-14T23:30:00Z"); // half past midnight on Sunday in Berlin
createServer((q, a) => {
  a.end("Night firing: " + starts.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }));
}).listen(process.env.PORT, "127.0.0.1");`),
    change: ['{ weekday: "long"', '{ timeZone: "Europe/Berlin", weekday: "long"'],
    async test(folder, look) {
      const said = {};
      for (const TZ of ["Europe/Berlin", "UTC"]) { const app = await start(folder, { env: { TZ } }); said[TZ] = await (await fetch(app.url)).text(); await app.stop(); }
      look(`same program, only TZ changed. My zone: "${said["Europe/Berlin"]}". The server's zone: "${said.UTC}"`);
      return [said.UTC === "Night firing: Sunday 15 March" && said["Europe/Berlin"] === said.UTC, `on the server: ${said.UTC}`];
    } },
  "old-files": {
    notice: "Since the update some people see a page on which no button works. When they load it again, it is fine.",
    where: "after an update: their open page still asks for the old file, and the server has thrown it away",
    file: server(`import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
if (process.argv[2] === "release") { // node app.mjs release 2
  const n = process.argv[3];
  rmSync("public", { recursive: true, force: true });
  mkdirSync("public/assets", { recursive: true });
  writeFileSync("public/assets/buy.v" + n + ".js", "globalThis.bought = " + n + ";");
  writeFileSync("public/index.html", "<!doctype html><title>Cups</title><script type=module src=/assets/buy.v" + n + ".js></script>");
  process.exit();
}
createServer((q, a) => {
  const file = "public" + new URL(q.url, "http://x").pathname; // new URL takes ".." out of the path
  const known = file.startsWith("public/assets/") && existsSync(file);
  a.setHeader("content-type", known ? "text/javascript" : "text/html");
  a.end(readFileSync(known ? file : "public/index.html"));
}).listen(process.env.PORT, "127.0.0.1");`),
    change: ['  rmSync("public", { recursive: true, force: true });\n', "  // files of earlier releases stay for a month, a job of its own clears them\n"],
    async test(folder, look) {
      const release = (n) => execFileSync(process.execPath, ["app.mjs", "release", n], { cwd: folder });
      release("1"); const app = await start(folder);
      const openPage = await (await fetch(app.url)).text(), script = openPage.match(/src=([^>]+)>/)[1]; // somebody has the page open
      release("2");
      const r = await fetch(app.url + script), type = r.headers.get("content-type"), body = await r.text(); await app.stop();
      look(`network list of the old page: ${script} gives ${r.status}, type ${type}, and begins with "${body.slice(0, 15)}"`);
      return [type === "text/javascript" && body.includes("bought = 1"), `the old page asks for its script and gets ${type}`];
    } },
  memory: {
    notice: "Fast after a restart, slower every hour, and at night the app starts again by itself.",
    where: "memory that grows: every visit is remembered and none is ever forgotten",
    file: server(`class Visit { constructor(id) { this.id = id; this.at = Date.now(); this.trail = "x".repeat(200) + id; } }
const visits = new Map(); let n = 0;
createServer((q, a) => {
  if (q.url === "/health") return a.end("ok");
  const v = new Visit(++n); visits.set(v.id, v);
  a.end("hello");
}).listen(process.env.PORT, "127.0.0.1");`),
    change: ["visits.set(v.id, v);", "visits.set(v.id, v);\n  if (visits.size > 500) visits.delete(visits.keys().next().value); // the oldest goes"],
    async test(folder, look) {
      const app = await start(folder, { flags: ["--heapsnapshot-signal=SIGUSR2"] });
      const files = () => readdirSync(folder).filter((f) => f.endsWith(".heapsnapshot")).sort();
      const picture = async (wanted) => { process.kill(app.pid, "SIGUSR2"); for (let i = 0; files().length < wanted; i++) { if (i > 200) throw new Error("no heap snapshot after 10 s"); await sleep(50); } await fetch(`${app.url}/health`); };
      await knock(app.url, { times: 1000, atOnce: 20 }); await picture(1);
      await knock(app.url, { times: 5000, atOnce: 20 }); await picture(2);
      await app.stop();
      const r = compare(...files().map((f) => join(folder, f))); for (const f of files()) rmSync(join(folder, f));
      const visit = r.things.find((t) => t.what === "object Visit");
      look(`two heap snapshots, 5000 requests between them: ${visit ? `"Visit" went from ${visit.was} to ${visit.is}` : "no kind of ours became more"}`);
      return [!visit && r.grownMb < 1, `5000 requests leave ${r.grownMb} MB behind`];
    } },
  phone: {
    notice: "Nobody books from a phone any more. On the computer it works.",
    where: "only on phones: a bar at the lower edge lies on top of the button",
    name: "index.html",
    file: `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Book a wheel</title>
<style>body{margin:0;font:18px/1.5 system-ui;color:#26221f;background:#f4f1ec} main{max-width:640px;margin:auto;padding:24px}
button{width:100%;height:52px;font:inherit;font-weight:600;color:#fff;background:#8a3b1f;border:0;border-radius:8px}
.help{position:fixed;right:24px;bottom:24px;padding:14px 20px;background:#22433f;color:#fff}
@media(max-width:600px){.help{left:0;right:0;bottom:0;height:64px;padding:16px 24px;box-sizing:border-box}}
section{min-height:620px}</style>
<main><h1>Book a wheel</h1><section><p>Saturday, 10 to 12. Clay and firing are included.</p></section>
<button onclick="document.title='Booked'">Book for 24 euros</button></main><aside class="help">Questions? Write to us</aside></html>`,
    change: ["@media(max-width:600px){", "@media(max-width:600px){main{padding-bottom:88px}"],
    async test(folder, look) {
      const browser = await playwright.chromium.launch(); const said = {};
      try {
        for (const [name, width, height, touch] of [["phone", 390, 664, true], ["computer", 1280, 900, false]]) {
          const page = await browser.newPage({ viewport: { width, height }, hasTouch: touch, isMobile: touch });
          await page.goto(`file://${join(folder, "index.html")}`); await page.evaluate(() => scrollTo(0, 1e6));
          await page.screenshot({ path: join(folder, `${name}.png`) });
          const over = await page.evaluate(() => { const b = document.querySelector("button").getBoundingClientRect(), e = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return `${e.tagName.toLowerCase()}${e.className ? "." + e.className : ""}`; });
          await page.locator("button").click({ timeout: 1500 }).catch(() => {});
          said[name] = { over, title: await page.title() }; await page.close();
        }
      } finally { await browser.close(); }
      look(`page scrolled to its end, what lies on the middle of the button? Computer: ${said.computer.over}. Phone: ${said.phone.over}`);
      return [said.phone.title === "Booked" && said.computer.title === "Booked", `pressed on the phone, the page says: ${said.phone.title}`];
    } },
};

const [what, out, only] = process.argv.slice(2);
if (what !== "demo" || !out || (only && !faults[only])) { console.error(`node scripts/try-faults.mjs demo OUT_FOLDER [${Object.keys(faults).join(" | ")}]`); process.exit(2); }
let playwright = null;
for (const from of [join(process.cwd(), "x.js"), import.meta.filename, ...(process.env.NODE_PATH || "").split(":").filter(Boolean).map((p) => join(p, "x.js")), join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")])
  try { playwright ??= createRequire(from)("playwright"); } catch { /* next place */ }

let wrong = 0, done = 0;
for (const [name, f] of Object.entries(faults)) {
  if (only && only !== name) continue;
  if (name === "phone" && !playwright) { console.log("\n== phone: left out, playwright is not here"); continue; }
  const home = join(resolve(out), name), broken = join(home, "broken"), mended = join(home, "mended"), file = f.name || "app.mjs";
  if (existsSync(home)) rmSync(home, { recursive: true });
  mkdirSync(broken, { recursive: true }); writeFileSync(join(broken, file), f.file); cpSync(broken, mended, { recursive: true });
  if (!f.file.includes(f.change[0])) throw new Error(`${name}: the line to change is not there`);
  writeFileSync(join(mended, file), readFileSync(join(broken, file), "utf8").replace(f.change[0], () => f.change[1]));
  console.log(`\n== ${name}\npeople say:  ${f.notice}`);
  const [before, saidBefore] = await f.test(broken, (l) => console.log(`first look:  ${l}`));
  console.log(`it is:       ${f.where}\ntest before: ${before ? "GREEN" : "RED"}    ${saidBefore}\n      take out:  ${f.change[0].trim()}\n      put in:    ${f.change[1].trim()}`);
  const [after, saidAfter] = await f.test(mended, () => {});
  console.log(`test after:  ${after ? "GREEN" : "RED"}  ${saidAfter}`);
  done++; if (before || !after) wrong++;
}
console.log(wrong ? `\nWRONG: ${wrong} of ${done} did not go from red to green` : `\nOK: ${done} of ${done} faults shown, found and mended, each with one change and a test that was red first`);
process.exit(wrong ? 1 : 0);
