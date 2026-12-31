---
name: roles-and-teams
description: "Decide who may see, change or delete what in an app: teams, roles, guests, invitations. Use when several people share one account or workspace, when somebody asks for admins, permissions, 'invite a colleague' or 'share with a client', or when people see things that are not theirs. Has one table that becomes the rules and the tests, and database functions that keep the last owner."
---

# Roles and teams

At the end one table says who may do what, one function decides by it at the server, and every cell is a test.
People can be invited, change roles and leave, and no team is ever left without an owner.

## Do it

1. **Fill in the table with the person who owns the app.** Rows are actions, columns are roles. Start with three roles: owner, member, guest. Only four answers: yes, no, `own` (what I made), `shared` (what was shared with me). For each `no` ask: what does this person do then? Usually "ask an owner".

| Action | owner | member | guest |
|---|---|---|---|
| project.see | yes | yes | shared |
| project.edit | yes | yes | no |
| project.delete | yes | own | no |
| people.invite | yes | no | no |
| bill.change | yes | no | no |
| team.leave | yes | yes | yes |

2. **Take the script** and change `TABLE` in it to yours. The first command tries every role with every action on four things: mine, shared with me, neither, and one of another team. It also writes the table as a page you can show.

```bash
node scripts/roles.mjs demo /tmp/roles
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/teams.sql    # a try-out database, not the live one
```

3. **One function decides.** No `if (user.role === "owner")` anywhere else.

```js
can(who, action, thing)    // true or false, for hiding a button
must(who, action, thing)   // throws 403 or 404, for every route and server action
```

   - `who` and `thing` come from the database, in this request. Not from the browser, and not from a sign-in token of last week: a person removed at 10:00 is out at 10:00.
   - Another team is always no, for owners too. This comes before the role.
   - An unknown role is no. An unknown action is an error, so a typing mistake does not go unseen.

4. **Ask at the server on every action.** Hiding the button is kindness, not safety. The same four lines each time:

```js
app.post("/projects/:id/delete", async (req, res) => {
  const me = await requireUser(req);                                                  // who is it
  const { rows: [thing] } = await db.query(`select p.id, p.team_id as "teamId", p.made_by as "madeBy", m.role
    from projects p join members m on m.team_id = p.team_id and m.user_id = $2 where p.id = $1`, [req.params.id, me.userId]);
  must(thing && { userId: me.userId, teamId: thing.teamId, role: thing.role }, "project.delete", thing);   // may they
  await db.query("delete from projects where id = $1 and team_id = $2", [thing.id, thing.teamId]);         // only this one
  res.redirect(303, "/projects");
});
```

   Lists too: a list, a search, an export and a counter each need `where team_id = $1`, and for guests the join on what is shared.

5. **404 or 403?** If the person may not even know that it is there: 404, the same as for a made-up number. If they see it but may not do this: 403 and "Your role does not allow this. Ask an owner of the team." `must` does this.

6. **Invitations.**
   - A mail with a link: 32 random bytes, only the sha256 in the table, 7 days, works once. A new one to the same address kills the older.
   - The role is in the row at the server, never in the link.
   - Only the person whose **proven** mail address was invited can accept. Otherwise a forwarded mail is an open door. If they are signed in with another address, say which one is needed.
   - It ends if the inviter left or is no owner any more.
   - Accepting never changes a role that one has already.
   - The page before "Join" names the team, the role and who invited.

7. **The last owner.** Leaving, being removed and stepping down all go through one function that refuses with "You are the last owner. Make somebody else an owner first, or delete the team." Counting first and deleting after is not enough: two owners who leave in the same moment both count 2. We tried that 15 times and 14 teams were left without an owner. With `set_member` in `teams.sql`, which locks the row of the team first, it was 0 of 15.

8. **When somebody leaves**: what they made stays with the team. Show their name as "Ben (left)". End their open invitations and the keys they made for the team. Their account itself stays, it may be in other teams.

9. **Write down who changed what**: `team_id, by_user, action, about_user, old, new, at`, for roles, invitations, removals and bills. Owners can read it.

More roles? Add one only when two real people need different answers in the table. "admin" is most often "owner without the bill": add a column to `ROLES` and `TABLE`, the tests grow by themselves.

With Supabase the same rules can live in the database as row rules, see `row-rules-and-supabase`. Keep the table as the plan, and test both.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| I changed the number in the address and saw another team's bill | The server asked "signed in?", not "whose is it?" | `must(...)` with the row from the database, team in the query |
| The button is gone, but the old tab can still delete | Checked only in the page | Check in the route |
| Removed yesterday, still inside today | Role kept in the sign-in token | Read the role from `members` on each request |
| Nobody can pay the bill any more | The only owner left | `set_member` refuses |
| "Something went wrong" on a click | 403 without words | Say what is missing and who can help |
| A member made himself owner | The role came with the form and was saved as it was | `people.role` is only for owners, roles from a fixed list |
| A guest finds secret titles in the search | The list was guarded, the search was not | One shared condition for list, search, export and counts |

## Look

- `node scripts/roles.mjs demo OUT` is green with **your** table. Then write a wrong `yes` into the table: the hand-written lines in `check()` must turn red for what would hurt most. Add such lines for your own app.
- Make three accounts in two teams. As the guest and as somebody from the other team, call each route with `curl` and the number of a thing that is not theirs. Expect 404, and look at the database: nothing changed.
- `grep -rn "role ===" src` finds nothing outside the one file.
- Pictures at 390 and 1280 pixels of the people page as owner, member and guest: name, role, since when. The last owner has no "Leave" that ends in an error, but a line that says what to do first. An open invitation shows its address, its end and "Send again".

Score out of 10. 10 is: every cell is tested, every changing route calls `must`, the two-owners race is tried on the real database, and a new person joins from the mail in under a minute without a question. Mend the weakest first, then look again.

## Works well with
`sign-in-and-sessions` (who is it), `row-rules-and-supabase`, `database-design`, `api-design`, `payments-with-stripe` (who may change the bill), `tests-that-matter`, `errors-and-logs`.

Tried with Node 22.24 (206 checks) and PostgreSQL 16.16 (the race above with two connections at once), the table page in Chromium at 390 and 1280 pixels.

Not tried: the Express route in step 4 inside a running app, a real mail, teams with thousands of people.
