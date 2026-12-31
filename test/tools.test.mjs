// Each tool once for real, and the things it must refuse.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { call, tools } from "../src/core/tools.mjs";
import { catalog } from "../src/core/catalog.mjs";
import { HUB, temp } from "./helpers.mjs";

process.env.GHOST_WAIT_MS = "Infinity";
const dir = temp();
const t = tools(dir);
const run = (name, args) => call(t, name, args);
const has = (f) => fs.existsSync(path.join(dir, f));

test("every skill opens", async () => {
  for (const name of catalog().skills.keys()) assert.match(await run("get_skill", { name }), /name:/);
});

test("skill files stay inside their repository", async () => {
  for (const file of ["../../../../../package.json", "/etc/passwd", "../../../../../../etc/passwd"]) await assert.rejects(run("get_skill", { name: "slides", file }), /No such file/);
});

test("arguments are checked", async () => {
  await assert.rejects(run("get_skill", {}), /Say name/);
  await assert.rejects(run("get_skill", { name: 3 }), /must be string/);
  await assert.rejects(run("get_skill", { name: "slides", other: 1 }), /no argument/);
  await assert.rejects(run("nothing", {}), /Unknown tool/);
});

test("add_tool copies, and a copied sound script runs", async () => {
  assert.match(await run("add_tool", { name: "game-sounds" }), /added/);
  const { spawnSync } = await import("node:child_process");
  const r = spawnSync(process.execPath, [path.join(dir, "tools/game-sounds/sounds.mjs"), "make", "coin", path.join(dir, "coin.wav")], { encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr);
  assert.match(await run("add_tool", { name: "game-sounds" }), /kept yours/);
});

test("sound, music, loudness, picture and video make real files and never overwrite", async () => {
  await run("make_sound", { name: "coin", file: "s/coin.wav" });
  await run("make_sound", { name: "rain", file: "s/rain.wav" });
  await run("make_music", { name: "victory", file: "s/victory.wav" });
  assert.match(await run("check_loudness", { path: "s" }), /coin\.wav: -?\d/);
  await run("make_picture", { name: "icon", file: "p/icon.svg" });
  assert.match(await run("make_video", { scene: "title", file: "v/a.mp4", seconds: 1, audio: "s/victory.wav", title: "Hi" }), /Wrote/);
  assert.ok(fs.statSync(path.join(dir, "v/a.mp4")).size > 1000);
  await assert.rejects(run("make_sound", { name: "coin", file: "s/coin.wav" }), /already there/);
  await assert.rejects(run("make_sound", { name: "coin", file: "../out.wav" }), /outside/);
  await assert.rejects(run("make_sound", { name: "coin", file: "s/x.sh" }), /end in/);
  await assert.rejects(run("make_sound", { name: "nope", file: "s/n.wav" }), /There is/);
  await assert.rejects(run("make_sound", { name: "toString", file: "s/n.wav" }), /There is/);
});

test("a link that leads out of the project is refused", async () => {
  const outside = temp();
  fs.symlinkSync(outside, path.join(dir, "way-out"));
  await assert.rejects(run("make_picture", { name: "icon", file: "way-out/icon.svg" }), /outside/);
  assert.deepEqual(fs.readdirSync(outside), []);
});

test("brief, spec and a starter game; your files are kept", async () => {
  fs.writeFileSync(path.join(dir, "README.md"), "mine\n");
  assert.match(await run("start_project", { kind: "brief" }), /added PRODUCT\.md/);
  assert.match(await run("start_spec", { name: "saved-games" }), /specs\/001-saved-games/);
  assert.match(await run("start_project", { kind: "platformer", name: "cave-run", title: "Cave Run" }), /Kept yours: .*README\.md/);
  assert.ok(has("cave-run/index.html") && has("tests/bots/cave-run.js"));
  assert.equal(fs.readFileSync(path.join(dir, "README.md"), "utf8"), "mine\n");
  await assert.rejects(run("start_project", { kind: "platformer", name: "cave-run" }), /already there/);
  await assert.rejects(run("start_project", { kind: "platformer", name: "../x" }), /small letters/);
  // the engine from node_modules, as the starters' own CI does, so the test needs no CDN
  fs.cpSync(path.join(HUB, "node_modules/phaser"), path.join(dir, "node_modules/phaser"), { recursive: true });
  assert.match(await run("package_game", { game: "cave-run" }), /Wrote dist\/cave-run\.zip/);
  await assert.rejects(run("package_game", { game: "cave-run" }), /already there/);
});

test("check_3d_asset reads a real .glb and fails a broken one or a missed budget", async () => {
  const from = path.join(catalog().skills.get("ghost-game-ready").dir, "../../assets/supply-crate.glb");
  fs.copyFileSync(from, path.join(dir, "crate.glb"));
  assert.match(await run("check_3d_asset", { file: "crate.glb", max_tris: 300 }), /PASSED triangle budget/);
  await assert.rejects(run("check_3d_asset", { file: "crate.glb", max_tris: 10 }), /FAILED triangle budget/);
  fs.writeFileSync(path.join(dir, "bad.glb"), "not a model at all, just words");
  await assert.rejects(run("check_3d_asset", { file: "bad.glb" }), /not a \.glb/);
});

test("a slow job hands back a number", async () => {
  const { job, status } = await import("../src/core/jobs.mjs");
  const first = await job("waiting", () => new Promise((r) => setTimeout(() => r("done now"), 150)), 10);
  const id = first.match(/id "(\d+)"/)[1];
  assert.match(await status(id), /Still running/);
  await new Promise((r) => setTimeout(r, 250));
  assert.equal(await status(id), "done now");
});
