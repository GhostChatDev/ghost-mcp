// node mcp/studio-test.mjs: the terminal door, run the way a coding agent runs it.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const studio = path.join(root, "studio.mjs");
const server = path.join(root, "mcp", "server.mjs");
const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "studio-")));
const game = path.join(tmp, "my game");
fs.mkdirSync(game);
fs.writeFileSync(path.join(game, "project.godot"), "");

const run = (words, cwd = game) => spawnSync(process.execPath, [studio, ...words], { cwd, encoding: "utf8" });
const good = (words, cwd) => {
  const r = run(words, cwd);
  assert.equal(r.status, 0, `${words.join(" ")}: ${r.stdout}${r.stderr}`);
  return r.stdout;
};
const bad = (words, say, cwd) => {
  const r = run(words, cwd);
  assert.equal(r.status, 1, `${words.join(" ")} must fail: ${r.stdout}${r.stderr}`);
  assert.equal(r.stderr, "", r.stderr);
  assert.match(r.stdout, say);
  assert.equal(r.stdout.trim().split("\n").length, 1, `one sentence: ${r.stdout}`);
};

const mcp = spawnSync(process.execPath, [server], { input: '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n', encoding: "utf8" });
const tools = JSON.parse(mcp.stdout).result.tools;
assert.equal(tools.length, 9);
assert.deepEqual(Object.keys(tools[0]), ["name", "description", "inputSchema"], "MCP answers carry nothing extra");

// the list is the MCP table, one line each
const list = good([]);
assert.deepEqual(list.split("\n").filter((l) => l.startsWith("- ")), tools.map((t) => `- ${t.name}: ${t.description}`));
assert.equal(good(["help"]), list);

for (const t of tools) {
  // the example in help works when pasted into a shell
  const help = good(["help", t.name]);
  for (const key of Object.keys(t.inputSchema.properties)) assert.ok(help.includes(key), `${t.name}: ${key}`);
  const example = help.split("\n").find((l) => l.startsWith("Example: ")).slice("Example: ".length);
  const pasted = spawnSync("sh", ["-c", example], { cwd: game, encoding: "utf8" });
  assert.equal(pasted.status, 0, `${example}: ${pasted.stdout}${pasted.stderr}`);
  bad([t.name, '{"zzz": 1}'], /zzz/);
}
assert.ok(fs.existsSync(path.join(game, "feel", "tricks_jump.gd")));
assert.ok(fs.existsSync(path.join(game, "GAME.md")));
assert.ok(fs.existsSync(path.join(game, "tools", "feel-tricks", "add.py")));

bad(["nope"], /There is no tool "nope"\. There are: list_skill_files/);
bad(["help", "nope"], /There is no tool "nope"/);
bad(["get_skill"], /get_skill needs "name"/);
bad(["get_skill", "{name}"], /not JSON/);
bad(["get_skill", "[1]"], /one JSON object/);
bad(["get_skill", '{"name":"feel-tricks"}', "more"], /Too many words/);
bad(["get_skill", "@nothing.json"], /I cannot read the file nothing\.json\./);
bad(["check_game", "--game"], /--game needs a folder/);
bad(["get_skill", '{"name":"no-such"}'], /No skill called no-such/);

// input from a file, and another game folder
fs.writeFileSync(path.join(tmp, "in.json"), '{"words": "feel"}');
assert.match(good(["list_skills", "@in.json"], tmp), /feel-tricks:/);
const other = path.join(tmp, "other");
assert.match(good(["check_game", "--game", game], tmp), /OK project\.godot/);
bad(["start_project", "--game", other], /Make the game with Remi Studio first/, tmp);
assert.ok(!fs.existsSync(other));
assert.ok(good(["help", "add_tool", "--game", game], tmp).includes(`--game "${game}"`));

// from the folder that holds godot/, the Godot game is the game
const top = path.join(tmp, "top");
fs.mkdirSync(path.join(top, "godot"), { recursive: true });
fs.writeFileSync(path.join(top, "godot", "project.godot"), "");
good(["add_feel_tricks"], top);
assert.ok(fs.existsSync(path.join(top, "godot", "feel")));
assert.ok(!fs.existsSync(path.join(top, "feel")));

// from a folder inside the game, the game is found, so a second plan is never written below it
const made = path.join(tmp, "made");
const scenes = path.join(made, "godot", "scenes");
const art = path.join(made, "art");
for (const dir of [scenes, art, path.join(made, "director")]) fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(made, "godot", "project.godot"), "");
fs.writeFileSync(path.join(made, "director", "GAME.md"), "# Plan\n");
for (const dir of [scenes, art]) {
  assert.match(good(["start_project"], dir), /director\/GAME\.md/);
  assert.deepEqual(fs.readdirSync(dir), []);
  assert.match(good(["check_game"], dir), /OK project\.godot/);
}

// Windows writes a mark at the start of a file; --game=FOLDER means the same as --game FOLDER
fs.writeFileSync(path.join(tmp, "bom.json"), '\uFEFF{"words": "feel"}');
assert.match(good(["list_skills", "@bom.json"], tmp), /feel-tricks:/);
fs.writeFileSync(path.join(tmp, "broken.json"), "{words}");
bad(["list_skills", "@broken.json"], /The file broken\.json does not hold JSON\./, tmp);
assert.match(good(["check_game", `--game=${game}`], tmp), /OK project\.godot/);
bad(["check_game", "--game="], /--game needs a folder/);
bad(["check_game", "--game", path.join(game, "project.godot")], /is a file, not a game folder/);

// nothing is written into the studio itself, reading still works there
for (const name of ["start_project", "add_feel_tricks"]) bad([name], /studio's own folder/, root);
assert.match(good(["list_tools"], root), /feel-tricks/);

// a long answer is cut and the rest is in a file
const long = good(["list_skills"]);
assert.ok(long.length < 6000, String(long.length));
assert.ok(fs.statSync(long.trim().split(" the rest is in ")[1]).size > 6000);

fs.rmSync(tmp, { recursive: true });
console.log("PASS: the terminal door runs the same nine tools as the MCP server");
