#!/usr/bin/env node
// Looks at a menu, a HUD or a web page the way a stranger does, and measures what eyes miss.
//   node look_at_ui.mjs PAGE.html|http://localhost:... OUT [--click "Continue"] [--sizes 390x844,844x390,1280x720] [--long]
// Writes OUT/sheet.png (as it is, squinted, grey, for every size), one picture per size, OUT/report.json.
// MEND lines are measured faults (exit 1), LOOK lines are for your eyes. --click presses something first. --long: whole page.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const [page_, out] = args.filter((a, i) => !a.startsWith("--") && !["--click", "--sizes"].includes(args[i - 1]));
if (!page_ || !out) { console.log("node look_at_ui.mjs PAGE.html|URL OUT [--click TEXT] [--sizes 390x844,1280x720] [--long]"); process.exit(2); }
let playwright;
for (const from of [import.meta.url, path.join(process.cwd(), "x.js")]) try { playwright ??= createRequire(from)("playwright"); } catch { /* try the next place */ }
if (!playwright) { console.log("Needs playwright: npm install playwright && npx playwright install chromium"); process.exit(2); }
const url = /^https?:/.test(page_) ? page_ : pathToFileURL(path.resolve(page_)).href;
const sizes = opt("--sizes", "390x844,844x390,1280x720").split(",").map((s) => s.split("x").map(Number));
const long = args.includes("--long");
fs.mkdirSync(out, { recursive: true });

const browser = await playwright.chromium.launch();
const lines = [], shots = [];
const add = (kind, at, text) => { if (!lines.some((l) => l.kind === kind && l.text === text)) lines.push({ kind, at, text }); };

