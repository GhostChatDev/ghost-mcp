#!/usr/bin/env node
// Opens the example board in a real browser, counts every number again from the raw rows, and tries the filters, states and the file.
//   node scripts/board-tests.mjs demo OUT_FOLDER     writes board.html, pictures at 390 and 1280, a CSV and report.txt; exit 1 when a check fails
// Needs playwright: npm i -D playwright, then npx playwright install chromium (or a global one).
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

const [job, folder] = process.argv.slice(2);
if (job !== "demo" || !folder) { console.error("node scripts/board-tests.mjs demo OUT_FOLDER"); process.exit(2); }
const out = resolve(folder); mkdirSync(out, { recursive: true });
copyFileSync(join(import.meta.dirname, "../references/board.html"), join(out, "board.html"));
let pw;
for (const at of [() => join(process.cwd(), "x.js"), () => import.meta.filename, () => join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")])
  try { pw ??= createRequire(at())("playwright"); } catch { /* next place */ }
if (!pw) { console.error("playwright is missing: npm i -D playwright && npx playwright install chromium"); process.exit(2); }

const server = createServer((q, r) => r.setHeader("content-type", "text/html; charset=utf-8").end(readFileSync(join(out, "board.html")))).listen(0, "127.0.0.1");
await new Promise(ok => server.once("listening", ok));
const url = `http://127.0.0.1:${server.address().port}/repairs`, browser = await pw.chromium.launch(), lines = [], bad = [];
const say = (ok, words) => { lines.push((ok ? "ok    " : "WRONG ") + words); ok || bad.push(words); };
async function test(name, query, run, width = 1280) {
  const ctx = await browser.newContext({ viewport: { width, height: width < 500 ? 844 : 800 }, acceptDownloads: true }), p = await ctx.newPage();
  p.setDefaultTimeout(4000); p.on("pageerror", e => say(false, "error in the page: " + e.message));
  try { await p.goto(url + query); await run(p); } catch (e) { say(false, `${name}: ${e.message.split("\n")[0]}`); } finally { await ctx.close(); }
}
const settled = p => p.waitForFunction(() => document.querySelector("#found").textContent !== "Loading" && !document.querySelector(".list.old, .list[aria-busy=true]"));
const first = p => p.locator(".list tbody tr").first().innerText(), found = p => p.locator("#found").innerText(), search = p => new URL(p.url()).search;

await test("numbers", "", async p => {
  await settled(p);
  const rows = await p.evaluate(() => window.REPAIRS), today = "2026-01-15"; // counted here in another way than in the page
  const late = rows.filter(r => ["waiting", "working"].includes(r.status) && r.promised < today).length, open = rows.length - rows.filter(r => r.status === "collected").length;
  const money = Math.round(rows.filter(r => r.done && r.done >= "2025-12-19").reduce((s, r) => s + r.price, 0) / 100);
  const shown = async id => (await p.locator(`#${id} b`).innerText()).replace(/[^\d.]/g, "");
  say(+await shown("late") === late && +await shown("open") === open && +await shown("money") === money, `the numbers are right: ${late} late, ${open} in the shop, ${money} euros`);
  const bars = await p.locator(".bar").evaluateAll(b => b.map(x => [parseInt(x.querySelector("em").textContent.split(": ")[1]), x.querySelector("i").getBoundingClientRect().height, x.className]));
  say(bars.reduce((s, b) => s + b[0], 0) === rows.filter(r => r.done).length, "the bars together are all finished repairs");
  const scale = bars[1][1] / bars[1][0]; say(bars.every(b => Math.abs(b[1] - b[0] * scale) < 2), "twice as many is twice as high: the bars start at zero");
  say(bars.length === 12 && bars.some(b => b[0] === 0) && bars[11][2].includes("part"), "the empty week is there, the unfinished week looks different");
  await p.screenshot({ path: join(out, "board-1280.png"), fullPage: true });
  await p.locator("#late").click(); await p.waitForURL("**status=late"); await settled(p);
  say(await found(p) === `${late} repairs` && (await p.locator(".state").allInnerTexts()).every(t => t === "Late"), "a press on the number shows exactly these rows");
});
await test("address", "?status=all&q=chain&order=-price&page=2", async p => {
  await settled(p); const before = await first(p);
  say(await p.getByLabel("Search name, work or number").inputValue() === "chain" && await p.getByLabel("Show").inputValue() === "all" && (await p.locator("#page").innerText()).startsWith("Page 2"), "a link with filters opens the same view");
  await p.reload(); await settled(p); say(await first(p) === before, "a reload changes nothing");
  await p.getByLabel("Show").selectOption("collected"); await settled(p); say(!search(p).includes("page="), "another filter starts at page 1 again");
  await p.goBack(); await settled(p); say(await first(p) === before && await p.getByLabel("Show").inputValue() === "all", "the back button takes the last filter back");
});
await test("nonsense address", "?status=drop&order=evil&page=-5", async p => { await settled(p); say(/^\d+ repairs$/.test(await found(p)), "nonsense in the address gives the normal list"); });
await test("order", "?status=all", async p => {
  await settled(p); await p.getByRole("button", { name: "Price" }).click(); await p.waitForURL("**order=price"); await settled(p); await p.getByRole("button", { name: "Price" }).click(); await p.waitForURL("**order=-price"); await settled(p);
  const sums = (await p.locator(".list td.num").allInnerTexts()).map(t => +t.replace(/[^\d.]/g, ""));
  say(sums.every((s, i) => !i || s <= sums[i - 1]) && await p.locator("th.num").getAttribute("aria-sort") === "descending", "a press on Price sorts as numbers, and says so to a screen reader");
  say(await p.evaluate(() => document.activeElement.textContent.startsWith("Price")), "after sorting the keyboard is still on that button");
  const seen = []; for (let i = 1; ; i++) { seen.push(...await p.locator("th.no").allInnerTexts()); if (await p.getByRole("button", { name: "Next" }).isDisabled()) break; await p.getByRole("button", { name: "Next" }).click(); await p.waitForURL(`**page=${i + 1}`); await settled(p); }
  say(seen.length === 168 && new Set(seen).size === 168, "all pages together: every repair once, none twice");
});
await test("typing", "?status=all", async p => {
  await settled(p); const long = await p.evaluate(() => history.length);
  await p.getByLabel("Search name, work or number").pressSequentially("yuki", { delay: 30 }); await p.waitForTimeout(700); // the answer to "y" is the slowest and comes last
  say((await p.locator("td.who").allInnerTexts()).every(t => t === "Yuki Tanaka") && await p.evaluate(() => history.length) === long, "an old slow answer never replaces the new one, and typing leaves the history alone");
});
await test("file", "?status=all", async p => {
  await settled(p); const [file] = await Promise.all([p.waitForEvent("download"), p.locator("#export").click()]); await file.saveAs(join(out, file.suggestedFilename()));
  const text = readFileSync(join(out, file.suggestedFilename()), "utf8");
  say(text.startsWith("\ufeff") && text.split("\r\n").length === 169 && text.includes("Wiśniewski"), "the file has all 168 rows, not one page, and keeps the letters");
  const cells = await p.evaluate(() => ['=1+1', 'a "b", c', "two\nlines", -5].map(window.csvCell));
  say(JSON.stringify(cells) === JSON.stringify(["'=1+1", '"a ""b"", c"', '"two\nlines"', "-5"]), "a formula in a name is harmless, commas and lines stay in one cell");
});
await test("slow", "?demo=slow", async p => { say(await p.locator(".ghost").count() > 0 && await found(p) === "Loading", "while loading: gray lines in the shape of the list"); await p.screenshot({ path: join(out, "state-loading-390.png") }); }, 390);
await test("nothing found", "?q=submarine", async p => { await settled(p); await p.getByText("Nothing fits these filters").waitFor(); await p.getByRole("button", { name: "Show all repairs" }).click(); await p.locator("#found", { hasText: "168" }).waitFor(); say(true, "nothing found: says so, and one press leads out"); });
await test("empty", "?demo=empty", async p => { await p.getByText("No repairs yet").waitFor(); say(!/NaN|Infinity|undefined|null/.test(await p.locator("body").innerText()), "a new shop without data: words and a first step, no NaN"); await p.screenshot({ path: join(out, "state-empty-390.png"), fullPage: true }); }, 390);
await test("error", "?demo=error&status=late", async p => { await p.getByText("The list did not load").waitFor(); say(await p.locator("#late b").innerText() !== "", "the list fails: the numbers stay"); await p.getByRole("button", { name: "Try again" }).click(); await p.locator(".state.late").first().waitFor(); say(search(p).includes("status=late"), "Try again keeps the filter"); });
await test("phone", "?status=all&order=who", async p => {
  await settled(p); say(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "390 pixels: nothing slides sideways");
  say(await p.getByRole("table", { name: "Repairs" }).getByRole("row").count() === 11 && await p.getByRole("columnheader").count() >= 6, "as cards it is still a table for a screen reader");
  await p.screenshot({ path: join(out, "board-390.png"), fullPage: true });
}, 390);
await browser.close(); server.close();
lines.push("", bad.length ? `TO MEND: ${bad.length}` : `OK: ${lines.length} checks. Now look at the pictures in ${out}`);
writeFileSync(join(out, "report.txt"), lines.join("\n") + "\n"); console.log(lines.join("\n")); process.exit(bad.length ? 1 : 0);
