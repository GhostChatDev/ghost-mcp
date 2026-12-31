// Payment messages (webhooks) done right: signature, once only, any order, who has access. No packages, no network, made-up secret.
//   node webhook.mjs demo OUT_FOLDER   sends real requests to a small server on this machine, writes billing.html; 1 if a check fails
// In an app take the signature check from the stripe package (stripe.webhooks.constructEvent) and the rest from here.
import { createHmac, timingSafeEqual } from "node:crypto";
import { createServer } from "node:http";
import { connect } from "node:net";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const DAY = 86_400;   // Stripe counts in seconds

// 1. The signature. body: the text exactly as it came in, before any JSON.parse. secrets: one, or two while you change it.
export const signature = (body, secret, t) => createHmac("sha256", secret).update(`${t}.${body}`).digest("hex");
export function readEvent(body, header, secrets, now = Date.now() / 1000, tolerance = 300) {
  const parts = String(header ?? "").split(",").map((p) => p.trim().split("=")), t = Number(parts.find(([k]) => k === "t")?.[1]);
  const given = parts.filter(([k]) => k === "v1").map(([, v]) => Buffer.from(v ?? "", "hex")), list = [secrets].flat().filter(Boolean);
  if (!t || !given.length || !list.length) throw new Error("no signature");
  const right = list.some((s) => { const want = Buffer.from(signature(body, s, t), "hex"); return given.some((g) => g.length === want.length && timingSafeEqual(g, want)); });
  if (!right) throw new Error("wrong signature");
  if (Math.abs(now - t) > tolerance) throw new Error("too old");       // somebody may send an old true message again
  return JSON.parse(body);
}

// 2. What each state of a subscription means in YOUR app. The only place that decides it.
export const STATES = {
  trialing:           { access: true,  say: "Your trial runs until {end}." },
  active:             { access: true,  say: "Your plan is active. Next payment on {end}." },
  past_due:           { access: "7 days", say: "The last payment did not work. Please check your card by {grace}.", button: "Update card" },
  unpaid:             { access: false, say: "Your plan is stopped because a payment is open. Your data is safe.", button: "Pay now" },
  paused:             { access: false, say: "Your plan is paused. Add a card to go on. Your data is safe.", button: "Add a card" },
  canceled:           { access: false, say: "Your plan has ended. You can still look at and export your data.", button: "Choose a plan" },
  incomplete:         { access: false, say: "The first payment is not finished. Please confirm it or take another card.", button: "Finish the payment" },
  incomplete_expired: { access: false, say: "The first payment was not confirmed in time. Nothing was charged.", button: "Try again" },
};
const GRACE = 7 * DAY;
export function access(row, now = Date.now() / 1000) {
  const s = row && STATES[row.status]; if (!s) return false;            // none, or a new state we don't know: no access, and tell yourself
  return s.access === "7 days" ? now < row.pastDueSince + GRACE : s.access;
}
// From Stripe's object to our row. A planned end is in cancel_at, or in cancel_at_period_end on older ones: read both.
export function toRow(sub, before, now) {
  const item = sub.items.data[0], end = item.current_period_end;        // since 2025 the period is on the item, not on the subscription
  return { id: sub.id, team: sub.metadata.team_id, customer: sub.customer, status: sub.status, price: item.price.id, periodEnd: end,
    endsAt: sub.cancel_at ?? (sub.cancel_at_period_end ? end : null), pastDueSince: sub.status === "past_due" ? (before?.pastDueSince ?? now) : null };
}

