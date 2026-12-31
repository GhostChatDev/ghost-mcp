---
name: forms-that-work
description: "Build forms people can finish: sign-up, booking, contact, checkout, long forms in steps, on phones and by keyboard. Use when someone says make a form, my form does not send, people give up, it was sent twice, it lost what I typed, the errors are confusing, or it must work with autofill and for blind people. Same rules in the browser and on the server, and tests that fill it in for real."
---

# Forms that work

At the end you have a form with clear messages at the right field, which keeps what was typed and saves once,
also after a double press or a lost connection. A browser fills it in for real and proves it.

## Do it

1. **Cut fields first.** For every field write down who reads it and what for. No reader: take it out. Can you ask it later, or work it out yourself? Then don't ask now. Say which fields may stay empty, in the label: "Phone (you can leave this empty)".
2. **See the example run**, then take over what you need:

   ```bash
   node scripts/form-server.mjs demo /tmp/form    # the server alone: good, bad, double, foreign requests
   node scripts/form-tests.mjs demo /tmp/form     # a real browser fills it in; report.txt and pictures (needs playwright)
   node scripts/form-server.mjs serve 3000        # try it yourself at http://localhost:3000
   ```

   The page is [references/form.html](references/form.html), the rules are [references/rules.mjs](references/rules.mjs).
3. **One file of rules, used on both sides.** A function takes the values and gives back `{ field: "what to do" }`. The page uses it to help. The server uses it to decide, because anybody can send a request without your page. In TypeScript a schema library such as Zod does the same job.
4. **Give every field its label, keyboard and name for autofill:**

   ```html
   <label for="email">Email</label>
   <p id="email-hint">We send the price here before we start.</p>
   <input id="email" name="email" type="email" autocomplete="email" aria-describedby="email-hint email-error">
   <p id="email-error"></p>
   ```

   | Asks for | `type` | `autocomplete` | also |
   |---|---|---|---|
   | Name | text | `name` | one field, no "first" and "last" unless you need them |
   | Email | `email` | `email` | `spellcheck="false"` |
   | Phone | `tel` | `tel` | take out spaces yourself |
   | Address, postcode | text | `street-address`, `postal-code` | letters in postcodes exist |
   | Code from a message | text | `one-time-code` | `inputmode="numeric"` |
   | Amount | text | `off` | `inputmode="decimal"`, allow comma and point |
   | New password | `password` | `new-password` | allow pasting, a button "Show" |
   | Password at sign-in | `password` | `current-password` | email field: `autocomplete="username"` |

   Use `type="number"` only for things you count, never for codes, cards or phone numbers. Up to about 5 choices: radio buttons in a `fieldset` with a `legend`. More: `select`. A placeholder is not a label: it is gone when you type.
5. **Tell mistakes at the field**, in words that say what to do: "Choose a day.", not "Invalid input". Put the text in the `-error` line, set `aria-invalid="true"`, move the focus to the first wrong field. Check when somebody *leaves* a field they filled in, not while they type and not on empty fields they only passed. Take the message away as soon as it is mended.
6. **Don't let a message move the button away.** When a message appears because the finger goes down on "Next", the button slides and the press is lost. The example holds messages back between `pointerdown` and `click`. The tests here found this; without that line they fail.
7. **Keep what was typed.** Write to `sessionStorage` on every `input` event, read it back at the start, remove it after success. Never keep passwords, card numbers or health facts there, and use nothing longer-lived on computers that people share.
8. **Save once.** The page carries a random key in a hidden field, made when the form opens. The table refuses a second row with that key:

   ```sql
   create table bookings (
     number     bigint generated always as identity primary key,
     form_key   text not null unique,      -- one form, one booking
     email      text not null,
     created_at timestamptz not null default now()
   );
   -- 1. save
   insert into bookings (form_key, email) values ($1, $2) on conflict (form_key) do nothing returning number;
   -- 2. no row came back? It was saved before. Answer with that one, as if nothing happened:
   select * from bookings where form_key = $1;
   ```

   Compare that row with what was sent now. Somebody whose answer got lost may have changed the day before pressing again. Other words: answer `409` and say what was really saved, never "all fine". When people are signed in, add `and user_id = $2`.

   Blocking the button while sending is nice, and not enough: Chromium itself sends a request again when a connection dies early.
9. **Say when sending fails**, and promise only what is true: "We could not send it. Your answers are still here. Press Send again: you will not get two bookings." Give up after 15 seconds (`AbortSignal.timeout(15000)`).
10. **On the server, in this order:** is it from our own website (`Origin` against `Host`, and `Origin: null` counts as foreign; plus `SameSite` cookies when people are signed in), is it small enough, who asks and may they, are the rules met. Then save. Answer `422` with `{ errors: { day: "This day has just filled up. Choose another one." } }`, or `201`. Print typed words back only as text, never as HTML.
11. **More than about 7 fields: steps.** 2 to 5 fields each, "Step 2 of 4", a last step that shows all answers with "Change". Each step has its own address (`#day`), so the browser's back button goes one step back. Going forward checks this step only. The focus goes to the new step's heading.
12. **Without JavaScript** the example is one long form that the server answers with a page. You get this nearly free with a real `<form method="post" action="...">`, and it saves people whose script has not loaded yet.

**In Next.js** (App Router): `<form action={save}>` with a server action and `useActionState`; the action runs the same rules, then checks the user. React 19 empties the fields after an action, also when it gave back errors. So give back the typed values and put them in `defaultValue`. With React Hook Form or another library the steps stay the same; read its page for your version.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "Something is wrong" and no idea where | One red box at the top | The message at the field, focus on the first one |
| Red while still typing the email | Checked at every letter | Check when leaving the field |
| All gone after a reload | Nothing was kept | Step 7 |
| Two bookings, two payments | No key | Step 8 |
| The iPhone zooms in and stays there | Letters under 16 px | `font-size` 16 px or more in fields |
| The browser fills in nothing | No `autocomplete`, no `name` | The table in step 4 |
| "Invalid phone number" for a good one | Spaces or +31 refused | Tidy first, then check, and check little |
| A button that stays gray, no reason | `disabled` until all is right | Leave it on, show what is missing on press |
| Nothing is read aloud at a mistake | Red color only | `aria-describedby`, `aria-invalid`, focus |

## Look

Copy `scripts/form-tests.mjs` and change the names to yours. Your own form must pass the same list: labels, mistakes, reload, back, server down, answer lost, double press, a fault only the server knows, keyboard only, 390 and 1280 pixels wide. The example has 29 checks in the browser and 14 against the server.

Then look at the pictures: is the message next to its field, does the page end in a clear "It is booked" with a number, is there a way out for people who can't (a phone number, a mail address)? Do it once by hand with the Tab key only. Fill it in once with a long name, `O'Brien-Ångström`, and an answer with `<b>` in it.

Points out of 10. **10**: a stranger with one hand on a phone finishes without a mistake that is your fault, and nothing is lost or doubled whatever you break. **7**: works, but a lost connection loses the text. **4**: works with a mouse and good luck. Mend the weakest thing first, then run the tests again.

## Works well with

`api-design` (answers and codes), `row-rules-and-supabase`, `sign-in-and-sessions` (passwords, codes), `payments-with-stripe` (cards go into Stripe's own fields), `file-uploads-and-storage` (pictures in a form), `tests-that-matter`, `mobile-native`, `break-ui`.

Tried with Node 22.24, Playwright 1.63 and Chromium 159 on Linux; the SQL with PostgreSQL 16.
Not tried: real autofill, a real screen reader, a real iPhone or Android phone, Safari and Firefox, and the lines about Next.js, Zod and React Hook Form.
