#!/usr/bin/env node
// Puts these skills into the AI apps on this computer. The line to paste is in README.md.
//   node install.mjs [claude-code cursor vscode codex ...]   put them in, or bring them up to date
//   node install.mjs --every     each skill on its own, not one door to all of them
//   node install.mjs --one-door  back to one door
//   node install.mjs status | remove
// No packages, no key: it only uses the Git you are signed in with. It writes nothing but its own files.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const NAME = "ghost-game-skills";
const MARK = `<!-- made by ${NAME}/install.mjs, written anew by every update -->`;
const NEEDS = `You need Git (git-scm.com) and a GitHub sign-in that may open GhostChatDev/${NAME}.
  Easiest sign-in: install cli.github.com, then type: gh auth login
  Signed in and still refused? Then ask the owner to let your GitHub account in.`;
const root = path.dirname(fs.realpathSync(fileURLToPath(import.meta.url)));
const home = os.homedir();
const base = path.join(home, ".ghost-skills");
const recordFile = path.join(base, `${NAME}.json`);
const stop = (message) => { console.error(`STOPPED: ${message}`); process.exit(1); };
const lstat = (p) => { try { return fs.lstatSync(p); } catch { return null; } };
const real = (p) => { try { return fs.realpathSync(p); } catch { return null; } };

if (Number(process.versions.node.split(".")[0]) < 22) stop(`Node ${process.versions.node} is too old. Get Node 22 or newer from nodejs.org.`);

// Claude Code has its own folder. The others read ~/.agents/skills, as Vercel's installer (MIT) found for each of them.
const own = path.join(process.env.CLAUDE_CONFIG_DIR || path.join(home, ".claude"));
const shared = path.join(home, ".agents", "skills");
const config = process.env.XDG_CONFIG_HOME || path.join(home, ".config");
const APPS = {
  "claude-code": { name: "Claude Code", to: path.join(own, "skills"), sign: [own] },
  cursor: { name: "Cursor", to: shared, sign: [path.join(home, ".cursor")] },
  vscode: { name: "VS Code (Copilot)", to: shared, sign: [path.join(home, ".vscode"), path.join(home, ".copilot")] },
  codex: { name: "Codex", to: shared, sign: [process.env.CODEX_HOME || path.join(home, ".codex")] },
  gemini: { name: "Gemini CLI", to: shared, sign: [path.join(home, ".gemini")] },
  opencode: { name: "OpenCode", to: shared, sign: [path.join(config, "opencode")] },
  windsurf: { name: "Windsurf", to: shared, sign: [path.join(home, ".codeium", "windsurf")] },
  other: { name: "Other apps that read ~/.agents/skills", to: shared, sign: [] },
};

let record = {};
if (fs.existsSync(recordFile)) {
  try { record = JSON.parse(fs.readFileSync(recordFile, "utf8")); } catch { stop(`I cannot read my own notes in ${recordFile}. Move that file away and try again.`); }
}
const args = process.argv.slice(2);
const bad = args.filter((a) => !["--every", "--one-door", "--no-update", "update", "remove", "status"].includes(a) && !Object.hasOwn(APPS, a));
if (bad.length) stop(`I do not know "${bad[0]}". Apps: ${Object.keys(APPS).join(", ")}. Also: status, remove, --every, --one-door.`);

