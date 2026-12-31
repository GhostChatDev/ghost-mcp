#!/usr/bin/env node
// Tries a page with a model the way visitors do:  node check.mjs SITE/page.html OUT   (writes OUT/sheet.png, exit 1 when something must be mended)
import fs from "node:fs";
import path from "node:path";
import { browser, serve } from "./lib.mjs";

const [file, out] = process.argv.slice(2);
if (!file || !out) { console.log("node check.mjs SITE/page.html OUT"); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
const { url, close } = await serve(path.dirname(file)), b = await browser(), at = `${url}/${path.basename(file)}`;
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }, PC = { viewport: { width: 1280, height: 800 } };
const lines = [], shots = [];
const say = (ok, text, soft) => lines.push(`${ok ? "OK  " : soft ? "LOOK" : "MEND"} ${text}`);

async function visit(how, prepare = async () => {}) {
  const context = await b.newContext(how), page = await context.newPage(), loaded = [], errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", async (r) => loaded.push({ name: new URL(r.url()).pathname, bytes: Number(r.headers()["content-length"] || 0) }));
  await prepare(page, context);
  await page.goto(at, { waitUntil: "load" });
  const figure = page.locator(".model[data-model]").first();
  await figure.scrollIntoViewIfNeeded();
  const state = async (want = ["ready", "still"], ms = 40000) => {
    await page.waitForFunction(() => document.querySelector(".model[data-model]").dataset.state, null, { timeout: 10000 }).catch(() => {});
    if (!want.includes("asks") && (await figure.getAttribute("data-state")) === "asks") await figure.locator("button").click(); // data-ask: a tap brings it
    await page.waitForFunction((w) => w.includes(document.querySelector(".model[data-model]").dataset.state), want, { timeout: ms }).catch(() => {}); return figure.getAttribute("data-state"); };
  const pic = async (name) => { const png = await figure.screenshot(name ? { path: path.join(out, `${name}.png`) } : {}); if (name) shots.push({ name, png }); return png; };
  const drawn = () => figure.evaluate((f) => Number(f.dataset.drawn || 0));
  const pictureSeen = () => figure.evaluate((f) => { const i = f.querySelector("img"); return Boolean(i && i.complete && i.naturalWidth && getComputedStyle(i).opacity !== "0"); });
  return { page, context, figure, loaded, errors, state, pic, drawn, pictureSeen, done: () => context.close() };
}
const judge = await b.newPage();
// Mean difference of two pictures, 0 to 255
const differ = (a, c) => judge.evaluate(async ([a, c]) => {
  const read = async (s) => { const i = new Image(); i.src = `data:image/png;base64,${s}`; await i.decode(); const k = document.createElement("canvas"); k.width = 240; k.height = Math.round((240 * i.height) / i.width); const g = k.getContext("2d"); g.drawImage(i, 0, 0, k.width, k.height); return g.getImageData(0, 0, k.width, k.height).data; };
  const [x, y] = [await read(a), await read(c)]; let sum = 0;
  for (let i = 0; i < x.length; i++) sum += Math.abs(x[i] - y[i]);
  return sum / x.length;
}, [a.toString("base64"), c.toString("base64")]);

