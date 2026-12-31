// Plays play.html: the Blender-made arena as a game. Proves the level can be won (a walkable route from MK_spawn to
// MK_goal, walked with the game's own movement), that walls, the platform edge and lava work, and that the game
// loop contract holds (Play, Pause, hidden tab, Play again) on a phone and a computer.
//   node tools/check_play.mjs [--out dist/play]
import { chromium } from "playwright";
import http from "node:http";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const ROOT = path.resolve(".");
const OUT = path.resolve(process.argv.includes("--out") ? process.argv[process.argv.indexOf("--out") + 1] : "dist/play");
await mkdir(OUT, { recursive: true });
const checks = [];
const record = (check, result, detail) => { checks.push({ check, result, detail }); console.log(`${result.toUpperCase().padEnd(10)} ${check}: ${detail}`); };

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".glb": "model/gltf-binary" };
const server = http.createServer(async (req, res) => {
  try {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (p.endsWith("/")) p += "index.html";
    const file = path.join(ROOT, p);
    if (file !== ROOT && !file.startsWith(ROOT + path.sep)) throw new Error("outside"); // not a sibling folder with the same prefix
    const data = await readFile(file);            // read first: a missing file is a 404, not a crash
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
    res.end(data);
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const BASE = `http://127.0.0.1:${server.address().port}/play.html`;
let LOCAL_THREE = null;
try {
  const pin = ((await readFile(path.join(ROOT, "play.html"), "utf8")).match(/three@([0-9.]+)\//) || [])[1];
  if (JSON.parse(await readFile(path.join(ROOT, "node_modules/three/package.json"), "utf8")).version === pin) LOCAL_THREE = path.join(ROOT, "node_modules/three");
} catch { /* CDN */ }

const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
async function open(view) {
  const context = await browser.newContext({ viewport: view.size, hasTouch: view.touch, isMobile: view.touch });
  if (LOCAL_THREE) await context.route(/^https:\/\/cdn\.jsdelivr\.net\/npm\/three@[^/]+\//, (r) => r.fulfill({
    path: path.join(LOCAL_THREE, new URL(r.request().url()).pathname.replace(/^\/npm\/three@[^/]+\//, "")), contentType: "text/javascript" }));
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(BASE, { waitUntil: "load" });
  const ok = await page.waitForFunction(() => window.game?.ready, null, { timeout: 30000 }).then(() => true, () => false);
  return { context, page, errors, ok };
}
const G = (page, fn, arg) => page.evaluate(fn, arg);
const press = async (page, name, touch) => {
  const b = page.getByRole("button", { name, exact: true }).filter({ visible: true }).first();
  if (touch) await b.tap(); else await b.click();
};

for (const view of [{ name: "phone", size: { width: 390, height: 844 }, touch: true }, { name: "computer", size: { width: 1280, height: 800 }, touch: false }]) {
  const { context, page, errors, ok } = await open(view);
  const v = view.name;
  if (!ok) { record(`loads (${v})`, "failed", `window.game never ready: ${errors.slice(0, 2).join(" | ")}`); await context.close(); continue; }
  record(`loads (${v})`, (await G(page, () => window.game.screen)) === "title" ? "passed" : "failed", `level and crates loaded, title screen up`);
  await press(page, "Play", view.touch);
  record(`Play starts the run (${v}, ${view.touch ? "tap" : "click"})`, (await G(page, () => window.game.screen)) === "playing" ? "passed" : "failed", `screen ${await G(page, () => window.game.screen)}`);

  if (v === "computer") {
    // The route: found by a grid search with the game's standing rule, then walked with the game's own movement.
    const route = await G(page, () => window.game.findPath());
    if (!route) record("spawn reaches goal", "failed", "no walkable route from MK_spawn to MK_goal");
    else {
      const metres = route.reduce((s, p, i) => (i ? s + Math.hypot(p[0] - route[i - 1][0], p[1] - route[i - 1][1]) : 0), 0);
      const end = await G(page, (r) => { for (const [x, z] of r) window.game.stepToward(x, z, 3); return { screen: window.game.screen, result: window.game.result, p: window.game.player }; }, route);
      record("spawn reaches goal", end.result === "won" ? "passed" : "failed",
        `a ${metres.toFixed(1)} m route of ${route.length} cells, walked with the game's movement: ${end.result === "won" ? "the goal was reached" : `stopped at ${JSON.stringify(end.p)}, screen ${end.screen}`}`);
      await press(page, "Play again", false);
      const fresh = await G(page, () => ({ s: window.game.screen, r: window.game.result, p: window.game.player, sp: window.game.spawn, t: window.game.timeLeft }));
      record("Play again resets", fresh.s === "playing" && fresh.r === null && Math.hypot(fresh.p.x - fresh.sp.x, fresh.p.z - fresh.sp.z) < 0.01 ? "passed" : "failed", JSON.stringify(fresh));
    }
    // Walls hold: walking hard into the west wall (x -6 to -5.5, z -4 to 4) stops at its face.
    const wall = await G(page, () => { const placed = window.game.placeAt(-4.5, 0); window.game.stepToward(-30, 0, 4); return { placed, p: window.game.player }; });
    record("walls hold", wall.placed && wall.p.x >= -5.5 ? "passed" : "failed", `walked west into the wall for 4 s, stopped at x ${wall.p.x} (wall face at -5.5)`);
    // The edge of the level holds too: through the corner opening, the player stops where the floor ends (x -6).
    const edgeOfLevel = await G(page, () => { window.game.placeAt(-4.5, 4.5); window.game.stepToward(-30, 4.5, 4); return window.game.player; });
    record("stays on the level", edgeOfLevel.x > -6 && edgeOfLevel.y >= 0.19 ? "passed" : "failed", `walked west through the corner opening, stopped at x ${edgeOfLevel.x} on the floor (edge at -6)`);
    // The platform edge (1 m) cannot be climbed; only the ramp leads up.
    const edge = await G(page, () => { const placed = window.game.placeAt(1.25, -2.5); window.game.stepToward(4, -2.5, 3); return { placed, p: window.game.player }; });
    record("platform edge blocks", edge.placed && edge.p.y < 0.5 && edge.p.x < 2 ? "passed" : "failed", `from the floor west of the platform, walking east stopped at ${JSON.stringify(edge.p)}`);
    // Lava ends the run.
    const lava = await G(page, () => { window.game.placeAt(-2.5, 4); window.game.stepToward(0.5, 4, 3); return { s: window.game.screen, r: window.game.result }; });
    record("lava ends the run", lava.r === "lava" && lava.s === "over" ? "passed" : "failed", `walked into the lava strip: screen ${lava.s}, result ${lava.r}`);
    await press(page, "Play again", false);
  }
  // The rigged scout: Idle standing still, Run while a key is held, facing the way it moves, Idle again after.
  if (!view.touch) {
    const s0 = await G(page, () => ({ a: window.game.anim, p: window.game.player }));
    let best = null;
    for (const k of ["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown"]) {           // whichever way is open
      await page.keyboard.down(k); await page.waitForTimeout(500);
      const m = await G(page, () => ({ a: window.game.anim, p: window.game.player, f: window.game.facing, v: window.game.speed }));
      await page.keyboard.up(k);
      // Back to Idle once the speed has eased down: waited for, not timed (a slow machine draws fewer frames).
      await page.waitForFunction(() => window.game.anim === "Idle", null, { timeout: 3000 }).catch(() => {});
      const d = { x: m.p.x - s0.p.x, z: m.p.z - s0.p.z };
      if (Math.hypot(d.x, d.z) > 0.5) { best = { ...m, d, after: await G(page, () => window.game.anim) }; break; }
    }
    const faceOk = best && Math.abs(Math.atan2(Math.sin(best.f - Math.atan2(best.d.x, best.d.z)), Math.cos(best.f - Math.atan2(best.d.x, best.d.z)))) < 0.3;
    record("the scout animates", s0.a === "Idle" && best?.a === "Run" && faceOk && best.after === "Idle" ? "passed" : "failed",
      best ? `standing: ${s0.a}; moving at ${best.v} m/s: ${best.a}, facing ${best.f} rad (moved toward ${Math.atan2(best.d.x, best.d.z).toFixed(3)}); stopped: ${best.after}` : "no arrow key moved the player");
  }
  // Pause holds still; a hidden tab pauses.
  await G(page, () => window.game.stepToward(0, 0, 0.1));
  await press(page, "Pause", view.touch);
  const a = await G(page, () => ({ t: window.game.timeLeft, f: window.game.frames, s: window.game.screen }));
  await page.waitForTimeout(600);
  const b = await G(page, () => ({ t: window.game.timeLeft, f: window.game.frames }));
  record(`Pause freezes the run (${v})`, a.s === "paused" && a.t === b.t && b.f > a.f ? "passed" : "failed", `screen ${a.s}, time ${a.t.toFixed(2)} -> ${b.t.toFixed(2)}, frames ${a.f} -> ${b.f}`);
  await press(page, "Resume", view.touch);
  await G(page, () => { Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange")); });
  record(`hidden tab pauses (${v})`, (await G(page, () => window.game.screen)) === "paused" ? "passed" : "failed", `screen ${await G(page, () => window.game.screen)}`);
  await page.screenshot({ path: path.join(OUT, `play-${v}.png`) });
  record(`no errors (${v})`, errors.length ? "failed" : "passed", errors.length ? errors.slice(0, 3).join(" | ") : "no uncaught or console error");
  await context.close();
}
await browser.close();
server.close();
await writeFile(path.join(OUT, "report.json"), JSON.stringify({ checks }, null, 2));
const failed = checks.filter((c) => c.result === "failed").length;
console.log(`\n${checks.length} play checks: ${failed} failed. Screenshots: ${path.relative(process.cwd(), OUT)}/play-*.png`);
process.exit(failed ? 1 : 0);
