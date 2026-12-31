// The nine tools: one table for the MCP server (server.mjs) and the terminal door (studio.mjs).
// toolsFor(game) may write only inside that folder. The AI can never pick a path.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { copyTool, findFile, textFiles, toolFiles } from "./files.mjs";
import { recommender } from "./recommend.mjs";
import { checkGame, directorPlan, engineOf, gameIn, notYet, planElsewhere } from "./game.mjs";

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

// name -> folder, from skills/<group>/<name>/SKILL.md (some groups are one folder deeper)
const SKILLS = new Map();
(function find(dir) {
  if (fs.existsSync(path.join(dir, "SKILL.md"))) return SKILLS.set(path.basename(dir), dir);
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) if (e.isDirectory()) find(path.join(dir, e.name));
})(path.join(ROOT, "skills"));

const about = (dir) => {
  const head = fs.readFileSync(path.join(dir, "SKILL.md"), "utf8").slice(0, 2000);
  const found = head.match(/^description:\s*[>|]?-?\s*\n?\s*"?(.+?)"?\s*$/m);
  return (found ? found[1] : "").slice(0, 160);
};

function skillFiles(name) {
  const dir = SKILLS.get(name);
  if (!dir) throw new Error(`No skill called ${name || "(empty)"}. Use list_skills.`);
  return textFiles(dir).join("\n");
}

const recommend = recommender(ROOT, SKILLS);

const str = { type: "string" };

// noGame: what to say when a tool needs the game folder and there is none.
export function toolsFor(GAME, noGame = "Start the server with --game FOLDER") {
  // Looked up at each call: Remi may make godot/ after the server started.
  const theGame = () => GAME && gameIn(GAME);

  // The game folder, only when a tool may write into it.
  function writable() {
    if (!GAME) throw new Error(`${noGame} to write into your game.`);
    const game = theGame();
    const wait = notYet(game);
    if (wait) throw new Error(`${wait} Nothing was changed.`);
    return game;
  }

  function script(skill, file) {
    const game = writable();
    const py = path.join(SKILLS.get(skill), "scripts", file);
    try {
      return execFileSync(process.env.PYTHON || "python3", ["-B", py, game], { encoding: "utf8", timeout: 30000, stdio: "pipe" }) || "Done.";
    } catch (err) {
      throw new Error(String(err.stdout || "") + String(err.stderr || "") || err.message);
    }
  }

  // Copies one skill's scripts and Godot checks into GAME/tools/<skill>/. Keeps files that are already there.
  function addTool(name) {
    const game = writable();
    const files = SKILLS.has(name) ? toolFiles(SKILLS.get(name)) : [];
    if (!files.length) throw new Error(`${name} has no tools. Use list_tools.`);
    const lines = copyTool(game, name, files);
    return lines.join("\n") + `\nRead how to use them with get_skill ${name}.`;
  }

  return [
    { name: "list_skill_files", description: "List the text and code files of one skill, to read with get_skill.", inputSchema: { type: "object", properties: { name: str }, required: ["name"] },
      example: { name: "feel-tricks" },
      run: ({ name }) => skillFiles(String(name || "")) },
    { name: "check_game", description: "Say what the game folder has and what is missing. Changes nothing.", inputSchema: { type: "object", properties: {} },
      run: () => {
        if (!GAME) throw new Error(`${noGame} to check your game.`);
        return checkGame(theGame());
      } },
    { name: "recommend_skills", description: "Say in plain words what you want or what is wrong; get the one skill to read now, and at most two more for later, with why. Knows the engine of the game folder. Ask again for the next step instead of reading more.", inputSchema: { type: "object", properties: { task: str }, required: ["task"] },
      example: { task: "my boss fight feels weak" },
      run: ({ task = "" }) => recommend(task, GAME ? engineOf(theGame()) : "") },
    { name: "list_tools", description: "List the skills that come with ready scripts.", inputSchema: { type: "object", properties: {} },
      run: () => [...SKILLS].map(([n, d]) => [n, toolFiles(d).map(([, rel]) => rel.split(path.sep).join("/"))]).filter(([, f]) => f.length).map(([n, f]) => `${n}: ${f.join(", ")}`).sort().join("\n") },
    { name: "add_tool", description: "Copy one skill's scripts and Godot checks into tools/ in the game. Never overwrites.", inputSchema: { type: "object", properties: { name: str }, required: ["name"] },
      example: { name: "feel-tricks" },
      run: ({ name }) => addTool(String(name || "An empty name")) },
    { name: "list_skills", description: "List game skills. Give words to narrow the list, e.g. 'jump' or 'feel'.", inputSchema: { type: "object", properties: { words: str } },
      example: { words: "feel" },
      run: ({ words = "" }) => {
        const want = String(words).toLowerCase().split(/\s+/).filter(Boolean);
        const rows = [...SKILLS].map(([n, d]) => `${n}: ${about(d)}`).filter((r) => want.every((w) => r.toLowerCase().includes(w)));
        return rows.sort().join("\n") || "No skill has all those words.";
      } },
    { name: "get_skill", description: "Read one skill, or a file it names, e.g. 'references/jump.md' or 'baker.txt'.", inputSchema: { type: "object", properties: { name: str, file: str }, required: ["name"] },
      example: { name: "feel-tricks", file: "references/jump.md" },
      run: ({ name, file = "SKILL.md" }) => {
        const dir = SKILLS.get(name);
        if (!dir) throw new Error(`No skill called ${name}. Use list_skills.`);
        const full = findFile(SKILLS, path.join(ROOT, "skills"), name, String(file || "SKILL.md"));
        return fs.readFileSync(full, "utf8");
      } },
    { name: "add_feel_tricks", description: "Copy the feel tricks and their test into the Godot game. Never overwrites your changes.", inputSchema: { type: "object", properties: {} },
      run: () => script("feel-tricks", "add.py") },
    { name: "start_project", description: "Add GAME.md and BOARD.md to the game. Never overwrites them.", inputSchema: { type: "object", properties: {} },
      run: () => (directorPlan(writable()) ? planElsewhere : script("studio-project", "start.py")) },
  ];
}
