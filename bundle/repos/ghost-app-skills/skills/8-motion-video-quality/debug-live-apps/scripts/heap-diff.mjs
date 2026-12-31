#!/usr/bin/env node
// Memory grows: which kind of thing became more? Compares two heap snapshots of a Node program, without a browser.
//   node scripts/heap-diff.mjs demo OUT_FOLDER
//   node scripts/heap-diff.mjs compare FIRST.heapsnapshot SECOND.heapsnapshot
// How to get the two files: start the app (a test copy) with   node --heapsnapshot-signal=SIGUSR2 server.mjs
// warm it up with knock.mjs, kill -USR2 PID, knock 3000 times more, kill -USR2 PID. The files land in the app's working folder.
// A snapshot holds everything the program had in memory, passwords and people's data too: never send it to anybody, delete it after.
// The program stands still while it writes and needs about twice its memory: not on the live app without a yes.
import { mkdirSync, readFileSync, rmSync } from "node:fs";
import { writeHeapSnapshot } from "node:v8";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

function count(file) {
  let read; try { read = JSON.parse(readFileSync(file, "utf8")); } catch (e) { read = { why: e.code === "ENOENT" ? "no such file" : "it is not whole: wait until the program has finished writing it" }; }
  if (!read.snapshot?.meta || !read.nodes) { console.error(`${file} is not a heap snapshot${read.why ? `: ${read.why}` : ""}`); process.exit(2); }
  const { snapshot: { meta }, nodes, strings } = read;
  const f = meta.node_fields, wide = f.length, type = f.indexOf("type"), name = f.indexOf("name"), size = f.indexOf("self_size"), types = meta.node_types[type];
  const kinds = new Map(); let total = 0;
  for (let i = 0; i < nodes.length; i += wide) {
    const t = types[nodes[i + type]], bytes = nodes[i + size];
    // things made with a class keep their name; text, numbers and the engine's own things are counted by kind only
    const key = t === "object" || t === "closure" ? `${t === "closure" ? "function" : "object"} ${strings[nodes[i + name]].slice(0, 60) || "(no name)"}` : `(${t})`;
    const k = kinds.get(key) || { count: 0, bytes: 0 };
    k.count++; k.bytes += bytes; total += bytes; kinds.set(key, k);
  }
  return { kinds, total };
}

export function compare(first, second) {
  const a = count(first), b = count(second), grew = [];
  for (const [key, k] of b.kinds) {
    const was = a.kinds.get(key) || { count: 0, bytes: 0 };
    if (k.count > was.count) grew.push({ what: key, was: was.count, is: k.count, more: k.count - was.count, kb: Math.round((k.bytes - was.bytes) / 1024) });
  }
  const own = (g) => !g.what.startsWith("(");
  return { grownMb: +((b.total - a.total) / 1048576).toFixed(2), things: grew.filter(own).sort((x, y) => y.more - x.more).slice(0, 12), inside: grew.filter((g) => !own(g)).sort((x, y) => y.kb - x.kb).slice(0, 3) };
}

export function tell(r) {
  console.log(`The second one holds ${r.grownMb} MB more. What became more (look for names from your own code, the rest hangs on them):`);
  for (const g of [...r.things, ...r.inside]) console.log(`  ${String(g.was).padStart(8)} -> ${String(g.is).padStart(8)}  ${g.what}${Math.abs(g.kb) > 9 ? `, ${g.kb} KB more` : ""}`);
}

if (import.meta.url === pathToFileURL(process.argv[1] || "").href) {
  const [what, one, two] = process.argv.slice(2);
  if (what === "compare" && two) { tell(compare(one, two)); process.exit(0); }
  if (what !== "demo" || !one) { console.error("node scripts/heap-diff.mjs demo OUT_FOLDER\nnode scripts/heap-diff.mjs compare FIRST SECOND"); process.exit(2); }
  mkdirSync(resolve(one), { recursive: true });
  class Basket { constructor(n) { this.number = n; this.lines = [`cup ${n}`]; } }
  const kept = [], a = join(resolve(one), "first.heapsnapshot"), b = join(resolve(one), "second.heapsnapshot");
  writeHeapSnapshot(a);
  for (let i = 0; i < 4000; i++) { kept.push(new Basket(i)); new Date(i); } // the baskets stay, the dates are thrown away
  writeHeapSnapshot(b);
  const r = compare(a, b); tell(r);
  rmSync(a); rmSync(b);
  const ok = r.things.some((g) => g.what === "object Basket" && g.more === kept.length) && !r.things.some((g) => g.what === "object Date" && g.more > 100);
  console.log(ok ? "OK: the 4000 baskets that nobody lets go are named, the dates that were let go are not" : "WRONG");
  process.exit(ok ? 0 : 1);
}
