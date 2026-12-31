---
name: one-idea-many-sizes
description: "Turn one picture or message into every size: story, post, banner, cover and print, no heads or words cut off. Use when someone needs the same thing for several places, says the head is cut off, the text is under the buttons, it doesn't fit, make it wider or taller, resize for all my channels, a set for a campaign, a header, a link preview, or a flyer from a post."
---
# One idea, many sizes

At the end you have one message in up to 8 shapes that look like one family: the person or thing whole, the words set anew
for each shape and easy to read, and one sheet that shows them side by side.

## Do it

1. **Say the idea in three pieces.** One thing to see, a title of 1 to 4 words, a line of when and where up to 6 words. "A woman lifts a lantern
   by the sea / Lantern Walk / Friday 8 pm, Old Harbour". What doesn't fit goes into the text beside the post.
2. **Start with a picture that has air.** The main thing takes at most 40 % of the width and 45 % of the height, calm ground on all sides, no letters in the
   picture. As big as the picked model can make it: a page of paper wants 2551 x 3579. Words below.
3. **Draw the box that must stay whole:** head with hair, hands, the thing they hold. Not the legs, not the scenery. Give it as parts of the picture:
   left, top, right, bottom, for example `0.40,0.315,0.60,0.70`. Without a tool: say it in words in every order ("hood, face and lantern stay whole").
4. **Run it:**
   `python3 scripts/many_sizes.py make picture.png out --keep 0.40,0.315,0.60,0.70 --title "Lantern Walk" --line "Friday 8 pm, Old Harbour"`
   Only some: `--only story,post,link`. Own letters: `--font Brand-Bold.ttf`. It tries the words on each side, takes the calmest, puts a shade
   under them only where they would be hard to read, and never on the kept box. `demo OUT` shows a whole set.
5. **Where it says "better paint outwards"**, the picture was too narrow and the edges were filled softly. Good enough for a day's post. For more: give
   `out/paint-out/<shape>.png` and its mask to a model that can extend pictures (words below), then run that shape again with the new picture and a new box.
6. **Look at both sheets**, mend, send the files with their place written next to them.

| Shape | Pixels | Keep free | What to change in the idea |
|---|---|---|---|
| story | 1080 x 1920 | top 14 %, bottom 20 % (a short video: bottom 22 %, an advert 30 %, right 14 %) | words above, thing in the middle, one act |
| post | 1080 x 1350 | 6 % all round, a grid may trim the sides | the strongest one: make it first |
| square | 1080 x 1080 | 7 % all round | title in one line; also the cover of a song |
| cover | 1280 x 720 | lower right corner (the length) | title only, 3 to 5 words, bigger than you like |
| link | 1200 x 630 | middle square, some apps cut to it | no button drawn in: the whole picture is one |
| banner | 1500 x 500 | lower left (round profile picture) | one word less; heads need air above |
| channel | 2560 x 1440 | all but the middle 1546 x 423 | thing small in the middle, only ground outside |
| print A4 | 2551 x 3579, with 3 mm to cut off | 13 mm at each edge | now there is room for address and a code to scan |

Places change their sizes: look at their help page before a big order. Other sizes: one line in `SHAPES` at the top of the script.

7. **Words anew for each shape**, not made smaller. Idea "free bike check":

   | Shape | Words |
   |---|---|
   | story | Does it squeak? / Saturday, 10 to 2, by the fountain |
   | cover | IT SQUEAKS? |
   | banner | Free bike check, Saturday |
   | print | Does it squeak? / Free bike check for everyone / Saturday 14 June, 10 to 2, Fountain Square / Bring the bike and your worst noise |

   Same title idea, the same two kinds of letters, same two colours everywhere. The order what, when, where never changes. The script sets title and one line; the rest of a flyer goes into the calm ground by hand. At arm's length on a phone the small line is
   still at least 9 pixels high on a picture 360 wide.

## Words to copy

**The mother picture:** "[A woman in a yellow raincoat lifts a lantern beside her face], seen from the knees up, in the middle of the picture, taking up only a third of the width.
[Behind her the evening sea, low hills, a clear sky], calm and nearly empty on the left, on the right and above her. Head and lantern far from every edge.
[Warm lantern light on face and coat, cool blue all around]. Wide 16:9, as large as possible. Room for words on both sides and above. No letters."

**Paint outwards, sideways:** "Make this picture wider to the left and to the right. Keep everything that is there exactly: same woman, same size, same light. Carry on the
sea, the hill line and the sky as they run at the edges; hills get lower to the left. Same grain and softness. No second person, no new thing, no frame, no mirrored copy."

**Paint outwards, up and down:** "Give this picture more sky above and more wet sand below. The sky gets slowly darker upwards, without a new cloud or a moon. The sand is nearly
empty, only the soft light of the lantern runs out in it. Do not touch the middle."

**When it was cropped too tight** (a head already cut): "Take one step back from the same scene: the same person, clothes, pose and light, now with the whole head, hair and both elbows in
the picture and a hand's width of air above." It draws parts anew: compare the face; for a real person take another photo instead.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| Head or fingers cut | cropped from the middle, not from the face | the box round head, hands, thing |
| Words under buttons, name or clock | no free edges kept | the table; `sheet-safe.png` must be all inside green |
| Tiny words in the banner | the poster made smaller | cut words, set them anew |
| A blurred copy at both sides | gaps filled with the picture itself | paint outwards, or a plain colour of the picture's edge |
| Two moons, a twin at the edge | the model was told only "extend" | say what carries on and that nothing new comes |
| Each looks like another shop | new colours and letters each time | `one-look-for-a-whole-project`, one sheet for all |
| Print is soft | 1080 pixels blown up | the report says how many times; order it bigger |

Faces and photos: only of people who said yes to these places; a poster in the street is more than a post. Logos only with the owner's right, never stretched.
Nothing sexual, no children in anything unfit. Say it was made by AI where the place or the law asks.

## Look

`sheet.png`: squint. Is it one family, and does the eye go to the same thing in each? `sheet-safe.png`: yellow (thing) and white (words) inside green, never on each
other. Then open the smallest one at real size on a phone. `report.txt` names contrast (4.5 or more), what was filled and what is soft.
Score out of 10: 3 nothing cut, 3 words read in a second, 2 one family, 1 real extended ground, 1 sharp. A 10: nobody can tell which shape was made first. Weakest first.

## Works well with
`thumbnails-posters-and-covers` (one strong cover), `picture-prompts`, `edit-a-photo`, `product-photos`, `one-look-for-a-whole-project`, `find-and-mend-ai-faults`, `short-video-people-finish`

Tried here: both scripts with Python 3.13, numpy 2.5 and Pillow 13.0 on a dark wide drawing and a light upright one, short and long words, without words. Filled edges look right on sky, sea and plain
walls; on tiles and patterns one sees them.
Not tried: painting outwards with a paid picture model, uploads to the places, a printed page, writing from right to left.
