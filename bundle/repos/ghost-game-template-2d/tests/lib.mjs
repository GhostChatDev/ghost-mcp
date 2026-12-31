// Shared by the checks: a static server for the repository, a browser, a page opener that serves the pinned engine
// from node_modules when that exact version is installed (offline machines), and a bot runner.
import { chromium } from "playwright";
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";

export const ROOT = path.resolve(".");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".wasm": "application/wasm" };

export async function start(folder) {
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
  const url = `http://127.0.0.1:${server.address().port}/${folder}/index.html`;
  const html = await readFile(path.join(ROOT, folder, "index.html"), "utf8");
  const pin = html.match(/cdn\.jsdelivr\.net\/npm\/(@?[\w.-]+)@([\d.]+)\//);
  let local = null;
  if (pin) {
    try {
      const pkg = JSON.parse(await readFile(path.join(ROOT, "node_modules", pin[1], "package.json"), "utf8"));
      if (pkg.version === pin[2]) local = path.join(ROOT, "node_modules", pin[1]);
    } catch { /* use the CDN */ }
  }
  const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  async function open(view = { size: { width: 1280, height: 800 }, touch: false }, query = "") {
    const context = await browser.newContext({ viewport: view.size, hasTouch: view.touch, isMobile: view.touch });
    if (local) await context.route(new RegExp(`^https://cdn\\.jsdelivr\\.net/npm/${pin[1]}@[^/]+/`), (r) => r.fulfill({
      path: path.join(local, new URL(r.request().url()).pathname.replace(/^\/npm\/[^/]+@[^/]+\//, "")), contentType: "text/javascript" }));
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
    await page.goto(url + query, { waitUntil: "load" });
    const ready = await page.waitForFunction(() => window.game?.ready === true, null, { timeout: 20000 }).then(() => true, () => false);
    return { context, page, errors, ready };
  }
  return { open, close: async () => { await browser.close(); server.close(); } };
}

// window.game as plain data (getters read once).
export const g = (page) => page.evaluate(() => JSON.parse(JSON.stringify(Object.fromEntries(
  Object.keys(Object.getOwnPropertyDescriptors(window.game)).map((k) => [k, window.game[k]])))));
export const press = async (page, name, touch) => {
  const b = page.getByRole("button", { name, exact: true }).filter({ visible: true }).first();
  if (touch) await b.tap({ timeout: 5000 }); else await b.click({ timeout: 5000 });
};
export const screenIs = (page, s, ms = 5000) => page.waitForFunction((x) => window.game.screen === x, s, { timeout: ms }).then(() => true, () => false);

// Run tests/bots/<name>.js in the page. The game calls globalThis.ghostBot() before every fixed step, so the bot
// reads window.game and presses real keys (KeyboardEvents from the focused element, as a keyboard does) at the same moments on a
// fast or a slow machine. Returns when the run is over (or the time is up, or until(window.game) is true: the source
// of a function, checked before every step, that stops the bot there), with the bot's error if it threw.
export async function runBot(page, name, seconds, until = null) {
  const src = (await readFile(path.join(ROOT, "tests", "bots", `${name}.js`), "utf8")).replace(/export default\s+/, "");
  await page.evaluate(([code, stop]) => {
    const bot = (0, eval)(`(${code})`), done = stop ? (0, eval)(`(${stop})`) : null;
    const down = new Set();
    const mem = {};
    window.__bot = { mem, error: null, stopped: false };
    const key = (code, on = true) => {
      if (on === down.has(code)) return;
      if (on) down.add(code); else down.delete(code);
      // From the focused element, bubbling up through document to window, as a real key press does.
      (document.activeElement || document.body).dispatchEvent(new KeyboardEvent(on ? "keydown" : "keyup", { code, key: code, bubbles: true, cancelable: true }));
    };
    key.tap = (code) => { key(code, true); key(code, false); };
    globalThis.ghostBot = () => {
      if (window.__bot.error || window.__bot.stopped) return;
      if (done && done(window.game)) { window.__bot.stopped = true; for (const k of [...down]) key(k, false); return; }
      try { bot(window.game, key, mem); } catch (e) { window.__bot.error = String(e); }
    };
  }, [src, until && String(until)]);
  await page.waitForFunction(() => window.game.screen === "over" || window.__bot.error || window.__bot.stopped, null, { timeout: seconds * 1000 }).catch(() => {});
  return page.evaluate(() => { globalThis.ghostBot = null; return window.__bot.error; });
}
