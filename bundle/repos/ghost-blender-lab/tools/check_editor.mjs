// Drives editor.html with real clicks and proves its output builds:
// the arena plan loads and round-trips unchanged; a piece lands snapped on the grid, standing on the floor; the
// checks catch a piece outside the bounds and a missing goal; and the exported plan builds in Blender
// (tools/blender/make_asset.py), with the editor's checks agreeing with the builder's.
//   node tools/check_editor.mjs [--out dist/editor]
import { chromium } from "playwright";
import { spawnSync } from "node:child_process";
import http from "node:http";
import { cp, mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";

const ROOT = path.resolve(".");
const OUT = path.resolve(process.argv.includes("--out") ? process.argv[process.argv.indexOf("--out") + 1] : "dist/editor");
await mkdir(OUT, { recursive: true });
const checks = [];
const record = (check, ok, detail) => { checks.push({ check, result: ok ? "passed" : "failed", detail }); console.log(`${ok ? "PASSED    " : "FAILED    "} ${check}: ${detail}`); };

const TYPES = { ".html": "text/html", ".json": "application/json", ".js": "text/javascript" };
const server = http.createServer(async (req, res) => {
  try {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (p.endsWith("/")) p += "index.html";
    const file = path.join(ROOT, p);
    if (file !== ROOT && !file.startsWith(ROOT + path.sep)) throw new Error("outside");
    const data = await readFile(file);            // read first: a missing file is a 404, not a crash
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
    res.end(data);
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
await page.goto(`http://127.0.0.1:${server.address().port}/editor.html?plan=arena-blockout`);
await page.waitForFunction(() => window.editorReady, null, { timeout: 15000 });
const E = () => page.evaluate(() => ({ plan: window.editor.plan, problems: window.editor.problems }));
const clickAt = async (x, y) => { const [sx, sy] = await page.evaluate(([a, b]) => window.editor.toScreen(a, b), [x, y]); await page.mouse.click(sx, sy); };
const tool = (t) => page.locator(`input[name=tool][value=${t}]`).check();

// 1. Round trip: the arena plan comes back unchanged and passes.
const source = JSON.parse(await readFile("assets-src/blender/arena-blockout/blockout.json", "utf8"));
let s = await E();
const out = JSON.parse(await page.locator("#out").inputValue());
record("opens a plan unchanged", JSON.stringify(out) === JSON.stringify(source) && s.problems.length === 0,
  `${source.pieces.length} pieces, ${source.markers.length} markers, ${source.props.length} props; problems: ${s.problems.length ? s.problems.join("; ") : "none"}`);

// 2. A click adds a piece, snapped to the half grid, standing on the floor.
await tool("piece");
await page.selectOption("#type", "cover");
await page.selectOption("#shape", "box");
for (const [id, v] of [["#w", "1"], ["#d", "1"], ["#h", "0.6"]]) await page.fill(id, v);
await clickAt(-2.1, -2.9);
s = await E();
const added = s.plan.pieces[s.plan.pieces.length - 1];
record("a click places a piece", added.at[0] === -2 && added.at[1] === -3 && added.on === "floor" && s.problems.length === 0,
  `added ${added.id} at ${JSON.stringify(added.at)} on "${added.on}"; problems: ${s.problems.join("; ") || "none"}`);

// 3. The exported plan builds in Blender, and both sides agree it is valid.
const py = process.env.BLENDER_PYTHON || [path.join(ROOT, ".venv-blender", "bin", "python")].find(existsSync) || "python3";
const tmp = await mkdtemp(path.join(os.tmpdir(), "editor-"));
const folder = path.join(tmp, "arena-edited");
await cp("assets-src/blender/arena-blockout", folder, { recursive: true });
await writeFile(path.join(folder, "blockout.json"), await page.locator("#out").inputValue());
const run = spawnSync(py, ["tools/blender/make_asset.py", folder, "--out", path.join(tmp, "out"), "--no-review"], { encoding: "utf8", timeout: 600000 });
let built = { checks: [] };
try { built = JSON.parse(await readFile(path.join(tmp, "out", "report.json"), "utf8")); } catch { /* reported below */ }
const failedThere = built.checks.filter((c) => c.result === "failed").map((c) => c.check);
const added2 = built.checks.find((c) => c.check === "marker and prop nodes");
record("the edited plan builds in Blender", run.status === 0 && !failedThere.length && built.checks.some((c) => c.check === "plan" && c.result === "passed"),
  run.status === 0 ? `make_asset.py: ${built.checks.length} checks, 0 failed; ${added2?.detail || ""}`.slice(0, 220) : `make_asset.py failed: ${failedThere.join(", ") || (run.stderr || "").slice(-200)}`);
await rm(tmp, { recursive: true, force: true });

// 4. Select and delete the new piece; arrow keys move a selection by half a grid step.
await tool("select");
await clickAt(-2, -3);
await page.keyboard.press("ArrowRight");
s = await E();
const moved = s.plan.pieces.find((p) => p.id === added.id);
await page.keyboard.press("Delete");
const after = await E();
record("select, move and delete", moved?.at[0] === -1.75 && !after.plan.pieces.some((p) => p.id === added.id),
  `moved to ${JSON.stringify(moved?.at)}, then deleted: ${!after.plan.pieces.some((p) => p.id === added.id)}`);

// 5. The checks catch a piece outside the bounds, and a missing goal.
await tool("piece");
for (const [id, v] of [["#w", "4"], ["#d", "4"], ["#h", "1"]]) await page.fill(id, v);
await clickAt(5, 0);
const outside = (await E()).problems.filter((p) => p.startsWith("in bounds"));
await page.keyboard.press("Delete");
await tool("select");
const goal = (await E()).plan.markers.find((m) => m.id === "goal");
await clickAt(goal.at[0], goal.at[1]);
await page.keyboard.press("Delete");
const missing = (await E()).problems.filter((p) => p.startsWith("markers"));
record("checks catch mistakes", outside.length > 0 && missing.length > 0, `${outside[0] || "no bounds problem"}; ${missing[0] || "no marker problem"}`);

await page.screenshot({ path: path.join(OUT, "editor.png") });
record("no errors", errors.length === 0, errors.length ? errors.slice(0, 3).join(" | ") : "no uncaught or console error");
await browser.close();
server.close();
await writeFile(path.join(OUT, "report.json"), JSON.stringify({ checks }, null, 2));
const failed = checks.filter((c) => c.result === "failed").length;
console.log(`\n${checks.length} editor checks: ${failed} failed. Screenshot: ${path.relative(process.cwd(), OUT)}/editor.png`);
process.exit(failed ? 1 : 0);
