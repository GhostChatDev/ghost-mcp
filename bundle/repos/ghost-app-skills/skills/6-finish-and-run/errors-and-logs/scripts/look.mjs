// The first look when something is broken, and the alarm, from a file of JSON lines (see logger.mjs).
//   node scripts/look.mjs demo OUT_FOLDER                 two hours of made-up lines with a bad version in them, looked at and checked
//   node scripts/look.mjs look app.log [MINUTES]          what broke, since when, since which version, for how many people (default: last 60)
//   node scripts/look.mjs one app.log R4JC-UUXD           everything about one request
//   node scripts/look.mjs alarm app.log ["loan made"]     says ALARM and ends with 1 when somebody must look now; "loan made": the line that must keep coming
// "-" instead of app.log reads what is sent in:  journalctl -u shed -o cat --since -2h | node scripts/look.mjs look - 120
import { createReadStream, mkdirSync, writeFileSync } from "node:fs";
import { createInterface } from "node:readline";

const MIN = 60_000;
export const RULES = { window: 5, share: 0.02, least: 5, silent: 5, quiet: 30, normal: 10 };      // minutes, part of all requests, errors, minutes, minutes, lines

async function read(file) {
  const lines = []; let odd = 0;
  // control signs are taken out: a text from outside must not play tricks with your terminal
  for await (const text of createInterface({ input: file === "-" ? process.stdin : createReadStream(file) })) {
    try { const l = JSON.parse(text.replace(/\\u00[01]./gi, " ")); l.at = Date.parse(l.time); if (l.at) lines.push(l); else odd++; } catch { if (text.trim()) odd++; }
  }
  return { lines: lines.sort((a, b) => a.at - b.at), odd };
}
const clock = (ms) => new Date(ms).toISOString().slice(11, 16);
const people = (ls) => new Set(ls.map((l) => l.userId).filter((u) => u != null)).size;
const isRequest = (l) => l.what === "request";
const count = (ls, by) => { const m = new Map(); for (const l of ls) { const k = by(l); if (!m.has(k)) m.set(k, []); m.get(k).push(l); } return [...m].sort((a, b) => b[1].length - a[1].length); };
// the same mistake with other numbers in it is one mistake
const same = (l) => { const e = l.error ?? {}, root = e.cause ?? e;
  return `${e.kind ?? l.what}: ${e.message ?? ""}`.replace(/\d+/g, "N").slice(0, 110) + (root.code ? ` [${root.code}]` : "") + (e.at?.[0] ? `\n      at ${e.at[0].replace(/^.*\/(?=[^/]+$)/, "").replace(/\)$/, "")}` : ""); };

export function look(all, minutes = 60, now = Date.now()) {
  const lines = all.filter((l) => l.at > now - minutes * MIN && l.at <= now), requests = lines.filter(isRequest), failed = requests.filter((l) => l.status >= 500), say = [];
  say.push(`Last ${minutes} minutes: ${requests.length} requests, ${failed.length} failed (${(100 * failed.length / (requests.length || 1)).toFixed(1)} %), ${people(failed)} of ${people(requests)} people hit.`);
  const errors = lines.filter((l) => l.level === "error" && !isRequest(l));
  say.push("", "What broke, most often first:");
  for (const [what, ls] of count(errors, same).slice(0, 5)) {
    const first = all.find((l) => l.level === "error" && !isRequest(l) && same(l) === what);
    say.push(`  ${ls.length} times, ${people(ls)} people, first ${clock(first.at)} UTC in version ${first.version}, look at ${ls.at(-1).requestId}`, `      ${what}`);
  }
  if (!errors.length) say.push("  nothing was written as an error");
  say.push("", "Failed by version (a jump after a new version: go back first, then search):");
  for (const [v, ls] of count(requests, (l) => l.version ?? "?").sort((a, b) => a[1][0].at - b[1][0].at)) {
    const f = ls.filter((l) => l.status >= 500).length;
    say.push(`  ${String(v).padEnd(10)} from ${clock(ls[0].at)}  ${String(ls.length).padStart(6)} requests  ${(100 * f / ls.length).toFixed(1).padStart(5)} % failed`);
  }
  say.push("", "Slow ways (95 of 100 requests were faster than this):");
  const way = (l) => `${l.method} ${String(l.path ?? "?").replace(/\/\d+(?=\/|$)|\/[0-9a-f-]{36}/g, "/:id")}`;
  const slow = count(requests, way).filter(([, ls]) => ls.length >= 5).map(([k, ls]) => [k, ls.map((l) => l.ms).sort((a, b) => a - b)[Math.ceil(ls.length * 0.95) - 1], ls.length]);
  for (const [k, ms, n] of slow.sort((a, b) => b[1] - a[1]).slice(0, 4)) say.push(`  ${String(ms).padStart(6)} ms  ${k}  (${n})`);
  return say.join("\n");
}

