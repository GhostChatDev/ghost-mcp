// Who may do what in a team: one table, one function that decides, and the rules for joining and leaving.
//   node roles.mjs demo OUT_FOLDER    tries every cell of the table, writes who-may-what.md and who-may-what.html; 1 if one is wrong
//   In an app: import { can, must, teams } from "./roles.mjs". Change TABLE and CELLS for your app, nothing else decides.
import { randomBytes, createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

export const ROLES = ["owner", "member", "guest"];
// yes, no, own (only what this person made), shared (only what was shared with this person)
export const TABLE = {
  "project.see":     ["yes", "yes", "shared"],
  "project.make":    ["yes", "yes", "no"],
  "project.edit":    ["yes", "yes", "no"],
  "project.delete":  ["yes", "own", "no"],
  "comment.write":   ["yes", "yes", "shared"],
  "comment.delete":  ["yes", "own", "own"],
  "people.see":      ["yes", "yes", "no"],
  "people.invite":   ["yes", "no", "no"],
  "people.remove":   ["yes", "no", "no"],
  "people.role":     ["yes", "no", "no"],
  "bill.see":        ["yes", "no", "no"],
  "bill.change":     ["yes", "no", "no"],
  "team.leave":      ["yes", "yes", "yes"],
  "team.delete":     ["yes", "no", "no"],
};
// who: { userId, teamId, role } read from the database for THIS request, or null.
// thing: { teamId, madeBy, sharedWith } also from the database. Never take one of these from what the browser sent.
export function can(who, action, thing) {
  const row = TABLE[action];
  if (!row) throw new Error(`"${action}" is not in the table`);      // a typing mistake must be loud, not quietly "no"
  if (!who || !thing || !who.teamId || who.teamId !== thing.teamId) return false;   // other teams: never, whatever the role
  const cell = row[ROLES.indexOf(who.role)];                         // unknown role: undefined, so no
  if (cell === "yes") return true;
  if (cell === "own") return Boolean(who.userId) && thing.madeBy === who.userId && (who.role !== "guest" || (thing.sharedWith ?? []).includes(who.userId));
  if (cell === "shared") return (thing.sharedWith ?? []).includes(who.userId);
  return false;
}
export class No extends Error { constructor(code, say) { super(say); this.code = code; } }
// For routes: throws 404 when the person may not even know that the thing is there, 403 when they see it but may not do this.
export function must(who, action, thing) {
  if (can(who, action, thing)) return;
  const kind = action.split(".")[0], see = TABLE[`${kind}.see`] ? `${kind}.see` : "project.see";
  throw can(who, see, thing) ? new No(403, "Your role does not allow this. Ask an owner of the team.") : new No(404, "Not found.");
}

const hash = (t) => createHash("sha256").update(t).digest("hex"), clean = (e) => String(e ?? "").trim().toLowerCase(), DAY = 86_400_000;
// Joining, leaving, changing roles. db: in memory here; every function is ONE transaction in PostgreSQL, see teams.sql.
export function teams(db = { members: new Map(), invites: new Map() }, now = Date.now) {
  const key = (team, user) => `${team}|${user}`, member = (team, user) => db.members.get(key(team, user));
  const owners = (team) => [...db.members.values()].filter((m) => m.teamId === team && m.role === "owner").length;
  const keepOne = (m) => { if (m.role === "owner" && owners(m.teamId) === 1) throw new No(409, "You are the last owner. Make somebody else an owner first, or delete the team."); };
  return {
    db, member,
    make(teamId, userId) { db.members.set(key(teamId, userId), { teamId, userId, role: "owner" }); },
    invite(who, email, role) {
      must(who, "people.invite", { teamId: who?.teamId });
      if (!ROLES.includes(role)) throw new No(422, "There is no such role.");
      const token = randomBytes(32).toString("base64url"), to = clean(email);
      for (const [h, i] of db.invites) if (i.teamId === who.teamId && i.email === to) db.invites.delete(h);   // a new one kills the older
      db.invites.set(hash(token), { teamId: who.teamId, email: to, role, by: who.userId, until: now() + 7 * DAY });
      return token;                                                  // goes into the mail only
    },
    accept(token, user) {                                            // user: signed in, with a proven mail address
      const i = db.invites.get(hash(token));
      if (!i || i.until <= now()) throw new No(410, "This invitation is over. Ask for a new one.");
      if (i.email !== clean(user.email)) throw new No(403, "This invitation is for another mail address. Sign in with that one.");
      if (member(i.teamId, i.by)?.role !== "owner") throw new No(410, "This invitation is over. Ask for a new one.");   // the inviter is gone
      db.invites.delete(hash(token));
      if (!member(i.teamId, user.id)) db.members.set(key(i.teamId, user.id), { teamId: i.teamId, userId: user.id, role: i.role });  // never changes a role one has
      return member(i.teamId, user.id);
    },
    setRole(who, userId, role) {
      must(who, "people.role", { teamId: who?.teamId });
      const m = member(who.teamId, userId);
      if (!m) throw new No(404, "Not found."); if (!ROLES.includes(role)) throw new No(422, "There is no such role.");
      if (role !== "owner") keepOne(m); m.role = role;
    },
    remove(who, userId) {                                            // also leaving: then userId is oneself
      must(who, userId === who?.userId ? "team.leave" : "people.remove", { teamId: who?.teamId });
      const m = member(who.teamId, userId); if (!m) throw new No(404, "Not found.");
      keepOne(m); db.members.delete(key(who.teamId, userId));
      for (const [h, i] of db.invites) if (i.teamId === who.teamId && i.by === userId) db.invites.delete(h);   // their open invitations end too
    },
  };
}

function check() {
  const wrong = []; let n = 0;
  const same = (name, got, want) => { n++; if (got !== want) wrong.push(`${name}: got ${got}, wanted ${want}`); };
  const code = (f) => { try { f(); return 0; } catch (e) { return e.code ?? e.message; } };
  // 1. Every cell, against four things: made by me, shared with me, neither, and the best case in ANOTHER team
  for (const [action, row] of Object.entries(TABLE)) row.forEach((cell, r) => {
    const who = { userId: "me", teamId: "t1", role: ROLES[r] }, guest = ROLES[r] === "guest";
    const mine = { teamId: "t1", madeBy: "me", sharedWith: guest ? ["me"] : [] }, shared = { teamId: "t1", madeBy: "x", sharedWith: ["me"] }, plain = { teamId: "t1", madeBy: "x", sharedWith: [] };
    same(`${who.role} ${action} own`, can(who, action, mine), cell !== "no"  );
    same(`${who.role} ${action} shared`, can(who, action, shared), cell === "yes" || cell === "shared");
    same(`${who.role} ${action} plain`, can(who, action, plain), cell === "yes");
    same(`${who.role} ${action} other team`, can(who, action, { teamId: "t2", madeBy: "me", sharedWith: ["me"] }), false);
  });
  // 2. Written by hand, so that a slip in TABLE itself is seen. Keep the lines that would hurt most.
  const m = { userId: "me", teamId: "t1", role: "member" }, g = { ...m, role: "guest" }, x = { teamId: "t1", madeBy: "x", sharedWith: [] };
  for (const a of ["bill.see", "bill.change", "people.invite", "people.remove", "people.role", "team.delete", "project.delete"]) for (const w of [m, g]) same(`${w.role} never ${a}`, can(w, a, x), false);
  same("guest sees nothing by default", can(g, "project.see", x), false); same("own comment in a project no longer shared", can(g, "comment.delete", { teamId: "t1", madeBy: "me", sharedWith: [] }), false);
  same("nobody", can(null, "project.see", x), false); same("made-up role", can({ ...m, role: "admin" }, "project.see", x), false);
  same("no team on both sides", can({ userId: "me", role: "owner" }, "project.see", {}), false); same("typing mistake is loud", code(() => can(m, "projct.see", x)), '"projct.see" is not in the table');
  same("sees but may not", code(() => must(m, "project.delete", x)), 403); same("may not even see", code(() => must(g, "project.delete", x)), 404);
  // 3. Joining and leaving
  let t = 1e12; const T = teams(undefined, () => t); T.make("t1", "ana"); T.make("t2", "zoe"); const ana = T.member("t1", "ana");
  same("last owner cannot leave", code(() => T.remove(ana, "ana")), 409); same("last owner cannot step down", code(() => T.setRole(ana, "ana", "member")), 409);
  let k = T.invite(ana, " Ben@Example.com ", "member"); same("not the token in the store", [...T.db.invites.keys()].includes(k), false);
  same("other address", code(() => T.accept(k, { id: "eve", email: "eve@example.com" })), 403); same("joined", T.accept(k, { id: "ben", email: "ben@example.com" }).role, "member"); same("once only", code(() => T.accept(k, { id: "ben", email: "ben@example.com" })), 410);
  const ben = T.member("t1", "ben"); same("a member cannot invite", code(() => T.invite(ben, "c@example.com", "owner")), 403); same("nor raise himself", code(() => T.setRole(ben, "ben", "owner")), 403); same("nor remove", code(() => T.remove(ben, "ana")), 403);
  k = T.invite(ana, "ana@example.com", "guest"); T.accept(k, { id: "ana", email: "ana@example.com" }); same("an invitation never lowers a role", ana.role, "owner");
  k = T.invite(ana, "cy@example.com", "guest"); t += 8 * DAY; same("over after 7 days", code(() => T.accept(k, { id: "cy", email: "cy@example.com" })), 410);
  same("not into another team", code(() => T.setRole(T.member("t2", "zoe"), "ben", "guest")), 404); same("strange role", code(() => T.setRole(ana, "ben", "king")), 422);
  T.setRole(ana, "ben", "owner"); k = T.invite(ana, "di@example.com", "owner"); T.remove(ana, "ana"); same("ana has left", T.member("t1", "ana"), undefined); same("her invitation ends with her", code(() => T.accept(k, { id: "di", email: "di@example.com" })), 410);
  same("ben is the last one now", code(() => T.remove(T.member("t1", "ben"), "ben")), 409);
  return { n, wrong };
}
const say = { yes: "Yes", no: "No", own: "Only own", shared: "Only shared" };
function pages(out) {
  mkdirSync(out, { recursive: true }); const rows = Object.entries(TABLE);
  writeFileSync(join(out, "who-may-what.md"), `| Action | ${ROLES.join(" | ")} |\n|---|---|---|---|\n${rows.map(([a, r]) => `| ${a} | ${r.map((c) => say[c]).join(" | ")} |`).join("\n")}\n`);
  const css = "body{margin:0;padding:24px 16px;background:#f5f4ef;color:#1f2723;font:16px/1.4 system-ui,sans-serif}main{max-width:46rem;margin:auto}h1{font-size:1.6rem;margin:0 0 16px}table{width:100%;border-collapse:collapse;background:#fffefa}th,td{text-align:left;padding:10px 8px;border-bottom:1px solid #d5d8d0}thead th{position:sticky;top:0;background:#22443a;color:#fff}tbody th{font-weight:600}.yes{color:#17573f;font-weight:600}.no{color:#69746d}.own,.shared{color:#80500a;font-weight:600}@media(max-width:480px){body{padding:16px 8px;font-size:15px}th,td{padding:10px 6px}}";
  writeFileSync(join(out, "who-may-what.html"), `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Who may what</title><style>${css}</style><main><h1>Who may what</h1><table><thead><tr><th scope="col">Action</th>${ROLES.map((r) => `<th scope="col">${r}</th>`).join("")}</tr></thead><tbody>${rows.map(([a, r]) => `<tr><th scope="row">${a.replace(".", ".<wbr>")}</th>${r.map((c) => `<td class="${c}">${say[c]}</td>`).join("")}</tr>`).join("")}</tbody></table></main></html>`);
}
if (process.argv[1]?.endsWith("roles.mjs")) {
  if (process.argv[2] !== "demo" || !process.argv[3]) { console.error("node roles.mjs demo OUT_FOLDER"); process.exit(1); }
  const { n, wrong } = check(); pages(process.argv[3]); console.log(wrong.length ? wrong.join("\n") : `all ${n} checks right, table in ${process.argv[3]}`); process.exit(wrong.length ? 1 : 0);
}
