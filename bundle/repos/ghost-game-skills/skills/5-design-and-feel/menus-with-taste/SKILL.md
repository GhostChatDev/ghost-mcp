---
name: menus-with-taste
description: "Makes game menus and the HUD look designed instead of default: one idea from the game's world, letters, spacing, colour with jobs, button states, motion of the interface, few and clear numbers in play. A script takes pictures of the screen on phone and PC, squinted and grey, and measures contrast, finger size and keyboard focus. Use when making or mending a title screen, main menu, pause, settings, shop, inventory, game over or HUD, or when someone says the menu is ugly, boring, generic, looks made by AI or like a web form."
---

# Menus with taste

At the end the menu belongs to this game and no other, a stranger knows within a second what to press, and a script has checked it on three screens.
How screens stack, scale and take a gamepad: `game-ui-ux`. In Godot: `references/in-godot.md` first, the Control nodes: `godot-ui-control`. A web page about the game: `web-pages-with-taste`.

![The same brief built twice by the same AI, title screen on phone and PC and game over: above without this skill, below with it](example.png)

## Do it

1. **Write four lines before any code.** Show them to the person if they are there.

   ```
   THING:   what is this menu made of in the game's world? (a harbour's notice board, a cassette, a seed packet)
   FIRST:   the one thing a returning player presses, in their words ("Continue, night 7")
   LOUD:    the one spot that breaks the rule (a lit window in a blue night)
   NEVER:   three habits this menu will not use
   ```

   Swap test: put another game's name on it. If it still fits, the THING is not strong enough yet. The THING shapes the layout and the
   parts (where the list hangs, what the chosen row does, how the health is counted), not only a texture behind the same centred buttons.
   Take colours and shapes from the game's own style page (`one-look-style-guide`) if there is one.
2. **Let the game be the background.** The title screen is the game's best place, standing still or breathing: its own scene, drawn with its
   own art. The words take the calm part of the picture. No calm part? Recompose the picture, do not put a dark box over it.
   Upright phone and wide screen are two compositions: move the subject, not only the scale.
3. **Give one thing the lead, and let everything that can be pressed look pressable.** Two kinds of screen, two rules:
   - *Title menu:* FIRST is bigger, brighter and nearest the thumb. The others are quieter, not naked: at most five, 20 px or more, full
     contrast, 48 px high, each on a small body of the same material (a little board, a tag, a strip of tape, a darker plank). Bare words with a dot in front read as a list. Leave out what has no use now: no "Continue" without a saved game.
   - *Shop, pause, settings, inventory:* here people compare and press many things. Every choice has a body (an edge, a thickness, a shadow of the THING's
     material), a word that says what happens ("Buy 30", not only a price tag), and the same place in every row. Three states tell themselves apart by shape and
     word, not only colour: can have it, too dear and how much is missing, already mine. One colour means "press me" and nothing else uses it.
   The second screen is made of the same THING as the first: a settings panel is not a blank card. Fill it in one order, Back at the end on its own line.
   In both: look at the finished screen and point at everything you would try to press. Something missing, or something wrong among it? Mend that first.
