---
name: ads-and-product-videos
description: "Make a short advert for a real small business: 6, 15 or 30 seconds with problem, product, proof and what to do now. Use when someone wants a video ad, promo, commercial or product video for a shop, a craft, a cafe or something they sell, upright, square or wide. Three finished plans with every shot, words for people without sound, true claims only, and a script that checks the plan and makes a rough film first."
---
# Adverts and product videos

At the end there is one plan with every shot, words that work without sound, and films in three shapes that say only what is true.
A small business does not need to look big. What a big one cannot copy is: this place, these hands, this one honest detail.

## Do it
1. **Ask four things** (with a guess, so that a yes is enough):
   - Who has the problem, and in which minute of the day? ("Riders, at the red light, when the brake screams.")
   - What can we *show* that proves it, in one shot without a cut?
   - What should one person do next? One thing only: come in, call, order, book.
   - What must be true on the day it runs: price, hours, place, how many?
2. **Pick the length by the job.** 6 s = one fact and where. 15 s = the usual one: problem 3, product 4, proof 4, now 4. 30 s = only if the proof needs time to be believed.
3. **Write the words on screen first**, before any picture. Count 0.8 s to find them and 0.35 s more for each word: 4 words need 2.2 s. 9 words at once at most. First words stand there from the first frame.
4. **Check every claim.** Write "true because ..." next to it. Cannot be finished? Change the claim to what you do: not "best repair in town" but "20 minutes, while you wait".
5. **Check the plan and see a rough film before paying for anything:**
   ```bash
   python3 scripts/ad_check.py demo out/              # the 15 second plan below, in three shapes
   python3 scripts/ad_check.py check plan.json
   python3 scripts/ad_check.py rough plan.json out/   # with your own photos
   ```
   How `plan.json` looks stands at the top of the script. `focus` is the point of a photo that no words may cover, for example the flame of a candle at `[0.5, 0.3]`. An upright photo stands beside its words in the wide film. Photos need air above the thing.
6. **Film or make the shots.** Proof, people, place and the product itself: filmed or photographed for real. Made pictures are fine for mood, weather, a drawn problem. A made-up test or a made-up customer is a lie, also when it looks good.
7. **Three shapes from one shoot:** keep the main thing in the middle square, leave air above it. Then place the words anew, never just crop:

   | Shape | Words | The thing | Leave free of words |
   |---|---|---|---|
   | Upright 1080x1920 | 14 to 36 % from the top | middle to lower part | top 14 %, lowest 30 %, right 14 % (names, buttons, the advert line) |
   | Square 1080x1080 | top third | lower two thirds | 5 % at each edge |
   | Wide 1920x1080 | left, 40 % of the width | right half | lowest 10 % (captions, time bar) |

## Three plans to use (invented shops, change the facts)
**6 seconds, bakery**

| Time | Seen | Words | Heard |
|---|---|---|---|
| 0-3.4 | Dark street before sunrise. One small window glows. A floury hand holds out a paper bag, steam comes out of it into the cold. | Hot rolls, 5 am | window slides, paper rustles |
| 3.4-6 | Same window, three steps back: night nurse and bus driver wait side by side, number 9 on the wall. | Side window, 9 Mill Lane | "Morning, you two." |

**15 seconds, bike repair**

| Time | Job | Seen | Words | Heard |
|---|---|---|---|---|
| 0-3 | problem | Very close: wheel turns, brake bites, a dog on the pavement lays its ears back. | Does your bike scream? | the scream, then cut dead |
| 3-7 | product | Two black new pads come in from left and right and close on the clean rim. Wall clock behind goes from 9:00 to 9:20 in two cuts. | New pads while you wait. 20 minutes. | ratchet, click, click |
| 7-11 | proof | Wet road, low camera at a chalk line. The bike comes straight at us and stops at it. One take, no cut, no speeding up. | Wet road. Stops at the line. | rain, tyres, silence |
| 11-15 | now | Shop front, door swings open from inside, light falls on the pavement. | Before 10 just walk in. 4 Kettle Street | door bell |

**30 seconds, boot wax**

