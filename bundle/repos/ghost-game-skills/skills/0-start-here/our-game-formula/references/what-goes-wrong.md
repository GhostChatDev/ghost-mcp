# What goes wrong, and how to avoid it

Most problems came from building a lot before looking closely. Keep the next game small.

| What went wrong | Avoid it like this | Still open |
|---|---|---|
| Faults showed only on the phone: controller, screen | real phone after every big step, from step 3 | one phone is not many phones |
| Bugs piled up over many rounds; a new game ignored the chosen difficulty | every setting gets a check that it changes something | a check finds only what it asks |
| A change to one animation broke others; fight rules took long rounds | decide fight rules in week one; test each move cut off by other moves | |
| A strict motion rule added late: most cases already broke it | add motion rules when there are 5 moves, so the known-broken list starts near empty | limits are a first opinion, tune by watching |
| The list of known breaks had a ceiling and was full | the ceiling is today's count and only goes down | |
| Passing checks did not mean fun or pretty | marks from someone who did not build it, written in `CHECKLIST.md`; then 3 friends | |
| The judge rule was written but no marks file was found | no file of marks means the step is not done | |
| A real person played little; phone, controller, sound by ear were often "not checked" | step 8 is a gate, and sound is heard once, every sound | |
| Picture memory went over its own budget | make each budget a check in the first week, measure on the phone | |
| The wished story length was not reached | time the robot after each area; 10 minutes first, then grow | a person is slower than a robot |
| Old notes disagreed with newer ones | `GAME.md` is the one order; where a note and a data file differ, the data wins | |

## Before you sell

- Check that the name and characters are not already someone else's.
- A test signing key only signs test versions. A store release needs your own private key, kept secret and backed up.
- Store accounts and agent use can cost money. Check current prices first.