// 3. The work. db.once(id, key, work) is ONE transaction: remember the event, take the lock, do the work, or nothing of it. See payments.sql.
export function handler({ db, getSubscription, deliver, live, now = () => Date.now() / 1000 }) {
  return async function handle(event) {
    if (event.livemode !== live) return "other mode";                   // a test message must never open the live shop
    const o = event.data.object;
    if (event.type.startsWith("customer.subscription.")) return db.once(event.id, o.id, async (tx) => {
      const sub = await getSubscription(o.id); if (!sub.metadata?.team_id) return console.error("subscription without team_id, made by hand?", sub.id);                          // the message is only the bell: ask for the state of NOW, so the order does not matter
      tx.saveSubscription(toRow(sub, tx.subscription(sub.id), now()));
    });
    if (event.type === "checkout.session.completed" || event.type === "checkout.session.async_payment_succeeded") return db.once(event.id, o.id, async (tx) => {
      if (o.mode !== "payment" || o.payment_status === "unpaid") return;  // subscriptions come above; bank payments arrive days later with the second event
      // metadata is written by our server only. client_reference_id is not proof: in a payment link anybody can set it in the address, and pay 1 for an order of 1000
      const order = o.metadata?.order_id; if (!order) return console.error("payment without order_id", o.id);
      if (tx.markPaid(order)) await deliver(order);   // true only the first time. deliver: write a job in the same transaction, a mail cannot be rolled back
    });
    return "not needed";
  };
}
export function memoryDb() {
  const events = new Set(), subs = new Map(), paid = new Set(); let line = Promise.resolve();
  const tx = { subscription: (id) => subs.get(id), saveSubscription: (r) => subs.set(r.id, r), markPaid: (id) => !paid.has(id) && Boolean(paid.add(id)) };
  return { subs, paid, once: (id, key, work) => (line = line.catch(() => {}).then(async () => { if (events.has(id)) return "again"; const before = [new Map(subs), new Set(paid)];
    try { await work(tx); events.add(id); return "done"; } catch (e) { subs.clear(); before[0].forEach((v, k) => subs.set(k, v)); paid.clear(); before[1].forEach((v) => paid.add(v)); throw e; } })) };
}
export const server = ({ handle, secrets }) => createServer(async (req, res) => {
  const end = (code, say) => { res.writeHead(code, { "content-type": "text/plain" }); res.end(say); };
  if (req.method !== "POST" || req.url !== "/stripe/webhook") return end(404, "");
  const parts = []; let size = 0;
  try { for await (const p of req) { if ((size += p.length) > 1e6) return end(413, ""); parts.push(p); } } catch { return; }   // hung up in the middle: without this line it would end the server
  let event; try { event = readEvent(Buffer.concat(parts).toString("utf8"), req.headers["stripe-signature"], secrets); } catch { return end(400, "not accepted"); }
  try { end(200, await handle(event)); } catch (e) { console.error("webhook failed", event.type, event.id); end(500, "try again"); }   // not 2xx: it is sent again later
});

// The prices live here, at the server. The page sends the word "pro", never an amount and never a price id.
export function priceFor(plan, env = process.env) { const name = { basic: "STRIPE_PRICE_BASIC", pro: "STRIPE_PRICE_PRO" }[Object.hasOwn({ basic: 1, pro: 1 }, plan) ? plan : ""]; if (!name || !env[name]) throw new Error("no such plan"); return env[name]; }

