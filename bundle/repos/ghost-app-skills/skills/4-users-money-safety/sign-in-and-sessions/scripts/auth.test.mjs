// Tests for auth.mjs:  node --test auth.test.mjs   (or: node auth.test.mjs demo OUT_FOLDER, the folder stays empty)
import test from "node:test";
import assert from "node:assert/strict";
import * as A from "./auth.mjs";
const GOOD = "warm tea on tuesday", NEXT = "blue bus nine lemons", MAIL = "mina@example.com", DAY = 86_400_000;
const quick = { ...A.RULES, hash: { logN: 10, r: 8, p: 1 } };  // light hashes keep the tests fast, the real ones are tested once
function world() {
  const mails = [], store = A.memoryStore(), clock = { t: 1_800_000_000_000 };
  const auth = A.createAuth({ store, rules: quick, now: () => clock.t, appUrl: "https://app.example", sendMail: async (m) => { mails.push(m); } });
  const lastToken = () => new URL(mails.at(-1).link).searchParams.get("token");
  const join = async (email = MAIL, pass = GOOD) => { await auth.askLink(email, "1.1.1.1"); return (await auth.setPassword(lastToken(), pass, "phone")).token; };
  return { mails, store, clock, auth, lastToken, join };
}
test("a real hash is salted, holds its settings and never the password", async () => {
  const a = await A.hashPassword(GOOD), b = await A.hashPassword(GOOD);
  assert.notEqual(a, b); assert.match(a, /^scrypt\$15\$8\$3\$/); assert.ok(!a.includes(GOOD));
  assert.ok(await A.checkPassword(GOOD, a)); assert.ok(!(await A.checkPassword(GOOD + "x", a)));
});
test("the same letters typed on another keyboard still fit", async () => {
  assert.ok(await A.checkPassword("cafe\u0301 on the corner", await A.hashPassword("caf\u00e9 on the corner", quick.hash)));
});
test("weak passwords are named, good ones pass", () => {
  for (const p of ["short", "aaaaaaaaaaaaaaaaaaaa", "123456789012345678", "x".repeat(201), undefined]) assert.ok(A.weakPassword(p), String(p));
  assert.ok(A.weakPassword("lena.hill2026!!", "lena.hill@example.com")); assert.equal(A.weakPassword(GOOD, MAIL), null);
});
test("the store holds hashes only: no password, no session token, no link token", async () => {
  const w = world(), token = await w.join(); await w.auth.askLink(MAIL, "1.1.1.1");
  const all = JSON.stringify([[...w.store.users], [...w.store.sessions], [...w.store.links]]);
  for (const secret of [GOOD, token, w.lastToken()]) assert.ok(!all.includes(secret));
  assert.equal((await w.auth.who(token)).email, MAIL); assert.equal(await w.auth.who("made-up"), null); assert.equal(await w.auth.who(""), null);
});
test("cookie: closed to scripts, https only, one site", () => {
  const c = A.sessionCookie("abc"); for (const w of ["__Host-session=abc", "HttpOnly", "Secure", "SameSite=Lax", "Path=/"]) assert.ok(c.includes(w), w);
  assert.ok(!c.includes("Domain")); assert.equal(A.readCookie("a=1; __Host-session=abc; b=2"), "abc"); assert.match(A.sessionCookie(""), /Max-Age=0/);
});
test("nobody learns who has an account", async () => {
  const w = world(); await w.join();
  assert.deepEqual(await w.auth.signIn(MAIL, "wrong wrong wrong", "2.2.2.2"), await w.auth.signIn("nobody@example.com", "wrong wrong wrong", "2.2.2.2"));
  const a = await w.auth.askLink(MAIL, "2.2.2.2"), b = await w.auth.askLink("nobody@example.com", "2.2.2.2");
  assert.equal(a.say.replace(MAIL, ""), b.say.replace("nobody@example.com", ""));
});
test("both wrong answers do the same work", async () => {
  const w = world(); await w.join(); const best = {};
  // One after the other in turn, and the quickest of 12 each: another busy program on the computer must not decide this test.
  for (let i = 0; i < 12; i++) for (const mail of [MAIL, "nobody@example.com"]) {
    const t = performance.now(); await w.auth.signIn(mail, "wrong wrong wrong", `9.9.${mail.length}.${i}`);
    best[mail] = Math.min(best[mail] ?? Infinity, performance.now() - t);
  }
  const a = best[MAIL], b = best["nobody@example.com"];
  assert.ok(a / b < 3 && b / a < 3, `${a.toFixed(1)} ms and ${b.toFixed(1)} ms`);
});
test("a link works once, for 30 minutes, and a weak password does not use it up", async () => {
  const w = world(); await w.auth.askLink(MAIL, "1.1.1.1"); const t = w.lastToken();
  assert.ok(!(await w.auth.setPassword(t, "short")).ok); assert.ok((await w.auth.setPassword(t, GOOD)).ok); assert.ok((await w.auth.setPassword(t, NEXT)).gone);
  await w.auth.askLink(MAIL, "1.1.1.1"); w.clock.t += 31 * 60_000; assert.ok((await w.auth.setPassword(w.lastToken(), NEXT)).gone);
});
test("a new link kills the older one", async () => {
  const w = world(); await w.auth.askLink(MAIL, "1.1.1.1"); const old = w.lastToken(); await w.auth.askLink(MAIL, "1.1.1.1");
  assert.ok((await w.auth.setPassword(old, GOOD)).gone); assert.ok((await w.auth.setPassword(w.lastToken(), GOOD)).ok);
});
test("after a reset every old session is over", async () => {
  const w = world(), thief = await w.join(); await w.auth.askLink(MAIL, "1.1.1.1"); const mine = (await w.auth.setPassword(w.lastToken(), NEXT)).token;
  assert.equal(await w.auth.who(thief), null); assert.ok(await w.auth.who(mine));
  assert.ok(!(await w.auth.signIn(MAIL, GOOD, "3.3.3.3")).ok); assert.ok((await w.auth.signIn(MAIL, NEXT, "3.3.3.3")).ok);
});
test("a new password ends the other devices, not this one; sign out everywhere ends all", async () => {
  const w = world(), phone = await w.join(), desk = (await w.auth.signIn(MAIL, GOOD, "1.1.1.1", "desk")).token, me = await w.auth.who(desk);
  assert.equal((await w.auth.devices(me)).length, 2); assert.ok(!(await w.auth.changePassword(me, "not the old one", NEXT)).ok);
  assert.ok((await w.auth.changePassword(me, GOOD, NEXT)).ok); assert.equal(await w.auth.who(phone), null); assert.ok(await w.auth.who(desk));
  await w.auth.signOutEverywhere(me); assert.equal(await w.auth.who(desk), null);
});
test("an account without a password: no way in with one, no crash", async () => {
  const w = world(), me = await w.auth.who(await w.join()); [...w.store.users.values()][0].hash = null;
  for (const p of ["", GOOD, "null"]) assert.ok(!(await w.auth.signIn(MAIL, p, "8.8.8.8")).ok);
  assert.match((await w.auth.changePassword(me, "", NEXT)).say, /no password yet/);
});
test("nobody can end the session of somebody else", async () => {
  const w = world(), a = await w.join(), b = await w.join("ravi@example.com"); await w.auth.signOutOne(await w.auth.who(b), (await w.auth.who(a)).sessionId);
  assert.ok(await w.auth.who(a));
});
test("tries stop after 5, also with the right password, only for that place, and start again later", async () => {
  const w = world(); await w.join(); for (let i = 0; i < 5; i++) assert.ok(!(await w.auth.signIn(MAIL, "wrong", "6.6.6.6")).tooMany);
  assert.ok((await w.auth.signIn(MAIL, GOOD, "6.6.6.6")).tooMany); assert.ok((await w.auth.signIn(MAIL, GOOD, "7.7.7.7")).ok);
  w.clock.t += 16 * 60_000; assert.ok((await w.auth.signIn(MAIL, GOOD, "6.6.6.6")).ok);
});
test("one place cannot try many accounts, and at most 3 mails an hour go out", async () => {
  const w = world(); let stopped = 0; for (let i = 0; i < 40; i++) stopped += (await w.auth.signIn(`p${i}@example.com`, "x", "5.5.5.5")).tooMany ? 1 : 0; assert.equal(stopped, 10);
  for (let i = 0; i < 6; i++) assert.ok((await w.auth.askLink(MAIL, `4.4.4.${i}`)).ok); assert.equal(w.mails.length, 3);
});
test("sessions end: 30 days unused, 90 days at most; fresh for 10 minutes", async () => {
  const w = world(); let t = await w.join(); assert.ok((await w.auth.who(t)).fresh); w.clock.t += 11 * 60_000; assert.ok(!(await w.auth.who(t)).fresh);
  w.clock.t += 31 * DAY; assert.equal(await w.auth.who(t), null);
  t = (await w.auth.signIn(MAIL, GOOD, "1.1.1.1")).token; for (let d = 0; d < 80; d += 20) { w.clock.t += 20 * DAY; assert.ok(await w.auth.who(t)); }
  w.clock.t += 11 * DAY; assert.equal(await w.auth.who(t), null);
});
test("an old light hash is renewed at the next sign-in", async () => {
  const w = world(); await w.join(); const u = [...w.store.users.values()][0]; u.hash = await A.hashPassword(GOOD, { logN: 9, r: 8, p: 1 });
  assert.ok((await w.auth.signIn(MAIL, GOOD, "1.1.1.1")).ok); assert.match(u.hash, /^scrypt\$10\$/);
});
