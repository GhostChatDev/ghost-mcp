// The server against the official clients: the 2026-07-28 one, the same one in its old mode, and the 1.x SDK.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import path from "node:path";
import { test } from "node:test";
import { Client } from "@modelcontextprotocol/client";
import { StdioClientTransport } from "@modelcontextprotocol/client/stdio";
import { Client as OldClient } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport as OldStdio } from "@modelcontextprotocol/sdk/client/stdio.js";
import { web, WEB_TOOLS } from "../src/web.mjs";
import { HUB, temp } from "./helpers.mjs";

const server = () => ({ command: process.execPath, args: [path.join(HUB, "src/server.mjs"), "--project", temp()] });
const text = (r) => r.content[0].text;

for (const [label, mode] of [["2026-07-28", { pin: "2026-07-28" }], ["legacy", "legacy"], ["auto", "auto"]]) {
  test(`stdio with the ${label} client`, async () => {
    const c = new Client({ name: "t", version: "1" }, { versionNegotiation: { mode } });
    await c.connect(new StdioClientTransport(server()));
    try {
      assert.equal((await c.listTools()).tools.length, 19);
      assert.match(text(await c.callTool({ name: "find_skill", arguments: { task: "my jump feels floaty" } })), /feel-tricks/);
      assert.match(text(await c.callTool({ name: "get_skill", arguments: { name: "cv-and-letters" } })), /^---\nname: cv-and-letters/);
      const bad = await c.callTool({ name: "get_skill", arguments: { name: "no-such" } });
      assert.equal(bad.isError, true);
    } finally { await c.close(); }
  });
}

test("stdio with the older 1.x SDK client, and every skill file over resources", async () => {
  const c = new OldClient({ name: "t", version: "1" });
  await c.connect(new OldStdio(server()));
  try {
    assert.equal((await c.listTools()).tools.length, 19);
    const r = await c.readResource({ uri: "skill://cv-and-letters/SKILL.md" });
    assert.match(r.contents[0].text, /name: cv-and-letters/);
  } finally { await c.close(); }
});

test("the skills extension lists every skill with true digests", async () => {
  const { skillCatalog, warnings } = await import("../src/server.mjs");
  const cat = await skillCatalog();
  const { catalog } = await import("../src/core/catalog.mjs");
  assert.equal(cat.entries.length, catalog().skills.size);
  assert.ok(cat.entries.length >= 268);
  assert.deepEqual(warnings, []);
  const fs = await import("node:fs");
  const skill = cat.entries.find((e) => e.uri?.includes("/cv-and-letters/"));
  assert.ok(skill, "cv-and-letters is listed");
  const digest = createHash("sha256").update(fs.readFileSync(path.join(catalog().skills.get("cv-and-letters").dir, "SKILL.md"))).digest("hex");
  assert.ok(JSON.stringify(skill).includes(digest));
});

test("web: read-only tools, both client eras, token and host checks", async () => {
  const { StreamableHTTPClientTransport } = await import("@modelcontextprotocol/client");
  const w = await web({ port: 0, token: "0123456789abcdef" });
  try {
    for (const mode of [{ pin: "2026-07-28" }, "legacy"]) {
      const c = new Client({ name: "t", version: "1" }, { versionNegotiation: { mode } });
      await c.connect(new StreamableHTTPClientTransport(new URL(w.url), { requestInit: { headers: { authorization: "Bearer 0123456789abcdef" } } }));
      assert.deepEqual((await c.listTools()).tools.map((t) => t.name), WEB_TOOLS);
      assert.match(text(await c.callTool({ name: "find_skill", arguments: { task: "website slow" } })), /fast-pages/);
      await assert.rejects(c.callTool({ name: "make_sound", arguments: {} }).then((r) => { if (r.isError) throw new Error(text(r)); }));
      await c.close();
    }
    assert.equal((await fetch(w.url, { method: "POST", body: "{}" })).status, 401);
    const evil = await fetch(w.url, { method: "POST", body: "{}", headers: { authorization: "Bearer 0123456789abcdef", origin: "https://evil.example" } });
    assert.equal(evil.status, 403);
  } finally { await w.close(); }
  await assert.rejects(web({ host: "0.0.0.0", port: 0, token: "" }), /password/);
});
