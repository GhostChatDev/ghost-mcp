// node mcp/files-test.mjs: every file a skill names can be read, over MCP and in a terminal, copied into a game
// and used; nothing leads outside; check.py goes red when a skill names a file that is not there.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "files-")));
const game = path.join(tmp, "game");
fs.mkdirSync(game);
fs.writeFileSync(path.join(game, "project.godot"), "");

const ask = (calls, at = root, folder = game) => spawnSync(process.execPath, [path.join(at, "mcp", "server.mjs"), "--game", folder], {
  input: calls.map(([name, args], id) => JSON.stringify({ jsonrpc: "2.0", id, method: "tools/call", params: { name, arguments: args } })).join("\n") + "\n",
  encoding: "utf8", maxBuffer: 1 << 27,
}).stdout.trim().split("\n").map((l) => JSON.parse(l).result);

// every skill and every page of it, and each file name in them
const NAMED = /(?<![\w./*<>{}-])((?:[\w.$<>-]+\/)*[\w-][\w.-]*\.(?:json|txt|gdshader|gd|py|mjs|md))(?![\w/*-])/g;
const notOurs = new Set(fs.readFileSync(path.join(root, "scripts", "not-our-files.txt"), "utf8").split("\n").filter((l) => !l.startsWith("#")).join(" ").split(/\s+/));
const skills = fs.readdirSync(path.join(root, "skills"), { recursive: true }).filter((f) => f.endsWith("SKILL.md")).map((f) => path.join(root, "skills", path.dirname(f)));
assert.ok(skills.length > 150);
const wanted = [];
for (const dir of skills) {
  if (dir.endsWith("game-docs")) continue; // its templates name files that are made in the game
  const names = new Set();
  for (const page of fs.readdirSync(dir, { recursive: true }).filter((f) => f.endsWith(".md"))) {
    const text = fs.readFileSync(path.join(dir, page), "utf8").replace(/https?:\/\/[^\s)`"]+/g, " ");
    for (const m of text.matchAll(NAMED)) {
      const file = m[1].replace(/^(.*skill>\/|SKILL_FOLDER\/|\$skill_dir\/|\.\/)/, "");
      if (!notOurs.has(file) && !/[<>]/.test(file)) names.add(file);
    }
  }
  for (const file of names) wanted.push(["get_skill", { name: path.basename(dir), file }]);
}
assert.ok(wanted.length > 300, String(wanted.length));
const lost = ask(wanted).flatMap((r, i) => (r.isError ? [`${wanted[i][1].name}: ${wanted[i][1].file}: ${r.content[0].text}`] : []));
assert.deepEqual(lost, [], `${lost.length} of ${wanted.length} named files cannot be read`);

// the same in a terminal, one of each kind
const studio = (name, file) => spawnSync(process.execPath, [path.join(root, "studio.mjs"), "get_skill", JSON.stringify({ name, file })], { cwd: game, encoding: "utf8" });
for (const [name, file] of [["painted-figures-by-code", "scripts/recipes/baker.txt"], ["bake-sprites-from-code", "baker.txt"], ["bake-sprites-from-code", "painted.gdshader"],
  ["six-elements", "elements.json"], ["combat-design", "duel_lab.py"], ["weight-in-every-move", "figure2d.gd"], ["threejs-3d", "docs/repositories.md"], ["godot-physics", "../godot-nodes-scenes/scripts/check_godot_project.py"]]) {
  const r = studio(name, file);
  assert.equal(r.status, 0, `${name} ${file}: ${r.stdout}${r.stderr}`);
}
assert.match(ask([["list_skill_files", { name: "painted-figures-by-code" }]])[0].content[0].text, /scripts\/recipes\/baker\.txt/);

// no way out of the skills folder
const BAD = ["/etc/passwd", "../../../README.md", "../../../AGENTS.md", "scripts/../../../../AGENTS.md", "..\\..\\..\\README.md", "../../not-our-files.txt",
  "scripts/recipes/baker.txt\u0000.md", "\uFF0E\uFF0E/\uFF0E\uFF0E/README.md", "server.mjs", "example.png", "", ".", ".."];
ask(BAD.map((file) => ["get_skill", { name: "painted-figures-by-code", file: file || " " }])).forEach((r, i) => assert.equal(r.isError, true, `${JSON.stringify(BAD[i])} must be refused: ${r.content[0].text.slice(0, 80)}`));
const copy = path.join(tmp, "copy");
fs.cpSync(root, copy, { recursive: true, filter: (p) => ![".git", "site", "docs"].includes(path.relative(root, p)) });
const linked = path.join(copy, "skills", "2-motion-and-scenes", "feel-tricks");
fs.writeFileSync(path.join(tmp, "secret.md"), "secret");
fs.symlinkSync(path.join(tmp, "secret.md"), path.join(linked, "leak.md"));
fs.symlinkSync(tmp, path.join(linked, "out"), "junction");
for (const r of ask([["get_skill", { name: "feel-tricks", file: "leak.md" }], ["get_skill", { name: "feel-tricks", file: "out/secret.md" }]], copy)) assert.equal(r.isError, true, r.content[0].text);

// add_tool copies the folders inside scripts/ and the Godot checks in assets/
const [added, checks] = ask([["add_tool", { name: "painted-figures-by-code" }], ["add_tool", { name: "godot-audio" }]]);
assert.ok(!added.isError && !checks.isError, added.content[0].text + checks.content[0].text);
assert.match(added.content[0].text, /added tools\/painted-figures-by-code\/recipes\/baker\.txt/);
assert.ok(fs.existsSync(path.join(game, "tools", "godot-audio", "assets", "check_audio_buses.gd")));
assert.match(ask([["add_tool", { name: "painted-figures-by-code" }]])[0].content[0].text, /kept yours: tools\/painted-figures-by-code\/recipes\/baker\.txt/);
// a folder inside tools/ that links out of the game: nothing lands there
const trap = path.join(tmp, "trap");
const outside = path.join(tmp, "outside");
fs.mkdirSync(path.join(trap, "tools", "painted-figures-by-code"), { recursive: true });
fs.mkdirSync(outside);
fs.writeFileSync(path.join(trap, "project.godot"), "");
fs.symlinkSync(outside, path.join(trap, "tools", "painted-figures-by-code", "recipes"), "junction");
assert.equal(ask([["add_tool", { name: "painted-figures-by-code" }]], root, trap)[0].isError, true);
assert.deepEqual(fs.readdirSync(outside), []);

// really use it: paint the baker with the copied scripts
const tool = path.join(game, "tools", "painted-figures-by-code");
const out = path.join(tmp, "painted");
if (spawnSync("python3", ["-c", "import numpy, PIL"]).status === 0) {
  const painted = spawnSync("python3", ["-B", path.join(tool, "paint_figure.py"), out, path.join(tool, "recipes", "baker.txt"), "--px", "200"], { encoding: "utf8", timeout: 90000 });
  assert.equal(painted.status, 0, painted.stdout + painted.stderr);
  assert.ok(fs.statSync(path.join(out, "baker_stand.png")).size > 2000, painted.stdout);
} else console.log("NOT RUN: painting the baker needs numpy and Pillow");

// a file where a folder is needed: said plainly, and no half copy
for (const at of ["recipes", ""]) {
  const half = fs.mkdtempSync(path.join(tmp, "half-"));
  const file = path.join(half, "tools", "painted-figures-by-code", at);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, "mine");
  fs.writeFileSync(path.join(half, "project.godot"), "");
  const [r] = ask([["add_tool", { name: "painted-figures-by-code" }]], root, half);
  const said = r.content[0].text;
  assert.equal(r.isError, true, said);
  assert.match(said, /tools\/painted-figures-by-code.*is a file.*nothing was copied/);
  assert.ok(!said.includes(tmp) && !said.includes(root), said);
  assert.equal(fs.readFileSync(file, "utf8"), "mine");
  assert.deepEqual(fs.readdirSync(path.join(half, "tools"), { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).map((e) => e.name), [path.basename(file)]);
}

// copied tools run where they land: they find another skill's tool and their own data there
const run = path.join(tmp, "run");
fs.mkdirSync(run);
fs.writeFileSync(path.join(run, "project.godot"), "");
const at = (name, file) => path.join(run, "tools", name, file);
const python = (...args) => spawnSync("python3", ["-B", ...args], { cwd: run, encoding: "utf8", timeout: 60000 });
const lines = ask(["bake-sprites-from-code", "game-ideas", "six-elements", "studio-project"].map((name) => ["add_tool", { name }]), root, run);
for (const r of lines) assert.ok(!r.isError, r.content[0].text);
const hasNumpy = spawnSync("python3", ["-c", "import numpy, PIL"]).status === 0;
if (hasNumpy) {
  const alone = python(at("bake-sprites-from-code", "bake_painted.py"), "--help");
  assert.match(alone.stderr, /add_tool painted-figures-by-code/);
  assert.doesNotMatch(alone.stderr, /Traceback/);
  ask([["add_tool", { name: "painted-figures-by-code" }]], root, run);
  const both = python(at("bake-sprites-from-code", "bake_painted.py"), "--help");
  assert.equal(both.status, 0, both.stderr);
} else console.log("NOT RUN: bake_painted needs numpy and Pillow");
for (const [name, file, ...args] of [["game-ideas", "idea_dice.py", "throw", "42", path.join(tmp, "ideas")], ["studio-project", "start.py", run], ["six-elements", "make_sounds.py", path.join(tmp, "sounds")]]) {
  const r = python(at(name, file), ...args);
  assert.equal(r.status, 0, `${name}/${file}: ${r.stdout}${r.stderr}`);
}

// check.py: red for a named file that is not there
const check = () => spawnSync("python3", ["-B", path.join(copy, "check.py")], { encoding: "utf8" });
fs.rmSync(path.join(linked, "leak.md"));
fs.rmSync(path.join(linked, "out"));
assert.doesNotMatch(check().stdout, /names/);
const page = path.join(linked, "SKILL.md");
const before = fs.readFileSync(page, "utf8");
for (const gone of ["scripts/add_gone.py", "gone_shader.gdshader", "references/gone.txt", "scripts/recipes/gone.json", "../godot-audio/scripts/gone.gd", "GONE_PAGE.md"]) {
  fs.writeFileSync(page, `${before}\nRun \`${gone}\`.\n`);
  const r = check();
  assert.equal(r.status, 1, `${gone}: ${r.stdout}`);
  assert.ok(r.stdout.includes(`names ${gone}`), `${gone}: ${r.stdout}`);
}
fs.writeFileSync(page, before);
fs.rmSync(tmp, { recursive: true });
console.log(`PASS: ${wanted.length} named files can be read, the baker is painted from a copy, nothing leads outside, check.py sees a lost file`);
