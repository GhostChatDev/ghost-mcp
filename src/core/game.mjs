// What is in the game folder, and when a tool may write there.
// Remi Studio makes the game. Nerin Director keeps the plan in director/, in the game folder or beside it.
import fs from "node:fs";
import path from "node:path";

const near = (game, ...names) => [game, path.dirname(game)].map((d) => path.join(d, ...names)).find((p) => fs.existsSync(p));
const has = (game, file) => fs.existsSync(path.join(game, file));

// With a Director, a folder that holds director/ and godot/ means the game in godot/.
export const gameIn = (folder) => (!has(folder, "project.godot") && has(folder, "director") && has(folder, "godot/project.godot") ? path.join(folder, "godot") : folder);

const notAFolder = (game) => (fs.existsSync(game) && !fs.statSync(game).isDirectory() ? `"${game}" is a file, not a game folder. Give the folder that holds the game.` : "");

// The Director's plan, when there is one.
export const directorPlan = (game) => near(game, "director", "GAME.md");

// Why nothing may be written yet, or "". A write tool never makes the game's folder: Remi needs it empty or not there.
export function notYet(game) {
  if (notAFolder(game)) return notAFolder(game);
  if (fs.existsSync(game) && (has(game, "project.godot") || !near(game, "director"))) return "";
  // Remi refuses a folder that is not empty, so beside a director/ inside it the game goes in godot/.
  const made = has(game, "director") ? path.join(game, "godot") : game;
  return `Make the game with Remi Studio first: node tools/godot/cli.mjs studio op=new kind=KIND folder="${made}" (run it in the remi-2d-and-3d-studio folder; over MCP it is the studio tool with op "new").`;
}

const THE_PLAN = "The plan is director/GAME.md and the Director gives the step (ask it with next_step).";

// Says what is there. Changes nothing.
export function checkGame(game) {
  if (notAFolder(game)) throw new Error(notAFolder(game));
  const wait = notYet(game);
  if (wait) return `MISSING project.godot: ${wait}`;
  const planned = directorPlan(game);
  const rows = [
    ["project.godot", "a Godot game", "no Godot project here"],
    ...(planned ? [] : [["GAME.md", "the one-page game plan", "run start_project"], ["BOARD.md", "the task board", "run start_project"]]),
    ["feel", "the feel tricks", "run add_feel_tricks"],
  ].map(([file, what, fix]) => (has(game, file) ? `OK ${file}: ${what}` : `MISSING ${file}: ${fix}`));
  if (planned) rows.splice(1, 0, `OK director/GAME.md: ${THE_PLAN} No GAME.md or BOARD.md is needed here.`);
  return rows.join("\n");
}

export const planElsewhere = `${THE_PLAN} No second GAME.md or BOARD.md was written.`;

// Which engine the game in this folder uses, by the files every such project has. "" when there is none or it cannot tell.
export function engineOf(folder) {
  const read = (file) => { try { return fs.readFileSync(file, "utf8"); } catch { return ""; } };
  for (let dir = path.resolve(folder), up = 0; up < 3; dir = path.dirname(dir), up++) {
    let names;
    try { names = fs.readdirSync(dir); } catch { continue; }
    const is = (n) => names.includes(n);
    if (is("project.godot")) return "godot";
    if (is("Assets") && is("ProjectSettings")) return "unity";
    if (names.some((n) => n.endsWith(".uproject"))) return "unreal";
    if (is("default.project.json") || names.some((n) => /\.rbxlx?$/.test(n))) return "roblox";
    if (is("game.project")) return "defold";
    if (is("main.lua") && /\blove\./.test(read(path.join(dir, "main.lua")))) return "love2d";
    if (/^\s*bevy\s*=/m.test(read(path.join(dir, "Cargo.toml")))) return "bevy";
    if (/hajimehoshi\/ebiten/.test(read(path.join(dir, "go.mod")))) return "ebitengine";
    const needs = read(path.join(dir, "package.json"));
    for (const [word, engine] of [["phaser", "phaser"], ["three", "threejs"], ["pixi.js", "pixijs"], ["littlejsengine", "littlejs"]]) if (needs.includes(`"${word}":`)) return engine;
    if (needs) return ""; // a web project of another kind: what lies above it is not the game
    if (names.some((n) => n.endsWith(".py") && /^\s*(import|from) pygame/m.test(read(path.join(dir, n))))) return "pygame";
    if (is(".git")) return "";
  }
  return "";
}