const tries = [
  async function pc() {
    const v = await visit(PC); const s = await v.state();
    say(s === "ready", `PC: the model shows (${s}${s === "still" ? `: ${await v.figure.getAttribute("data-why")}` : ""})`);
    if (s !== "ready") return v.done();
    await v.page.waitForTimeout(700); const before = await v.pic("pc"), box = await v.figure.boundingBox();
    const quiet = await v.drawn(); await v.page.waitForTimeout(800);
    const clip = await v.figure.getAttribute("data-clip"), more = (await v.drawn()) - quiet;
    if (!clip) say(more === 0, `it rests: ${more} pictures drawn in 0.8 s without a touch`);
    const y = box.y + box.height / 2;
    await v.page.mouse.move(box.x + box.width * 0.3, y); await v.page.mouse.down(); await v.page.mouse.move(box.x + box.width * 0.7, y, { steps: 6 }); await v.page.waitForTimeout(150); await v.page.mouse.up();
    await v.page.waitForTimeout(500); const turned = await v.pic("turned");
    say((await differ(before, turned)) > 1.5, "the mouse turns it");
    await v.figure.locator("canvas").focus(); await v.page.keyboard.press("ArrowRight"); await v.page.keyboard.press("ArrowRight"); await v.page.waitForTimeout(400);
    say((await differ(turned, await v.pic())) > 1, "the arrow keys turn it");
    if (clip) { // out of sight a moving model must rest too
      const run = await v.drawn(); await v.page.waitForTimeout(500); const moves = (await v.drawn()) > run;
      await v.figure.evaluate((f) => { f.style.marginTop = "4000px"; scrollTo(0, 0); }); await v.page.waitForTimeout(500);
      const n = await v.drawn(); await v.page.waitForTimeout(600); say(moves && (await v.drawn()) === n, `the clip "${clip}" plays, and rests out of sight`);
    }
    say(!v.errors.length, `no errors in the page ${v.errors[0] || ""}`);
    await v.done();
  },
  async function all() { // every model of the page, not only the first
    const v = await visit(PC), n = await v.page.locator(".model[data-model]").count(), bad = [];
    for (let i = 1; i < n; i++) {
      const f = v.page.locator(".model[data-model]").nth(i); await f.scrollIntoViewIfNeeded(); if ((await f.getAttribute("data-state")) === "asks") await f.locator("button").click();
      for (let k = 0; k < 60 && !/ready|still/.test(await f.getAttribute("data-state")); k++) await v.page.waitForTimeout(250);
      if ((await f.getAttribute("data-state")) !== "ready") bad.push(`number ${i + 1}: ${(await f.getAttribute("data-why")) || "does not come"}`);
    }
    if (n > 1) say(!bad.length, `all ${n} models of the page show ${bad.join("; ")}`); await v.done();
  },
  async function resize() { // no empty box while the window changes
    const v = await visit(PC); if ((await v.state()) !== "ready") return v.done();
    const empty = await v.figure.evaluate(async (f) => { const c = f.querySelector("canvas"), gl = c.getContext("webgl2"); let bad = 0; for (let i = 0; i < 6; i++) { f.style.width = `${300 + i * 20}px`; await new Promise((r) => requestAnimationFrame(() => { const m = new MessageChannel(); m.port1.onmessage = r; m.port2.postMessage(0); const o = new ResizeObserver(() => { o.disconnect(); const p = new Uint8Array(c.width * c.height * 4); gl.readPixels(0, 0, c.width, c.height, gl.RGBA, gl.UNSIGNED_BYTE, p); if (!p.some((x) => x)) bad++; }); o.observe(f); })); } return bad; });
    say(!empty, `it stays while the window changes its size${empty ? ` (${empty} empty pictures)` : ""}`); await v.done();
  },
  async function phone() {
    const v = await visit(PHONE); say((await v.state()) === "ready", "phone: the model shows");
    await v.page.waitForTimeout(700); const before = await v.pic("phone");
    const box = await v.figure.boundingBox(), cdp = await v.context.newCDPSession(v.page), x = box.x + box.width / 2, y = box.y + box.height / 2;
    const swipe = async (dx, dy) => {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
      for (let i = 1; i <= 8; i++) { await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: x + (dx * i) / 8, y: y + (dy * i) / 8 }] }); await v.page.waitForTimeout(16); }
      await v.page.waitForTimeout(120); await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); await v.page.waitForTimeout(500);
    };
    await swipe(130, 0); say((await differ(before, await v.pic())) > 1.5, "a finger sideways turns it");
    const room = await v.page.evaluate(() => document.documentElement.scrollHeight - innerHeight - scrollY), was = await v.page.evaluate(() => scrollY);
    if (room > 60) { await swipe(0, -140); say((await v.page.evaluate(() => scrollY)) > was + 30, "a finger up and down scrolls the page"); } else say(false, "scrolling over the model was not tried, the page is too short", true);
    say((await v.page.evaluate(() => document.documentElement.scrollWidth - innerWidth)) <= 1, "the page is not wider than the phone");
    const late = v.loaded.filter((l) => /\.(glb|gltf|bin)$|stage\.js/.test(l.name)), kb = Math.round(late.reduce((n, l) => n + l.bytes, 0) / 1024), glb = late.filter((l) => !/\.js/.test(l.name)).reduce((n, l) => n + l.bytes, 0) / 1e6;
    say(glb < 3, `3D costs ${kb} kB before the server packs it, the model ${glb.toFixed(2)} MB${glb >= 1 ? " (over 1 MB: optimize it)" : ""}`);
    if (glb >= 1 && glb < 3) say(false, "the model is over 1 MB, slow on a phone: gltf-transform optimize", true);
    await v.done();
  },
  async function first() { // the picture before 3D, and nothing jumps when 3D comes (a moving model is compared in its first pose)
    let go; const wait = new Promise((r) => (go = r));
    const v = await visit({ ...PC, reducedMotion: "reduce" }, (page) => page.route(/stage\.js/, async (r) => { await wait; await r.continue(); }));
    await v.page.waitForTimeout(500); say(await v.pictureSeen(), "the still picture is there before 3D"); const still = await v.pic();
    go(); await v.state(["ready"]); await v.page.waitForTimeout(800); const d = await differ(still, await v.pic());
    say(d < 2.5, `picture and 3D match (difference ${d.toFixed(1)} of 255)${d < 2.5 ? "" : ": make the picture again with add.mjs"}`);
    await v.done();
  },
  async function without() {
    const v = await visit(PHONE, (page) => page.addInitScript(() => { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return /webgl|webgpu/.test(kind) ? null : real.call(this, kind, ...more); }; }));
    await v.state(); await v.page.waitForTimeout(300); await v.pic("no 3D");
    say((await v.pictureSeen()) && !v.errors.length, "a browser without 3D keeps the picture");
    say(!v.loaded.some((l) => /stage\.js|\.glb/.test(l.name)), "and does not load the 3D files");
    await v.done();
  },
  async function lost() {
    const v = await visit(PC, (page) => page.route(/\.glb/, (r) => r.fulfill({ status: 404 }))); const s = await v.state(); await v.page.waitForTimeout(700);
    say(s === "still" && (await v.pictureSeen()) && !v.errors.length && !(await v.figure.locator("progress").count()), "a lost model file keeps the picture"); await v.done();
  },
  async function plain() { const v = await visit({ ...PC, javaScriptEnabled: false }); say((await v.figure.locator("img").screenshot()).length > 3000, "without JavaScript the picture is there"); await v.done(); },
  async function dropped() {
    const v = await visit(PC); await v.state(["ready"]);
    await v.figure.evaluate((f) => f.querySelector("canvas").getContext("webgl2").getExtension("WEBGL_lose_context").loseContext()); await v.state(["still"], 5000); await v.page.waitForTimeout(400);
    say(await v.pictureSeen(), "when the graphics card drops 3D the picture comes back"); await v.done();
  },
  async function calm() {
    const v = await visit({ ...PC, reducedMotion: "reduce" }); await v.state(["ready"]); const box = await v.figure.boundingBox(), y = box.y + box.height / 2;
    await v.page.mouse.move(box.x + 100, y); await v.page.mouse.down(); await v.page.mouse.move(box.x + 300, y, { steps: 3 }); await v.page.mouse.up(); await v.page.waitForTimeout(200);
    const n = await v.drawn(); await v.page.waitForTimeout(500); say((await v.drawn()) === n, "asked for less motion: it stops with the finger"); await v.done();
  },
  async function saver() {
    const v = await visit(PHONE, (page) => page.addInitScript(() => Object.defineProperty(navigator, "connection", { value: { saveData: true, effectiveType: "4g" } }))); await v.state(["asks", "ready", "still"]);
    const loadedFirst = v.loaded.some((l) => /stage\.js|\.glb/.test(l.name)), button = v.figure.locator("button"); say(!loadedFirst && (await button.count()) === 1, "saving data: a button first, no 3D files");
    if (await button.count()) { await button.click(); say((await v.state(["ready", "still"])) === "ready", "and the button brings it"); } await v.done();
  },
];
// Three at a time: each one paints 3D without a graphics card here
const queue = [...tries]; await Promise.all([0, 1, 2].map(async () => { for (let t; (t = queue.shift());) await t().catch((e) => say(false, `${t.name}: ${e.message.split("\n")[0]}`)); }));

await judge.setViewportSize({ width: 1700, height: 500 });
await judge.setContent(`<body style="margin:0;display:inline-flex;gap:12px;padding:12px;background:#888;color:#fff;font:18px sans-serif">${shots.sort((a, c) => a.name.localeCompare(c.name)).map((s) => `<div>${s.name}<br><img style="height:320px" src="data:image/png;base64,${s.png.toString("base64")}"></div>`).join("")}</body>`);
await judge.waitForTimeout(200); await judge.locator("body").screenshot({ path: path.join(out, "sheet.png") });
await b.close(); close();
console.log(`${lines.sort().join("\n")}\nNow open ${path.join(out, "sheet.png")}. Not seen here: a real phone's speed, Safari.`);
process.exit(lines.some((l) => l.startsWith("MEND")) ? 1 : 0);
