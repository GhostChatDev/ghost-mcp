---
name: comics-and-picture-stories
description: "Comic pages, picture books and how-to pictures: 3 to 6 pictures, speech balloons, a turn at the end. Use when someone says make a comic, a strip, a story in pictures, a children's book, a bedtime story with pictures, or show the steps. Keeps the figures the same, sets reading order, and a script lays out the page with balloons that never cover a face."
---

# Comics and picture stories

At the end you have a page people read in the right order without thinking, with the same figures in each picture
and a last picture that makes them smile or gulp. The words are set with real letters, not painted by the picture tool.

## Do it

1. **Find the turn first.** Write the last picture before all others. The page exists for it. Four turns that work:
   - What looked like weakness was the strength. (The slow snail has its house with it.)
   - The one who was sure is wrong.
   - We see now what stood in the back of picture 1 all the time.
   - The small wish comes true in another way.
2. **One line per picture**, 3 to 6 pictures. Cover the words: can you still tell the story? If not, change what they **do**, not what they say.

   | Picture | Job | Size |
   |---|---|---|
   | 1 | who, where, what do they want | wide |
   | 2 | they try | small |
   | 3 | it goes on, or goes wrong | small |
   | 4 | the moment before: they are sure | middle |
   | 5 | the turn | biggest |

   **Big is slow, small is fast.** Many small ones make a chase. One big one makes silence.
3. **Write a figure card for each**, 5 facts that can be seen, and paste it word for word into every picture: `Pim, a snail: orange shell with one dark spiral, cream body, two tall eyes, pink cheeks, a small calm smile.` Two figures must differ as black shapes: one round, one long. Never dress them in the same colour.
4. **Rough page first, without pictures.** Fill `page.json` with "what" in place of "image" and build it. Read it aloud. Mend the story now, it is cheap.
5. **Order the pictures**, one by one, never the whole page at once. `comic_page.py sizes page.json` says how big. Words to copy:
   `[Figure cards.] Picture [3] of a comic: [Pim crawls past tall daisies and looks up, happy; low evening sun]. Seen [close, from the snail's height]. Both look to the right. Clean black line of even width, flat colours, few things in the ground. The top third is calm sky, empty. No letters, no balloons, no frame. Wide 2:1.`
   Give picture 1 along as the pattern for the figures.
6. **Set the balloons with the script.** Then check, look, mend.

### Rules of reading
- We read left to right, then down (some languages the other way: `"direction": "rtl"`). The first to speak stands left, or his balloon is higher.
- The gap between rows is wider than the gap in a row, or the eye goes down too early.
- People walk to the right when they go on, to the left when they come back. Keep it through the page.
- Change the distance: far (where), middle (what), near (what it means). Never three times the same.
- A balloon has at most 20 words, better 8. Two short balloons beat one long one. Its tail points at the mouth and stops just before it.
- The box with "Four hours later" says only what can't be seen.
- Leave one picture without words.

### The page in JSON
```json
{"title": "The race",
 "page": {"w": 1200, "h": 1800, "size": 36, "margin": 44},
 "rows": [
  {"height": 1.2, "panels": [{"id": "1", "image": "1.png",
     "what": "Morning. Snail and bird at the foot of a hill",
     "keep": [[0.2, 0.5, 0.34, 0.8]],
     "balloons": [{"say": "First one at the top wins!", "at": [0.2, 0.17], "mouth": [0.265, 0.6]},
                  {"say": "All right.", "at": [0.47, 0.32], "mouth": [0.455, 0.62]}]}]},
  {"height": 1, "panels": [{"id": "2", "width": 0.8, "what": "Bird shoots up"},
     {"id": "3", "width": 1.2, "what": "Snail beside big flowers", "caption": "Four hours later"}]}]}
```
`at` is the middle of the balloon, `mouth` where the tail points, `keep` the boxes that must stay free, all from 0 to 1 inside the picture. `kind`: `speech`, `thought`, `shout`, `whisper`, `sound`. `number` puts a step number in the corner, `focus` says which part stays when a picture is cut.
```
python3 scripts/comic_page.py demo OUT          # the whole page "The race"
python3 scripts/comic_page.py make page.json page.png
```
No tools at all? Give the person the table of pictures, the figure cards, the picture texts and a list "picture, who, words, where the balloon stands".

