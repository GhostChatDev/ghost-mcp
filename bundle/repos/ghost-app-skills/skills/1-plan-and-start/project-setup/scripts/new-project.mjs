// Makes a small tidy project: TypeScript that Node runs as it is, one command to run, one to check. Node 22.18 or newer.
//   node new-project.mjs demo OUT_FOLDER       makes OUT_FOLDER/bike-desk and proves that its check finds planted faults
//   node new-project.mjs OUT_FOLDER my-app     makes OUT_FOLDER/my-app (a new folder); nothing is installed
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

const files = (name) => ({
  "package.json": JSON.stringify({
    name, version: "0.1.0", private: true, type: "module", engines: { node: ">=22.18" },
    scripts: {
      dev: "node --watch --env-file-if-exists=.env src/server.ts",
      start: "node --env-file-if-exists=.env src/server.ts",
      test: 'node --test "test/**/*.test.ts"',
      tidy: "biome check --write .",
      check: "node scripts/check.mjs",
    },
    devDependencies: { "@biomejs/biome": "2.6.12", "@types/node": "^22.0.0", typescript: "7.1.2" },
  }, null, 2) + "\n",
  "tsconfig.json": JSON.stringify({
    compilerOptions: {
      target: "es2024", module: "nodenext", types: ["node"], strict: true, noUncheckedIndexedAccess: true, noEmit: true,
      erasableSyntaxOnly: true, verbatimModuleSyntax: true, allowImportingTsExtensions: true, skipLibCheck: true,
    },
    include: ["src", "test"],
  }, null, 2) + "\n",
  "biome.json": `{
  "formatter": { "indentStyle": "space", "lineWidth": 120 },
  "linter": { "rules": { "style": { "useTemplate": "off" } } },
  "files": { "includes": ["src/**", "test/**", "scripts/**"] }
}
`,
  ".gitignore": "node_modules/\ndist/\ncoverage/\n*.log\n.DS_Store\n\n# keys stay on this computer, the example goes along\n.env\n.env.*\n!.env.example\n",
  ".env.example": "# Copy to .env and fill in. Real keys go only into .env, never into this file.\nPORT=3000\nSHOP_NAME=My shop\n",
  "README.md": `# ${name}

Shows the next free days of a small shop.

## Run it

Needs Node 22.18 or newer.

    npm install
    cp .env.example .env
    npm run dev

Then open http://localhost:3000

## Before every save

    npm run check

It looks for keys in the code, checks the types and the tidiness, and runs the tests. Red means: not saved.

## Where things are

| Folder | What |
|---|---|
| src/ | the app. One file, one job. server.ts only starts it |
| test/ | tests, one file for each file in src |
| scripts/ | small tools for this project |
`,
  "AGENTS.md": `# Rules for work on ${name}

- \`npm run check\` must be green before you say that something is done.
- A new setting: read it in src/config.ts, add its name to .env.example. Never write a key into code, a test or a message.
- Rules of the app (dates, prices, who may do what) are plain functions in src/ with a test. server.ts holds none.
- A new package needs a reason in one line in the pull request. Look first whether Node can do it.
- Small steps: one change, check, save.
`,
  "src/config.ts": `export type Config = { port: number; shopName: string };

/** Reads all settings in one place and says at the start which one is missing, by name and never by value. */
export function readConfig(env: NodeJS.ProcessEnv): Config {
  const missing = ["PORT", "SHOP_NAME"].filter((name) => !env[name]);
  if (missing.length) throw new Error("Missing in .env: " + missing.join(", ") + ". See .env.example");
  const port = Number(env.PORT);
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("PORT must be a number from 1 to 65535");
  return { port, shopName: String(env.SHOP_NAME) };
}
`,
  "src/free-days.ts": `/** The next free days after \`from\` (both as 2026-05-29). The shop is closed on Sundays. */
export function freeDays(from: string, taken: string[], count: number): string[] {
  const days: string[] = [];
  const day = new Date(from + "T00:00:00Z");
  if (Number.isNaN(day.getTime())) throw new Error("Not a date: " + from);
  for (let i = 0; i < 366 && days.length < count; i++) {
    day.setUTCDate(day.getUTCDate() + 1);
    const text = day.toISOString().slice(0, 10);
    if (day.getUTCDay() !== 0 && !taken.includes(text)) days.push(text);
  }
  return days;
}
`,
  "src/app.ts": `import { createServer, type Server } from "node:http";
import { freeDays } from "./free-days.ts";

const words = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
const safe = (text: string) => text.replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");

/** Makes the server but does not start it, so that a test can use it too. */
export function makeApp(shopName: string, today = () => new Date().toISOString().slice(0, 10)): Server {
  return createServer((req, res) => {
    const path = (req.url ?? "/").split("?")[0]; // not new URL(): it throws on "//", and one such request would end the server
    if (path === "/health") return void res.writeHead(200, { "content-type": "application/json" }).end('{"ok":true}');
    if (path !== "/") return void res.writeHead(404, { "content-type": "text/plain" }).end("This page is not here");
    const list = freeDays(today(), [], 5).map((day) => "<li>" + words.format(new Date(day)) + "</li>");
    const head =
      '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">';
    const look = "<style>body{font:18px/1.6 system-ui;max-width:34rem;margin:3rem auto;padding:0 1rem}</style>";
    const body = "<h1>" + safe(shopName) + "</h1><p>Our next free days:</p><ul>" + list.join("") + "</ul>";
    res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
    res.end(head + "<title>" + safe(shopName) + "</title>" + look + body + "</html>");
  });
}
`,
  "src/server.ts": `import { makeApp } from "./app.ts";
import { readConfig } from "./config.ts";

const config = readConfig(process.env);
makeApp(config.shopName).listen(config.port, () => console.log("Open http://localhost:" + config.port));
`,
  "test/app.test.ts": `import assert from "node:assert/strict";
import type { AddressInfo } from "node:net";
import { test } from "node:test";
import { makeApp } from "../src/app.ts";
import { readConfig } from "../src/config.ts";
import { freeDays } from "../src/free-days.ts";

test("free days skip Sundays and taken days", () => {
  // 29 May 2026 is a Friday
  assert.deepEqual(freeDays("2026-05-29", ["2026-06-01"], 3), ["2026-05-30", "2026-06-02", "2026-06-03"]);
});

test("a missing setting is named", () => {
  assert.throws(() => readConfig({ PORT: "3000" }), /SHOP_NAME/);
});

test("the page shows five days and keeps a strange name harmless", async () => {
  const app = makeApp("<b>Ann & Co", () => "2026-05-29").listen(0);
  try {
    const page = await fetch("http://localhost:" + (app.address() as AddressInfo).port);
    const text = await page.text();
    assert.equal(page.status, 200);
    assert.equal(text.match(/<li>/g)?.length, 5);
    assert.ok(text.includes("<li>Saturday 30 May</li>"));
    assert.ok(!text.includes("<b>Ann"));
    const odd = await fetch("http://localhost:" + (app.address() as AddressInfo).port + "//");
    assert.equal(odd.status, 404); // a strange address gets an answer and does not end the server
  } finally {
    app.close();
  }
});
`,
  "scripts/check.mjs": `// One command for everything: npm run check. Exit 1 when one part is red.
// node scripts/check.mjs --without-packages leaves out types and tidiness, for a computer without the network.
import { spawnSync } from "node:child_process";
import { existsSync, globSync, readFileSync, statSync } from "node:fs";

const light = process.argv.includes("--without-packages");
let red = 0;
const say = (ok, name, more = "") => {
  if (!ok) red++;
  console.log((ok ? "ok   " : "RED  ") + name + (more ? "\\n" + more : ""));
};
const run = (name, args) => {
  const r = spawnSync(process.execPath, args, { encoding: "utf8" });
  say(r.status === 0, name, r.status === 0 ? "" : (r.stdout + r.stderr).trim().slice(-3000));
};

const all = globSync([
  "*.{json,md,ts,mjs,js,yml,yaml}",
  ".env.example",
  "{src,test,scripts,app,lib,public}/**/*",
]).filter((f) => f !== "package-lock.json" && statSync(f).isFile());
const KEYS =
  /[sr]k_live_\\w{10,}|whsec_\\w{20,}|sk-[\\w-]{30,}|AKIA[A-Z0-9]{16}|gh[pousr]_\\w{30,}|github_pat_\\w{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|:\\/\\/\\w+:[^@\\s"'\\x60]{6,}@/;
const leaks = all.filter((f) => KEYS.test(readFileSync(f, "utf8")));
say(!leaks.length, "no keys in the files", leaks.length ? "looks like a key in: " + leaks.join(", ") : "");

const example = existsSync(".env.example") ? readFileSync(".env.example", "utf8") : "";
const code = all.filter((f) => f.startsWith("src")).map((f) => readFileSync(f, "utf8"));
const used = new Set(code.flatMap((t) => [...t.matchAll(/\\benv\\.([A-Z][A-Z0-9_]*)/g)].map((m) => m[1])));
const untold = [...used].filter((name) => !new RegExp("^" + name + "=", "m").test(example));
say(!untold.length, "every setting is in .env.example", untold.join(", "));

for (const [name, file, ...args] of [
  ["types", "node_modules/typescript/bin/tsc", "--noEmit"],
  ["tidy", "node_modules/@biomejs/biome/bin/biome", "check", "."],
]) {
  if (light) console.log("left out: " + name);
  else if (existsSync(file)) run(name, [file, ...args]);
  else say(false, name, "not installed, run: npm install");
}
run("tests", ["--test", "test/**/*.test.ts"]);
console.log(red ? red + " red" : light ? "green, but types and tidiness were left out" : "all green");
process.exit(red ? 1 : 0);
`,
});

