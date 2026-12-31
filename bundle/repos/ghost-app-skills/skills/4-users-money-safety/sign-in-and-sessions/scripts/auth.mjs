// Sign-in without packages: password hashes, sessions, mailed links, limits on tries. Node 22 or newer.
//   node auth.mjs demo OUT_FOLDER     copies this file and its tests to OUT_FOLDER and runs the tests there
// In an app:  const auth = createAuth({ store: memoryStore(), sendMail, appUrl: process.env.APP_URL })
// memoryStore() forgets all at a restart. For real use write the same functions over tables.sql.
import { randomBytes, scrypt, timingSafeEqual, createHash } from "node:crypto";
import { promisify } from "node:util";
const run = promisify(scrypt), MIN = 60_000, HOUR = 60 * MIN, DAY = 24 * HOUR;
export const RULES = {
  hash: { logN: 15, r: 8, p: 3 },             // 32 MiB for one hash
  shortest: 15, longest: 200,                 // letters in a password
  linkLives: 30 * MIN,                        // a mailed link, works once
  idle: 30 * DAY, longestSession: 90 * DAY,   // a session ends after 30 days unused, after 90 days in any case
  fresh: 10 * MIN,                            // for deleting, paying, new password: signed in at most this long ago
  tries: { pair: [5, 15 * MIN], address: [30, 15 * MIN], account: [50, HOUR], mail: [3, HOUR], mailAddress: [20, HOUR] },
};

// Passwords
const norm = (p) => p.normalize("NFKC");
export async function hashPassword(password, { logN, r, p } = RULES.hash) {
  const salt = randomBytes(16);
  const key = await run(norm(password), salt, 32, { N: 2 ** logN, r, p, maxmem: 256 * r * 2 ** logN });
  return ["scrypt", logN, r, p, salt.toString("base64url"), key.toString("base64url")].join("$");
}
export async function checkPassword(password, stored) {
  const [, logN, r, p, salt, want] = stored.split("$"), key = Buffer.from(want, "base64url");
  const got = await run(norm(password), Buffer.from(salt, "base64url"), key.length, { N: 2 ** logN, r: +r, p: +p, maxmem: 256 * r * 2 ** logN });
  return timingSafeEqual(got, key);
}
export const isOldHash = (stored, h = RULES.hash) => !stored.startsWith(`scrypt$${h.logN}$${h.r}$${h.p}$`);
export function weakPassword(password, email = "") {
  const p = norm(String(password ?? "")), low = p.toLowerCase(), name = email.split("@")[0];
  if ([...p].length < RULES.shortest) return `Use at least ${RULES.shortest} letters. Three or four words are fine.`;
  if (p.length > RULES.longest) return `Use at most ${RULES.longest} letters.`;
  if (new Set(low).size < 6 || /^(0123|1234|abcd|qwer|password)/.test(low)) return "This one is easy to guess. Take a few words that don't belong together.";
  if (name.length > 3 && low.replaceAll(name, "").length < 10) return "Don't use your mail address as the password.";
  return null;
}

// Tokens: the person gets the token, the store only its hash
export const newToken = () => randomBytes(32).toString("base64url");
export const tokenHash = (token) => createHash("sha256").update(String(token)).digest("hex");
export const cleanEmail = (e) => String(e ?? "").trim().toLowerCase();
export const looksLikeEmail = (e) => e.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);

// Cookies. __Host- makes the browser insist on https, path / and no other subdomain. On http://localhost use secure: false.
export const cookieName = (secure) => (secure ? "__Host-session" : "session");
export function sessionCookie(token, { secure = true, seconds = RULES.longestSession / 1000 } = {}) {
  return `${cookieName(secure)}=${token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${token ? seconds : 0}${secure ? "; Secure" : ""}`;
}
export function readCookie(header = "", secure = true) {
  for (const part of header.split(";")) { const [k, ...v] = part.trim().split("="); if (k === cookieName(secure)) return v.join("="); }
  return "";
}

// What the store must do. takeLink and hit must be ONE step in the database, see tables.sql.
export function memoryStore() {
  const users = new Map(), sessions = new Map(), links = new Map(), hits = new Map(); let id = 0;
  return {
    users, sessions, links,
    userByEmail: async (email) => [...users.values()].find((u) => u.email === email),
    userById: async (uid) => users.get(uid),
    addUser: async (email, hash) => { const u = { id: String(++id), email, hash }; users.set(u.id, u); return u; },
    setHash: async (uid, hash) => { users.get(uid).hash = hash; },
    addSession: async (s) => { sessions.set(s.hash, { id: String(++id), ...s }); },
    session: async (hash) => sessions.get(hash),
    touch: async (hash, at) => { sessions.get(hash).usedAt = at; },
    sessionsOf: async (uid) => [...sessions.values()].filter((s) => s.userId === uid),
    dropSession: async (uid, sid) => { for (const [k, s] of sessions) if (s.userId === uid && s.id === sid) sessions.delete(k); },
    dropSessions: async (uid, exceptId) => { for (const [k, s] of sessions) if (s.userId === uid && s.id !== exceptId) sessions.delete(k); },
    addLink: async (l) => { for (const [k, o] of links) if (o.email === l.email) links.delete(k); links.set(l.hash, l); },
    takeLink: async (hash) => { const l = links.get(hash); links.delete(hash); return l; },
    hit: async (key, span, now) => { let h = hits.get(key); if (!h || h.until <= now) hits.set(key, (h = { n: 0, until: now + span })); return ++h.n; },
    clearHits: async (key) => { hits.delete(key); },
  };
}

