---
name: slides
description: "Make a slide deck that people can follow: PowerPoint (.pptx) or one HTML file, with speaker notes and charts. Use when someone says make me a presentation, slides, a pitch, a deck for my talk or class, turn this text into slides, my slides are too full, or check my PowerPoint."
---
# Slides

At the end you have a deck where each slide says one thing, in big letters and one look, with notes that tell the speaker what to say.
Reading only the titles tells the whole story.

## Do it

1. **Three facts first:** who listens, what they should do afterwards, how many minutes. Ask only for what is missing. Without an answer take 5 minutes and say so.
2. **Write the last slide first.** It is what you want from them: "We ask for 120 euros and one more person". Everything else must lead there. What does not, goes out.
3. **Write the titles, no slides yet.** One slide is one thought, about 40 to 60 seconds. 5 minutes are 6 or 7 slides. Each title is a whole sentence with the point in it:
   - Weak: "Results". Strong: "When a repair fails, a spare part is missing".
   - A good order: where we are, what is wrong, why, what helps, what it takes, what I ask of you.
   Show the titles to the person before you build a long deck.
4. **Pick one kind for each slide:** one big number, a chart, a picture, up to 4 short points, two sides next to each other, or 2 to 4 steps. Not three slides of the same kind in a row.
5. **Few words.** Under 30 on a slide, a point under 8. Whole sentences go into the notes.
6. **One look:** 13.33 x 7.5 inches (16 to 9). Title 38 pt, text 26 to 30, nothing below 14 (only a source is that small). One font, dark letters on a light ground, one accent colour that means "look here". The same edges on all slides.
7. **Charts:** the title says what to see. Up to 8 bars, lying, sorted, from zero, the number on the bar, the one that matters in the accent colour and the rest quiet. A line for time. No pie, no 3D, no grid, no legend for one series. Always the source.
8. **Notes on every slide:** what to say, in spoken words, with the seconds. "Pause here" is a good note.
9. **Build it.** PowerPoint, if others will change it. Copy `references/example.json`, change it, then:

```
python3 scripts/make_pptx.py build plan.json deck.pptx
```

```
{"title": "Shorter queue at the bakery", "lang": "en-GB", "accent": "8A3B12", "slides": [
  {"kind": "title", "title": "We can halve the morning queue", "under": "For the team, 5 minutes", "notes": "Good morning. ..."},
  {"kind": "number", "title": "People wait too long before eight", "number": "11 min", "words": "is the longest wait, measured on five days", "notes": "..."},
  {"kind": "steps", "title": "Three changes, from Monday", "steps": [["Second till", "7:00 to 8:30"], ["Bread in bags", "Before we open"], ["Orders by phone", "Until 18:00 the day before"]], "notes": "..."}]}
```

   Colours, fonts and places live in the master and the theme, so the person can change them once for all slides. The script does not shrink text that is too long. It names the slide: then cut words and build again. `STOP` means that the plan itself has a fault; the lines under it say where.
   One HTML file, if it is only shown or sent as a link: copy `scripts/deck.html` and change its `<section>` parts. Arrows go on, N shows the notes, F fills the screen, printing gives a PDF.
10. **Check and look** (next part), mend, and hand over with the talking time added up from the notes.

### Change a deck that exists

Keep its master and layouts. Add slides with the layouts it has, not with loose text boxes. Tell first what is wrong: `check_slides.py check theirs.pptx` prints the story of the titles and the faults.
From a long text: do not copy paragraphs onto slides. Find the 6 sentences that matter (`long-files-to-short`), make them titles, and put the rest in the notes.

### No tools at all

Give a table with the columns Slide, Title, What is on it, What you say, Seconds. Then: "Start with an empty deck, choose the layout Title only, paste one title on each slide."

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| They read and do not listen | The speech is on the slide | Words into the notes, one picture or number stays |
| "What was the point?" | Titles are only names of topics | Titles as sentences |
| Letters too small at the back | Too much on one slide | Two slides. Never smaller letters |
| Text runs over the edge on another computer | The font is not there, or the box was full | A common font, and 10 % of the box left free |
| It looks like five decks | Own colours and places on each slide | Everything from the master |
| The chart needs a minute | All bars are equally loud | One loud bar, title says what to see |
| Bars look very different, numbers do not | Axis does not start at zero | From zero |
| Ends with "Thank you" and silence | Nobody was asked for anything | Last slide is the request |

## Look

```
python3 scripts/check_slides.py check    deck.pptx
python3 scripts/check_slides.py pictures deck.pptx pictures
```

Open `pictures/all.png` first: is it one look, and is there a change of rhythm? Then each full slide alone. Look for: words over an edge, two things on each other, a title of three lines, a picture that cuts off a head, a chart label that is cut. For HTML open `deck.html?check`, then take a picture of each slide at 1280 x 720 and one on a phone width.
The check only estimates text height. The pictures decide.

Score out of 10. A 10: the titles alone tell the story, each slide is understood in 5 seconds, nothing is cut, every number has a source, and the notes fit the time. A slide with cut text: at most a 4. Mend the weakest slide first, then look at all again.

Pictures of real people only with their yes, logos only with the owner's right. Say when a picture was made by AI, where the law or the place asks for it.

## Works well with

`idea-finder` and `plan-anything` (what to say), `words-that-work` (better titles), `spreadsheets` (numbers for a chart), `pdf-files` (a handout), `long-files-to-short`, `look-it-up-and-check` (are the numbers true).

Tried here: Python 3.13 with python-pptx 1.0.2 and Pillow 13, looked at with LibreOffice 24.2; `deck.html` in Chromium with playwright 1.63, by keys, by a click, at phone width and printed to a PDF with 7 pages. All seven kinds of slide were looked at, also a German deck with a line chart; empty and broken plans were tried.
Not tried: PowerPoint and Keynote themselves, moving parts between slides, videos inside slides.
