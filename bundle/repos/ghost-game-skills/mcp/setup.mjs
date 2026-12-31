#!/usr/bin/env node
// Adds ghost-game-skills to an AI app. Shows the change; --write saves it (the old file is kept as .bak).
//   node mcp/setup.mjs claude-desktop|claude-code|cursor|vscode --game FOLDER [--write]
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const fail = (message) => {
  console.error(message);
  process.exit(1);
};
const [app, ...rest] = process.argv.slice(2);
const at = rest.indexOf("--game");
if (at < 0 || !rest[at + 1]) fail("Say your game folder: --game /full/path/my-game");
const game = path.resolve(rest[at + 1]);
if (!fs.existsSync(game) || !fs.statSync(game).isDirectory()) fail(`This game folder does not exist: ${game}`);

const home = os.homedir();
const desktop = {
  darwin: path.join(home, "Library/Application Support/Claude"),
  win32: path.join(process.env.APPDATA || path.join(home, "AppData/Roaming"), "Claude"),
}[process.platform] || path.join(process.env.XDG_CONFIG_HOME || path.join(home, ".config"), "Claude");
const files = {
  "claude-desktop": path.join(desktop, "claude_desktop_config.json"),
  "claude-code": path.join(game, ".mcp.json"),
  cursor: path.join(game, ".cursor/mcp.json"),
  vscode: path.join(game, ".vscode/mcp.json"),
};
if (!Object.hasOwn(files, app)) fail(`Choose one app: ${Object.keys(files).join(", ")}`);

const file = files[app];
const server = fileURLToPath(new URL("./server.mjs", import.meta.url));
const entry = { command: "node", args: [server, "--game", game] };
if (process.platform === "win32") entry.env = { PYTHON: "python" };
const key = app === "vscode" ? "servers" : "mcpServers";
if (app === "vscode") entry.type = "stdio";

let config = {};
const old = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
if (old.trim()) {
  try {
    config = JSON.parse(old);
  } catch {
    fail(`I could not read ${file} (it is not plain JSON), so I changed nothing. Add this under "${key}" yourself:\n` + JSON.stringify({ "ghost-game-skills": entry }, null, 2));
  }
}
config[key] = { ...config[key], "ghost-game-skills": entry };
const text = JSON.stringify(config, null, 2) + "\n";

if (!rest.includes("--write")) {
  console.log(`Would save ${file} with:\n${JSON.stringify({ [key]: { "ghost-game-skills": entry } }, null, 2)}\nRun again with --write to save.`);
} else {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  if (old && !fs.existsSync(file + ".bak")) fs.writeFileSync(file + ".bak", old);
  fs.writeFileSync(file, text);
  console.log(`Saved ${file}. Restart the app.`);
}
