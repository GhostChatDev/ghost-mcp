---
name: find-and-mend-ai-faults
description: "Find what looks wrong in AI pictures and videos and mend it: hands, eyes, teeth, letters, flicker, melted things. Use when someone says something looks off, it looks fake, too many fingers, the text is nonsense, the video flickers or jumps, the clothes change, the feet slide, or asks is this good enough to post, check this before I send it, or how do I fix this made picture or clip."
---
# Find and mend AI faults

At the end you have a short list of what people will notice, in the order in which they notice it, the exact words that mend each, and
a clear answer: use it, mend it, or start anew.

## Do it

1. **Look three times, and write down before you explain.**
   - **2 seconds, small, as on a phone.** Where does the eye go? What feels odd, even without a reason? That comes first on the list.
   - **Big, in this walk:** both eyes, teeth, each hand (count: thumb plus four), where hands touch things, ears and glasses, hair against the ground, letters, the
     thing that is sold, straight lines that pass behind someone, shadows, the four corners.
   - **A video: once normal, once without sound, then frame by frame** at the start, at the fastest moment, when something passes in front, and in the last second.
2. **For a clip, run the finder:** `python3 scripts/find_flicker.py check clip.mp4 out`. It marks one frame out of place (jump), light that trembles (flicker, or patch
   in one place), something that is suddenly other (change), a frame that stands still (stall). Open `out/faults.png`, then `out/shots.png`: each shot at start, middle, end, to
   compare clothes, hair and face by eye. The script can't see hands, feet or slow changes: you do.
3. **Sort by how much people notice**, not by how wrong it is:

   | Class | What | Do |
   |---|---|---|
   | A: seen in 2 seconds | face, eyes, hand in front, big letters, wrong product, a jump, flicker of the whole picture | must go |
   | B: seen when they like it and look longer | hand at the side, teeth, light from two sides, earrings, feet that slide, coat that changes | mend, or cut away |
   | C: seen by people who search | a strange thing far behind, odd bricks, one leaf too many | leave it |

   A class up when it is about money, a person, food, medicine or a map: there "a bit wrong" is wrong.
4. **Choose the cheapest way that holds:** hide it (crop, cut 0.3 s earlier, put another shot over it) → mend only that place → make it anew with other words.
   **Start anew at once** when the face is wrong AND a hand; when two things run into one another in the middle; when the light comes from two sides on the main thing; when three
   tries at one place failed; when a clip has more than two faults of class A. A new one costs less than the fourth repair.
5. **Mend one fault at a time**, with this shape of words: *where* + *what is there now* + *what shall be there* + *what must stay*. See below; more in
   [references/mend-words.md](references/mend-words.md). Ask for the good thing, not for "no bad hands": naming the fault often brings it back.
6. **Look again at the whole**, not only at the place: mending moves other things. `what_changed.py` in `edit-a-photo` shows what else is new.
7. **Stop** when no A is left, at most one B that nobody finds in 10 seconds, and the thing it is about is true. Show it to somebody without a word. If they talk about the
   subject, it's done. If they say "is that AI?", ask where they looked.

## Fault, cause, words

| Fault | Often because | Words that mend it |
|---|---|---|
| Six fingers, melted hand | hand small, or doing two things | "Only the left hand: it holds the cup from the side, thumb in front, four fingers behind it, each one apart. Same skin, light and sleeve." |
| Hand goes through a thing | touch not described | "The palm lies flat on the bread, the crust gives way a little under the finger tips, a small shadow under the hand." |
| Dead or crossed eyes | face under a tenth of the height | make it anew closer; or "Both eyes look at [the lamp on the left], one small light in each, at the same place, lids relaxed." |
| Too many teeth | wide laugh | "Mouth nearly closed, a smile more in the eyes, only a thin line of the upper teeth." |
| Nonsense letters | too many words, too small | take them out: "The sign is a plain blue board", then set real letters (`thumbnails-posters-and-covers`) |
| Light from two sides | two places mixed in the order | "One light: the window on the left. The right cheek and the right side of all things lie in soft shade, all shadows fall to the right." |
| Things melt together | same colour, both touching | "A gap of a hand's width between the cat and the cushion. The cushion is dark green." |
| Line breaks behind a person | the model forgot what is behind | "The shelf behind her is one straight board, at one height left and right of her head." |
| Skin like wax | "perfect, flawless, 8k" | take those words out; "pores, fine hair at the temple, a small red spot on the nose" |
| Everything too tidy | nothing has been used | "one drawer not quite closed, a coffee ring, three pencils of different length" |
| Clip: flicker of all | light in the order, or joined takes | "Even, still daylight, the brightness doesn't change." Or cut it out |
| Clip: coat changes | clip too long, a turn of the body | shorter, from a still; "the coat stays the same mustard yellow with four black buttons all the time" |
| Clip: feet slide | walk on a plain ground, seen whole | from the knees up; or "each foot stands still on the stones while the other one swings" |
| Clip: thing pops up or goes | it left the picture or was covered | keep it in sight, or cut at that moment |
| Clip: face swims in a turn | full turn of the head | "turns her head only a quarter, slowly"; cut on the turn |

**One frame jumps:** often no new clip is needed. Take that frame out and hold the one before (here frame 30; numbers as in `marks.json`):
`ffmpeg -i clip.mp4 -vf "select='not(eq(n,30))',fps=24" -an mended.mp4` (put the clip's own rate for 24, add the sound again). It leaves a tiny stall that
hardly anybody sees. A soft tremble of light: `-vf deflicker=size=9` makes it weaker, not always gone: run the finder again.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| A list of 25 faults | everything counted, nothing weighed | the first three, in order; the rest in one line |
| Hand good, face changed | the whole picture was made again | mark the place, say what stays, compare |
| The tenth try is worse than the second | each repair softens the picture | go back to the best one, keep every version with a number |
| "Looks like AI" though nothing is wrong | centred, smooth, same light everywhere, all beautiful | one thing off centre, one plain thing, one real shade |
| The finder marks half the clip | drawn in steps, a game, cuts to a beat, lamps that blink on purpose | look at `faults.png`; `--keen 0.6`; or leave it, it is meant |

## What the picky person must not do
Don't use this to pass a made picture off as proof of a real event or as a real customer. Where it must be said that it is made, a clean picture says it too. Don't "mend" a real
person's face or body without their yes: marks, wrinkles and scars are no faults. Nothing sexual, no children in anything unfit, brands only with the owner's right.

## Look

Give for each fault: a cut-out or the second, class, words to mend. Then the new one beside the old one, both at the same size.
Score out of 10: 4 no A left, 2 the truth of the thing (right product, right number of wheels), 2 light and touch, 1 calm movement, 1 something real and imperfect in it.
A 10: ten people talk about what it shows. 8 is good enough for a post, 9 for print or an ad. The weakest first, then look again.

## Works well with
`edit-a-photo`, `picture-prompts`, `video-shot-prompts`, `picture-to-video`, `same-character-every-time`, `talking-person-videos`, `product-photos`, `short-video-people-finish`

Tried here: the finder with Python 3.13, numpy 2.5, Pillow 13.0 and ffmpeg 6.1. In its own drawn clip it finds 5 of 5 faults and none in the clean one; three made clips of 4 to 8 s from other work gave
no false mark, and a flicker, a jump and a sudden colour put into one of them were all found. A game film with steps of movement and flashes was marked all over.
Not tried: the words to mend with a paid model; long films (it reads the first 2 minutes); clips filmed by hand on a phone.
