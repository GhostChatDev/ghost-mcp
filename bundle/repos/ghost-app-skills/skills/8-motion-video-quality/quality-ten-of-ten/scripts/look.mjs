#!/usr/bin/env node
// Looks at a page like a visitor with a phone, a tablet and a computer: pictures at 390, 768 and 1280, and hard facts.
//   node scripts/look.mjs demo OUT_FOLDER                     two versions of a small page: one that works, one that is good
//   node scripts/look.mjs page http://localhost:3000 OUT_FOLDER [--signed-in state.json] [--no-links]
//        [--type "Find=zebra"] [--press "Take it"]          does this first, in this order, then looks: other states of the page.
//                                                           Once for each of the three sizes: an order is then sent three times
// Finds: past the edge, cut off text, taps under 44 pixels, covered buttons, pale or tiny text, missing labels, no visible focus,
// errors in the console, broken links and pictures, a page that jumps. Exit 0: nothing found, 1: something to mend, 2: cannot run.
// It opens pages and links and presses only the Tab key and what you name with --press (then use a test copy). Links that sound like signing out or deleting are not opened.
// state.json is a file from Playwright's context.storageState(): it is a key to the account, keep it out of git and delete it after.
// Needs playwright with Chromium: npm i -D playwright, then npx playwright install chromium.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { measure } from "./in-page.mjs";

const here = dirname(fileURLToPath(import.meta.url)), SIZES = [[390, 844], [768, 1024], [1280, 800]];
const args = process.argv.slice(2), take = (n) => { const i = args.indexOf(n); return i < 0 ? null : args.splice(i, 2)[1]; }, steps = [], flag = (n) => { const i = args.indexOf(n); return i >= 0 && !!args.splice(i, 1); };
for (let i; (i = args.findIndex((a) => a === "--press" || a === "--type")) >= 0;) steps.push(args.splice(i, 2));
const signedIn = args.includes("--signed-in"), state = take("--signed-in"), noLinks = flag("--no-links"), [job, ...rest] = args;
if (!((job === "demo" && rest[0]) || (job === "page" && rest[1]))) { console.error("node scripts/look.mjs demo OUT_FOLDER\nnode scripts/look.mjs page ADDRESS OUT_FOLDER [--signed-in state.json] [--no-links] [--type \"Find=zebra\"] [--press \"Take it\"]"); process.exit(2); }
const no = (words) => { console.error(words); process.exit(2); };
for (const [how, what] of steps) if (!what || what.startsWith("--") || (how === "--type" && !/^[^=]+=/.test(what))) no(how === "--type" ? "--type needs the field and the words, for example --type \"Find=zebra\"" : "--press needs the words on the button, for example --press \"Take it\"");
if (signedIn) { try { JSON.parse(readFileSync(state, "utf8")); } catch { no(`--signed-in: ${state ?? "(nothing)"} is not a file with a sign-in (storageState of Playwright)`); } }
process.on("uncaughtException", (e) => no(`stopped: ${e.message.split("\n")[0]}`));

let playwright;
for (const from of [join(process.cwd(), "x.js"), fileURLToPath(import.meta.url), join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")])
  try { playwright ??= createRequire(from)("playwright"); } catch { /* next place */ }
const browser = await playwright?.chromium.launch().catch((e) => console.error(e.message.split("\n")[0]));
if (!browser) { console.error("No browser: npm i -D playwright, then npx playwright install chromium"); process.exit(2); }

// runs before the page's own code: counts every jump that no finger caused
function watchJumps() {
  window.__jumps = [];
  const call = (n) => { const e = n?.nodeType === 1 ? n : n?.parentElement; return e ? `<${e.tagName.toLowerCase()}${e.id ? "#" + e.id : ""}> "${(e.innerText || "").replace(/\s+/g, " ").slice(0, 24)}"` : ""; };
  new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__jumps.push({ at: e.startTime, value: e.value, who: e.sources.slice(0, 2).map((s) => call(s.node)).filter(Boolean) }); }).observe({ type: "layout-shift", buffered: true });
  new PerformanceObserver((l) => { window.__biggest = Math.round(l.getEntries().at(-1).startTime); }).observe({ type: "largest-contentful-paint", buffered: true });
}
const worst = (jumps) => { let best = 0, sum = 0, from = -1e9, last = -1e9; for (const j of jumps) { if (j.at - last > 1000 || j.at - from > 5000) { sum = 0; from = j.at; } sum += j.value; last = j.at; best = Math.max(best, sum); } return best; };

