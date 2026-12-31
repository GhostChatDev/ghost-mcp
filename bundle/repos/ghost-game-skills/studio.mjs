#!/usr/bin/env node
// The same tools as mcp/server.mjs, one plain command at a time, for coding agents that have a terminal and no MCP (Ghost Code first).
//   node studio.mjs                              the tools, one line each
//   node studio.mjs help TOOL                    what one tool takes, with an example
//   node studio.mjs TOOL '{"json": 1}'           run it; the game is the one you are in
//   node studio.mjs TOOL @args.json              a long or many-quoted input from a file
//   node studio.mjs TOOL ... --game FOLDER       another game folder
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { ROOT, toolsFor } from "./mcp/tools.mjs";

const MOST = 5500; // letters: Ghost Code reads about 6,000 of a command's output
const SELF = fileURLToPath(import.meta.url);
const words = process.argv.slice(2);
const at = words.findIndex((w) => w === "--game" || w.startsWith("--game="));
const given = at < 0 ? undefined : words[at] === "--game" ? words.splice(at, 2)[1] : words.splice(at, 1)[0].slice("--game=".length) || undefined;
const [name, input, ...more] = words;

function say(text, code = 0) {
  if (text.length > MOST) {
    const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "skills-")), "answer.txt");
    fs.writeFileSync(file, text);
    text = `${text.slice(0, MOST)}\n... the rest is in ${file}`;
  }
  process.stdout.write(`${text}\n`);
  process.exitCode = code;
}

// The game around this folder: the nearest one upward. Else godot/ here, or godot/ next to a director/ above.
function around(here) {
  const has = (...parts) => fs.existsSync(path.join(...parts));
  for (let dir = here; ; dir = path.dirname(dir)) {
    if (has(dir, "project.godot")) return dir;
    if ((dir === here || has(dir, "director")) && has(dir, "godot", "project.godot")) return path.join(dir, "godot");
    if (dir === path.dirname(dir)) return here;
  }
}

// The game: --game, else the one around the folder you are in. Never the studio's own folder.
function gameFolder() {
  const game = given === undefined ? around(path.resolve(".")) : path.resolve(given);
  const real = fs.existsSync(game) ? fs.realpathSync(game) : game;
  return real === ROOT || real.startsWith(ROOT + path.sep) ? null : game;
}

function argsOf(tool, raw) {
  let got = {};
  if (raw !== undefined) {
    const file = raw.startsWith("@") ? raw.slice(1) : "";
    let text = raw;
    if (file) {
      // Windows may write a mark at the start of a file, which is not part of the JSON
      try { text = fs.readFileSync(file, "utf8").replace(/^\uFEFF/, ""); } catch { throw new Error(`I cannot read the file ${file}.`); }
    }
    try { got = JSON.parse(text); } catch { throw new Error(file ? `The file ${file} does not hold JSON.` : `This is not JSON. Put it in a file and write: ${tool.name} @args.json`); }
    if (!got || typeof got !== "object" || Array.isArray(got)) throw new Error('The input is one JSON object, like {"name": "feel-tricks"}.');
  }
  const { properties, required = [] } = tool.inputSchema;
  const takes = Object.keys(properties).join(", ") || "nothing";
  const extra = Object.keys(got).find((k) => !Object.hasOwn(properties, k));
  if (extra) throw new Error(`${tool.name} does not take "${extra}". It takes: ${takes}.`);
  const missing = required.find((k) => !got[k]);
  if (missing) throw new Error(`${tool.name} needs "${missing}". See: node studio.mjs help ${tool.name}`);
  return got;
}

const tools = toolsFor(gameFolder(), "This is the studio's own folder. Go to your game's folder, or add --game FOLDER,");

function help(tool) {
  const { properties, required = [] } = tool.inputSchema;
  const inputs = Object.keys(properties).map((k) => `  ${k} (${properties[k].type}, ${required.includes(k) ? "needed" : "may be left out"})`);
  const call = [`node "${SELF}"`, tool.name, tool.example && `'${JSON.stringify(tool.example)}'`, given !== undefined && `--game "${given}"`];
  return [`${tool.name}: ${tool.description}`, ...(inputs.length ? ["Inputs:", ...inputs] : ["No inputs."]), `Example: ${call.filter(Boolean).join(" ")}`].join("\n");
}

const wanted = name === "help" ? input : name;
const tool = tools.find((t) => t.name === wanted);
if (at >= 0 && given === undefined) say("--game needs a folder.", 1);
else if (!wanted) {
  say(["Ghost Game Skills: how to make games, and ready code for them. Begin with: recommend_skills",
    ...tools.map((t) => `- ${t.name}: ${t.description}`),
    "Run: node studio.mjs TOOL '{json}' (or @args.json), from the game folder. What a tool takes: node studio.mjs help TOOL"].join("\n"));
} else if (!tool) say(`There is no tool ${JSON.stringify(wanted)}. There are: ${tools.map((t) => t.name).join(", ")}.`, 1);
else if (name === "help") say(help(tool));
else if (more.length) say("Too many words. The JSON stands between single quotes, or in a file: @args.json", 1);
else {
  try { say(tool.run(argsOf(tool, input))); } catch (err) { say(err.message.trim(), 1); }
}
