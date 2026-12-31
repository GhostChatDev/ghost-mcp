#!/usr/bin/env node
// Opens a page the way a cheap phone on a slow network does, measures it, and says what to mend first.
//   node scripts/measure.mjs demo OUT_FOLDER                    a slow and a fast copy of one small page, side by side
//   node scripts/measure.mjs page http://localhost:3000 OUT     your page (a production build, never the development server)
//   node scripts/measure.mjs folder dist OUT                    a folder with index.html, served here with gzip and caching
//   more: --click "#menu" measures how fast a press answers, --runs 5 (normally 3, the middle one counts), --budget budget.json
//         --signed-in state.json opens it with the cookies that Playwright saved (context.storageState). That file is a key: never in git, delete it after
// Writes report.md, report.json and what a person sees after 1 s, after 2.5 s and when loaded (no picture: still white). Exit 0: inside the budget, 1: over, 2: cannot run.
// Needs playwright: npm i -D playwright, then npx playwright install chromium (or a global one).
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { gzipSync } from "node:zlib";
import { existsSync, mkdirSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { extname, join, resolve, sep } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

const NET = { offline: false, latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 750e3 / 8 }, CPU = 4; // slow 4G, and a phone 4 times slower than this computer
const NORMAL = { lcp_ms: 2500, layout_shift: 0.1, press_ms: 200, blocked_ms: 200, total_kB: 500, script_kB: 170, style_kB: 30, font_kB: 100, picture_kB: 250, requests: 30 };
const args = process.argv.slice(2), opt = { runs: 3 };
for (const k of ["click", "runs", "budget", "signed-in"]) { const i = args.indexOf("--" + k); if (i >= 0) opt[k] = args.splice(i, 2)[1]; }
const [job, a, b] = args, folder = job === "demo" ? a : b;
if (!["demo", "page", "folder"].includes(job) || !folder) { console.error("node scripts/measure.mjs demo OUT | page ADDRESS OUT | folder DIR OUT   [--click SELECTOR] [--runs 3] [--budget FILE]"); process.exit(2); }
const out = resolve(folder); mkdirSync(out, { recursive: true });
const fromFile = f => { try { return JSON.parse(readFileSync(f, "utf8")); } catch (e) { console.error(`cannot read ${f}: ${e.message}`); process.exit(2); } };
const budget = { ...NORMAL, ...(opt.budget ? fromFile(opt.budget) : {}) }, storageState = opt["signed-in"] ? fromFile(opt["signed-in"]) : undefined;
let pw;
for (const at of [() => join(process.cwd(), "x.js"), () => import.meta.filename, () => join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")])
  try { pw ??= createRequire(at())("playwright"); } catch { /* next place */ }
if (!pw) { console.error("playwright is missing: npm i -D playwright && npx playwright install chromium"); process.exit(2); }
const browser = await pw.chromium.launch();

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".avif": "image/avif", ".woff2": "font/woff2", ".ico": "image/x-icon" };
async function serve(root, good = true) { // good: gzip, and files with a mark like app.3f9a21c4.js are kept for a year
  root = realpathSync(root);
  const s = createServer((q, r) => {
    let f; try { f = resolve(root, "." + decodeURIComponent(new URL(q.url, "http://x").pathname)); } catch { return r.writeHead(400).end(); }
    if (existsSync(f) && statSync(f).isDirectory()) f = join(f, "index.html");
    if (!existsSync(f) || !(realpathSync(f) + sep).startsWith(root + sep)) return r.writeHead(404).end();
    let body = readFileSync(f); const type = TYPES[extname(f)] || "application/octet-stream";
    const mark = `"${statSync(f).size}-${Math.round(statSync(f).mtimeMs)}"`; // "same file as before?" costs a few bytes
    r.setHeader("content-type", type);
    if (good) { r.setHeader("etag", mark); if (q.headers["if-none-match"] === mark) return r.writeHead(304).end(); }
    if (good) r.setHeader("cache-control", /[.-](?=\w*\d)\w{8,}\.\w+$/.test(f) ? "public, max-age=31536000, immutable" : "no-cache");
    if (good && /text|json|svg/.test(type) && /gzip/.test(q.headers["accept-encoding"] || "")) { body = gzipSync(body); r.setHeader("content-encoding", "gzip"); }
    r.end(body);
  }).listen(0, "127.0.0.1");
  await new Promise(ok => s.once("listening", ok));
  return { url: `http://127.0.0.1:${s.address().port}/`, stop: () => { s.closeAllConnections(); s.close(); } };
}

const WATCH = () => { // runs inside the page before anything else
  const m = window.__m = { lcp: 0, what: "", shift: 0, moved: [], blocked: 0, press: 0 };
  const watch = (type, f, more) => { try { new PerformanceObserver(l => l.getEntries().forEach(f)).observe({ type, buffered: true, ...more }); } catch { /* not in this browser */ } };
  const name = e => e?.nodeType === 1 ? e.tagName.toLowerCase() + (e.id ? "#" + e.id : typeof e.className === "string" && e.className ? "." + e.className.split(" ")[0] : "") : e?.parentElement ? name(e.parentElement) : "?";
  watch("largest-contentful-paint", e => { m.lcp = e.startTime; m.what = name(e.element) + (e.url ? " " + e.url.split("/").pop().slice(0, 60) : ""); });
  watch("layout-shift", e => { if (e.hadRecentInput) return; m.shift += e.value; for (const s of e.sources || []) if (m.moved.length < 6) m.moved.push(name(s.node)); });
  watch("longtask", e => { m.blocked += Math.max(0, e.duration - 50); });
  watch("event", e => { if (e.interactionId) m.press = Math.max(m.press, e.duration); }, { durationThreshold: 16 });
};

async function visit(ctx, url, shots) { // one visit; gives the plain facts
  const page = await ctx.newPage(), cdp = await ctx.newCDPSession(page), files = new Map();
  await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions", NET); await cdp.send("Emulation.setCPUThrottlingRate", { rate: CPU });
  cdp.on("Network.requestWillBeSent", e => files.set(e.requestId, { url: e.request.url, bytes: 0 }));
  cdp.on("Network.responseReceived", e => { const h = Object.fromEntries(Object.entries(e.response.headers).map(([k, v]) => [k.toLowerCase(), v])); Object.assign(files.get(e.requestId) || {}, { type: e.type, kept: e.response.fromDiskCache, zip: h["content-encoding"], cache: h["cache-control"] || "", mime: e.response.mimeType }); });
  cdp.on("Network.loadingFinished", e => { const f = files.get(e.requestId); if (f) f.bytes = e.encodedDataLength; });
  await page.addInitScript(WATCH);
  const film = []; // every frame the browser paints, with its time (a screenshot would wait for the first text and lie)
  cdp.on("Page.screencastFrame", e => { film.push([e.metadata.timestamp * 1000, e.data]); cdp.send("Page.screencastFrameAck", { sessionId: e.sessionId }).catch(() => {}); });
  if (shots) await cdp.send("Page.startScreencast", { format: "jpeg", quality: 80 });
  const came = await page.goto(url, { waitUntil: "load", timeout: 50000 }); await sleep(700);
  if (came && came.status() >= 400) throw new Error(`${url} answered ${came.status()}: that is an error page, nothing to measure`);
  const first = [...files.values()].filter(f => /^http/.test(f.url)).map(f => ({ ...f }));
  const facts = await page.evaluate(() => {
    const m = { ...window.__m }, dpr = devicePixelRatio, short = u => u.split("/").pop().split("?")[0].slice(0, 60);
    m.began = performance.timeOrigin; m.ttfb = performance.getEntriesByType("navigation")[0].responseStart; m.fcp = performance.getEntriesByName("first-contentful-paint")[0]?.startTime ?? 0;
    m.blocking = performance.getEntriesByType("resource").filter(r => r.renderBlockingStatus === "blocking").map(r => short(r.name));
    m.pictures = [...document.images].filter(i => i.currentSrc && !i.currentSrc.startsWith("data:")).map(i => { const r = i.getBoundingClientRect(); return { name: short(i.currentSrc), url: i.currentSrc, has: i.naturalWidth, needs: Math.round(r.width * dpr), below: r.top > innerHeight, lazy: i.loading === "lazy", sized: (i.hasAttribute("width") && i.hasAttribute("height")) || getComputedStyle(i).aspectRatio !== "auto" }; });
    m.fonts = [...document.styleSheets].flatMap(s => { try { return [...s.cssRules]; } catch { return []; } }).filter(r => r instanceof CSSFontFaceRule && !r.style.fontDisplay).map(r => r.style.fontFamily);
    return m;
  });
  if (shots) {
    await cdp.send("Page.stopScreencast"); facts.seen = {};
    for (const [name, ms] of [["1s", 1000], ["2.5s", 2500], ["loaded", 1e9]]) {
      const frame = facts.fcp && facts.fcp <= ms && film.filter(f => f[0] <= facts.began + ms).at(-1), file = join(out, `${shots}-${name}.jpg`);
      rmSync(file, { force: true }); if (frame) writeFileSync(file, Buffer.from(frame[1], "base64")); facts.seen[name] = !!frame;
    }
  }
  if (opt.click && shots) { await page.click(opt.click); await sleep(1200); facts.press = await page.evaluate(() => window.__m.press); }
  await page.close();
  return { ...facts, files: first };
}

const kB = n => Math.round(n / 102.4) / 10, middle = l => l.toSorted((x, y) => x - y)[l.length >> 1];
async function measure(url, name, runs) {
  const all = []; let again;
  for (let i = 0; i < runs; i++) { // a fresh browser window each time, so nothing is in its memory
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, storageState });
    all.push(await visit(ctx, url, i === 0 && name)); if (i === 0) again = await visit(ctx, url); await ctx.close();
  }
  const m = all[0], sum = t => kB(m.files.filter(f => !t || f.type === t).reduce((s, f) => s + f.bytes, 0)), mid = k => middle(all.map(x => x[k]));
  const got = { lcp_ms: Math.round(mid("lcp")), layout_shift: +mid("shift").toFixed(3), blocked_ms: Math.round(mid("blocked")), ...(opt.click ? { press_ms: mid("press") } : {}), total_kB: sum(), script_kB: sum("Script"), style_kB: sum("Stylesheet"), font_kB: sum("Font"), picture_kB: sum("Image"), requests: m.files.length };
  const size = u => kB(m.files.find(f => f.url === u)?.bytes || 0), todo = [], add = (cost, words) => todo.push([cost, words]), short = u => u.split("/").pop().split("?")[0] || "the page itself";
  for (const p of m.pictures) {
    if (p.needs && p.has > p.needs * 1.6) { const now = size(p.url); add(now * (1 - (p.needs / p.has) ** 2), `${p.name} is ${p.has} pixels wide and is shown on ${p.needs}: make it smaller (${now} kB now)`); }
    if (p.below && !p.lazy) add(size(p.url), `${p.name} is below the first screen: loading="lazy"`);
    if (!p.sized) add(20, `${p.name} has no width and height: the text jumps when it arrives`);
    if (p.lazy && m.what.includes(p.name)) add(100, `${p.name} is the biggest thing in the first screen and is loaded lazily: take loading="lazy" away, add fetchpriority="high"`);
  }
  for (const f of m.files) {
    if (f.type === "Image" && /png|jpe?g/.test(f.mime) && f.bytes > 60e3) add(kB(f.bytes) * .5, `${short(f.url)} (${kB(f.bytes)} kB) as WebP or AVIF is often half the size or less`);
    if (/text|script|json|svg/.test(f.mime) && !f.zip && f.bytes > 1500) add(kB(f.bytes) * .7, `${short(f.url)} is sent without compression (${kB(f.bytes)} kB): switch on gzip or brotli`);
    if (["Script", "Stylesheet", "Image", "Font"].includes(f.type) && !/max-age=[1-9]\d{3}|no-cache/.test(f.cache)) add(kB(f.bytes) * .3, `${short(f.url)} has no Cache-Control: the next visit may fetch it again`);
  }
  for (const f of m.files) if (f.type === "Font" && !/woff2/.test(f.mime + f.url)) add(kB(f.bytes) * .6, `font ${short(f.url)} (${kB(f.bytes)} kB) is not WOFF2: convert it, and keep only the letters you use`);
  if (m.blocking.length) add(60 * m.blocking.length, `nothing is drawn before these arrive: ${m.blocking.join(", ")}. Scripts: defer. Styles: one small file`);
  if (got.blocked_ms > budget.blocked_ms) add(got.blocked_ms, `the page is busy and deaf for ${got.blocked_ms} ms, mostly from scripts: load less, or cut the work into pieces`);
  if (got.layout_shift > .01) add(got.layout_shift * 1000, `these jump while loading: ${[...new Set(m.moved)].join(", ")}. Reserve their place`);
  if (got.press_ms > budget.press_ms) add(got.press_ms, `a press on ${opt.click} is answered after ${got.press_ms} ms: show something first, then do the work`);
  if (m.fonts.length) add(30, `font without font-display: ${m.fonts.join(", ")}: text stays invisible while it loads`);
  if (m.ttfb > 800) add(m.ttfb / 5, `the server starts to answer after ${Math.round(m.ttfb)} ms (150 of them are the slow network): look at queries and caching`);
  todo.sort((x, y) => y[0] - x[0]);
  return { name, url, got, first_text_ms: Math.round(m.fcp), server_ms: Math.round(m.ttfb), biggest_thing: m.what, white_after: Object.keys(m.seen).filter(k => !m.seen[k]), second_visit_kB: kB(again.files.reduce((s, f) => s + (f.kept ? 0 : f.bytes), 0)), over: Object.keys(got).filter(k => got[k] > budget[k]), todo: todo.map(t => t[1]), files: m.files.map(f => [short(f.url), kB(f.bytes)]).sort((x, y) => y[1] - x[1]).slice(0, 8) };
}
const NAMES = { lcp_ms: "Biggest thing is there (LCP), ms", layout_shift: "Things jump (CLS)", blocked_ms: "Page is busy, ms", press_ms: "Answer to a press, ms", total_kB: "All, kB", script_kB: "Scripts, kB", style_kB: "Styles, kB", font_kB: "Fonts, kB", picture_kB: "Pictures, kB", requests: "Requests" };
const write = list => {
  const rows = Object.keys(NAMES).filter(k => k in list[0].got).map(k => `| ${NAMES[k]} | ${budget[k]} | ${list.map(r => r.got[k] + (r.over.includes(k) ? " **over**" : "")).join(" | ")} |`);
  const text = `# How fast is it?\n\nPhone 390 wide, slow 4G (1.6 Mbit/s, 150 ms), processor ${CPU} times slower. A model, not a real phone.\n\n| | Budget | ${list.map(r => r.name).join(" | ")} |\n|---|---|${list.map(() => "---|").join("")}\n${rows.join("\n")}\n| First text, ms | | ${list.map(r => r.first_text_ms).join(" | ")} |\n| Second visit, kB | | ${list.map(r => r.second_visit_kB).join(" | ")} |\n`
    + list.map(r => `\n## ${r.name}\n\nBiggest thing in the first screen: ${r.biggest_thing}\n\n${r.white_after.length ? `Still a white page after ${r.white_after.join(" and ")}.\n\n` : ""}To mend, most useful first:\n\n${r.todo.map((t, i) => `${i + 1}. ${t}`).join("\n") || "Nothing found."}\n\nHeaviest: ${r.files.map(f => `${f[0]} ${f[1]} kB`).join(", ")}\n`).join("");
  writeFileSync(join(out, "report.md"), text); writeFileSync(join(out, "report.json"), JSON.stringify(list, null, 2)); console.log(text);
};

