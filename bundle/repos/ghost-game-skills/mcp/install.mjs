#!/usr/bin/env node
// Downloads ghost-game-skills from its public website, checks every file, and connects your AI app.
//   curl -fsSL https://ghostchatdev.github.io/ghost-game-skills/mcp/install.mjs -o /tmp/ggs-install.mjs \
//     && node /tmp/ggs-install.mjs cursor --game /full/path/my-game --write
// Node 22 only, no packages. Never writes into your game except the AI app's own MCP config.
import { spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const SITE = (process.env.GGS_BASE || "https://ghostchatdev.github.io/ghost-game-skills").replace(/\/+$/, "");

function fail(message) {
  console.error(`Install stopped: ${message}`);
  process.exit(1);
}

const args = process.argv.slice(2);
const flag = (name) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
};
// --pin VERSION: exactly this version, for ever. VERSION is the sha256 of its site/files.json and the name of its folder on the website.
const pin = flag("--pin");
if (args.includes("--pin") && !/^[0-9a-f]{64}$/.test(pin || "")) fail("Say the version after --pin: 64 letters and digits, see " + SITE + "/v/index.json");
const BASE = pin ? `${SITE}/v/${pin}` : SITE;
if (args.includes("--dir") && (!flag("--dir") || flag("--dir").startsWith("-"))) fail("Say the folder after --dir, or leave --dir out.");
const app = flag("--app") || args.find((a, i) => !a.startsWith("-") && args[i - 1] !== "--game" && args[i - 1] !== "--dir" && args[i - 1] !== "--pin");
const gameArg = flag("--game");
if (!app || !gameArg) fail("Say which app and your game folder, e.g.:\n  node install.mjs cursor --game /full/path/my-game --write\nApps: claude-desktop, claude-code, cursor, vscode");
const game = path.resolve(gameArg);
if (!fs.existsSync(game) || !fs.statSync(game).isDirectory()) fail(`This game folder does not exist: ${game}`);
const realGame = fs.realpathSync(game);

const dir = path.resolve(flag("--dir") || path.join(os.homedir(), ".ghost-game-skills"));
const MARKER = ".ggs-install";
// The marker lists every file this installer wrote and its checksum. Only those, unchanged, are ever replaced or removed.
const TOOL = "ghost-game-skills-install";
// Resolve symlinks for the target folder and for every existing ancestor of a not-yet-made target folder.
function realTarget(p) {
  if (fs.existsSync(p)) return fs.realpathSync(p);
  const parent = path.dirname(p);
  return parent === p ? p : path.join(realTarget(parent), path.basename(p));
}
const realDir = realTarget(dir);
const isInside = (child, parent) => child === parent || child.startsWith(parent + path.sep);

const unsafe = (p) => typeof p !== "string" || !p || p.includes("\\") || p.startsWith("/") || /^[a-z]:/i.test(p) || p.split("/").some((part) => !part || part === "." || part === "..");

// The record an earlier run of this installer left in the folder, or null.
function readRecord() {
  try {
    const marker = path.join(dir, MARKER);
    if (!fs.lstatSync(marker).isFile()) return null;
    const record = JSON.parse(fs.readFileSync(marker, "utf8"));
    if (record.tool !== TOOL || !record.files || typeof record.files !== "object") return null;
    return Object.fromEntries(Object.entries(record.files).filter(([p, hashes]) => !unsafe(p) && Array.isArray(hashes)));
  } catch {
    return null;
  }
}

function checkInstallDir() {
  if (dir === path.parse(dir).root || realDir === path.parse(realDir).root) fail("The install folder cannot be a disk root. Use --dir to pick another.");
  if (isInside(realDir, realGame) || isInside(realGame, realDir)) {
    fail(`The install folder (${dir}, real path ${realDir}) and your game folder (real path ${realGame}) overlap or point to each other through a link. They must be separate folders.`);
  }
  if (!fs.existsSync(dir)) return;
  if (!fs.statSync(dir).isDirectory()) fail(`${dir} is a file, not a folder.`);
  if (!fs.readdirSync(dir).length) return; // an empty folder is fine
  if (!readRecord()) {
    fail(`${dir} already exists and is not an earlier ghost-game-skills install made by this installer, so nothing was changed. Pick an empty folder with --dir.`);
  }
}
checkInstallDir();

const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");

async function get(url, asText = false) {
  const res = await fetch(url, { redirect: "follow" });
  if (!res.ok) throw new Error(`Could not get ${url} (status ${res.status})`);
  return asText ? res.text() : Buffer.from(await res.arrayBuffer());
}

let manifest;
try {
  const list = await get(`${BASE}/site/files.json`);
  if (pin && sha256(list) !== pin) fail(`The file list in ${BASE} is not version ${pin}. Nothing was changed.`);
  manifest = JSON.parse(list.toString("utf8"));
} catch (err) {
  if (pin && /status 404/.test(err.message)) fail(`There is no version ${pin} on the website. The versions: ${SITE}/v/index.json`);
  fail(`${err.message}. Check your internet connection and try again.`);
}
if (!manifest || !Array.isArray(manifest.files) || !manifest.files.length) fail("The file list on the website is empty or broken.");

