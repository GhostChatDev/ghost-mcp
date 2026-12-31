import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { test } from "node:test";
import { startShed, until } from "./helpers.mjs";

let chromium;
try { ({ chromium } = createRequire(import.meta.url)("playwright")); } catch { /* not installed: the test says so below */ }

// 5. One way through the real page on a phone: the main thing only. More of these are slow and break often.
test("Ben borrows the ladder on his phone", { skip: chromium ? false : "playwright is not installed" }, async (t) => {
  const shed = await startShed();
  t.after(shed.stop);
  const [ada, ben] = [await shed.person("Ada"), await shed.person("Ben")];
  await shed.tool(ada, "Ladder, 3 m");
  await shed.tool(ada, "Wheelbarrow with a <new> tyre");
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  await context.addCookies([{ name: "session", value: ben.token, url: shed.url }]);
  const page = await context.newPage(), wrong = [];
  page.on("pageerror", (e) => wrong.push(String(e)));
  await page.goto(shed.url);
  await page.getByRole("listitem").filter({ hasText: "Ladder" }).getByRole("button", { name: "Borrow" }).click();
  await page.getByRole("button", { name: "Yours until 2027-03-08" }).waitFor({ timeout: 3000 });   // waits for the words, not for a time
  await until("one loan in the database", async () => (await shed.pool.query("select id from loans")).rows.length === 1);
  await page.reload();
  assert.equal(await page.getByRole("button", { name: "Lent out" }).isDisabled(), true);
  if (process.env.PICTURE) await page.screenshot({ path: process.env.PICTURE });
  assert.deepEqual(wrong, []);
});
