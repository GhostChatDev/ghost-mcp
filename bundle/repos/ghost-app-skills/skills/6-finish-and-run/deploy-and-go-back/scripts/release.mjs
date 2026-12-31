// New versions on one small server, and back again in seconds. Every version keeps a folder of its own; "current" points to one of them.
//   node release.mjs demo OUT_FOLDER             a tiny app: two good versions, one that crashes, one with a typing mistake, then back; all checked
//   node release.mjs ship BASE BUILT_APP 3f9c2a1    copy, check, database step, switch, restart, ask /health; goes back by itself when that fails
//   node release.mjs back BASE [VERSION]         the version that ran before (or the named one)
//   node release.mjs list BASE
// BASE/release.json: { "health": "http://127.0.0.1:3000/health", "restart": ["sudo", "systemctl", "restart", "shed"], "check": [...], "migrate": [...], "seconds": 30, "keep": 5 }
//   check and migrate run inside the new folder and may be left out. /health must answer 200 with {"version": "..."}: the app reads it from its file VERSION.
// Only the newest "keep" folders stay; older ones are deleted, never the running one or the one before it. The database never goes back.
import { spawn, spawnSync } from "node:child_process";
import { appendFileSync, cpSync, existsSync, mkdirSync, openSync, readdirSync, readFileSync, readlinkSync, renameSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const running = (base) => { try { return basename(readlinkSync(join(base, "current"))); } catch { return null; } };
const story = (base) => { try { return readFileSync(join(base, "history.log"), "utf8").trim().split("\n").map((l) => JSON.parse(l)); } catch { return []; } };
const write = (base, what, version) => appendFileSync(join(base, "history.log"), JSON.stringify({ time: new Date().toISOString(), what, version }) + "\n");
const settings = (base) => { try { return { seconds: 30, keep: 5, ...JSON.parse(readFileSync(join(base, "release.json"), "utf8")) }; } catch (e) { throw new Error(`${join(base, "release.json")} cannot be read: ${e.message}`); } };

function run(command, cwd, name) {
  if (!command) return;
  const r = spawnSync(command[0], command.slice(1), { cwd, encoding: "utf8", timeout: 600_000 });
  if (r.status !== 0) throw new Error(`${name} failed: ${(r.stderr || r.stdout || String(r.error)).trim().split("\n").slice(-6).join("\n  ")}`);
}

/** The link changes in one step: there is no moment without a "current". */
function pointTo(base, version) {
  const next = join(base, ".next");
  rmSync(next, { force: true });
  symlinkSync(join("releases", version), next);
  renameSync(next, join(base, "current"));
}

async function healthy(set, version) {
  let last = "no answer";
  for (const end = Date.now() + set.seconds * 1000; Date.now() < end; await wait(100)) {
    try {
      const r = await fetch(set.health, { signal: AbortSignal.timeout(2000) }), said = await r.json();
      if (r.status === 200 && said.version === version) return "";
      last = `status ${r.status}, version ${said.version}`;
    } catch (e) { last = e.cause?.code ?? e.message; }
  }
  return `${set.health} did not say version ${version} within ${set.seconds} s (${last})`;
}

async function switchTo(base, set, version) {
  pointTo(base, version);
  try { run(set.restart, base, "restart"); } catch (e) { return e.message; }
  return healthy(set, version);
}

async function locked(base, work) {
  const lock = join(base, ".lock");
  if (!existsSync(base)) throw new Error(`there is no folder ${base}`);
  try { mkdirSync(lock); } catch { throw new Error(`somebody else is releasing right now (if not: remove the folder ${lock})`); }
  try { return await work(); } finally { rmSync(lock, { recursive: true, force: true }); }
}

const shortWord = (version) => { if (!/^\w[\w.-]{0,63}$/.test(version ?? "")) throw new Error("the version must be a short word, best the commit: git rev-parse --short HEAD"); };

export const ship = (base, from, version) => locked(base, async () => {
  shortWord(version);
  const set = settings(base), folder = join(base, "releases", version), before = running(base);
  if (existsSync(folder)) throw new Error(`version ${version} is here already: node release.mjs back ${base} ${version}`);
  try {
    cpSync(resolve(from), folder, { recursive: true, verbatimSymlinks: true });
    writeFileSync(join(folder, "VERSION"), version + "\n");
    run(set.check, folder, "check");
    run(set.migrate, folder, "database step");                                    // only steps that the old version can live with
  } catch (e) { rmSync(folder, { recursive: true, force: true }); throw new Error(`${e.message}\nNothing was switched, ${before ?? "nothing"} is still running.`); }
  const wrong = await switchTo(base, set, version);
  if (wrong) {
    write(base, "failed", version);
    const alsoWrong = before && await switchTo(base, set, before);
    throw new Error(`${wrong}\n${!before ? "There is no older version to go back to." : alsoWrong ? `GOING BACK FAILED TOO: ${alsoWrong}` : `Went back to ${before}, it is running.`}`);
  }
  write(base, "shipped", version);
  const ran = story(base).filter((l) => l.what !== "failed").map((l) => l.version), keep = new Set([version, before, ...[...new Set(ran.reverse())].slice(0, set.keep)]);
  for (const old of readdirSync(join(base, "releases"))) if (!keep.has(old)) rmSync(join(base, "releases", old), { recursive: true });
  return `${version} is running${before ? `, ${before} waits in case` : ""}`;
});

export const back = (base, wanted) => locked(base, async () => {
  if (wanted != null) shortWord(wanted);
  const now = running(base), ran = story(base).filter((l) => l.what !== "failed");
  const came = ran.findLastIndex((l) => l.what === "shipped" && l.version === now);      // what ran just before this version came
  const to = wanted ?? ran.slice(0, Math.max(came, 0)).map((l) => l.version).reverse().find((v) => v !== now && existsSync(join(base, "releases", v)));
  if (!to || !existsSync(join(base, "releases", to))) throw new Error(`there is no ${to ?? "older version"} to go back to`);
  const wrong = await switchTo(base, settings(base), to);
  if (wrong) throw new Error(wrong);
  write(base, "back", to);
  return `${to} is running again. ${now} stays in its folder, so that you can look what was wrong.`;
});

const SERVER = `import { createServer } from "node:http";
import { readFileSync } from "node:fs";
const version = readFileSync(new URL("./VERSION", import.meta.url), "utf8").trim();   // read once at the start
const server = createServer((req, res) => {
  res.setHeader("content-type", "application/json");
  if (req.url === "/health") return res.end(JSON.stringify({ version }));
  setTimeout(() => res.end(JSON.stringify({ hello: "HELLO" })), 150);
}).listen(PORT, "127.0.0.1");
process.on("SIGTERM", () => { server.close(() => process.exit(0)); setInterval(() => server.closeIdleConnections(), 100); setTimeout(() => process.exit(1), 10000); });
`;

async function demo(out) {
  const base = join(resolve(out), "server"), bad = [], port = 20_000 + Math.floor(Math.random() * 20_000);
  rmSync(base, { recursive: true, force: true });
  mkdirSync(join(base, "releases"), { recursive: true });
  const app = (name, text) => { const f = join(resolve(out), "built", name); mkdirSync(f, { recursive: true }); writeFileSync(join(f, "server.mjs"), text.replace("PORT", port)); return f; };
  const stand = [process.execPath, fileURLToPath(import.meta.url), "stand-in-for-systemd", base];
  writeFileSync(join(base, "release.json"), JSON.stringify({ health: `http://127.0.0.1:${port}/health`, restart: stand, check: [process.execPath, "--check", "server.mjs"], seconds: 3, keep: 2 }, null, 2));
  const check = (right, what) => { console.log(`  ${right ? "ok   " : "WRONG"} ${what}`); if (!right) bad.push(what); };
  const hello = async () => (await (await fetch(`http://127.0.0.1:${port}/`)).json()).hello;
  const said = (p) => p.then((t) => "OK " + t, (e) => "NO " + e.message);
  try {
    check((await said(ship(base, app("v1", SERVER.replace("HELLO", "one")), "v1"))).startsWith("OK") && await hello() === "one", "v1 is there");
    const open = hello();                                                          // a request that is under way while v2 comes
    await wait(50);
    check((await said(ship(base, app("v2", SERVER.replace("HELLO", "two")), "v2"))).startsWith("OK") && await hello() === "two", "v2 is there");
    check(await open === "one", "a request that was under way got its answer");
    const typo = await said(ship(base, app("v3", SERVER.replace("createServer(", "createServer((")), "v3"));
    check(/^NO check failed/.test(typo) && await hello() === "two" && !existsSync(join(base, "releases/v3")), "v3 with a typing mistake was never switched on");
    const crash = await said(ship(base, app("v4", "throw new Error('no database');\n" + SERVER), "v4"));
    check(/Went back to v2/.test(crash) && await hello() === "two", "v4 crashes at the start: v2 was back by itself");
    const began = Date.now(), again = await said(back(base)), took = Date.now() - began;
    check(again.startsWith("OK v1") && await hello() === "one", `back to v1 by hand in ${(took / 1000).toFixed(1)} s`);
    check((await said(back(base))).startsWith("NO there is no older"), "no older version: it says so");
    await ship(base, app("v5", SERVER.replace("HELLO", "five")), "v5");
    check((await said(back(base))).startsWith("OK v1"), "back from v5 is v1, not v2, which was sent back before");
    await ship(base, app("v6", SERVER.replace("HELLO", "six")), "v6");
    check(readdirSync(join(base, "releases")).sort().join() === "v1,v6", "only the newest two folders are kept, as asked");
    check((await said(ship(base, app("v6", SERVER), "../v7"))).startsWith("NO the version"), "a version cannot be a path");
  } finally { try { process.kill(Number(readFileSync(join(base, "pid"), "utf8")), "SIGKILL"); } catch { /* gone already */ } }
  console.log(bad.length ? "WRONG" : "OK");
  return bad.length ? 1 : 0;
}

async function standIn(base) {                                                      // what systemd does: stop the old one kindly, start the new one
  const pidFile = join(base, "pid"), old = existsSync(pidFile) ? Number(readFileSync(pidFile, "utf8")) : 0;
  const lives = () => { try { process.kill(old, 0); return !/^\d+ \(.*\) Z/.test(readFileSync(`/proc/${old}/stat`, "utf8")); } catch (e) { return e.code === "ENOENT" && process.platform !== "linux"; } };
  if (old) { try { process.kill(old, "SIGTERM"); } catch { /* it crashed before */ } for (const end = Date.now() + 5000; lives() && Date.now() < end; ) await wait(20); }
  const log = openSync(join(base, "app.log"), "a");
  const child = spawn(process.execPath, ["server.mjs"], { cwd: join(base, "current"), detached: true, stdio: ["ignore", log, log] });
  writeFileSync(pidFile, String(child.pid));
  child.unref();
}

const [what, base, a, b] = process.argv.slice(2);
try {
  if (what === "demo" && base) process.exitCode = await demo(base);
  else if (what === "stand-in-for-systemd") await standIn(base);
  else if (what === "ship" && base && a && b) console.log(await ship(resolve(base), a, b));
  else if (what === "back" && base) console.log(await back(resolve(base), a));
  else if (what === "list" && base) for (const l of story(resolve(base))) console.log(l.time, l.what.padEnd(8), l.version, l.version === running(resolve(base)) ? "<- running" : "");
  else { console.log("say: demo OUT_FOLDER | ship BASE BUILT_APP VERSION | back BASE [VERSION] | list BASE"); process.exitCode = 2; }
} catch (e) { console.error(e.message); process.exitCode = 1; }
