---
name: sign-in-and-sessions
description: "Login for an app or website: sign up, passwords, staying signed in, forgot password, passkeys, sign in with others. Use when somebody asks for a login, accounts, 'remember me', a reset link, sign out on all devices, or when people are thrown out, guess passwords, or find out who has an account. Has a working small server, database tables and tests."
---

# Sign-in and sessions

At the end people can make an account, sign in, stay signed in, get back in without help and sign out everywhere.
A stolen copy of your database lets nobody in, and your pages tell nobody who has an account.

## Do it

1. **Take a finished one first.** Sign-in is where small mistakes cost most. Order of choice:

| You have | Take |
|---|---|
| Supabase, Firebase or another such service | its own sign-in, with its server package (for Next.js and Supabase: `@supabase/ssr`) |
| Node or Next.js with your own PostgreSQL | a kept-up library, for example `better-auth` |
| No wish to keep passwords at all | a sign-in service (free to start, check the price page) |
| A good reason for your own, or old code to mend | `scripts/auth.mjs` and `scripts/tables.sql` here |

2. **A library still needs settings.** This was run with `better-auth` 1.7.32. Without the lines marked `!` a second sign-up said "User already exists", old sessions lived on after a reset, and reset links lay readable in the database:

```ts
import { betterAuth } from "better-auth";
const notSent = () => console.error("mail not sent");   // not waited for, and without a catch one failed mail ends Node
export const auth = betterAuth({
  database: pool,                                    // your pg Pool
  secret: process.env.BETTER_AUTH_SECRET,            // 32 random bytes: openssl rand -base64 32
  baseURL: process.env.APP_URL,
  emailAndPassword: {
    enabled: true, minPasswordLength: 15,
    requireEmailVerification: true,                  // !
    revokeSessionsOnPasswordReset: true,             // !
    sendResetPassword: async ({ user, url }) => { void sendMail(user.email, url).catch(notSent); },
  },
  emailVerification: { sendVerificationEmail: async ({ user, url }) => { void sendMail(user.email, url).catch(notSent); } },
  verification: { storeIdentifier: "hashed" },       // !
  rateLimit: { storage: "database" },                // else counted in the memory of each server, and lost at each deploy
  advanced: { ipAddress: { ipAddressHeaders: ["cf-connecting-ip"] } },   // the ONE header your host sets itself. Others anybody can write
});
```

   Read the settings of **your** version before you copy names. Then do step 7 against it. With this version session tokens stay readable in the database, so guard backups.

3. **See a whole one run** (no packages, Node 22):

```bash
node scripts/auth.mjs demo /tmp/auth        # 17 tests
node scripts/server.mjs demo /tmp/pages     # real requests, saves the pages
node scripts/server.mjs serve 4100          # click through it yourself, mailed links appear in the terminal
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/tables.sql   # a try-out database, not the live one
```

