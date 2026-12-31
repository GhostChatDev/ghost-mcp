---
name: coding-lesson-video
description: "Make short videos that teach code: it types itself, the line that matters lights up, the result stands beside it. Use when someone wants a coding tutorial, a programming short for the phone, 'explain this function in a video', a bug and its fix shown step by step, or a clip for a course. Large letters, calm pace, and every result really comes from running the code."
---
# Coding lesson video

At the end you have a film of 15 to 90 seconds in which one small program is written, goes wrong, is looked into, and is mended. Readable on a
phone at arm's length, and true: the results on screen come from running the code.

## Do it

1. **One lesson, one mistake.** Finish this sentence first: "After this, she will never again wonder why ___." Good: "why my total is only the last
   price". Too big: "how loops work".
2. **Make the program tiny.** 3 to 7 lines, at most 24 letters a line for a tall phone picture (never over 32), about 40 for a wide one. Real words as names: `prices`,
   `total`, not `arr`, `x`. Cut everything that is not the lesson: no imports, no error handling, no comments that say what the line says.
3. **Let it go wrong before it goes right.** People remember the mending, not the finished code. Pick the mistake a beginner makes on day three.
   The best kind gives no red text, only a wrong answer.
4. **Order of the steps** (17 seconds in the example; the same order fills 60):

   | Step | Seconds | What is seen | What is said |
   |---|---|---|---|
   | Want | 1 | an empty card, one question | "Three prices. What do they cost together?" |
   | Write | 4 | line after line, 0.2 s rest after each | nothing more; let them read |
   | Run | 2.7 | the slip with the result slides out, the page turns red | "It runs. No error. But the answer is wrong." |
   | Look inside | 2.5 | all lines dim but one; boxes show the values change | "Watch the box total. It forgets every time." |
   | Mend | 2.5 | only the changed signs go red, then green | "One sign mends it: += adds on top." |
   | Look again | 2 | the same boxes, now 4, 11, 16 | "Now the box remembers." |
   | Run | 3 | the result, the page turns green, rest | "4 + 7 + 5 = 16" |

5. **Pace.** Typing 18 to 24 letters a second when nobody speaks, 12 to 15 when a voice reads along. Never film real typing with its pauses. A new
   line: 0.2 s rest. A wrong result: 1.5 s rest. Every sentence on screen stays at least 0.3 s for each word; the script names each step that is too short.
6. **Mark one line at a time**: a bar behind it, the others at 40 % strength. If two lines must be seen together, the program is still too long.
7. **Write the steps as JSON** and film them: `python3 scripts/lesson.py my-lesson.json OUT`. First try `python3 scripts/lesson.py demo OUT`, it makes the table
   above and leaves `demo.json` to change. With `--at 3,8.5` you get only these seconds as pictures.
   ```json
   {"size": [1080, 1920], "fps": 30, "language": "js", "steps": [
     {"say": "Two tickets at 5.\nWhat do I pay?", "type": ["let price = \"5\";", "let all = price + price;", "console.log(all);"]},
     {"say": "Fifty-five?", "run": "55", "good": false, "note": "should be 10", "hold": 1.6},
     {"say": "The quotes make 5 a word.\nWords are glued, not added.", "mark": 1, "hold": 3.3},
     {"say": "Without quotes,\nit is a number.", "change": 1, "to": "let price = 5;", "hold": 1.2},
     {"say": "Ten. Enjoy the film.", "run": "10", "good": true, "hold": 1.8}]}
   ```
   | In a step | Does |
   |---|---|
   | `say` | the line above the code; `\n` breaks it; two lines of about 26 letters |
   | `type` | writes new lines at the end; `speed` = letters a second |
   | `run` | what it prints, or its error; `good` true or false; `note` under it |
   | `watch`, `names`, `each` | the line, the names in it: their values each time it has run (Python; for others give `values` by hand) |
   | `change`, `to` | line number and how it reads then; only the difference is coloured |
   | `mark`, `hold` | lights one line; keeps the picture for so many seconds |

   `"seconds": 17` at the top gives the last picture the time that is left, and stops if the steps need more.
8. **Results are not typed in, they are proved.** The script runs the code (Python, or JavaScript with node) and stops when the slip would show something
   else. For other languages use `--no-run`, run it yourself and say in the text of the post which version you used. Run only code you wrote or read.
9. **Voice:** one sentence for each step, spoken after the picture has changed, not before; here the eye is first. See `voice-over-and-captions`.

Colours: keep to five on a dark card: words of the language pink, names of functions blue, text yellow, numbers green, everything else nearly white. Use the same
five in every video of a course. `scripts/highlight.py` does this for Python and JavaScript; for another language change its list of words.

No tools at hand? Give the person the table of step 4 filled in for their code, the words for each step, and the code before and after. That is a full
plan for a screen recording: letters at 28 points or more, window as narrow as the longest line, all else closed.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| "I could not read it" | 80 letters in a line, a whole editor on a phone | shorten names and lines until letters are 55 px high in a picture 1080 wide; that is 24 letters a line |
| They got lost | the whole file is shown at once | write it line by line, or dim all but one line |
| It is boring | everything works at once | show the mistake first, mend it after |
| "Mine does not do that" | the result was typed, or an old version | let the script run it; name the version |
| They saw THAT it changed, not WHAT | the whole line is replaced | colour only the changed signs, red for 0.5 s, then green |
| The red page scares | red stands for too long | 2 seconds, then calm colour again while you look for the reason |
| Cannot tell good from bad | only red and green | cross and tick are always there too, and the note says what it should be |

## Look

Open `lesson-sheet.png` at the size of a phone, or `lesson.mp4` on a phone at arm's length. Read each line aloud: fast enough? Then ask somebody who
does not code: "What was wrong?" They should be able to point to the line.
Score, two points each: letters large (55 px or more of 1080); one mistake, one change; result beside the code and proved; one thing lit at a time; a viewer
can say the lesson in one sentence. 10 = all five, and the mending is a small surprise.

## Works well with

`explainer-script` (longer lessons), `explainer-video-by-code` (drawing what a program does, or joining lessons), `voice-over-and-captions`,
`short-video-people-finish` (the first two seconds), `titles-and-text-motion`, `one-look-for-a-whole-project` (a course that looks like one).

Always: no real passwords, keys, names or addresses in the code on screen; other people's code and logos only with their right; a made voice only
with the yes of the person it copies, and named as AI where the law or the place asks for it; nothing sexual or unfit for children.

Tried: Python 3.13, Pillow 13.0, ffmpeg 6.1, Node 22: the tall Python lesson and two JavaScript ones, one of them wide; a wrong result
is refused. Not tried: other languages than these two, on a real phone, Windows and macOS (it takes the first fixed-width font it finds).
