// node scripts/model-page-test.mjs: puts a small model on a page with the skill model-on-a-web-page, tries it, then plants two faults.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const scripts = fileURLToPath(new URL("../skills/8-browser-games/model-on-a-web-page/scripts/", import.meta.url));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "model page "));
const run = (name, ...args) => new Promise((done) => { const c = spawn(process.execPath, [path.join(scripts, name), ...args]); let text = ""; c.stdout.on("data", (d) => (text += d)); c.stderr.on("data", (d) => (text += d)); c.on("close", (status) => done({ status, text })); });

// A lopsided pyramid with two colours, 50 units high and far from the middle: the page must still frame it
const corner = [[-9, 0, -20], [9, 0, -20], [9, 0, 20], [-9, 0, 20], [4, 50, 0]].map(([x, y, z]) => [x + 300, y - 70, z]);
const points = [[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0], [0, 1, 2], [0, 2, 3]].flat().flatMap((i) => corner[i]);
const flat = Buffer.from(new Float32Array(points).buffer);
const sides = [0, 1, 2].map((k) => points.filter((_, i) => i % 3 === k));
const gltf = (more = {}) => {
  let json = JSON.stringify({ asset: { version: "2.0" }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }], materials: [{ pbrMetallicRoughness: { baseColorFactor: [0.8, 0.2, 0.1, 1], metallicFactor: 0 }, doubleSided: true }], meshes: [{ primitives: [{ attributes: { POSITION: 0 }, material: 0 }] }], accessors: [{ bufferView: 0, componentType: 5126, count: points.length / 3, type: "VEC3", min: sides.map((s) => Math.min(...s)), max: sides.map((s) => Math.max(...s)) }], bufferViews: [{ buffer: 0, byteLength: flat.length }], buffers: [{ byteLength: flat.length }], ...more });
  json += " ".repeat((4 - (json.length % 4)) % 4);
  const head = (...n) => { const b = Buffer.alloc(n.length * 4); n.forEach((v, i) => b.writeUInt32LE(v, i * 4)); return b; };
  return Buffer.concat([head(0x46546c67, 2, 28 + json.length + flat.length, json.length, 0x4e4f534a), Buffer.from(json), head(flat.length, 0x004e4942), flat]);
};
fs.writeFileSync(path.join(tmp, "far away.glb"), gltf());
fs.writeFileSync(path.join(tmp, "draco.glb"), gltf({ extensionsRequired: ["KHR_draco_mesh_compression"] }));
const site = path.join(tmp, "site"); fs.mkdirSync(site);

const made = await run("add.mjs", site, path.join(tmp, "far away.glb"), "--alt", "A red pyramid");
if (/Needs playwright|npm could not get/.test(made.text)) { console.log(`NOT CHECKED: ${made.text.split("\n")[0]}`); process.exit(0); }
assert.equal(made.status, 0, made.text);
assert.match(made.text, /<img src="model\/far-away\.webp" width="960" height="720" alt="A red pyramid">/);
assert.ok(fs.existsSync(path.join(site, "model/LICENSE-three.txt")));
const packed = await run("add.mjs", site, path.join(tmp, "draco.glb"));
assert.equal(packed.status, 1); assert.match(packed.text, /Pack it with meshopt/);
// names in any script stay apart; a newer file of the same name may replace the old one; another file that sounds the same may not
for (const n of ["ドラゴン", "宝箱"]) { fs.writeFileSync(path.join(tmp, `${n}.glb`), gltf()); const r = await run("add.mjs", site, path.join(tmp, `${n}.glb`)); assert.equal(r.status, 0, r.text); assert.ok(fs.existsSync(path.join(site, `model/${n}.glb`))); }
fs.writeFileSync(path.join(tmp, "far-away.glb"), gltf());
const alike = await run("add.mjs", site, path.join(tmp, "far-away.glb")); assert.equal(alike.status, 1); assert.match(alike.text, /already there and came from far away\.glb/);
assert.equal((await run("add.mjs", site, path.join(tmp, "far away.glb"), "--alt", "A red pyramid")).status, 0);
// three models, two behind a button, one of them lost
const demo = fs.readFileSync(path.join(site, "model-demo.html"), "utf8"), figure = demo.match(/<figure[\s\S]*?<\/figure>/)[0], ask = figure.replace("data-turn", 'data-ask="Turn it" data-turn');
fs.writeFileSync(path.join(site, "three.html"), demo.replace(figure, ask + figure + ask.replace("far-away.glb", "gone.glb")));
const bad = path.join(tmp, "bad"); fs.cpSync(site, bad, { recursive: true });
const view = path.join(bad, "model/model-view.js");
fs.writeFileSync(view, fs.readFileSync(view, "utf8").replace("touch-action:pan-y", "touch-action:none").replace('state("still", error.message);', 'state("ready");'));
const stage = path.join(bad, "model/stage.js"), code = fs.readFileSync(stage, "utf8"); // the canvas is emptied and drawn only later
const slow = code.replace(/(new ResizeObserver\(\(\)=>\{\w+\(\)),\w+\(\)\}/, "$1}"); assert.notEqual(slow, code); fs.writeFileSync(stage, slow);
const [good, worse, three] = await Promise.all([[site, "model-demo.html", "out"], [bad, "model-demo.html", "out-bad"], [site, "three.html", "out-three"]].map(([folder, page, out]) => run("check.mjs", path.join(folder, page), path.join(tmp, out))));
assert.match(three.text, /MEND all 3 models of the page show number 3: .*404/, three.text); assert.equal((three.text.match(/^MEND/gm) || []).length, 1, three.text);
assert.match(worse.text, /MEND it stays while the window changes its size/, worse.text);
assert.equal(good.status, 0, good.text);
assert.equal((good.text.match(/^OK/gm) || []).length, 21, good.text);
assert.equal(worse.status, 1);
assert.match(worse.text, /MEND a finger up and down scrolls the page/);
assert.match(worse.text, /MEND a lost model file keeps the picture/);
fs.rmSync(tmp, { recursive: true });
console.log("PASS: a model goes onto a page, passes all 21 tries, and planted faults are found");
