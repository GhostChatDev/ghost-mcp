// A small whole app around auth.mjs: sign in, get a link, set a password, see your devices, sign out everywhere.
//   node server.mjs serve [PORT]     http://localhost:4100, the mailed links appear in this terminal (for trying only)
//   node server.mjs demo OUT_FOLDER  starts it, walks through it with real requests, saves the pages, stops; 1 if a check fails
import { createServer } from "node:http";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { createAuth, memoryStore, sessionCookie, readCookie } from "./auth.mjs";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const CSS = `:root{color-scheme:light dark;--bg:light-dark(#f3f1ea,#181c1a);--card:light-dark(#fffefa,#222825);--ink:light-dark(#1d2a24,#ecefe9);--soft:light-dark(#55645c,#a9b5ae);--line:light-dark(#8b978f,#6d7a73);--go:light-dark(#17573f,#8fd6b4);--on:light-dark(#fff,#0f2019);--bad:light-dark(#a02a1c,#ffb3a6)}
*{box-sizing:border-box}body{margin:0;min-height:100dvh;background:var(--bg);color:var(--ink);font:17px/1.5 system-ui,sans-serif;display:grid;place-items:center;padding:24px 16px}
main{width:100%;max-width:26rem;background:var(--card);border-radius:16px;padding:28px 24px}h1{font-size:1.6rem;line-height:1.2;margin:0 0 6px}p{margin:0 0 18px;color:var(--soft)}
label{display:block;font-weight:600;margin:16px 0 6px}input{width:100%;min-height:48px;padding:10px 12px;font:inherit;color:inherit;background:transparent;border:1px solid var(--line);border-radius:8px}
button{width:100%;min-height:48px;margin-top:22px;font:inherit;font-weight:600;border:0;border-radius:8px;background:var(--go);color:var(--on);cursor:pointer}button.plain{background:transparent;color:var(--ink);border:1px solid var(--line);margin-top:12px}
a{color:var(--go);display:inline-block;padding:10px 0}:focus-visible{outline:3px solid var(--go);outline-offset:2px}.bad{color:var(--bad);font-weight:600}ul{list-style:none;margin:0;padding:0}li{padding:12px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}small{color:var(--soft);display:block}`;
const page = (title, body) => `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title><style>${CSS}</style><main><h1>${esc(title)}</h1>${body}</main></html>`;
const bad = (say) => (say ? `<p class="bad" role="alert">${esc(say)}</p>` : "");
const PAGES = {
  signIn: ({ say, email } = {}) => page("Sign in", `${bad(say)}<form method="post" action="/sign-in"><label for="e">Mail address</label><input id="e" name="email" type="email" autocomplete="username" required value="${esc(email)}"><label for="p">Password</label><input id="p" name="password" type="password" autocomplete="current-password" required><button>Sign in</button></form><a href="/start">New here, or password forgotten?</a>`),
  start: ({ say } = {}) => page("Get a link by mail", `${bad(say)}<p>We send you a link. With it you choose a password. This works for a new account and for a forgotten password.</p><form method="post" action="/start"><label for="e">Mail address</label><input id="e" name="email" type="email" autocomplete="email" required><button>Send the link</button></form><a href="/sign-in">Back to sign in</a>`),
  sent: ({ say }) => page("Look at your mail", `<p role="status">${esc(say)}</p><p>Nothing there after two minutes? Look in the spam folder, or try again.</p><a href="/start">Try again</a>`),
  set: ({ say, token }) => page("Choose a password", `<p id="h"${say ? ` class="bad" role="alert"` : ""}>${esc(say || "At least 15 letters. Three or four words that don't belong together are good.")}</p><form method="post" action="/set-password"><input type="hidden" name="token" value="${esc(token)}"><label for="p">New password</label><input id="p" name="password" type="password" autocomplete="new-password" minlength="15" maxlength="200" aria-describedby="h" required><button>Save and sign in</button></form>`),
  gone: ({ say }) => page("This link is over", `<p>${esc(say)}</p><a href="/start">Get a new link</a>`),
  account: ({ me, devices }) => page("Your account", `<p>Signed in as ${esc(me.email)}</p><ul>${devices.map((d) => `<li>${esc(d.agent || "Unknown device")}<small>${d.here ? "This device" : `Last used ${new Date(d.usedAt).toISOString().slice(0, 10)}`}</small></li>`).join("")}</ul><form method="post" action="/sign-out"><button>Sign out</button></form><form method="post" action="/sign-out-everywhere"><button class="plain">Sign out on all devices</button></form>`),
};

