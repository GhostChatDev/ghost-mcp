// Tries the row rules as six people: a visitor, a stranger, a member, the owner, the server and a bug.
//   node scripts/rules.mjs demo OUT_FOLDER       writes report.md, ends with 1 if somebody gets in who should not
// Runs on a plain PostgreSQL with stand-in.sql: roles, auth.uid() and storage.objects work as in Supabase, the rest is not there.
// For your own app: put your migration in place of rules.sql, your first rows in place of ROWS, and your lines into TRIES.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { connect, startPostgres } from "./temp-postgres.mjs";

const [what, out] = process.argv.slice(2);
if (what !== "demo" || !out) { console.log("node scripts/rules.mjs demo OUT_FOLDER"); process.exit(2); }
mkdirSync(out, { recursive: true });
const here = dirname(fileURLToPath(import.meta.url));
const id = (n) => `00000000-0000-4000-8000-00000000000${n}`;
const PEOPLE = { visitor: ["anon", null], stranger: ["authenticated", id(3)], member: ["authenticated", id(2)], owner: ["authenticated", id(1)], server: ["service_role", null] };
const ROWS = `
insert into auth.users (id, email) values ('${id(1)}', 'owner@example.com'), ('${id(2)}', 'member@example.com'), ('${id(3)}', 'stranger@example.com');
insert into profiles (id, display_name) values ('${id(1)}', 'Ola'), ('${id(2)}', 'Mio'), ('${id(3)}', 'Sy');
insert into clubs (title) values ('Rainy Sunday Club'), ('Other Club');
insert into club_members values (1, '${id(1)}', 'owner'), (1, '${id(2)}', 'member'), (2, '${id(3)}', 'owner');
insert into books (club_id, added_by, title) values (1, '${id(1)}', 'The Slow Boat'), (1, '${id(2)}', 'Tea at Four');
insert into news (title, published_at) values ('We are open', now() - interval '1 day'), ('Secret plan', null);
insert into payment_events values ('evt_1', '{}');
insert into storage.objects (bucket_id, name, owner_id) values ('club-photos', '1/party.jpg', '${id(2)}');`;
// [who, what, SQL, expected]: a number is how many rows come back or change, "no" means refused (42501)
const TRIES = [
  ["visitor", "reads the news: only the published one", "select * from news", 1],
  ["visitor", "makes a club", "select create_club('x')", "no"],
  ["stranger", "sees the books of the club", "select * from books where club_id = 1", 0],
  ["stranger", "adds a book to the club", "insert into books (club_id, title) values (1, 'x')", "no"],
  ["stranger", "changes a book", "update books set title = 'x' where id = 1", 0],
  ["stranger", "deletes a book", "delete from books where id = 1", 0],
  ["stranger", "adds themself to the club", `insert into club_members (club_id, user_id) values (1, '${id(3)}')`, "no"],
  ["stranger", "sees who is in the club", "select * from club_members where club_id = 1", 0],
  ["stranger", "sees the photos", "select * from storage.objects", 0],
  ["stranger", "puts a photo into the club's folder", "insert into storage.objects (bucket_id, name) values ('club-photos', '1/x.jpg')", "no"],
  ["member", "sees both books", "select * from books", 2],
  ["member", "adds a book", "insert into books (club_id, title) values (1, 'x')", 1],
  ["member", "adds a book in somebody else's name", `insert into books (club_id, title, added_by) values (1, 'x', '${id(1)}')`, "no"],
  ["member", "changes the own book", "update books set title = 'x' where id = 2", 1],
  ["member", "changes the owner's book", "update books set title = 'x' where id = 1", 0],
  ["member", "moves a book into another club", "update books set club_id = 2 where id = 2", "no"],
  ["member", "makes themself owner", `update club_members set role = 'owner' where user_id = '${id(2)}'`, "no"],
  ["member", "adds a friend", `insert into club_members (club_id, user_id) values (1, '${id(3)}')`, "no"],
  ["member", "changes the own name", `update profiles set display_name = 'x' where id = '${id(2)}'`, 1],
  ["member", "changes the owner's name", `update profiles set display_name = 'x' where id = '${id(1)}'`, 0],
  ["member", "gives themself the paid plan", `update profiles set plan = 'pro' where id = '${id(2)}'`, "no"],
  ["member", "sees the photo", "select * from storage.objects", 1],
  ["member", "adds a photo", "insert into storage.objects (bucket_id, name) values ('club-photos', '1/x.jpg')", 1],
  ["member", "leaves the club", `delete from club_members where user_id = '${id(2)}'`, 1],
  ["member", "makes an own club", "select create_club('Mine')", 1],
  ["owner", "deletes the member's book", "delete from books where id = 2", 1],
  ["owner", "adds somebody", `insert into club_members (club_id, user_id) values (1, '${id(3)}')`, 1],
  ["owner", "deletes another club", "delete from clubs where id = 2", 0],
  ["server", "reads the payments", "select * from payment_events", 1],
];
const OPEN_FOR_ALL = new Set(["news"]); // the only tables of which a visitor may see rows
const HOLES = `
create table diary (id int primary key, text text); grant all on diary to anon, authenticated;
create view all_books as select * from books; grant select on all_books to authenticated;
create table polls (id int primary key, role text, owner uuid); alter table polls enable row level security; grant select, insert, update on polls to authenticated;
create policy a on polls for insert to authenticated with check (true);
create policy b on polls for update using (auth.uid() = owner);
create policy c on polls for select to authenticated using ((auth.jwt() -> 'user_metadata' ->> 'team') = 'x');
create policy d on polls for delete to authenticated using ((select auth.uid()) is not null);
create function everything() returns setof books language sql security definer as 'select * from public.books';`;

