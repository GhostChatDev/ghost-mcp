// The web address: read-only skill tools over HTTP. It cannot write or run anything.
import http from "node:http";
import { createMcpHandler, localhostAllowedHostnames, validateHostHeader } from "@modelcontextprotocol/server";
import { timingSafeEqual } from "node:crypto";
import { factory, skillCatalog } from "./server.mjs";
import { tools } from "./core/tools.mjs";

export const WEB_TOOLS = ["find_skill", "list_skills", "get_skill", "list_skill_files", "list_tools"];
const LOCAL = new Set(["127.0.0.1", "::1", "localhost"]);
const MAX = 1 << 20;

export async function web({ host = "127.0.0.1", port = 8787, token = process.env.GHOST_TOKEN } = {}) {
  const local = LOCAL.has(host);
  if (!local && !token) throw new Error("Open to other computers only with a password: set GHOST_TOKEN (16 characters or more).");
  if (token && token.length < 16) throw new Error("GHOST_TOKEN must be 16 characters or more.");
  const handler = createMcpHandler(factory(tools(null).filter((t) => WEB_TOOLS.includes(t.name)), await skillCatalog()));
  const want = token && Buffer.from(`Bearer ${token}`);
  const server = http.createServer(async (req, res) => {
    const end = (code, text) => { res.writeHead(code, { "content-type": "text/plain" }); res.end(text); };
    try {
      if (local && !validateHostHeader(req.headers.host, localhostAllowedHostnames()).ok) return end(403, "wrong host");
      if (new URL(req.url, "http://x").pathname !== "/mcp") return end(404, "The MCP address is /mcp");
      const got = Buffer.from(req.headers.authorization || "");
      if (want && (got.length !== want.length || !timingSafeEqual(got, want))) return end(401, "wrong or missing token");
      // a browser page on another site must not reach a local server
      if (req.headers.origin && local && !/^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(req.headers.origin)) return end(403, "wrong origin");
      const parts = [];
      let size = 0;
      for await (const c of req) { if ((size += c.length) > MAX) return end(413, "too big"); parts.push(c); }
      const request = new Request(`http://${req.headers.host}${req.url}`, {
        method: req.method, headers: Object.entries(req.headers).filter(([, v]) => typeof v === "string"),
        ...(parts.length ? { body: Buffer.concat(parts) } : {}),
      });
      const response = await handler.fetch(request);
      res.writeHead(response.status, Object.fromEntries(response.headers));
      if (response.body) for await (const c of response.body) res.write(c);
      res.end();
    } catch (e) {
      console.error(`ghost-mcp web: ${e.message}`);
      if (!res.headersSent) end(500, "error"); else res.end();
    }
  });
  await new Promise((ok, no) => server.once("error", no).listen(port, host, ok));
  return { server, url: `http://${host.includes(":") ? `[${host}]` : host}:${server.address().port}/mcp`, close: () => new Promise((r) => { server.closeAllConnections(); server.close(r); handler.close(); }) };
}
