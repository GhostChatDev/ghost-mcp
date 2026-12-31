#!/usr/bin/env node
// Puts one model on a page:  node add.mjs SITE_FOLDER MODEL.glb [--alt "words for people who cannot see it"] [--turn -30] [--tilt 8] [--ratio 4:3] [--clip Idle]
// Makes SITE/model/ with model-view.js (small), stage.js (three.js, loaded late), the model, its still picture, and prints the
// lines for your page. SITE/model-demo.html is a page to try. Needs npm once for three and esbuild (kept in a folder beside this computer's temp files).
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { browser, serve } from "./lib.mjs";

const args = process.argv.slice(2), opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const [site, glb] = args;
if (!site || !glb || !fs.existsSync(glb)) { console.log("node add.mjs SITE_FOLDER MODEL.glb [--alt TEXT] [--turn -30] [--tilt 8] [--ratio 4:3] [--clip Idle]"); process.exit(2); }
const THREE = "0.187.0", assets = fileURLToPath(new URL("../assets/", import.meta.url));
const name = path.basename(glb, ".glb").normalize("NFC").replace(/[^\p{L}\p{N}\p{M}_-]+/gu, "-"), alt = opt("--alt", name.replace(/[-_]/g, " ")), [rw, rh] = opt("--ratio", "4:3").split(":").map(Number);

// What is in the file, before anything is built
const raw = fs.readFileSync(glb);
if (raw.toString("latin1", 0, 4) !== "glTF") { console.log(`${glb} is not a .glb file`); process.exit(1); }
const json = JSON.parse(raw.toString("utf8", 20, 20 + raw.readUInt32LE(12)));
const cannot = (json.extensionsRequired || []).filter((e) => /draco|basisu/.test(e));
if (cannot.length) { console.log(`${glb} is packed with ${cannot}. Pack it with meshopt instead:\n  npx @gltf-transform/cli optimize IN.glb OUT.glb --compress meshopt --texture-compress webp --texture-size 1024`); process.exit(1); }

const kit = path.join(os.tmpdir(), `model-view-three-${THREE}`);
if (!fs.existsSync(path.join(kit, "node_modules/esbuild")) || !fs.existsSync(path.join(kit, "node_modules/three"))) {
  fs.mkdirSync(kit, { recursive: true });
  fs.writeFileSync(path.join(kit, "package.json"), '{"private":true}');
  const got = spawnSync("npm", ["install", "--no-audit", "--no-fund", `three@${THREE}`, "esbuild@0.25"], { cwd: kit, encoding: "utf8", shell: process.platform === "win32" });
  if (got.status !== 0) { console.log(`npm could not get three and esbuild:\n${got.stderr || got.error}`); process.exit(1); }
}
const out = path.join(site, "model");
fs.mkdirSync(out, { recursive: true });
// Which file each model came from: a newer version may replace it, another model that only sounds the same may not
const list = path.join(out, "from.json"), from = fs.existsSync(list) ? JSON.parse(fs.readFileSync(list, "utf8")) : {};
if (from[name] && from[name] !== path.basename(glb)) { console.log(`model/${name}.glb is already there and came from ${from[name]}. Give ${path.basename(glb)} another name.`); process.exit(1); }
fs.writeFileSync(list, JSON.stringify({ ...from, [name]: path.basename(glb) }, null, 1) + "\n");
fs.copyFileSync(path.join(assets, "stage.js"), path.join(kit, "stage.js"));
const { build } = await import(new URL(`file://${path.join(kit, "node_modules/esbuild/lib/main.js").split(path.sep).join("/")}`)).then((m) => m.default || m);
await build({ entryPoints: [path.join(kit, "stage.js")], bundle: true, minify: true, format: "esm", target: "es2022", legalComments: "none", outfile: path.join(out, "stage.js"), banner: { js: `/* three.js r${THREE.split(".")[1]}, Copyright 2010-2026 three.js authors, MIT: LICENSE-three.txt */` } });
fs.copyFileSync(path.join(kit, "node_modules/three/LICENSE"), path.join(out, "LICENSE-three.txt"));
fs.copyFileSync(path.join(assets, "model-view.js"), path.join(out, "model-view.js"));
fs.copyFileSync(glb, path.join(out, `${name}.glb`));

const width = 960, height = Math.round((width * rh) / rw);
const tag = `<figure class="model" data-model="model/${name}.glb" data-turn="${opt("--turn", "-30")}" data-tilt="${opt("--tilt", "8")}"${args.includes("--clip") ? ` data-clip="${opt("--clip")}"` : ""} style="aspect-ratio:${rw}/${rh}">
  <img src="model/${name}.webp" width="${width}" height="${height}" alt="${alt.replace(/"/g, "&quot;")}">
</figure>
<script type="module" src="model/model-view.js"></script>`;
const demo = path.join(site, "model-demo.html");
fs.writeFileSync(demo, `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${name}</title>
<style>body{margin:0;font:18px/1.5 system-ui,sans-serif;background:#e9e4da;color:#26221c}main{max-width:900px;margin:auto;padding:24px 20px 60vh}</style>
<main>
${tag}
<p>Turn it with a finger, the mouse or the arrow keys. Swipe up and down: the page scrolls.</p>
</main></html>
`);

// The still picture comes from the very same light and view, so nothing jumps when 3D takes over
const { url, close } = await serve(site), b = await browser();
const page = await b.newPage({ viewport: { width, height }, deviceScaleFactor: 1, reducedMotion: "reduce" });
await page.goto(`${url}/model-demo.html`);
await page.addStyleTag({ content: "main{padding:0!important;max-width:none!important}" });
await page.waitForFunction(() => /ready|still/.test(document.querySelector(".model").dataset.state), null, { timeout: 60000 });
const why = await page.evaluate(() => document.querySelector(".model").dataset.why);
if (why) { console.log(`The model could not be shown: ${why}`); process.exit(1); }
await page.waitForTimeout(400);
const { still, info } = await page.evaluate(() => { const { stage } = document.querySelector(".model"); return { still: stage.picture("image/webp", 0.86), info: stage.info() }; });
fs.writeFileSync(path.join(out, `${name}.webp`), Buffer.from(still.split(",")[1], "base64"));
await b.close(); close();

const kb = (f) => `${Math.round(fs.statSync(path.join(out, f)).size / 1024)} kB`;
console.log(`${name}: ${info.triangles} triangles drawn, ${info.calls} draw calls (shadow too)\nWith the page: picture ${kb(`${name}.webp`)}, model-view.js ${kb("model-view.js")}. Later: stage.js ${kb("stage.js")}, model ${kb(`${name}.glb`)}.\nPut into your page:\n\n${tag}\n\nTry ${demo} through a server, then: node ${path.join(path.dirname(fileURLToPath(import.meta.url)), "check.mjs")} ${demo} OUT`);