console.log(`Downloading ${manifest.files.length} files from ${BASE} ...`);
const files = manifest.files;
let next = 0;
let done = 0;
const buffers = new Array(files.length);
async function worker() {
  while (next < files.length) {
    const index = next++;
    const item = files[index];
    if (unsafe(item.path) || item.path === MARKER) fail(`Unsafe path in file list: ${item.path}`);
    try {
      const buf = await get(`${BASE}/${item.path}`);
      if (sha256(buf) !== item.sha256) throw new Error(`checksum mismatch (the file changed or the download was cut off)`);
      buffers[index] = buf;
      done++;
      if (done % 100 === 0 || done === files.length) console.log(`  got and checked ${done}/${files.length}`);
    } catch (err) {
      throw new Error(`${item.path}: ${err.message}`);
    }
  }
}
try {
  await Promise.all(Array.from({ length: 12 }, worker));
} catch (err) {
  fail(err.message);
}

// Only after every file has arrived and matched its checksum do we touch the install folder.
const has = (name) => files.some((f) => f.path === name);
if (!has("mcp/server.mjs") || !has("mcp/setup.mjs")) fail("The downloaded files are missing mcp/server.mjs or mcp/setup.mjs.");
const skillCount = files.filter((f) => f.path.startsWith("skills/") && f.path.endsWith("/SKILL.md")).length;
if (skillCount < 100) fail(`Only ${skillCount} skills came down, expected over 100.`);
checkInstallDir();

const lstat = (p) => {
  try { return fs.lstatSync(p); } catch (err) { if (err.code === "ENOENT" || err.code === "ENOTDIR") return null; throw err; }
};
// Plan first, touch nothing: every file in the way must be one we wrote and nobody changed.
const record = readRecord() || {};
const incoming = new Map(files.map((f) => [f.path, f.sha256]));
const stale = [];
const conflicts = new Set();
for (const rel of new Set([...incoming.keys(), ...Object.keys(record)])) {
  const parts = rel.split("/");
  let at = dir, found = null, blocked = false;
  for (let i = 0; i < parts.length; i++) {
    at = path.join(at, parts[i]);
    found = lstat(at);
    if (!found) break;
    if (i < parts.length - 1 ? !found.isDirectory() : !found.isFile()) { blocked = true; break; } // a link or the wrong kind
  }
  if (!found) continue;
  const hash = blocked ? null : sha256(fs.readFileSync(at));
  const ours = !blocked && (record[rel]?.includes(hash) || hash === incoming.get(rel));
  if (incoming.has(rel)) { if (!ours) conflicts.add(path.relative(dir, at)); }
  else if (ours) stale.push(at);
}
if (conflicts.size) {
  const list = [...conflicts];
  fail(`Nothing was changed. These are in the way in ${dir}, and this installer did not write them or you changed them since:\n  ${list.slice(0, 10).join("\n  ")}${list.length > 10 ? `\n  and ${list.length - 10} more` : ""}\nMove them somewhere else, or pick an empty folder with --dir.`);
}

const parent = path.dirname(dir);
let staging;
try {
  fs.mkdirSync(parent, { recursive: true });
  staging = fs.mkdtempSync(path.join(parent, ".ggs-staging-"));
  for (let i = 0; i < files.length; i++) {
    const to = path.join(staging, files[i].path);
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.writeFileSync(to, buffers[i]);
  }
  fs.mkdirSync(dir, { recursive: true });
  const writeRecord = (entries) => {
    const tmp = path.join(staging, MARKER);
    fs.writeFileSync(tmp, JSON.stringify({ tool: TOOL, files: entries }) + "\n");
    fs.renameSync(tmp, path.join(dir, MARKER));
  };
  // Record old and new checksums first, so a run cut off half way can simply be run again.
  const both = { ...record };
  for (const [rel, hash] of incoming) both[rel] = [...new Set([...(record[rel] || []), hash])];
  writeRecord(both);
  for (const rel of incoming.keys()) {
    const to = path.join(dir, rel);
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.renameSync(path.join(staging, rel), to);
  }
  for (const file of stale) {
    fs.unlinkSync(file);
    for (let folder = path.dirname(file); folder !== dir && !fs.readdirSync(folder).length; folder = path.dirname(folder)) fs.rmdirSync(folder);
  }
  writeRecord(Object.fromEntries([...incoming].map(([rel, hash]) => [rel, [hash]])));
  fs.rmSync(staging, { recursive: true, force: true });
} catch (err) {
  if (staging) fs.rmSync(staging, { recursive: true, force: true });
  fail(`Could not write to ${dir}: ${err.message}`);
}

console.log(`Saved and checked ${files.length} files in ${dir}.`);
const run = spawnSync(process.execPath, [path.join(dir, "mcp", "setup.mjs"), app, "--game", game, ...(args.includes("--write") ? ["--write"] : [])], { stdio: "inherit", env: process.env });
if (run.status !== 0) fail("The files are downloaded, but connecting the AI app failed. See the message above.");

const test = spawnSync(process.execPath, [path.join(dir, "mcp", "server.mjs"), "--game", game], {
  input: '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n',
  encoding: "utf8",
  timeout: 10000,
});
if (test.status !== 0 || !String(test.stdout).includes("ghost-game-skills")) {
  fail("The files are downloaded, but the helper did not answer when tested. See above.");
}
console.log("Checked: the helper answers and lists its tools.");
console.log(`Try this to your AI: "Use ghost-game-skills. Check my game and add one feel trick for my floaty jump."`);
