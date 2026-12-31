#!/usr/bin/env node
// Fills in the example form in a real browser the way people do: mistakes, reload, lost connection, double press, keyboard only, no script.
//   node scripts/form-tests.mjs demo OUT_FOLDER     writes pictures at 390 and 1280 and report.txt, exit 1 when a check fails
// Needs playwright: npm i -D playwright, then npx playwright install chromium (or a global one).
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { GOOD, start } from "./form-server.mjs";

const [job, folder] = process.argv.slice(2);
if (job !== "demo" || !folder) { console.error("node scripts/form-tests.mjs demo OUT_FOLDER"); process.exit(2); }
const out = resolve(folder); mkdirSync(out, { recursive: true });
let pw;
for (const at of [() => join(process.cwd(), "x.js"), () => import.meta.filename, () => join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")])
  try { pw ??= createRequire(at())("playwright"); } catch { /* next place */ }
if (!pw) { console.error("playwright is missing: npm i -D playwright && npx playwright install chromium"); process.exit(2); }

const { shop, url, stop } = await start(), browser = await pw.chromium.launch();
const lines = [], bad = [];
const say = (ok, words) => { lines.push((ok ? "ok    " : "WRONG ") + words); ok || bad.push(words); };
const open = async (more = {}) => { // every test gets a clean browser
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, ...more }), page = await ctx.newPage();
  page.setDefaultTimeout(4000); page.on("pageerror", e => say(false, "error in the page: " + e.message));
  await page.goto(url); return page;
};
const press = (page, name) => page.getByRole("button", { name, exact: true }).click();
const step1 = async p => { await p.getByLabel(GOOD.kind).check(); await p.getByLabel("What is wrong with it?").fill(GOOD.problem); await press(p, "Next"); };
const step2 = async p => { await p.getByLabel("When do you bring it?").selectOption(GOOD.day); await press(p, "Next"); };
const step3 = async p => { await p.getByLabel("Name").fill(GOOD.name); await p.getByLabel("Email").fill(" " + GOOD.email + " "); await press(p, "Next"); };
const focused = p => p.evaluate(() => document.activeElement.name || document.activeElement.textContent.trim().slice(0, 40));
const test = async (name, run, more) => { let p; try { p = await open(more); await run(p); } catch (e) { say(false, `${name}: ${e.message.split("\n")[0]}`); } finally { await p?.context().close(); } };