| Time | Job | Seen | Words |
|---|---|---|---|
| 0-3 | problem | A grey sock is wrung out over a sink, a lot of water. | Wet socks by lunch? |
| 3-7 | product | Lid off a dented tin. A thumb goes round once and presses the wax into the seam of a boot, the leather darkens behind it. | One thumb of wax, into the seams |
| 7-11 | proof | Two boots of the same pair in a sink, kitchen clock in the picture. One is waxed. **From here to 17 no cut.** | Left: waxed. Right: not. |
| 11-14 | proof | One tap runs over both. Drops roll off the left, the right turns dark. | Same tap, same minute |
| 14-17 | proof | A hand pulls the paper out of each boot: one dry, one dripping. | Look at the paper |
| 17-21 | product | Workbench by a window, amber wax is poured in a row of tins and turns dull as it sets. | Beeswax, pine tar, linseed. Nothing else. |
| 21-25 | honest limit | A suede shoe is pushed out of the picture with one finger. | Not for suede |
| 25-30 | now | Market table, stall number, a tin is put in a hand. | Saturday market, stall 12 |

Saying what it is **not** good for makes people believe the rest.

### Words to copy for a made shot
- **Mood, before sunrise:** `A narrow street before sunrise in light frost, one small sliding window glows warm in a dark brick wall, breath and steam in the air, wet cobbles catch the light. Camera at chest height, moves slowly forward two metres. No people, no signs, no writing. The empty upper third stays dark and calm.`
- **From a real product photo:** `Use the photo as the first frame. The tin stays exactly as it is: same dent, same label, same size. Only the light moves: a soft morning light travels from left to right across the metal, dust in the air. Camera still.`
- **The problem, drawn:** `Simple flat drawing, mustard background, a huge bicycle wheel fills the frame, two worn brake blocks shake against it, red jagged lines jump out of the brake at every turn. Thick dark lines, four colours, no words.`

Put words and prices on in the edit, not in the made picture: letters there are often wrong.

## Good and bad
| People notice | Why | Mend it |
|---|---|---|
| Swipe away in the first second | logo, greeting or sunrise over the town | start with the problem already going on, words there from frame one |
| "Nice, but what was it?" | the thing itself comes after half the film | show it before one third is over |
| Nobody does anything | web address, phone, place and "follow us" together | one thing to do, on screen 2.5 to 5 s |
| Smells like advertising | best, unique, quality, passion | a number, a place or a hand doing it |
| Words cannot be read outdoors | white letters straight on the picture | dark on a light plate, contrast 7 to 1 or more |
| Without sound it makes no sense | the voice carries the point | watch it muted, move the point into picture and words |
| Same film, cut heads in square | only cropped | plan the middle square, set the words again |

## Look
Make the sheet: every shot in all three shapes. Look at it as small as a stamp: is it still clear what is sold? Show the film once, muted, to somebody who does not know it, then ask: what is it, for whom, what should you do? The script checks sums, time to read, free edges, letter size, contrast and risky words. It cannot know if a claim is true.

Score: 10 = three right answers after one muted view, one detail only this shop could show, and every sentence can be proved. 7 = clear, but any other shop could use it. 4 = pretty pictures and an adjective. Mend the shot that any other shop could use.

Prices, "free", "only this week", health and green claims have strict rules that differ by country: let the owner check them. Reviews, faces and voices only with a yes from those people, and no copied voice. No sexual pictures; brands only with the owner's right. Music and pictures only with a right for *advertising*. Say it was made with AI where law or place asks for it. For things made for children: no pressure to buy, and a child on screen only with the parents' yes.

## Works well with
`product-photos` for the first frames, `storyboard-and-shots`, `video-shot-prompts`, `short-video-people-finish` for the first second, `one-idea-many-sizes` for all other shapes, `voice-over-and-captions`, `sound-effects-and-mix`, `edit-phone-footage` for real shots, `film-look-and-colour`.

Tried: script with Python 3.13, Pillow 13, ffmpeg 6.1: the bike plan as a drawn film in three shapes, all three plans through the check, a bad plan (7 faults found), and photos of a drawn candle as input (upright, square and sideways). The drawn film shows how it reads, not how a real one looks.
Not tried: the made-shot words on paid models, the plans as finished adverts with real shops, whether they sell. The free edges are a safe middle value: look how the app you use lays its buttons.
