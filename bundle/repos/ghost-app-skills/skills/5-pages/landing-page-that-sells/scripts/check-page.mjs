#!/usr/bin/env node
// Checks a landing page: the words, one main button, the first screen, and takes pictures at 390 and 1280 pixels.
//   node scripts/check-page.mjs demo OUT_FOLDER                 the example page, and a bad copy that must be caught
//   node scripts/check-page.mjs page FILE_OR_ADDRESS OUT_FOLDER  your own page (a file, or http://localhost:3000)
//   add --proved when numbers of users, stars or places left are true and you know the source
// Mark every main button in your page with class="main" (or data-main). Exit 0: fine, 1: something to mend, 2: cannot run.
// The browser part needs playwright (npm i -D playwright, then npx playwright install chromium). Without it only the words are checked.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const HYPE = ["revolutionary", "game-changing", "game changer", "cutting-edge", "seamless", "effortless", "unleash", "unlock the", "supercharge",
  "next-level", "the next level", "world-class", "best-in-class", "all-in-one", "elevate your", "the future of", "powered by ai"];
const PRESSURE = [/\bonly \d+ (left|spots|seats|places)\b/i, /\bhurry\b/i, /\boffer ends\b/i, /\b\d+ people (are )?(looking|viewing)\b/i, /\blast chance\b/i,
  /\b(trusted|loved) by (over |more than )?[\d,.]*\s*\w*/i, /\bjoin (over |more than )?[\d,.]+k?\+? /i, /\b\d(\.\d)?\s?(out of|\/)\s?5\b/i, /★★★/];

const plain = html => html.replace(/<(script|style|title|svg)\b[\s\S]*?<\/\1>/gi, " ").replace(/<!--[\s\S]*?-->/g, " ").replace(/<[^>]+>/g, " ")
  .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();

