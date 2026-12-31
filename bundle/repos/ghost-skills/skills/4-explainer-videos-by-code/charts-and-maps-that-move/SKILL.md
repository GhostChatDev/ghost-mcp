---
name: charts-and-maps-that-move
description: "Turn numbers or places into a short moving chart or map: bars that grow, lines that draw, a globe with a flying route. Use when someone says 'animate this chart', 'make a video from my numbers or my Excel table', 'show our growth', 'show the route on a map', 'compare these in a clip'. Honest axes, names you can read, the source on the picture. Works from a small CSV file."
---
# Charts and maps that move

At the end you have a film of 6 to 12 seconds that says one thing with numbers, and that a careful person cannot call unfair.

## Do it

1. **Write the sentence first, it is the title.** Not "Sales by month" but "We sell more in rain than in sun". A verb must be in it. If the numbers do
   not carry the sentence, change the sentence, never the axis. Look for: twice as much, the first time, the one that does not fit, the place where two lines cross.
2. **Choose the picture by the sentence.**

   | The sentence says | Take | The motion that means something |
   |---|---|---|
   | this is larger than that | 3 to 7 bars, lying down so that names fit | all grow at the SAME speed; the small ones stop, the large one runs on |
   | it went up, fell, crossed | 1 to 3 lines | the line is drawn from left to right, time passes |
   | one single number | the number, 1/3 of the picture high, and one thing to compare | it counts for 1 to 1.5 s, then rests for 2 (kind `count` in `explainer-video-by-code`) |
   | from here to there | a route on the globe | the globe turns along, a counter runs with it |
   | here much, there little | dots on a map, the AREA is the number | all grow on one clock |
   | parts of a whole | one bar cut in 2 to 4 pieces | the pieces come in one after the other |

   More than 7 bars: show the 5 largest and "all others". More than 3 lines: one strong, the rest grey.
3. **Keep it honest while it moves.** Bars start at 0, always. A line may start higher, then the picture says so in words. Years that are missing leave a
   gap in the distance. One axis only. While things grow, show only values that are true: a bar that is still running is grey in its number, a line gets its number when it has arrived. Say in small
   letters what is not exact. Never hide the year in which it went down.
4. **One strong colour**, for the thing in the title. Everything else quiet blue-grey. Names stand at the bar or at the end of the line, never in a legend at the
   side: nobody can look there and at the motion.
5. **Time:** 0.7 s the empty chart with title, so that people know what is coming; 4 to 5 s of growth; at least 2 s of rest with all numbers. For a table of
   people's work or money, 3 s.
6. **Source on screen**, from the first picture to the last: who, what, when looked up. Invented numbers are called invented there, too.
7. **Make it.** Try `python3 scripts/moving_chart.py demo OUT` and `python3 scripts/moving_map.py demo OUT`, then change the CSV files they leave there:
   ```
   #kind: bars
   #title: Tuesday is the quiet day at Nook & Kettle
   #what: Cups sold in one ordinary week in October
   #unit: cups
   #source: own till, 5 to 9 October 2026 (invented example)
   #light: Tue
   day,cups
   Mon,142
   Tue,61
   Wed,128
   Thu,150
   Fri,188
   ```
   `#kind: line` takes up to three columns; years keep their true distance. `#mark: 100 the goal` draws a line to compare with. `#size: 1920x1080` for wide. A `|` in the
   title breaks the line. All of it stands at the top of each script.
   A map: `place,lat,lon` in the order of the route, or a fourth column with numbers for places that grow. `#count: 0 11 Day` and `#total: 13560 km` run along.
   One long way turns the globe; several stops, or a short way, are shown from near and stand still. `#zoom: 2` sets it by hand.
   From a spreadsheet: save it as CSV (commas or semicolons, 1,250 or 5,5 are understood), keep only the rows that the title needs.
8. **Maps have their own traps.** The line on the globe is the shortest way, not the road or the real flight: write that. The outlines in `scripts/land.json` are
   coarse (Natural Earth, public domain, small islands are missing); for one country give a finer one with `#land: file.geojson`. Borders are a question of politics in some places: this map
   draws only coasts, and that is mostly the better choice.

No tools at hand? Write for the person: the title sentence, which picture, the rows that stay, the axis from and to, the one strong colour, and the times of step 5. That is enough for any
slide or animation program. Do not ask a picture or video model for a chart: it draws numbers that are not yours.

Inside a longer video: film the chart alone, then use it as one scene, or draw it with `rect`, `path` and `count` in `explainer-video-by-code`. On a web page people
want to touch the numbers: build a live chart there, not a film.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| "So what?" | the title names the table | write what the numbers mean, with a verb |
| "That is a trick" | bars that start at 90, or a cut axis nobody mentions | from 0; or a line, and say where it starts |
| They read nothing | everything arrives and leaves | 2 s of rest at the end, more for more numbers |
| Names jump about | each name flies with its bar | names stand still from the first picture |
| It wobbles and bounces | springs on data: the bar shows too much for a moment | no bounce on anything that is a number |
| The large dot looks four times too large | the width is the number | the area is the number (the script does that) |
| Red and green, and some see one colour | about one man in twelve sees them alike | one strong colour against grey, and the name beside it |

## Look

Stop the film at three places: 1 s, the middle, the last second. At 1 s: is it clear what is measured? In the middle: is every number on screen true or marked as running?
At the end: measure two bars with a ruler, they must have the ratio of their numbers. Is the source readable on a phone? Do names lie on each other or on a line?
Score: the title is a sentence that the numbers prove 3, honest axis and source 3, readable on a phone 2, the motion itself tells something 2. In the example of the planets, the short years stop and Mars runs on
past "one Earth year": that is the last point. Without it, a still picture is better.

## Works well with

`explainer-script` (a chart is one scene of it), `explainer-video-by-code`, `voice-over-and-captions`, `motion-basics`, `thumbnails-posters-and-covers`
(the last picture is a good cover), `words-that-work` (the title), `frontend-design` (a live chart on a page).

Always: no numbers that point to a single private person; brands only with the owner's right; no invented number without the word invented on the
picture; nothing sexual or unfit for children; say when a part was made by AI where the law or the place asks for it.

Tried: Python 3.13, Pillow 13.0, numpy 2.5, ffmpeg 6.1: bars, lines, a line axis that does not start at 0, a route over the date line, growing places with coarse and with own outlines. The numbers of the
planets are from NASA's Planetary Fact Sheet, the flight from Guinness World Records and USGS, looked up in December 2026. Not tried: dots much closer together than 200 km (the coasts are too coarse), one bar cut in pieces (no script for it), Windows, macOS, a table with more than about 12 rows.
