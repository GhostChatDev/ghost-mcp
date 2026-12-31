---
name: picture-to-video
description: "Make a still picture move, or join clips without a jump: what to ask for, start and end pictures, loops. Use when someone says bring this photo to life, animate my picture, make it loop, or my two clips don't fit together. Also gives calm, exact movement by code when no video model is wanted."
---

# From a picture to a moving picture

At the end you have a clip that keeps the picture's face, colours and light, moves in one clear way, and loops or joins on to the next one.

## Do it

1. **Look at the picture first.** Does it move well?

| Moves well | Moves badly | What to do then |
|---|---|---|
| Something in it is about to happen: steam, a lifted foot, wind in cloth | all is finished and stands at rest | move only the light or the camera |
| Room in front of the movement | the head touches the edge | make the picture wider first (`edit-a-photo`) |
| Clear front, middle and back | flat wall, pattern, collage | small movement by code |
| Hands at rest or out of the picture | fingers around a small thing | keep the hands still, say so |
| Little or no writing | signs, packets, screens | cover them, lay the real words on top later |
| Sharp, at least 1080 on the short side | small, blurred, heavy grain | make a clean one first |

2. **Is there a real person in it?** Then only with that person's yes. A small breath or hair in the wind is still a change to them. Without a yes: move the camera and the background, not the person.
3. **Don't describe the picture again.** The model sees it. Say only what changes, and what stays:

```
Keep the picture as it is. [One thing] [does what, how far, how fast].
[One soft thing that goes along with it.] Camera: [fixed, or one move].
Stays still: [face, hands, writing, buildings]. [N] seconds, one take.
```

4. **Small or big?** Begin small. Small: breath, steam, water, light, cloth, eyes; the picture stays true. Big: turning round, walking out, the camera going behind a thing; the model must invent what nobody saw, and faces and rooms change. For big movement give an end picture too, if the picked model takes one.
5. **Start and end picture.** Works when both come from the same place, lens, light and people, and **one** thing is different. Make the end picture by editing the start picture, never as a new one. The path between must be possible in the time: a cup from full to empty in 5 s, yes; a street from summer to winter, only with a fixed camera. Say how it goes from one to the other: "the shutters close from left to right".
6. **Make two takes**, choose by the last second, not the first: errors grow with time. Good for 4 s and bad after? Cut at 4 s.

## Words to copy
For the picture on the left, use the words on the right.

| Your picture | Ask for |
|---|---|
| Portrait at a window | "Keep the picture as it is. She breathes in slowly, her eyes go from the street to us and stay. A few loose hairs move. The light on the wall wanders a hand's width. Camera fixed. Stays still: hands, mouth closed. 5 seconds, one take." |
| Bowl of soup | "Keep the picture as it is. Steam rises in one thin ribbon, bends as if a door had opened, and straightens. One ring runs over the broth from a drop we don't see. Camera: a very slow push in, a finger's width. 5 seconds, one take." |
| Old wooden house at dusk | "Keep the picture as it is. Behind the left window a lamp is carried from room to room: the glow leaves one window and comes up in the next. Grass moves a little. Camera fixed. Stays still: house, sky. 6 seconds, one take." |
| Painted forest | "Keep the brush strokes. Bands of light between the trunks move slowly to the right as if clouds pass. Two leaves fall, one far, one near and blurred. Camera: slides one step to the left, near trunks move more than far ones. 6 seconds, one take." |
| Shoe on a plain ground | "Keep shape, seams and colour exactly. The shoe stays still. A hard shadow of a leaf branch slides across it from left to right and is gone. Camera fixed. 5 seconds, one take." |
| Map or old photo of a town | "Keep the picture as it is, flat paper. The shadow of a passing hand darkens it, then light comes back. Camera: slow push in towards the harbour. 6 seconds, one take." |
| Drawing for children | "Keep the pencil lines and the paper. The bear on the page lifts the lid of the pot, looks in, and lowers it. Movement in small steps, 12 pictures a second. The paper stays flat. Camera fixed. 5 seconds, one take." |
| Empty street in the rain | "Keep the picture as it is. Rain falls straight, rings open in the puddle, the red sign in the puddle breaks up and comes together again. Camera fixed. 6 seconds. First and last moment look the same." |

