// Can your tests fail? Breaks one line of a COPY of the project on purpose, runs the tests and says which breaks nobody noticed.
//   node scripts/can-it-fail.mjs demo OUT_FOLDER                 the example app, its five tests, a database of its own, five breaks
//   node scripts/can-it-fail.mjs run PROJECT BREAKS.json OUT_FOLDER   your project (it is never changed; node_modules is linked, not copied)
// BREAKS.json: { "test": ["npm", "test"], "breaks": [{ "name", "file", "find", "put", "seenBy" }] }
//   find: a text that stands exactly once in the file. seenBy: a part of the name of the test that must go red (may be left out).
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, lstatSync, mkdirSync, readFileSync, realpathSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { basename, dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { startPostgres } from "./pg-here.mjs";

const LEFT_OUT = new Set(["node_modules", ".git", ".next", "dist", "build", "coverage"]);

function tests(folder, command, env) {
  const began = Date.now();
  const r = spawnSync(command[0], command.slice(1), { cwd: folder, encoding: "utf8", timeout: 300_000, maxBuffer: 1e8,
    env: { ...process.env, ...env, NODE_TEST_CONTEXT: undefined, FORCE_COLOR: "0", CI: "1" } });
  const text = ((r.stdout ?? "") + (r.stderr ?? "")).replace(/\x1b\[[\d;]*m/g, "");                    // without colours
  const red = [...text.matchAll(/^\s*(?:not ok \d+ - |✖ |✕ |× |FAIL )(.+)$/gm)].map((m) => m[1].replace(/ \([\d.]+ ?m?s\).*$/, "").trim());
  const skipped = [...text.matchAll(/^\s*(?:ok \d+ - |﹣ |↓ )(.+?)(?: \([\d.]+ms\))? # (?:SKIP )?(.*)$/gm)].map((m) => `${m[1]} (${m[2]})`);
  return { green: r.status === 0, red: [...new Set(red)].filter((n) => n !== "failing tests:"), skipped, text, seconds: (Date.now() - began) / 1000 };
}

export function canTheyFail(project, plan, out, env = {}) {
  if (!Array.isArray(plan.test) || !Array.isArray(plan.breaks)) throw new Error('BREAKS.json needs "test": ["npm", "test"] and "breaks": [...]');
  const from = resolve(project), copy = join(resolve(out), "copy");
  if ((copy + sep).startsWith(from + sep)) throw new Error("OUT_FOLDER must stand outside the project");
  rmSync(copy, { recursive: true, force: true });
  mkdirSync(dirname(copy), { recursive: true });
  cpSync(from, copy, { recursive: true, filter: (p) => p === from || (!LEFT_OUT.has(basename(p)) && !lstatSync(p).isSocket()) });
  if (existsSync(join(from, "node_modules"))) symlinkSync(join(from, "node_modules"), join(copy, "node_modules"));

  const first = tests(copy, plan.test, env);
  if (!first.green) rmSync(copy, { recursive: true, force: true });
  if (!first.green) return { problem: "The tests are red before anything is broken. Mend them first.\n" + first.text.slice(-3000), results: [], skipped: [] };
  const results = [];
  for (const b of plan.breaks) {
    const file = join(copy, b.file);
    if (relative(copy, file).startsWith("..")) throw new Error(b.file + " is outside the project");
    const good = readFileSync(file, "utf8"), times = good.split(b.find).length - 1;
    if (times !== 1) { results.push({ ...b, say: "CANNOT TRY", why: `the text to find stands ${times} times in ${b.file}, not once` }); continue; }
    writeFileSync(file, good.replace(b.find, () => b.put));
    const r = tests(copy, plan.test, env);
    writeFileSync(file, good);
    const right = !b.seenBy || r.red.some((n) => n.includes(b.seenBy));
    results.push({ ...b, say: r.green ? "NOBODY NOTICED" : right ? "noticed" : "WRONG TEST RED",
      why: r.green ? "all tests stayed green" : r.red.slice(0, 3).join(" | ") || r.text.trim().split("\n").pop() });
  }
  rmSync(copy, { recursive: true, force: true });                                  // it may hold your .env, so it does not stay
  return { problem: "", results, skipped: first.skipped, seconds: first.seconds };
}

function show({ problem, results, skipped, seconds }) {
  if (problem) { console.log(problem); return false; }
  console.log(`All tests are green without a break, in ${seconds.toFixed(1)} s.`);
  for (const s of skipped) console.log(`  SKIPPED, so not tried: ${s}`);
  for (const r of results) console.log(`  ${r.say.padEnd(15)} ${r.name}: ${r.why}`);
  const missed = results.filter((r) => r.say !== "noticed").length;
  console.log(missed ? `${missed} of ${results.length} breaks were not noticed as they should: write or mend that test.` : `All ${results.length} breaks were noticed.`);
  return !missed;
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [what, a, b, c] = process.argv.slice(2);
  let ok = false;
  if (what === "run" && a && b && c) {
    try { ok = show(canTheyFail(a, JSON.parse(readFileSync(b, "utf8")), c)); } catch (e) { console.error("Cannot start: " + e.message); process.exit(2); }
  }
  else if (what === "demo" && a) {
    const example = join(dirname(fileURLToPath(import.meta.url)), "example"), shed = join(resolve(a), "borrow-shed");
    rmSync(shed, { recursive: true, force: true });
    cpSync(example, shed, { recursive: true });
    const pg = await startPostgres(join(a, "pg"));
    try {
      const root = spawnSync("npm", ["root", "-g"], { encoding: "utf8" }).stdout?.trim();            // finds a playwright installed for all
      const env = { ...pg.env, TEST_DATABASE_URL: pg.url("postgres"), NODE_PATH: root, PICTURE: join(resolve(a), "phone-390.png") };
      const plan = JSON.parse(readFileSync(join(shed, "breaks.json"), "utf8"));
      const all = canTheyFail(shed, plan, a, env), browser = !all.skipped?.some((s) => s.includes("playwright"));
      if (!browser) all.results = all.results.filter((r) => r.seenBy !== "on his phone");            // it could not be tried here
      ok = show(all);
      console.log("\nThe same breaks, when only the test of the rule is left:");
      const few = canTheyFail(shed, { test: ["node", "--test", "tests/rules.test.mjs"], breaks: plan.breaks.slice(0, 4) }, a, env);
      show(few);
      const said = few.results.map((r) => r.say).join();
      ok &&= said === "noticed,noticed,NOBODY NOTICED,NOBODY NOTICED";
      const left = pg.sql("select count(*) from pg_database where datname like 'test\\_%'");
      if (left !== "0") { console.log(`WRONG: ${left} test databases were left behind`); ok = false; }
    } finally { await pg.stop(); }
    console.log(ok ? "\nOK" : "\nWRONG");
  } else { console.log("say: demo OUT_FOLDER   or   run PROJECT BREAKS.json OUT_FOLDER"); process.exit(2); }
  process.exit(ok ? 0 : 1);
}
