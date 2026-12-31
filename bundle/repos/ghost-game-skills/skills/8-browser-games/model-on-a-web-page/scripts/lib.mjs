// Shared by add.mjs and check.mjs: a browser and a tiny server for one folder (modules do not load from file://).
import fs from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import path from "node:path";

export async function browser() {
  for (const from of [import.meta.url, path.join(process.cwd(), "x.js")]) try { return await createRequire(from)("playwright").chromium.launch({ args: ["--enable-unsafe-swiftshader"] }); } catch (e) { if (e.code !== "MODULE_NOT_FOUND") throw e; }
  console.log("Needs playwright: npm install playwright && npx playwright install chromium");
  process.exit(2);
}
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".glb": "model/gltf-binary", ".woff2": "font/woff2" };
export async function serve(folder) {
  const top = fs.realpathSync(folder);
  const server = http.createServer((ask, answer) => {
    const file = path.join(top, decodeURIComponent(new URL(ask.url, "http://x").pathname));
    if (!file.startsWith(top + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return answer.writeHead(404).end();
    const body = fs.readFileSync(file);
    answer.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream", "content-length": body.length }).end(body);
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  return { url: `http://127.0.0.1:${server.address().port}`, close: () => { server.closeAllConnections(); server.close(); } };
}
