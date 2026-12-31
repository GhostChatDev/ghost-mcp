---
name: storyboard-and-shots
description: "Turn an idea into 5 to 12 planned shots with length, sound, words and price, before any clip is paid for. Use when someone wants a film, an advert or a story in video, asks for a storyboard or shot list, or has clips that don't fit together. Draws the storyboard and plays it at its true speed."
---

# Storyboard and shots

At the end you have a table of shots, a drawn sheet, a moving rough cut with the right lengths, the finished words for each shot, and a price that the person said yes to.

## Do it

1. **One sentence.** "Somebody wants something, and in the end ... has changed." For the example: a broken umbrella lands in a bin, and in the end it is the brightest thing in the square. No change between beginning and end: no film yet, ask or offer three.
2. **One thing that goes through all shots**: a colour, an object, a sound. Here: mustard yellow.
3. **Write the last picture first**, then the first, then the way between. The shots do these jobs:

| Job | Shots | Part of the time |
|---|---|---|
| Where are we, and what is wrong or odd | 1 to 2 | a fifth |
| Somebody does something | 2 to 6 | half |
| The turn: the picture everybody will remember | 1 | a tenth, short |
| What is different now, and one line of words | 1 to 2 | a fifth |

4. **Fill the table**, one movement in each shot. Sizes: very wide (place), wide (whole body), medium (from the hip), close (face or thing), very close (eye, needle). Next to each other, go two sizes up or down, or change the angle by at least 30 degrees. One small step looks like a mistake.
5. **Choose the joins**, before making anything:

| Join | What it is | When |
|---|---|---|
| cut | simply the next picture | nearly always; best in the middle of a movement |
| match | same shape or movement in the same place | needle goes up, umbrella opens up |
| through | something fills the picture, the next begins with it | yellow cloth to yellow from above; also hides a jump |
| sound first | we hear the next place 0.5 s before we see it | the shop bell over the wet street |
| fade | slowly over into the next, 0.5 to 1 s | time goes by; at most once |

6. **Keep things the same.** Write one line for each person, thing and place ("cast") and put the very same words into every shot. Make one picture of each first and start the clips from it. Fix the hour and the side the light comes from. If she walks to the right in shot 2, she walks to the right in shot 6.
7. **Give each shot a time.** 2 to 5 s are usual. Words on the picture need 0.8 s and 0.35 s more for each word. Spoken: at most 2.5 words a second.
8. **Add the price.** Seconds made x price of one second x tries. Models have a shortest clip: a shot of 2 s is often made as 4 s, paid as 4 s, and cut. Count two tries, three for people. Mark what needs no model at all: a still picture that moves a little (`picture-to-video`), a title made by code (`titles-and-text-motion`), something filmed with a phone.
9. **Show the sheet and the rough cut, say the price, and wait for a yes.** Then make the hardest shot first: if it doesn't work, only the plan has to change.

## The example

"Second Rain", 25 s, for an invented umbrella repair shop:

| # | s | Size, camera | One movement | Sound | Words | Join |
|---|---|---|---|---|---|---|
| 1 | 3 | wide, fixed | a yellow umbrella lies inside out in a street bin, wind turns it once | gust, rain on tin | | cut |
| 2 | 3 | medium, fixed | seen from behind, a woman stops and lifts it out | steps stop | | sound first |
| 3 | 4 | close, push in | the mender holds the cloth against the lamp, light falls through the tear onto his cheek | bell, low hum | | cut |
| 4 | 3 | very close, fixed | a needle comes up through yellow cloth, the thread pulls tight | thread in cloth | | match |
| 5 | 2 | close, fixed | the umbrella opens towards us until all is yellow | one soft whump | | through |
| 6 | 5 | very wide, follow | from high above, the yellow umbrella crosses a square between grey ones | rain, music opens | | cut |
| 7 | 5 | close, fixed | it hangs at the shop door, one drop falls | drop, bell, quiet | Broken is not finished. | end |

With 2 credits a second, clips of at least 4 s and two tries: 100 credits. Shot 7 is a still picture that moves a little and costs one picture.

## The scripts

```
python3 scripts/storyboard.py demo OUT          board.json, board.png, shots.txt of the example
python3 scripts/storyboard.py my.json OUT       yours: checks it, draws it, adds up the price, writes the words for each shot
python3 scripts/animatic.py my.json OUT         plays it at its true speed: GIF, and mp4 to lay music or a voice under
python3 scripts/sketch.py demo OUT              all 24 little drawings a plan can use: person, animal, house, cloud ...
```

Begin with the `board.json` of the demo and change it. What the fields mean:

| Field | Meaning |
|---|---|
| `shape`, `target_seconds`, `accent` | "16:9" or "9:16", wanted length, the one strong colour as #rrggbb |
| `price_per_second`, `price_unit`, `tries`, `shortest_clip`, `longest_clip` | look them up for the picked model; the numbers in the demo are invented |
| `cast`, `look` | the lines that come back word for word in each shot |
| `size`, `seconds`, `action`, `camera`, `join` | needed in each shot. Camera: still, push-in, pull-back, pan, tilt, orbit, follow, rise |
| `sound`, `words`, `say`, `cast`, `make` | `words` are on the picture, `say` is spoken. `make`: model, picture, code, phone |
| `draw`, `arrow`, `picture` | little drawings, back to front: `["sea", {"sun": [0.7, 0.2, 0.3]}]`, as [x, y, size] from 0 to 1; red arrow of what moves [x1, y1, x2, y2]; or your own picture |

"MEND" stops: a person without a cast line, words that nobody can read in time, a clip too long. "LOOK" is a hint, for example two shots of the same size side by side. Another shape needs other places for the drawings: look at the sheet and move them.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| Nice pictures, no film | nothing changes from first to last | write the sentence of step 1 again |
| Every shot feels the same | same size, same length | one very close, one very wide, one of under 2 s |
| Her coat is another one | the words changed between shots | copy the cast line, start from one picture |
| It drags in the middle | two shots do the same job | take one out: the rough cut shows it at once |
| The join jumps | small step in size, light from the other side | two sizes apart, or a "through" join |
| The money is gone at shot 4 | began with the easy ones, no price | hardest first, price before the yes |

## Look
Look at the sheet from two metres away, or very small: does the film tell itself without reading? Then play the rough cut with the sound off, and once with music. Look for: a drawing you are tired of before it goes, words that go too fast, two joins in a row that look alike.
A 10: somebody who never heard the idea tells it back to you from the drawings alone. First mend the weakest shot, often by taking it out.

## Always
No sexual pictures. No real person's looks, acts, words or voice without their yes. Brands only with the owner's right. No children in anything unfit. Say it was made by AI where the law or the place asks for it.

## Works well with
`video-shot-prompts` (better words for each shot), `same-character-every-time`, `picture-to-video` (start pictures and joins), `short-video-people-finish` (upright and short), `voice-over-and-captions`, `music-and-song-prompts`, `one-look-for-a-whole-project`. A film drawn by code: `explainer-video-by-code`, or `ghost-cinematics` for three.js.

Tried: all three scripts with Python 3.13, Pillow 13 and ffmpeg 6.1, wide and upright, also with a plan "how rain forms" of 5 shots; sheet and rough cut looked at.
Not tried: making the seven clips with a paid model. Real prices differ, the demo's are invented.
