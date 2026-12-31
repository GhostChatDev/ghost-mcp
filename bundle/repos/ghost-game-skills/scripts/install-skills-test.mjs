// node scripts/install-skills-test.mjs: pastes the very line of README.md into a shell, in an empty home folder.
// GitHub is played by a Git repository on this computer, so no sign-in and no internet is needed.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const line = fs.readFileSync(path.join(repo, "README.md"), "utf8").match(/```bash\n(D=.*install\.mjs.*)\n```/)[1];
const windowsLine = fs.readFileSync(path.join(repo, "README.md"), "utf8").match(/```powershell\n(.*)\n```/)[1];
const pwsh = [process.env.PWSH, "pwsh"].find((p) => p && spawnSync(p, ["-NoLogo", "-Command", "1"]).status === 0);
const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "ghost skills "))); // with a space, as on many computers
const github = path.join(tmp, "github");
const url = "https://github.com/GhostChatDev/ghost-game-skills";
const must = (cmd, args, options = {}) => {
  const r = spawnSync(cmd, args, { encoding: "utf8", ...options });
  assert.equal(r.status, 0, r.stderr);
  return r.stdout;
};
// What is here now, committed or not
fs.mkdirSync(github);
for (const f of must("git", ["-C", repo, "ls-files", "-z", "-co", "--exclude-standard"]).split("\0").filter(Boolean)) {
  if (!fs.existsSync(path.join(repo, f))) continue;
  fs.mkdirSync(path.dirname(path.join(github, f)), { recursive: true });
  fs.copyFileSync(path.join(repo, f), path.join(github, f));
}
const commit = () => { must("git", ["-C", github, "add", "-A"]); must("git", ["-C", github, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "x"]); };
must("git", ["init", "-q", "-b", "main", github]);
commit();

function person(name, ...folders) {
  const home = path.join(tmp, name);
  for (const f of folders) fs.mkdirSync(path.join(home, f), { recursive: true });
  fs.mkdirSync(home, { recursive: true });
  const from = path.join(home, "gitconfig");
  fs.writeFileSync(from, `[url "file://${github}"]\n\tinsteadOf = ${url}\n[protocol "file"]\n\tallow = always\n`);
  const env = { PATH: process.env.PATH, HOME: home, GIT_CONFIG_GLOBAL: from, GIT_CONFIG_NOSYSTEM: "1" };
  const sh = (text, more = {}) => { const r = spawnSync("/bin/bash", ["-c", text], { encoding: "utf8", cwd: home, env: { ...env, ...more } }); return { status: r.status, text: r.stdout + r.stderr }; };
  const D = path.join(home, ".ghost-skills/ghost-game-skills");
  const pastePs = (more = {}) => { const r = spawnSync(pwsh, ["-NoLogo", "-NoProfile", "-Command", windowsLine], { encoding: "utf8", cwd: home, env: { ...env, ...more } }); return { status: r.status, text: r.stdout + r.stderr }; };
  return { home, D, pastePs, sh, paste: (more) => sh(line, more), run: (a) => sh(`node "${D}/install.mjs" ${a}`), at: (p) => path.join(home, p) };
}

