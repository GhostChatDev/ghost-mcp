---
name: music-video-and-beat-cuts
description: "Make a music video: find the beat of a song and plan which picture comes when, on the beat and against it. Use when someone has a song and wants a video for it, wants clips or photos cut to music, asks why the cuts feel off, or wants the words of the song on the screen (a lyric video). A script finds beat, bars and parts of the song and writes a cut list with exact times. Also a plan to use without any tools."
---
# Music video and beat cuts

At the end there is a cut list (from, to, which picture, why) that fits the song to the frame, and a film with pictures that come back.
The rule behind it: the ear sets the beat, the eye breaks it now and then. Cuts on every single beat are the quickest way to boring.

## Do it
1. **Write the song in one sentence and pick one picture for it.** Not what the words say, but what it feels like, as a thing that can be filmed. Song about waiting for somebody: `a lamp on a dark hill that somebody keeps lit`. This is picture **A**. It comes at the start, at each chorus and at the end, each time a little different.
2. **Find beat and parts** (needs the song file):
   ```bash
   python3 scripts/beat_cuts.py demo out/             # a made-up song, its cut list and a rough film
   python3 scripts/beat_cuts.py plan song.mp3 out/ 25 6
   python3 scripts/beat_cuts.py click song.mp3 out/cuts.json out/click.wav
   ```
   25 is the pictures a second of your film, 6 how many different pictures you have. Listen to `click.wav`: the high tick must fall where you would count "one". Ticks twice too fast or slow? Add the right number of beats a minute at the end of `plan`.
   No tools: tap along for 15 s and multiply by 4. A bar (4 beats) lasts `240 / beats a minute` seconds: 2.4 s at 100, 2.0 s at 120. Ask for the times where verse and chorus start.
3. **Plan by parts, not by beats:**

   | Part | Shot length | Pictures | Movement |
   |---|---|---|---|
   | Quiet start or break | 2 bars or more, 4 to 6 s | one, A or something empty | almost still, slow push |
   | Verse | 1 bar, about 2 to 2.5 s | new ones, tell the story | slow, sideways |
   | Chorus | 2 beats, about 1 s, one held for a bar | A first, then the strongest | faster, towards us |
   | Last bar | hold until the sound is gone | A, changed | stop |

4. **Go against the beat on purpose**, about 1 cut in 6, each with a reason: half a beat **early** so that the new picture pulls the next beat in; **hold** through a chorus start when a face is at its strongest; let something **in** the picture hit the beat (a door, a step, a drop) and do not cut at all. By accident late is always wrong: put a cut exactly on the beat or 1 frame before it, never after.
5. **Few pictures, coming back.** 5 to 8 places for a 3 minute song. When one returns, change one thing: closer, later in the day, another person in it, the lamp now out.
6. **Make the pictures.** Ask for each letter once, 2 to 3 s longer than its longest shot, all with the same look line. Then cut to the list.
7. **Join:** put start, end and picture of `cuts.csv` in the plan of `edit-phone-footage`, `"sound": 0`, or in any editor. Then lay the song under it:
   ```bash
   ffmpeg -n -i cut.mp4 -i song.mp3 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest music-video.mp4
   ```

### A whole small example
Song "Lamp on the Hill" (made up): 108 beats a minute, a bar is 2.2 s. The first half of the list the script gave, with the pictures filled in:

| From | To | Picture | What is seen | Words on screen |
|---|---|---|---|---|
| 0.0 | 4.8 | A | lamp on a dark hill, camera sinks slowly | |
| 4.8 | 7.0 | B | road from a car, white marks run under us | I left a lamp |
| 7.0 | 9.2 | C | rain on a train window, one light far off | on the hill tonight |
| 9.2 | 11.4 | D | walker, low sun behind, left to right | so the road |
| 11.4 | 13.6 | E | birds leave the wires one after the other | would know your name |
| 13.6 | 14.8 | **A** | the same lamp, now it beats with the drum | Come home |
| 14.8 | 15.8 | F | the flame, very close | Come home |
| 15.8 | 18.1 | B | the road, faster: held a whole bar | by the small light |
| 18.1 | 18.9 | C | rain; leaves half a beat early | come home |

Prompt for A, to copy: `A single old paraffin lamp stands on a bare hill at night, seen from below, tall grass bending in the wind, its warm light only reaches a few metres, deep blue sky with thin cloud. The camera sinks slowly until the grass covers the lower third. The lamp stays lit and in the same place. No people, no text.`
For its return: `The same hill and lamp, same angle, grey first daylight, frost on the grass, the flame is small now, a second pair of footprints leads up to it. Camera still.`

### Words of the song on screen
Show a line when it is sung, never before; let words come in twos on the beat. At most 6 words at a time, letters at least 5 % of the picture's height, always in one place, clear of the lower 22 % on upright phones. Leave out "oh" and "yeah". In a real lyric video change place or size only at a new part.
You need the right to use song and words. Your own song, a song made for you, or a licence; a short piece is not free either.

## Good and bad
| People notice | Why | Mend it |
|---|---|---|
| Tiring, like a hammer | a cut on every beat all the way | verse by the bar, and hold one shot in the chorus |
| "Something is late" | cuts 1 to 3 frames after the beat | move all cuts 1 frame earlier; listen with the click file |
| Chorus feels no bigger | verse already had the best pictures and speed | keep A, bright light and movement towards us for the chorus |
| Slide show | every picture is new, none returns | fewer places, A comes back three times |
| Pictures say the words again | "rain" shows rain | show what happens because of it: wet shoes on a heater |
| Drifts away after a minute | even spacing used on a live band | use the times in `beats`, not a fixed step |

## Look
Look at `beat-map.png`: do the coloured parts start where you hear them start? Is the row of letters even dull to look at, or does it breathe: long, long, short, short, long? Then make a sheet with one frame of each shot. Cover the letters: can you see where the chorus is? Watch once without sound, it should still have a rhythm; watch once and clap on "one".

Score: 10 = you feel the chorus coming in your stomach, picture A means more the third time than the first, and no cut can be moved without loss. 7 = everything is on time and nothing surprises. 4 = nice clips with a song under them. Mend the part where you look away first.

Always: singers and other real people are shown, and their voices used, only with their yes; no copied voice of a known singer. No sexual pictures, no children in anything unfit, brands only with the owner's right. No fast flashes: more than three a second can make people ill. Say it was made by AI where the law or the place asks for it.

## Works well with
`music-and-song-prompts` for the song, `video-shot-prompts` and `storyboard-and-shots` for the pictures, `one-look-for-a-whole-project` and `film-look-and-colour` so that they belong together, `edit-phone-footage` to join, `titles-and-text-motion` for the words.

Tried: script with Python 3.13, numpy 2.5, Pillow 13, ffmpeg 6.1 on made-up songs with a known beat, 64 to 140 beats a minute: tempo right to 0.1, every beat within 6 ms, all five parts found. At 174 it first found half the speed, right again with the number given. A song whose tempo wavers by 3.5 %: beats within 17 ms. In the rough film all 19 cuts sit on the planned frame.
Not tried: recorded songs by real bands, songs in 3/4 (the script counts in fours), songs with no clear hits, the prompts on a paid video model. Always check by ear.