// Runs in the page: every visible piece of text and every control
const collect = () => {
  const shown = (e) => {
    const r = e.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    for (let p = e; p; p = p.parentElement) if (Number(getComputedStyle(p).opacity) < 0.05 || p.getAttribute("aria-hidden") === "true") return false;
    return true;
  };
  const say = (e) => (e.innerText || e.getAttribute("aria-label") || e.id || e.tagName).trim().replace(/\s+/g, " ").slice(0, 40);
  const box = (r) => ({ x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: r.height });
  const texts = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const n = walk.currentNode, e = n.parentElement;
    if (!n.data.trim() || !e || /SCRIPT|STYLE|NOSCRIPT|TITLE/i.test(e.tagName) || !shown(e)) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    const r = range.getBoundingClientRect(), s = getComputedStyle(e);
    if (r.width < 2 || r.right <= 0 || r.x >= innerWidth) continue;
    const over = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); // under an open panel nobody reads it
    if (over && !over.contains(e) && !e.contains(over)) continue;
    const clip = e.scrollWidth > e.clientWidth + 2 && /hidden|clip/.test(s.overflowX);
    texts.push({ text: n.data.trim().slice(0, 40), ...box(r), size: parseFloat(s.fontSize), weight: Number(s.fontWeight), color: e instanceof SVGElement ? s.fill : s.color, family: s.fontFamily.split(",")[0].replace(/["']/g, ""),
      caps: s.textTransform === "uppercase" && parseFloat(s.letterSpacing) > parseFloat(s.fontSize) * 0.12, painted: /text/.test(s.webkitBackgroundClip || s.backgroundClip) && s.backgroundImage !== "none", clip, off: Boolean(e.closest(":disabled,[aria-disabled=true]")), per: r.width / (n.data.trim().length || 1), lines: Math.round(r.height / (parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.2)) });
  }
  const controls = [...document.querySelectorAll("button,a[href],input,select,textarea,summary,[role=button],[role=menuitem],[tabindex='0']")].filter(shown).map((e) => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return { text: say(e), ...box(r), inline: s.display === "inline" && Boolean(e.closest("p,li,dd")), look: [Math.round(r.height), s.backgroundColor, s.backgroundImage, s.fontSize, s.fontWeight, s.borderColor].join("|"), named: Boolean((e.innerText || e.getAttribute("aria-label") || e.title || e.labels?.[0]?.innerText || "").trim()) };
  });
  const styles = [...document.querySelectorAll("body *")].filter(shown).map((e) => { const s = getComputedStyle(e); return { radius: s.borderTopLeftRadius, blur: s.backdropFilter !== "none", tag: say(e), all: s.transitionProperty === "all" && parseFloat(s.transitionDuration) > 0, slow: /width|height|top|left|margin|padding/.test(s.transitionProperty) && parseFloat(s.transitionDuration) > 0 }; });
  // Letters that are not on this computer and not with the page: the measure is the same as without them
  const pen = document.createElement("canvas").getContext("2d"), wide = (f) => { pen.font = `40px ${f}`; return pen.measureText("mmWAVilgQ&47").width; };
  const missing = [...new Set(texts.map((t) => t.family))].filter((f) => !/^(serif|sans-serif|monospace|cursive|fantasy|math|emoji|system-ui|ui-.*|-apple-system|blinkmacsystemfont)$/i.test(f) && ["serif", "monospace"].every((b) => wide(`"${f}", ${b}`) === wide(b)));
  return { missing, texts, controls, styles, wide: document.documentElement.scrollWidth - innerWidth, tall: document.documentElement.scrollHeight / innerHeight };
};
const lum = ([r, g, b]) => { const f = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

const work = await browser.newPage(); // a second page that reads pixels and glues the sheet
const pixels = (png, spots) => work.evaluate(async ({ png, spots }) => {
  const img = new Image(); img.src = png; await img.decode();
  const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
  const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(img, 0, 0);
  return spots.map(({ x, y, w, h }) => {
    x = Math.max(0, Math.floor(x)); y = Math.max(0, Math.floor(y)); w = Math.min(img.width - x, Math.ceil(w)); h = Math.min(img.height - y, Math.ceil(h));
    if (w < 1 || h < 1) return null;
    const d = g.getImageData(x, y, w, h).data, got = [];
    for (let i = 0; i < d.length; i += 4 * Math.max(1, Math.floor(d.length / 4 / 400))) got.push([d[i], d[i + 1], d[i + 2]]);
    return got;
  });
}, { png: `data:image/png;base64,${png.toString("base64")}`, spots });

async function open(size, reduced = false) {
  const phone = Math.min(...size) < 500;
  const context = await browser.newContext({ viewport: { width: size[0], height: size[1] }, hasTouch: phone, isMobile: phone, reducedMotion: reduced ? "reduce" : "no-preference" });
  const p = await context.newPage();
  p.on("pageerror", (e) => add("MEND", "", `the page has an error: ${e.message.slice(0, 120)}`));
  await p.goto(url, { waitUntil: "load" }); await p.waitForTimeout(1500);
  if (opt("--click")) { // by the button's name first (a symbol has only that), then by any words
    const word = opt("--click"), ways = [p.getByRole("button", { name: word }), p.getByRole("link", { name: word }), p.getByLabel(word), p.getByText(word)];
    let done = false;
    for (const way of ways) for (const one of await way.all()) if (!done && (await one.isVisible())) done = await one.click({ timeout: 3000 }).then(() => true, () => false);
    if (!done) { console.log(`MEND [${size.join("x")}] nothing called "${word}" can be pressed`); await browser.close(); process.exit(1); }
    await p.waitForTimeout(1200);
  }
  if (long) { // things that come in while scrolling
    for (let y = 0, end = 1; y < 40 && y < end; y++) { end = await p.evaluate((h) => (scrollBy({ top: h, behavior: "instant" }), document.documentElement.scrollHeight / h), size[1] * 0.7); await p.waitForTimeout(80); }
    await p.evaluate(() => scrollTo({ top: 0, behavior: "instant" })); await p.waitForTimeout(400);
  }
  return { p, context, phone };
}

await Promise.all(sizes.map(async (size, nth) => {
  const at = size.join("x"), { p, context, phone } = await open(size);
  const first = await p.screenshot(), png = long ? await p.screenshot({ fullPage: true }) : first;
  fs.writeFileSync(path.join(out, `${at}.png`), png); shots[nth] = { at, png, first };
  const got = await p.evaluate(collect);
  // The ground behind the letters, from the real picture: once more without letters
  await p.addStyleTag({ content: "*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;caret-color:transparent!important;transition:none!important}svg text,svg tspan{fill:transparent!important}" });
  const inView = got.texts.filter((t) => long || (t.y < size[1] && t.y + t.h > 0));
  const grounds = await pixels(await p.screenshot({ fullPage: long }), inView);
  inView.forEach((t, i) => {
    if (!grounds[i] || t.painted || t.off) return;
    const c = t.color.match(/[\d.]+/g)?.map(Number); if (!c || c.length < 3) return;
    const a = c[3] ?? 1, all = grounds[i].map((g) => contrast(c.slice(0, 3).map((v, k) => v * a + g[k] * (1 - a)), g)).sort((x, y) => x - y);
    t.contrast = all[Math.floor(all.length * 0.1)]; // a tenth of the ground may be worse
    if (contrast(...[0.1, 0.9].map((q) => grounds[i].toSorted((x, y) => lum(x) - lum(y))[Math.floor(grounds[i].length * q)])) > 1.6) add("LOOK", at, `"${t.text}" lies on a busy part of the picture: move one of them`);
    const need = t.size >= 24 || (t.size >= 18.6 && t.weight >= 700) ? 3 : 4.5;
    if (t.contrast < need) add("MEND", at, `"${t.text}" is hard to read: contrast ${t.contrast.toFixed(1)}, needs ${need}`);
  });
  if (got.wide > 1) add("MEND", at, `the page is ${got.wide} px wider than the screen`);
  if (!long && !opt("--click") && size[1] < size[0] && got.tall > 1.02) add("LOOK", at, `the screen scrolls (${got.tall.toFixed(1)} screens high)`);
  if (long && got.controls.length && !got.controls.some((c) => !c.inline && c.h >= 40 && c.y + c.h <= size[1])) add("MEND", at, "no button on the first screen: people must scroll before they can do anything");
  for (const t of got.texts) {
    if (t.size < (phone ? 13 : 12)) add("MEND", at, `"${t.text}" is ${t.size.toFixed(0)} px, too small to read`);
    if (t.clip) add("MEND", at, `"${t.text}" is cut off`);
    if (t.lines > 2 && t.w / t.per > 620) add("LOOK", at, `"${t.text}" has long text, check the line length`);
  }
  for (const c of got.controls) {
    if (!c.named) add("MEND", at, `a control has no name (${c.text})`);
    if (phone && !c.inline && (c.w < 44 || c.h < 44)) add("MEND", at, `"${c.text}" is ${c.w.toFixed(0)} x ${c.h.toFixed(0)}, a finger needs 44 x 44`);
    if (!long && !got.wide && (c.x < -1 || c.x + c.w > size[0] + 1)) add("MEND", at, `"${c.text}" hangs over the edge`);
    if (!long && got.tall <= 1.02 && c.y + c.h > size[1] + 1) add("MEND", at, `"${c.text}" is below the screen and nothing scrolls`);
  }
  // Keyboard: does each control show that it is chosen?
  if (!phone) {
    const { p: k, context: kc } = await open(size);
    const see = () => k.evaluate(() => { const e = document.activeElement; if (!e || e === document.body) return null; const all = [e, ...e.querySelectorAll("*")].flatMap((x) => [getComputedStyle(x), getComputedStyle(x, "::before"), getComputedStyle(x, "::after")]); const again = "looked" in e.dataset; e.dataset.looked = "yes"; return { again, text: (e.innerText || e.getAttribute("aria-label") || e.tagName).trim().slice(0, 40), css: all.map((s) => [s.outlineStyle + s.outlineWidth + s.outlineColor, s.boxShadow, s.backgroundColor, s.backgroundImage, s.color, s.borderColor, s.transform, s.opacity, s.textDecorationLine, s.width].join()).join() }; });
    await k.addStyleTag({ content: "*,*::before,*::after{transition:none!important;animation:none!important}" });
    let reached = 0;
    for (let i = 0; i < 60; i++) {
      await k.keyboard.press("Tab"); const on = await see(); if (!on || on.again) break; reached++;
      const off = await k.evaluate(() => { const e = document.activeElement; e.blur(); const all = [e, ...e.querySelectorAll("*")].flatMap((x) => [getComputedStyle(x), getComputedStyle(x, "::before"), getComputedStyle(x, "::after")]); const css = all.map((s) => [s.outlineStyle + s.outlineWidth + s.outlineColor, s.boxShadow, s.backgroundColor, s.backgroundImage, s.color, s.borderColor, s.transform, s.opacity, s.textDecorationLine, s.width].join()).join(); e.focus({ focusVisible: true }); return css; });
      if (off === on.css) add("MEND", at, `"${on.text}" does not show that the keyboard is on it`);
    }
    if (!reached && got.controls.length) add("MEND", at, "the Tab key reaches nothing");
    await kc.close();
  }
  // Sameness: what makes a screen look made by nobody
  const count = (list) => [...list.reduce((m, v) => m.set(v, (m.get(v) || 0) + 1), new Map())].sort((a, b) => b[1] - a[1]);
  const kinds = count(got.texts.map((t) => Math.round(t.size))), radii = count(got.styles.map((s) => s.radius).filter((r) => r !== "0px" && !r.includes("%"))), looks = count(got.controls.filter((c) => !c.inline).map((c) => c.look));
  const caps = got.texts.filter((t) => t.caps).length;
  if (kinds.length > 7) add("LOOK", at, `${kinds.length} letter sizes (${kinds.map((k) => k[0]).sort((a, b) => a - b).join(", ")}): 4 or 5 are enough`);
  if (radii.length > 4) add("LOOK", at, `${radii.length} different round corners (${radii.map((r) => r[0]).join(", ")})`);
  if (looks.length && looks[0][1] >= 3 && looks.length === 1) add("LOOK", at, `all ${looks[0][1]} controls look the same: which one comes first?`);
  if (got.missing.length) add("LOOK", at, `the letters ${got.missing.map((f) => `"${f}"`).join(", ")} are not here: people see other ones. Put the font file beside the page (get_font.mjs)`);
  const plain = got.texts.filter((t) => /^(serif|times|times new roman)$/i.test(t.family));
  if (plain.length) add("LOOK", at, `${plain.length} texts in the browser's own serif letters, it looks unfinished: "${plain[0].text}"`);
  const read = got.texts.filter((t) => t.text.length > 35).map((t) => t.size).sort((x, y) => x - y);
  if (size[0] >= 1200 && read.length && read[Math.floor(read.length / 2)] < 19) add("LOOK", at, `most text to read is ${read[Math.floor(read.length / 2)].toFixed(0)} px on a wide screen: 20 to 22 reads better`);
  if (caps > 3) add("LOOK", at, `${caps} texts in WIDE CAPITALS, the most used cliche`);
  if (got.texts.some((t) => t.painted)) add("LOOK", at, "letters filled with a gradient, a cliche: does it say something here?");
  if (got.styles.filter((s) => s.blur).length > 1) add("LOOK", at, `${got.styles.filter((s) => s.blur).length} frosted glass layers: slow on phones, and a cliche`);
  if (got.styles.some((s) => s.all)) add("MEND", at, `"${got.styles.find((s) => s.all).tag}" moves with "transition: all", name what moves`);
  if (got.styles.some((s) => s.slow)) add("LOOK", at, `"${got.styles.find((s) => s.slow).tag}" animates its size or place: use transform`);
  await context.close();
}));

// Asked for less motion: does anything big still move by itself?
{
  const { p, context } = await open(sizes[0], true);
  const moving = await p.evaluate(() => document.getAnimations().filter((a) => a.playState === "running" && a.effect?.getComputedTiming().iterations === Infinity && a.effect.getKeyframes().some((k) => k.transform || k.translate || k.scale || k.rotate)).length);
  if (moving) add("MEND", "", `${moving} things keep moving for people who asked for less motion`);
  await context.close();
}

// The sheet: as it is, squinted (what leads?), grey (does light and dark carry it?)
const cell = (s, f, i) => `<img src="data:image/png;base64,${(i ? s.first : s.png).toString("base64")}" style="height:${long && !i ? 1500 : 360}px;filter:${f};display:block">`;
await work.setViewportSize({ width: 1800, height: 900 });
await work.setContent(`<body style="margin:0;background:#777;font:20px sans-serif;color:#fff;display:inline-block">${["none", "blur(9px)", "grayscale(1)"].map((f, i) => `<div style="padding:10px 14px 0">${["as it is", "squinted: what do you see first?", "grey: can you still tell what matters?"][i]}</div><div style="display:flex;gap:14px;padding:8px 14px;overflow:hidden">${shots.map((s) => `<div style="overflow:hidden;flex:none">${cell(s, f, i)}</div>`).join("")}</div>`).join("")}</body>`);
await work.waitForTimeout(200);
await work.locator("body").screenshot({ path: path.join(out, "sheet.png") });
await browser.close();

// The same fault in many places is one line with a count; report.json keeps them all
const every = lines.sort((a, b) => b.kind.localeCompare(a.kind)).slice(), kinds = new Map();
for (const l of every) { const k = l.kind + l.text.replace(/"[^"]*"/, "").replace(/[\d.]+/g, "#"); kinds.set(k, [...(kinds.get(k) || []), l]); }
lines.splice(0, lines.length, ...[...kinds.values()].map((same) => (same.length < 4 ? same : [{ ...same[0], text: `${same[0].text} (and ${same.length - 1} more like this: ${same.slice(1, 4).map((l) => l.text.match(/"[^"]*"/)?.[0]).filter(Boolean).join(", ")} ...)` }])).flat());
fs.writeFileSync(path.join(out, "report.json"), JSON.stringify({ page: page_, lines: every }, null, 1));
for (const l of lines) console.log(`${l.kind} ${l.at ? `[${l.at}] ` : ""}${l.text}`);
const mend = lines.filter((l) => l.kind === "MEND").length;
console.log(`${mend} to mend, ${lines.length - mend} to look at. Now open ${path.join(out, "sheet.png")}: numbers do not see beauty.`);
process.exit(mend ? 1 : 0);