function make(dir, name) {
  for (const [f, text] of Object.entries(files(name))) {
    mkdirSync(dirname(join(dir, f)), { recursive: true });
    writeFileSync(join(dir, f), text);
  }
}

async function demo(out) {
  const dir = join(resolve(out), "bike-desk"), wrong = [];
  if (existsSync(dir)) { console.log(`${dir} is there already, give an empty folder. Nothing was written`); return 2; }
  make(dir, "bike-desk");
  const check = () => spawnSync(process.execPath, ["scripts/check.mjs", "--without-packages"], { cwd: dir, encoding: "utf8" });
  const expect = (what, code, words) => {
    const r = check(), ok = r.status === code && r.stdout.includes(words);
    console.log(`${ok ? "OK" : "WRONG"}: ${what}: ${code ? "red" : "green"} wanted, ${r.status ? "red" : "green"} seen`);
    if (!ok) wrong.push(`${what}\n${r.stdout}${r.stderr}`);
  };
  expect("fresh project", 0, "green");
  const plant = (what, file, from, to, words) => {
    const p = join(dir, file), old = readFileSync(p, "utf8");
    if (!old.includes(from)) return void wrong.push(`${what}: could not plant it`);
    writeFileSync(p, old.replace(from, () => to));
    try { expect(what, 1, words); } finally { writeFileSync(p, old); }
  };
  plant("open on Sundays", "src/free-days.ts", "day.getUTCDay() !== 0 && ", "", "RED  tests");
  plant("a key in the code", "src/server.ts", "const config", `const key = "${"sk_" + "live_" + "x".repeat(24)}";\nconst config`, "RED  no keys");
  plant("a setting nobody knows", "src/server.ts", "const config", "process.env.MAIL_FROM;\nconst config", "MAIL_FROM");
  expect("all put back", 0, "green");
  // the real server: without settings it must stop and name them, with settings it must answer
  const env = { ...process.env }; delete env.PORT; delete env.SHOP_NAME;
  const without = spawnSync(process.execPath, ["src/server.ts"], { cwd: dir, env, encoding: "utf8", timeout: 5000 });
  if (without.status === 0 || !without.stderr.includes("Missing in .env: PORT, SHOP_NAME")) wrong.push("the server started without settings");
  const port = 20000 + (process.pid % 20000);
  const server = spawn(process.execPath, ["src/server.ts"], { cwd: dir, env: { ...env, PORT: String(port), SHOP_NAME: "Demo" }, stdio: "ignore" });
  let answer;
  for (let i = 0; i < 50 && !answer; i++) { await new Promise((r) => setTimeout(r, 100)); answer = await fetch(`http://localhost:${port}/health`).then((r) => r.text(), () => ""); }
  server.kill();
  if (answer !== '{"ok":true}') wrong.push(`the server did not answer: ${answer}`);
  console.log(wrong.length ? `WRONG\n${wrong.join("\n")}` : `OK: ${dir} runs, answers on /health, and its check found 3 of 3 planted faults`);
  return wrong.length ? 1 : 0;
}

const [a, b] = process.argv.slice(2);
if (a === "demo" && b) process.exit(await demo(b));
if (!a || !/^[a-z][a-z0-9-]{0,40}$/.test(b ?? "")) { console.log("node new-project.mjs demo OUT_FOLDER | node new-project.mjs OUT_FOLDER my-app"); process.exit(2); }
const dir = join(resolve(a), b);
if (existsSync(dir)) { console.log(`${dir} is there already, nothing was written`); process.exit(1); }
make(dir, b);
console.log(`Made ${dir}\nNow: cd ${dir} && npm install && cp .env.example .env && npm run check && npm run dev`);
