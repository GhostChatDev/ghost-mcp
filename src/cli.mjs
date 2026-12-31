#!/usr/bin/env node
// The terminal door.   ghost tools | ghost help TOOL | ghost TOOL '{"json":1}' [--project DIR]
//                      ghost serve | ghost web [--host H] [--port N] | ghost install ... | ghost setup-blender
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { HUB } from "./core/catalog.mjs";
import { call, tools } from "./core/tools.mjs";

const argv = process.argv.slice(2);
const take = (flag, fallback) => { const i = argv.indexOf(flag); return i < 0 ? fallback : argv.splice(i, 2)[1]; };
if (argv[0] === "install" || argv[0] === "remove" || argv[0] === "status") {
  const { main } = await import("./install.mjs");
  process.exit(main(argv));
}
const project = path.resolve(take("--project", take("--game", ".")));
const [name, input, ...more] = argv;
const fail = (m) => { console.error(m); process.exit(1); };

if (name === "serve") await (await import("./server.mjs")).serve(project);
else if (name === "web") {
  const port = Number(take("--port", 8787)), host = take("--host", "127.0.0.1");
  const { web } = await import("./web.mjs");
  const w = await web({ host, port }).catch((e) => fail(e.message));
  console.log(`ghost-mcp (read-only) at ${w.url}`);
} else if (name === "setup-blender") {
  const venv = path.join(HUB, ".venv-blender");
  const py = ["python3.13", "python3", "python"].find((p) => /3\.13\./.test(spawnSync(p, ["--version"], { encoding: "utf8" }).stdout || ""));
  if (!py) fail("Blender needs Python 3.13 (python.org).");
  const req = path.join(HUB, "bundle/repos/ghost-blender-lab/requirements-blender.txt");
  const bin = path.join(venv, process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  console.log("Installing Blender (bpy), about 1 GB, every file checked by its hash...");
  const ok = spawnSync(py, ["-m", "venv", venv], { stdio: "inherit" }).status === 0 && spawnSync(bin, ["-m", "pip", "install", "-q", "--require-hashes", "-r", req], { stdio: "inherit" }).status === 0;
  if (!ok) { fs.rmSync(venv, { recursive: true, force: true }); fail("It did not install. bpy exists for Linux and Windows x86_64 and Apple Silicon Macs; this build pins Linux and macOS."); }
  console.log("Blender is ready.");
} else {
  process.env.GHOST_WAIT_MS ??= "Infinity"; // one command, one answer
  const list = tools(project);
  if (!name || name === "tools") console.log(list.map((t) => `${t.name.padEnd(18)} ${t.description.split(/(?<=\.) /)[0]}`).join("\n"));
  else if (name === "help") {
    const t = list.find((x) => x.name === input);
    if (!t) fail(`No tool ${input || ""}. Run: ghost tools`);
    console.log(`${t.name}: ${t.description}\n${JSON.stringify(t.inputSchema, null, 2)}`);
  } else {
    if (more.length) fail("Give the input as one JSON text, in quotes, or @file.json");
    let args = {};
    try { if (input) args = JSON.parse(input.startsWith("@") ? fs.readFileSync(input.slice(1), "utf8") : input); }
    catch (e) { fail(`The input is not JSON: ${e.message}`); }
    try { console.log(await call(list, name, args)); }
    catch (e) { fail(e.message); }
  }
}
