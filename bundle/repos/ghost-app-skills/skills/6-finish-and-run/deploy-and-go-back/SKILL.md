---
name: deploy-and-go-back
description: "Put an app online safely and be back at the old version in 2 minutes when it goes wrong. Use when somebody says 'publish it', 'put it live', 'deploy', 'connect my domain', 'the new version broke the site', 'roll back', or before the very first launch. Covers a hosted service, a container and one small server, checks, preview, database first, switches and a launch checklist."
---

# Deploy and go back

At the end every change goes the same short way to the live app, somebody watches it for 15 minutes, and going back is one command that you have tried before you need it.

## It is broken right now?

Go back first, search afterwards: hosted: choose the last good deployment (`vercel rollback <deployment>`), container: start the older image, small server:
`node scripts/release.mjs back /srv/shed`. Only the code goes back, never the database. Then try the main thing as a person, tell people, and look with `errors-and-logs`.

## Do it

1. **Choose the place.** An app of the usual kind: a hosted service, free to start, check the price page. Needs its own programs or many servers: a container.
   Wants one fixed price and somebody who looks after it: one small server. Files for all three: [references/three-places.md](references/three-places.md).
   Read the project first: `Dockerfile`, `vercel.json`, `.github/workflows`, and the notes of whoever did it before. Do not build a second way beside the first.
2. **Checks before.** A machine runs them for each pull request, under 5 minutes, and a red one cannot go in: install from the lock file (`npm ci`), lint, types, tests with
   a real database, build. A ready workflow is in the reference.
3. **A preview** with an address of its own, its own database with made-up data, and the payment company's test keys. Look at it at 390 and 1280 pixels and do the
   main thing once. Search engines must not list it: `node scripts/launch-check.mjs https://preview.example --preview`.
4. **Name each version** by its commit (`git rev-parse --short HEAD`). `/health` and every log line say it. Without that nobody knows what is running.
5. **The database first, and only steps the old code can live with.** During the change both versions run, and you may go back.
   | Version | Database step | Code |
   |---|---|---|
   | 1 | add the new column, empty allowed | writes the old and the new one, reads the old |
   | 2 | fill the old rows, in parts of about 1,000 | reads the new one |
   | 3, a week later | take the old column away, after a yes and a fresh backup | knows only the new one |

   Never rename or delete in the same version as the code that needs it. How: `database-migrations`.
6. **Bring it and turn it on are two things.** Risky parts go live switched off, then for you, for 10 of 100 people, for all. Turning off takes seconds and no new version:
   ```js
   import { createHash } from "node:crypto";
   /** flag: { name, percent, people } from a table, read again every 30 seconds. The same person always gets the same answer. */
   export const isOn = (flag, userId) => Boolean(flag) && (flag.people.includes(userId)
     || createHash("sha256").update(`${flag.name}:${userId}`).digest().readUInt32BE(0) % 100 < flag.percent);
   ```
   A switch only hides: the server still checks rights. When a part is on for everybody for two weeks, take the switch out of the code.
7. **Ask before the live step.** Say in three lines what changes, what the database step does and how to go back, and wait for the person's yes. Best on a weekday
   morning, never just before you leave.
8. **Stop kindly.** On `SIGTERM` take no new requests, finish the open ones, 10 seconds at most:
   ```js
   process.on("SIGTERM", () => { server.close(() => process.exit(0)); setInterval(() => server.closeIdleConnections(), 100); setTimeout(() => process.exit(1), 10_000); });
   ```
   The repeated `closeIdleConnections` matters: a browser keeps its connection open after the answer, and without it the old version hangs on for 5 more seconds.
9. **Watch for 15 minutes.** `/health` says the new version. Do the main thing as a person. Compare failed requests and speed with the hour before
   (`look.mjs` in `errors-and-logs` shows them by version). Decide before you start: over 2 % failed, or the main thing does not work, means go back at once.
10. **Practise going back** on a quiet day, with a watch. Longer than 2 minutes, or a password nobody finds: mend that now.

