---
name: app-idea-to-plan
description: "Turns one sentence about an app or website into a small first version that really gets finished. Says who it is for, the one job, three screens, what is left out, which data it keeps, the risks, and an order of work where every step can be used. Use when someone says \"I want an app that ...\", \"I have an idea\", \"where do I start\", \"make me a plan\", or when a project has grown too big to finish."
---
# From an idea to a plan

At the end there is one file, `PLAN.md`, of about one page. Someone who never heard of the idea can build the first version from it,
and the owner of the idea can use something real after the first step.

## Do it

1. **Write the sentence down** as the person said it. Do not ask yet. Look first at what they already gave: a page, a photo, a list,
   an app they like. What can be found out is not a question.
2. **For whom.** One real kind of person in one situation: "someone whose bike broke on the way to work", not "cyclists".
   If two kinds of people use it (customer and shop), say who comes first.
3. **The one job.** One sentence: `<who> can <do what> without <what is annoying today>`. If it needs the word "and", there are two
   jobs. Take the one that is annoying most often. The other goes to "Left out".
4. **How it is done today.** Phone, paper, a group chat, a spreadsheet. That is what the app must beat. If the old way is good enough,
   say so. A small change to it may be the better plan.
5. **Three screens at most.** One where the person sees something useful at once, one where they do the job, one where the owner works
   with the result. Sign-in, settings and "about" are not in the count, and most first versions do not need them.
6. **Leave out, with a sign.** At least three wishes that do not come now, each with what must happen first:
   "Paying online: when 1 in 10 booked bikes is never brought". Wishes are not thrown away, they wait for a reason.
7. **Data.** Every thing that is kept, its fields, and who may see it. Ask of every field: which screen shows it? None: do not
   collect it. For private things (names, phone numbers, health, places) also write when they are deleted.
8. **Risks.** Two to four things that can sink it, the most dangerous first, each with a cheap way to find out and the step in which
   that happens. Look at four places: nobody wants it, two people do it at the same moment, a service or price it hangs on, private data.
9. **Steps.** Four to seven. After each one somebody can use something, so the work can stop there and was not for nothing.
   Each has `After this:` (what a person can do now) and `Check:` (how you see that it is true).
   Step 1 goes online, also when it is only one page. The biggest risk is met in step 1 to 3.
   Wrong order: database, server, pages, sign-in, then all of it for the first time at the end.
   Right order: thin slices, each from the page down to the data.
10. **At most three questions**, all at once. Ask only what changes the plan. Every question carries the answer you will take if none
    comes, so the work goes on. Never ask about colours, names or tools at this point.
11. Check the file, mend, show it. Then start with step 1, unless the person wants to change something.

```bash
node scripts/plan.mjs check PLAN.md      # counts screens and questions, looks for missing parts
node scripts/plan.mjs demo /tmp/plan     # writes the example below, then five broken ones that must be found
```

### Whole example

The sentence was: "I want an app for my bike repair shop."

```markdown
# Bike repair desk

Customers book a repair day on their phone, the shop sees its day on one list.

## For whom
Someone whose bike broke and who thinks of it at 10 in the evening, when the shop is closed.

## The one job
A customer can book a repair day without calling the shop.

## Today
The phone rings during work, days are written in a paper book, and some calls are missed.

## Screens
| Screen | What a person does there | Data |
|---|---|---|
| Free days | sees the next free days and taps one | Day, Booking |
| Your bike | writes name, phone number and what is broken, books | Booking |
| Shop list | the shop sees who comes today and tomorrow, and can close a day | Booking, Day |

## Left out
- Accounts for customers: when people ask to see old repairs
- Paying online: when 1 in 10 booked bikes is never brought
- "Your bike is ready" messages: when the phone still rings for that
- An app in the stores: when people use the page every week

## Data
| Thing | Fields | Who may see it |
|---|---|---|
| Day | date, places, closed | everybody |
| Booking | date, name, phone, what is broken, made at | only the shop, deleted 90 days after the day |

## Risks
| Risk | How we find out early | Step |
|---|---|---|
| Customers go on calling | show the page to 5 customers, count who finds a day alone | 1 |
| Two people take the last place | send two bookings at the same moment, one must be refused | 2 |
| The shop does not look at the list | every booking also comes as an email | 2 |

## Steps
1. Free days on one page, days kept in a file.
   After this: customers see free days at any hour and call for one of them.
   Check: open the link on a phone that is not in the shop's network.
2. The form saves a booking and sends the shop an email.
   After this: customers book alone.
   Check: two bookings for the last place at once, one gets "this day is just taken".
3. Shop list behind one sign-in, with a button to close a day.
   After this: the paper book can go.
   Check: the address of the list shows nothing without signing in.
4. The customer gets a message with a link to cancel.
   After this: a place that is not needed is free again.
   Check: a changed link does not cancel someone else's booking.
5. Old bookings are deleted by themselves, and there is a copy of the data every night.
   After this: the shop can rely on it.
   Check: bring yesterday's copy back into an empty database.

## Questions
1. How many bikes can you take in a day? If no answer: 4.
2. On which days is the shop closed? If no answer: Sunday.
3. Who may see the shop list? If no answer: one sign-in for the whole shop.
```

### When the plan is big already

A long list of wishes comes in: give each one of three words, `now`, `later`, `never`. "Now" is only what the one job cannot live
without. Test each "now": take it out and tell the story of the one job again. Does the story still work? Then it is `later`.

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| Weeks of work and nothing to try | steps are layers (all tables, then all pages) | cut thin slices, each with something to use |
| "It does a lot but I don't know what it is for" | two or three jobs | one job in the first line, the rest to "Left out" |
| The person answers ten questions and is tired | asked what could be guessed | three questions, each with an answer you take otherwise |
| Everybody must sign up before seeing anything | accounts planned out of habit | show first, ask for a name only where the job needs it |
| Left-out wishes come back every week | no reason and no sign when they come | write the sign next to each |
| Private data nobody uses | fields copied from other forms | every field names the screen that shows it |
| The hard part comes last | easy steps were nicer | move the biggest risk to step 1, 2 or 3 |

## Look

1. `node scripts/plan.mjs check PLAN.md` says OK.
2. Read only "The one job" and the steps aloud. Is the job possible after step 2 or 3? If only at the end, order again.
3. Cover each step in turn and ask: if the money or the time ends here, is it still useful?
4. Give the plan to a fresh reader (a new chat without your talk) and ask: "What will you build first, and what will you not build?"
   Wrong answers show what is unclear.

Score out of 10, two points each: one job in one sentence; three screens or fewer, each with its data; every step leaves something
usable; the biggest risk is met by step 3; three questions or fewer with answers. A 10 is a plan where step 1 can start now without
asking anybody. Mend the weakest of the five first, then look again.

## Works well with

`screens-and-flows` for the states and the way through the three screens, `choose-the-stack` for where it runs, `project-setup` for
step 1, `database-design` for the data list, `deploy-and-go-back` because step 1 goes online.

Tried here: the script with Node 22.24, on the example and on five broken copies of it.
Not tried: the plan with a real shop, and the fresh reader of step 4.
