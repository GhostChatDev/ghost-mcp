#!/usr/bin/env node
// The MCP server. Over stdio for coding apps; web.mjs serves the read-only part over HTTP.
// Speaks the 2026-07-28 protocol and the older ones (the official SDK decides by what the client says).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { fromJsonSchema, McpServer } from "@modelcontextprotocol/server";
import { SkillsExtension } from "@modelcontextprotocol/server/ext/skills";
import { serveStdio } from "@modelcontextprotocol/server/stdio";
import { catalog, HUB, REPOS } from "./core/catalog.mjs";
import { call, tools } from "./core/tools.mjs";

export const VERSION = JSON.parse(fs.readFileSync(path.join(HUB, "package.json"), "utf8")).version;

// The skills live in several repositories; the extension wants one folder of skill folders. This is that view.
function skillFiles() {
  const { skills } = catalog();
  const real = (p) => {
    const [name, ...rest] = p.split("/");
    const s = skills.get(name);
    if (!s || rest.some((x) => x === ".." || x === "." || x === "")) throw new TypeError(`No such path: ${p}`);
    return path.join(s.dir, ...rest);
  };
  return {
    async list(dir) {
      if (!dir) return [...skills.keys()].map((name) => ({ name, kind: "directory" }));
      return (await fs.promises.readdir(real(dir), { withFileTypes: true }))
        .filter((e) => e.name !== "__pycache__")
        .map((e) => ({ name: e.name, kind: e.isDirectory() ? "directory" : e.isFile() ? "file" : "unsupported" }));
    },
    async read(p) {
      const full = real(p);
      if (!fs.realpathSync(full).startsWith(fs.realpathSync(REPOS) + path.sep)) throw new TypeError(`No such path: ${p}`);
      return fs.promises.readFile(full);
    },
  };
}

export const warnings = [];
let loaded;
export const skillCatalog = () => (loaded ??= SkillsExtension.load(skillFiles(), { pageSize: 100, onWarning: (w) => warnings.push(w) }));

export function factory(list, extension) {
  return () => {
    const server = new McpServer({ name: "ghost-mcp", version: VERSION }, {
      extensions: extension ? [extension] : [],
      instructions: "Ghost skills and tools. Start with find_skill using the person's own words, then get_skill. Say which skill you used.",
    });
    for (const t of list) {
      server.registerTool(t.name, { description: t.description, inputSchema: fromJsonSchema({ additionalProperties: false, ...t.inputSchema }), annotations: { readOnlyHint: !t.writes, openWorldHint: false } }, async (args) => {
        try { return { content: [{ type: "text", text: await call(list, t.name, args) }] }; }
        catch (e) { return { content: [{ type: "text", text: e.message }], isError: true }; }
      });
    }
    return server;
  };
}

export async function serve(project) {
  const extension = await skillCatalog().catch((e) => { console.error(`ghost-mcp: the skills extension is off: ${e.message}`); return null; });
  serveStdio(factory(tools(project), extension));
}

export const projectArg = (argv) => {
  const i = argv.findIndex((a) => a === "--project" || a === "--game");
  return i >= 0 && argv[i + 1] ? path.resolve(argv[i + 1]) : null;
};

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) await serve(projectArg(process.argv));
