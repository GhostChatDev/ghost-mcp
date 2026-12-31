---
name: secrets-and-keys
description: "Keep API keys, passwords and tokens of an app safe: where they live, which may be in the page, how to change them. Use when adding a service that needs a key, setting up .env, putting an app online, or when a key was pasted in a chat, pushed to GitHub or leaked. Has a finder that shows only the place of a likely key, never its value."
---

# Secrets and keys

At the end every key is in one right place, the app says at the start which one is missing, and you can change any key in minutes.
No key is in the code, in the page, in the logs or in a chat.

## Do it

1. **Sort them.** Ask: "What can a stranger do with it?"

| Kind | Examples | Where |
|---|---|---|
| Public | app address, Stripe `pk_...`, Supabase publishable key, map key locked to your address | may be in the page, with a name like `NEXT_PUBLIC_...` |
| Secret | database address, `sk_...`, `whsec_...`, Supabase secret or `service_role`, mail and AI keys, session secret | only at the server |

   A Supabase publishable key is safe in the page only while the row rules are on, see `row-rules-and-supabase`. An AI key is always secret: the page asks your server, your server asks the AI.

2. **Put each where it belongs.**
   - Your machine: `.env` (or `.env.local` with Next.js), with test keys only. In `.gitignore` **before** the first key goes in: a line `.env*` and a line `!.env.example`.
   - Online: the settings of your host, separate for trying out and for live. Tests in the cloud: the secrets of the repository.
   - In the repository: only `.env.example` with names and no values.
   - The agent never asks for a key in the chat and never opens `.env` to print it. It says: "Put it into `.env` in the line `STRIPE_SECRET_KEY=`, then say done", and checks with step 3.

3. **Check them once at the start, by name.** `scripts/env.mjs` has a list of rules. It stops with all problems at once: missing, wrong shape, test key in production, live key on your machine, secret under an open name. Printing the settings shows `(hidden)`.

```js
import { loadEnv, RULES } from "./env.mjs";       // server only, imported once
export const env = loadEnv(RULES);                // everywhere else: env.DATABASE_URL, never process.env
```

```bash
node scripts/env.mjs demo /tmp/env               # also writes .env.example from the rules
node --env-file=.env server.mjs                  # plain Node 22 reads the file itself, no package needed
```

4. **Look for lost ones**, before the first push and before going online:

```bash
node scripts/find-secrets.mjs .                  # files as they are now
node scripts/find-secrets.mjs . --history        # also all that was ever in git: deleting a line does not delete it there
```

   Each line is `file:line:column  kind`. It never shows the value, so its output may be in a chat or a log. A false alarm gets `secret-ok: why` on its line. In a cloud check run it on each pull request. On GitHub also turn on secret scanning and push protection if your plan has it.

5. **Look at what the browser gets.** Build the app, then search the built files: `node scripts/find-secrets.mjs .next/static` (or `dist`). A name that starts with `NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_` or `REACT_APP_` is copied into the page at build time and readable by all. An app on a phone can be taken apart: no secret in it either.

6. **Keep them out of the logs.** Never log whole requests, headers, settings or errors of a service client. Log names and numbers of your own. A key belongs in a header, not in an address: addresses are logged everywhere.

7. **Ask for the small key.** Only the rights that are needed, one key for each app and place, with an end date if there is one. The app's database user is not the owner of the database. In Stripe use a restricted key (`rk_...`).

8. **Make changing easy.** Once a year, and at once when somebody with access leaves.
   - Key of another service: make the second one, put it in the host's settings, deploy, see one request work, then end the old one. Never the other way round.
   - Key of your own (signed links, locked tokens): `scripts/key-ring.mjs`. The new key goes first and writes, the old one still reads. Lock the old rows again, then take the old one out.

```bash
node scripts/key-ring.mjs demo /tmp/ring         # shows the four steps
```

   - Tokens that customers give you (their shop, their mail) lie locked in the database: `ring.lock(token, "team:42:mail")`. The second text ties it to its row, so it does not open in another.

## When one leaked

Pushed, pasted, in a picture, in a log: treat it as taken. Do this in this order. Tell the owner first if live customers may notice, and never repeat the value while you talk about it.

1. **End it at the service now** ("roll", "revoke", "delete"). This is what helps. Deleting the commit does not: robots read public pushes within minutes. If it is your live key and ending it stops the shop, make the new one first, deploy, end the old one, all within the hour.
2. **Look what was done with it**: the service's log of requests, new users, new keys, payouts, bills. Set the time from the leak to the end.
3. **Change what it opened.** A database address: new password, look at the connections, think about which people's data could be read. If personal data was readable, ask a lawyer or the privacy person the same day, some rules count in hours.
4. **Clean up last**: take it out of the code, run step 4 with `--history`. Rewriting git history changes it for everybody, so do it only after a yes of the owner and only once the key is dead.
5. **Close the way it got out** and write three lines: what, when, what is different now.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| A bill of the AI service for thousands | Key in the page | Call through your server, sign-in and a limit for each person, end the key |
| Works here, "undefined" online | Name missing at the host | `loadEnv` stops the deploy and names it |
| Real customers got the mails of a test | Live keys on somebody's machine | Rule "live only in production" |
| Everybody is signed out after a key change | One key, changed at once | Key ring: new writes, old reads |
| The key is out of the code, still misused | It is in the git history | End it at the service |
| Nobody dares to change a key | Nobody knows where it is used | One list: name, service, who can make it, where it is set, last changed |

## Look

- `find-secrets.mjs .` and `--history` say "Nothing found", and you have looked at each `secret-ok`.
- Take one line out of `.env`: the app must stop at once and name it, without any value.
- Browser tools, Network and Sources, at 390 and 1280 pixels: search for `sk_`, `whsec_`, `service_role` and `postgres://`. Nothing.
- Change one key of a try-out service from beginning to end, with a clock. Aim: under 15 minutes and no failed request.

Score out of 10. 10 is: nothing found in files, history and built page, separate keys for each place, a list with owners, and a change that was really tried. Mend the weakest first, then look again.

## Works well with
`project-setup`, `deploy-and-go-back`, `errors-and-logs`, `payments-with-stripe`, `ai-features-in-apps`, `row-rules-and-supabase`, `security-best-practices`, `code-review`.

Tried with Node 22.24 and git: eleven made-up keys found, one of them in a built page of 50,000 letters in one line, two more in the history of a small repository after they were deleted, and two false alarms in the 1.7.32 files of `better-auth`. The finder knows common kinds only and can miss some: for a big or old project also run a well-known scanner such as gitleaks.

Not tried: ending a real key at a real service, GitHub's own scanning, a history of more than a few commits.
