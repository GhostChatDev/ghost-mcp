---
name: video-shot-prompts
description: "Write the words for one video clip so that the model makes the shot you see in your head: who, one movement, camera, light, length and sound. Use when someone says make me a video of, my clip looks wrong, the hands are strange, how do I say it, or wants a better video prompt. Has twelve ready shots to copy."
---

# One shot in words

At the end you have a text of 60 to 110 words for one clip, a second try with one thing changed, and an honest word about what will probably go wrong.

## Do it

1. Ask for at most two things, only if they are missing: **what must the viewer feel or learn**, and **where will it be seen** (upright 9:16 for phones, wide 16:9 for screens). Choose the rest yourself and say what you chose.
2. Find the one movement. Write it with a start and an end: "starts with her looking down, ends with her eyes on us". Can't draw the end on a napkin? Then it is no movement yet.
3. Give it time. Look at what the picked model can do. Good starting values:

| Seconds | Fits | Does not fit |
|---|---|---|
| 4 | one look, one drop, one door | walking in and sitting down |
| 6 | one movement and a small answer to it | two people taking turns |
| 8 to 10 | a slow camera move with one event in it | a story with three steps: make three shots |

4. Write in this order. The first line counts most:

```
[Size of shot and height] of [who or what, with 2 or 3 exact things], [where].
[One movement: how it starts, how it ends.] [One thing that moves by itself: steam, cloth, dust.]
Camera: [one move, or "fixed"].
Light: [from which side, which colour, what hour].
Look: [2 or 3 words of material: matte paper, wet slate, light film grain].
Sound: [two sounds at most]. [N] seconds, one take, no cuts, no written words.
```

5. Take out words that nobody can film: beautiful, epic, stunning, high quality. Put a thing in their place. "Beautiful morning" becomes "low sun through a steamed-up window".
6. Say what is there, not what is missing: "an empty street" works, "no people" often brings people. "No cuts, no written words" at the end is worth a try all the same.
7. Make two or three takes of the same text. Then change **one line only** and say which. With everything new at once you learn nothing.

Camera words that people mix up: run `python3 scripts/camera_moves.py demo OUT` and show `camera-moves.gif`: still, push in, pull back, pan, tilt, orbit, follow, rise, all on the same small scene. Let the person point at one, then copy the line under it.

## Twelve shots to copy
Change the who and the where. Keep the shape of the movement.

