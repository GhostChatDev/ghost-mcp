#!/usr/bin/env node
// ghost-game-skills: a local MCP server over stdio (Node 22, no packages, no network).
// --game FOLDER is the only place it writes. The AI can never pick a path.
import path from "node:path";
import readline from "node:readline";
import { toolsFor } from "./tools.mjs";

const i = process.argv.indexOf("--game");
const TOOLS = toolsFor(i > 0 && process.argv[i + 1] ? path.resolve(process.argv[i + 1]) : null);

function answer({ id, method, params }) {
  if (id === undefined || id === null) return;
  const send = (body) => process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id, ...body }) + "\n");
  if (method === "initialize") return send({ result: { protocolVersion: params?.protocolVersion || "2025-03-26", capabilities: { tools: {} }, serverInfo: { name: "ghost-game-skills", version: "1.0.0" } } });
  if (method === "ping") return send({ result: {} });
  if (method === "tools/list") return send({ result: { tools: TOOLS.map(({ run, example, ...t }) => t) } });
  if (method !== "tools/call") return send({ error: { code: -32601, message: `Method not found: ${method}` } });
  const tool = TOOLS.find((t) => t.name === params?.name);
  if (!tool) return send({ error: { code: -32602, message: `Unknown tool: ${params?.name}` } });
  try {
    send({ result: { content: [{ type: "text", text: tool.run(params.arguments || {}) }] } });
  } catch (err) {
    send({ result: { content: [{ type: "text", text: err.message }], isError: true } });
  }
}

readline.createInterface({ input: process.stdin }).on("line", (line) => {
  if (!line.trim()) return;
  try {
    answer(JSON.parse(line));
  } catch {
    process.stdout.write('{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}\n');
  }
});