export function alarms(all, event, now = Date.now(), r = RULES) {
  const from = (m) => all.filter((l) => l.at > now - m * MIN && l.at <= now), found = [];
  if (!from(r.silent).length) found.push(`no line at all for ${r.silent} minutes: is the app running, does the log arrive?`);
  const req = from(r.window).filter(isRequest), failed = req.filter((l) => l.status >= 500);
  if (failed.length >= r.least && failed.length / req.length >= r.share) found.push(`${failed.length} of ${req.length} requests failed in ${r.window} minutes (${people(failed)} people): node scripts/look.mjs look`);
  if (event) {
    const before = all.filter((l) => l.what === event && l.at > now - 2 * r.quiet * MIN && l.at <= now - r.quiet * MIN).length;
    if (before >= r.normal && !from(r.quiet).some((l) => l.what === event)) found.push(`"${event}" did not happen for ${r.quiet} minutes, ${before} times in the ${r.quiet} minutes before: try it yourself as a person`);
  }
  return found;
}

function story(now) {                                                     // the demo: a bad version comes 30 minutes before the end
  let seed = 7; const chance = () => (seed = (seed * 48271) % 2147483647) / 2147483647, lines = [];
  for (let at = now - 120 * MIN; at < now - 1000; at += 1500 + chance() * 3000) {
    const bad = at > now - 30 * MIN, version = bad ? "b71e0c4" : "3f9c2a1", requestId = "R" + lines.length, userId = 1 + Math.floor(chance() * 60);
    const borrow = chance() < 0.12, line = (what, level, more, plus = 0) => lines.push({ time: new Date(at + plus).toISOString(), level, what, version, requestId, userId, ...more });
    const crash = bad && borrow, ms = borrow ? 300 + chance() * 500 : 10 + chance() * 60;
    if (crash) line("crash", "error", { error: { kind: "TypeError", message: `cannot read due of undefined, tool ${Math.floor(chance() * 900)}`, at: ["borrow (/app/loans.mjs:42:17)"] } });
    else if (borrow) line("loan made", "info", {});
    line("request", crash ? "error" : "info", { method: borrow ? "POST" : "GET", path: borrow ? `/api/tools/${Math.floor(chance() * 900)}/borrow` : "/tools", status: crash ? 500 : 200, ms: Math.round(ms) }, 1);
  }
  return lines;
}

const [what, file, third] = process.argv.slice(2), isMain = process.argv[1]?.endsWith("look.mjs");
if (isMain && what === "demo" && file) {
  mkdirSync(file, { recursive: true });
  const now = Date.now(), path = `${file}/two-hours.log`;
  writeFileSync(path, story(now).map((l) => JSON.stringify(l)).join("\n") + "\nthis line is not JSON\n");
  const { lines, odd } = await read(path), text = look(lines, 60, now), rings = alarms(lines, "loan made", now);
  console.log(text + "\n\nAlarms now:\n  " + rings.join("\n  "));
  const good = lines.filter((l) => l.version === "3f9c2a1"), calm = alarms(good, "loan made", now - 31 * MIN), silent = alarms(lines, "", now + 10 * MIN);
  const checks = [[odd === 1, "a line that is not JSON is counted, not fatal"], [/TypeError: cannot read due of undefined, tool N\n      at loans\.mjs:42:17/.test(text), "one mistake, not fifty"],
    [/first \d\d:\d\d UTC in version b71e0c4/.test(text), "says since which version"], [/3f9c2a1.*  0\.0 % failed/.test(text) && /ms  POST \/api\/tools\/:id\/borrow/.test(text), "old version clean, slow way named"],
    [rings.length === 2 && rings[1].includes("loan made"), "two alarms in the bad half hour"], [calm.length === 0, "no alarm before it"], [silent.length === 1 && silent[0].startsWith("no line"), "silence is an alarm too"]];
  console.log(); for (const [ok, name] of checks) console.log(`  ${ok ? "ok   " : "WRONG"} ${name}`);
  process.exitCode = checks.every(([ok]) => ok) ? 0 : 1;
} else if (isMain && file && ["look", "one", "alarm"].includes(what)) {
  const { lines, odd } = await read(file).catch((e) => { console.error(`cannot read ${file}: ${e.code ?? e.message}`); process.exit(2); });
  if (odd) console.log(`(not readable as JSON: ${odd})`);
  if (what === "look") console.log(look(lines, Number(third) || 60));
  if (what === "one") { const found = lines.filter((l) => l.requestId === third); for (const l of found) console.log(JSON.stringify(l, null, 2)); if (!found.length) { console.log(`no line with the number ${third}`); process.exitCode = 1; } }
  if (what === "alarm") { const found = alarms(lines, third); console.log(found.map((f) => "ALARM: " + f).join("\n") || "quiet"); process.exitCode = found.length ? 1 : 0; }
} else if (isMain) { console.log("say: demo OUT_FOLDER | look FILE [MINUTES] | one FILE NUMBER | alarm FILE [WHAT MUST KEEP COMING]"); process.exitCode = 2; }
