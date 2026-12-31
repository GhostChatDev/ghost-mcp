// The asset in the real app: glTF format validation, then index.html loads the .glb with three.js in Chromium.
// Appends its checks to <out>/report.json (written by make_asset.py) and exits 1 when one failed.
//
//   npm install --no-save --no-package-lock playwright@1.58.2 gltf-validator@2.0.0-dev.3.10
//   node tools/blender/check_app.mjs assets-src/blender/supply-crate [--out dist]
//
// No CDN access (a sandbox)? Also install three@0.187.0 the same way: it is then served from node_modules.
import { chromium } from "playwright";
import validator from "gltf-validator";
import http from "node:http";
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const folder = process.argv[2];
const outIdx = process.argv.indexOf("--out");
const OUT = path.resolve(outIdx > 0 ? process.argv[outIdx + 1] : "dist");
const ROOT = path.resolve(".");
const spec = JSON.parse(await readFile(path.join(folder, "asset.json"), "utf8"));
const reportPath = path.join(OUT, "report.json");
const report = JSON.parse(await readFile(reportPath, "utf8"));
const checks = [];
const record = (check, result, detail) => {
  checks.push({ check, result, detail });
  console.log(`${result.toUpperCase().padEnd(10)} ${check}: ${detail}`);
};

// 1. Format: the Khronos glTF validator (Apache-2.0).
const glbBytes = await readFile(path.join(ROOT, spec.output));
const v = await validator.validateBytes(new Uint8Array(glbBytes));
const first = v.issues.messages.filter((m) => m.severity === 0).slice(0, 3).map((m) => `${m.code} ${m.pointer || ""}`);
record("glTF validator", v.issues.numErrors === 0 ? "passed" : "failed",
  `${v.issues.numErrors} error(s), ${v.issues.numWarnings} warning(s), ${v.issues.numInfos} info(s) (validator ${v.validatorVersion})${first.length ? ": " + first.join("; ") : ""}`);

