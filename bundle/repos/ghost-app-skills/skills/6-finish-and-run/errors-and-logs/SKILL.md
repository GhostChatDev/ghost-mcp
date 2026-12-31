---
name: errors-and-logs
description: "Know when your app breaks, for whom and why: kind error messages, clean logs, one number for each request, few alarms. Use when the app shows a white page or 'something went wrong', when somebody says 'it does not work' and nobody can see why, when logs hold emails or passwords, before the first launch, or when the live app is broken right now."
---

# Errors and logs

At the end people read a kind sentence with a number they can send you, and with that number you find the exact line in the log in a minute.
Nothing private is in the log, and an alarm rings only when somebody must act.

## Broken right now? The first ten minutes

1. **Try it yourself** as a normal person, on the phone too. Write down the time and what you see.
2. **Ask the log**, before any code: `node scripts/look.mjs look app.log 60`. It says what broke, since when, since which version, and for how many people.
3. **Did a version, a setting or a key change just before?** Then go back first (`deploy-and-go-back`) and search afterwards. Going back takes two minutes, searching can take hours.
4. **Nothing changed?** Look at what lies around the app: the database (full, too many connections), the payment, mail and AI companies' status pages, the disk, the certificate.
5. **Tell people** in one sentence what does not work and when you write again. Then mend: `diagnosing-bugs`.
6. Next day, half a page: what happened, how long, why nobody saw it earlier, the one test or alarm that would have. No names, no blame.

## Do it

1. **Two kinds of errors, two ways.**
   | | The person can mend it | We must mend it |
   |---|---|---|
   | Example | the day is written wrong, the tool is gone, not signed in | a crash, the database is away |
   | Answer | 400, 401, 403, 404, 409, 422 | 500, 502, 503 |
   | The person reads | what is wrong and what to do, beside the field | "This is our mistake, not yours. Please try again in a minute." and a number |
   | In the log | one normal line | `error`, with the place in the code |
   | Alarm | no | yes, when there are many |
2. **Words for people.** What happened, what to do now, is my work safe. Never: a stack, SQL, a code alone, "Oops", "invalid input". Keep what they typed.
3. **Copy `scripts/logger.mjs`** into the project, without its demo part. It has no packages. One wrapper does the rest:
   ```js
   import { createServer } from "node:http";
   import { createLogger, withRequest, note, ForPerson, stopOnUnknown } from "./logger.mjs";

   const log = createLogger({ base: { version: process.env.APP_VERSION } });
   stopOnUnknown(log);
   createServer(withRequest(log, async (req, res) => {
     const me = await whoIs(req);
     note({ userId: me.id });                                  // now on every later line of this request
     if (days > 30) throw new ForPerson(422, "You can borrow a tool for 30 days at most.");
     const loan = await borrow(me, toolId, days);
     log.info("loan made", { loanId: loan.id, days });         // what happened, as fields
     res.end(JSON.stringify(loan));
   })).listen(3000);
   ```
   Does the project have a logger already (pino, winston)? Keep it. Take over the list of hidden fields, the number and the two kinds.
   With Next.js: the four files in [references/next.md](references/next.md).
4. **One number for each request.** `R4JC-UUXD`: eight signs that can be read out on the phone. It is on every line, in the header `x-request-id`, and on the
   error page. Give it to jobs too (`{ requestId }` in the job), so the mail that failed at night leads back to the click.
5. **One line, one thing, as JSON.** Always `time` (UTC), `level`, `what`, `version`, `requestId`. `what` is a fixed short text; the changing parts are fields.
   Log: one line for each request (method, path, status, ms), crashes with their first cause, and the 5 to 10 things that make up the business: `loan made`,
   `payment done`, `mail sent`. Not: every function call, whole bodies.
6. **Nothing private.** Never in a log: passwords, tokens, cookies, keys, emails, names, phone numbers, addresses, card numbers, what people wrote, anything about
   health. The person's id is enough. The logger hides fields by name and patterns inside texts, but that is the net below you, not a permission: do not hand
   private things in, and add the private words of your own app to `HIDE`. Links with a key in the path (`/reset/...`) are hidden as well, when the key has 20 signs or more and is no UUID. For others set `req.route = "/reset/:key"`.
