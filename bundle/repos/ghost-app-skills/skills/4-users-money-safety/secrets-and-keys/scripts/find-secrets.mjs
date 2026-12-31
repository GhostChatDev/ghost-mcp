// Finds likely keys and passwords in a folder. Prints the KIND and the PLACE, never the value.
//   node find-secrets.mjs FOLDER              files as they are now; exit 1 if something is found
//   node find-secrets.mjs FOLDER --history    also every line that was ever in its git history (needs git)
//   node find-secrets.mjs demo OUT_FOLDER     makes an example project with made-up keys and checks that each is found
// Known false alarm: put "secret-ok: why" on the same line. It finds likely ones, it cannot promise that none is left.
import { readdirSync, readFileSync, statSync, mkdirSync, writeFileSync } from "node:fs";
import { join, relative, basename, extname } from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { createInterface } from "node:readline";

const KINDS = [
  ["private key file", /-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----/],
  ["Stripe secret key, LIVE", /\b[sr]k_live_[0-9A-Za-z]{16,}/],
  ["Stripe secret key, test", /\b[sr]k_test_[0-9A-Za-z]{16,}/],
  ["webhook signing secret", /\bwhsec_[0-9A-Za-z+/=]{20,}/],
  ["AWS access key", /\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/],
  ["GitHub token", /\b(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[0-9A-Za-z_]{40,})/],
  ["GitLab token", /\bglpat-[0-9A-Za-z_-]{20,}/],
  ["npm token", /\bnpm_[0-9A-Za-z]{36}\b/],
  ["Slack token or hook", /\bxox[abeoprs]-[0-9A-Za-z-]{10,}|hooks\.slack\.com\/services\/T[0-9A-Z]+\/B[0-9A-Z]+\/\w+/],
  ["AI service key", /\bsk-(?:ant-|proj-|svcacct-)?[0-9A-Za-z_-]{32,}/],
  ["Google API key", /\bAIza[0-9A-Za-z_-]{35}/],
  ["SendGrid key", /\bSG\.[0-9A-Za-z_-]{16,}\.[0-9A-Za-z_-]{16,}/],
  ["Supabase secret key", /\bsb_secret_[0-9A-Za-z_-]{16,}/],
  ["address with a password in it", /\b[a-z][a-z0-9+.-]*:\/\/[^\s:/@"'`<>${}]+:([^\s@"'`<>${}]{3,})@[^\s"'`]+/i, 1],
  ["name that says secret, with a value", /(?:secret|passw(?:or)?d|passwd|token|api_?key|private_?key|access_?key|encryption_?key)[\w-]*["']?\s*(?:[:=]|=>)\s*["'`]([^"'`\s]{8,})["'`]/i, 1],
  ["name that says secret, with a value", /^\s*(?:export\s+)?[A-Z0-9_]*(?:SECRET|PASSWORD|TOKEN|API_?KEY|PRIVATE_?KEY)[A-Z0-9_]*\s*[=:]\s*([^\s"'`#]{8,})\s*$/, 1],
];
const FOR_ALL = /\b(?:NEXT_PUBLIC|VITE|REACT_APP|EXPO_PUBLIC|PUBLIC|NUXT_PUBLIC)_[A-Z0-9_]*(?:SECRET|SERVICE_ROLE|PASSWORD|PRIVATE)[A-Z0-9_]*/;
const OPEN = "secret under a name that goes to the browser", OPEN_NAME = /^\s*(?:export\s+)?(?:NEXT_PUBLIC|VITE|REACT_APP|EXPO_PUBLIC|PUBLIC|NUXT_PUBLIC)_/;
// words, paths, addresses and code, not keys
const notKey = (v) => bits(v) < 2.5 || /^(?:https?:\/\/|\.{0,2}\/)|^[A-Z]+(?:_[A-Z]+)*$|^[a-z]+(?:[-_. ][a-z]+)*$|^[A-Za-z_$][\w$]*(?:\.[\w$]+)+\(?/.test(v);
const PLAIN = /^(?:x+|\*+|\.+|<.*>|\[.*\]|\$.*|%.*|.*(?:example|change[-_ ]?me|your[-_ ]|dummy|placeholder|todo|redacted|process\.env|import\.meta|os\.environ|localhost).*)$/i;
const SKIP = new Set(["node_modules", ".git", ".next", ".turbo", ".venv", "venv", "vendor", "coverage", ".cache"]);
const NOT_TEXT = new Set([".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico", ".pdf", ".zip", ".gz", ".mp4", ".webm", ".mp3", ".woff", ".woff2", ".ttf", ".otf", ".wasm", ".sqlite"]);
const LOCK = /^(?:package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lock|.*\.min\.js\.map)$/;
const bits = (s) => { const n = {}; for (const c of s) n[c] = (n[c] ?? 0) + 1; return -Object.values(n).reduce((a, k) => a + (k / s.length) * Math.log2(k / s.length), 0); };

// All kinds in one line. Only kind and column come out, the value stays in here. Long lines (built pages) are read in pieces that overlap.
export function lookAt(line) {
  const found = new Map(), add = (kind, column) => found.set(`${kind}|${column}`, { kind, column });
  if (/secret-ok:/.test(line)) return [];
  for (let from = 0; from === 0 || from < line.length; from += 20_000) {
    const part = line.slice(from, from + 20_500), sure = [];
    for (const [kind, re, group] of KINDS) for (const m of part.matchAll(new RegExp(re, re.flags + "g"))) {
      const value = group ? m[group] : m[0], byName = kind.startsWith("name");
      if (group && (PLAIN.test(value) || /@(?:localhost|127\.0\.0\.1|db|postgres)[:/]/.test(m[0]))) continue;
      if (byName && (notKey(value) || sure.some((i) => Math.abs(i - m.index) < 80))) continue;    // already named by a surer kind
      sure.push(m.index); add(kind, from + m.index + 1);
    }
    for (const m of part.matchAll(new RegExp(FOR_ALL, "g"))) add(OPEN, from + m.index + 1);
  }
  return [...found.values()];
}
function* files(dir) {
  for (const e of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    const p = join(dir, e.name);
    if (e.isDirectory()) { if (!SKIP.has(e.name)) yield* files(p); } else if (e.isFile()) yield p;    // links are not followed
  }
}
const git = (dir, args) => spawnSync("git", ["-C", dir, ...args], { encoding: "utf8", maxBuffer: 1e8 });
export function scan(folder) {
  const found = [], inGit = git(folder, ["rev-parse", "--is-inside-work-tree"]).status === 0; let n = 0;
  for (const p of files(folder)) {
    const where = relative(folder, p), name = basename(p); if (NOT_TEXT.has(extname(name).toLowerCase()) || LOCK.test(name)) continue;
    if (statSync(p).size > 5e6) { console.error(`not read, over 5 MB: ${where}`); continue; }
    const text = readFileSync(p); if (text.subarray(0, 8000).includes(0)) continue; n++;
    // An env file on your own disk is the right place for keys. It is wrong only if git has it, or would take it.
    const isEnv = /^\.env(?:\.|$)/.test(name) && !/\.(?:example|sample|template)$/.test(name);
    if (isEnv) {
      const known = inGit && git(folder, ["ls-files", "--error-unmatch", "--", where]).status === 0, ignored = inGit && git(folder, ["check-ignore", "-q", "--", where]).status === 0;
      if (known) found.push({ kind: "env file is IN git", where, line: 1, column: 1 }); else if (!ignored) found.push({ kind: "env file is not in .gitignore", where, line: 1, column: 1 });
    }
    text.toString("utf8").split("\n").forEach((line, i) => { for (const f of lookAt(line)) { if (isEnv && OPEN_NAME.test(line)) f.kind = OPEN; if (!isEnv || f.kind === OPEN) found.push({ ...f, where, line: i + 1 }); } });
  }
  return { found, n };
}
export async function scanHistory(folder) {
  const found = new Map(), p = spawn("git", ["-C", folder, "log", "--all", "-p", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0", "--format=commit %h"], { stdio: ["ignore", "pipe", "inherit"] });
  const end = new Promise((ok, no) => { p.on("close", ok); p.on("error", no); }); let commit = "", file = "", line = 0;
  for await (const l of createInterface({ input: p.stdout, crlfDelay: Infinity })) {
    if (l.startsWith("commit ")) { commit = l.slice(7); continue; }
    if (l.startsWith("+++ ")) { file = l.slice(4).replace(/^b\//, ""); continue; }
    const at = /^@@ .*\+(\d+)/.exec(l); if (at) { line = +at[1]; continue; }
    if (!l.startsWith("+") || LOCK.test(basename(file))) continue;
    for (const f of lookAt(l.slice(1))) found.set(`${f.kind}|${file}|${commit}|${line}`, { ...f, where: `${file} in commit ${commit}`, line });
    line++;
  }
  if ((await end) !== 0) throw new Error("git log did not work here");
  return [...found.values()];
}
const show = (f) => console.log(`${f.where}:${f.line}:${f.column}  ${f.kind}`);

async function demo(out) {
  const A = "aB3dE5gH7jK9mN2pQ4rS6tU8vW1xY3zA5bC7dE9f", j = (...p) => p.join("");   // put together here, so this file holds no key itself
  const src = join(out, "project"), put = (n, t) => { mkdirSync(join(src, n, ".."), { recursive: true }); writeFileSync(join(src, n), t); };
  const want = {
    "src/pay.ts": [j("const stripe = new Stripe('sk_", "live_", A.slice(0, 24), "');"), "Stripe secret key, LIVE"], "src/ai.ts": [j("fetch(url, { headers: { 'x-api-key': 'sk-", "ant-", A, "' } })"), "AI service key"],
    "src/db.ts": [j("const url = 'postgres://app:", "Tr0ub4dor", "@db.internal:5432/app'"), "address with a password in it"], "ci.yml": [j("  token: gh", "p_", A.slice(0, 36)), "GitHub token"],
    "src/old.py": [j("DB_PASSWORD = \"", "kV9#xw2Lq7", "\""), "name that says secret, with a value"], "deploy.sh": [j("export SESSION_SECRET=", A.slice(3, 30)), "name that says secret, with a value"],
    "keys/id.pem": [j("-----BEGIN ", "PRIVATE KEY-----"), "private key file"], "src/page.tsx": ["const k = process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY", "secret under a name that goes to the browser"], // secret-ok: made up
    ".env": [j("STRIPE_SECRET_KEY=sk_", "test_", A.slice(0, 24)), "env file is not in .gitignore"],
  };
  for (const [n, [t]] of Object.entries(want)) put(n, `// line one\n${t}\n`);
  put("web/.env.local", j("NEXT_PUBLIC_PAY=sk_", "live_", A.slice(0, 24))); want["web/.env.local"] = ["", OPEN];
  put("dist/app.js", j("var a='x';".repeat(5000), "p={apiKey:'changeme-please'};q={k:'sk_", "live_", A.slice(0, 24), "'}")); want["dist/app.js"] = ["", "Stripe secret key, LIVE"];
  put("src/good.ts", ["const key = process.env.STRIPE_SECRET_KEY;", "const password = form.get('password');", "const tokenName = 'session-token';", "password: 'correct horse battery'", "url = 'postgres://user:changeme@localhost/app'", "apiKey: config.payments.apiKey,", "publishable: 'pk_live_isMadeForThePage123456'", `token = '${A}' // secret-ok: made up for a test`].join("\n"));
  put(".env.example", "STRIPE_SECRET_KEY=\nDATABASE_URL=postgres://user:password-here@localhost/app\nSESSION_SECRET=your-secret-of-32-bytes\n"); put("node_modules/x/i.js", want["src/pay.ts"][0]);
  // As another program, to see what a person sees
  const run = spawnSync(process.execPath, [import.meta.filename, src], { encoding: "utf8" }), text = run.stdout + run.stderr, wrong = []; process.stdout.write(text);
  for (const [n, [, kind]] of Object.entries(want)) if (!text.split("\n").some((l) => l.startsWith(`${n}:`) && l.includes(kind))) wrong.push(`not found: ${n}`);
  for (const n of ["src/good.ts", ".env.example", "node_modules"]) if (text.includes(n)) wrong.push(`false alarm: ${n}`);
  for (const part of [A.slice(0, 8), A.slice(3, 11), "Tr0ub", "kV9#"]) if (text.includes(part)) wrong.push("A VALUE WAS PRINTED");
  if (run.status !== 1) wrong.push("must end with 1 when something is found");
  console.log(wrong.length ? wrong.join("\n") : `\nall ${Object.keys(want).length} made-up keys found, no false alarm, no value printed`); return wrong.length ? 1 : 0;
}
if (process.argv[1]?.endsWith("find-secrets.mjs")) {
  const [a, b] = process.argv.slice(2);
  if (!a || (a === "demo" && !b)) { console.error("node find-secrets.mjs FOLDER [--history] | demo OUT_FOLDER"); process.exit(2); }
  if (a === "demo") process.exit(await demo(b));
  if (!statSync(a, { throwIfNoEntry: false })?.isDirectory()) { console.error(`There is no folder ${a}`); process.exit(2); }
  if (b === "--history" && git(a, ["rev-parse", "HEAD"]).status !== 0) { console.error(`${a} has no git history`); process.exit(2); }
  const { found, n } = scan(a); if (b === "--history") found.push(...(await scanHistory(a)));
  found.forEach(show); console.log(found.length ? `${found.length} likely secrets. Values are not shown. Read "When one leaked" before you change anything.` : `Nothing found in ${n} files. That is no promise.`); process.exit(found.length ? 1 : 0);
}
