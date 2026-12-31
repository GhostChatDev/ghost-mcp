---
name: sound-effects-and-mix
description: "Choose and describe sound effects and mix them with voice and music so that every word is heard. Use when a video, game, app or podcast needs whooshes, clicks, hits, rain or room sound, when the music is louder than the speaker, when sounds click or crackle, or when someone asks how loud things should be, for ducking, layers or clean ends."
---
# Sound effects and mix

At the end you have a list of sounds with times, words to order each one (or a script that makes simple ones), and one
mixed file where the voice stays clear. The script measures loudness, peaks, voice over music and the ends.

## Do it

1. **Look at the film without sound** and write a list: second, what one sees, what one must hear. Three kinds:
   - **Place** (1 per scene): the sound of the room or street, very low, from the first to the last frame. True silence sounds broken.
   - **Touch** (2 to 5 per scene): steps, cloth, a cup, a key press. It makes drawn or generated pictures real.
   - **Turn** (1 or 2 in 10 s): whoosh, hit, chime. Only where something changes for the story. More, and nobody hears them.

   | Second | One sees | One hears | Kind |
   |---|---|---|---|
   | 0 to 12 | small workshop, rain at the window | rain on a skylight, a fridge far away | place |
   | 1.4 | hand puts down a cup | thick cup on wood, a drop of tea | touch |
   | 6.0 | lamp goes on, the title | 2 s before: rise. At 6.0: dull hit with a glass ring | turn |

2. **Sound at the exact frame.** A hit comes with the picture or up to 0.04 s after it, never before. A whoosh has its loudest
   moment when the thing is fastest. A rise ENDS on the cut.
3. **Describe a sound by what happens**, in this order: thing + material + force, room, how near, how it ends, length, "no music, no voice".
   Good words: thud, clack, rustle, hiss, creak, slosh, crackle, ring, scrape; dry, wet, hollow, dull, brittle, woolly.
   Ready to copy:
   - "A heavy book falls flat on an old wooden floor in an empty room. One dull thud, a puff of air, a short rattle of a window. Close. 1.5 s, no music."
   - "A paper kite passes very close from left to right: a flutter that turns into a soft whoosh. 0.7 s, nothing after it, no music."
   - "Rain on a tin roof heard from under a blanket. Even, no thunder, single drops from a leaking gutter on the right. 20 s, the same loudness from start to end, can be looped."
   - "An old freight lift stops: a tired electric hum sinks, chains slack, one clank below. Big concrete shaft, long echo. 4 s."
   - "A button in an app: a fingernail taps a small ceramic tile, dry, friendly, 0.08 s. No echo, no beep."
   - "Something was saved: two notes upwards on a glass and a wooden bowl, the second one softer, 0.6 s."
   - "It did not work: a soft wooden double knock that sinks a little, like shaking one's head. 0.4 s, not an alarm."
   - "A crowd of about 30 people in a stairwell sees something surprising: breath in, half a second of silence, one person laughs. 4 s, no words to be understood."
4. **Build big sounds from 2 or 3 layers**, each with its own job: a snap (the first 0.05 s, high), a body (middle and low), a tail
   (room, 0.5 to 2 s). One layer in each height, else it turns to mud. Same moment for all.
5. **Simple ones by code:** `python3 scripts/make_sounds.py demo out` makes click, pop, whoosh, rise, hit, chime, wrong and rain.
   One alone, deeper and longer: `... make_sounds.py one out whoosh --long 0.9 --pitch 0.7 --seed 4`.
6. **Set the loudness.** LUFS is loudness as the ear takes it; a smaller number (-20) is quieter than a bigger one (-14).

   | What | Start with |
   |---|---|
   | Voice alone | -16 LUFS |
   | Music under the voice | 14 to 18 lower than the voice |
   | Music in the pauses | 6 to 10 higher than under the voice |
   | Place | 25 to 30 lower than the voice |
   | Effects | as loud as the voice when alone, at least 6 lower under words |
   | Whole, for the web | -14 LUFS, highest peak -1 dB; for spoken shows -16 |

7. **Ducking: music makes room for the voice.** Down by 10 dB, starting 0.25 s BEFORE the first word, up again over 0.7 s.
   Gaps under 0.4 s stay down, else the music pumps. Bring it back only in real pauses.
8. **Mix and measure:** `python3 scripts/mix.py mix out voice.wav music.wav effects.wav`. The three files start at the same moment
   (put silence in front of late ones). Under a very quiet or whispering voice: `--duck 14`. Read what it says, look at `out/mix.png`.
   No Python, but ffmpeg:
   `ffmpeg -i voice.wav -i music.wav -filter_complex "[0]asplit[v][k];[1]volume=-8dB[m];[m][k]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=700[d];[v][d]amix=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]" -map "[a]" -ar 48000 mix.wav`
9. **Clean ends.** Cut a sound where it is silent, or fade: 0.002 to 0.01 s in, 0.02 to 0.3 s out. Music out over 1.5 to 3 s, or on its
   last chord. Then put it under the film: `ffmpeg -i film.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k out.mp4`

In apps and games: every sound can be switched off, nothing starts before the first tap, three sister sounds in turn (`--seed 1, 2, 3`)
for things that happen often. Sound is never the only sign: show it too.

Always: use only sounds you made or may use, and keep the proof. No recognisable jingles of brands. No voice copied without that
person's yes. Nothing sexual. No false sirens or emergency calls in ads. Say it was made by AI where the law or the place asks for it.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| "What did she say?" | music in the same height as the voice, too little ducking | `--duck 14`, music without a tune in the middle, or fewer players |
| Music breathes up and down | it comes back in every small gap | keep it down in gaps under 0.4 s, rise over 0.7 s |
| A tick at the start or end | cut in the middle of a wave | the fades of step 9 |
| Cheap, like a slide show | a whoosh on every cut | keep two, put touch sounds in place of the rest |
| Big hit sounds small | one layer, or everything before it was loud too | snap, body, tail, and 0.3 s of near silence before it |
| Fine on headphones, gone on the phone | only deep tones, or left and right cancel | add a layer from 200 to 2000 Hz; the script checks one speaker |
| Crackles after upload | peaks at 0 dB | highest peak -1 dB or lower |

## Look

Open `mix.png`. The white line must be down before each yellow block begins; the effects stand in the pauses or on a cut; the line at
the bottom stays near the target under all words. Then listen on a phone at a quarter of its loudness: every word clear?
Score out of 10: 4 for the words, 2 for effects on the right frame, 2 for place and touch, 1 for clean ends, 1 for the measured
levels. A 10 is a scene where one sees more than was drawn. Mend the words first, always.

## Works well with
`voice-over-and-captions`, `music-and-song-prompts`, `short-video-people-finish`, `titles-and-text-motion`, `coding-lesson-video`, `motion-for-apps-and-sites`

Tried here: both scripts with Python 3.13 and numpy 2.5; the loudness is the same as ffmpeg 6.1 measures, to 0.1. The voice of the
demo is made by code and says nothing. Not tried: the ordered sounds in a real sound service, and listening by human ears.