// Git's own sign-in first, then the one of GitHub's program gh. Never a question for a password in the middle.
const git = (...a) => spawnSync("git", ["-C", root, "-c", "credential.helper=!gh auth git-credential", ...a], { encoding: "utf8", env: { ...process.env, GIT_TERMINAL_PROMPT: "0" } });
const said = (...a) => { const r = git(...a); return r.status === 0 ? r.stdout.trim() : ""; };
const version = () => said("log", "-1", "--format=%cs %h") || "a copy without Git";
// Only the folder that the pasted line made is ours to update or delete, never a checkout somebody works in.
const ours = root === real(path.join(base, NAME)) && fs.existsSync(path.join(root, ".git"));
// What the person changed in it: loose files, commits on any branch that GitHub does not have, things put aside with stash.
// When Git does not answer, sure is false, and nothing may be deleted.
function changed() {
  const asked = [["rev-parse", "--abbrev-ref", "HEAD"], ["status", "--porcelain", "--untracked-files=all"], ["log", "--branches", "HEAD", "--not", "--remotes", "--format=%h"], ["stash", "list"]].map((a) => git(...a));
  if (asked.some((r) => r.error || r.status !== 0)) return { sure: false, files: [], why: (asked.find((r) => r.stderr)?.stderr || "Git did not start").trim().split("\n")[0] };
  const [branch, loose, commits, stash] = asked.map((r) => r.stdout.trimEnd());
  const files = loose.split("\n").filter((l) => l && !/(^|[/" ])\.DS_Store"?$/.test(l)).map((l) => l.slice(3));
  return { sure: true, branch, files: [...files, ...(commits ? ["(own commits)"] : []), ...(stash ? ["(things put aside with git stash)"] : [])] };
}

function update() {
  if (!ours) return console.log(`Uses the files in ${root} as they are.`);
  const before = said("rev-parse", "HEAD");
  const { sure, branch, files, why } = changed();
  if (!sure) stop(`Git cannot read ${root}: ${why}\n  ${NEEDS}`);
  if (files.length) stop(`Nothing was updated, because you changed files in ${root}:\n  ${files.slice(0, 8).join("\n  ")}\nMove them somewhere else, or put them in as they are with --no-update.`);
  const got = git("fetch", "-q", "--depth", "1", "origin", `+refs/heads/${branch}:refs/remotes/origin/${branch}`);
  if (got.status !== 0) {
    if (/resolve host|unable to access.*(connect|timed out)|network/i.test(got.stderr)) stop("I cannot reach GitHub. Check the internet and try again. The skills you have still work.");
    stop(`GitHub did not let me in. The skills you have still work.\n  ${NEEDS}\n  Git said: ${got.stderr.trim().split("\n").pop()}`);
  }
  const reset = git("reset", "-q", "--hard", `origin/${branch}`);
  if (reset.status !== 0) stop(`Git could not write the new files: ${reset.stderr.trim()}`);
  if (said("rev-parse", "HEAD") === before) return;
  // The new files may bring a new installer: that one does the rest.
  process.exit(spawnSync(process.execPath, [path.join(root, "install.mjs"), "--no-update", ...args], { stdio: "inherit" }).status ?? 1);
}

// The website's pinned versions (v/) are for others: they would only fill the disk here. The files stay in Git, nothing is lost.
function withoutPinned() {
  if (!ours) return;
  const now = said("sparse-checkout", "list");
  if (now !== "/*\n!/v/" && git("sparse-checkout", "set", "--no-cone", "/*", "!/v/").status !== 0) git("sparse-checkout", "disable"); // an old Git: everything, then
}

function skillFolders() {
  const found = new Map();
  for (const e of fs.readdirSync(path.join(root, "skills"), { recursive: true, withFileTypes: true })) if (e.isFile() && e.name === "SKILL.md") found.set(path.basename(e.parentPath), e.parentPath);
  return found;
}

// One skill that opens all others: the table of AGENTS.md with where the files are on this computer.
function door(count) {
  const at = root.split(path.sep).join("/");
  // Only the rules: the table of all tasks stays in AGENTS.md, so that opening the door costs next to nothing
  const rules = fs.readFileSync(path.join(root, "AGENTS.md"), "utf8").match(/\n## Rules\n([\s\S]*?)\n## /)[1].trim();
  const ask = `node ${/\s/.test(at) ? `"${at}/studio.mjs"` : `${at}/studio.mjs`} recommend_skills`; // a rule without quotes also fits when there is no space
  const rule = at.startsWith("/") ? `/${at}` : `//${at[0].toLowerCase()}${at.slice(2)}`; // Claude Code's way to write a full path
  return `---
name: ${NAME}
description: >-
  Open this first for any work on a game, before writing code or art from memory: it names the one or two of ${count} tested skills
  that fit. Ideas and plans, painted and pixel art by code, characters, sprites, animation, Blender, Godot, browser games
  (Phaser, three.js), Roblox, Unity, Unreal, fights, bosses, levels, game feel, sound, menus and HUD, phones, testing, trailers,
  Steam and itch. Use when the person makes, changes, mends or plans a game, game picture, sprite, 3D model, level, menu, sound or
  store page, or says a game feels stiff or floaty, looks flat or runs slowly.
allowed-tools: Read(${rule}/**), Bash(${ask}:*)
---
${MARK}

**Load only what the task in front of you needs.** The skills are on this computer in \`${at}/skills/\`.

1. Ask with the person's own words, from inside their game's folder (it then knows the engine):
   \`${ask} '{"task": "my jump feels floaty"}'\`
   It names the one skill to read now, at most two more, and the file. No terminal, or the answer does not fit? The table in \`${at}/AGENTS.md\` has a row for every kind of work.
2. Read that one file. Open a second only when the first does not cover the step you are at. A row of the table is an order of work, not a list to read at once.
3. The next step is something else (first the jump, then its sound)? Ask again, and read that one then.

A path that starts with \`skills/\` or names another skill is inside \`${at}/\`. Use the scripts from there and write only into the person's game.

## Rules

${rules}
`;
}

const isOurDoor = (file) => fs.existsSync(file) && fs.readFileSync(file, "utf8").includes(MARK);
const written = new Set(record.places || []); // also links that a run from another copy of these files made
const isOurLink = (p) => {
  if (!lstat(p)?.isSymbolicLink()) return false;
  const to = path.resolve(path.dirname(p), fs.readlinkSync(p));
  return to.startsWith(path.join(root, "skills") + path.sep) || (written.has(p) && path.basename(to) === path.basename(p) && to.includes(`${path.sep}skills${path.sep}`));
};
// Takes away only what an earlier run put there and nobody replaced since.
function clear(places) {
  for (const p of places) {
    if (path.basename(p) === NAME && isOurDoor(path.join(p, "SKILL.md"))) {
      const folder = real(p); // the person may have made a link of it
      fs.unlinkSync(path.join(folder, "SKILL.md"));
      if (!fs.readdirSync(folder).length) fs.rmdirSync(folder);
      if (lstat(p)?.isSymbolicLink() && !fs.existsSync(p)) fs.unlinkSync(p);
    } else if (isOurLink(p)) fs.unlinkSync(p);
  }
}

const usable = Object.keys(APPS).filter((a) => APPS[a].sign.some((s) => fs.existsSync(s)));
const asked = args.filter((a) => Object.hasOwn(APPS, a));

if (args.includes("status")) {
  if (!record.apps) stop("The skills are not in any app yet.");
  const missing = record.places.filter((p) => !fs.existsSync(path.join(p, "SKILL.md")));
  console.log(`In: ${record.apps.map((a) => APPS[a]?.name || a).join(", ")}\nHow: ${record.every ? "each skill on its own" : "one door to all skills"}\nFiles: ${root}\nVersion: ${version()}`);
  if (missing.length) stop(`${missing.length} of ${record.places.length} are gone from the app, the first is ${missing[0]}. Paste the line again to mend it.`);
} else if (args.includes("remove")) {
  if (asked.length) stop(`remove takes the skills out of all apps at once. Type it without "${asked[0]}".`);
  clear(record.places || []);
  fs.rmSync(recordFile, { force: true });
  console.log("The skills are out of your AI apps.");
  if (!ours) console.log(`I left ${root}, because it is not a folder I made.`);
  else if (!changed().sure) console.log(`I left ${root}: Git cannot tell me whether you changed something in it (${changed().why}). Nothing of yours there? Then delete the folder yourself.`);
  else if (changed().files.length) console.log(`I left ${root}, because you changed files in it:\n  ${changed().files.slice(0, 8).join("\n  ")}`);
  else {
    process.chdir(home); // Windows does not delete the folder one stands in
    fs.rmSync(root, { recursive: true, force: true });
    if (!fs.readdirSync(base).length) fs.rmdirSync(base);
    console.log(`Deleted ${root}.`);
  }
} else {
  withoutPinned();
  if (!args.includes("--no-update")) update();
  // Asked for by name: added to what is there, and from then on only named ones. Else every app found here, new ones too.
  const named = asked.length > 0 || Boolean(record.named);
  const apps = [...new Set([...(record.apps || []), ...(named ? asked : usable)])].filter((a) => APPS[a]);
  if (!apps.length) stop(`I found none of the apps I know on this computer. Say which one, for example:\n  node "${fileURLToPath(import.meta.url)}" claude-code\nApps: ${Object.keys(APPS).join(", ")}`);
  const every = args.includes("--every") || (!args.includes("--one-door") && Boolean(record.every));
  const skills = skillFolders();
  const text = door(skills.size);
  const places = [], kept = [];
  for (const to of new Set(apps.map((a) => APPS[a].to))) {
    const names = every ? [...skills.keys()] : [];
    fs.mkdirSync(to, { recursive: true });
    const at = path.join(to, NAME);
    if (lstat(at) && !isOurDoor(path.join(at, "SKILL.md")) && fs.readdirSync(at).length) kept.push(at);
    else {
      fs.mkdirSync(at, { recursive: true });
      fs.writeFileSync(path.join(at, "SKILL.md"), text);
      places.push(at);
    }
    for (const n of names) {
      const link = path.join(to, n);
      if (isOurLink(link)) fs.unlinkSync(link);
      if (lstat(link)) { kept.push(link); continue; } // the person's own skill of that name stays
      fs.symlinkSync(skills.get(n), link, "junction");
      places.push(link);
    }
  }
  clear((record.places || []).filter((p) => !places.includes(p)));
  fs.mkdirSync(base, { recursive: true });
  fs.writeFileSync(recordFile, JSON.stringify({ apps, named, every, places }, null, 1) + "\n");
  if (kept.length) console.log(`Left alone, because you have your own there: ${kept.slice(0, 5).join(", ")}${kept.length > 5 ? ` and ${kept.length - 5} more` : ""}`);
  if (!places.length) stop("Nothing was put in. Move your own folder away and try again.");
  const self = `node "${path.join(root, "install.mjs")}"`;
  console.log(`DONE: ${skills.size} game skills are in ${apps.map((a) => APPS[a].name).join(", ")} (${version()}).
Now close the app, open it again and write, for example: "Make my jump feel better, use the game skills."
New version:  ${self}
Take out:     ${self} remove`);
}