4. **Two typefaces, four sizes.** One face with character for the name and headings, one quiet face for everything read. Sizes far apart,
   each about 1.5 times the one below: for a phone 15, 20, 30 and a title of 56 or more. The name of the game is a
   drawing that starts from real letters: set it in the display face, keep that face's own gaps, and change ONE letter or line so that it does something only this
   game does. Letters built from strokes by code nearly always get bad gaps ("SAL T"). Never trust the system's letters: on the next
   computer they are others. One command gets free ones with their licence: `node scripts/get_font.mjs fonts "Limelight"` (`--inline` for a page in one file).
   Ask where letters stood in this world (a hotel's lift in 1938, a hand-painted race car, a soup tin), pick a face like those from fonts.google.com, and look at the
   name set in three of them before you choose. The first that comes to mind is everybody's.
   Read the name aloud from the picture, small and on the PC: one word stays one word, two words stay two. L, T, A, V and R make the holes.
   Large letters closer together (-0.02em), numbers that count with equal width (`tabular-nums`).
5. **Space says what belongs together.** Steps 4 8 12 16 24 32 48 72. Inside a group half the space, or less, than between groups. Line up on one
   edge. Uneven is good: a list low on the left with sky above it beats a stack in the middle. But empty space needs a job: calm around the lead or a view of the
   scene. A hole in the middle of a wide screen means the phone layout was only stretched: make the things larger, or bring the world in.
6. **Colours have jobs.** Ground, words, quiet words, and ONE accent that means "you can press this" or "you are here", nowhere else.
   Danger has its own colour and a second sign (shape, word). A dark menu is not black: tint it with the scene's shadow.
7. **Draw every state side by side:** rest, chosen (keyboard, gamepad, pointer), pressed, off with the reason why. Chosen must be seen
   without colour: a mark of the THING moves there (a lamp, a hook, an ink stroke). Pressed answers in the same picture frame.
8. **HUD: only what changes a decision in the next ten seconds.** Everything else goes on the pause screen or shows for 2 s when it changes.
   One important thing big, the rest small, in the corners and off the thumbs' places. Say it with a picture of the thing itself where
   that is quicker to read (oil in a lamp, seats that fill) and keep the number for what is counted. Low is a change of shape and speed, not only red.
   Letters over the moving game need an outline or their own ground, and the small words beside a number ("of 7", "from the west") are 15 or more: they are read in a storm.
9. **Motion last**, by the table below. Then the sound: one soft tick for moving, one fuller for choosing (`game-sound-by-code`).
10. **Look, mark, mend the weakest, look again,** at least three rounds:

    ```bash
    node scripts/look_at_ui.mjs index.html out
    node scripts/look_at_ui.mjs index.html out-hud --click "Continue"
    ```

    It needs Node and playwright and works on anything a browser opens. **A menu in Godot** has its own: `scripts/look_at_menu.gd` opens the scene in the engine, takes the
    same pictures and also tries the gamepad. How to run it, and how each step is said in Godot, with a ready `scripts/menu_motion.gd`: `references/in-godot.md`. Mend every `MEND`, then open `sheet.png` and judge with your eyes.

## Motion of the interface

| What | How often seen | Motion |
|---|---|---|
| moving through a list with keys or stick | all the time | none for the words; the mark jumps or slides in 80 ms at most |
| press | all the time | 0.97 of its size, 100 ms, starts when the finger goes down |
| a number changes | often | the number at once; the bar follows after 300 ms and shows what was lost |
| a panel opens, pause | sometimes | 180 to 240 ms, from where it was called; closing takes 2/3 of that |
| title appears, game over, a new record | rarely | here you may show off, up to 1.5 s, and any key skips it |

- Fast first, then soft: `cubic-bezier(0.2, 0.9, 0.3, 1)`. Never slow at the start, that feels like lag.
- Only move, turn, scale and fade. Never from size 0: from 0.95 with a fade.
- One thing leads, the others are simply there. Five rows that trickle in one by one are a queue.
- Buttons work from the first frame, also while something still moves. A second press in the middle turns the motion round, it does not start anew.
- Asked for less motion (`prefers-reduced-motion`, or a switch in the settings of the game): fades stay, movement goes, nothing loops.
- A small loop is allowed once per screen and belongs to the scene (water, a flame), not to a button.

## Tried

One AI (Claude Sonnet 5.6) built the same screens with and without this skill; two other AIs judged each pair without knowing which was which, once in each order.
A ferry game and a hotel horror game (the picture above, with the rules as they are now) won both votes; the hotel got 35 and 33 of 40 with the skill, 23 and 26 without.
A children's shop first split the votes: prices did not look like buttons. A racing game did too: bare words read as a list and the drawn name had holes. Both rules were mended (steps 3
and 4) and both screens then won. A title screen and HUD built in Godot 4.8 won both votes too, 34 and 31 of 40
against 25 and 29 (picture in `references/in-godot.md`). Not tried: people as judges, a real phone, a real gamepad.

## Habits that give it away

None is forbidden. Each needs a reason that comes from this game.

| Habit | Instead |
|---|---|
| a centred stack of equal rounded buttons with thin borders | one lead and quiet rows, on the scene's calm side |
| dark blue ground, cyan or purple glow | the colours of the game's own place and hour |
| SMALL WIDE CAPITALS over every heading | say it in the heading, or leave it out |
| frosted glass panels | a material from the game, or no panel |
| letters with a gradient | a drawn name in one colour |
| every value of the HUD in its own box with an icon | bare numbers with an outline, the lead drawn as a thing |
| hints for keys on a phone, "Press any key" and a button | show what this device has |
| "Welcome, brave adventurer!" | say what happens: "Continue, night 7, Heron Rock" |

## Look

1. The squinted row: the first thing you see is FIRST. Not the moon, not the frame.
2. The grey row: still clear? Then light and dark carry it and colour is only the voice.
3. Cover the name. Can you still tell which game it is?
4. Hold the phone picture at arm's length: can you read the HUD in one glance, and is the middle free?
5. Use it with keys only, then with one thumb.

Out of 10. **10:** a stranger could draw the menu from memory. **7:** tidy and readable, but the swap test fails: go back to THING. **4:** the
script is silent and it looks like a form. A silent script is the floor, not the aim.

## Works well with

`one-look-style-guide` first, `phone-game-fit` for thumbs in millimetres, `feel-tricks` card 13 for the delayed bar, `painted-places-and-sound` for the scene behind, `dream-loop` when there is a picture to match.

Learned from, in our own words: Emil Kowalski's [skills](https://github.com/emilkowalski/skills) (when and how long an interface moves) and
Meng To's [Skills](https://github.com/MengTo/Skills) (habits that look generated, and asking what a part is for). Both MIT, nothing copied.