try {
  // 1. Two apps are found, both get the one door, and every skill the door's table names can be read
  const a = person("ana", ".claude/skills/mine", ".cursor");
  fs.writeFileSync(a.at(".claude/skills/mine/SKILL.md"), "mine");
  let r = a.paste();
  assert.match(r.text, /DONE: \d+ game skills are in Claude Code, Cursor \(/, r.text);
  for (const at of [".claude", ".agents"]) {
    const text = fs.readFileSync(a.at(`${at}/skills/ghost-game-skills/SKILL.md`), "utf8");
    assert.match(text, /^---\nname: ghost-game-skills\n/);
    assert.ok(text.match(/description: >-\n([\s\S]*?)\nallowed/)[1].length < 1024, "apps cut a longer description");
    assert.ok(text.includes(`${a.D}/AGENTS.md`) && fs.readFileSync(`${a.D}/AGENTS.md`, "utf8").includes("`feel-tricks`"), "without a terminal: the table");
    assert.ok(text.length < 4000, `opening the door costs next to nothing: ${text.length} letters`);
    const printed = text.match(/`(node [^`]*recommend_skills '[^`]*')`/)[1]; // the very words the AI will type
    const said = spawnSync("bash", ["-c", printed], { encoding: "utf8" }); const file = said.stdout.match(/Read now: (\S+)/)?.[1];
    assert.ok(file && fs.existsSync(path.join(a.D, file)), `the printed command names a page that is there: ${said.stdout}${said.stderr}`);
  }
  assert.match(a.run("status").text, /Claude Code, Cursor[\s\S]*one door/);
  assert.ok(fs.existsSync(path.join(github, "v/index.json")) && !fs.existsSync(path.join(a.D, "v")), "old versions of the website do not fill the disk");
  // the same line again is the update: a new skill on GitHub, and a new installer that finishes the job
  fs.mkdirSync(path.join(github, "skills/1-art-and-sprites/brand-new"));
  fs.writeFileSync(path.join(github, "skills/1-art-and-sprites/brand-new/SKILL.md"), "---\nname: brand-new\ndescription: Use when testing.\n---\n");
  fs.writeFileSync(path.join(github, "install.mjs"), fs.readFileSync(path.join(github, "install.mjs"), "utf8").replace("`DONE:", "`DONE BY THE NEW ONE:"));
  commit();
  fs.mkdirSync(path.join(github, "v/later")); fs.writeFileSync(path.join(github, "v/later/x"), "x"); commit();
  const count = Number(r.text.match(/DONE: (\d+)/)[1]);
  r = a.paste();
  assert.match(r.text, new RegExp(`DONE BY THE NEW ONE: ${count + 1} game skills`), r.text);
  assert.ok(!fs.existsSync(path.join(a.D, "v")), "nor after an update");
  // each on its own: the person's own skill of the same name stays, and links between skills work
  fs.mkdirSync(a.at(".claude/skills/feel-tricks"));
  fs.writeFileSync(a.at(".claude/skills/feel-tricks/SKILL.md"), "my own");
  r = a.run("--every");
  assert.match(r.text, /Left alone.*feel-tricks/, r.text);
  assert.equal(fs.readFileSync(a.at(".claude/skills/feel-tricks/SKILL.md"), "utf8"), "my own");
  assert.equal(fs.readdirSync(a.at(".agents/skills")).length, count + 2);
  must("cat", ["../../2-motion-and-scenes/six-elements/SKILL.md"], { cwd: a.at(".claude/skills/painted-duel") });
  a.run("--one-door");
  assert.deepEqual(fs.readdirSync(a.at(".claude/skills")).sort(), ["feel-tricks", "ghost-game-skills", "mine"]);
  // a changed file stops the update and stays, also when taking out
  fs.appendFileSync(path.join(a.D, "AGENTS.md"), "my note\n");
  r = a.paste();
  assert.match(r.text, /STOPPED: Nothing was updated[\s\S]*AGENTS\.md/);
  assert.notEqual(r.status, 0);
  assert.match(a.run("remove").text, /I left .*because you changed files/);
  assert.match(fs.readFileSync(path.join(a.D, "AGENTS.md"), "utf8"), /my note/);
  must("git", ["-C", a.D, "checkout", "-q", "AGENTS.md"]);
  assert.match(a.paste().text, /DONE/);
  // no way to GitHub any more: says so, the skills still work
  fs.renameSync(github, `${github}-gone`);
  r = a.paste();
  assert.match(r.text, /STOPPED: GitHub did not let me in\. The skills you have still work[\s\S]*gh auth login/, r.text);
  fs.renameSync(`${github}-gone`, github);
  // out: only ours goes
  assert.match(a.run("remove").text, /out of your AI apps[\s\S]*Deleted/);
  assert.deepEqual(fs.readdirSync(a.at(".claude/skills")).sort(), ["feel-tricks", "mine"]);
  assert.deepEqual(fs.readdirSync(a.at(".agents/skills")), []);
  assert.ok(!fs.existsSync(a.at(".ghost-skills")));

  // a download that broke off half way is put aside, nothing in it is lost, and the same line starts again
  fs.mkdirSync(path.join(a.D, ".git"), { recursive: true }); fs.writeFileSync(path.join(a.D, "half.txt"), "half");
  assert.match(a.paste().text, /DONE/);
  const aside = fs.readdirSync(a.at(".ghost-skills")).find((f) => f.includes("-broken-"));
  assert.equal(fs.readFileSync(a.at(`.ghost-skills/${aside}/half.txt`), "utf8"), "half");

  // 2. No app found, then named; a wrong name
  const b = person("ben");
  assert.match(b.paste().text, /STOPPED: I found none of the apps/);
  assert.match(b.run("claude-code").text, /DONE.*Claude Code/);
  assert.match(b.run("wordpad").text, /STOPPED: I do not know "wordpad"/);

  // 3. GitHub refuses, or Git or Node is missing: a plain sentence says what to get
  const c = person("cem", ".claude");
  fs.writeFileSync(c.at("gitconfig"), `[url "file://${tmp}/nothing-here"]\n\tinsteadOf = ${url}\n`);
  assert.match(c.paste().text, /NOT DONE\. GitHub did not give out the skills[\s\S]*gh auth login/);
  const none = path.join(tmp, "empty"); fs.mkdirSync(none);
  assert.match(c.paste({ PATH: none }).text, /MISSING: Node 22[\s\S]*NOT DONE[\s\S]*git-scm\.com/);
  assert.deepEqual(fs.readdirSync(c.at(".claude")), []);
  // 5. Nothing of the person's is ever deleted, also when Git is gone, for commits on a side branch, or things put aside
  const d = person("dora", ".claude"), node = path.dirname(process.execPath);
  assert.match(d.paste().text, /DONE.*Claude Code \(/);
  fs.mkdirSync(d.at(".cursor"));
  assert.match(d.paste().text, /DONE.*Claude Code, Cursor \(/, "an app that came later is found by the same line");
  fs.writeFileSync(path.join(d.D, ".DS_Store"), "x"); // the Mac's Finder leaves these everywhere
  assert.match(d.paste().text, /DONE/);
  const mine = path.join(d.D, "MY-NOTES.md"), id = "-c user.name=t -c user.email=t@t -c commit.gpgsign=false";
  fs.writeFileSync(mine, "mine");
  fs.mkdirSync(d.at("only-node")); fs.symlinkSync(process.execPath, d.at("only-node/node"));
  r = spawnSync(process.execPath, [path.join(d.D, "install.mjs"), "remove"], { encoding: "utf8", env: { HOME: d.home, PATH: d.at("only-node") } });
  assert.match(r.stdout, /I left .*Git cannot tell/); assert.ok(fs.existsSync(mine), "kept without Git");
  assert.match(d.sh(`cd "${d.D}" && git checkout -q -b mywork && git add MY-NOTES.md && git ${id} commit -qm mine && git checkout -q main && node install.mjs remove`).text, /I left .*own commits/s);
  assert.match(d.sh(`cd "${d.D}" && git branch -qD mywork && echo more >> README.md && git ${id} stash -q && node install.mjs remove`).text, /I left .*stash/s);
  d.sh(`cd "${d.D}" && git stash drop -q`);
  // one app cannot be taken out alone: it says so and takes nothing
  d.paste(); assert.match(d.run("remove cursor").text, /STOPPED: remove takes the skills out of all apps/);
  assert.ok(fs.existsSync(d.at(".claude/skills/ghost-game-skills/SKILL.md")));
  d.run("remove");
  // an app's folder that is a link to the other app's
  const e = person("ella", ".claude/skills", ".agents/skills/ghost-game-skills", ".cursor");
  fs.symlinkSync(e.at(".agents/skills/ghost-game-skills"), e.at(".claude/skills/ghost-game-skills"));
  assert.match(e.paste().text, /DONE/);
  r = e.run("remove"); assert.equal(r.status, 0, r.text); assert.match(r.text, /Deleted/);
  assert.deepEqual([...fs.readdirSync(e.at(".claude/skills")), ...fs.readdirSync(e.at(".agents/skills"))], []);
  // links made by a run from another copy of the files go too
  const f = person("finn", ".claude");
  must(process.execPath, [path.join(repo, "install.mjs"), "--every"], { env: { PATH: process.env.PATH, HOME: f.home } });
  assert.match(f.paste().text, /DONE/); f.run("--one-door");
  assert.deepEqual(fs.readdirSync(f.at(".claude/skills")), ["ghost-game-skills"]);

  // 4. The Windows line, where PowerShell is (here it runs on Linux: the words of the line are tried, not Windows itself)
  if (pwsh) {
    const w = person("wim", ".claude");
    assert.match(w.pastePs().text, /DONE.*Claude Code/); assert.match(w.pastePs().text, /DONE.*Claude Code/);
    fs.rmSync(path.join(w.D, "install.mjs"));
    assert.match(w.pastePs().text, /DONE.*Claude Code/, "a broken folder is put aside");
    assert.ok(fs.readdirSync(w.at(".ghost-skills")).some((f) => f.includes("-broken-")));
    const x = person("xia", ".claude");
    fs.writeFileSync(x.at("gitconfig"), `[url "file://${tmp}/nothing-here"]\n\tinsteadOf = ${url}\n`);
    assert.match(x.pastePs().text, /NOT DONE\. GitHub did not give out the skills/);
  } else console.log("NOT CHECKED: the Windows line, PowerShell is not on this computer");
  console.log("PASS: the pasted line puts the skills in, updates, takes them out, keeps the person's own files and says what is missing");
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}
