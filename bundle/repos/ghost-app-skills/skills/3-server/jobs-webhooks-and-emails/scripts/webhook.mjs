// Signs and checks webhooks in the open "Standard Webhooks" way (webhook-id, webhook-timestamp, webhook-signature). Node 22, no packages.
//   node scripts/webhook.mjs demo OUT     a receiver and honest, changed, old and double messages; writes OUT/messages.txt
// Payment services and others have their own headers: use the check from their own package, and keep the rest (raw body, once only, answer fast).
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createHmac, randomBytes, randomUUID, timingSafeEqual } from "node:crypto";

function keyOf(secret) {
  const key = Buffer.from(String(secret ?? "").replace(/^whsec_/, ""), "base64");
  if (key.length < 24) throw new Error("the webhook secret is missing or too short"); // with an empty key everybody could sign
  return key;
}
export const newSecret = () => `whsec_${randomBytes(32).toString("base64")}`;
const mac = (secret, id, at, body) => createHmac("sha256", keyOf(secret)).update(`${id}.${at}.`).update(body).digest();

/** Headers for a message you send. Give two secrets while you change from one to the other. */
export function sign(body, secrets, { id = `msg_${randomUUID()}`, at = Math.floor(Date.now() / 1000) } = {}) {
  return { "content-type": "application/json", "webhook-id": id, "webhook-timestamp": String(at), "webhook-signature": [secrets].flat().map((s) => `v1,${mac(s, id, at, body).toString("base64")}`).join(" ") };
}
/** body must be the bytes as they came, before JSON.parse. Gives { ok, id } or { ok: false, why } (why is for our log). */
export function verify(body, headers, secrets, { now = Date.now(), withinSeconds = 300 } = {}) {
  const id = headers["webhook-id"], at = headers["webhook-timestamp"], given = headers["webhook-signature"];
  if (!id || !at || !given || id.length > 200) return { ok: false, why: "headers are missing" };
  if (!/^\d{1,12}$/.test(at) || Math.abs(now / 1000 - Number(at)) > withinSeconds) return { ok: false, why: "too old, or a clock is wrong" };
  const marks = given.split(" ").slice(0, 10).filter((g) => g.startsWith("v1,")).map((g) => Buffer.from(g.slice(3), "base64"));
  for (const secret of [secrets].flat()) { const want = mac(secret, id, at, body); if (marks.some((m) => m.length === want.length && timingSafeEqual(m, want))) return { ok: true, id }; }
  return { ok: false, why: "wrong signature" };
}
/** takeOnce(id, message) saves both in one step and gives false if the id was there: select take_event('shop', $1, $2, $3) in queue.sql. */
export function receiver({ secrets, takeOnce, log = () => {}, most = 1_000_000 }) {
  [secrets].flat().forEach(keyOf); // a missing setting stops the start, not the first message
  return http.createServer(async (req, res) => {
    const say = (code, words) => { res.writeHead(code, { "content-type": "text/plain", ...(!req.complete && { connection: "close" }) }); res.end(words); };
    try {
      if (req.method !== "POST" || req.url !== "/webhooks/shop") return say(404, "not here");
      const parts = []; let size = 0; for await (const p of req) { if ((size += p.length) > most) return say(413, "too big"); parts.push(p); }
      const body = Buffer.concat(parts), got = verify(body, req.headers, secrets);
      if (!got.ok) { log(got.why); return say(400, "not accepted"); }
      let message; try { message = JSON.parse(body); } catch { return say(400, "not JSON"); }
      const fresh = await takeOnce(got.id, message); // only save it here, the work is done by a job
      say(200, fresh ? "taken" : "had it already"); // 200 for a double one too, else the sender tries for days
    } catch (e) { log(String(e)); say(500, "try again later"); } // not saved: the sender will send it again
  });
}

async function demo(folder) {
  fs.mkdirSync(folder, { recursive: true }); const bad = [], talk = [], saved = new Map(), secret = newSecret(), next = newSecret(); let broken = false;
  const server = receiver({ secrets: [secret, next], log: (l) => talk.push(`  log: ${l}`), takeOnce: async (id, m) => { if (broken) throw new Error("the database is away"); if (saved.has(id)) return false; saved.set(id, m); return true; } });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok)); const url = `http://127.0.0.1:${server.address().port}/webhooks/shop`;
  const send = async (what, want, body, headers) => { const r = await fetch(url, { method: "POST", body, headers }), words = await r.text(), ok = `${r.status} ${words}` === want; talk.push(`${what}\n  ${JSON.stringify(headers)}\n  ${body}\n  ${r.status} ${words}`); console.log(`${ok ? "ok " : "BAD"} ${what}: ${r.status} ${words}`); if (!ok) bad.push(what); };
  const body = '{"type":"order.paid","order":7,"name":"Zoë"}', good = sign(body, secret), now = Math.floor(Date.now() / 1000);
  await send("honest", "200 taken", body, good);
  await send("the same again", "200 had it already", body, good);
  await send("one number changed on the way", "400 not accepted", body.replace("7", "8"), sign(body, secret, { id: "a" }) );
  await send("only a blank added", "400 not accepted", body.replace(",", ", "), sign(body, secret, { id: "b" }));
  await send("another id on an old message", "400 not accepted", body, { ...good, "webhook-id": "msg_other" });
  await send("signed by a stranger", "400 not accepted", body, sign(body, newSecret()));
  await send("from an hour ago, caught and sent again", "400 not accepted", body, sign(body, secret, { at: now - 3600 }));
  await send("no signature", "400 not accepted", body, { "webhook-id": "x", "webhook-timestamp": String(now) });
  await send("signed with the next secret", "200 taken", body, sign(body, next));
  await send("signed with an old and the next one", "200 taken", body, sign(body, [newSecret(), next]));
  broken = true; const later = sign(body, secret); await send("our database is away", "500 try again later", body, later);
  broken = false; await send("the sender tries again", "200 taken", body, later);
  let stopped = 0; for (const s of [undefined, "", "whsec_"]) try { receiver({ secrets: s, takeOnce: async () => true }); } catch { stopped++; }
  console.log(`${stopped === 3 ? "ok " : "BAD"} without a secret it does not even start`); if (stopped !== 3) bad.push("empty secret");
  server.close(); server.closeAllConnections(); if (saved.size !== 4) bad.push("number of saved ones");
  fs.writeFileSync(path.join(folder, "messages.txt"), talk.join("\n") + "\n"); console.log(bad.length ? `WRONG: ${bad.join(", ")}` : `OK, all messages in ${path.join(folder, "messages.txt")}`); process.exitCode = bad.length ? 1 : 0;
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  if (process.argv[2] === "demo" && process.argv[3]) await demo(process.argv[3]); else { console.error("node webhook.mjs demo OUT"); process.exitCode = 2; }
}