async function look(address, out, todo = steps) {
  mkdirSync(out, { recursive: true });
  const all = new Map(), numbers = {}; let links = [], lost = [], byEye = [];
  const add = (kind, text, width) => { const k = `${kind}|${text.replace(/\d+ x \d+$/, "")}`; if (!all.has(k)) all.set(k, { kind, text, at: [] }); if (width && !all.get(k).at.includes(width)) all.get(k).at.push(width); };
  const context = async (o) => browser.newContext({ ...(state ? { storageState: state } : {}), ...o });
  await Promise.all(SIZES.map(async ([width, height]) => {
    const c = await context({ viewport: { width, height }, hasTouch: width < 1000 }), page = await c.newPage(); let bytes = 0;
    page.on("console", (m) => { if (m.type() === "error" && !/^Failed to load resource/.test(m.text())) add("error", `console: ${m.text().slice(0, 160)}`, width); });
    page.on("pageerror", (e) => add("error", `script stopped: ${e.message.split("\n")[0].slice(0, 160)}`, width));
    page.on("requestfailed", (r) => { if (r.failure()?.errorText !== "net::ERR_ABORTED") add("error", `did not arrive: ${r.url().slice(0, 120)} (${r.failure()?.errorText})`, width); });
    page.on("response", (r) => { if (r.status() >= 400) add("error", `${r.status()} for ${r.url().slice(0, 120)}`, width); bytes += Number(r.headers()["content-length"] || 0); });
    await page.route("**/*", async (r) => { if (["image", "font"].includes(r.request().resourceType())) await new Promise((yes) => setTimeout(yes, 400)); await r.continue().catch(() => {}); }); // late, as on a phone network
    await page.addInitScript(watchJumps);
    const answer = await page.goto(address, { waitUntil: "load", timeout: 30000 }).catch(async (e) => { console.error(`cannot open the page: ${e.message.split("\n")[0]}`); process.exit(2); });
    if (!answer || answer.status() >= 400) add("error", `the page itself answers ${answer?.status() ?? "nothing"}`, width);
    await page.waitForLoadState("networkidle", { timeout: 4000 }).catch(() => {}); await page.waitForTimeout(500);
    const early = await page.evaluate(() => window.__jumps);
    for (const [how, what] of todo) {
      const [label, words] = what.split(/=(.*)/s), named = { name: what };
      await (how === "--type" ? page.getByLabel(label).first().fill(words, { timeout: 5000 }) : page.getByRole("button", named).or(page.getByRole("link", named)).first().click({ timeout: 5000 })).catch((e) => add("error", `cannot do ${how} "${what}": ${e.message.split("\n")[0]}`, width));
      await page.waitForTimeout(600);
    }
    if (todo.length) await page.evaluate((l) => { window.__jumps = l; }, early); // what our own typing moved is wanted
    await page.screenshot({ path: join(out, `${width}-first.png`) });
    for (let y = 0, i = 0; i < 40 && y < await page.evaluate(() => document.documentElement.scrollHeight); y += height * .8, i++) { await page.evaluate((to) => scrollTo({ top: to, behavior: "instant" }), y); await page.waitForTimeout(60); } // wakes what loads late
    await page.waitForTimeout(500); await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await page.screenshot({ path: join(out, `${width}-all.png`), fullPage: true, animations: "disabled" });
    const jumps = await page.evaluate(() => window.__jumps), jump = worst(jumps), big = jumps.toSorted((a, b) => b.value - a.value)[0];
    if (jump > .1) add("jumps", `things move while the page loads: ${jump.toFixed(2)} (good is under 0.10), most of it ${big.who.join(" and ")}`, width);
    numbers[width] = { jump: +jump.toFixed(3), biggestPartAfterMs: await page.evaluate(() => window.__biggest), kb: Math.round(bytes / 1024) };
    const seen = await page.evaluate(measure, { width });
    for (const f of seen.faults) add(f.kind, f.text, width);
    byEye.push(...seen.byEye); links.push(...seen.links); lost.push(...seen.lost);
    if (width === 1280) await page.addStyleTag({ content: "*,*::before,*::after{transition:none!important;animation:none!important}" }).catch(() => {});
    if (width === 1280) for (let i = 0; i < 15; i++) { // Tab, and is it to be seen where I am?
      await page.keyboard.press("Tab");
      const at = await page.evaluate(() => { const e = document.activeElement; if (!e || e === document.body || e === window.__was) return null; e.scrollIntoView({ block: "center", behavior: "instant" }); const b = e.getBoundingClientRect(); return { who: `<${e.tagName.toLowerCase()}> "${(e.innerText || e.getAttribute("aria-label") || e.name || "").trim().slice(0, 30)}"`, clip: { x: Math.max(0, b.x - 8), y: Math.max(0, b.y - 8), width: b.width + 16, height: b.height + 16 } }; });
      if (!at) break; if (at.clip.width < 18) continue;
      const on = await page.screenshot({ clip: at.clip }); await page.evaluate(() => { window.__was = document.activeElement; __was.blur(); });
      const off = await page.screenshot({ clip: at.clip }); await page.evaluate(() => __was.focus({ preventScroll: true, focusVisible: true }));
      if (on.equals(off)) add("no focus", `${at.who} looks the same when Tab reaches it`, width);
    }
    const boxes = seen.faults.filter((f) => f.box); // the picture with red frames
    await page.evaluate((list) => { for (const { box: b, kind } of list) { const d = document.createElement("div"); d.textContent = kind; d.style.cssText = `all:initial;position:absolute;z-index:2147483647;pointer-events:none;left:${b.x - 2}px;top:${b.y - 2}px;width:${b.w}px;height:${b.h}px;outline:2px solid #e00;font:700 10px/1 sans-serif;color:#fff;text-shadow:0 0 2px #e00,0 0 2px #e00,0 0 3px #e00`; document.documentElement.append(d); } }, boxes);
    if (boxes.length) await page.screenshot({ path: join(out, `${width}-marked.png`), fullPage: true, animations: "disabled" });
    await c.close();
  }));
  for (const f of all.values()) f.at.sort((a, b) => a - b);
  for (const l of new Set(lost)) add("broken", `link ${l}`);
  const own = new URL(address).origin, web = new Map(links.filter((l) => /^https?:/.test(l.full)).map((l) => [l.full.split("#")[0], l.words]));
  const risky = /log-?out|sign-?out|abmelden|delete|remove|cancel|unsubscribe|confirm/i, inside = [...web].filter(([u]) => new URL(u).origin === own && !risky.test(u)).slice(0, noLinks ? 0 : 40);
  const c = await context({});
  for (const [u, words] of inside) { const r = await c.request.get(u, { timeout: 10000 }).catch((e) => ({ status: () => e.message.split("\n")[0] })); if (!(r.status() < 400)) add("broken", `link "${words}" to ${u.replace(own, "")} answers ${r.status()}`); }
  const p = await c.newPage(); await p.setViewportSize({ width: 1500, height: 100 }); // all three in one picture
  await p.setContent(`<body style="margin:20px;background:#777;display:flex;gap:20px;align-items:start;font:14px sans-serif;color:#fff">${SIZES.map(([w, h]) => `<figure style="margin:0;flex:${w / h}"><img style="width:100%;display:block" src="data:image/png;base64,${readFileSync(join(out, `${w}-first.png`)).toString("base64")}"><figcaption style="padding:6px 0">${w} x ${h}</figcaption></figure>`).join("")}`);
  await p.screenshot({ path: join(out, "sheet.png"), fullPage: true }); await c.close();
  const faults = [...all.values()], result = { address, faults, numbers, linksOpened: inside.length, linksNotOpened: web.size - inside.length, judgeByEye: [...new Set(byEye)] };
  writeFileSync(join(out, "facts.json"), JSON.stringify(result, null, 1)); return result;
}