async function demoPages() { // the same words and the same picture, once careless and once with care
  const p = await browser.newPage(), pic = (w, type, q) => p.evaluate(([w, type, q]) => { const c = document.createElement("canvas"); c.width = w; c.height = w * .75; const x = c.getContext("2d"), u = w / 100; x.fillStyle = "#cfe3ea"; x.fillRect(0, 0, w, w); x.fillStyle = "#f3b43f"; x.beginPath(); x.arc(72 * u, 20 * u, 8 * u, 0, 7); x.fill(); for (let i = 0; i < 5; i++) { x.fillStyle = ["#8fb3b0", "#6b9a8f", "#4a7f6c", "#2f6350", "#1c4838"][i]; x.beginPath(); x.moveTo(0, w); for (let k = 0; k <= 100; k++) x.lineTo(k * u, (34 + i * 8 + 5 * Math.sin(k / (7 + i * 3) + i * 2)) * u); x.lineTo(w, w); x.fill(); } let s = 9; for (let i = 0; i < 3500; i++) { const r = () => (s = s * 16807 % 2147483647) / 2147483647, gx = r() * 100, gy = 62 + r() * 13; x.strokeStyle = `hsl(${90 + r() * 60} 40% ${20 + r() * 40}%)`; x.lineWidth = u * .15; x.beginPath(); x.moveTo(gx * u, gy * u); x.lineTo((gx + r() - .5) * u, (gy - 2 * r()) * u); x.stroke(); } return c.toDataURL(type, q).split(",")[1]; }, [w, type, q]).then(d => Buffer.from(d, "base64"));
  const words = "<h1>Walks from the station</h1><p>Six walks you can start without a car. Each one ends at a train.</p>", list = "<ul>" + ["Hill path, 9 km", "Along the river, 6 km", "Two farms, 12 km"].map(t => `<li>${t}</li>`).join("") + "</ul>";
  const look = "body{font:1.1rem/1.5 system-ui;margin:0 auto;max-width:40rem;padding:1rem;color:#1c3329}h1{line-height:1.1}img{width:100%;height:auto;border-radius:.5rem}button{font:inherit;padding:.8rem 1.2rem}", head = t => `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${t}</title>`;
  for (const d of ["slow", "fast"]) mkdirSync(join(out, d), { recursive: true });
  const put = (f, x) => writeFileSync(join(out, f), x), busy = ms => `for(const t=performance.now();performance.now()-t<${ms};);`;
  put("slow/hill.png", await pic(1160, "image/png")); put("fast/hill-780.4c1d9e02.webp", await pic(780, "image/webp", .72)); await p.close();
  put("slow/style.css", "@import url(more.css);" + look); put("slow/more.css", "/* " + "unused ".repeat(9000) + "*/");
  put("slow/all.js", `/* ${"everything for every page ".repeat(4500)}*/${busy(450)}addEventListener("load",()=>setTimeout(()=>{document.body.insertAdjacentHTML("afterbegin",'<p id="news" style="background:#fe9;padding:4rem 2rem">New: walks with snow</p>');document.getElementById("more").onclick=e=>{${busy(300)}e.target.textContent="Three more walks"}},300))`);
  put("slow/index.html", `${head("Slow")}<link rel="stylesheet" href="style.css"><script src="all.js"></script></head><body>${words}<img src="hill.png" alt="Green hills in the morning">${list}<button id="more">More walks</button></body></html>`);
  put("fast/app.7be20f51.js", `document.getElementById("more").onclick=e=>{e.target.textContent="Three more walks"}`);
  put("fast/index.html", `${head("Fast")}<style>${look}</style><script src="app.7be20f51.js" defer></script></head><body><p id="news" style="background:#fe9;padding:.5rem 1rem;margin:0">New: walks with snow</p>${words}<img src="hill-780.4c1d9e02.webp" width="780" height="585" fetchpriority="high" alt="Green hills in the morning">${list}<button id="more">More walks</button></body></html>`);
}

