// node mcp/test.mjs: talk to the server the way an AI app does.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const server = fileURLToPath(new URL("./server.mjs", import.meta.url));
const game = fs.mkdtempSync(path.join(os.tmpdir(), "game-"));
fs.writeFileSync(path.join(game, "project.godot"), "");

const call = (name, args = {}) => ({ method: "tools/call", params: { name, arguments: args } });
const asks = [
  { method: "initialize", params: {} },
  { method: "tools/list" },
  call("list_skills", { words: "feel" }),
  call("get_skill", { name: "feel-tricks" }),
  call("get_skill", { name: "feel-tricks", file: "../../../../README.md" }),
  call("add_feel_tricks"),
  call("start_project"),
  call("recommend_skills", { task: "my boss fight feels weak" }),
  call("list_tools"),
  call("add_tool", { name: "feel-tricks" }),
  call("add_tool", { name: "feel-tricks" }),
  call("add_tool", { name: "../.." }),
  call("list_skill_files", { name: "feel-tricks" }),
  call("check_game"),
];
const input = asks.map((a, id) => JSON.stringify({ jsonrpc: "2.0", id, ...a })).join("\n") + "\n";
const out = spawnSync(process.execPath, [server, "--game", game], { input, encoding: "utf8" });
const got = out.stdout.trim().split("\n").map((l) => JSON.parse(l).result);
const text = (n) => got[n].content[0].text;

assert.equal(got[0].serverInfo.name, "ghost-game-skills");
assert.deepEqual(got[1].tools.map((t) => t.name), ["list_skill_files", "check_game", "recommend_skills", "list_tools", "add_tool", "list_skills", "get_skill", "add_feel_tricks", "start_project"]);
assert.match(text(7), /boss-fight-design/);
assert.match(text(8), /feel-tricks: .*add\.py/);
assert.ok(fs.existsSync(path.join(game, "tools", "feel-tricks", "add.py")), text(9));
assert.match(text(10), /kept yours/);
assert.equal(got[11].isError, true, "a made-up tool name must be refused");

assert.match(text(12), /references\/jump\.md/);
assert.match(text(13), /OK GAME\.md/);
assert.match(text(13), /OK feel:/);
for (const name of ["claude-desktop", "claude-code", "cursor", "vscode"]) {
  const template = JSON.parse(fs.readFileSync(new URL(`./configs/${name}.json`, import.meta.url), "utf8"));
  assert.ok((template.mcpServers || template.servers)["ghost-game-skills"].args.includes("--game"), name);
}

