---
name: voice-over-and-captions
description: "Write spoken text that sounds like a person, and captions (subtitles) that people can read in time. Use when someone wants a voice-over, narration, a script for a video, a podcast or ad with one or more voices, right breaks and hard names, subtitles for a film, an .srt or .vtt file, or says that a generated voice sounds stiff or that captions are too fast."
---
# Voice-over and captions

At the end you have a text for the ear with breaks, speed and hard names marked, and two caption files
(captions.srt and captions.vtt) with at most 2 lines each, checked for reading speed.

## Do it

1. **Count the time first.** Calm English is about 145 words a minute. Leave a tenth of the film without words
   (an explainer that talks nearly all through may take 5 percent more).

   | Film | Words to write |
   |---|---|
   | 15 s | 30 to 34 |
   | 30 s | 60 to 68 |
   | 60 s | 120 to 135 |
   | 3 min | 370 to 400 |

2. **Write for the ear.** One thought in one sentence, 6 to 16 words, then a very short one. Words people say at a
   table. The news stands at the END of the sentence, where the voice lands. No brackets, no "as shown above", no
   "in this video we will". Say what cannot be seen; what can be seen needs no words.

   | For the eye | For the ear |
   |---|---|
   | Our bakery, founded in 1987, offers 24 kinds of organic bread. | Every night at two, somebody here switches on the light. Then we bake. Twenty-four kinds of bread, the same oven since 1987. |
   | In this video you will learn how to repair a flat tyre. | Your tyre is flat. The bus comes in nine minutes. Let's go. |
   | Users can customise notification settings. | Too many beeps? Here is the switch. |

3. **Open with something that has already begun:** a fault, a sound, a question the film answers. Never a greeting.
4. **Mark the text for the voice.** Look what the picked voice can read. These work almost everywhere:
   - a comma is a breath, a full stop a rest, a new line a change of thought. A long break is its own mark: `[pause 0.6 s]`
     or, where the service knows it, `<break time="600ms"/>`; the caption script takes both out. Before the most important word: 0.4 to 0.6 s. Never after every line.
   - numbers, signs and short forms in words: "nineteen eighty-seven", "three and a half", "S R T".
   - a hard name the way it is said, the loud part in capitals: "Nguyen" as "win", "Siobhan" as "shi-VAWN". Ask the
     person how the name is said. The caption keeps the right spelling.
   - one word to stress in a sentence, by its place at the end, not by capitals everywhere.
5. **Describe the voice** in one line: rough age, how near, speed, what the person is doing. Ready to copy:
   - "A woman around sixty, close, dry, telling this over the garden fence while she cuts beans. Slow, 130 words a minute, a smile only in the last sentence."
   - "A man around thirty, a bit out of breath, he has just come in from the rain and really wants to tell you. 160 words a minute, short breaks."
   - "Night radio: a low voice, very near, almost no ups and downs, long rests. She trusts you to listen. 120 words a minute."
   - "A teacher who was bad at this herself. Warm, plain, stresses the verbs, stops for one second after each step. 135 words a minute."
6. **Several people:** each has one habit of speech (Mara asks short questions, Tom tells too much). Not more than 3
   voices in a minute, clearly different in height. Never let them agree all the time. Make each voice alone, file by
   file, then lay them together with 0.2 to 0.4 s between them, and a little overlap when somebody interrupts.
7. **Make the voice in parts of 1 to 3 sentences.** Then only the bad part is made again. Write down each start and end.
8. **Make the captions.** One spoken part in each line, times from the recording:

   ```
   [0:00.8 - 0:06.2] Mara: The lighthouse had been empty for eleven years. So who was turning the lamp?
   [0:06.8 - 0:08.0] [a door creaks]
   [0:18.1 - 0:19.4] Tom: A gull.
   ```

   `python3 scripts/captions.py make script.txt out` writes both files, a preview picture, and says what is too fast.
   Phones held upright: `--chars 32`. Quick adults: `--cps 20`. For children: `--cps 13`. Without times in the text it
   guesses them from 145 words a minute: good for a plan, not for the end. A file from elsewhere: `captions.py check film.srt`.

### Rules for captions
- 1 or 2 lines, 42 letters in a line on wide films, 32 on phones. 1 to 7 s on the screen, a gap of 0.08 s between two.
- At most 17 letters a second, spaces counted. Too fast: shorten the caption, keep names, numbers and the joke.
- Break where one would breathe: after a comma, before "and" or "because". Never leave "the" or "of" at a line's end.
- A caption must not tell the end of the joke before the voice does. Give the last word its own caption.
- Sounds that matter in square brackets: `[a door creaks]`. A new speaker: the name in capitals and a colon.
- White on a dark box of 75 to 80 %. Height of the letters about 5 % of the picture, 7 % above the lower edge; on upright phone
  films put them at about two thirds of the height, over the buttons of the app.

Into the film with ffmpeg. Fixed in the picture, for social media:
`ffmpeg -i film.mp4 -vf "subtitles=captions.srt:force_style='Fontsize=22,BorderStyle=3,OutlineColour=&H40000000,MarginV=26'" out.mp4` (upright films: `Fontsize=11`, `MarginV=85`)
To switch on and off: `ffmpeg -i film.mp4 -i captions.srt -c copy -c:s mov_text out.mp4`. On a page:
`<video controls src="film.mp4"><track kind="captions" src="captions.vtt" srclang="en" label="English" default></video>`

Always: no copy of a real person's voice without that person's yes, no words put in a real person's mouth, no invented
customers who praise something, nothing sexual. Say that a voice is made by AI where the law or the place asks for it.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| It sounds read aloud | long sentences with side thoughts | cut at each comma, read it to someone, change where you stumble |
| Every sentence has the same tune | all of one length | after two long ones a sentence of 2 to 4 words |
| The voice trips over a name or a number | written for the eye | write it as it is said, only for the voice |
| Breaks like a robot | the same break after each line | one long break in 20 s, in front of the turn |
| Two voices sound like one | same words, same height | one habit for each, a gap in age, another room sound |
| Captions run away | over 17 letters a second | fewer words; the script names the number of letters that fit |
| One word alone in a second line | broken by the machine | both lines about the same length |

## Look

Open `captions-preview.png`: each caption on dark, bright and striped ground. Look for a weak word at a line's end, a line much
longer than the other, a joke told too early. Then watch the film once without sound and once with closed eyes: both times the
story must be clear. Score out of 10: 3 for the first sentence, 3 for the sound of a real person, 2 for captions that never
hurry, 2 for names, numbers and spelling. A 10 is a text nobody notices as written. Mend the weakest first.

## Works well with
`explainer-script`, `coding-lesson-video`, `short-video-people-finish`, `sound-effects-and-mix`, `music-and-song-prompts`, `words-that-work`

Tried here: the script with Python 3.13 and Pillow 13.0, both ways into a film with ffmpeg 6.1, the .vtt on a page in Chromium.
Not tried: a real voice service, and languages written without spaces between words (the script can't cut those).
