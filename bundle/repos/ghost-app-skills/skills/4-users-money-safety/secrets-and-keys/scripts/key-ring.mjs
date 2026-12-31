// Change a key without throwing anybody out: the new key writes, old keys still read for a while.
//   node key-ring.mjs demo OUT_FOLDER     tries it and writes a report without keys; 1 if a check fails
// For things YOUR app signs (links, cookies) or locks (another service's token that a customer gave you). Uses node:crypto only.
//   KEYS="2026b:<base64 of 32 bytes>,2026a:<the older one>"   first one writes, all read.   Make one: openssl rand -base64 32
import { createHmac, createCipheriv, createDecipheriv, hkdfSync, randomBytes, timingSafeEqual } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const b64 = (b) => Buffer.from(b).toString("base64url");

export function keyRing(text) {
  const keys = new Map(String(text ?? "").split(",").filter(Boolean).map((p) => {
    const at = p.indexOf(":"), id = p.slice(0, at).trim(), key = Buffer.from(p.slice(at + 1), "base64");
    if (!/^[a-z0-9]{1,16}$/i.test(id) || key.length !== 32) throw new Error("KEYS: each one is name:base64 of 32 bytes");   // says nothing about the value
    const part = (what) => Buffer.from(hkdfSync("sha256", key, "", what, 32));   // one key for each job
    return [id, { sign: part("sign"), lock: part("lock") }];
  }));
  if (!keys.size) throw new Error("KEYS is empty");
  const first = [...keys.keys()][0], mac = (id, what, body) => createHmac("sha256", keys.get(id).sign).update(`${what}\n${body}`).digest();
  return {
    // what: the purpose, for example "unsubscribe". A text signed for one purpose is worth nothing for another.
    sign(what, data, seconds, now = Date.now()) { const body = b64(JSON.stringify({ d: data, e: Math.floor(now / 1000) + seconds })); return `${first}.${body}.${b64(mac(first, what, body))}`; },
    read(what, token, now = Date.now()) {
      const [id, body, sig, more] = String(token).split("."); if (more !== undefined || !sig || !keys.has(id)) return null;
      const got = Buffer.from(sig, "base64url"), want = mac(id, what, body); if (got.length !== want.length || !timingSafeEqual(got, want)) return null;
      const { d, e } = JSON.parse(Buffer.from(body, "base64url")); return e > now / 1000 ? d : null;
    },
    // about: where it belongs, for example "team:42:mail-token". Copied into another row it does not open.
    lock(text, about) { const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", keys.get(first).lock, iv); c.setAAD(Buffer.from(about)); const body = Buffer.concat([c.update(text, "utf8"), c.final()]); return [first, b64(iv), b64(body), b64(c.getAuthTag())].join("."); },
    open(locked, about) {
      const [id, iv, body, tag] = locked.split("."); if (!keys.has(id)) throw new Error("locked with a key that is no longer here");
      const c = createDecipheriv("aes-256-gcm", keys.get(id).lock, Buffer.from(iv, "base64url"), { authTagLength: 16 }); c.setAAD(Buffer.from(about)); c.setAuthTag(Buffer.from(tag, "base64url"));
      return Buffer.concat([c.update(Buffer.from(body, "base64url")), c.final()]).toString("utf8");
    },
    isOld: (locked) => !locked.startsWith(`${first}.`),     // lock these again before you take the old key out
  };
}
if (process.argv[1]?.endsWith("key-ring.mjs")) {
  const [what, dir] = process.argv.slice(2); if (what !== "demo" || !dir) { console.error("node key-ring.mjs demo OUT_FOLDER"); process.exit(1); }
  const make = (id) => `${id}:${randomBytes(32).toString("base64")}`, a = make("2026a"), b = make("2026b"), lines = []; let bad = 0;
  const check = (name, ok) => { lines.push(`${ok ? "ok " : "BAD"} ${name}`); console.log(lines.at(-1)); if (!ok) bad++; }, throws = (f) => { try { f(); return false; } catch { return true; } };
  const old = keyRing(a), both = keyRing(`${b},${a}`), later = keyRing(b), t = old.sign("unsubscribe", { user: 7 }, 3600), x = old.lock("made-up token", "team:42");
  check("step 1, one key: signs, reads, locks, opens", old.read("unsubscribe", t).user === 7 && old.open(x, "team:42") === "made-up token");
  check("step 2, new key first: the old ones still work", both.read("unsubscribe", t).user === 7 && both.open(x, "team:42") === "made-up token" && both.isOld(x));
  const y = both.lock(both.open(x, "team:42"), "team:42"); check("step 3, locked again with the new key", !both.isOld(y) && later.open(y, "team:42") === "made-up token");
  check("step 4, old key out: old ones are worth nothing", later.read("unsubscribe", t) === null && throws(() => later.open(x, "team:42")));
  check("other purpose, too old, changed: nothing", old.read("reset", t) === null && old.read("unsubscribe", t, Date.now() + 3601e3) === null && old.read("unsubscribe", t.replace(/.$/, (c) => (c === "A" ? "Q" : "A"))) === null && old.read("unsubscribe", "x") === null);
  check("moved to another row or changed: does not open", throws(() => old.open(x, "team:43")) && throws(() => old.open(x.replace(/\.(.)([^.]*)$/, (m, c, r) => `.${c === "A" ? "B" : "A"}${r}`), "team:42")));
  check("same text twice looks different, a bad key is refused", old.lock("a", "b") !== old.lock("a", "b") && throws(() => keyRing("a:short")) && throws(() => keyRing("")));
  mkdirSync(dir, { recursive: true }); writeFileSync(join(dir, "key-ring.txt"), lines.join("\n") + "\n"); process.exit(bad ? 1 : 0);
}