## Loops
- Ask for things that go round by themselves: water, flames, snow, a wheel, breathing, a swinging lamp. Not: a walk, a door, a sunrise.
- If the model takes an end picture, give the start picture as the end picture too. Write "a whole number of swings".
- Playing it forwards and backwards works for breath and swaying lamps. It looks wrong for steam, rain, fire and everything that falls.
- 4 to 8 s feel endless, under 3 s people see the trick. Mend the seam with `join_loop.py loop`.

## Joining clips
1. To go on from a clip, take its last **sharp** picture as the start picture of the next. Not simply the last one, it is often soft.
2. Each time you go on like this, colours get stronger and faces drift. After two or three clips go back to the first good picture, and cut to another size there.
3. Cut in a movement, not in rest. Leave out the still 0.2 to 0.4 s that many clips begin with.
4. Then mend: `join_loop.py join` finds the two pictures that fit best, leaves out what is there twice, and brings the second clip to the light of the first, back to its own within 1 s.
5. Still jumps? Put something between: 1 s of a very close thing, or let something pass through the picture. One sound under both hides more than any fade.

## By code, without a video model

```
python3 scripts/move_picture.py demo OUT                              a painted lake at dawn that loops
python3 scripts/move_picture.py photo.jpg OUT --move push --seconds 5
python3 scripts/move_picture.py back.png OUT --near person.png --move loop --water 0.62
python3 scripts/join_loop.py demo OUT                                 a join and a loop, before and after
python3 scripts/join_loop.py join a.mp4 b.mp4 OUT
python3 scripts/join_loop.py loop a.mp4 OUT
```
Right for photos of real people and products, and for logos and writing: not one line of the picture is invented. `--near` wants the front thing cut out as a see-through PNG of the same size, and the back picture with the hole filled (`edit-a-photo`); then near things move more than far ones. Use it calmly: 5 to 8 % over 5 s is much.

## Good and bad

| People notice | Why | Mend |
|---|---|---|
| "That's not her any more" | big movement, face must be invented | smaller, shorter, head turns 15 degrees at most |
| All of it wobbles like jelly | the words said nothing about what stays | name the still things, camera fixed |
| Colour jumps at the join | each clip has its own light | `join_loop.py join`, or edit one picture for both |
| A short stop at the join | the same moment is there twice | cut away the doubled pictures |
| The loop blinks | start and end differ | end picture = start picture, melt 0.4 s |
| Two ghosts while it melts | big things in other places at the seam | choose another seam, or a cut behind something that passes |

## Look
Put first, middle and last picture next to the still. Compare eyes, number of fingers, writing, edges of the picture. Look at `join.png` or `loop.png`: the red bar at the join must be as low as the others. Then let it run five times in a row and look away: does something pull your eye back? That is the seam.
A 10: people ask where you filmed it, or don't notice that it goes round. The weakest thing first, mostly the last second.

## Always
A real person's face, body, words or voice only with that person's yes; for the dead ask the family. No sexual pictures, no children in anything unfit. Brands and other people's pictures only with the right to them. Say it was made with AI where the law or the place asks, above all when it looks like a real event.

## Works well with
`picture-prompts` and `same-character-every-time` (the start picture), `edit-a-photo` (end picture, cutting out), `video-shot-prompts` (words for the movement), `storyboard-and-shots` (which clip next), `logo-motion-and-loops`, `sound-effects-and-mix`.

Tried: both scripts with Python 3.13, Pillow 13, numpy and ffmpeg 6.1. In the demo the step at the join went from 21.6 to 3.3 (an ordinary step there is 3.3), at the loop from 10.4 to 4.4 (ordinary: 4.5).
Not tried: the words to copy in a paid video model; clips from such a model in the join, only clips made by code.
