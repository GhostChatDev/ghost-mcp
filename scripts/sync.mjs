#!/usr/bin/env node
// Collects the source repositories into bundle/repos/. Sources are sibling folders (--from DIR) or fresh clones.
//   node scripts/sync.mjs --from ..        copy from checkouts beside this one, and write sources.lock.json
//   node scripts/sync.mjs                  clone the commits in sources.lock.json
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const lockFile = path.join(root, "sources.lock.json");
// the starters keep .github: a new game made from them gets their checks as workflows
const SKIP = /^(\.gitignore$|\.gitattributes$)/;
// what each repository gives (tracked files only). `drop` keeps the bundle small; nothing dropped is read by a skill.
const SOURCES = {
  "ghost-game-skills": { drop: /^(v\/|site\/|docs\/theory\/|index\.html$|package-lock\.json$|ghost-checks\.json$)/ },
  "ghost-app-skills": {},
  "ghost-skills": { drop: /^(docs\/|completebuildplan\.md$)/ },
  "ghost-coding-math-skills": {},
  "ghost-blender-lab": { drop: /^(dist\/)/ },
  "ghost-game-template-2d": {},
  "ghost-game-template-3d-worlds": {},
  "ghost-project-template": {},
};
const git = (dir, ...a) => execFileSync("git", ["-C", dir, ...a], { encoding: "utf8", maxBuffer: 1 << 28 }).trim();
const at = process.argv.indexOf("--from");
const from = at > 0 ? path.resolve(process.argv[at + 1]) : null;
const lock = fs.existsSync(lockFile) ? JSON.parse(fs.readFileSync(lockFile, "utf8")) : {};
const next = {};
const tmp = from ? null : fs.mkdtempSync(path.join(os.tmpdir(), "ghost-sync-"));

fs.rmSync(path.join(root, "bundle"), { recursive: true, force: true });
for (const [name, { drop }] of Object.entries(SOURCES)) {
  let dir = from && path.join(from, name);
  if (!from) {
    if (!lock[name]) throw new Error(`${name} is not in sources.lock.json; run with --from first`);
    dir = path.join(tmp, name);
    execFileSync("git", ["clone", "-q", "--filter=blob:none", `https://github.com/GhostChatDev/${name}`, dir], { stdio: "inherit" });
    git(dir, "checkout", "-q", lock[name]);
  }
  if (git(dir, "status", "--porcelain")) throw new Error(`${name} has changes that are not committed`);
  next[name] = git(dir, "rev-parse", "HEAD");
  const to = path.join(root, "bundle", "repos", name);
  let n = 0;
  for (const f of git(dir, "ls-files", "-z").split("\0").filter(Boolean)) {
    if (SKIP.test(f) || drop?.test(f)) continue;
    const src = path.join(dir, f);
    if (!fs.lstatSync(src).isFile()) continue;
    fs.mkdirSync(path.dirname(path.join(to, f)), { recursive: true });
    fs.copyFileSync(src, path.join(to, f));
    n++;
  }
  console.log(`${name}: ${n} files at ${next[name].slice(0, 7)}`);
}
// The media repo has a second skill called threejs-3d (film scenes). One name, one skill: it is renamed here.
const media = path.join(root, "bundle/repos/ghost-skills");
const old = path.join(media, "skills/3-motion/threejs-3d");
if (fs.existsSync(old)) {
  fs.renameSync(old, path.join(path.dirname(old), "threejs-film-scene"));
  for (const e of fs.readdirSync(media, { recursive: true, withFileTypes: true })) {
    if (!e.isFile() || !/\.(md|json)$/.test(e.name)) continue;
    const file = path.join(e.parentPath, e.name);
    const text = fs.readFileSync(file, "utf8");
    if (text.includes("threejs-3d")) fs.writeFileSync(file, text.replaceAll("threejs-3d", "threejs-film-scene"));
  }
}
fs.writeFileSync(lockFile, JSON.stringify(next, null, 2) + "\n");
if (tmp) fs.rmSync(tmp, { recursive: true, force: true });
