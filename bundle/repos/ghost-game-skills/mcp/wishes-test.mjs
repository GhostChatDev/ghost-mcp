// node mcp/wishes-test.mjs: plain wishes get the right skill first with a short why, and the studio table in
// our-game-formula names only real tools (NERIN_COMET and NERIN_DIRECTOR say where the studios are).
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { toolsFor } from "./tools.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const recommend = (task) => toolsFor(null).find((t) => t.name === "recommend_skills").run({ task });

// What a person who does not program says, and the skill we agreed it needs. Written before the matching.
const WISHES = [
  ["I want my game in 3D", "godot-3d-essentials"],
  ["add touch controls so I can play with my fingers", "phone-game-fit"],
  ["my game needs a story where people talk", "dialogue-systems"],
  ["how do I save how far I got", "save-systems"],
  ["it is slow on my phone", "performance-optimization"],
  ["enemies should chase me", "game-ai"],
  ["make the first level", "level-design"],
  ["I want water that moves", "godot-shaders"],
  ["make the pictures look better", "film-look-improve"],
  ["add some sounds", "game-sound-by-code"],
  ["I want a big boss at the end", "boss-fight-design"],
  ["put it on my phone", "godot-export"],
  ["my caracter looks ugly", "character-design-for-games"],
  ["the jumping feels wierd", "feel-tricks"],
  ["the enimies dont folow me", "game-ai"],
  ["how do i make musik", "game-sound-by-code"],
  ["put my game on steem", "steam-publish"],
  ["it crashes and i dont know why", "godot-gdscript-headless-testing"],
  ["i have no idea what game to make", "game-ideas"],
  ["two people should play together online", "multiplayer-with-colyseus"],
];
const first = (task) => recommend(task).split("\n")[0];
const wrong = WISHES.filter(([wish, skill]) => !new RegExp(`(?<![\\w-])${skill}(?![\\w-])`).test(first(wish)));
console.log(`wishes right: ${WISHES.length - wrong.length} of ${WISHES.length}`);
assert.deepEqual(wrong.map(([wish, skill]) => `${wish} -> ${skill}, got: ${first(wish)}`), []);
const all = new Set(fs.readdirSync(path.join(root, "skills"), { recursive: true }).filter((f) => f.endsWith("SKILL.md")).map((f) => path.basename(path.dirname(f))));
for (const [wish] of WISHES) {
  const line = first(wish);
  assert.match(line, /^[a-z0-9-]+(, [a-z0-9-]+)*: \S.{5,}$/, `${wish}: ${line}`);
  assert.ok(line.length <= 170, `one short line: ${line}`);
  for (const name of line.split(":")[0].split(", ")) assert.ok(all.has(name), name);
}
// a real word is never turned into another word
for (const [wish, not] of [["snow falling", "performance"], ["when you die start again from the flag", "film-look"], ["nothing happens when i hit stuff", "stiff"],
  ["chat", "game-ai"], ["star", "level-design"]]) {
  assert.doesNotMatch(recommend(wish), /read as/, wish);
  assert.ok(!first(wish).includes(not), `${wish}: ${first(wish)}`);
}
// a spelling guess says what it read, and says not sure when the answer hangs on it alone
assert.match(first("the enimies dont folow me"), /: not sure, .*enimies read as enemy/);
assert.match(first("my caracter looks ugly"), /caracter read as character/);
assert.doesNotMatch(first("my caracter looks ugly"), /not sure/);
// more plain wishes: kinds of game however they are said or spelled, a second need beside the hero or the phone
const MORE = [
  ["a platform game", "platformer"], ["platfomer", "platformer"], ["puzzel game", "puzzle"], ["rogue like", "roguelike"], ["a card game", "card-game"],
  ["tower defence", "tower-defense"], ["visual novel", "visual-novel"],
  ["the guy cant get up the ledge", "platformer"], ["bad guys are too dumb", "game-ai"], ["double jmp", "feel-tricks"], ["a racing game", "game-genres"],
  ["translate to spanish", "dialogue-systems"], ["localization", "dialogue-systems"],
  ["my hero slides like hes on ice", "godot-2d-movement"], ["i cant hear anything when jumping", "game-sound-by-code"],
  ["a shop where you buy swords", "rpg"], ["turn based battles like the old monster games", "rpg"], ["fishing game", "prototype-fast"], ["a quiz", "prototype-fast"], ["how do i put it on google play", "godot-export"],
  ["the gmae is laggy on old phones", "performance-optimization"], ["hero walks through walls", "godot-physics"],
  ["it keeps lagging", "performance-optimization"], ["when you die start again from the flag", "save-systems"],
  // the gray-box step of the formula, by its title and by its other spellings
  ["Gray boxes: make moving and hitting feel good", "prototype-fast"], ["grey box first", "prototype-fast"], ["greyboxing the level", "prototype-fast"], ["a graybox", "prototype-fast"],
];
const missed = MORE.filter(([wish, skill]) => !new RegExp(`(?<![\\w-])${skill}(?![\\w-])`).test(first(wish)));
assert.deepEqual(missed.map(([wish, skill]) => `${wish} -> ${skill}, got: ${first(wish)}`), []);
assert.doesNotMatch(recommend("rogue like"), /Not understood/);
// a word far down a description is read too
assert.match(recommend("yarn spinner barks"), /dialogue-systems/);
// every skill the data names is here
const data = fs.readFileSync(path.join(root, "skills", "WISHES.md"), "utf8");
for (const row of data.split("\n").filter((l) => l.startsWith("| ") && !/^\| (A person says|---)/.test(l))) {
  for (const name of row.split("|")[2].trim().split(", ")) assert.ok(all.has(name), `skills/WISHES.md names ${name}`);
}
// honest about what it does not know
for (const nothing of ["zzgrblx qqvvk", "", "the a of"]) {
  assert.match(recommend(nothing), /^I found nothing/, JSON.stringify(nothing));
}
assert.match(recommend("a boss with zzgrblx"), /^boss-fight-design.*\n(.*\n)*Not understood: zzgrblx$/);

