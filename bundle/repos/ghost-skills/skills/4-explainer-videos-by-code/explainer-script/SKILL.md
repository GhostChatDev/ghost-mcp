---
name: explainer-script
description: "Write the script for a short video that explains one thing clearly: the spoken words and the picture for each sentence, 60 to 180 seconds. Use when someone says 'make a video that explains...', 'how does X work', 'explain my shop or app in a minute', 'write a voice-over', 'why is this video boring or too long', or before any explainer video is drawn, filmed or coded."
---
# Explainer script

At the end you have a table: left what we see, right what we hear, with seconds, sources for every number and a list of what was
left out. Everything after it (voice, pictures, code) follows this table.

## Do it

1. **Fill in five lines before you write a sentence.** Ask for at most two of them, guess the rest and say so.
   ```
   who:       one person, not "everyone". "A baker, 50, who never had a website."
   question:  one question, in her words, with a question mark
   today:     what she believes now, and where it breaks
   after:     what she can say or do when it is over
   length:    60, 90, 120 or 180 seconds
   ```
   Two questions are two videos. If the answer fits in one sentence, 30 seconds are enough: say that.
2. **Count the words first.** A calm voice says 140 to 150 words a minute, numbers count as they are spoken ("365" is four words).
   60 s = 130 to 140 words, 90 s = 200 to 215, 120 s = 265 to 285, 180 s = 400 to 425; the small number leaves room for breaths. Plan about one picture every 4 to 12 seconds.
3. **Find the thing.** Explain with one thing people can touch, and keep it to the end: an orange for the leap day, thunder for
   satellite navigation, a rubber mask for a mirror. Test it: where does the comparison become false? If that place is in your
   answer, take another thing.
4. **Build it in this order.** The example always stands before the rule: people keep a rule only if they have already seen it work.

   | Part | Share | What it does | Words that work |
   |---|---|---|---|
   | The crack | first 5 to 10 s | something she knows, that suddenly does not fit; then the question | "Your mirror twin swaps left and right. But it is never upside down. Why?" |
   | One case | 25 % | the smallest true example, with real numbers or real things | "Point at the window beside you." |
   | The turn | 10 % | the moment it becomes clear, in under 12 words, with silence after it | "That is the only swap a mirror makes: front and back." |
   | The rule | 25 % | now the general sentence, in the words of the case | "Late means far." |
   | The snag | 20 % | the "but what about..." the viewer already has in mind | "But one thing can spoil it." |
   | Take it home | last 5 to 8 s | the first picture again, changed; something to try | "Next storm, start to count." |

5. **Write picture and words side by side, and never the same thing twice.** The voice says why, the picture shows what. Words on
   screen: at most four at a time, and only names and numbers the voice says at that moment. A picture is a thing that DOES
   something: not "satellite", but "one bright bead falls from the satellite to the phone".
6. **Write for the ear.** Sentences of 5 to 14 words, 20 at most. One new word in 20 seconds, and it comes after the thing: first
   show the leftover hours, then call it a leap day. Say "you". Read it aloud; where you breathe in the wrong place, cut.
7. **Leave out, and write down what.** Take out history, names of inventors, exceptions, second examples, "in this video". A thing
   stays only if the turn would not be understood without it. The list "left out" is the plan for the next videos.
8. **Check every fact.** One line for each number: what it is and where from. Look it up in two places or work it out yourself; also
   check the PICTURE (does the season run backwards or forwards? does the wave go down when the air is pulled?). Not found:
   leave the number out or say "about". Money, health and law: say for which country and which date.
9. With Python: `python3 scripts/check_script.py my-script.md OUT` counts the seconds, finds long sentences, scenes without picture,
   empty phrases and numbers without a source, and writes `scenes-1.json` for the skill `explainer-video-by-code`.

### A whole small example (58 seconds, 140 words)

who: anyone from twelve up, on a phone. question: why does a mirror swap left and right, but not up and down?

