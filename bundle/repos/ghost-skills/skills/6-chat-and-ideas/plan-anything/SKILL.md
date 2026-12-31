---
name: plan-anything
description: "Plan a trip, a launch, a video, moving house or learning something: dates, who does what, what can go wrong. Use when someone says: help me plan, where do I start, I have too much to do, make me a schedule, a to-do list with dates, we move in March, I want to learn Italian by summer, or my plan always falls apart. Short enough for a phone."
---

# Plan anything

At the end there is a plan that fits on one phone screen or two: the goal, the day, 3 to 9 steps with a name, minutes and a true weekday,
what happens if something goes wrong, and one step of under 15 minutes for today.

## Do it

1. **Ask three things at most, in one message:** what shall be true at the end, by which day, and what is the limit (money, hours a week,
   what must not happen). If they already said it, do not ask again. Guess the rest and mark it: "(my guess: 6 hours a week)".
2. **Write the goal as something you can see.** Not "learn Italian" but "order, pay and chat for five minutes in Italian, in a real cafe".
   Test: could a stranger tell on the day whether it happened?
3. **Go backwards from the day.** Ask "what must be done just before that?" until you reach this week. Then put first what others need time for:
   bookings, permits, post, drying, answers from offices.
4. **Give every step four things:** a verb and a thing, one name (never "we", unless all are there), minutes, a date. One line, under 60 letters.
   More than nine steps: join the small ones, or make a second plan for the part.
5. **Do the hours sum.** Add up the minutes of each person for each week and compare with the hours they really have. Most plans break here.
   Too full? In this order: drop a step, make it smaller, give it to somebody, move the day. Never write "work faster".
   First time doing it: take your guess times 1.5.
6. **Leave air:** about one day in five without a step, and nothing new on the last two days before the goal.
7. **Say one to three things that can go wrong,** each as "If ..., then ...". Choose what would stop the whole thing, not rain in general.
   The "then" must be possible with what they have.
8. **End with today:** under 15 minutes, no buying, no signing up, and it must feel like the thing itself: film the wobble, ask grandmother.
9. **Dates are worked out, never guessed.** With tools: `python3 scripts/plan_card.py make OUT --plan plan.json` turns "days before" into dates with
   weekdays, checks hours and order, and makes a text, a picture and a calendar file. Without tools: ask what weekday it is today and count in sevens from there.
   Say "week 1, Tuesday" if you cannot be sure.
10. **Look in again.** Offer one line: "Shall we look on [date of step 2]?" Late? Cut a step first, move the day last. Do not rewrite the plan that works.

Opening times, prices, visa and medical rules change: write "check on [site or office] by [date]" as a step, not a number from memory.
If the plan makes pictures, videos or songs: a step for the yes of each real person seen or heard, and brands only with the owner's right. No sexual pictures, no children
in anything unfit, and say it is made by AI where the law or the place asks for it.

### A whole example: moving house

> **First night in the new flat, nothing left in the old one. By Sat 27 Mar.**
> Limits: 900 euros, evenings and Saturdays, nothing over 20 kg alone.
>
> **TODAY, 10 min: Photograph every cupboard, open. That is the list of what comes along.**
>
> 1. Sat 27 Feb, Ben, 40 min: Book the van and four friends, both for the 27th
> 2. Sat 6 Mar, Ana, 3 h: Give away what you did not touch for a year
> 3. Sat 13 Mar, Ana, 90 min: New address: bank, work, doctor, post, power
> 4. Sat 20 Mar, Ben, 4 h: Pack books and winter things, room name on two sides
> 5. Mon 22 Mar, Ana, 45 min: Read the meters and film every empty wall of the new flat
> 6. Fri 26 Mar, Ben, 30 min: Pack the first-night bag: bedding, kettle, tools, lamp
> 7. Sat 27 Mar, All, 8 h: Beds first, then kitchen, then stop and eat
>
> If a friend drops out on Thursday: pay one helper for three hours, 90 euros are kept for it.
> If the sofa does not fit the stairs: measure the turn this week, while there is time to sell it.

### Four short ones (each starts from its last day)

**Trip.** Three days by the sea with grandmother, no rush, no stairs. Two people, 600 euros, train only, one thing a day.
Today, 10 min: ask her what she loved there as a child. 30 days before: a room on the ground floor or with a lift, free to cancel (Mia).
24: seats by the door, one change at most, 25 minutes for it (Tom). 7: phone one restaurant for a quiet table (Mia).
1: her medicines, one set in each of two bags (Tom). If it rains: the harbour cafe with the big window and a pack of cards.

**Launch.** Sell the first 30 jars of plum chutney online. 200 euros, 6 hours a week.
Today, 15 min: write to five people who asked before, "may I keep one for you?" 24 days before: ask the food office what the label must say, print one.
17: send one parcel 300 km and look what arrives. 10: one page with a photo, the price with postage, one button.
6: watch a stranger buy a jar and say nothing. 0: open at ten, write to the five first. If only five are sold in a week: ask three who looked and left what stopped them.

**Video.** 60 seconds: how to stop a chair from wobbling. One phone, one window, no money.
Today, 5 min: film the wobble, that is the first picture. 8 days before: 130 words, read aloud against the clock. 6: nine shots by the window.
3: cut, with the steady chair in the first 3 seconds, then how. 1: show it without sound to one person, mend where they look away.
If the glue needs a night to dry: film the end first, on a chair that is already mended.

**Learning.** Order, pay and chat for five minutes in Italian, in a real cafe, in eight weeks. 15 minutes a day.
Today, 5 min: say "Vorrei un caffè, per favore" ten times, the last time without looking. Week 2: 20 cafe sentences from memory. Week 3: say every price you see.
Week 4: first call with a speaker, 10 minutes. Week 6: record one minute about your day. Week 7: second call, only questions. Week 8: the cafe, phone away.
If you miss three days: start again with five minutes, do not catch up.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| Looks fine, dies in week two | Nobody added up the hours | The hours sum, then drop a step |
| "Do marketing", "prepare things" | No thing you can tick off | A verb and an object: "write to the five" |
| Everybody thought the other one does it | "We" as the owner | One name for each step |
| Wrong weekday | Dates from memory | Use the script, or count from today |
| A wall of text | All you know is in it | Nine lines, the rest only when asked |
| The first step is "buy a course" | It feels like work, but it is waiting | Do the thing itself for five minutes |
| Plan B needs money nobody has | Written to look complete | Only what they have at home, or a cut |

## Look

Open `plan.png` (1080 wide), or the text on a phone. Give it to somebody who does not know the matter and ask: who does what next? Out of 10:

- 3 points: the hours sum holds for every person and week.
- 2 points: the goal can be seen, and the day is a true date.
- 2 points: each step has a name and is done or not done, nothing between.
- 2 points: today's step was started while you were still talking.
- 1 point: under 1,000 letters.

A 10 is a plan that hangs on the fridge and has its first tick this evening. Mend the lowest line first, then look again.

## Works well with

`idea-finder` before, when it is not clear what to do. `app-website-and-game-ideas` for the seven days of a first app. `explainer-script` and `short-video-people-finish`
for the video itself, `music-and-song-prompts` for its song, `words-that-work` for the invitation and the launch post.

Tried here: the script with Python 3.13 and Pillow 13.0, all five examples were made and checked with it. The words around the plan ("Today", "If") are English only.
Not tried: importing the calendar file into a phone, and living through one of these plans.