// The exam: four wishes for every skill (plain, developer, sloppy, busy), written by AIs that never saw the words we match with.
// Never copy one of them into skills/ASKS.md or skills/WISHES.md: then it would test nothing.
const { recommender } = await import("./recommend.mjs");
const places = new Map(fs.readdirSync(path.join(root, "skills"), { recursive: true }).filter((f) => f.endsWith("SKILL.md")).map((f) => [path.basename(path.dirname(f)), path.join(root, "skills", path.dirname(f))]));
const ask = recommender(root, places);
const exam = JSON.parse(fs.readFileSync(path.join(root, "mcp", "exam", "wishes.json"), "utf8"));
const engineFor = (skill) => skill.match(/^(godot|unity(?!-and)|unreal|roblox|phaser|threejs|pixijs|love2d|defold|pygame|bevy|ebitengine|littlejs)/)?.[1] || "";
let good = 0, best = 0, named_ = 0, wishes = 0;
for (const [skill, asked] of Object.entries(exam)) for (const wish of asked) {
  const got = ask(wish, engineFor(skill)).split("\n").filter((l) => /^[a-z0-9-]+: /.test(l)).map((l) => l.split(":")[0]);
  wishes++; named_ += got.length; good += got.includes(skill); best += got[0] === skill;
  assert.ok(got.length <= 3, `${wish}: at most three skills, never a pile`);
}
console.log(`exam: the right skill is named for ${good} of ${wishes} wishes, first for ${best}; ${(named_ / wishes).toFixed(1)} skills named each time`);
assert.ok(good / wishes > 0.9 && best / wishes > 0.75, "the exam got worse");
for (const text of Object.values(exam).flat()) assert.ok(!fs.readFileSync(path.join(root, "skills", "ASKS.md"), "utf8").includes(`/ ${text} /`), `an exam wish stands in ASKS.md: ${text}`);
// no false alarm: what has nothing to do with games gets no skill, or one honest guess
const OTHER = ["bake a chocolate cake", "write a letter to my landlord", "fix the login of my web shop", "summarise this pdf", "translate this email to french", "my printer does not print", "make an excel sheet of my costs", "book a flight to rome",
  "deploy my flask api to a server", "hello", "thanks that works", "my dog is sick", "make a logo for my coffee shop", "plan my wedding", "sort this list of names", "why is the sky blue", "set up a postgres database", "clean the kitchen", "what should i wear today"];
