---
name: payments-with-stripe
description: "Take money in an app or shop with Stripe: one payment or a monthly plan, trial, cancel, refund. Use when somebody wants to sell, charge, add subscriptions or a paid plan, or when people paid and got nothing, were charged twice, or still have access after cancelling. Has a tested webhook with a table of every state, database tables, and test cards."
---

# Payments with Stripe

At the end people pay on Stripe's own page, your server hears about it once and surely, and each state of a plan has one clear meaning.
No card number touches your app, and no price comes from the browser.

## Do it

1. **Get answers and a yes first.** Ask the owner: what is sold, price and currency, once or monthly, trial or not and with a card or without, what happens when a payment fails, refund rule. Everything below is built and tried in a sandbox with test keys. Going live, changing a price and every real refund wait for a clear yes from the owner.

2. **Know the way of the money.**
   - The page sends "pro" to your server. The server looks up the price, asks Stripe for a payment page and sends the person there.
   - Stripe takes the money and sends the person back to `/billing/thanks`. This page only says "Thank you, one moment": anybody can open it, and some people close the window before.
   - Stripe calls your webhook. **Only this** opens the plan or sends the goods.

3. **See it run**, without an account:

```bash
node scripts/webhook.mjs demo /tmp/pay       # 20 checks with real requests on this machine, writes billing.html
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/payments.sql    # a try-out database, not the live one
```

4. **Start a payment.** Typed against `stripe` 23.4.0:

```ts
import Stripe from "stripe";
const stripe = new Stripe(env.STRIPE_SECRET_KEY);             // a restricted key, server only

export async function startPlan(team: { id: string; customer: string | null; hadTrial: boolean }, plan: string) {
  // before this: must(me, "bill.change", team), and if the team has a live plan already, send them to the portal (step 7)
  const session = await stripe.checkout.sessions.create({
    mode: "subscription",                                     // "payment" for one payment
    line_items: [{ price: priceFor(plan), quantity: 1 }],     // throws for a plan that is not in your list
    ...(team.customer ? { customer: team.customer } : {}),    // the same customer each time, not a new one
    client_reference_id: team.id,                             // only to find it in the dashboard
    subscription_data: {
      metadata: { team_id: team.id },                         // so the webhook knows whose it is
      ...(team.hadTrial ? {} : { trial_period_days: 14, trial_settings: { end_behavior: { missing_payment_method: "cancel" as const } } }),
    },
    payment_method_collection: team.hadTrial ? "always" : "if_required",
    success_url: `${env.APP_URL}/billing/thanks`,
    cancel_url: `${env.APP_URL}/billing`,
  });
  return session.url!;                                        // redirect there with 303
}
```

   Prices are made in Stripe's dashboard, their ids are settings (`STRIPE_PRICE_PRO`). For one payment put your order's id into `metadata: { order_id }` and save the order, with its amount, before you send the person away. Don't trust `client_reference_id` for this: with a payment link anybody can write it into the address, and pay 1 for an order of 1000. Don't write down kinds of payment in the code: choose them in the dashboard. (`payment_method_types` is gone from this call since version 23.)

5. **Listen.** One route, and the body as text exactly as it came:

