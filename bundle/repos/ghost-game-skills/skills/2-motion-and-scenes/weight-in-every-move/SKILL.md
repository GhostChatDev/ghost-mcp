---
name: weight-in-every-move
description: Use when a figure moves or hits without weight - poses snap, feet skate, blows feel like air, the struck one just stands. The exact method and numbers for 2D and 3D - poses as named numbers, wind up, creep, tremble, snap, settle, body order, melting moves, planted feet, late head, squash, held pose, the struck answer, camera - with Godot 4 code and a check that measures it.
---

# Weight in every move

A blow winds up, snaps, stops and settles. The body throws the weapon. Nothing pops and nothing is dead still.
The method was learned from a finished painted game. The fight timings below are the house rules, newer than that game.
A step is 1/60 second. H is the figure's body height.

![Films of a light and a heavy blow, black shapes, and the same poses on a 3D figure](example.png)

## The house rules (start here, change only on purpose)

| | Rule |
|---|---|
| Light blow | wind up 3-4, can hit 2, recover 5 steps |
| Heavy blow | wind up 9-12, can hit 3, recover 16-20 steps |
| Cancel | only after a hit |
| Input buffer | 6 steps, not counted down while frozen |
| Safe after damage | 48 steps |
| Hit stop | light 3, heavy 6, finisher 8 |
| Held pose on a hit | 2-4 steps, the first is a 1-step pop: 120 % wide, 80 % tall |
| Smear | exactly one step |
| Stretch | limbs up to 1.4 at the fastest step |
| Lead | eyes and hands one step before the body |
| Speed | full on step 1, no ramp |
| Character sheet | front, side, back at one scale, one palette, feet on one baseline |

How two of them fit the body order below: "eyes and hands lead" is for the
start of a move, the wind-up. In the snap the order is feet, hips, chest, arms, tip.

## Do it

1. **Poses are named numbers.** Hips, lean, bend, twist, hands, feet, weapon angle, nod, look. Give hands and
   feet a goal and solve elbows and knees (two-bone IK). Never key joint angles. File: `scripts/moves.json`.
2. **Draw three poses for a blow:** wind, hit, end. One code path plays every blow. Tune by hand only after that.
3. **Wind up fast, then creep.** `q = 1-(1-min(u/0.75,1))^1.7`, plus 0.07 more over the last quarter. From 8
   steps of wind-up, tremble in the last 3: hand height `sin(2.3i)*0.011 H`, lean `sin(1.9i)*1.6` degrees. A foe's
   long warning, over 24 steps, trembles in its last 8.
4. **Snap** in `clamp(startup*0.36, 1.1, 4)` steps, progress `k^1.35`. Each part reads the move ahead of time:
   feet 2.4 steps, hips 2.0, chest 1.2, head 1.0, arms 0.4, weapon tip 0. The striking part gets 0.
5. **Contact step:** the one smear, stretch 1.4, hit box opens. Then the freeze holds the clean pose.
6. **Follow through** over the active steps, `1-(1-i/active)^2.4`. Then hold 2-4 steps, pop on the first.
7. **Come home and settle once:** smoothstep to guard, then a damped spring on the lean (W 0.75, Z 0.55, peak
   at most 7 degrees). It crosses rest, comes back, and is gone in 11 steps.
8. **Melt one move into the next:** `offset = old - new`, add `offset * w²(3-2w)` with `w` = steps left / all.
   Steps: hurt 3, roll 5, jump 5, land 7, usual 9, turn at least 8, blow 0. A blow starts from the pose you are in.
9. **Feet do not slide.** Walk and run advance by distance, not time. A foot on the ground keeps its world
   place; if the pose wants it more than 0.075 H away, it takes a 5-step step, 0.045 H high, one foot at a time.
10. **Late weight.** Head offset spring `v = (v - off*0.26)*0.60 - push*0.8`, at most 0.034 H, where `push` is
    how much the chest's speed changed. Trunk squash spring (0.34, 0.66), kept in 0.78..1.20.
11. **The struck one answers** in the same step: warm flash 0.88, 0.62, 0.30, a 10-step jolt, shove 0.075 H,
    65 % of the fold already there in the freeze picture, the head after it. Then 48 safe steps.
12. **Camera:** still when nothing happens. A blow adds a kick along itself and trauma shake, at most 4 px on a
    180-line picture. No look-ahead change during a blow.
13. **Prove it** with numbers and a film (below), and have someone who did not make it watch the film.

| To know | Read |
|---|---|
| Figure recipe, pose words, solver, ink look, faces | [figure](references/figure.md) |
| Melt, blow timeline, plain blow, marks in the air, late weight, cloth | [motion](references/motion.md) |
| Feet, two fighters touching, struck answer, camera | [contact](references/contact.md) |
| Measuring, weak points, character sheet, Godot 3D | [proof](references/proof-3d.md) |