export function app({ auth, origin }) {
  const secure = origin.startsWith("https:");
  return createServer(async (req, res) => {
    const url = new URL(origin + (req.url.startsWith("/") ? req.url : "/")), send = (code, html, more = {}) => { res.writeHead(code, { "content-type": "text/html; charset=utf-8", ...more }); res.end(html); };
    const go = (to, cookie) => send(303, "", { location: to, ...(cookie !== undefined && { "set-cookie": sessionCookie(cookie, { secure }) }) });
    for (const [k, v] of Object.entries({ "cache-control": "no-store", "referrer-policy": "no-referrer", "x-content-type-options": "nosniff", "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'", ...(secure && { "strict-transport-security": "max-age=31536000" }) })) res.setHeader(k, v);
    try {
      // Behind a proxy the address is in a header that YOUR host sets, see its handbook. Never trust the first x-forwarded-for from outside.
      const address = req.socket.remoteAddress, agent = req.headers["user-agent"], me = await auth.who(readCookie(req.headers.cookie, secure));
      if (req.method === "GET") {
        if (url.pathname === "/") return me ? send(200, PAGES.account({ me, devices: await auth.devices(me) })) : go("/sign-in");
        if (url.pathname === "/sign-in") return me ? go("/") : send(200, PAGES.signIn());
        if (url.pathname === "/start") return send(200, PAGES.start());
        if (url.pathname === "/set-password") return send(200, PAGES.set({ token: url.searchParams.get("token") }));  // opening does not use it up: mail programs open links too
        return send(404, page("Not here", `<a href="/">To the start</a>`));
      }
      if (req.method !== "POST") return send(405, "");
      if (req.headers.origin !== origin) return send(403, page("Not from this page", ""));  // a form on somebody else's page stops here
      let text = ""; req.setEncoding("utf8"); for await (const part of req) if ((text += part).length > 10_000) return send(413, "", { connection: "close" });
      const f = Object.fromEntries(new URLSearchParams(text));
      if (url.pathname === "/start") { const r = await auth.askLink(f.email, address); return r.ok ? send(200, PAGES.sent(r)) : send(422, PAGES.start(r)); }
      if (url.pathname === "/set-password") { const r = await auth.setPassword(f.token, f.password, agent); return r.ok ? go("/", r.token) : r.gone ? send(410, PAGES.gone(r)) : send(422, PAGES.set({ ...r, token: f.token })); }
      if (url.pathname === "/sign-in") { const r = await auth.signIn(f.email, f.password, address, agent); return r.ok ? go("/", r.token) : send(r.tooMany ? 429 : 401, PAGES.signIn({ ...r, email: f.email })); }
      if (!me) return go("/sign-in");
      if (url.pathname === "/sign-out") { await auth.signOut(me); return go("/sign-in", ""); }
      if (url.pathname === "/sign-out-everywhere") { await auth.signOutEverywhere(me); return go("/sign-in", ""); }
      return send(404, page("Not here", ""));
    } catch (e) { console.error("error at", url.pathname, e.name); if (!res.headersSent) send(500, page("Something broke here", `<p>It is our fault. Please try again.</p>`)); }
  });
}
export async function start(port, sendMail) {
  const server = createServer(); await new Promise((ok) => server.listen(port, "127.0.0.1", ok));
  const origin = `http://localhost:${server.address().port}`, real = app({ origin, auth: createAuth({ store: memoryStore(), sendMail, appUrl: origin }) });
  server.on("request", (q, s) => real.emit("request", q, s)); return { server, origin };
}

