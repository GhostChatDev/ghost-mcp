---
name: titles-and-text-motion
description: "Moving titles, name lines and spoken words for videos: what to write, how it moves, how long it must stand. Use when someone wants a video intro, opening title, a name under a speaker, lower third, moving text, lyrics or words that appear as they are spoken, or text on a phone video that is not covered by buttons. Gives a web page with its own clock that is filmed picture by picture."
---
# Titles and text that moves

You end with a video, or a see-through layer to put over your own video, whose words can be read, stand in the safe part of the picture and move because of what they mean.
No tools? Then give the person the title, the table of times and the words to copy below.

## Do it

1. **Write fewer words.** Title: 1 to 5 words. Under it at most 8. A name line has two rows: the name, and one true thing about the person that makes you want to listen. "has raked salt for 41 summers" beats "Senior salt expert".
2. **Give the words one motion that comes from their meaning.** If the motion would fit any other title, throw it away.

| Words | Motion | Time |
|---|---|---|
| What the tide leaves | a bright line of water runs along underneath, and letters stay where it has been | 1.1 s |
| We wait for it | "wait" grows wider for as long as the speaker holds the word, "it." drops into place | 1.1 s |
| The last bus | all letters stand but the final s; it comes running 0.7 s later, a little too far, and steps back into line | 1.5 s |
| Nobody told Ruth | the name is left out as a hole, two seconds long, then it appears smaller than the rest | 2.4 s |
| Seventeen stairs | the word climbs by one letter each beat, the camera never moves | 2 s |
| Cold kitchen | the letters are clear only where a warm breath has touched the glass | 1.8 s |
| Again | the word does the same small fall three times, each time a little less sure | 2.1 s |

3. **Give each text enough time.** Standing still and complete, for at least `0.4 s + letters / 17`, never under 1.2 s. 20 letters need 1.6 s, 50 letters need 3.3 s. Read it aloud twice: if you can't, it is too short.
4. **Times for the moves** (seconds): title comes 0.6 to 1.2, name line 0.45 with the second row 0.1 later, all go in 0.25 to 0.4. Text over a talking person: start 0.5 to 1 s after the person is first seen.
5. **Spoken words.**
   - Take the start of each word from the sound file or a caption tool. Put the number in the list. Never guess from the script.
   - The move starts 0.07 s before the sound, so that the word stands when it is heard. A little early feels right, a little late feels broken.
   - 0.15 s is the least between two words. If the speaker is faster, show two or three words together.
   - Mark one word in a sentence, not each one. The finished line steps back to 45 percent when the next line starts.
   - After the last word it stands at least 0.6 s.
6. **On a beat**: one beat is `60 / tempo` seconds. At 30 pictures a second: tempo 90 is 20 pictures, 100 is 18, 120 is 15. Land the big word on beat 1, let the other beats go by. A change on each beat is tiring after 5 seconds.
7. **Keep the edges free.** Wide video: 5 percent on all sides. Tall phone video, as a starting value: 13 percent at the top, 22 at the bottom, 13 on the right, 7 on the left, because apps lay names and buttons there. It differs from app to app, so look at one real screen of that app.
8. **Size.** Smallest text on a wide 1080 picture: 38 px. On a tall 1080 x 1920 picture: 44 px. Light words over a busy picture get a soft dark shade behind them, not an outline.
9. **Build and film it.** Change `SHOW` in `scripts/titles.html` (texts, seconds, places) and `drawBack()`.

```
export NODE_PATH=$(npm root -g)          # if playwright is installed globally
node scripts/film.mjs demo OUT                                         # example, sheets and all checks
node scripts/film.mjs sheet my.html look.png                           # look first; add --size 1080x1920 for a phone
node scripts/film.mjs film my.html talk.mp4 --sound voice.wav          # then film
node scripts/film.mjs film my.html tall.mp4 --size 1080x1920
node scripts/film.mjs film my.html over.mov --clear --from 6 --to 10   # see-through
ffmpeg -i mine.mp4 -itsoffset 3 -i over.mov -filter_complex "[0][1]overlay=eof_action=pass" -c:a copy done.mp4   # lies over it from second 3
```

The page works out each picture from the time alone: `window.film.seek(4.2)` always gives the same picture. So nothing jumps, however slow the computer. Never use timers, chance, or a "previous picture" in it.

### Words to copy when a video model makes the title

Models often misspell. Ask for the place and the light, and lay the real letters over it afterwards.

- `Dawn over flat salt pans, five small heaps of salt, one of them still steaming. The upper left third of the picture stays empty, dark blue and calm for the title. Fixed camera, the only motion is the light coming up. 6 seconds.`
- `A kitchen window at night from inside, fogged over. A finger we never see has just drawn one short line, and a drop runs down from its end. The middle of the glass stays empty for letters. Fixed camera, 5 seconds.`

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "I couldn't read it in time" | the moving part was counted as reading time | count only while it stands still and complete |
| Words come late | they start with the sound | 0.07 s earlier |
| Buttons cover the last line | placed for a wide screen | own places for the tall shape (`tall:` in SHOW) |
| Every word jumps | each one was made special | one special word in a sentence |
| Looks like a slide show | title, name and words all move the same way | one motion each, from the meaning |
| White text gets lost | busy or light picture behind it | soft shade, or a calmer place in the picture |
| Letters shake in the video | filmed from the screen in real time | film picture by picture |

## Look

Make the sheet. Look at: one picture in the middle of each move, one where all stands, one just before it goes. Then one full-size picture at arm's length on a phone. Turn the sound on once and once off: it must work both ways.
`film.mjs demo` and `film.mjs sheet` also check reading time, free edges and that a moment always looks the same; so keep the `check()` part of the page.

Score: reading time 3, contrast and size 2, edges 1, motion fits the meaning 3, rest 1. A 10: someone who sees it without sound can tell what kind of film follows. Mend the lowest first.

## Works well with

`motion-basics`, `voice-over-and-captions` (times of the words), `video-shot-prompts`, `short-video-people-finish`, `explainer-video-by-code`, `one-look-for-a-whole-project`, `scene-director` for a 3D title scene.

Always: say what is true about a person in a name line, use a real name only with their yes, mark words a person never said as an example, no more than 3 flashes in one second, nothing sexual.

Tried here: Node 22, Playwright 1.63.0 with its Chromium, ffmpeg 6.1; wide and tall, with a test tone as sound, and see-through over a test video. The invented film, person and words are ours.
Not tried: a real voice recording, other browsers, the words for video models.