function tell(r, out) {
  for (const kind of new Set(r.faults.map((f) => f.kind))) { const list = r.faults.filter((f) => f.kind === kind); console.log(`${kind} (${list.length})`); for (const f of list.slice(0, 8)) console.log(`  - ${f.text}${f.at.length ? `  [${f.at.join(", ")}]` : ""}`); if (list.length > 8) console.log(`  ... ${list.length - 8} more in facts.json`); }
  console.log(`numbers: ${Object.entries(r.numbers).sort((a, b) => a[0] - b[0]).map(([w, n]) => `${w}: jump ${n.jump}, biggest part after ${n.biggestPartAfterMs} ms`).join("; ")} (this computer, pictures 0.4 s late)`);
  console.log(`links: ${r.linksOpened} opened, ${r.linksNotOpened} not (other sites, signing out, over 40)`);
  if (r.judgeByEye.length) console.log(`text on a picture or a gradient, judge by eye: ${r.judgeByEye.slice(0, 5).join(" | ")}`);
  console.log(`pictures: ${out}/sheet.png, then *-first.png, *-all.png, *-marked.png\n`);
}

let wrong = 0;
if (job === "page") { const out = resolve(rest[1]), r = await look(rest[0], out); tell(r, out); wrong = r.faults.length; console.log(wrong ? `TO MEND: ${wrong}` : "No hard faults. That is a clean page, not yet a good one: open sheet.png and give marks."); }
else {
  const files = { "/before": ["before.html", "text/html"], "/after": ["after.html", "text/html"], "/shed.svg": ["shed.svg", "image/svg+xml"] };
  const server = createServer((q, a) => { const f = files[q.url]; if (!f && q.url !== "/rules") { a.statusCode = 404; return a.end("not here"); } a.setHeader("content-type", `${f?.[1] || "text/html"}; charset=utf-8`); a.end(f ? readFileSync(join(here, "demo", f[0])) : "<h1>House rules</h1>"); });
  await new Promise((yes) => server.listen(0, "127.0.0.1", yes)); const base = `http://127.0.0.1:${server.address().port}`, out = resolve(rest[0]);
  console.log("== before: it works"); const before = await look(`${base}/before`, join(out, "before")); tell(before, join(out, "before"));
  const [after, taken] = await Promise.all([look(`${base}/after`, join(out, "after")), look(`${base}/after`, join(out, "after-taken"), [["--type", "Find=l"], ["--press", "Take it"]])]); server.close();
  console.log("== after"); tell(after, join(out, "after")); console.log("== after, searched for \"l\" and took the first tool"); tell(taken, join(out, "after-taken"));
  for (const kind of ["past the edge", "small tap", "pale text", "small text", "no label", "error", "broken", "jumps", "no focus", "page"]) if (!before.faults.some((f) => f.kind === kind)) { wrong++; console.log(`WRONG: not found in the first version: ${kind}`); }
  if (after.faults.length || taken.faults.length) { wrong++; console.log("WRONG: the good version has faults"); }
  console.log(wrong ? "WRONG" : `OK: ${before.faults.length} hard faults in the first version, none in the good one. Compare the two sheet.png`);
}
await browser.close(); process.exit(wrong ? 1 : 0);