// 2. Serve the repository and open the viewer.
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".glb": "model/gltf-binary", ".png": "image/png" };
const server = http.createServer(async (req, res) => {
  try {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (p.endsWith("/")) p += "index.html";
    const file = path.join(ROOT, p);
    if (file !== ROOT && !file.startsWith(ROOT + path.sep)) throw new Error("outside"); // not a sibling folder with the same prefix
    const data = await readFile(file);
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
    res.end(data);
  } catch { res.writeHead(404); res.end("not found"); }
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const BASE = `http://127.0.0.1:${server.address().port}/index.html`;

const html = await readFile(path.join(ROOT, "index.html"), "utf8");
const PINNED = (html.match(/three@([0-9][0-9.]*)\//) || [])[1];
let LOCAL_THREE = null;
try {
  const pkg = JSON.parse(await readFile(path.join(ROOT, "node_modules/three/package.json"), "utf8"));
  if (pkg.version === PINNED) LOCAL_THREE = path.join(ROOT, "node_modules/three");
} catch { /* use the CDN */ }

const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
async function open(query) {
  const context = await browser.newContext({ viewport: { width: 800, height: 600 } });
  if (LOCAL_THREE) {
    await context.route(/^https:\/\/cdn\.jsdelivr\.net\/npm\/three@[^/]+\//, (route) => route.fulfill({
      path: path.join(LOCAL_THREE, new URL(route.request().url()).pathname.replace(/^\/npm\/three@[^/]+\//, "")),
      contentType: "text/javascript",
    }));
  }
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(`uncaught: ${e.message}`));
  page.on("console", (m) => { if (m.type() === "error") errors.push(`console: ${m.text()}`); });
  page.on("requestfailed", (r) => errors.push(`request failed: ${r.url()}`));
  await page.goto(BASE + query, { waitUntil: "load" });
  const ready = await page.waitForFunction(() => window.viewer && window.viewer.ready, null, { timeout: 20000 }).then(() => true, () => false);
  return { context, page, errors, ready };
}

// 3. The real asset loads: no error, same size (Blender Z-up -> three.js Y-up), same triangles, on the ground.
{
  const { context, page, errors, ready } = await open(`?src=${encodeURIComponent(spec.output)}`);
  const vw = await page.evaluate(() => JSON.parse(JSON.stringify(window.viewer)));
  await page.waitForFunction(() => window.viewer.frames > 5, null, { timeout: 10000 }).catch(() => {});
  await page.screenshot({ path: path.join(OUT, "app.png") });
  // What Blender measured (Z-up) must be what three.js sees (Y-up): Blender (x, y, z) is glTF (x, z, -y).
  const [bx, by, bz] = report.size_m;
  const tol = 0.001;
  const sizeOk = vw.size && Math.abs(vw.size.x - bx) <= tol && Math.abs(vw.size.y - bz) <= tol && Math.abs(vw.size.z - by) <= tol;
  const ok = ready && !vw.error && errors.length === 0 && sizeOk && vw.tris === report.tris && Math.abs(vw.minY) <= 0.001;
  record("loads in the app", ok ? "passed" : "failed",
    !ready ? "the viewer never reported ready" : vw.error ? `load error: ${vw.error}` :
      `${vw.meshes} mesh part(s), ${vw.tris} triangles (Blender ${report.tris}), size ${JSON.stringify(vw.size)} m (Blender x ${bx}, y ${bz}, z ${by}), lowest y ${vw.minY}` +
      (errors.length ? `; ${errors.slice(0, 3).join(" | ")}` : "; no console error") + "; screenshot app.png");
  const planned = Object.entries(report.nodes || {});
  if (planned.length) {
    const wrong = planned.filter(([name, [x, y, z]]) => {
      const p = vw.nodes?.[name];
      return !p || Math.abs(p[0] - x) > tol || Math.abs(p[1] - z) > tol || Math.abs(p[2] + y) > tol;
    }).map(([name]) => name);
    record("markers in the app", wrong.length ? "failed" : "passed",
      wrong.length ? `missing or moved in three.js: ${wrong.join(", ")}` : `${planned.length} nodes where the plan put them: ${planned.map(([n]) => n).join(", ")}`);
  }
  await context.close();
}

// 3b. Animation clips play in three.js: each named clip exists with its length, the model moves, a loop closes.
for (const a of report.animations || []) {
  const { context, page, errors, ready } = await open(`?src=${encodeURIComponent(spec.output)}`);
  const res = await page.evaluate((name) => {
    const clip = window.viewer.animations.find((c) => c.name === name);
    if (!clip) return { clip: null, names: window.viewer.animations.map((c) => c.name) };
    return { clip, start: window.viewerPose(0, name), quarter: window.viewerPose(clip.duration / 4, name), end: window.viewerPose(clip.duration, name) };
  }, a.name);
  const same = (x, y) => x && y && Object.keys(x).every((k) => y[k] && x[k].every((v, i) => Math.abs(v - y[k][i]) < 1e-3
    || (i >= 3 && Math.abs(Math.abs(v) - Math.abs(y[k][i])) < 1e-3))); // q and -q are the same rotation
  const moves = res.clip && !same(res.start, res.quarter);
  const closes = !a.loop || same(res.start, res.end);
  // Exact length: a clip one frame long (keys from frame 1, timed at 1/24 s) loops with a hitch.
  const okLen = res.clip && Math.abs(res.clip.duration - a.seconds) <= 1e-3;
  record(`animation ${a.name} plays in the app`, ready && okLen && moves && closes && !errors.length ? "passed" : "failed",
    !res.clip ? `no clip named ${a.name} (has: ${res.names})` : `${res.clip.duration} s (brief ${a.seconds} s); moves: ${moves}${a.loop ? `; loops cleanly: ${closes}` : ""}${errors.length ? `; ${errors[0]}` : ""}`);
  await context.close();
}

// 4. A missing file shows the placeholder and a message: no blank screen, no uncaught error.
{
  const { context, page, errors, ready } = await open("?src=assets/does-not-exist.glb");
  const vw = await page.evaluate(() => JSON.parse(JSON.stringify(window.viewer)));
  const text = await page.locator("#status").innerText();
  const uncaught = errors.filter((e) => e.startsWith("uncaught"));
  const ok = ready && !!vw.error && /placeholder/i.test(text) && uncaught.length === 0;
  record("missing file handled", ok ? "passed" : "failed", `error "${(vw.error || "none").slice(0, 80)}", page says "${text}"${uncaught.length ? "; " + uncaught[0] : ""}`);
  await context.close();
}

await browser.close();
server.close();
report.checks.push(...checks);
await writeFile(reportPath, JSON.stringify(report, null, 2));
const failed = report.checks.filter((c) => c.result === "failed").length;
const unverified = report.checks.filter((c) => c.result === "unverified").length;
console.log(`\n${report.checks.length} checks in total: ${failed} failed, ${unverified} unverified.`);
process.exit(checks.some((c) => c.result === "failed") ? 1 : 0);
