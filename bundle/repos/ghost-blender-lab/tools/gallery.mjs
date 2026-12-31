// One page to review a run: every asset in dist/ with its review images, its in-app screenshot and its checks, plus
// the arena playtest and the editor check. Writes dist/index.html (build.sh and CI run it).
//   node tools/gallery.mjs [dist]
import { readdir, readFile, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";

const DIST = path.resolve(process.argv[2] || "dist");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const sections = [];
for (const d of (await readdir(DIST, { withFileTypes: true })).filter((e) => e.isDirectory()).map((e) => e.name).sort()) {
  const file = path.join(DIST, d, "report.json");
  if (!existsSync(file)) continue;
  const r = JSON.parse(await readFile(file, "utf8"));
  const pics = (await readdir(path.join(DIST, d))).filter((f) => f.endsWith(".png") && !/_(front|right|back|left|top|three_quarter|bottom)\.png$/.test(f)).sort();
  sections.push({ d, title: r.asset || d, checks: r.checks || [], pics });
}
const n = (s, k) => s.checks.filter((c) => c.result === k).length;
const totals = ["passed", "failed", "unverified"].map((k) => sections.reduce((a, s) => a + n(s, k), 0));
await writeFile(path.join(DIST, "index.html"), `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blender assets: ${sections.length} reports</title>
<style>
  body { margin: 0; padding: 24px; font: 15px/1.45 system-ui, sans-serif; color: #111; background: #f6f6f4; }
  section { background: #fff; border-radius: 10px; padding: 16px; margin: 16px 0; border-left: 6px solid #2e7d32; }
  section.failed { border-color: #c62828; } section.unverified { border-color: #ef6c00; } h2 { margin: 0 0 4px; font-size: 18px; }
  .pics { display: flex; flex-wrap: wrap; gap: 12px; } .pics img { max-height: 260px; max-width: 100%; border-radius: 6px; background: #000; }
  figure { margin: 0; } figcaption { font-size: 12px; color: #666; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; margin-top: 8px; } td { padding: 4px 8px; border-top: 1px solid #eee; vertical-align: top; }
  tr.failed td:first-child { color: #c62828; font-weight: 700; } tr.unverified td:first-child { color: #ef6c00; font-weight: 700; } tr.passed td:first-child { color: #2e7d32; }
</style></head><body>
<h1>Blender assets: ${sections.length} reports</h1>
<p>${totals[0]} checks passed · ${totals[1]} failed · ${totals[2]} unverified. Look at every picture: a check cannot judge a shape.</p>
${sections.map((s) => { const st = n(s, "failed") ? "failed" : n(s, "unverified") ? "unverified" : "passed"; return `<section class="${st}" id="${esc(s.d)}">
<h2>${esc(s.title)} <small style="color:#666;font-weight:400">${esc(s.d)}</small></h2>
<p>${n(s, "passed")} passed · ${n(s, "failed")} failed · ${n(s, "unverified")} unverified</p>
<div class="pics">${s.pics.map((p) => `<figure><img loading="lazy" src="${esc(s.d)}/${esc(p)}" alt="${esc(p)}"><figcaption>${esc(p)}</figcaption></figure>`).join("")}</div>
<details ${st !== "passed" ? "open" : ""}><summary>Checks</summary><table>${s.checks.map((c) => `<tr class="${esc(c.result)}"><td>${esc(c.result)}</td><td>${esc(c.check)}</td><td>${esc(c.detail ?? "")}</td></tr>`).join("")}</table></details>
</section>`; }).join("\n")}
</body></html>
`);
console.log(`dist/index.html: ${sections.length} reports, ${totals[0]} passed, ${totals[1]} failed, ${totals[2]} unverified`);