const fooled = OTHER.filter((w) => !/^I found nothing|not sure, .*\nNothing here fits well/s.test(ask(w)));
assert.deepEqual(fooled, [], "false alarms");
const shy = Object.values(exam).flat().filter((w) => /Nothing here fits well|^I found nothing/.test(ask(w))).length;
console.log(`unsure about ${shy} of ${wishes} game wishes`); assert.ok(shy / wishes < 0.08, "too shy about real wishes");
// the engine of the game folder decides, an engine that is named decides more
assert.match(ask("he falls through the floor", "unity"), /^unity-/);
assert.match(ask("he falls through the floor", "godot"), /^godot-/);
assert.match(ask("in Roblox he falls through the floor", "godot"), /^roblox-/);
assert.match(ask("my jump feels floaty"), /\nRead now: skills\/[a-z0-9-]+\/[a-z0-9-]+\/SKILL\.md/);

// The table: which studio tool does each step, checked against the studios themselves
const text = fs.readFileSync(path.join(root, "skills", "0-start-here", "our-game-formula", "SKILL.md"), "utf8");
const table = text.split("## Which tool does each step")[1].split("\n## ")[0].split("\n").filter((l) => l.startsWith("|"))
  .map((l) => l.split("|").slice(1, -1).map((c) => c.trim()));
const head = table[0];
assert.deepEqual(head, ["Step", "Nerin Director", "Comet Kit", "Remi Studio", "Ghost Game Skills"]);
const steps = table.slice(2).filter((r) => r[0] !== "In a terminal");
assert.deepEqual(steps.map((r) => r[0].split(" ")[0]), ["1", "2", "3", "4", "5", "6", "7", "8"], "one row for each step of the formula");
const named = (studio) => steps.flatMap((r) => [...r[head.indexOf(studio)].matchAll(/`([^`]+)`/g)].map((m) => m[1].split(" ")));
const doors = table.find((r) => r[0] === "In a terminal");
const door = (studio) => doors[head.indexOf(studio)].match(/`node ([^ `]+) TOOL/)[1];

const found = (env, file, names) => [process.env[env], ...names.map((n) => path.join(root, "..", n))].filter(Boolean).find((d) => fs.existsSync(path.join(d, file)));
const away = fs.mkdtempSync(path.join(os.tmpdir(), "wishes-"));
const listed = (dir, server, more) => JSON.parse(spawnSync(process.execPath, [path.join(dir, server), ...more], { cwd: away, encoding: "utf8", timeout: 30000,
  input: '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n' }).stdout.split("\n")[0]).result.tools.map((t) => t.name);
const studios = {
  "Ghost Game Skills": [root, "mcp/server.mjs", []],
  "Comet Kit": [found("NERIN_COMET", "mcp/server.mjs", ["comet-kit", "comet"]), "mcp/server.mjs", ["--out", away]],
  "Nerin Director": [found("NERIN_DIRECTOR", "lib/tools.mjs", ["nerin-director", "nerin"]), "server.mjs", []],
};
for (const [studio, [dir, server, more]] of Object.entries(studios)) {
  if (!dir) { console.log(`NOT CHECKED: ${studio} is not on this computer`); continue; }
  const tools = listed(dir, server, more);
  assert.ok(named(studio).length, studio);
  for (const [name] of named(studio)) {
    assert.ok(tools.includes(name), `${studio} has no tool ${name}`);
    const help = spawnSync(process.execPath, [path.join(dir, door(studio)), "help", name], { cwd: away, encoding: "utf8", timeout: 30000 });
    assert.equal(help.status, 0, `${studio} in a terminal: ${name}: ${help.stdout}${help.stderr}`);
  }
}
// Remi Studio has no list here: its names are checked against what Nerin Director's steps use
const nerin = studios["Nerin Director"][0];
if (nerin) {
  const steps_ = fs.readFileSync(path.join(nerin, "steps.json"), "utf8");
  for (const [name, op] of named("Remi Studio")) assert.ok(new RegExp(`"${name} ${op}[" ]`).test(steps_), `Nerin's steps do not use Remi's ${name} ${op}`);
  assert.ok(fs.readFileSync(path.join(nerin, "lib", "connect_apps.mjs"), "utf8").includes(`"${door("Remi Studio")}"`));
} else console.log("NOT CHECKED: Remi Studio's names, without Nerin Director's steps");
fs.rmSync(away, { recursive: true });
console.log("PASS: plain wishes find the right skill, and the studio table names real tools");
