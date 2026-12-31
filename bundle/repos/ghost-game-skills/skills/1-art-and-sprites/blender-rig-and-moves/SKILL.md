---
name: blender-rig-and-moves
description: "Put bones into a 3D character by script and make it idle, walk and attack, all in one .glb file for Godot. Feet do not slide, moves are found by name and loop by themselves. Use when someone says: animate my character, make it walk, a sword attack, the feet slide or skate, Godot does not find my animation, the walk does not loop, or the clothes break when it moves."
---
# Bones and moves by script

You get one `.glb`: a figure with 22 bones and three moves (`idle`, `walk`, `attack`), checked by reading the file again, a sheet with 8 pictures of every move, and two GIFs. The numbers the game needs (metres per step, frames that hit) are printed.

![A walk whose feet stay on the marks of the floor](example.gif)

## The bones formula

Think of a puppet inside the body. Nobody sees the bones; the skin follows them.

**still body + joints + bones + skin that follows + feet that stay on the ground + loose things that swing behind = a body that moves**

1. **Make it ready.** Turn the body to face front, so left and right are clear. Find the separate pieces: head, arms, legs, coat, scarf, hair. Pieces that are not glued together move cleanly and do not tear. Best is a figure built that way: arms a little away from the body, hands open.
2. **Hang the bones like a family.** Hips are the parent of everything: hips, belly, chest, neck, head; chest, upper arm, lower arm, hand; hips, upper leg, lower leg, foot. When a parent moves, all its children move along.
3. **Glue the skin to the bones.** Every point of the skin knows its bones and how much it listens to each; the parts add up to 1. In the middle of the elbow it is half and half, so it bends like rubber and does not break like a stick:

   `new place of a point = (place the upper arm would give it) x 0.5 + (place the lower arm would give it) x 0.5`
4. **Small things ride along.** Buttons, buckles and fur take the bones of the spot they sit on, or they float off it.
5. **Foot first, then the knee.** Say where the foot stands and let the sum find the bend of the knee. That is why feet do not slide.
6. **Loose things get a chain of small bones.** Scarf, hair, coat, tail: each link does what the one before it did, a moment later. That delay is what looks alive.
7. **A move is a list of poses.** How every bone is turned, written down 30 or 60 times a second. A few key poses are enough, the ones between are counted: wind up slowly, hit fast, come back. In a loop the end flows into the start.

**How many bones?** About 20 for a simple body, more for fingers, and 4 to 8 for each scarf, plait or tail. Loose clothes cost the most: of two painted heroes made the same way in 2D, the one with a short scarf has 68 and the one with long hair and a long coat has 118. Every bone costs time on a phone, so start with few.

## Do it

1. **Run the example**: `python3.13 scripts/rig_moves.py demo OUT` (about 10 seconds). Commands run in this skill's folder. Blender as a Python module: see `blender-python-models`, step 1; installing asks the person first.
2. **Bones** (`figure.py`, `HALF`): each one has a head, an end and a parent; only the left side is written, the right one is made from it.
   - Take the names of Godot's humanoid profile: `Hips, Spine, Chest, Head, LeftUpperArm, LeftLowerArm, LeftHand, LeftUpperLeg, LeftLowerLeg, LeftFoot`. Then moves can be shared with other figures later.
   - `Root` stays at the feet and never moves. The game moves the body, not the animation.
   - `Weapon` is a bone of its own in the hand: another sword is another model on that bone (`BoneAttachment3D`).
3. **Weights**: a stiff thing (head, boot, belt, sword) belongs to one bone. An arm goes softly from one bone to the next over 10 cm round the joint. A coat hem goes half with the hips, half with the thighs, or trousers come through it.
4. **Moves are functions**: place in time in, angles out. In this script all angles are degrees in the axes of the model, so "swing 30" is forward for every hanging bone. Legs are not turned by hand: you say where the ankle is, two bones and the law of cosines do the rest.
5. **Walk without sliding.** One sum decides it:
   - A foot on the ground goes back at one speed: `step / part of the cycle on the ground`. Here 0.42 m / 0.6 = **0.70 m per cycle**. 36 frames per cycle gives 1.17 m/s.
   - In the game: `animation speed = speed on the ground / 1.17`. At 2 m/s play it 1.7 times as fast.
   - The foot rolls: heel first with toes 24 degrees up, flat after a tenth of the cycle, then over the ball. The spot it rolls on stays still, not the ankle.
   - The body is lowest just after a foot lands and highest when the legs pass: 4 cm between them. Arms go against the legs, chest against the hips, the head stays forward.
6. **Attack as poses with times** (frames at 60 per second):

