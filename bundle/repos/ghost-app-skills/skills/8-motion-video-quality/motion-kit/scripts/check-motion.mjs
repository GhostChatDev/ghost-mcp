// Films the motions of a page as a sheet of pictures, and finds the ones that are slow, heavy or ignore "less motion".
//   node check-motion.mjs demo OUT_FOLDER            copies the kit and its demo page there, films all twelve motions, tries every hand movement
//   node check-motion.mjs page http://localhost:3000 OUT_FOLDER [--press "#menu"]     your own page: while loading, and after one press
//   node check-motion.mjs springs                    the CSS lines for the springs in motion-kit.js
// Needs playwright (npm i -D playwright, then npx playwright install chromium). Exit 0: fine, 1: something to mend, 2: cannot run.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { dirname, extname, join } from "node:path";
import { fileURLToPath } from "node:url";

const kit = join(dirname(fileURLToPath(import.meta.url)), "../references");
const LONGEST = 700, STEPS = [0.04, 0.12, 0.25, 0.42, 0.65, 1]; // ms, and the moments that are photographed (most happens early)
const TYPES = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript" };
const bad = [], check = (ok, words) => { if (!ok) bad.push(words); };

function playwright() {
  const places = [() => join(process.cwd(), "x.js"), () => import.meta.url, () => join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")];
  for (const place of places) try { return createRequire(place())("playwright"); } catch { /* next place */ }
  console.error("playwright is not here: npm i -D playwright"); process.exit(2);
}

/** Waits until something moves, stops it at 0 and tells what it is. Runs in the page. */
const hold = async () => {
  for (let i = 0; i < 40; i++) {
    const all = document.getAnimations().filter((a) => a.playState !== "finished" && !a.animationName?.startsWith("-ua-"));
    if (all.length) {
      all.forEach((a) => a.pause());
      return all.map((a) => {
        const t = a.effect.getComputedTiming(), endless = t.iterations === Infinity;
        const frames = a.effect.getKeyframes(), keys = new Set(frames.flatMap(Object.keys)); ["offset", "easing", "composite", "computedOffset"].forEach((k) => keys.delete(k));
        for (const k of keys) if (frames.length > 1 && frames.every((f) => f[k] === frames[0][k])) keys.delete(k); // named, but it stays the same
        const el = a.effect.target;
        return { name: a.animationName ?? a.transitionProperty ?? a.id, ms: endless ? t.duration : t.endTime, endless, props: [...keys],
          on: a.effect.pseudoElement ?? `${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : ""}` };
      });
    }
    await new Promise(requestAnimationFrame);
  }
  return [];
};
const at = (ms) => { for (const a of document.getAnimations()) { const t = a.effect.getComputedTiming(); a.pause(); a.currentTime = t.iterations === Infinity ? ms : Math.min(ms, t.endTime); } return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); };
const finish = () => { for (const a of document.getAnimations()) if (a.effect.getComputedTiming().iterations === Infinity) a.play(); else a.finish(); return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); };

function judge(name, moves) {
  for (const m of moves) {
    const heavy = m.props.filter((p) => !["transform", "opacity", "translate", "scale", "rotate"].includes(p));
    if (heavy.length) bad.push(`${name}: ${m.on} moves ${heavy.join(", ")}: use transform and opacity`);
    if (!m.endless && m.ms > LONGEST) bad.push(`${name}: ${m.on} takes ${Math.round(m.ms)} ms: ${LONGEST} at most, 200 to 400 for most`);
  }
}

