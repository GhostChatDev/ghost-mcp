#!/usr/bin/env node
// Asks one address many times and counts what came back. For "only sometimes", "slow at busy times" and "memory grows".
//   node scripts/knock.mjs demo OUT_FOLDER                         a small server that fails now and then, and what is seen
//   node scripts/knock.mjs ask URL [--times 200] [--at-once 10] [--wait 5000] [--pid 1234]
// It only reads (GET). Use it on your own computer or a test copy; on the live app only with a yes, and then --times 20 --at-once 1.
// --pid shows how much memory that program holds before and after (Linux and macOS).
import { createServer } from "node:http";
import { mkdirSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

export async function knock(url, { times = 200, atOnce = 10, wait = 5000 } = {}) {
  const seen = []; let next = 0;
  await Promise.all(Array.from({ length: Math.min(atOnce, times) }, async () => {
    while (next < times) {
      const number = ++next, from = performance.now();
      let status, body = "", id = "";
      try {
        const r = await fetch(url, { signal: AbortSignal.timeout(wait), redirect: "manual", headers: { "x-request-id": `knock-${number}` } });
        status = r.status; id = r.headers.get("x-request-id") || ""; body = await r.text();
      } catch (e) { status = e.name === "TimeoutError" ? `no answer in ${wait} ms` : (e.cause?.code || e.message); }
      seen.push({ number, status, id, body, ms: performance.now() - from });
    }
  }));
  const kinds = new Map();
  for (const s of seen) {
    const key = `${s.status} ${createHash("sha1").update(s.body).digest("hex").slice(0, 6)}`;
    if (!kinds.has(key)) kinds.set(key, { status: s.status, count: 0, first: s.number, id: s.id, example: s.body.replace(/\s+/g, " ").slice(0, 100) });
    kinds.get(key).count++;
  }
  const ms = seen.map((s) => s.ms).sort((a, b) => a - b), at = (part) => Math.round(ms[Math.min(ms.length - 1, Math.floor(ms.length * part))]);
  return { asked: seen.length, half: at(.5), slowest20th: at(.95), slowest: at(1), kinds: [...kinds.values()].sort((a, b) => b.count - a.count) };
}

export const memory = (pid) => Math.round(Number(execFileSync("ps", ["-o", "rss=", "-p", String(pid)], { encoding: "utf8" })) / 1024);

function tell(r) {
  console.log(`${r.asked} asked. Half were done in ${r.half} ms, 95 of 100 in ${r.slowest20th} ms, the slowest took ${r.slowest} ms.`);
  console.log(`${r.kinds.length} different answers:`);
  for (const k of r.kinds.slice(0, 12)) console.log(`  ${String(k.count).padStart(5)} x ${k.status}, first at number ${k.first}${k.id ? `, request id ${k.id}` : ""}: ${k.example}`);
  if (r.kinds.length > 12) console.log(`  ... and ${r.kinds.length - 12} more. A clock or a random number in the page makes every answer different; look at the status then.`);
}

if (import.meta.url === pathToFileURL(process.argv[1] || "").href) {
  const [what, where, ...more] = process.argv.slice(2);
  const option = (name, or) => { const i = more.indexOf(`--${name}`); return i < 0 ? or : Number(more[i + 1]); };
  const no = (words) => { console.error(words); process.exit(2); };
  if (what === "ask" && where) {
    if (!/^https?:\/\//.test(where) || !URL.canParse(where)) no(`${where} is not an address. It begins with http:// or https://`);
    for (const name of ["times", "at-once", "wait", "pid"]) if (more.includes(`--${name}`) && !(Number.isInteger(option(name)) && option(name) > 0)) no(`--${name} needs a whole number above 0`);
    const pid = option("pid", 0); let before = 0;
    if (pid) try { before = memory(pid); } catch { no(`no program with the number ${pid} runs here, or "ps" is missing`); }
    const r = await knock(where, { times: option("times", 200), atOnce: option("at-once", 10), wait: option("wait", 5000) });
    tell(r);
    if (pid) try { console.log(`memory of ${pid}: ${before} MB before, ${memory(pid)} MB after. Do it three times: a first rise is normal, a rise every time is not.`); }
    catch { console.log(`program ${pid} has ended while it was asked: read its last log lines`); process.exit(1); }
    process.exit(r.kinds.every((k) => k.status < 400) ? 0 : 1);
  }
  if (what !== "demo" || !where) { console.error("node scripts/knock.mjs demo OUT_FOLDER\nnode scripts/knock.mjs ask URL [--times 200] [--at-once 10] [--wait 5000] [--pid 1234]"); process.exit(2); }
  // a shop with three desks: when a fourth person comes at the same moment, it says 500
  let busy = 0;
  const server = createServer(async (q, a) => {
    a.setHeader("x-request-id", q.headers["x-request-id"] || "");
    if (++busy > 3) { busy--; a.statusCode = 500; return a.end("no desk free"); }
    await new Promise((yes) => setTimeout(yes, 15)); busy--; a.end("your basket: 2 cups");
  });
  await new Promise((yes) => server.listen(0, "127.0.0.1", yes));
  const url = `http://127.0.0.1:${server.address().port}/`;
  const alone = await knock(url, { times: 40, atOnce: 1 }), together = await knock(url, { times: 80, atOnce: 8 });
  server.close();
  console.log("One after the other:"); tell(alone); console.log("\nEight at the same time:"); tell(together);
  mkdirSync(resolve(where), { recursive: true });
  writeFileSync(join(resolve(where), "knock.json"), JSON.stringify({ alone, together }, null, 1));
  const failed = together.kinds.find((k) => k.status === 500);
  const ok = alone.kinds.length === 1 && alone.kinds[0].status === 200 && failed?.count > 0 && failed.id.startsWith("knock-");
  console.log(ok ? "\nOK: it never fails alone and fails when many come. That is how a fault of the kind \"only sometimes\" is made to show itself." : "\nWRONG");
  process.exit(ok ? 0 : 1);
}