1. **The quiet push** (a decision). Medium close shot, eye level, of a night baker in her fifties, flour to the elbows, a pencil behind one ear, at a small oven window. She watches the loaves rise. In the last second she breathes out and half smiles. Camera: one slow push in, chest to face. Light: orange oven glow from below left, the bakery behind her deep blue before dawn. Sound: oven hum, one crack of crust. 6 seconds, one take.
2. **The curtain of things** (a reveal without a cut). Low shot through a row of wet raincoats hanging in a ferry cabin. The boat leans, all coats swing aside together and uncover a small dog in a yellow harness, sitting upright in the captain's chair, looking straight ahead. Camera fixed. Light: grey sea light through salty windows, the harness is the only strong colour. Sound: engine throb, hangers clicking. 5 seconds, one take.
3. **Only the light moves** (a thing to sell). Very close shot of a matte clay teapot on wet black slate, long lens, dark behind. The pot stays still. A narrow strip of warm light travels slowly from the spout to the handle, finds every line that fingers left in the clay, and stops at the lid. Camera fixed. Sound: a low room tone, one drop. 6 seconds, one take.
4. **Three steps behind** (we go with someone). From behind, hip height: a gardener in a long green coat carries a tall fern through a glasshouse, the leaves hide his head and brush the panes on both sides. Camera follows at his walking speed, always three steps behind. Light: low winter sun from the right, the bars of the roof slide over his back as shadows. Sound: gravel, leaves on glass. 8 seconds, one take.
5. **Big place, small person** (a beginning). Very wide shot from a hill over a dry white salt lake at first light. One person in a red raincoat, very small, in the lower left, walks slowly to the right and leaves a line of dark footprints. A cloud shadow comes towards them. Camera fixed. Light: cold blue ground, a thin peach line on the horizon. Sound: wind, nothing else. 8 seconds, one take.
6. **Hands that come and go** (how a thing works). Straight down on a scratched oak bench. Two hands come in from the bottom edge, already holding the two halves of a small brass box, press them shut once, and leave the picture. The box stays and rocks until it is still. Camera fixed. Light: one window from the left. Sound: a dry click, then the rocking. 5 seconds, one take.
7. **The day runs past** (time). Fixed shot from across the street of one café window. In one take the day runs by: cold morning light turns to gold, then to blue evening, chair shadows swing round, the lamps inside come on one after the other. People are only soft streaks. Sound: a street that grows quiet. 8 seconds, one take.
8. **One small thing gives way** (nature, close). Very close shot of a fern leaf edged with frost at sunrise. One white edge turns clear, gathers into a drop, falls, and the leaf springs up. Camera fixed, everything behind soft green. Light: low sun from behind, the drop glows for a moment. Sound: far birds, one tick as the drop lets go. 6 seconds, one take.
9. **A world on a table** (handmade). Level with the table: a sea of torn blue paper strips. A paper whale as big as a shoe slides up between two strips, lifts its tail, and a puff of cotton wool jumps out of its back. It moves in small steps like stop motion, pencil marks and glue still to be seen. Camera fixed. Light: one desk lamp from upper left, hard shadows. Sound: paper rustling, a soft pop. 6 seconds, one take.
10. **A friend filmed it** (it feels true). Upright, as if from a phone at arm's length, a little shaky. On a flat roof between bedsheets, an old man in a striped apron throws one handful of seed. Pigeons burst up past the lens, the phone jerks back and finds him laughing. Light: white noon, slightly too bright at the edges. Sound: wings, wind in the microphone. 6 seconds, one take.
11. **In through the window** (from outside to inside). One smooth glide: from a garden in the rain, through an open window, past a moving curtain, to a desk with a watercolour that is still wet. Nobody is there, but the chair is still turning. Camera: one straight, slow glide forward, stops at the picture. Light: grey outside, one warm lamp inside. Sound: rain that becomes softer once we are in. 8 seconds, one take.
12. **One dry line** (someone speaks). Medium close shot of a bicycle mechanic with grey braids and a blue work shirt, behind the slowly turning wheel she is mending. She looks up at us and says in a low, dry voice: "It was the valve. It is always the valve." Then she looks down again. Camera fixed. Light: a strip lamp above, soft window behind. Sound: ticking of the wheel, her voice close. 6 seconds, one take.

## What models do badly, and how to go round it

| Hard | Go round it |
|---|---|
| Hands that tie, type, count | The hand comes in already holding the thing, does one press, leaves. Or show the thing after the hand |
| Written words, names, screens | Leave the place empty and lay real words on top later |
| Many people | One person sharp, the others far, soft, or from behind |
| A long action | Two shots with a cut on the movement (`storyboard-and-shots`) |
| Feet, stairs, running | Frame from the hip up, or follow from behind |
| Two people touching | Show the moment before and the moment after |
| A face that must stay the same | Start from a picture: `same-character-every-time`, then `picture-to-video` |
| A long speech | One line of up to 12 words, or a voice over other pictures |
| Left and right | Say "towards the window", not only "to the left" |

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| It floats like a dream | no weight, no contact | name the surface and what answers: "gravel gives way", "the bench rocks" |
| Three things happen, all badly | two or more movements in one clip | keep the one that you would miss most |
| Camera and person both wander | both were given a move | one moves, the other is fixed |
| It looks like every other clip | only a topic, no exact thing | add one thing nobody expects: the pencil behind the ear |
| It cuts in the middle | words like "then we see" | "one take", and only what one camera can see |

## Look
Take the first, middle and last picture of the clip side by side. Look for: the same face and clothes in all three, number of fingers, things that melt or appear, straight lines that bend, and whether the movement reached its end. Then watch it once without stopping, with sound.
A 10: a stranger can say in one sentence what happened, and wants to see what comes next. Under 7: mend the weakest line and make it again. After four bad takes the idea is too hard for the model: use the table above, not more adjectives.

## Always
No sexual pictures, no children in anything unfit. Nothing that changes what a real person looks like, does or says, and no real voice copied, without that person's yes. Brands only with the owner's right. Say that it was made by AI where the law or the place asks for it.

## Works well with
`storyboard-and-shots` (more than one shot), `picture-to-video` (start from a picture you like), `picture-prompts`, `same-character-every-time`, `voice-over-and-captions`, `sound-effects-and-mix`. For a scene drawn by code instead of a video model: `ghost-cinematics`.

Tried: `camera_moves.py` with Python 3.13 and Pillow 13, all eight moves looked at as pictures.
Not tried: the twelve texts in a paid video model. They follow what such models are good at, but each model reads differently, so plan two or three takes.