Not repeated here: [attack-animation](../attack-animation/SKILL.md) (smear shape, combos),
[run-jump-land-animation](../run-jump-land-animation/SKILL.md) (cycles),
[cloth-hair-follow-through](../cloth-hair-follow-through/SKILL.md),
[hit-sparks-and-dust](../hit-sparks-and-dust/SKILL.md). Where their timings differ from the house rules, the
house rules win in a game that follows them. That includes [feel-tricks](../feel-tricks/SKILL.md) (light hit stop 2
there, 3 here). The shareable formula gives a light recovery of 8 to 15 steps; the house rule of 5 is snappier.
[painted-duel](../../3-ideas-places-and-release/painted-duel/SKILL.md) names where its duel differs and why, and holds
the joined example: these figures driven by duel rules in a painted room (`duel/painted.gd`).

## Run the example (Godot 4)

`scripts/motion.gd` plays idle, run, any blow of `moves.json`, hurt, fall, land, and the poses guard, jump, roll and
kneel. It draws nothing. `figure2d.gd` draws flat parts with a lit side, a shade side and a back light;
`figure3d.gd` puts the same numbers on 3D capsules and balls.

```gdscript
extends Node2D
const Motion = preload("res://motion/motion.gd")      # copy scripts/ into the game as motion/
const Figure = preload("res://motion/figure2d.gd")
const Camera = preload("res://motion/camera.gd")
var m := Motion.new()
var fig := Figure.new()
var cam := Camera.new()
var ground := Vector2(320, 300)                       # where the figure stands on the screen

func _ready() -> void:
    Engine.physics_ticks_per_second = 60
    add_child(fig)

func _physics_process(_d: float) -> void:
    if Input.is_action_just_pressed("ui_accept"):
        m.press("light")                  # buffered for 6 steps
    var f := m.step()                     # one step: joints in f.j, f.smear, f.pop, f.flash
    if m.is_blow() and f.s == m.contact_step() and not m.landed and m.touches(f):
        m.hit_landed()                    # freeze 3 or 6, cancel is now allowed
        cam.hit(m.info().weight, Vector2.RIGHT)
    fig.frame = f
    fig.position = ground + cam.step(0, m.is_blow()) * (get_viewport_rect().size.y / 180.0)
    fig.queue_redraw()
```

- `m.start("run")`, `m.start("guard")`, `m.hurt()` (false while safe), `m.drop(0.6)` for a fall and landing.
- **Another rule system moves the figure:** `m.place(x, y)` before each step; the legs turn with the distance, forward
  or back, at any speed. Or set `m.run_speed`.
- **Turning:** set `fig.face = -1`, call `m.turn()` once and count `x` mirrored; the feet keep their places.
- **Another rule system's timings:** `m.add_move("row", 36, 4, 18, "heavy")`, then `m.start("row")`.
- **A struck figure** flashes by itself (`f.flash`). Small or four-legged foes are not covered: squash and hop them
  (0.8 high and 1.2 wide before the hop, the reverse in the air); pose a big foe by its duel state (not proven).

## Check

```
godot --headless --path SKILL_FOLDER -s scripts/check.gd
```

Must end in `PASS`. It plays idle, run, stop, light, heavy, hurt, fall and land and measures: planted foot
slide in 2D and 3D (at most 0.01 H, also driven from outside), hit stop as applied, the late head, squash,
tremble, wind-up and creep, shove, flash, landing beat, a turn, one-step pops, the first step the blade touches the hit box against the
step the box opens, one smear on the fastest step with stretch 1.4, the held pose and pop, the weapon hand clear
of the head, the order of the snap, the settle, the house numbers, buffer, cancel, safe time, camera.
To see it fail: add `-- --break=slide` (or `pop`, `box`, `settle`, `smear`, `freeze`, `late`, `squash`, `tremble`,
`linear`, `shove`, `land`, `flash`). Each must end in `FAIL`.
In your game keep the check and change `play()` to your moves. A new limit may be tighter, never looser to pass.

Pictures: `xvfb-run -a godot --path SKILL_FOLDER --rendering-driver opengl3 -s scripts/film.gd -- out.png`.
Look at them at real size too. Film a move the same way every time and judge it picture by picture.

## Not proven

- No person has played with these scripts. The numbers in the check show no pops and no sliding, not beauty.
- The house timings are not proven in a finished game. Neither is the 3D part.
- One simple figure with a short weapon. The turn is a mirrored melt, not a drawn turn. No combo, no finisher move,
  no phone speed.
- A light blow has 5 steps to recover, so the drawing is still easing home after the player may act again.
- The black shape at rest is still close to a blob; the figure is a mannequin, not a drawn character.