7. **Keep 14 to 30 days**, then let them be deleted by the host's setting. Only those who mend the app may read them. Say it in the privacy page.
8. **Write to the standard output**, not to files of your own. The host collects it. On one small server: `journalctl -u shed -o cat --since -2h`.
9. **Few alarms.** Each one says what to do. Two that ring for nothing in a row are changed or deleted the same day.
   | Alarm | Rings when | First thing to do |
   |---|---|---|
   | Is it there? A check from outside, every minute, on `/health` and on the start page | 2 misses in a row | open it on a phone without wifi |
   | Many errors | 5 or more in 5 minutes, and over 2 % of requests | `look.mjs look` |
   | The main thing stopped | no `loan made` for 30 minutes at a time when there are usually ten | do it yourself as a person |
   | Work is waiting | the oldest job is older than 15 minutes | is the worker running? |
   | Slowly filling | disk over 85 %, certificate under 14 days, last good backup older than 26 hours | today, not at night |

   `node scripts/look.mjs alarm app.log "loan made"` knows lines 2 and 3 and a silent log, and ends with 1. Let a timer run it and send a message when it does.
   The check from outside must run somewhere else than the app. Change the numbers at the top of `look.mjs` to fit how many people you have.
10. **`/health` tells the truth.** It asks the database `select 1` with 2 seconds at most, and says 200 with the version, or 503. No keys, no addresses in it.
11. **The browser breaks too.** Catch `error` and `unhandledrejection`, send at most 5 per page to your own server (example in the reference).
    A service such as Sentry does this and more: free to start, check the price page. Turn on its hiding of private data, and name it in the privacy page.

Try both scripts:
```bash
node scripts/logger.mjs demo /tmp/log      # a server, 26 requests, app.log, error-page.html, nine checks
node scripts/look.mjs demo /tmp/look       # two hours of lines with a bad version in them
node scripts/look.mjs one /tmp/log/app.log R4JC-UUXD     # everything about one number (take one from the file)
```

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "Something went wrong", again and again | One text for all errors | Two kinds (step 1); say what to do |
| "It did not work yesterday" and nobody finds it | No number, no version, no time | Number on the page and in each line |
| A white page | An error while the page was drawn, no error page | `error.tsx` or the same in your framework; test it by throwing on purpose |
| The phone rings all night, then nobody looks any more | Alarms for mistakes of people and robots (404, 401) | Only 5xx, only many, only with a first step |
| The app is "up" but nobody can order | Only `/health` is watched | Watch the main thing: `loan made` |
| Passwords or emails in the log | Whole bodies and headers were written | Delete those logs, change the keys that were in them, fix the line, tell who must be told |
| An error is swallowed: `catch {}` | Somebody wanted quiet | Log it, or say in a comment why it does not matter |
| The app runs on, half broken, after a crash | `uncaughtException` was caught and ignored | Write it down and stop; the host starts it again |

## Look

1. Throw on purpose in a page, in a server route and in the browser. Read what the person sees at 390 and 1280 pixels: kind sentence, two ways on, the number,
   no code, nothing cut off.
2. Take that number and find the line with `look.mjs one`. Under a minute, or it is not done.
3. Sign up with `leak-test@example.com` and the password `Leak-Test-9`, reset the password, pay with a test card. Search the log for `leak-test` and `Leak-Test`: nothing may be found.
4. Stop the database for a minute: `/health` says 503, the alarm comes, the page is kind. Start it: everything goes on without a restart.

Score out of 10. 10 is: all four pass, every alarm has a first step, and the last real error was found by you before a person wrote. Take 4 points off for anything
private in the log, 3 for a white page, 2 for a number that leads nowhere. Mend the lowest first, then look again.

## Works well with

`deploy-and-go-back` (going back is the first medicine), `diagnosing-bugs`, `jobs-webhooks-and-emails`, `forms-that-work` (words beside the field),
`secrets-and-keys`, `backups-and-restore`, `tests-that-matter`.

Tried here: Node 22.24, both scripts, the error page in Chromium at 390 and 1280 pixels, and the files for Next.js 16.5.3 (page, route and browser error in a production build).

Not tried: Sentry, a real alarm sent to a phone, the timer on a server, `global-error.tsx`.
