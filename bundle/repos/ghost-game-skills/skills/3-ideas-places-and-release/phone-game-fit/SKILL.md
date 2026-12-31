---
name: phone-game-fit
description: "Makes a game feel right on a phone: thumb buttons that fit, one hand play, safe edges, readable text, cool battery, 60 frames, quick start. Use when someone says make it mobile friendly, touch controls, my buttons are too small, the notch hides something, the phone gets hot, the game lags on my phone, it goes on when a call comes, or asks what to check on Android and iPhone before release."
---

# Phone game fit

At the end the controls fit five screen shapes (proved by a picture), the game stops well and starts quickly, there is a low setting for weak phones, and you hold a list to go through on a real Android phone and iPhone.
`game-ui-ux` has the code that keeps the HUD inside the safe area; `godot-export` has the export.

![Buttons in green fit, red ones do not; the arcs show where the thumbs reach](example.png)

## Do it

1. **Pick the grip first.** Two thumbs, phone lying: action games. One thumb, phone upright: anything played in a queue; then at most two buttons, or the whole screen is the button. Never mix them in one game.
2. **Write the layout as JSON** and test it: `python3 scripts/check_layout.py demo out` gives a bad, a good and a one-hand layout to copy; `python3 scripts/check_layout.py check mine.json out.png` tests yours and draws it.
3. **Measure in millimetres, not pixels.** One point (dp on Android, pt on iPhone) is about 0.16 mm. The numbers the script uses are our starting values:

   | What | At least | Better |
   |---|---|---|
   | button used all the time | 10 mm (63 points) | 11 to 13 mm (70 to 80) |
   | other button | 7.5 mm (47 points) | 9 mm |
   | stick | 17 mm | starts where the thumb lands |
   | gap between two buttons | 1.3 mm | 2 mm |
   | from the glass's edge | 2.5 mm, always inside the safe area | 4 mm |
   | main button from the lower corner | at most 55 mm | 20 to 45 mm |
   | letters | 2 mm high (13 points) | 3 mm for anything read in play |

4. **Place them.** Stick left, the most used button low right where the thumb rests, the others on an arc round it. Pause top right, far away on purpose. Life top left. Nothing important under a hand: the lower corners are covered while playing. Keep the middle free. Offer mirrored controls and a slider for size (80 to 130 percent).
5. **Forgive.** The touch area is 20 percent larger than the drawing. A press counts when the finger goes down, not up. Sliding from one button to the next presses the next. A second finger anywhere never lets go of the first.
6. **Stop well.** `scripts/phone_life.gd` as an autoload: a call, a message, another app or "back" stops the game, makes it silent and tells you to save, once. Coming back never starts play by itself: a button "tap to go on", then 3, 2, 1. Turn off `application/config/quit_on_go_back`. Save at once: a phone may close a sleeping game without a word.
7. **Start in under 5 seconds**, icon to first touch, on an old phone. First scene: name, one picture, a start button, nothing else. Load the first level in a thread (`ResourceLoader.load_threaded_request`) while the player reads. No logo films. No sign-in before the first play.
8. **60 frames, and cool.** 16.7 ms for each picture; look at the slowest of 20, not at the average. `Engine.max_fps = 60`, 30 in menus on low. Fewer see-through layers over each other, texture atlases, pools for shots and sparks, no loading in play. Fixed physics at 60, so that a slow picture does not change the jump.
9. **A low setting that is still pretty:** half the particles, 3D drawn at 70 percent and enlarged, no blur, one shadow or none, fewer background layers. Never touch hit times, speeds or what a player needs to see. `phone_life.gd` tells you after 5 slow seconds; offer the change, do not force it. (Add particles to the group `particles`.)
10. **Test on real phones**, one weak Android and one iPhone, 20 minutes each, with the list below.

## The list

| Check | Android | iPhone |
|---|---|---|
| Start time | `adb shell am start -S -W package/activity`, read `TotalTime`; Google counts 5 s or more from cold as bad | stopwatch from tap to first touch, third start of the day |
| Swipes from the edge | back swipe left and right while running and hitting | home bar below, notices from above, control centre from the corner |
| Back button | goes one step back, in play it stops the game | there is none: every screen needs its own way back |
| Call, alarm, other app, lock | stops, silent, saved, 3-2-1 | the same, and with the mute switch on |
| Cut-out | turn the phone both ways round | turn the phone both ways round |
| Heat and battery | 20 minutes at half brightness: percent before and after, still 60 frames? | the same, low power mode on once |
| Text | biggest system letters switched on | the same |
| Sizes | smallest phone and a tablet or an opened folding one | smallest phone and an iPad if you offer it there |

Write down for each: phone, system version, frames (slowest of 20), start time, battery percent lost in 20 minutes. Aim: under 6 percent, still 60 at the end, hand-warm at most (our own aim).

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "It did not jump!" | thumb landed beside the button | larger touch area, gap 2 mm, count when it goes down |
| Tired thumb after 5 minutes | main button too high or too low in the corner | 20 to 45 mm from the lower corner |
| The game closes while fighting | button in the swipe zone | 2.5 mm from the edge, inside the safe area |
| Dead when the call was over | play went on, or went on at once | stop, tap, 3, 2, 1 |
| Good for 3 minutes, then it stutters | the phone got hot and slowed itself | cap frames, low setting, measure after 20 minutes |
| Tiny words | made on a large screen | 3 mm letters, look at it at arm's length |
| My thumb hides the enemy | all happens in the lower corners | ground line at 60 to 80 percent of the height, camera shows ahead |

## Look

- `check_layout.py` draws all five screens at the same scale: red is wrong, the arcs are the thumbs. "fits" under all five.
- Print or show the smallest one at real size and lay your thumbs on it.
- A picture of the real game on the small phone, held at arm's length: hero, danger and life found in one second?
- Film a hand playing for one minute: where does it miss, where does it stretch?

Out of 10: 4 is a computer game with buttons on top. 7 fits all shapes and stops well. 9: a new player wins the first fight without looking at the buttons. 10: people forget that it is glass. Mend misses first, then heat, then looks.

## Works well with

`game-ui-ux`, `input-systems` (buffers and forgiving time), `performance-optimization`, `godot-export`, `godot-ui-control`, `run-jump-land-animation`, `trailer-and-store-pictures`, `game-sound-by-code`.

Tried here, December 2026: both layout scripts; `scripts/test_phone_life.gd` passes in Godot 4.7.2 without a screen, with the phone's messages sent by hand.
Not tried: a real phone. The five screens stand for common shapes, not for all; thumb distances are our starting values.