On one small server the script does steps 4, 5 and the way back:
```bash
node scripts/release.mjs demo /tmp/rel                        # tries everything below with a tiny app
node scripts/release.mjs ship /srv/shed ./built 3f9c2a1       # copy, check, database step, switch, restart, ask /health
node scripts/release.mjs back /srv/shed                       # the version before
```
When `/health` does not say the new version within 30 seconds, it puts the old one back by itself and ends with an error. In the demo the way back took under 1 second.
On the server copy `release.mjs` beside the app; it needs only Node.

## First launch

Let the script look first: `node scripts/launch-check.mjs https://shed.example`. It checks https, the 404 page, titles, the icon, the sharing picture, secret files,
safety headers, dead links and left over words. Then by hand:

- [ ] **Domain.** The day before, set the time of the old records (TTL) to 300 seconds. Enter exactly the records the host shows: usually an A record for `shed.example` and a
      CNAME for `www`. Do not touch MX and TXT records: they carry the mail. One address is the real one, the other leads to it for good (308).
      Then look from outside: `dig +short shed.example`. It can take from minutes to a day. The certificate comes by itself afterwards.
- [ ] The domain and the host belong to the owner's account, both with two-step sign-in, and renew by themselves.
- [ ] The live keys are in the host's settings, and only there. The test keys are gone from live. The address in sign-in, payment and mail settings is the new one.
- [ ] Sign up with a new address on a phone without wifi. The mail arrives, not in spam. Reset the password. Pay a real small amount and give it back.
- [ ] A backup was made and restored once: `backups-and-restore`.
- [ ] The check from outside and the alarm for many errors are on, and one alarm was seen on the phone: `errors-and-logs`.
- [ ] Privacy page, imprint where the law asks for it, a mail address that somebody reads.
- [ ] Made-up people, test orders and the first admin's simple password are gone. Deleting: only after a yes.
- [ ] Going back was tried.
- [ ] A cost limit or a warning is set at the host, the database and the AI company.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "Works for me", broken live | Another version of Node, a key is missing, a file name with other capitals | Same version everywhere (`engines`, image), check all needed settings at the start and stop with their names |
| Going back made it worse | The new version had already changed the database for good | Step 5: only steps the old code can live with |
| A minute of errors at each new version | The app stops at once, or gets requests before it is ready | Steps 8 and `/health`; let the front server wait (reference) |
| People see the old page or a broken half | Old page, new files | File names with a hash, HTML with `cache-control: no-cache`; keep the old files for a day |
| The mail stopped after the domain change | MX or TXT records were lost | Copy all records before you change anything |
| The preview is in the search results | It may be listed | `x-robots-tag: noindex` on every preview |
| Friday evening, nobody there | No rule | Step 7 |
| Nobody knows what is live | Only "latest" | The commit in `/health` and in the image's name |

## Look

1. `/health` before and after: another version, status 200. Ask it 5 times a second during the change and count what fails: none is a 10, a second of misses is a 7 for a small app.
2. Bring a version that crashes on purpose to the preview or a second server. The old one must stay or come back by itself.
3. Go back with a watch: under 2 minutes, and the main thing works.
4. `launch-check.mjs` ends with `Ready`. Look at the live page at 390 and 1280 pixels, and at the link in a chat: title, picture.

Score out of 10. 10 is: all four pass, somebody else did it with only this page, and nobody noticed the change. Take 4 points off when going back was never tried, 3 for a
database step the old code cannot live with, 2 when the version is not shown. Mend the lowest first, then look again.

## Works well with

`tests-that-matter`, `database-migrations`, `errors-and-logs`, `backups-and-restore`, `secrets-and-keys`, `search-and-sharing`, `fast-pages`, `project-setup`.

Tried here: Node 22.24, `release.mjs` with a stand-in for systemd, `launch-check.mjs` with two sites on this computer and one with https and redirects, the switch with 20,000 numbers.

Not tried: a real domain, a deployment at a hosted service, building the image, a real server with systemd and Caddy.