// setup.mjs: keeps what is in the app's file, and only writes with --write
const setup = fileURLToPath(new URL("./setup.mjs", import.meta.url));
const config = path.join(game, ".mcp.json");
fs.writeFileSync(config, '{"mcpServers":{"other":{"command":"x"}}}');
const run = (...more) => spawnSync(process.execPath, [setup, "claude-code", "--game", game, ...more], { encoding: "utf8" });
assert.equal(run().status, 0);
assert.ok(!fs.readFileSync(config, "utf8").includes("ghost-game-skills"), "without --write nothing changes");
assert.equal(run("--write").status, 0);
const saved = JSON.parse(fs.readFileSync(config, "utf8")).mcpServers;
assert.ok(saved.other && saved["ghost-game-skills"].args.includes(game));
fs.writeFileSync(config, "not json");
assert.equal(run("--write").status, 1);
assert.equal(fs.readFileSync(config, "utf8"), "not json");
assert.match(text(2), /feel-tricks:/);
assert.match(text(3), /# /);
assert.equal(got[4].isError, true, "a file outside the skill must be refused");
assert.ok(fs.existsSync(path.join(game, "feel", "tricks_jump.gd")), text(5));
assert.ok(fs.existsSync(path.join(game, "GAME.md")), text(6));
// a tools/ folder that links out of the game: nothing may be made there
const linked = fs.mkdtempSync(path.join(os.tmpdir(), "linked-"));
const outside = fs.mkdtempSync(path.join(os.tmpdir(), "outside-"));
fs.symlinkSync(outside, path.join(linked, "tools"), "junction");
const tried = spawnSync(process.execPath, [server, "--game", linked], { input: JSON.stringify({ jsonrpc: "2.0", id: 1, ...call("add_tool", { name: "feel-tricks" }) }) + "\n", encoding: "utf8" });
assert.equal(JSON.parse(tried.stdout).result.isError, true);
assert.deepEqual(fs.readdirSync(outside), [], "nothing may be made outside the game");
fs.rmSync(linked, { recursive: true });
fs.rmSync(outside, { recursive: true });
fs.rmSync(game, { recursive: true });
// The game is made by Remi Studio. A write tool never makes its Godot folder, so Remi can still make it.
const talk = (folder, ...calls) => spawnSync(process.execPath, [server, "--game", folder], { input: calls.map((c, id) => JSON.stringify({ jsonrpc: "2.0", id, ...c })).join("\n") + "\n", encoding: "utf8" })
  .stdout.trim().split("\n").map((l) => JSON.parse(l).result);
const WRITES = [call("start_project"), call("add_tool", { name: "feel-tricks" }), call("add_feel_tricks")];
const MAKE_FIRST = /Make the game with Remi Studio first: node tools\/godot\/cli\.mjs studio op=new/;
const top = fs.mkdtempSync(path.join(os.tmpdir(), "director-"));
const godot = path.join(top, "godot");
// made: the folder the Remi command must name. Remi refuses one that is not empty, like a folder with director/ in it.
const refused = (folder, made = folder) => {
  for (const r of talk(folder, ...WRITES)) {
    assert.equal(r.isError, true, r.content[0].text);
    assert.match(r.content[0].text, MAKE_FIRST);
    assert.ok(r.content[0].text.includes(`folder="${made}"`), r.content[0].text);
  }
  assert.match(talk(folder, call("check_game"))[0].content[0].text, MAKE_FIRST);
};
refused(godot);
assert.ok(!fs.existsSync(godot), "a folder that is not there stays not there");
fs.mkdirSync(path.join(top, "director"));
fs.mkdirSync(godot);
refused(godot);
assert.deepEqual(fs.readdirSync(godot), [], "a Director game with no project.godot yet is left empty");
refused(top, godot);
assert.deepEqual(fs.readdirSync(top).sort(), ["director", "godot"]);

// the Director's plan is the only plan
fs.writeFileSync(path.join(godot, "project.godot"), "");
fs.writeFileSync(path.join(top, "director", "GAME.md"), "# Plan\n");
const [started, looked, tooled] = talk(godot, call("start_project"), call("check_game"), call("add_tool", { name: "feel-tricks" }));
assert.match(started.content[0].text, /director\/GAME\.md.*next_step/s);
assert.deepEqual(fs.readdirSync(godot), ["project.godot", "tools"], "no second GAME.md, BOARD.md or AGENTS.md");
assert.match(looked.content[0].text, /director\/GAME\.md.*next_step/s);
assert.doesNotMatch(looked.content[0].text, /start_project|BOARD\.md:/);
assert.ok(!tooled.isError, tooled.content[0].text);
// pointed at the folder that holds director/ and godot/, the game in godot/ is the game
const [seen, again] = talk(top, call("check_game"), call("add_feel_tricks"));
assert.match(seen.content[0].text, /OK project\.godot/);
assert.ok(!again.isError, again.content[0].text);
assert.ok(fs.existsSync(path.join(godot, "feel")));
assert.deepEqual(fs.readdirSync(top).sort(), ["director", "godot"]);
fs.rmSync(top, { recursive: true });

// someone who uses this studio alone, with no Director, works as before
const alone = fs.mkdtempSync(path.join(os.tmpdir(), "alone-"));
assert.ok(!talk(alone, call("start_project"))[0].isError);
assert.ok(fs.existsSync(path.join(alone, "GAME.md")));
// a file is not a game folder: one plain sentence from every tool that looks
const file = path.join(alone, "project.godot");
fs.writeFileSync(file, "");
for (const r of talk(file, ...WRITES, call("check_game"))) {
  assert.equal(r.isError, true, r.content[0].text);
  assert.match(r.content[0].text, /^.*is a file, not a game folder\..*$/);
}
fs.rmSync(alone, { recursive: true });
console.log("PASS: the MCP server answers, adds the tricks and starts a game");