const [, me, what, arg] = process.argv;
if (me?.endsWith("server.mjs") && what === "serve") { const { origin } = await start(Number(arg ?? 4100), async (m) => console.log(`Mail to ${m.to}: ${m.link}`)); console.log(`Open ${origin}`); }
else if (me?.endsWith("server.mjs") && what === "demo" && arg) {
  mkdirSync(arg, { recursive: true });
  const mails = [], { server, origin } = await start(0, async (m) => { mails.push(m); }), wrong = []; let n = 0;
  const check = (name, ok) => { n++; console.log(`${ok ? "ok " : "BAD"} ${name}`); if (!ok) wrong.push(name); };
  const save = (name, html) => writeFileSync(join(arg, `${name}.html`), html);
  const call = async (path, form, cookie = "", from = origin) => { const r = await fetch(origin + path, { redirect: "manual", method: form ? "POST" : "GET", headers: { cookie, ...(form && { origin: from }) }, body: form && new URLSearchParams(form) }); return { code: r.status, html: await r.text(), set: r.headers.get("set-cookie") ?? "", to: r.headers.get("location"), head: r.headers }; };
  try {
    const email = "mina@example.com", password = "warm tea on tuesday"; let r = await call("/"); check("a stranger is sent to sign in", r.code === 303 && r.to === "/sign-in");
    r = await call("/sign-in"); save("sign-in", r.html); check("pages are not stored and not framed", r.head.get("cache-control") === "no-store" && r.head.get("content-security-policy").includes("frame-ancestors 'none'"));
    save("start", (await call("/start")).html); r = await call("/start", { email }); save("sent", r.html); check("a link is mailed", mails.length === 1);
    const link = mails[0].link.replace(origin, ""), token = new URL(mails[0].link).searchParams.get("token"); await call(link); r = await call(link); save("set-password", r.html); check("opening the link twice does not use it up", r.code === 200);
    r = await call("/set-password", { token, password: "short" }); save("weak", r.html); check("a weak password is refused in words", r.code === 422 && r.html.includes('role="alert"'));
    r = await call("/set-password", { token, password }); const cookie = r.set.split(";")[0]; check("password saved, signed in, cookie closed to scripts", r.code === 303 && /HttpOnly/.test(r.set) && /SameSite=Lax/.test(r.set));
    r = await call("/set-password", { token, password }); save("link-over", r.html); check("the link works once", r.code === 410);
    r = await call("/sign-in", { email, password }); const second = r.set.split(";")[0]; r = await call("/", null, cookie); save("account", r.html); check("the account shows two devices", (r.html.match(/<li>/g) ?? []).length === 2);
    r = await call("/sign-out-everywhere", {}, cookie, "https://evil.example"); check("a form from another site is refused", r.code === 403 && (await call("/", null, cookie)).code === 200);
    check("a strange address gets an answer and does not end the server", (await call("//")).code === 404);
    r = await call("/sign-in", { email: '"><script>x</script>@a.b', password: "x" }); check("typed text comes back harmless", !r.html.includes("<script>"));
    await call("/sign-out-everywhere", {}, cookie); check("sign out everywhere ends both", (await call("/", null, cookie)).code === 303 && (await call("/", null, second)).code === 303);
    r = await call("/sign-in", { email, password: "wrong wrong wrong" }); save("sign-in-wrong", r.html); check("wrong password: 401 and the address stays in the field", r.code === 401 && r.html.includes(email));
    for (let i = 0; i < 5; i++) r = await call("/sign-in", { email, password: "wrong wrong wrong" }); save("sign-in-too-many", r.html); check("then 429", r.code === 429);
  } finally { server.close(); server.closeAllConnections(); }
  console.log(wrong.length ? `${wrong.length} of ${n} wrong` : `all ${n} right, pages in ${arg}`); process.exitCode = wrong.length ? 1 : 0;
} else if (me?.endsWith("server.mjs")) { console.error("node server.mjs serve [PORT] | demo OUT_FOLDER"); process.exitCode = 1; }