| s | We see | We hear |
|---|---|---|
| 0 | A woman in a red glove lifts her right hand. Her mirror twin lifts the hand on the same side of the glass. | Raise your right hand, and your mirror twin seems to raise its left. But your twin is never upside down. Why sideways, and not up and down? |
| 11 | A window at the right edge. Both arms swing to point at it: two arrows, the same way. | Let us test it. Point at the window beside you. Your twin points at the same window. Nothing swapped. |
| 19 | Both arms swing up to one lamp: two arrows up. | Point at the lamp above you. Your twin points up too. Still nothing swapped. |
| 25 | She points into the mirror. The two arrows stand nose to nose. A soft knock as they meet. | Now point at the mirror. Your twin points straight back at you. |
| 30 | All other arrows fade. Only the two that face each other light up. | That is the only swap a mirror makes: front and back. |
| 35 | A rubber mask on the glass. A thumb pushes the nose through, it pops out on the other side. | Think of a rubber mask. Push the nose through from behind, until it sticks out the other way. That is your twin. |
| 44 | From above: a ghost of her walks round the edge of the mirror and turns to face us. The glove changes sides at the turn. | So who swaps left and right? We do. In our heads, we walk behind the glass and turn around. The turn swaps the hands. |
| 54 | The first picture again. She winks, the twin winks on the same side. | The mirror never touched your sides. It only pushed you through. |

Left out: rays, angles, "virtual image". Two longer ones, a leap year for families (75 s) and how a phone knows where it is (120 s),
are in `references/worked-scripts.md`, with sources. Read one before you write your first.

### For a shop, an app or a rule at work

Same order, but the case is one customer on one day, with a name you invent: "Ana orders at nine in the evening. At six, the bread
hangs at her door. Who carried it there?" Say what it costs and what it cannot do; that is the snag people have in mind.

### Words to copy, when a chat writes the first draft

> Explain [thing] to [one person] in [90] seconds, [215] spoken words. Table with two columns: what we see (something that moves), what we
> hear (sentences under 15 words). Begin with something she knows that does not fit, then the question. One example with real numbers
> before any rule. Keep one thing she can touch from start to end. Then the snag. End with the first picture, changed. No greeting, no "in this
> video". Under the table: each number with its source, and five things you left out.

Then ask of the draft: which sentence can go and nobody misses it? Take it out, three times.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| They leave after 5 seconds | a greeting, a logo, "today we talk about" | begin with the crack; the logo comes last |
| "Nice, but what was it about?" | two questions in one video | keep the question that hurts, the other one is part two |
| It feels like school | the rule stands before the example | move the example to the front, cut the rule by half |
| They read and do not listen | the sentence stands on screen while it is spoken | one word or number on screen, the rest is a picture |
| The voice runs | too many words for the time | cut words, never speed up the voice; leave 0.3 to 0.5 s after the turn |
| The comparison is remembered, the thing is not | too clever, or a new comparison in each scene | one thing from start to end, and say once what it stands for |
| Someone writes "that is wrong" | a number from memory, or a picture nobody checked | one source line for each number, step 8 for each picture |

## Look

Cover the words: do the pictures alone tell the story? Cover the pictures: do the words alone make sense to somebody in the kitchen?
Then read it to one person and ask: "What was the question? What is the answer?" Both must come back in their own words.
Score, two points each: one question, asked in the first 15 s; example before rule; one thing kept to the end; words fit the time (within
10 %); every number has a source. 10 = all five, and there is no sentence you could take out. Mend the lowest first.

## Works well with

`explainer-video-by-code` (draws and films the table), `coding-lesson-video` (when the thing is code), `charts-and-maps-that-move` (when it is
numbers or places), `voice-over-and-captions` (the voice), `storyboard-and-shots` (when it is filmed or made by a video model),
`idea-finder` (no topic yet), `words-that-work` (title and text for the post).

Always: no real person says or does something here that they did not say or do; brands only with the owner's right; nothing sexual, nothing
unfit with children in it; if a voice or picture is made by AI and the law or the place asks for it, say so.

Tried: `check_script.py` with Python 3.13 on the three scripts (58, 75 and 120 s) and on a bad one that it refuses. The numbers were worked out or
looked up in December 2026. Not tried: the scripts spoken by a real voice (the seconds are counted from words), or on viewers.
