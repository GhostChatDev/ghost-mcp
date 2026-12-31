#!/usr/bin/env node
// Moves sources.lock.json to the latest main of every source, syncs, and refuses anything that looks like a key.
//   node scripts/update.mjs        exit 0: done (git shows whether anything changed); exit 1: stopped
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// this repository is public: a key that slipped into a source must not be copied here
const SECRET = /(sk-[A-Za-z0-9_-]{24,}|sk_live_[A-Za-z0-9]{16,}|whsec_[A-Za-z0-9]{24,}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35}|xox[baprs]-[A-Za-z0-9-]{24,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)/;

export function secrets(dir) {
  const found = [];
  for (const e of fs.readdirSync(dir, { recursive: true, withFileTypes: true })) {
    if (!e.isFile()) continue;
    const file = path.join(e.parentPath, e.name);
    if (SECRET.test(fs.readFileSync(file, "latin1"))) found.push(path.relative(dir, file));
  }
  return found;
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const lockFile = path.join(root, "sources.lock.json");
  const lock = JSON.parse(fs.readFileSync(lockFile, "utf8"));
  for (const name of Object.keys(lock)) {
    const sha = execFileSync("git", ["ls-remote", `https://github.com/GhostChatDev/${name}`, "refs/heads/main"], { encoding: "utf8" }).split(/\s/)[0];
    if (!/^[0-9a-f]{40,64}$/.test(sha)) throw new Error(`Could not read main of ${name}. Does the token reach it?`);
    if (sha !== lock[name]) console.log(`${name}: ${lock[name].slice(0, 7)} -> ${sha.slice(0, 7)}`);
    lock[name] = sha;
  }
  fs.writeFileSync(lockFile, JSON.stringify(lock, null, 2) + "\n");
  execFileSync(process.execPath, [path.join(root, "scripts/sync.mjs")], { stdio: "inherit" });
  const bad = secrets(path.join(root, "bundle"));
  if (bad.length) {
    console.error(`Stopped: these files look like they hold a key. Remove it at its source.\n${bad.join("\n")}`);
    process.exit(1);
  }
}
