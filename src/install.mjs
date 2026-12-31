// Adds ghost-mcp to a coding app, shows the change, and writes it with --write. Other entries stay; the old file is kept as .bak.
//   ghost install <app|all> --project DIR [--write]    ghost remove <app|all> --project DIR [--write]    ghost status --project DIR
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SERVER = fileURLToPath(new URL("./server.mjs", import.meta.url));
const NAME = "ghost";

export function apps(project, home = os.homedir(), platform = process.platform, env = process.env) {
  const desktop = platform === "darwin" ? path.join(home, "Library/Application Support/Claude")
    : platform === "win32" ? path.join(env.APPDATA || path.join(home, "AppData/Roaming"), "Claude") : path.join(env.XDG_CONFIG_HOME || path.join(home, ".config"), "Claude");
  const args = [SERVER, "--project", project];
  const std = { command: "node", args };
  return {
    "claude-code": { file: path.join(project, ".mcp.json"), key: "mcpServers", entry: std },
    "claude-desktop": { file: path.join(desktop, "claude_desktop_config.json"), key: "mcpServers", entry: std },
    cursor: { file: path.join(project, ".cursor/mcp.json"), key: "mcpServers", entry: std },
    vscode: { file: path.join(project, ".vscode/mcp.json"), key: "servers", entry: { type: "stdio", ...std } },
    codex: { file: path.join(env.CODEX_HOME || path.join(home, ".codex"), "config.toml"), toml: std },
    gemini: { file: path.join(home, ".gemini/settings.json"), key: "mcpServers", entry: std },
    opencode: { file: path.join(project, "opencode.json"), key: "mcp", entry: { type: "local", command: ["node", ...args], enabled: true } },
    windsurf: { file: path.join(home, ".codeium/windsurf/mcp_config.json"), key: "mcpServers", entry: std },
  };
}

// Codex keeps TOML. Only our own table is touched: from its header to the next header.
function toml(old, entry) {
  const lines = old.split("\n");
  const mine = (l) => /^\s*\[\s*mcp_servers\.(ghost|"ghost")(\.|\s*\])/.test(l);
  const out = [];
  let skip = false;
  for (const l of lines) {
    if (/^\s*\[/.test(l)) skip = mine(l);
    if (!skip) out.push(l);
  }
  const body = out.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  const block = entry ? `[mcp_servers.${NAME}]\ncommand = ${JSON.stringify(entry.command)}\nargs = ${JSON.stringify(entry.args)}` : "";
  return [body, block].filter(Boolean).join("\n\n") + (body || block ? "\n" : "");
}

export function change(app, spec, take = false) {
  const old = fs.existsSync(spec.file) ? fs.readFileSync(spec.file, "utf8") : "";
  if (spec.toml) {
    if (/^\s*mcp_servers(\.ghost)?\s*=/m.test(old)) throw new Error(`${spec.file} writes mcp_servers on one line, so I changed nothing.`);
    const text = toml(old, take ? null : spec.toml);
    return { old, text, has: /^\s*\[\s*mcp_servers\.(ghost|"ghost")\s*\]/m.test(old) };
  }
  let config = {};
  if (old.trim()) {
    try { config = JSON.parse(old); } catch { throw new Error(`${spec.file} is not plain JSON, so I changed nothing. Add this under "${spec.key}" yourself:\n${JSON.stringify({ [NAME]: spec.entry }, null, 2)}`); }
    if (!config || typeof config !== "object" || Array.isArray(config)) throw new Error(`${spec.file} does not hold a JSON object, so I changed nothing.`);
  }
  const has = Boolean(config[spec.key]?.[NAME]);
  if (take) {
    if (has) delete config[spec.key][NAME];
    return { old, text: has ? JSON.stringify(config, null, 2) + "\n" : old, has };
  }
  config[spec.key] = { ...config[spec.key], [NAME]: spec.entry };
  return { old, text: JSON.stringify(config, null, 2) + "\n", has };
}

export function main(argv, say = console.log) {
  const [what, which = what === "status" ? "all" : undefined] = argv.filter((a, i) => !a.startsWith("--") && argv[i - 1] !== "--project");
  const at = argv.indexOf("--project");
  const project = path.resolve(at >= 0 && argv[at + 1] ? argv[at + 1] : ".");
  if (!fs.existsSync(project) || !fs.statSync(project).isDirectory()) return say(`This project folder does not exist: ${project}`), 1;
  const all = apps(project);
  const chosen = which === "all" ? Object.keys(all) : [which];
  if (!chosen.every((a) => Object.hasOwn(all, a))) return say(`Choose an app: ${Object.keys(all).join(", ")} or all`), 1;
  let code = 0;
  for (const app of chosen) {
    const spec = all[app];
    try {
      const { old, text, has } = change(app, spec, what === "remove");
      if (what === "status") say(`${app.padEnd(15)} ${has ? "added" : "not added"}  ${spec.file}`);
      else if (text === old) say(`${app}: nothing to change (${spec.file})`);
      else if (!argv.includes("--write")) say(`${app}: would save ${spec.file}:\n${text}Run again with --write.`);
      else {
        fs.mkdirSync(path.dirname(spec.file), { recursive: true });
        if (old && !fs.existsSync(`${spec.file}.bak`)) fs.writeFileSync(`${spec.file}.bak`, old);
        fs.writeFileSync(spec.file, text);
        say(`${app}: saved ${spec.file}. Restart the app.`);
      }
    } catch (e) { say(`${app}: ${e.message}`); code = 1; }
  }
  return code;
}
