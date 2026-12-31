---
name: thumbnails-posters-and-covers
description: "Make a thumbnail, poster or cover that people can read when it is tiny: one idea, 3 to 5 words, strong contrast. Use when someone wants a video thumbnail, a cover for a song, book, podcast or reel, an event poster, or says nobody clicks, the text is too small, which one is better, A or B."
---

# Thumbnails, posters and covers

At the end you have a picture that says one thing in half a second at 160 pixels wide, in the right size, with safe edges, and a second version to test against it.

## Do it

1. **Write one sentence: who should stop, and what do they get?** "People whose soft eggs go hard learn the exact minute."
2. **Choose one thing to show.** One object or one face, filling 40 to 60 percent of the height or more. Three things of equal size are none.
3. **Write 3 to 5 words that add to the title instead of repeating it.** Title: "How to boil a soft egg". Words: "7 MIN, NOT 8". Write ten, cross out the nine that could stand on any other video. See "Words that pull".
4. **Take two strong tones and one spot of colour.** Light words on a dark ground or the other way round. Red on green and blue on red shimmer and vanish for many eyes.
5. **Make the picture without words and with empty space for them** (words to copy below).
6. **Set the words with a real font**, very bold, 1 or 2 lines, the widest line half of the width. At 160 pixels wide the smallest letters should be at least 9 pixels high: that is 72 pixels on a picture 1280 wide.
7. **Keep the edges free:** nothing that matters in the outer 5 percent. More in the table of sizes.
8. **Make B.** Change one thing: the words, or the picture, or the colour. Never two, or you learn nothing.
9. **Look at both small** (see "Look"), mend, send.

```
python3 scripts/make_cover.py picture.png thumb.png --words "7 MIN|NOT 8" --size 1280x720 --place left
python3 scripts/make_cover.py cake.png poster.png --words "ONE SLICE LEFT|BAKE SALE" --size 3508x4961 --place top --small "Saturday 14 June, 10 to 2|Fountain Square School, side door"
python3 scripts/small_size_sheet.py a.png b.png --out sheet.png --text 5,18,48,54
python3 scripts/make_cover.py demo OUT_FOLDER          python3 scripts/small_size_sheet.py demo OUT_FOLDER
```
`--shade 0.6` darkens the side where the words stand if the picture is busy there. `make_cover.py` prints the numbers for `--text`.
`--small` is for posters: when and where, set at the other end, on a ground made just calm enough to read. Dark letters for a light picture: `--ink "#5A1A2B" --accent "#C5283D"`.

## Words to copy

**Object:** Half a soft-boiled egg, cut open, the yolk just running over the edge in one thick drop. The egg fills the right half and nearly the full height. Plain dark teal ground, a little lighter behind the egg, one soft light from the upper left. Only white, egg-yolk orange and teal. The left half is empty and calm. Sharp edges, readable as a stamp. Wide 16:9. Without letters.