## The whole example: "The race"
1. Wide, morning. Bird: "First one at the top wins!" Snail: "All right."
2. Small. The bird shoots up. FWIP!
3. Small, near, evening. Four hours later. Snail: "Oh, daisies."
4. The top, first drops of rain. Bird: "I won! Hours ago!" Snail: "Well done."
5. Biggest. Night, hard rain. Bird, soaked: "I left my house at the bottom." The snail's shell has a lit window: "I brought mine."

Nobody explains the joke. The lit window does.

## Picture books for children
- 12 double pages of 1 or 2 sentences; read aloud under 5 minutes. For age 3 to 5: 10 to 30 words a page.
- The child in the story, or the small animal, solves it. No grown-up at the end who does it.
- One sentence comes back three times, and is different the last time. Put the surprise **behind** the page turn.
- The picture tells more than the text: the text says "Nobody was there". We see a tail.
- One small thing to find on each page. Dark things may happen, but the last page is warm.
- Words to copy for a page: `Double page, 2:1. [Figure card.] [The hedgehog knocks at a tree root, holding a lantern bigger than himself. Behind the third window from the left: two eyes.] Seen from his height. Flat gouache, night blue and lamp yellow. The left third is calm dark sky for the words. No letters. Nothing important in the middle, there is the fold.`

## How-to pictures
- One picture, one move of the hand. Begin each line with the verb: "Press the seed 3 cm deep."
- The same place, side and distance in all pictures; only what changes is in colour, the rest grey.
- A number in each corner, one arrow at most. Show the mistake once, small, with a cross.
- End with the finished thing. Let one person who does not know it follow the pictures without words.
- For medicine, electricity, gas and climbing: take the steps from the maker's paper, and say so. Never invent them.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| Who is this now? | figure card shortened or changed | same words every time, give picture 1 along |
| Read in the wrong order | balloon of the answer is higher or further left | the script says "read before the balloon it answers" |
| Nice pictures, no story | nobody wants anything | picture 1 shows a wish, the last one its price |
| Joke falls flat | last picture too small, or it explains | make it the biggest, cut half the words |
| Talking heads | same distance everywhere | one far, one very near, hands busy |
| Balloon has no room | picture filled to the top | order "the top third calm and empty" |
| Funny letters | painted by the picture tool | "no letters", set them with the script |

## Look
Shrink the page to the width of a phone, 390 pixels: can you read all? Show it to someone for ten seconds without a word from you: "what happened?" Cover the words: still a story? Lay all heads of one figure side by side: one and the same?
Out of 10: 5 is five nice pictures in a row. 8 reads by itself and the figures hold. 10 is: people look back at picture 1 after the last one, because now it means something else. Mend the weakest picture first, then look again.

## Limits
Invented figures only, no known characters. No real person without that person's yes, no classmate or colleague as the joke. Nothing sexual, nothing cruel; children only in what is fit for children. Say it was made with AI where the shop, school or law asks for it.

## Works well with
`same-character-every-time` for the figures. `picture-looks` for the hand. `picture-prompts`, `one-look-for-a-whole-project`, `find-and-mend-ai-faults`. `storyboard-and-shots` when it becomes a film. `voice-over-and-captions` to read it aloud.

Tried here with Python 3.13 and Pillow 13: the demo page, its rough page and a how-to page with numbers, looked at in full; the demo's pictures are drawn by code. Two mistakes put in on purpose were found.
From right to left was tried for the order of the pictures only.
Not tried: pictures from a paid picture tool, letters of other scripts, a printed book.