function page(out, now) {
  const day = (t) => new Date(t * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" });
  const cards = Object.entries(STATES).map(([k, s]) => `<li><h2>${k}</h2><p>${s.say.replace("{end}", day(now + 12 * DAY)).replace("{grace}", day(now + GRACE))}</p>${s.button ? `<button>${s.button}</button>` : ""}<small class="${s.access ? "yes" : "no"}">${s.access === true ? "Has access" : s.access ? `Has access for ${s.access}` : "No access"}</small></li>`).join("");
  mkdirSync(out, { recursive: true });
  writeFileSync(join(out, "billing.html"), `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Billing messages</title><style>body{margin:0;padding:24px 16px;background:#eef1f4;color:#1b2530;font:16px/1.5 system-ui,sans-serif}main{max-width:64rem;margin:auto}h1{font-size:1.6rem;margin:0 0 16px}ul{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr))}li{background:#fff;border-radius:12px;padding:16px 18px;display:flex;flex-direction:column;align-items:flex-start;gap:10px}h2{font:600 .9rem ui-monospace,monospace;color:#526070;margin:0}p{margin:0}button{min-height:44px;padding:0 18px;border:0;border-radius:8px;background:#1d4f86;color:#fff;font:600 1rem system-ui}small{margin-top:auto;font-weight:600;font-size:.9rem}.yes{color:#17613c}.no{color:#9a3412}</style><main><h1>What people read in each state</h1><ul>${cards}</ul></main></html>`);
}
async function demo(out) {
  const wrong = [], secret = "whsec_" + "made_up_for_this_demo", old = "whsec_" + "the_older_one", now = Math.floor(Date.now() / 1000); let n = 0, count = 0, down = false;
  const check = (name, ok) => { n++; console.log(`${ok ? "ok " : "BAD"} ${name}`); if (!ok) wrong.push(name); };
  const atStripe = { id: "sub_1", customer: "cus_1", status: "trialing", metadata: { team_id: "t1" }, cancel_at: null, cancel_at_period_end: false, items: { data: [{ price: { id: "price_pro" }, current_period_end: now + 14 * DAY }] } };
  const delivered = [], db = memoryDb(), handle = handler({ db, live: false, deliver: async (id) => { delivered.push(id); }, getSubscription: async () => { if (down) throw new Error("no answer"); return structuredClone(atStripe); } });
  const srv = server({ handle, secrets: [secret, old] }); await new Promise((ok) => srv.listen(0, "127.0.0.1", ok));
  const send = async (event, { key = secret, t = now, change = (b) => b, header } = {}) => { const body = JSON.stringify(event); const r = await fetch(`http://127.0.0.1:${srv.address().port}/stripe/webhook`, { method: "POST", headers: { "stripe-signature": header ?? `t=${t},v1=${signature(body, key, t)}` }, body: change(body) }); return `${r.status} ${await r.text()}`; };
  const ev = (type, object, more) => ({ id: `evt_${++count}`, type, livemode: false, data: { object }, ...more }), row = () => db.subs.get("sub_1");
  const log = console.error; console.error = () => {};
  try {
    const first = ev("customer.subscription.created", { id: "sub_1", status: "incomplete" });
    check("true message: taken", (await send(first)) === "200 done" && row().status === "trialing" && access(row()));
    check("the same once more: 200, nothing done", (await send(first)) === "200 again");
    for (const [name, how] of [["changed on the way", { change: (b) => b.replace("sub_1", "sub_2") }], ["other secret", { key: "whsec_x" }], ["10 minutes old", { t: now - 600 }], ["no signature", { header: "" }], ["broken signature", { header: `t=${now},v1=zz` }]]) check(`${name}: 400`, (await send(ev("customer.subscription.updated", { id: "sub_1" }), how)).startsWith("400"));
    check("while the secret changes, the older one still works", (await send(ev("x.y", {}), { key: old })) === "200 not needed");
    check("live message at the test server: nothing done", (await send(ev("customer.subscription.updated", { id: "sub_1" }, { livemode: true }))) === "200 other mode");
    atStripe.status = "active"; await send(ev("customer.subscription.updated", { id: "sub_1", status: "active" })); await send(ev("customer.subscription.updated", { id: "sub_1", status: "trialing" }));
    check("an older message that comes late does not turn it back", row().status === "active");
    down = true; const e = ev("customer.subscription.updated", { id: "sub_1" }); atStripe.status = "past_due"; const a = await send(e); down = false; const b = await send(e);
    check("an error gives 500, and the second delivery does the work", a.startsWith("500") && b === "200 done" && row().status === "past_due");
    const since = row().pastDueSince; await send(ev("customer.subscription.updated", { id: "sub_1" })); check("past due: 7 days of access from the first time", row().pastDueSince === since && access(row(), since + 6 * DAY) && !access(row(), since + 8 * DAY));
    atStripe.status = "active"; atStripe.cancel_at = now + 20 * DAY; await send(ev("customer.subscription.updated", { id: "sub_1" })); check("cancelled for later: end is known, access stays", row().endsAt === now + 20 * DAY && access(row()));
    atStripe.status = "canceled"; await send(ev("customer.subscription.deleted", { id: "sub_1" })); check("ended: no access", !access(row()));
    const order = { id: "cs_1", mode: "payment", metadata: { order_id: "order_7" }, payment_status: "unpaid" }; await send(ev("checkout.session.completed", order)); check("bank payment not there yet: nothing goes out", delivered.length === 0);
    order.payment_status = "paid"; await Promise.all([send(ev("checkout.session.async_payment_succeeded", order)), send(ev("checkout.session.completed", order)), send(ev("checkout.session.completed", order))]); check("paid, three messages at once: goes out once", delivered.join() === "order_7");
    await send(ev("checkout.session.completed", { id: "cs_2", mode: "payment", client_reference_id: "order_8", metadata: {}, payment_status: "paid" })); check("an order number from the address of a payment link opens nothing", delivered.length === 1 && !db.paid.has("order_8"));
    const cut = connect(srv.address().port, "127.0.0.1"); cut.write("POST /stripe/webhook HTTP/1.1\r\nHost: x\r\nContent-Length: 500\r\n\r\nhalf"); await new Promise((ok) => setTimeout(ok, 50)); cut.destroy(); await new Promise((ok) => setTimeout(ok, 50));
    check("a caller who hangs up in the middle does not end the server", (await send(ev("x.y", {}))) === "200 not needed");
  } finally { srv.close(); srv.closeAllConnections(); console.error = log; }
  const want = { trialing: true, active: true, past_due: true, unpaid: false, paused: false, canceled: false, incomplete: false, incomplete_expired: false };
  check("every state decides as planned, an unknown one is no", Object.entries(want).every(([s, w]) => access({ status: s, pastDueSince: now }, now) === w) && Object.keys(STATES).length === 8 && !access({ status: "brand_new" }) && !access(undefined));
  const env = { STRIPE_PRICE_PRO: "price_pro" }, no = (p) => { try { priceFor(p, env); return false; } catch { return true; } }; check("price only by the name of a plan", priceFor("pro", env) === "price_pro" && ["free", "price_1", "constructor", undefined].every(no));
  page(out, now); console.log(wrong.length ? `${wrong.length} of ${n} wrong` : `all ${n} right, page in ${out}`); return wrong.length ? 1 : 0;
}
if (process.argv[1]?.endsWith("webhook.mjs")) { const [w, out] = process.argv.slice(2); if (w !== "demo" || !out) { console.error("node webhook.mjs demo OUT_FOLDER"); process.exitCode = 1; } else process.exitCode = await demo(out); }