**Face** (with that person's yes, or invented): A [baker of about fifty], from the chest up, on the right third, turned a little to the left, where the empty space is. [He has just cut the loaf and sees that it is raw inside]: eyebrows up, mouth pressed together, eyes on the loaf in his hand. Light from the left, dark plain ground, a thin bright line round hair and shoulder. Wide 16:9, left half empty. Without letters.

**Song or podcast cover:** [A single red bus seat standing in a snowy field, a coat left on it]. Seen from the front, small in the middle, much white around it. Two colours: [bus red, snow blue]. Square. The upper third is plain. Without letters.

**Event poster:** [Seen from above: a long table in a dark street, one string of lamps, forty plates, one chair pulled back]. The table runs from bottom left to top right. [Night blue, lamp yellow]. Upright 2:3, the top third is empty night. Without letters.

**Poster for a bake sale:** [One last slice of cherry cake on a big empty plate, seen from the side at table height, crumbs where the others were, a hand comes in from the right edge and stops just before it]. [Cream wall, cherry red, warm brown]. Morning light from the left. Upright 2:3, the top third and the lowest sixth are plain wall and plain tablecloth. Without letters. Big words: "ONE SLICE LEFT / BAKE SALE". Small: day and time, then place, then what the money is for.

**Book cover:** [A door stands alone in the sea, knee-deep, slightly open; warm light falls through it on the water]. Low horizon, large plain sky for title and name. [Grey green, one warm line]. Gouache on rough paper. Upright 5:8. Without letters.

## Words that pull
| Kind | Example | Good when |
|---|---|---|
| The number that surprises | 7 MIN, NOT 8 | you have an exact answer |
| The mistake | FLAT AGAIN? | people know the pain |
| Before and after | DAY 1 / DAY 90 | the change can be seen |
| Against | PAN OR OVEN? | two things people really compare |
| The odd fact | IT NEEDS NO FLOUR | it is true and new |
| The question left open | WHO MOVED THE CHAIR? | a story |
| Only what and when | EGG NIGHT, FRIDAY 7 | a poster: place and time small below |

The picture may make people curious, but it has to keep its promise in the first 30 seconds. "You won't believe it", shocked faces and red arrows for nothing bring clicks once and lose the viewer.

## Sizes to start with (places change their rules: look at their help page)
| For | Pixels | Keep free |
|---|---|---|
| Video thumbnail, wide | 1280 x 720 or larger, 16:9 | bottom right: 16 percent wide, 15 high (running time) |
| Short video, reel or story cover | 1080 x 1920, 9:16 | top 14 percent, bottom 22, right 14 (an advert: bottom 30); main thing in the middle, many lists cut to 3:4 or square |
| Feed picture, upright | 1080 x 1350, 4:5 | 4 percent left and right (lists cut to 3:4) |
| Song or podcast cover | 3000 x 3000, square, no see-through parts | 5 percent all round; test at 60 pixels as well |
| E-book cover | 1600 x 2560, 5:8 | title in the top or bottom third |
| Link preview | 1200 x 630 | middle square, some apps cut to it |
| Poster A3 for print | 3508 x 4961 at 300 dots per inch; a print shop wants 3 mm more on each side: 3579 x 5031 | words 10 mm inside the edge |

On a poster three sizes of letters are enough: what (read from 5 metres), when and where (2 metres), the rest (at arm's length). About 1 centimetre of letter height for every 3 to 4 metres of distance is the least; for what matters take three times that.

## Good and bad
| People notice | Why | Mend it with |
|---|---|---|
| "I can't read it" on the phone | thin or small letters, too many words | bold font, 3 words, 9 pixels at 160 wide |
| Everything shouts | outline, shadow, glow, arrow, five colours | take away all but contrast and size |
| It looks like all the others | same face, same yellow words | the plain ground, one odd object, one colour nobody there uses |
| Words lie across the face or thing | picture made without space for them | make it again with an empty half, or shorten the words |
| Clicks but nobody stays | promise not kept | show what is truly in it |
| The time covers a word | bottom right used | words to the left or up |
| Muddy in a dark app | dark edge on a dark page | lighter ground or a bright thing near the edge |

## A and B, honestly
Show both to the same kind of people at the same time. Use the test tool of the place if there is one. Decide before you start what counts: watched minutes are better than clicks. With a few hundred views the difference is mostly chance; wait for some thousand for each, or for a gap so large that it stays for a week. Keep the winner, write down what was different, test the next one thing.

## Look
Open the sheet that `small_size_sheet.py` makes. First only the 160 wide version, for one second, then look away: what was it, what did it say? Then the blurred one: is there still one clear shape? Without colour: do the words still stand out? At last the safe edges. Then put it into a picture of the real page between its neighbours. Without tools: hold the phone at arm's length and squint.
Score out of 10. 10 is: a stranger says after one second what it is about, reads every word at 160 pixels, and it is the first one the eye goes to among its neighbours. Mend the weakest thing first, look again.

## Limits
Faces of real people only with their yes, and never with a feeling or a scene that did not happen. No sexual pictures to get clicks; children only in harmless scenes and with their parents' yes. No logos of others without the owner's right. Say it was made with AI where the place asks for it.

## Works well with
`picture-prompts` for the picture. `edit-a-photo` to free or lengthen the ground. `words-that-work` for the title. `titles-and-text-motion` when it should move. `short-video-people-finish` so that the video keeps the promise. For a whole web page: `frontend-design` in `skills/ghost-web-apps`.

Tried: both scripts with Python 3.13, numpy 2.5 and Pillow 13, on drawn pictures in wide, square and upright shape, and a bake sale poster in A3 with small lines on a light picture; without a bold font on the computer they fall back to a thinner one.
Not tried: the prompts with a paid picture model, and real A and B tests with viewers. The sizes were gathered in December 2026, partly from guides and not from the places themselves.