const pg = await startPostgres(out), lines = [], wrong = [];
const say = (ok, text) => { lines.push(`- ${ok ? "ok" : "WRONG"}: ${text}`); if (!ok) wrong.push(text); };
try {
  const password = pg.env.PGPASSWORD;
  pg.run(join(here, "stand-in.sql"), { password });
  pg.run(join(here, "rules.sql"));
  pg.run(ROWS);
  const web = connect({ ...pg.env, PGUSER: "authenticator" }, pg.psql).session(); // the way in that a browser has, not the owner's
  const as = async (who, sql) => { // like one request: begin, take the role, say who it is, ask, take everything back
    const [role, user] = PEOPLE[who];
    for (const s of ["begin;", `select set_config('request.jwt.claims', '${JSON.stringify({ role, ...(user && { sub: user }) })}', true);`, `set local role ${role};`]) {
      const r = await web.ask(s); if (r.error) throw new Error(r.error);
    }
    const r = await web.ask(/^(insert|update|delete)/.test(sql) ? `${sql} returning 1;` : `${sql};`);
    await web.ask("rollback;");
    return r;
  };
  for (const [who, text, sql, expected] of TRIES) {
    const r = await as(who, sql), got = r.code === "42501" ? "no" : r.error ? r.error : r.rows.length;
    say(got === expected, `${who} ${text}: ${got === "no" ? "refused" : `${got} rows`}${got === expected ? "" : `, expected ${expected}`}`);
  }
  // Every table there is, also the one somebody adds next month: a visitor and a person without a club see nothing
  PEOPLE.newcomer = ["authenticated", id(9)];
  const admin = pg.session();
  const names = async () => (await admin.ask("select relname from pg_class where relnamespace = 'public'::regnamespace and relkind in ('r', 'p', 'v', 'm') order by 1;")).rows.map((r) => r[0]);
  const leaks = async () => { const open = []; for (const t of await names()) for (const who of ["visitor", "newcomer"]) { const r = await as(who, `select 1 from "${t}" limit 1`); if (r.code !== "42501" && (r.error || r.rows.length) && !OPEN_FOR_ALL.has(t)) open.push(`${t} (${who})`); } return open; };
  const open = await leaks();
  say(open.length === 0, `no table shows a row to a visitor or a newcomer ${open.join(", ")}`);
  const role = (await web.ask("select current_user, coalesce(current_setting('request.jwt.claims', true), '');")).rows[0];
  say(role[0] === "authenticator" && role[1] === "", "after a request nothing of the person is left in the connection");
  const clean = pg.run(join(here, "find-holes.sql")).trim();
  say(clean === "", `find-holes.sql finds nothing in rules.sql ${clean}`);
  pg.run(HOLES + "insert into diary values (1, 'dear diary');");
  const leaking = await leaks();
  say(leaking.join() === "all_books (newcomer),diary (visitor),diary (newcomer)", `with holes made on purpose the table test finds: ${leaking.join(", ")}`);
  const found = pg.run(join(here, "find-holes.sql")).trim().split("\n");
  say(found.length === 12, `and find-holes.sql finds ${found.length} of 12:\n${found.map((f) => `  - ${f}`).join("\n")}`);
} finally { await pg.stop(); }
writeFileSync(join(out, "report.md"), `# Who can do what\n\nTried on plain PostgreSQL with stand-in roles, not on Supabase itself.\n\n${lines.join("\n")}\n`);
console.log(`${lines.join("\n")}\n${wrong.length ? `WRONG: ${wrong.length}` : `OK: ${lines.length} checks`}`);
process.exit(wrong.length ? 1 : 0);