/** One row of the sheet: start() sets it off, then six pictures of the part of the page from `top` on. */
async function film(page, rows, name, start, top = 0, height = 422) {
  await start();
  const moves = await page.evaluate(hold), pictures = [];
  if (!moves.length) { bad.push(`${name}: nothing moved`); return; }
  judge(name, moves);
  const total = Math.max(...moves.map((m) => m.ms));
  for (const s of STEPS) { await page.evaluate(at, total * s); pictures.push((await page.screenshot({ clip: { x: 0, y: top, width: 390, height }, type: "jpeg", quality: 80 })).toString("base64")); }
  rows.push({ name: `${name}, ${Math.round(total)} ms`, total, pictures });
  await page.evaluate(finish);
}
async function sheet(browser, rows, file) {
  const page = await browser.newPage({ viewport: { width: 1290, height: 800 } });
  await page.setContent(`<style>body{margin:12px;font:600 17px system-ui;background:#fff}p{margin:12px 0 5px}div{display:flex;gap:6px}figure{margin:0}img{width:204px;display:block;outline:1px solid #ccc}figcaption{font-size:12px;color:#666}</style>`
    + rows.map((r) => `<p>${r.name}</p><div>${r.pictures.map((p, i) => `<figure><img src="data:image/jpeg;base64,${p}"><figcaption>${Math.round(r.total * STEPS[i])} ms</figcaption></figure>`).join("")}</div>`).join(""));
  await page.screenshot({ path: file, fullPage: true }); await page.close();
}

const settle = (page) => page.evaluate(async () => { for (let i = 0; i < 200; i++) { if (!document.getAnimations().some((a) => a.playState === "running" && a.effect.getComputedTiming().iterations !== Infinity)) return; await new Promise((r) => setTimeout(r, 25)); } });
async function pull(page, x, y, dx, dy, ms) { // a finger that moves in small steps
  await page.mouse.move(x, y); await page.mouse.down();
  for (let i = 1; i <= 8; i++) { await page.mouse.move(x + (dx * i) / 8, y + (dy * i) / 8); if (ms) await page.waitForTimeout(ms / 8); }
}
const names = (page) => page.$$eval("#jobs .job b", (list) => list.map((b) => b.textContent).join(", "));