```ts
export async function POST(req: Request) {                    // Next.js: app/api/stripe/webhook/route.ts
  const body = await req.text();                              // never req.json(): the signature is on the letters
  let event: Stripe.Event;
  try { event = stripe.webhooks.constructEvent(body, req.headers.get("stripe-signature") ?? "", env.STRIPE_WEBHOOK_SECRET); }
  catch { return new Response("not accepted", { status: 400 }); }
  try { return new Response(await handle(event)); }
  catch { console.error("webhook failed", event.type, event.id); return new Response("try again", { status: 500 }); }
}
```

   `handle` is in `scripts/webhook.mjs`. Its four rules:
   - **Once only.** The event's id goes into a table in the same transaction as the work. Seen before: answer 200 and do nothing. Error: roll back all, answer 500, and it comes again.
   - **Any order.** Messages can overtake each other. Take only the id from the message and ask Stripe for the subscription as it is now, one at a time for each subscription. This holds a transaction open while Stripe answers: fine for hundreds of payments a day. With more, only save the event and let a job do it (`take_event` in `jobs-webhooks-and-emails`).
   - **Paid means paid.** `checkout.session.completed` can arrive with `payment_status: "unpaid"` for bank payments. The goods go out at `paid` (or `no_payment_required`), perhaps with `checkout.session.async_payment_succeeded` days later. Mark the order paid in one step and deliver only if that step changed something.
   - **Same world.** `livemode` must be what this server is.

   Switch on only what you use: `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `customer.subscription.created`, `.updated`, `.deleted`, `.paused`, `.resumed`, `.trial_will_end`, `invoice.payment_failed`, `charge.refunded`, `charge.dispute.created`. This route is open: no sign-in and no `Origin` check in front of it, the signature guards it. Answer fast, slow work goes into a job.

6. **One table says what a state means** (`STATES` in the script, `has_plan` in the SQL). Nothing else in the app reads `status`.

| State | Access | What the person reads and can press |
|---|---|---|
| `trialing` | yes | Your trial runs until 7 January |
| `active` | yes | Next payment on ..., or "Ends on ..." when cancelled for later |
| `past_due` | yes, 7 days | The last payment did not work. **Update card** |
| `unpaid` | no | Stopped because a payment is open. **Pay now** |
| `paused` | no | Add a card to go on. **Add a card** |
| `canceled` | no | Has ended, you can still look at and export your data. **Choose a plan** |
| `incomplete` | no | The first payment is not finished. **Finish the payment** |
| `incomplete_expired` | no | Not finished within 23 hours, nothing was charged. **Try again** |
| a new one | no | and a message to you |

   No access never means deleted: keep the data at least 30 days and say so.

7. **Cancel, change card, bills**: let Stripe's portal do it. Switch it on in the dashboard, then:

```ts
export async function openPortal(customer: string) {          // after must(me, "bill.change", team). customer from YOUR row, never from the page
  return (await stripe.billingPortal.sessions.create({ customer, return_url: `${env.APP_URL}/billing` })).url;
}
export async function cancelLater(subscription: string) {      // the same: must first, id from your row. Ends when the paid time is over
  await stripe.subscriptions.update(subscription, { cancel_at: "min_period_end" });
}
```

   Cancelling must be as easy as buying: two clicks, no phone call. Read both `cancel_at` and `cancel_at_period_end`, `toRow` does. The end of the paid time is at `items.data[0].current_period_end`.

8. **Trials.** One for each team, for ever: a row in `trials`, written when the webhook sees the first subscription. Two open windows could still get two plans: keep the id of the open checkout in the team's row and end it with `stripe.checkout.sessions.expire(id)` before you make another. Say before the click: how long, what it costs after, on which day, how to stop. A mail three days before the end (`customer.subscription.trial_will_end`).

9. **Refunds.** Only owners of the shop, only after a yes, with a key so that a double click pays back once. In the first months do it by hand in the dashboard.

```ts
export async function refund(order: { id: string; paymentIntent: string }, cents: number) {
  return stripe.refunds.create({ payment_intent: order.paymentIntent, amount: cents }, { idempotencyKey: `refund-${order.id}-${cents}` });
}
```

   A refund does not end a plan, and ending a plan does not refund. Decide for each what happens with the other and write it on the page. A dispute (`charge.dispute.created`) has a last day for your answer: send yourself a mail at once.

10. **Ask an expert** (tax adviser, and a lawyer for the terms) before live: which sales tax or VAT in which country, what must stand on the bill, price with or without tax, the right to go back on a purchase, a duty to show a cancel button. Stripe can add tax (`automatic_tax: { enabled: true }`) once you have set it up, or in some cases be the seller itself (Managed Payments). Which fits is the expert's answer, not the agent's.

11. **Phones.** Digital goods inside an iPhone or Android app may have to go through the store's own payment. Look at the store's rules first, see `app-for-android-and-iphone`.

Another provider (Paddle, Lemon Squeezy, Mollie, Adyen): the same shape, their names. Their page, your price list, signed message, once only, ask for the state of now.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| Paid, but nothing opened | Opened on the thank-you page, which was never reached, or the webhook answered 400 | Webhook opens it. Look at the failed deliveries in the dashboard |
| Every signature is wrong | Body was parsed before, or the secret of another endpoint. The one from `stripe listen` is a third one | Raw text, the right `whsec_` for each place |
| Two mails, two deliveries | Event came twice, or two events for one order | Event table and `mark_paid` |
| Charged twice a month | A second plan bought from a second window | Check for a live plan first, portal for changes |
| Bought for 1 cent | The amount came from the page | `priceFor(plan)` at the server |
| Cancelled, lost access at once | `deleted` and "cancelled for later" mixed up | `endsAt` shows the end, access until then |
| Live data in the test database | One key for both | Two sets of settings, `livemode` check |

## Look

- `node scripts/webhook.mjs demo OUT` is green, and so are the same checks around your own `handle`.
- In a sandbox: `stripe listen --forward-to localhost:3000/api/stripe/webhook`, then pay with the test card `4242 4242 4242 4242`, with `4000 0025 0000 3155` (asks to confirm) and `4000 0000 0000 9995` (not enough money). Any later date, any three digits.
- Send one event again from the dashboard: nothing changes. Stop your server, pay, start it: the plan opens when the message comes again.
- Walk through a year in minutes with a test clock: trial, first payment, failed payment, cancelled, ended. After each step compare your row, the page and Stripe.
- `curl` the pay route with `plan=free`, with an amount of your own, and as a member who may not pay: refused each time.
- Pictures at 390 and 1280 pixels of the billing page in each state (`billing.html` has the words): what I have, what it costs, when the next payment is, one button. Price, period and tax stand next to the buy button.

Score out of 10. 10 is: every state was seen in the sandbox and looks right, one event sent twice does nothing, a stopped server loses nothing, cancelling takes two clicks, and the owner said yes to the texts. Mend the weakest first, then look again.

## Works well with
`secrets-and-keys`, `roles-and-teams` (who may change the bill), `jobs-webhooks-and-emails`, `tests-that-matter`, `errors-and-logs`, `landing-page-that-sells`, `database-design`, `deploy-and-go-back`.

Tried with Node 22.24, PostgreSQL 16.16 (a second delivery waits for the first, and takes over when that one fails) and the `stripe` package 23.4.0 without network: its signatures are read by ours and ours by it, and the TypeScript here passes its types. Stripe's names were read in that package, December 2026.

Not tried: a Stripe account, its dashboard, portal, command line, test cards and test clocks, any real payment, tax.