let code;
if (job === "demo") {
  opt.click = "#more"; await demoPages(); const res = [];
  for (const d of ["slow", "fast"]) { const s = await serve(join(out, d), d === "fast"); res.push(await measure(s.url, d, 1)); s.stop(); }
  write(res); const [s, f] = res, has = w => s.todo.some(t => t.includes(w)), wrong = [];
  for (const [ok, what] of [[s.over.length >= 4, "the slow page should be over the budget"], [!f.over.length, "the fast page should be inside the budget: " + f.over], [f.got.lcp_ms * 2 < s.got.lcp_ms, "the fast page should be twice as fast"], [f.second_visit_kB < 2, "the second visit of the fast page should cost nearly nothing"], [!f.todo.length, "nothing should be left to mend: " + f.todo],
    ...["make it smaller", "no width and height", "without compression", "Cache-Control", "nothing is drawn before", "busy and deaf", "jump while loading", "a press on"].map(w => [has(w), "not found in the slow page: " + w])]) if (!ok) wrong.push(what);
  console.log(wrong.length ? "WRONG: " + wrong.join("; ") : `OK: ${s.todo.length} faults found in the slow page, none in the fast one`); code = wrong.length ? 1 : 0;
} else {
  if (job === "folder" && !existsSync(join(a, "index.html"))) { console.error(`no index.html in ${a}`); process.exit(2); }
  const s = job === "folder" ? await serve(a) : null, r = await measure(s ? s.url : a, "page", Math.max(1, +opt.runs || 3)).catch(e => (console.error(e.message.split("\n")[0]), null)); s?.stop();
  if (r) { write([r]); console.log(r.over.length ? "OVER THE BUDGET: " + r.over.join(", ") : "OK: inside the budget"); } code = r ? +(r.over.length > 0) : 2;
}
await browser.close(); process.exit(code);
