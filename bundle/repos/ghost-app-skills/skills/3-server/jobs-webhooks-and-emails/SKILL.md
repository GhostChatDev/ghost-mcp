---
name: jobs-webhooks-and-emails
description: "Does slow or later work safely: a queue, tries again after errors, webhooks only once, emails that arrive, daily jobs. Use when somebody says 'the button takes 30 seconds', 'do it in the background', 'send an email', 'mails land in spam', 'the customer got it twice', 'receive a webhook', 'every morning at 8', 'cron', 'reminder', or when a payment, video or AI step must not get lost."
---
# Jobs, webhooks and emails

At the end the page answers at once and the slow work happens behind it. Nothing gets lost when a server dies, messages from other
services count once, and emails arrive and look right. All of it runs on the PostgreSQL you already have, no new service.

## Do it

1. **What becomes a job.** Everything over about 1 second, everything that calls another service (email, payment, AI, video), everything that must happen later.
   The page gets 202 and shows "working on it", then asks for the state every 2 seconds, later every 10.
2. **Put the queue into the database.** `scripts/queue.sql` goes into a migration. Add the job in the **same transaction** as the change:
   ```sql
   begin;
   insert into loans (tool_id, borrower_id) values ($1, $2) returning id;
   select add_job('send-email', jsonb_build_object('mail', 'loan-made', 'loan_id', $1::uuid));  -- the id that came back
   commit;
   ```
   Then there is never a loan without its email, or an email about a loan that was taken back. The payload holds ids, no passwords, no whole texts:
   the job reads the newest state when it runs.
3. **How workers share it.** `claim_jobs` takes rows with `for update skip locked`: a second worker doesn't wait for a taken row, it takes the next one. The claim
   is saved at once with a lease of 60 seconds, so no transaction stays open while the work runs. A worker says "still here" every 20 seconds.
   If it dies, the lease runs out and another one takes the job. The dead one's late "done" does not count, because its lease number is old.
4. **Run a worker** beside the web server (its own process, so a heavy job never slows a page):
   ```js
   import pg from "pg"; import { runWorker, GiveUp } from "./worker.mjs";
   const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 6 }); pool.on("error", console.error);
   const worker = runWorker({
     query: async (text, params) => (await pool.query(text, params)).rows, together: 4,
     handlers: { "send-email": async ({ mail, loan_id }, { signal, job }) => { /* throw = try again, throw new GiveUp("...") = never again */ } },
   });
   process.once("SIGTERM", async () => { await worker.stop(); await pool.end(); });
   ```
   No place for a long-running process (serverless)? Let the host's cron call a route each minute with a secret header (compare it with `timingSafeEqual`, and refuse all if the setting is empty); it claims up to 10 jobs and stops before its time limit.
   Want a ready package instead? `pg-boss` and `graphile-worker` do the same on PostgreSQL.
5. **Every job may run twice.** The machine can die after the work and before the note. We killed one of 3 workers in the middle of 3000 jobs: none was lost, 3 were done twice.
   So the handler looks first (`where emailed_at is null`), or gives `job.id` on as idempotency key to the service it calls.
6. **Try again, but slower.** After an error it waits about 20 s, 40 s, 80 s and so on, with a random part, at most 6 tries. Wrong input or an address that does not exist: `GiveUp`,
   trying helps nobody. After the last try the state is `failed` and somebody must hear of it (`errors-and-logs`). Watch one number: the age of the oldest waiting job.
   Over 5 minutes is an alarm. The queries for this, for cleaning up and for "try again" stand at the end of `queue.sql`.
7. **Webhooks that come in.** Five rules, all in `scripts/webhook.mjs`:
   - Check the signature over the **bytes as they came**, before `JSON.parse`. One added blank and it is wrong. In Next.js: `await request.text()`.
   - Refuse what is older than 5 minutes, so nobody can catch one and send it again next week. Compare with `timingSafeEqual`.
   - Save id and job in one step, `take_event(...)`: the same one four times at once made one job here.
   - Answer 200 at once, also for a double one. Do no work in the request, many senders wait only seconds. Database away: 500, they send it again.
   - They come in any order. "Paid" may come before "made". Use it as a hint, and ask the service for the state of now.

   Services with their own headers (Stripe, GitHub): the check from their package, all else the same. See `payments-with-stripe`.