async function demo(out) {
  mkdirSync(out, { recursive: true });
  for (const f of ["motion-kit.css", "motion-kit.js"]) copyFileSync(join(kit, f), join(out, f));
  copyFileSync(join(kit, "demo.html"), join(out, "index.html"));
  const server = createServer((q, r) => { const f = q.url === "/" ? "/index.html" : q.url; try { const body = readFileSync(join(out, f.replaceAll("..", ""))); r.setHeader("content-type", TYPES[extname(f)] ?? "text/plain"); r.end(body); } catch { r.statusCode = 404; r.end(); } });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const address = `http://127.0.0.1:${server.address().port}/`, browser = await playwright().chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }), rows = [];
    page.on("pageerror", (e) => bad.push(`error in the page: ${e.message}`));
    const click = (q) => () => page.evaluate((s) => { document.querySelector(s).click(); }, q);
    await film(page, rows, "2 and 3 appear, a list", () => page.goto(address, { waitUntil: "commit" }).then(() => page.waitForSelector("#jobs li", { state: "attached" })));
    await page.screenshot({ path: join(out, "page-390.png") });
    check(await page.evaluate(() => document.documentElement.scrollWidth) <= 390, "the page slides sideways at 390 px");
    await film(page, rows, "1 press: the button gives way", async () => { const b = await page.locator("#add").boundingBox(); await page.mouse.move(b.x + b.width / 2, b.y + 20); await page.mouse.down(); }, 422);
    await page.mouse.move(195, 30); await page.mouse.up(); await settle(page);

    await film(page, rows, "4 sheet from below", click("#add"), 422); await settle(page);
    check(await page.evaluate(() => document.querySelector("#new").contains(document.activeElement)), "sheet: the focus is not inside");
    await film(page, rows, "12 error: the field shakes, words say why", click("#form .main"), 422);
    check(await page.$eval("#form [name=who]", (e) => e.getAttribute("aria-invalid")) === "true", "error: aria-invalid is missing");
    await page.keyboard.press("Escape"); await settle(page); await page.waitForTimeout(60);
    check(!(await page.$eval("#new", (d) => d.open)), "sheet: Escape does not close it");
    await page.evaluate(() => { document.querySelector("#add").focus(); document.querySelector("#add").click(); }); await settle(page);
    const top = await page.$eval("#new", (d) => d.getBoundingClientRect().top);
    await pull(page, 195, top + 15, 0, 40, 400); await page.waitForTimeout(120); await page.mouse.up(); await settle(page); await page.waitForTimeout(60);
    check(await page.$eval("#new", (d) => d.open && !d.style.transform), "sheet: a small pull must let it come back");
    await film(page, rows, "4 sheet: thrown down with the finger", async () => { await pull(page, 195, top + 15, 0, 110, 0); await page.mouse.up(); }, 422);
    await settle(page); await page.waitForTimeout(60);
    check(!(await page.$eval("#new", (d) => d.open)), "sheet: a throw must close it");
    check(await page.evaluate(() => document.activeElement.id) === "add", "sheet: the focus does not go back to its button");
    await page.evaluate(async () => { document.querySelector("#add").click(); await new Promise((r) => setTimeout(r, 60)); document.querySelector("#new").dispatchEvent(new Event("cancel", { cancelable: true })); });
    await settle(page); await page.waitForTimeout(80);
    check(!(await page.$eval("#new", (d) => d.open)), "sheet: closed while opening, but it stays");
    await click("#add")(); await settle(page); await page.fill("#form [name=who]", "Ada");
    await film(page, rows, "11 success", click("#form .main"), 422);
    await page.waitForFunction(() => document.querySelectorAll("#jobs .job").length === 5); await settle(page);

    const row = await page.locator(".job").nth(1).boundingBox(), before = await names(page);
    await pull(page, 250, row.y + 40, -60, 0, 500); await page.waitForTimeout(120); await page.mouse.up(); await settle(page); await page.waitForTimeout(60);
    check(await names(page) === before && !(await page.locator(".job").nth(1).getAttribute("style")).includes("transform"), "swipe: a small one must let the row come back");
    await film(page, rows, "10 swipe away: thrown to the left", async () => { await pull(page, 300, row.y + 40, -120, 0, 0); await page.mouse.up(); }, 0);
    await film(page, rows, "3, 7, 9 the rows close up, the sum counts, a toast comes", async () => { }, 0, 844);
    await page.waitForTimeout(80);
    check(await page.textContent(".sum") === "€200", `number: it ends at ${await page.textContent(".sum")}, not €200`);
    await settle(page); await page.click(".m-toast button"); await settle(page); await page.waitForTimeout(60);
    check(await names(page) === before && await page.$eval(".sum", (e) => e.dataset.value) === "184", "toast: Undo does not bring the row back to its place");
    check(await page.$$eval(".job", (all) => all.every((e) => !e.style.transform && !e.style.opacity)), "list: a row keeps a transform or an opacity");
    await film(page, rows, "8 skeleton, when it takes longer than 200 ms", async () => { await click("#load")(); await page.waitForSelector("[aria-hidden] .m-skeleton", { state: "attached" }); }, 0);
    await page.waitForFunction(() => !document.querySelector(".m-skeleton")); await settle(page);
    await film(page, rows, "6 page change, forward", click(".job .name")); await settle(page); await page.waitForTimeout(100);
    await page.screenshot({ path: join(out, "detail-390.png") });
    await film(page, rows, "5 dialog", click("#del"), 211); await settle(page);
    await click("#keep")(); await settle(page); await page.waitForTimeout(60);
    await film(page, rows, "6 page change, back", click("#back")); await settle(page);
    await click("#add")(); await settle(page); await page.evaluate(async () => { const k = await import("./motion-kit.js"); k.toast("Over the sheet", { action: "Undo", onAction: () => { window.undone = true; } }); }); await settle(page);
    await page.locator(".m-toast button").last().click({ timeout: 3000 }).catch(() => {});
    check(await page.evaluate(() => window.undone), "toast: its button cannot be pressed while a sheet is open");
    await page.keyboard.press("Escape"); await settle(page); await page.waitForTimeout(60);
    const twice = await page.evaluate(async () => { const { changePage } = await import("./motion-kit.js"), wait = (ms) => new Promise((r) => setTimeout(r, ms)); changePage(() => {}); await wait(60); const b = changePage(() => {}); await wait(80); const name = document.documentElement.className; await b; return name; });
    check(twice === "m-forward", "page change: a second one right after the first loses its direction");
    await sheet(browser, rows.slice(0, 7), join(out, "sheet-1.png")); await sheet(browser, rows.slice(7), join(out, "sheet-2.png"));

    const quiet = await browser.newPage({ viewport: { width: 390, height: 844 }, reducedMotion: "reduce" }); // the same page for people who asked for less
    await quiet.addInitScript(() => { window.travelled = []; const real = Element.prototype.animate; Element.prototype.animate = function (keys, how) { const t = keys.map((k) => k.transform ?? "none"); if (new Set(t).size > 1) window.travelled.push(this.className); return real.call(this, keys, how); }; });
    await quiet.goto(address); const css = await quiet.evaluate(() => document.getAnimations().map((a) => a.animationName));
    await quiet.click("#add"); await settle(quiet); await quiet.click("#form .main"); await quiet.keyboard.press("Escape"); await settle(quiet); await quiet.waitForTimeout(80);
    await quiet.click(".job .done"); await settle(quiet); await quiet.waitForTimeout(80);
    const left = await quiet.$$eval("#jobs .job", (l) => l.length), sum = await quiet.textContent(".sum");
    await quiet.click(".job .name"); await quiet.waitForSelector("#back"); await quiet.click("#back"); await quiet.waitForSelector("#jobs");
    const travelled = await quiet.evaluate(() => window.travelled);
    check(!css.length && !travelled.length, `less motion was asked for, but these travel: ${[...css, ...travelled]}`);
    check(left === 3 && sum === "€222", `less motion: finishing a job leaves ${left} rows and ${sum}`);
  } finally { await browser.close(); server.close(); }
  if (!bad.length) console.log(`DEMO OK: twelve motions. Look at ${join(out, "sheet-1.png")} and sheet-2.png`);
}

