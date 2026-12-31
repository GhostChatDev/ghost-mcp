// Looks at YOUR live or preview address as a stranger and a search engine would, and lists what is not ready. Only reads, about 30 requests.
//   node launch-check.mjs https://shed.example        one line for each thing; ends with 1 when something must be mended before the launch
//   node launch-check.mjs https://preview.example --preview     a preview: must NOT be found by search engines, no own domain needed
//   node launch-check.mjs demo OUT_FOLDER             two tiny sites on this computer, one ready and one not, and checks that it tells them apart
// Only for sites that are yours.
import { mkdirSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { connect } from "node:tls";

const get = (url, more = {}) => fetch(url, { redirect: "manual", signal: AbortSignal.timeout(10_000), headers: { "user-agent": "launch-check" }, ...more });
const attr = (tag, name) => new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i").exec(tag)?.slice(1).find((v) => v != null)?.replaceAll("&amp;", "&");
const tags = (html, name) => html.match(new RegExp(`<${name}\\b[^>]*>`, "gi")) ?? [];
const meta = (html, name) => { const t = tags(html, "meta").find((x) => [attr(x, "name"), attr(x, "property")].includes(name)); return t && attr(t, "content"); };
const daysLeft = (host, port) => new Promise((yes, no) => {
  const s = connect({ host, port, servername: host, timeout: 10_000 }, () => { yes(Math.floor((Date.parse(s.getPeerCertificate().valid_to) - Date.now()) / 86_400_000)); s.end(); });
  s.on("error", no).on("timeout", () => s.destroy(new Error("no answer")));
});

export async function launchCheck(address, { preview = false } = {}) {
  const site = new URL(address), found = [], here = ["127.0.0.1", "localhost"].includes(site.hostname);
  const say = (level, what, text) => found.push({ level, what, text });
  const want = (right, what, bad, level = "MUST") => say(right ? "ok" : level, what, right ? "" : bad);
  const quiet = async (path, more) => { try { return await get(new URL(path, site), more); } catch (e) { return { status: 0, headers: new Headers(), text: async () => "", why: e.cause?.code ?? e.message }; } };

  const began = performance.now(), start = await quiet("/"), ms = Math.round(performance.now() - began), html = await start.text(), h = start.headers;
  want(start.status === 200, "start page", `answers ${start.status} ${start.why ?? h.get("location") ?? ""}, not 200`);
  if (!start.status) return found;
  want(ms < 1000, "speed", `first answer after ${ms} ms, under 1000 is the least`, "should");
  if (here) say("not tried", "https", "this address is on this computer");
  else if (site.protocol !== "https:") say("MUST", "https", "the address does not begin with https://");
  else {
    const left = await daysLeft(site.hostname, site.port || 443).catch((e) => e.message);
    want(left > 14, "certificate", typeof left === "number" ? `ends in ${left} days` : left);
    const plain = await quiet(`http://${site.hostname}/`);
    want([301, 308].includes(plain.status) && plain.headers.get("location")?.startsWith("https://"), "http goes to https", `http:// answers ${plain.status}, not 301 or 308 to https`);
    if (!preview) {
      const twin = site.hostname.startsWith("www.") ? site.hostname.slice(4) : "www." + site.hostname, other = await quiet(`https://${twin}/`);
      want([301, 308].includes(other.status) && new URL(other.headers.get("location"), `https://${twin}`).hostname === site.hostname, "one address", `${twin} answers ${other.status || other.why}, not a lasting redirect to ${site.hostname}`, "should");
    }
  }
  const lost = await quiet("/no-such-page-" + Date.now());
  want(lost.status === 404, "wrong address", `a page that does not exist answers ${lost.status}, not 404`);
  want((await lost.text()).length > 200, "words for a wrong address", "the 404 page is empty or a bare line", "should");
  for (const path of ["/.env", "/.git/config", "/.env.production", "/backup.sql"]) {
    const r = await quiet(path), text = r.status === 200 ? await r.text() : "";
    if (/^\s*[A-Z_]+=|\[core\]|CREATE TABLE/m.test(text)) say("MUST", "secret file", `${path} can be read by everybody: take it away and change every key in it`);
  }
  if (!found.some((f) => f.what === "secret file")) say("ok", "no secret file", "");
  const health = await quiet("/health");
  want(health.status === 200, "/health", `answers ${health.status}, nothing can watch the app from outside`, "should");

  const robots = await quiet("/robots.txt"), rules = robots.status === 200 ? await robots.text() : "";
  const hidden = /noindex/i.test(meta(html, "robots") ?? "") || /noindex/i.test(h.get("x-robots-tag") ?? "") || /^user-agent:\s*\*\s*(?:\n(?!\s*\n|user-agent)[^\n]*)*?\ndisallow:\s*\/\s*$/im.test(rules);
  if (preview) want(hidden, "hidden from search", "search engines may list this preview: send x-robots-tag: noindex");
  else want(!hidden, "may be found", "the page or robots.txt tells search engines to stay away");
  want(attr(tags(html, "html")[0] ?? "", "lang"), "language", "<html> has no lang", "should");
  want(/<title>\s*[^<]{5,}/i.test(html), "title", "no title, or under 5 letters");
  want(meta(html, "viewport"), "phone width", "no viewport line: the page is tiny on phones");
  want((meta(html, "description") ?? "").length >= 50, "description", "missing or under 50 letters", "should");
  want(tags(html, "link").some((t) => /icon/i.test(attr(t, "rel") ?? "")) || (await quiet("/favicon.ico")).status === 200, "icon", "no icon for the tab", "should");
  const image = meta(html, "og:image"), picture = image && await quiet(image);
  want(picture && picture.status === 200 && /^image\//.test(picture.headers.get("content-type") ?? "") && /^https?:/.test(image), "picture for sharing", image ? `og:image answers ${picture.status}, or is no full address` : "no og:image", "should");
  const words = html.replace(/<(script|style)\b[\s\S]*?<\/\1>/gi, " "), left = [...new Set(words.match(/lorem ipsum|localhost(:\d+)?|example\.com|\bTODO\b|\bundefined\b|\[object Object\]/gi) ?? [])].filter((w) => !(here && /localhost/.test(w)));
  want(!left.length, "left over words", left.join(", "));

  const need = { "x-content-type-options": /nosniff/i, "referrer-policy": /./, ...(site.protocol === "https:" ? { "strict-transport-security": /max-age=\d{5,}/i } : {}) };
  const missing = Object.entries(need).filter(([k, v]) => !v.test(h.get(k) ?? "")).map(([k]) => k);
  if (!/frame-ancestors/i.test(h.get("content-security-policy") ?? "") && !h.get("x-frame-options")) missing.push("frame-ancestors");
  want(!missing.length, "safety headers", "missing: " + missing.join(", "), "should");
  const loose = h.getSetCookie().filter((c) => !/httponly/i.test(c) || !/samesite/i.test(c) || (site.protocol === "https:" && !/secure/i.test(c))).map((c) => c.split("=")[0]);
  want(!loose.length, "cookies", `${loose.join(", ")}: not HttpOnly, SameSite and Secure (fine only when the page itself must read it)`, "should");

  const links = [...new Set(tags(html, "a").map((t) => attr(t, "href")).filter((u) => u && !/^(#|mailto:|tel:|javascript:)/i.test(u) && URL.canParse(u, site)).map((u) => { const l = new URL(u, site); l.hash = ""; return String(l); }))];
  const dead = [];
  for (const l of links.filter((l) => new URL(l).host === site.host).slice(0, 15)) { const r = await quiet(l); await r.text(); if (!r.status || r.status >= 400) dead.push(`${new URL(l).pathname} (${r.status})`); }
  want(!dead.length, "links on the start page", dead.join(", "));
  if (!preview) want(links.some((l) => /priva|datenschutz|protec/i.test(l)), "privacy page", "no link to one on the start page", "should");
  return found;
}

function show(found) {
  for (const f of found) console.log(`  ${f.level.padEnd(9)} ${f.what}${f.text ? ": " + f.text : ""}`);
  const must = found.filter((f) => f.level === "MUST").length, should = found.filter((f) => f.level === "should").length;
  console.log(must ? `NOT READY: ${must} must be mended first, ${should} should be soon.` : `Ready, ${should} things should be mended soon.`);
  return must;
}

async function demo(out) {
  const png = Buffer.from("89504e470d0a1a0a", "hex"), long = "A page about tools that neighbours lend each other, with enough words in it. ".repeat(4);
  const good = (at) => ({ "/": [200, `<!doctype html><html lang="en"><title>Borrow Shed</title><meta name="viewport" content="width=device-width"><link rel="icon" href="/i.png">
    <meta name="description" content="Borrow a ladder from your neighbour today, free of charge."><meta property="og:image" content="${at}/i.png"><a href="/privacy">Privacy</a><p>${long}`],
    "/privacy": [200, long], "/health": [200, "{}"], "/robots.txt": [200, "User-agent: *\nDisallow: /admin\n"], "/i.png": [200, png, "image/png"], "*": [404, long] });
  const poor = () => ({ "/": [200, `<html><title>App</title><meta name="robots" content="noindex"><p>Lorem ipsum, undefined</p><a href="/gone">More</a>`], "/gone": [404, ""], "/.env": [200, "SECRET=1\n", "text/plain"], "*": [200, "all is well"] });
  const run = async (pages, headers) => {
    let map;
    const s = createServer((q, r) => { const [status, body, type = "text/html"] = map[q.url] ?? map["*"]; r.writeHead(status, { "content-type": type, ...headers }); r.end(body); });
    await new Promise((y) => s.listen(0, "127.0.0.1", y));
    const at = `http://127.0.0.1:${s.address().port}`; map = pages(at);
    const found = await launchCheck(at); s.closeAllConnections(); s.close(); return found;
  };
  console.log("The good site:"); const a = await run(good, { "x-content-type-options": "nosniff", "referrer-policy": "same-origin", "x-frame-options": "DENY", "set-cookie": "session=1; HttpOnly; SameSite=Lax" }), aMust = show(a);
  console.log("\nThe other one:"); const b = await run(poor, { "set-cookie": "session=1" }), bMust = b.filter((f) => f.level === "MUST").map((f) => f.what).join(); show(b);
  mkdirSync(out, { recursive: true }); writeFileSync(`${out}/launch-check.json`, JSON.stringify({ good: a, other: b }, null, 2));
  const right = aMust === 0 && a.every((f) => f.level !== "should") && bMust === "wrong address,secret file,may be found,title,phone width,left over words,links on the start page";
  console.log(right ? "\nOK" : "\nWRONG: " + bMust);
  return right ? 0 : 1;
}

const [address, second] = process.argv.slice(2);
if (address === "demo" && second) process.exitCode = await demo(second);
else if (/^https?:\/\//.test(address ?? "") && URL.canParse(address)) process.exitCode = show(await launchCheck(address, { preview: second === "--preview" })) ? 1 : 0;
else { console.log("say: https://YOUR.SITE [--preview]   or   demo OUT_FOLDER"); process.exitCode = 2; }