4. **The rules in it**, if you write or mend your own:
   - Password: at least 15 letters, spaces allowed, 200 at most, no "one capital, one digit" rules, pasting allowed. 8 are enough only when there is a second step. Refuse the easy ones.
   - Hash: Argon2id (19 MiB, 2 rounds, 1 lane) with a package, or `scrypt` from `node:crypto` with N=2^15, r=8, p=3. That is 32 MiB for each try, so count memory: 10 at once are 320 MB. Keep the settings inside the hash and renew old ones at the next sign-in.
   - Session: 32 random bytes in a cookie, its sha256 in the table. Cookie: `__Host-session=...; Path=/; HttpOnly; Secure; SameSite=Lax`. Never in `localStorage`: any script on the page can read it.
   - Length: ends after 30 days unused and after 90 days in any case. For paying, deleting or a new password ask again if the sign-in is older than 10 minutes (`fresh`).
   - Sign-up and "forgot password" are the same: a link by mail, 32 random bytes, 30 minutes, works once, a newer one kills the older. The account is made when the link is used. So nobody can take an address that is not theirs.
   - Opening the link must not use it up, only the button does. Mail programs open links to check them.
   - Build the link from `APP_URL`, never from the request's `Host` header.
   - A new password ends all other sessions. "Sign out on all devices" ends all.
   - Tries: 5 in 15 minutes for one address with one account, 30 for one address, 50 an hour for one account, 3 mails an hour. Of an IPv6 address count only the first 64 bits, one person has all the rest. Count **before** you check the password, in one database step (`hit` in `tables.sql`).
   - Same words, same code and about the same time, whether the account exists or not. Without an account check a made-up hash.
   - Going on after sign-in (`next=/projects/4`): only to a path of your own that starts with one `/`, never `//` or `/\`. Else your sign-in page sends people to a false one.
   - Signing in always makes a new token. Never go on with one that was in the browser before.
   - Every form that changes something checks that the `Origin` header is your own site.

5. **Ask "who is it?" at the server, each time.** One function, called in every page, route and server action that needs a person. A check in the page, or only in the middleware (Next.js 16: `proxy`), is no check.

```ts
import { cookies } from "next/headers";
export async function requireUser() {                       // Next.js 15 or newer: cookies() is awaited
  const me = await auth.who((await cookies()).get("__Host-session")?.value);
  if (!me) throw new NotSignedIn();                         // your own error: 401 in a route, redirect in a page
  return me;
}
export async function deleteNote(noteId: string) {
  "use server";
  const me = await requireUser();                           // who is it
  await sql`delete from notes where id = ${noteId} and owner_id = ${me.userId}`;   // and is it theirs
}
```

6. **Then the comfort**: passkeys, a second step, signing in with another service. Code and rules: [references/passkeys.md](references/passkeys.md).

7. **Try to break it** with two browsers and `curl` (see Look). Fix, then go on.

Another stack: Django, Rails and Laravel bring sign-in with them; use it and check the same list.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "I am signed out all the time" | Session of 1 hour, or kept in the server's memory and lost at each deploy | 30 days unused, sessions in the database |
| "The link does not work" | The mail program opened it first, or it lived 5 minutes | Use it up on the button, 30 minutes, and a "Get a new link" on that page |
| "This address is already taken" at sign-up | Tells strangers who has an account | Always "Look at your mail". The mail to an owner says how to sign in |
| Password manager offers nothing | Fields without names it knows | `autocomplete="username"`, `current-password`, `new-password` |
| Somebody still sees my things after I changed the password | Old sessions live on, or a signed token (JWT) that nobody can call back | Sessions in a table, delete them at each change |
| Locked out by a stranger who guesses | Lock on the account alone | Count by address and account together. The mailed link always stays open |
| The phone jumps to a wrong field, letters too small | Inputs under 16 px, no `type="email"` | 16 px or more, `type="email"`, 48 px high |

## Look

- `node scripts/auth.mjs demo OUT` and your own copy of the tests are green.
- Two browsers: sign in on both, "Sign out on all devices" in one, reload the other. It must ask to sign in.
- `curl -i` the sign-in with a wrong password for a real and for a made-up address: same code, same text, about the same time.
- `curl` a changing route without a cookie: 401. With `Origin: https://evil.example`: 403.
- Search the database copy and the logs for the password and the token you just used: nothing.
- Pictures at 390 and 1280 pixels of: sign in, wrong password, too many tries, link sent, link over. The message stands above the fields, in words, the mail address is still in its field, nothing sideways.

Score out of 10. 10 is: all checks above pass, a password manager fills it in, one can do it with the keyboard alone, and a person who forgot the password is back in within 2 minutes without writing to you. Mend the weakest first, then look again.

## Works well with
`roles-and-teams` (what may this person do), `secrets-and-keys`, `forms-that-work`, `jobs-webhooks-and-emails` (the mails), `row-rules-and-supabase`, `errors-and-logs`, `security-best-practices`, `tests-that-matter`.

Tried with Node 22.24, PostgreSQL 16.16 (400 tries from 8 connections were all counted), Chromium at 390 and 1280 pixels, `better-auth` 1.7.32 with an SQLite database in memory (the marked lines, and its limit of tries kept in the database). Password numbers: OWASP's sheet, read December 2026.

Not tried: real mail, a live https address with the `__Host-` cookie, the Next.js piece in a running app, Supabase, Firebase and paid sign-in services.