| Frame | Pose | How to get there |
|---|---|---|
| 0 | stand | |
| 10 | wind-up: blade behind the head, front foot in the air, chest turned away | fast, then soft |
| 13 to 17 | the blow: hips first, then arm, then blade; front foot lands on 13 | short and straight. **These frames hit** |
| 23 | hold low: here one can read what happened | almost still |
| 38 | back to the first pose of idle | soft |

   That is a heavy, readable blow. Light and middle ones, and what to do while they freeze: `attack-animation`.

7. **A chain** for scarf, plait, coat tail or tail takes three lines. The scarf of the example is one:
   - `figure.py`: `chain_bones("Scarf", "Chest", [points from the root to the end])` makes the bones, `hanging("Chest", "Scarf", 4)` glues the skin to them.
   - `rig_moves.py`: `**chain("Scarf", 4, t, -40, 26, 0.35, 0.12, rounds=2)` in a loop: blown back by 40 degrees, the end swings by up to 26, each link 0.12 of a swing later than the one before. `rounds` is a whole number, or the loop jumps.
   - The first link lifts the whole chain, the others only bend it. In a move made of poses, give every link its angle, or it hangs still.
   - Wind, sudden stops and turns cannot be baked: for those let the engine swing the chain. The rules are in `cloth-hair-follow-through` (its script is for 2D).
8. **Names**: `idle-loop`, `walk-loop`, `attack`. Godot's import takes `-loop` away and lets the move go round. Every move sits on its own track, so all go into the one file.
9. **Check in Godot**: copy `scripts/check_moves.gd` into the project, then

```
godot --headless --path GAME --import
godot --headless --path GAME -s check_moves.gd -- res://ranger.glb idle:loop walk:loop attack:once
```

It prints the moves with their lengths and `PASS`, or `FAIL` and what is missing. In code: `$Ranger/AnimationPlayer.play("walk", 0.15)`.

A new move is one more function and one more line in `LENGTH`:

```python
def bow(f):                                    # f: frame, 0 to 60
    t = math.sin(math.pi * f / 60) ** 2        # down and up again
    hips, angles, feet = idle(0)
    return hips, {**angles, "Spine": (-3 - 32 * t, 0, 4), "Head": (4 - 18 * t, 0, 8),
                  "RightHand": (angles["RightHand"][0] + 38 * t, 0, 0)}, feet    # the hand lifts the blade off the floor
```

Add `"bow": 60` to `LENGTH` and `("bow", bow)` to the list in `make_moves`.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| It skates | the speed of the body and the length of the step do not fit | the sum in step 5 of "Do it"; never tune it by eye |
| It walks like a robot | everything turns at the same time | arms, hand, head and cloth each 0.04 to 0.15 of the cycle later |
| The blade goes into the floor on every step | the hand only follows the arm | say where the blade points (`sword_arm`) and let the hand undo the arm |
| The blow comes from nowhere | the wind-up hides behind the body | choose a wind-up that is seen from the game's camera: blade free of the head |
| The blow has no weight | same speed all the way, no hold | 3 to 5 fast frames, then 6 almost still ones |
| The scarf hangs stiff although its bones turn | its points still belong to the chest | `hanging`, not `along`: every bend looks along its own link |
| A jump where the loop starts again | last frame is not the first | make each angle out of whole waves over the cycle |
| Godot shows only one move | the others were not on a track | one muted track per move, export mode `NLA_TRACKS` |
| Limbs turn the long way round | the same turn can be written with two signs | `make_compatible` with the frame before |

## Look

`OUT/moves.png`: eight pictures of every move from the side. The marks on the floor run back as fast as the walk says: follow one foot from picture to picture, it must stay on its mark. Then cover everything but the outline: can one tell wind-up, blow and hold apart?

The script also measures the finished file: a standing foot may slip by at most 2 mm in a frame, no foot deeper than 12 mm in the floor, no jump at the seam. Score out of 10. 5: right names, nothing torn. 7: feet hold, the blow can be read from pictures without colours. 10: one sees weight and mood, and idle, walk and attack are clearly the same person. Mend the weakest move first and film it again.

## Works well with

`blender-python-models`, `blender-to-pixel-sprites` (turns these moves into sprites), `attack-animation` and `run-jump-land-animation` (timing), `cloth-hair-follow-through`, `godot-3d-models-in-game`, `godot-animation` (AnimationTree and blending), `film-look-improve`.

Tried with bpy 5.3.1, Python 3.13 and Godot 4.7.2 on Linux: the three moves were found by name with the right lengths, two of them looping, and the attack was drawn in the engine. The chain of four links: the pictures of all three moves were looked at next to those of the two links before it, and Godot found the moves.
Not tried: a chain that Godot swings by itself in 3D, retargeting to another skeleton, root motion, fingers, faces, Unity, Unreal.
