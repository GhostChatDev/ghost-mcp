---
name: idea-finder
description: "Find ideas that really differ, not ten alike, for a shop, party, gift, video or project, and pick one to test today. Use when someone says: give me ideas, I have no idea what to do, brainstorm with me, something nobody else has, what could I post, make or sell, all your ideas sound the same, or help me choose between ideas."
---

# Idea finder

At the end the person has 6 to 9 ideas that work in different ways, three picks among them (most useful, easiest, strangest),
and one small thing to try today.

## Do it

1. **Ask one question at most.** Needed: what for, for whom, and the limit (money, time, place). Guess what is missing, say the
   guess in one line, go on. "I take it that it must cost almost nothing. Say so if not."
2. **Write the first ten ideas for yourself and lock them away.** They come first because everybody has them. For a shop: a price cut,
   a stamp card, a raffle, a newsletter, more posts. Head this list "used up". No idea from it may come back in other clothes.
   Tell the person in half a sentence that these exist: some of them are still useful.
3. **Use a different look for every idea.** Never two ideas in a row from the same one.

   | Look | Ask |
   |---|---|
   | Turn it round | What if the guest does our part, or we do theirs? |
   | Mix two | Which rule from a library, an airport or a choir could we borrow? |
   | Take away | What is left if the part everybody expects is gone? |
   | One odd person | What would be perfect for a night nurse, and only for her? |
   | A limit | No money, no words, no screen, one hour: how does it get better by that? |
   | Other time | What happens before, after, or while they wait? |
   | Use the rest | What do we throw away, or what stands empty? |
   | Show the hidden | What goes on behind the door that people would love to see? |
   | Too big, too small | Ten times as large? Small enough for a matchbox? |
   | Pass it on | What gets better each time somebody hands it over? |

4. **Let chance in.** Alone you always start in the same place. With tools:
   `python3 scripts/deal_cards.py deal OUT --question "more guests on Tuesday"` deals nine cards, each with a look, a person, a
   moment, a limit and a borrowed rule. Without tools: count the letters of the first and of the last word the person wrote.
   The first number picks the look (after 10 start again at 1), the second picks who it is for: 1 a courier with full hands,
   2 a very shy person, 3 somebody new in town, 4 a night nurse, 5 a retired electrician, 6 two sisters with one purse,
   7 a guest with a wet dog, 8 somebody in bed for a week, 9 somebody who never speaks (after 9 start again at 1).
5. **Throw out what fails one of these four questions:**
   - *Swap:* would it fit a hairdresser as well as a bakery, word for word? Then it is ordinary. Tie it to this place.
   - *See:* can I film it in ten seconds? If not, it is a wish ("be more personal"), not an idea.
   - *How:* say how it works in eight words. Two ideas with the same eight words are one idea.
   - *Honest:* does it hurt, trick or shame anybody, or copy somebody's thing? Out. Also out: sexual pictures, children in
     anything unfit, a real person shown or heard without a yes, a brand that is not theirs.
     If a part is made by AI, they say so where the law or the place asks for it.
6. **Give marks from 1 to 5** for easy, new and useful. Do not add them up: the sum loves the middle. Pick one winner for each.
   Be strict with "new": 5 means you never saw it, 3 means rare, 1 means every street has it. You have not searched the world,
   so say "new to me", never "nobody has this".
7. **Show them short, with numbers to answer with.** One line how it works, one line for today. Three picks first, the rest under them.
   With tools: `python3 scripts/sort_ideas.py sort OUT --ideas ideas.json` finds twins and makes one picture for the phone.
8. **Pick with the person.** Ask: "Which number? Or two that we join?" If they like none, ask what is wrong with the best one,
   and deal again with that as the limit. Do not send ten more of the same kind.
9. **Test one today.** Under an hour, under the price of a lunch, with one number to count and the line set before:
   "If four people ask by five o'clock, we do it again next Tuesday."

### A whole small example

*"My bakery is empty on Tuesday afternoons."* Used up: price cut, stamp card, coffee for free, raffle, more posts.

> 1. **Oven departures board** (most useful). A board in the window says at which minute each tray comes out: 15:40 cheese sticks,
>    on time. Today: write three times on paper and hang it up.
> 2. **Breakfast at four** (easiest). A real breakfast at 16:00 for nurses, drivers and musicians whose day starts late.
>    Today: chalk it on the door.
> 3. **Bread repair** (strangest). Bring your dry loaf, sit down, get it back as hot cheese toast. Today: ask three regulars to bring one.
> 4. The as-always coin: a wooden token for the guest who never speaks. Hold it up, get the usual.
> 5. Half a ticket: pay for a roll at eight, it is baked for you at four, hot when you walk home.
> 6. Last loaf, next name: tonight's last guest says who gets a loaf tomorrow, and why. The reason is written on the bag.
>
> Which number? My choice is 2: it costs a piece of chalk. If four people ask before five, do it again next week.

For something private, the same way. *"A present for my father, 70, who wants nothing."* Take away: one evening when nobody asks him to
fix anything. Turn round: each grandchild teaches him one thing for ten minutes. Use the rest: his own old holiday sounds,
from tapes in the attic, playing in the car on the way to dinner.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| "I could have thought of that" | You showed the used up list | Lock the first ten away, deal cards |
| Ten ideas, one flavour | All from one look | Say how each works in eight words, throw out twins |
| Strange, but for no one | Only the card was served, not the question | Join the card to the real problem, or drop it |
| Nice words, nothing to do | A wish, not an idea | Name the object, the place, the minute |
| Too many to choose from | Twenty at once | Nine at most, three picks, numbers |
| "Great idea!" about their weak one | You wanted to please | Say what is strong, what is missing, and one change |
| It never happens | The first step is too large | A step with paper and pen, today |

## Look

Make the picture with `sort_ideas.py`, or read your message at phone width. Cover the names: can you tell the ideas apart by how they work?
Then mark it out of 10:

- 2 points: no idea from the used up list is dressed up as new.
- 3 points: at least six ideas that work in different ways.
- 2 points: every idea can be filmed in ten seconds.
- 2 points: the test for today takes under an hour and has a number to count.
- 1 point: all of it is read in one minute.

A 10 is when the person laughs at one, wants another, and has started a third before the evening. Mend the lowest line first, then look again.

## Works well with

`app-website-and-game-ideas` when it shall become something on a screen, `plan-anything` for the chosen one, `words-that-work` for the line on the door,
`storyboard-and-shots` and `short-video-people-finish` when the idea is a video, `picture-prompts` to show it before it exists.

Tried here: both scripts with Python 3.13 and Pillow 13.0. The bakery ideas were found with the dealt cards of the demo.
Not tried: the ideas in a real shop, other languages (the twin check reads English words only).