8. **Webhooks you send:** `sign(body, secret)`, one secret for each receiver, a job for each message with the same id at every try, 10 s limit, no redirects. The address comes from a
   stranger: only `https`, and never into your own network (127.x, 10.x, 172.16 to 172.31.x, 192.168.x, 169.254.x, 0.0.0.0, `::1`, `fc00::/7`, `fe80::/10`, and IPv4 written as `::ffff:...`), checked on the address you really connect to, not on the name before.
9. **Emails that arrive.** Sending from your own machine ends in spam, take a service. Then:
   - Use a subdomain, `mail.example.com`, and set the DNS lines the service shows you: SPF, DKIM, and DMARC yourself:
     `_dmarc.example.com TXT "v=DMARC1; p=none; rua=mailto:dmarc@example.com"`. Read the reports for 2 weeks, then `p=quarantine`. Look: `dig +short TXT _dmarc.example.com`.
   - Two kinds, two subdomains: what people need (receipt, password, reminder) and news. News only after a yes, with one click to stop (`List-Unsubscribe` and `List-Unsubscribe-Post`).
     If people mark news as spam, the receipts still arrive.
   - `scripts/email.mjs` makes HTML and plain text from the same words, keeps names with HTML in them harmless and stops line breaks in the subject. No pictures needed to understand it.
   - The service tells you by webhook: "does not exist" or "marked as spam". Never write to that address again.
   - A link in an email opens a **page** with a button. It does nothing by itself, because mail scanners open links before people do. A sign-in link works once and 15 minutes.
   - While building, send to a program that only shows mails (Mailpit), never to real people. Outside of production allow only your own addresses.
10. **Every day at 8.** A plain cron runs in UTC, runs twice with two servers, and skips when the machine is just starting. Instead ask every 10 minutes, with the cron of your host, `pg_cron` or the worker:
    ```sql
    select add_job('daily-report', p_unique_key => 'daily-report:' || (now() at time zone 'Europe/Madrid')::date)
    where (now() at time zone 'Europe/Madrid')::time >= '08:00';
    ```
    The unique key makes it once a day, summer time takes care of itself, and a missed hour is made up. A reminder for one moment: `p_run_at`. Read the row again when it runs, maybe it is not
    wanted any more.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| the page hangs, then "timeout", then it was done after all | slow work inside the request | step 1 |
| two emails, two charges | tried again without looking | step 5 |
| no email, no error | the job was added after the commit and got lost, or nobody looks at `failed` | steps 2 and 6 |
| webhook "wrong signature", but the secret is right | the framework had parsed the body already | raw text, step 7 |
| mails in spam | no DKIM or DMARC, news and receipts from one address | step 9 |
| everything stops because of one job | it kills the worker each time and comes back first | tries count at the claim, `max_tries` ends it |
| the queue gets slow after months | millions of done rows | clean up daily; the index holds only the ready ones |

## Look

1. `node scripts/worker.mjs demo out/queue` starts a PostgreSQL of its own and makes 12 checks (7 seconds here; needs the PostgreSQL programs, `PG_BIN` says where). Then `webhook.mjs demo out/hook`
   and `email.mjs demo out/mail`. All three end with `OK`.
2. In your app: add 100 jobs, `kill -9` the worker in the middle, start it again. Count results: 100, and no person got two.
3. Send the same signed webhook 5 times at once with a small script: 5 times 200, one job. Change one letter: 400. Stop the database: 500.
4. Open `mail.html` at 390 and 1280 pixels, dark and light, and `mail.txt`. Then send one to a Gmail, an Outlook and an Apple address: in the inbox, and "show original" says pass for SPF, DKIM and DMARC.
5. The page while a job runs, at 390 and 1280: it says what happens, it survives a reload, and `failed` shows a sentence and a button.

Score out of 10, 2 points each: nothing lost; nothing twice; failed ones are seen; webhooks checked and once only; mails arrive and read well. 10 means points 2 to 5 were done.
Mend the weakest first, then look again.

## Works well with
`server-with-node`, `api-design`, `database-migrations`, `queries-and-indexes`, `payments-with-stripe`, `errors-and-logs`, `secrets-and-keys`, `ai-features-in-apps`, `row-rules-and-supabase`, `deploy-and-go-back`

Tried: Node 22.24 with PostgreSQL 16.16; `pg` 8.23.1 with 3 worker processes, 3000 jobs and one `kill -9`; signatures both ways against `standardwebhooks` 1.4.2; an email through `nodemailer` 11.4.0 into a test mail server;
the email page in Chromium at both widths. Not tried: a real mail service, real inboxes, dark mode in mail programs, Mailpit, `pg_cron`, `pg-boss`, `graphile-worker`, serverless cron, sending webhooks to strangers' addresses.
