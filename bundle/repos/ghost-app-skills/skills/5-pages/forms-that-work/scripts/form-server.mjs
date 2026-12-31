#!/usr/bin/env node
// The server side of a form: the same rules again, no double bookings, and it works without JavaScript in the browser.
//   node scripts/form-server.mjs demo OUT_FOLDER   sends good, bad, double and foreign requests and checks the answers
//   node scripts/form-server.mjs serve 3000        opens the example at http://localhost:3000 (Ctrl+C stops it)
// Bookings live in memory here. In your app they go into a table with a unique column for the key (see SKILL.md).
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
import { mkdirSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { faults, tidy } from "../references/rules.mjs";

const refs = join(dirname(fileURLToPath(import.meta.url)), "../references");
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

function render(v = {}, errors = {}, key = randomUUID()) { // the page with values and messages already in it
  let page = readFileSync(join(refs, "form.html"), "utf8").replace('name="key" value=""', `name="key" value="${esc(key)}"`);
  const once = (a, b) => { page = page.replace(a, () => b); }; // a function, so that $& in typed words stays as it is
  for (const k of ["name", "email", "phone"]) if (v[k]) once(`<input id="${k}"`, `<input id="${k}" value="${esc(v[k])}"`);
  if (v.problem) once("></textarea>", `>${esc(v.problem)}</textarea>`);
  if (v.kind) once(`value="${v.kind}"`, `value="${esc(v.kind)}" checked`);
  if (v.day) once(`<option>${v.day}`, `<option selected>${esc(v.day)}`);
  for (const [k, words] of Object.entries(errors)) {
    once(` id="${k}"`, ` id="${k}" aria-invalid="true"`);
    once(`id="${k}-error"></p>`, `id="${k}-error">${esc(words)}</p>`);
  }
  if (Object.keys(errors).length) { // without a script nobody moves the focus, so the list stands at the top
    once('id="note" tabindex="-1"></div>', `id="note" tabindex="-1"><strong>Please mend this, then send again:</strong>${Object.entries(errors).map(([k, w]) => `<a href="#${k}">${esc(w)}</a>`).join("")}</div>`);
    once("<title>", "<title>Please check: ");
  }
  return page;
}
const plain = (title, words) => `<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${esc(title)}</title><body style="font:1.1rem/1.5 system-ui;max-width:34rem;margin:3rem auto;padding:0 1.25rem"><h1>${esc(title)}</h1><p>${esc(words)}</p>`;

export function start(port = 0) {
  const shop = { bookings: new Map(), full: new Set(), asked: 0, wait: 0, breakNext: 0, loseNext: 0 }; // the last three are for tests
  const book = (key, v) => { // the same key gives the same booking, never a second one
    if (!shop.bookings.has(key)) shop.bookings.set(key, { number: 1000 + shop.bookings.size + 1, ...v });
    return shop.bookings.get(key);
  };
  const ours = (from, host) => { try { return new URL(from).host === host; } catch { return false; } }; // "null" is what a hidden frame on a foreign page sends: no
  const server = createServer((req, res) => answer(req, res).catch(() => { if (!res.headersSent) res.writeHead(400); res.end(); })); // one odd request must not stop the server
  const answer = async (req, res) => {
    const send = (code, type, body, more = {}) => res.writeHead(code, { "content-type": type + "; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", ...more }).end(body);
    const html = "text/html", path = new URL(req.url, "http://x").pathname;
    if (req.method === "GET" && path === "/") return send(200, html, render());
    if (req.method === "GET" && path === "/rules.mjs") return send(200, "text/javascript", readFileSync(join(refs, "rules.mjs")));
    if (req.method === "GET" && path === "/thanks") return send(200, html, plain("Your repair is booked", "The number and the price come by email."));
    if (req.method !== "POST" || path !== "/book") return send(404, html, plain("Not here", "This page does not exist."));

    shop.asked++;
    const json = (req.headers.accept || "").includes("application/json"), from = req.headers.origin;
    const no = (code, words) => json ? send(code, "application/json", JSON.stringify({ message: words })) : send(code, html, plain("Not sent", words));
    if (from ? !ours(from, req.headers.host) : req.headers["sec-fetch-site"] === "cross-site") return no(403, "This form was sent from another website."); // a foreign page must not send for our visitor
    let body = ""; req.setEncoding("utf8");
    for await (const bit of req) { body += bit; if (body.length > 20000) return no(413, "That is too long."); }
    if (shop.wait) await new Promise(r => setTimeout(r, shop.wait));
    if (shop.breakNext-- > 0) return no(500, "Something broke on our side."); shop.breakNext = 0;

    const raw = Object.fromEntries(new URLSearchParams(body)), v = tidy(raw), errors = faults(v), key = raw.key || "";
    if (!/^[\w-]{20,60}$/.test(key)) return no(400, "Please open the form again.");
    if (!errors.day && shop.full.has(v.day) && !shop.bookings.has(key)) errors.day = "This day has just filled up. Choose another one.";
    if (Object.keys(errors).length) return json ? send(422, "application/json", JSON.stringify({ errors })) : send(422, html, render(v, errors, key));
    const booking = book(key, v), changed = Object.keys(v).some(k => booking[k] !== v[k]);
    if (changed) return no(409, `This was already booked as number ${booking.number}, for ${booking.day}. What you changed after that is not saved. Please call us to change it.`); // never "all fine" for words we did not save
    if (shop.loseNext-- > 0) { // saved, but only half of the answer arrives. (With no answer at all Chromium sends again by itself: one more reason for the key.)
      res.writeHead(201, { "content-type": "application/json", "content-length": 99 }).write("{"); return setTimeout(() => res.destroy(), 50);
    }
    shop.loseNext = 0;
    return json ? send(201, "application/json", JSON.stringify({ number: booking.number })) : send(303, html, "", { location: "/thanks" }); // 303, so a reload does not send again
  };
  return new Promise((ok, no) => server.once("error", no).listen(port, "127.0.0.1", () => ok({ shop, url: `http://127.0.0.1:${server.address().port}`, stop: () => { server.closeAllConnections(); server.close(); } })));
}
export const GOOD = { kind: "E-bike", problem: "The chain slips when I ride uphill.", day: "Tue 13 January", name: "Noor van Dijk", email: "noor@example.com", phone: "020 555 0142" };

async function demo(out) {
  mkdirSync(out, { recursive: true });
  const { shop, url, stop } = await start(), bad = [], lines = [];
  const say = (ok, words) => { lines.push((ok ? "ok    " : "WRONG ") + words); ok || bad.push(words); };
  const post = (v, headers = { accept: "application/json" }) => fetch(url + "/book", { method: "POST", body: new URLSearchParams(v), headers, redirect: "manual" });
  const key = randomUUID();
  let a = await post({ ...GOOD, key }); const first = (await a.json()).number;
  say(a.status === 201 && first === 1001, "a good form is saved: 201");
  a = await post({ ...GOOD, key }); say((await a.json()).number === first && shop.bookings.size === 1, "the same key again: same number, still 1 booking");
  await Promise.all(Array.from({ length: 5 }, () => post({ ...GOOD, key: "five-at-once-" + key }))); say(shop.bookings.size === 2, "5 at the same moment with one key: 1 booking more");
  a = await post({ key: randomUUID() }); let e = (await a.json()).errors;
  say(a.status === 422 && ["kind", "problem", "day", "name", "email"].every(k => e[k]) && !e.phone, "an empty form: 422 and 5 messages, phone is not needed");
  a = await post({ ...GOOD, email: "noor@example", kind: "Spaceship", key: randomUUID() }); e = (await a.json()).errors;
  say(e.email && e.kind && Object.keys(e).length === 2, "a kind that is not in the list is refused, though the page never offers it");
  shop.full.add(GOOD.day); a = await post({ ...GOOD, key: randomUUID() }); say(a.status === 422 && (await a.json()).errors.day.includes("filled up"), "a full day: message at the day");
  a = await post({ ...GOOD, key }); say(a.status === 201, "a repeat of a saved booking on that day is still fine"); shop.full.clear();
  a = await post({ ...GOOD, key: randomUUID() }, { origin: "https://bad.example" }); say(a.status === 403, "sent from a foreign website: 403");
  const codes = []; for (const origin of ["null", "not an address"]) codes.push((await post({ ...GOOD, key: randomUUID() }, { origin })).status); say(codes.join() === "403,403", "from a hidden frame (Origin: null) or with nonsense in it: 403, and the server lives on");
  a = await post({ ...GOOD, day: "Fri 16 January", key }); const told = (await a.json()).message; say(a.status === 409 && told.includes("1001") && told.includes(GOOD.day), "the same key with other words: 409 and what was really saved");
  a = await post({ ...GOOD, problem: "x".repeat(30000), key: randomUUID() }).catch(() => ({ status: 413 })); say(a.status === 413, "far too much text: 413");
  const nasty = `"><script>alert(1)</script> $& ’`;
  a = await post({ ...GOOD, name: nasty, email: "wrong", key }, {}); const page = await a.text();
  say(a.status === 422 && page.includes("Noor") === false && page.includes("&#60;script&#62;alert") && !page.includes("<script>alert(1)"), "without JavaScript: the page comes back with the typed words, made harmless");
  say(page.includes("not a whole email") && page.includes("<option selected>Tue 13 January") && page.includes('value="E-bike" checked') && page.includes(key), "and with the message, the choices and the same key");
  writeFileSync(join(out, "answer-without-script.html"), page);
  a = await post({ ...GOOD, key: randomUUID() }, {}); say(a.status === 303 && a.headers.get("location") === "/thanks", "without JavaScript: 303 to the thank-you page");
  stop(); lines.push("", bad.length ? `TO MEND: ${bad.length}` : `OK: ${lines.length} checks`);
  writeFileSync(join(out, "server-report.txt"), lines.join("\n") + "\n"); console.log(lines.join("\n"));
  process.exitCode = bad.length ? 1 : 0;
}
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [job, arg] = process.argv.slice(2);
  if (job === "demo" && arg) await demo(arg);
  else if (job === "serve") try { console.log("open " + (await start(Number(arg) || 3000)).url); } catch (e) { console.error(`port ${arg || 3000} does not work (${e.code}), try another one`); process.exit(2); }
  else { console.error("node scripts/form-server.mjs demo OUT_FOLDER\nnode scripts/form-server.mjs serve 3000"); process.exit(2); }
}