export const TOO_MANY = "Too many tries. Wait a quarter of an hour, or get a link by mail.";
export const WRONG = "The mail address or the password is not right.";
export function createAuth({ store, sendMail, appUrl, now = Date.now, rules = RULES }) {
  const nobody = hashPassword(newToken(), rules.hash);  // checked when there is no such account, so that both answers take as long
  const over = async (kind, key) => (await store.hit(`${kind}:${key}`, rules.tries[kind][1], now())) > rules.tries[kind][0];
  async function start(userId, agent = "") {
    const token = newToken(), at = now();
    await store.addSession({ hash: tokenHash(token), userId, agent: agent.slice(0, 200), madeAt: at, usedAt: at });
    return token;
  }
  const auth = {
    // Sign-up and "forgot password" are one and the same: a link by mail. Same answer in every case.
    async askLink(rawEmail, address) {
      const email = cleanEmail(rawEmail);
      if (!looksLikeEmail(email)) return { ok: false, say: "This does not look like a mail address." };
      const ok = { ok: true, say: `If ${email} can get mail, a link is on its way. It works for ${rules.linkLives / MIN} minutes.` };
      if ((await over("mailAddress", address)) || (await over("mail", email))) return ok;  // quietly no second mail
      const token = newToken();
      await store.addLink({ hash: tokenHash(token), email, until: now() + rules.linkLives });
      Promise.resolve(sendMail({ to: email, link: `${appUrl}/set-password?token=${token}` })).catch(() => console.error("mail not sent"));  // not waited for
      return ok;
    },
    // The link came by mail, so the address is proven. Makes the account if there is none, and ends every old session.
    async setPassword(token, password, agent) {
      const weak = weakPassword(password); if (weak) return { ok: false, say: weak };  // before the link is used up
      const link = await store.takeLink(tokenHash(token));
      if (!link || link.until <= now()) return { ok: false, gone: true, say: "This link is too old or was used already. Get a new one." };
      const hash = await hashPassword(password, rules.hash);
      let user = await store.userByEmail(link.email);
      if (user) { await store.setHash(user.id, hash); await store.dropSessions(user.id); } else user = await store.addUser(link.email, hash);
      return { ok: true, token: await start(user.id, agent) };
    },
    async signIn(rawEmail, password, address, agent) {
      const email = cleanEmail(rawEmail), pair = `${address}|${email}`;
      const full = [await over("address", address), await over("pair", pair), await over("account", email)].some(Boolean);
      if (full) return { ok: false, tooMany: true, say: TOO_MANY };
      const user = await store.userByEmail(email), pass = String(password ?? "").slice(0, 1000);
      const right = await checkPassword(pass, user?.hash ?? (await nobody));
      if (!user || !right) return { ok: false, say: WRONG };
      await store.clearHits(`pair:${pair}`);
      if (isOldHash(user.hash, rules.hash)) await store.setHash(user.id, await hashPassword(pass, rules.hash));
      return { ok: true, token: await start(user.id, agent) };
    },
    // On every request: who is it? null means nobody.
    async who(token) {
      if (!token) return null;
      const hash = tokenHash(token), s = await store.session(hash), t = now();
      if (!s) return null;
      if (t - s.usedAt > rules.idle || t - s.madeAt > rules.longestSession) { await store.dropSession(s.userId, s.id); return null; }
      if (t - s.usedAt > HOUR) await store.touch(hash, t);   // at most one write an hour
      const user = await store.userById(s.userId);
      return user ? { userId: user.id, email: user.email, sessionId: s.id, fresh: t - s.madeAt <= rules.fresh } : null;
    },
    async signOut(me) { await store.dropSession(me.userId, me.sessionId); },
    async signOutOne(me, sessionId) { await store.dropSession(me.userId, sessionId); },  // only one's own: userId is in the query
    async signOutEverywhere(me) { await store.dropSessions(me.userId); },
    async devices(me) { return (await store.sessionsOf(me.userId)).map(({ id, agent, madeAt, usedAt }) => ({ id, agent, madeAt, usedAt, here: id === me.sessionId })); },
    async changePassword(me, old, password) {
      if (await over("account", me.email)) return { ok: false, say: TOO_MANY };
      const { hash } = await store.userById(me.userId);
      if (!hash) return { ok: false, say: "This account has no password yet. Get a link by mail to choose one." };   // came with a passkey or another service
      if (!(await checkPassword(String(old ?? "").slice(0, 1000), hash))) return { ok: false, say: "The old password is not right." };
      const weak = weakPassword(password, me.email); if (weak) return { ok: false, say: weak };
      await store.setHash(me.userId, await hashPassword(password, rules.hash));
      await store.dropSessions(me.userId, me.sessionId);   // all other devices
      return { ok: true };
    },
  };
  return auth;
}

if (process.argv[1]?.endsWith("auth.mjs") && process.argv[2] === "demo") {
  const { mkdirSync, copyFileSync } = await import("node:fs"), { join, resolve } = await import("node:path"), { spawnSync } = await import("node:child_process");
  const out = resolve(process.argv[3] ?? ""); if (!process.argv[3]) { console.error("Give a folder: node auth.mjs demo OUT_FOLDER"); process.exit(1); }
  mkdirSync(out, { recursive: true });
  for (const f of ["auth.mjs", "auth.test.mjs"]) if (resolve(import.meta.dirname, f) !== join(out, f)) copyFileSync(join(import.meta.dirname, f), join(out, f));
  const t = Date.now(); await hashPassword("one two three four"); console.log(`one password hash: ${Date.now() - t} ms (aim: 100 to 500 on your server)`);
  process.exit(spawnSync(process.execPath, ["--test", "--test-reporter=spec", join(out, "auth.test.mjs")], { stdio: "inherit" }).status ?? 1);
}