async function yours(address, out, press) {
  mkdirSync(out, { recursive: true });
  const browser = await playwright().chromium.launch(), rows = [];
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const go = () => page.goto(address, { waitUntil: "commit" }), hit = () => page.evaluate((q) => { const e = document.querySelector(q); if (!e) throw new Error(`nothing here is ${q}`); e.click(); }, press);
    if (press) { await page.goto(address, { waitUntil: "load" }); await settle(page); await film(page, rows, `after a press on ${press}`, hit); } else await film(page, rows, "while loading", go);
    if (rows.length) await sheet(browser, rows, join(out, "sheet.png"));
    const quiet = await browser.newPage({ viewport: { width: 390, height: 844 }, reducedMotion: "reduce" });
    await quiet.goto(address, { waitUntil: press ? "load" : "commit" }); if (press) await quiet.evaluate((q) => document.querySelector(q).click(), press);
    for (const m of await quiet.evaluate(hold)) if (m.props.some((p) => p !== "opacity") || m.endless) bad.push(`less motion was asked for, but ${m.on} still moves (${m.name || m.props})`);
  } finally { await browser.close(); }
  if (!bad.length) console.log(`OK. Look at ${join(out, "sheet.png")}`);
}

const [what, one, two] = process.argv.slice(2), p = process.argv.indexOf("--press");
try {
  if (what === "demo" && one) await demo(one);
  else if (what === "page" && two) await yours(one, two, p > 0 ? process.argv[p + 1] : undefined);
  else if (what === "springs") { const { spring, SPRINGS } = await import(join(kit, "motion-kit.js")); for (const [n, s] of Object.entries(SPRINGS)) { const a = spring(s); console.log(`  --m-spring-${n}: ${a.easing}; --m-spring-${n}-ms: ${a.duration}ms; /* ${s.stiffness} pulls, ${s.damping} brakes */`); } }
  else { console.error("node check-motion.mjs demo OUT | page ADDRESS OUT [--press SELECTOR] | springs"); process.exit(2); }
} catch (e) { // one plain line, no call log
  const why = e.message.split("\n")[0].replace(/^page\.\w+: (Error: )?/, "");
  if (what === "page" && /^net::|invalid URL|nothing here is|not a valid selector/.test(why)) { console.error(`cannot look at the page: ${why}`); process.exit(2); }
  bad.push(why);
}
for (const b of new Set(bad)) console.error(`MEND: ${b}`);
process.exit(bad.length ? 1 : 0);
