---
name: podcast-and-audio-stories
description: "Turn a subject, a text or a file into a podcast episode or a story to listen to: script, two voices, sounds, title. Use when someone says make a podcast about this, make my PDF or notes into a talk I can hear, two people who chat about a subject, a radio play, a bedtime or sleep story, an audio tour, show notes, or says the two made voices sound fake, dull or always agree."
---
# Podcast and audio stories

At the end you have a script in which two people really talk (or one tells a story), one sound file with voices, music and
sounds at the right loudness, a title, and notes with chapters. A made voice is said openly.

## Do it

1. **Settle four things** (guess and say so, if the person doesn't answer): who listens, what do their hands do meanwhile,
   how long, one voice or two. Two voices for "explain me this", one for stories, tours and falling asleep.

   | Length | Words | Parts | Good for |
   |---|---|---|---|
   | 3 min | 400 | 1 question, 1 turn | news of a club, one odd fact |
   | 8 min | 1,100 | 3 | a chapter, a report, a way to work |
   | 15 min | 2,050 | 4 or 5 | a subject with two sides |
   | 25 min | 3,400 | 5 or 6 | only if something is at stake in every part |

2. **From a file:** read all of it, then write down only the 3 things that made you stop, each with its page. For each: what one
   thinks before, what is true, one example you can hear or touch. The rest stays in the file. Every number is looked up a
   second time. What isn't in the file and isn't checked is not said, or it is said as a guess.
3. **Build the episode:**
   - **0:00 the odd thing**, already going on. No greeting, no "today we talk about".
   - **0:20 the question** in under 12 words, and who is speaking.
   - **Parts:** each begins with a guess, meets a doubt, ends with something new to ask. After two thirds: the moment when it looks wrong or hopeless.
   - **The end is a picture or an act**, not a summary: "Go and listen to your fridge."
4. **Give each voice a job, a wish and a hole in what they know.** Ready to copy:
   - "MARA, 50, was a ship's cook. Knows the subject from her hands. Short sentences, dry. Wants to be believed. Hates big words. Doesn't know the numbers."
   - "TOM, 28, reads everything the night before. Fast, gets carried away, guesses out loud and often wrong. Wants to catch her out. Has never done it himself."
   Never "host" and "expert": one who asks and one who lectures is a schoolbook in two voices.
5. **Write the talk with these moves**, one every 3 or 4 lines, never the same twice running:

   | Move | Sounds like |
   |---|---|
   | Guess wrong | "Because of the salt." "No. I thought so too, for nine years." |
   | Say it back crookedly | "So it's a kind of alarm." "An alarm that eats you. Yes." |
   | Cut in | "It takes about four..." "Four hours?" "Four weeks." |
   | Doubt | "I don't buy that. Who counted them?" |
   | Come back to it | (three minutes later) "And your nine years? Still salt?" |
   | Something real gets in the way | "Wait, the kettle." |
   | Be hit by it | "Oh." `[pause 1.2]` "My mother did that." |

   Lines of 1 to 60 words, and never four of the same length in a row. No "Exactly!", "Absolutely!", "Great question!".
   Nobody tells the other what both know. A stumble every minute or two is enough; more is acting.
6. **Mark the script** for the join (all marks: top of `scripts/make_episode.py`), then check it:

   ```
   title: The Onion Is Not Angry
   # Knife
   MARA: Listen.
   [sound: knock]
   TOM+: You're crying.
   [under: rain 12]
   MARA: I am not crying. I'm being attacked.
   ```
   `python3 scripts/make_episode.py plan script.txt out` tells the length, who talks how much, monologues, empty agreeing, and
   writes each line as its own text file. A whole talk and a whole story: [references/two-scripts.md](references/two-scripts.md).
7. **Make the voices line by line**, each file named by its number (001.wav; from an MP3: `ffmpeg -i 001.mp3 -c:a pcm_s16le 001.wav`). Tell the voice what goes on, not "expressive":
   "Dry, close, she keeps chopping while she says it. Quick, the last word falls." Give the voice service the line before as
   context if it can take it. Names and numbers: `voice-over-and-captions`. Three tries for a line, then change the words.
8. **Join:** `python3 scripts/make_episode.py join script.txt voices out`. An answer comes after 0.24 s, after a question 0.13 s,
   a cut-in 0.22 s early, a new thought of the same voice 0.42 s. Speech ends at -16 LUFS. Own `theme.wav` or sounds go into
   `voices/`. No tools? Give the person the marked script and this line of times.
9. **Title and notes.** Title: the odd thing in 3 to 7 words, true, no number of the episode in front.
   "The Clock That Is Wrong on Purpose", not "Episode 4: About Time". Notes: one sentence with the question (not the answer), chapters
   with times (`out/notes.md`), sources with links, who made it, and the line about the voices.
10. **Say it openly.** In the first minute or at the end, in the tone of the show, and in the notes:
   - "By the way: neither of us exists. Our voices are made by a computer. The facts aren't, they're listed below."
   - "This story was written by [name] and is read by a computer voice."
   Tick the box for made content where the place has one.

## A story for listening

One teller, at most 3 people with names that start with different letters. Begin with a sound that raises a question. For each
place one sound and one thing the skin feels; the ear can't look round, so say again who is there every few lines. One sentence
that returns three times and means something else the third time. Silence before the turn, 1.5 s, not music.
**To fall asleep:** 110 words a minute, the danger is over in the first third, then sentences get longer, quieter and rounder, things
come home one by one, no question stays open, no music at the end, no bell. **For children:** nothing that follows them to
bed, the child in the story mends it alone, 5 to 8 minutes.

Always: no voice of a real person without that person's yes, no invented quotes from real people, nothing sexual, no private things out of a
file the person has no right to share, no advice on health or money that sounds like a doctor's or a bank's.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| "Two robots being nice" | both agree with all | cut every line that only agrees, put in a wrong guess |
| One lectures, one says "wow" | host and expert | a hole in what each knows; at least a quarter for the smaller voice |
| It sounds like table tennis | same gaps, same lengths | cut-ins, one-word lines, one real silence a part |
| Lost after two minutes | facts in a row | one question a part; three facts out, one example in |
| A strange laugh or sigh | asked for "emotion" | say what the person does with the hands instead |
| The voice changes in the middle | lines made with other settings | same voice, same settings, same text in front |
| Music hides words | bed too loud | 14 to 18 dB below the voice; the join does it |

## Look

Open `timeline.png`: a talk has blocks of very different lengths, a few overlaps, no colour alone for more than 30 s, sound under a
tenth of the time. Then listen once while washing up: where did you stop listening? That part is cut, not mended.
Score out of 10: 3 for the first 30 s, 3 for two people one can tell apart by their words alone (cover the names), 2 for true
and checked facts, 1 for sound, 1 for the end. A 10 is an episode one tells somebody about at dinner. Weakest first.

## Works well with
`voice-over-and-captions`, `sound-effects-and-mix`, `music-and-song-prompts`, `thumbnails-posters-and-covers` (the cover), `talking-person-videos`, `short-video-people-finish`

Tried here: both scripts with Python 3.13, numpy 2.5 and Pillow 13.0; four episodes of 1 to 4 minutes (both scripts of the reference too) with ffmpeg's simple built-in
voices; loudness agrees with ffmpeg 6.1 to 0.1.
Not tried: a paid voice service, listening by human ears, episodes over 5 minutes (the script holds the whole sound in memory).