await test("labels", async p => {
  const facts = await p.evaluate(() => [...document.querySelectorAll("input:not([type=hidden]), select, textarea, button")].map(e => {
    const was = [...document.querySelectorAll("[data-step]")].map(s => [s, s.hidden]); was.forEach(([s]) => { s.hidden = false; });
    const touch = (e.type === "radio" ? e.closest("label") : e).getBoundingClientRect().height, size = parseFloat(getComputedStyle(e).fontSize); was.forEach(([s, h]) => { s.hidden = h; });
    return { name: e.name || e.id, label: e.tagName === "BUTTON" || !!e.labels?.length, touch, size, type: e.type, fill: e.autocomplete, shown: !e.hidden }; }));
  say(facts.every(f => f.label), "every field has a label of its own");
  say(facts.filter(f => f.shown).every(f => f.touch >= 44), "everything to touch is 44 pixels high or more");
  say(facts.every(f => f.type === "radio" || f.size >= 16), "letters in fields are 16 pixels or more, so an iPhone does not zoom in");
  const f = Object.fromEntries(facts.map(x => [x.name, x]));
  say(f.email.type === "email" && f.phone.type === "tel", "email and phone ask for their own keyboards");
  say(f.name.fill === "name" && f.email.fill === "email" && f.phone.fill === "tel", "name, email and phone can be filled in by the browser");
});
await test("mistakes", async p => {
  await p.screenshot({ path: join(out, "1-start-390.png") });
  await press(p, "Next");
  say(await p.getByText("Choose the kind of bike.").isVisible() && await focused(p) === "kind", "Next on an empty step: message at the field, focus on the first one");
  const read = await p.getByLabel("What is wrong with it?").evaluate(e => e.getAttribute("aria-describedby").split(" ").map(i => document.getElementById(i).textContent).join(" "));
  say(read.includes("Write in a few words") && read.includes("For example"), "a screen reader gets hint and message with the field");
  await p.screenshot({ path: join(out, "2-mistake-390.png") });
  await p.getByLabel("What is wrong with it?").fill(GOOD.problem);
  say(await p.locator("#problem-error").textContent() === "", "the message goes as soon as it is mended");
  await step1(p); await step2(p);
  await p.getByLabel("Email").fill("noor@example"); await p.getByLabel("Name").focus();
  say(await p.getByText("not a whole email").isVisible(), "a wrong email is told when leaving the field");
  say(await p.locator("#name-error").textContent() === "", "an empty field nobody has finished gets no message yet");
});
await test("reload and back", async p => {
  await step1(p); await step2(p); await p.getByLabel("Name").fill(GOOD.name);
  await p.reload();
  say(await p.getByLabel("Name").inputValue() === GOOD.name, "after a reload you are at the same step with your words");
  await p.goBack(); say(await p.getByLabel("When do you bring it?").inputValue() === GOOD.day, "the browser's back button goes one step back, nothing lost");
  await p.goto(url + "/#check"); say(!(await p.getByText("Check and send").isVisible()), "an address in the middle does not jump over an unfinished step");
});
await test("lost connection", async p => {
  await step1(p); await step2(p); await step3(p); await p.getByText("Step 4 of 4").waitFor();
  say(await p.getByText(GOOD.email, { exact: true }).isVisible(), "before sending you see all answers, spaces around the email are gone");
  await p.screenshot({ path: join(out, "3-check-390.png"), fullPage: true });
  shop.breakNext = 1; await press(p, "Send booking"); await p.getByText("We could not send it").waitFor();
  say(shop.bookings.size === 0 && await p.getByText(GOOD.email, { exact: true }).isVisible(), "server breaks: a plain message, the answers are still there");
  shop.loseNext = 1; await press(p, "Send booking"); await p.getByText("We could not send it").waitFor();
  say(shop.bookings.size === 1, "saved, but the answer got lost on the way");
  await press(p, "Send booking"); await p.getByRole("heading", { name: "Your repair is booked" }).waitFor();
  say(shop.bookings.size === 1, "sending again gives no second booking");
  say(await p.evaluate(() => sessionStorage.length) === 0, "after success nothing stays behind on this computer");
  await p.screenshot({ path: join(out, "4-booked-390.png") });
});
await test("double press", async p => {
  shop.bookings.clear(); shop.asked = 0; shop.wait = 300;
  await step1(p); await step2(p); await step3(p); await p.locator("#go").dblclick(); await p.getByRole("heading", { name: "Your repair is booked" }).waitFor(); shop.wait = 0;
  say(shop.asked === 1 && shop.bookings.size === 1, "a double press sends once");
});
await test("changed after a lost answer", async p => {
  await step1(p); await step2(p); await step3(p); shop.loseNext = 1; await press(p, "Send booking"); await p.getByText("We could not send it").waitFor();
  await p.getByLabel("Change: Day").click(); await p.getByLabel("When do you bring it?").selectOption("Fri 16 January"); await press(p, "Next"); await press(p, "Next"); await press(p, "Send booking");
  await p.getByText("This was already booked").waitFor(); say(await p.getByText("for " + GOOD.day).isVisible(), "changed after a lost answer: it says what was really saved");
});
await test("full day", async p => {
  await step1(p); await step2(p); await step3(p); shop.full.add(GOOD.day); await press(p, "Send booking");
  await p.getByText("This day has just filled up").waitFor(); shop.full.clear();
  say(await focused(p) === "day" && await p.getByText("Step 2 of 4").isVisible(), "what only the server knows goes to its step and its field");
});
await test("keyboard only", async p => {
  const k = p.keyboard, type = async (tabs, words) => { for (let i = 0; i < tabs; i++) await k.press("Tab"); await k.type(words); };
  await k.press("Tab"); await k.press("Space"); await k.press("ArrowDown"); await type(1, GOOD.problem); await k.press("Tab"); await k.press("Enter");
  await p.getByText("Step 2 of 4").waitFor(); await type(1, "Tue"); await k.press("Tab"); await k.press("Enter");
  await p.getByText("Step 3 of 4").waitFor(); await type(1, GOOD.name); await type(1, GOOD.email); await k.press("Enter"); // Enter inside a field works too
  await p.getByText("Step 4 of 4").waitFor(); say(await focused(p) === "Check and send", "each new step starts at its heading");
  for (let i = 0; i < 7; i++) await k.press("Tab"); await k.press("Enter"); await p.getByRole("heading", { name: "Your repair is booked" }).waitFor();
  say([...shop.bookings.values()].at(-1).kind === "E-bike" && await focused(p) === "Your repair is booked", "the whole form goes without a mouse");
}, { viewport: { width: 1280, height: 800 } });
await test("no script", async p => {
  await p.getByLabel(GOOD.kind).check(); await p.getByLabel("When do you bring it?").selectOption(GOOD.day); await p.getByLabel("Name").fill(GOOD.name);
  await p.locator("form").evaluate(f => { f.noValidate = true; }); await p.locator("#go").click(); await p.getByText("Please mend this").waitFor();
  say(await p.getByLabel("Name").inputValue() === GOOD.name && await p.getByLabel(GOOD.kind).isChecked(), "without JavaScript: messages from the server, typed words kept");
  await p.screenshot({ path: join(out, "5-no-script-390.png"), fullPage: true });
  await p.getByLabel("What is wrong with it?").fill(GOOD.problem); await p.getByLabel("Email").fill(GOOD.email); await p.locator("#go").click();
  await p.getByRole("heading", { name: "Your repair is booked" }).waitFor(); say(true, "without JavaScript: the booking arrives");
}, { javaScriptEnabled: false });
for (const [width, height] of [[390, 844], [1280, 800]]) await test("width " + width, async p => {
  await step1(p); await step2(p); await p.getByLabel("Email").fill("noor@"); const next = p.getByRole("button", { name: "Next" }); await (width < 500 ? next.tap() : next.click());
  say(await p.locator("#name-error").textContent() !== "" && await focused(p) === "name", `${width} pixels: Next works at once, straight from a wrong field`);
  say(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${width} pixels: nothing slides sideways`);
  await p.screenshot({ path: join(out, `6-step3-${width}.png`), fullPage: true });
}, { viewport: { width, height }, hasTouch: width < 500 });

await browser.close(); stop();
lines.push("", bad.length ? `TO MEND: ${bad.length}` : `OK: ${lines.length} checks. Now look at the pictures in ${out}`);
writeFileSync(join(out, "report.txt"), lines.join("\n") + "\n"); console.log(lines.join("\n"));
process.exit(bad.length ? 1 : 0);
