---
name: film-look-improve
description: "Films a move or a minute of your game, looks at the pictures, gives marks out of 10, mends the weakest thing and compares before and after. Use when something feels off and you cannot say why, when animation, art or a whole game must become really good, after every build, when someone says \"polish it\", \"make it 10 out of 10\" or \"why does it look cheap\", and to find frozen or jumping frames."
---

# Film, look, improve

At the end you have a before-and-after picture, honest marks, the worst things mended one by one, and three bigger ideas to choose from.

![A hop before and after: hang and jump in red, then crouch, arc, squash](example.png)

An AI does not see motion, only pictures. So lay the steps of a move beside each other and look at them. Never judge motion from code.

## Do it

1. **Film it**, each time into a new empty folder. One move = 1 to 3 seconds. Play = 60 seconds with everything that happens often: run, jump, blow, hit, a menu.
   - Godot, with sound, keys pressed by script:
     ```
     mkdir -p OUT
     xvfb-run -a godot --rendering-driver opengl3 --path GAME --write-movie /full/path/OUT/f.png --fixed-fps 60 \
        -s /full/path/scripts/play_keys.gd -- res://main.tscn 180 ui_right:30-117 attack:119-121
     ```
     Gives 181 pictures (180 steps and the start) and `f.wav`. `attack` stands for an action of your own game; a wrong name is told, with the list of right ones. With a screen leave `xvfb-run -a` and the driver away.
   - Any other engine or a screen recording: `ffmpeg -i clip.mp4 -vf fps=30 OUT/%04d.png`.
2. **Make the sheet:** `python3 scripts/film_look.py sheet OUT sheet.png fps=60`. It shows 15 moments, all bodies over one another with a dot per frame, and a bar for how much changes in each frame. Red = frozen for more than 0.17 s in the middle of a movement, a jump, or one wrong picture. "Maybe" = held pictures and big changes: right for a strike, wrong in a run.
3. **Open the sheet and really look.** Then the 3 or 4 most important frames alone at full size. The script finds broken frames, not ugly ones: "no faults" is not "good".
4. **Give marks, 0 to 10, with one reason each.** Write what you see, not what the code should do.

   | | 10 is | 5 is |
   |---|---|---|
   | Picture | every part made by the same hand, hero stands out | mixed styles, hero lost in the background |
   | Motion | weight, wind-up, soft landing, nothing slides | moves, but stiff or gliding |
   | Feel | the game answers in the first frames after the key, a hit stops the world for a moment | right, but numb |
   | Sound | every contact has its own sound, in the same frame | some sounds, always the same one |
   | Clarity | a stranger knows after 3 seconds who, where to, what hurts | one has to explain it |

   What you could not judge gets "not judged", never a guess. An AI judges sound only by when it comes and how loud it is: a person must listen.
5. **Mend the weakest mark, and in it one thing only.** Broken comes before ugly, ugly before missing.
6. **Film exactly the same again** (same keys, same length) and compare:
   `python3 scripts/film_look.py compare BEFORE AFTER both.png`. Worse or no difference: take it back.
7. **Again from step 4.** Stop when two rounds in a row bring nothing you can see, or when all marks are 9 or more. Say honestly where it stopped and what holds it back.
8. **Then three bigger ideas.** Not repairs: things that would make it special. For each one line of what the player would feel, how much work, and what it needs. The person chooses, you do not start.

How such a job reads, told with the hop in the picture (the marks are an example, not a measurement). Round 1: motion 3 (one speed, hangs at frame 22, jumps at 39). Mended the hang and the jump: 5. Round 2: a crouch of 11 frames and a true arc: 7. Round 3: flat for a moment on landing, ears come later, dust: 9. Round 4: more dust, no gain, taken back. Stop. Bigger ideas: the hopper leaves small flowers where he lands (small); the ears show danger before the player sees it (small, helps play); the stones sink a little under his weight and the water answers (medium).

## What to look for

**Everybody sees at once:** feet slide or float. Something hangs or jumps. The hero cannot be found. The blow does nothing to the foe. Text too small. The same sound ten times. A black or white box where a picture should be.

**Only trained eyes see, but everybody feels:**

| Look at | Right | Wrong |
|---|---|---|
| Contact | a frame in which blade and foe really touch, held 3 to 8 frames of 60 | the foe flies before he is touched |
| Arcs | the dots of hand, blade, body lie on a curve | corners, straight lines |
| Spacing | dots close at the start and end, far apart in the middle | all the same distance: a machine |
| Silhouette | the pose made all black still says what he does | arm and sword hidden inside the body |
| Pauses | a hold before the blow and after it | everything runs at one speed |
| Follow-through | cloth and hair arrive 2 to 6 frames later | all parts stop in the same frame |
| Sameness | two steps, two blows, two trees differ a little | copies in a row, everything swings in step |
| Weight | big things start slowly and stop slowly | the giant moves like the mouse |
| Edges | what is important has the strongest contrast | the background has it |
| The still moment | something breathes when nobody presses a key | a photo |

## Good and bad (in this work itself)

| Fault | Mend it |
|---|---|
| Marks of 9 without looking | name the frame number for every mark |
| Ten things changed at once | one thing, then film |
| Another scene filmed after than before | same command, same keys |
| Praise instead of marks | say the weakest thing first |
| Endless polishing of a small thing | after two empty rounds go to the next weakest |

## The script

`python3 scripts/film_look.py demo OUT` draws the hop above, bad and mended, makes all pictures and checks that it finds the planted hang and jump. `check FRAMES` gives only the numbers, as JSON in the last line. When the camera moves, only change, hang and wrong pictures are measured, not the way of the body. A hero who stands in one spot for more than half of the film is taken for background: film more of the move.

## Look

The proof is `both.png`: show it to someone who does not know what was changed. 10 = they point at the right one within two seconds. 6 = they have to search. If they choose the old one, believe them.

## Works well with

`attack-animation`, `run-jump-land-animation`, `cloth-hair-follow-through`, `hit-sparks-and-dust`, `sprite-check-and-mend`, `one-look-style-guide`, `game-feel`, `web-game-playtest` (films browser games), `game-loop`, `feel-playtest` (someone else judges the film)

Tried with Python 3.13, Pillow 13, numpy 2.5 and Godot 4.7.2: the hop, a pixel hero filmed with `play_keys.gd`, a 3D figure, a place with a moving camera.
Not tried: films longer than 5 seconds, a phone recording, ffmpeg on such a recording.