function words(html) { // what can be seen in the text alone
  const bad = [], say = (ok, line) => ok || bad.push(line);
  html = html.replace(/<!--[\s\S]*?-->/g, " ");
  const one = re => (html.match(re) || [])[1]?.trim() ?? "";
  const text = plain(html), low = text.toLowerCase();
  const h1 = [...html.matchAll(/<h1\b[^>]*>([\s\S]*?)<\/h1>/gi)].map(m => plain(m[1]));
  say(/<html[^>]*\slang=/i.test(html), "the <html> tag has no lang");
  say(/<meta[^>]+name=["']viewport/i.test(html), "no viewport line: phones show the page tiny");
  const title = one(/<title>([\s\S]*?)<\/title>/i), about = one(/<meta[^>]+name=["']?description\b[^>]*?content="([^"]*)"/i) || one(/<meta[^>]+content="([^"]*)"[^>]+name=["']?description\b/i);
  say(title.length >= 15 && title.length <= 65, `the title has ${title.length} letters, wanted 15 to 65`);
  say(about.length >= 70 && about.length <= 165, `the description has ${about.length} letters, wanted 70 to 165`);
  say(h1.length === 1, `${h1.length} headlines (h1), wanted 1`);
  say(h1[0] && h1[0].split(" ").length <= 12, `the headline has ${h1[0]?.split(" ").length ?? 0} words, wanted 12 or fewer`);
  for (const w of HYPE) say(!low.includes(w), `empty word: "${w}". Say what it does instead`);
  if (!proved) for (const re of PRESSURE) { const m = text.match(re); say(!m, `"${m?.[0].trim()}": only when it is true and you can show the source (then run with --proved)`); }
  const long = text.split(/(?<=[.!?])\s+/).filter(s => s.split(" ").length > 32);
  say(long.length < 3, `${long.length} sentences over 32 words, for example: "${long[0]?.slice(0, 90)}..."`);
  say(/[€$£¥]\s?\d|\d\s?(€|euros?|dollars?|usd|eur|gbp)\b|\bfree\b/i.test(text), "no price anywhere, not even that it is free");
  const questions = (text.match(/\?/g) || []).length;
  say(questions >= 4, `${questions} questions answered, wanted 4 or more`);
  for (const m of html.matchAll(/<blockquote\b[\s\S]*?<\/blockquote>([\s\S]{0,300})/gi))
    say(/<(figcaption|cite)\b/i.test(m[0]), `a quote without a name: "${plain(m[0]).slice(0, 60)}"`);
  for (const m of html.matchAll(/<img\b[^>]*>/gi)) {
    say(/\salt=/i.test(m[0]), `picture without alt: ${m[0].slice(0, 80)}`);
    say(/\swidth=/i.test(m[0]) && /\sheight=/i.test(m[0]), `picture without width and height, the page will jump: ${m[0].slice(0, 80)}`);
  }
  return bad;
}

function loadPlaywright() {
  const tries = [() => createRequire(join(process.cwd(), "x.js")), () => createRequire(import.meta.url),
    () => createRequire(join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js"))];
  for (const t of tries) try { return t()("playwright"); } catch { /* next place */ }
  return null;
}

async function look(browser, address, out, name) { // what only a browser can tell
  const bad = [];
  for (const [w, h] of [[390, 844], [1280, 800]]) {
    const page = await browser.newPage({ viewport: { width: w, height: h }, reducedMotion: "reduce" });
    page.on("pageerror", e => bad.push(`${w}: error in the page: ${e.message}`));
    await page.goto(address, { waitUntil: "load" });
    await page.screenshot({ path: join(out, `${name}-${w}-first.png`) });
    await page.screenshot({ path: join(out, `${name}-${w}-all.png`), fullPage: true });
    const seen = await page.evaluate(high => {
      const rgb = c => (c.match(/[\d.]+/g) || []).map(Number);
      const light = c => { const [r, g, b] = c.slice(0, 3).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
      const visible = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && getComputedStyle(e).visibility === "visible"; };
      const mains = [...document.querySelectorAll(".main, [data-main]")].filter(visible).map(e => {
        const b = e.getBoundingClientRect(); return { text: e.textContent.trim(), to: e.getAttribute("href") || e.form?.getAttribute("action") || "", bottom: b.bottom, height: b.height }; });
      const pale = [], small = [];
      const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let n; (n = walk.nextNode());) {
        const e = n.parentElement, words = n.textContent.trim();
        if (words.length < 2 || !visible(e) || e.closest("script, style, svg")) continue;
        const s = getComputedStyle(e), size = parseFloat(s.fontSize);
        if (size < 14) small.push(`${size}px "${words.slice(0, 30)}"`);
        let on = e, back = null, picture = false;
        for (; on; on = on.parentElement) { const t = getComputedStyle(on); if (t.backgroundImage !== "none") { picture = true; break; }
          const c = rgb(t.backgroundColor); if (c.length === 3 || c[3] === 1) { back = c; break; } }
        if (picture || !/^rgb/.test(s.color)) continue; // text on a picture: judge it by eye
        const a = light(rgb(s.color)), b = light(back || [255, 255, 255]), contrast = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
        if (contrast < (size >= 24 || (size >= 18.6 && +s.fontWeight >= 700) ? 3 : 4.5)) pale.push(`${contrast.toFixed(1)} "${words.slice(0, 30)}"`);
      }
      const h1 = document.querySelector("h1")?.getBoundingClientRect();
      return { mains, pale, small, wide: document.documentElement.scrollWidth - innerWidth, h1: h1 ? h1.bottom <= high : false };
    }, h);
    const say = (ok, line) => ok || bad.push(`${w} pixels: ${line}`);
    say(seen.wide <= 0, `the page is ${seen.wide} pixels too wide and slides sideways`);
    say(seen.h1, "the headline is not whole in the first screen");
    say(seen.mains.length > 0, "no main button (class=\"main\" or data-main)");
    if (seen.mains.length) {
      say(seen.mains[0].bottom <= h, "the main button is under the first screen");
      say(seen.mains.every(m => m.height >= 44), "a main button is under 44 pixels high");
      const kinds = [...new Set(seen.mains.map(m => `${m.text} -> ${m.to}`))];
      say(kinds.length === 1, `the main buttons ask for different things: ${kinds.join("; ")}`);
    }
    say(!seen.pale.length, `text too pale (contrast): ${seen.pale.slice(0, 4).join(", ")}`);
    say(!seen.small.length, `text under 14 pixels: ${seen.small.slice(0, 4).join(", ")}`);
    await page.close();
  }
  return bad;
}

const args = process.argv.slice(2), [job, ...rest] = args.filter(a => a !== "--proved"), proved = args.includes("--proved");
if (!((job === "demo" && rest[0]) || (job === "page" && rest[1]))) {
  console.error("node scripts/check-page.mjs demo OUT_FOLDER\nnode scripts/check-page.mjs page FILE_OR_ADDRESS OUT_FOLDER"); process.exit(2);
}
const out = resolve(rest.at(-1)); mkdirSync(out, { recursive: true });
const pw = loadPlaywright(), browser = pw && await pw.chromium.launch().catch(e => (console.log("browser: " + e.message.split("\n")[0]), null));
if (!browser) console.log("No browser here: only the words were checked, no pictures.");

async function check(where, name) {
  const web = /^https?:/.test(where);
  if (!web && !existsSync(where)) { console.error(`not found: ${where}`); process.exit(2); }
  let html;
  try {
    if (web) { const r = await fetch(where); if (!r.ok) throw new Error(`it answered ${r.status}`); html = await r.text(); } else html = readFileSync(where, "utf8");
    if (web && browser) { const p = await browser.newPage(); await p.goto(where, { waitUntil: "load" }); html = await p.content(); await p.close(); }
  } catch (e) { console.error(`cannot open ${where}: ${(e.cause?.message || e.message).split("\n")[0]}`); process.exit(2); }
  return [...words(html), ...(browser ? await look(browser, web ? where : pathToFileURL(resolve(where)).href, out, name) : [])];
}
let wrong;
if (job === "page") { wrong = await check(rest[0], "page"); }
else {
  const good = join(out, "example.html"), poor = join(out, "bad-copy.html");
  copyFileSync(join(here, "../references/example.html"), good);
  writeFileSync(poor, readFileSync(good, "utf8").replace(/<h1>.*?<\/h1>/, "<h1>Unleash the seamless future of pottery studios with our revolutionary all-in-one platform for everyone</h1>")
    .replace('<a class="main" href="/sign-up">Set up your kiln</a>\n    <p class="under">', '<a class="main" href="/call" style="padding:2px;background:#cdd">Book a call</a>\n    <p class="under">Only 3 spots left. Trusted by 10,000 studios. ')
    .replace("<dl>", '<div style="width:1500px">wide</div><blockquote>It changed my life</blockquote><img src="x.png"><dl>'));
  wrong = await check(good, "example");
  const caught = await check(poor, "bad-copy");
  console.log(`bad copy: ${caught.length} faults found\n  - ${caught.join("\n  - ")}`);
  for (const must of ["empty word", "Only 3 spots", "Trusted by", "without a name", "without alt", ...(browser ? ["too wide", "different things", "contrast", "44 pixels"] : [])])
    if (!caught.some(c => c.includes(must))) wrong.push(`the check did not catch: ${must}`);
}
await browser?.close();
console.log(wrong.length ? `TO MEND (${wrong.length}):\n  - ${wrong.join("\n  - ")}` : `OK. ${browser ? `Now look at the pictures in ${out}` : "Words are fine"}`);
process.exit(wrong.length ? 1 : 0);
