// Every tool once: the MCP server, the terminal command and the web address all use this table.
import path from "node:path";
import { assetTools } from "./asset-tools.mjs";
import { mediaTools } from "./media-tools.mjs";
import { projectTools } from "./project-tools.mjs";
import { skillTools } from "./skills-tools.mjs";

export function tools(project) {
  const root = project ? path.resolve(project) : null;
  return [...skillTools(root), ...projectTools(root), ...mediaTools(root), ...assetTools(root)];
}

// Checks the arguments against the tool's schema: the few types these tools use.
export function check(schema, args) {
  if (args === null || typeof args !== "object" || Array.isArray(args)) throw new Error("The arguments must be an object.");
  for (const k of schema.required || []) if (args[k] === undefined || args[k] === null) throw new Error(`Say ${k}.`);
  for (const [k, v] of Object.entries(args)) {
    const want = schema.properties[k];
    if (!want) throw new Error(`There is no argument ${k}. It takes: ${Object.keys(schema.properties).join(", ") || "nothing"}.`);
    const is = Array.isArray(v) ? "array" : Number.isInteger(v) ? "integer" : typeof v;
    if (want.type && is !== want.type && !(want.type === "number" && is === "integer")) throw new Error(`${k} must be ${want.type}.`);
    if (want.type === "number" && !Number.isFinite(v)) throw new Error(`${k} must be a real number.`);
    if (want.enum && !want.enum.includes(v)) throw new Error(`${k} is one of: ${want.enum.join(", ")}.`);
  }
  return args;
}

export async function call(list, name, args = {}) {
  const tool = list.find((t) => t.name === name);
  if (!tool) throw new Error(`Unknown tool: ${name}`);
  return String(await tool.run(check(tool.inputSchema, args)));
}
