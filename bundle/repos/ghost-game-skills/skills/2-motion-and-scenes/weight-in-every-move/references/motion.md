# Motion: melt, the blow, marks in the air, late weight, cloth

## Melting one move into the next

On a new move, unwind old angles toward the new goal (nothing goes the long way), keep `offset = old - goal`,
and each step draw `goal + offset * w²(3-2w)`, `w = left/total`. The goal keeps moving underneath. Feet are left
to the foot rule (or use `w` cubed). No transition table is needed.

| Into | hurt | blow | roll | jump | knocked out | launched | land | usual | weapon back to front | turn |
|---|---|---|---|---|---|---|---|---|---|---|
| Steps | 3 | 0 | 5 | 5 | 5 | 5 | 7 | 9 | 26 | at least 8 |

- A long weapon stays out of the melt: at most 15 degrees per step and hands 0.07 H per step, along a chain of
  fixed places round the body, 4 steps of ease, never across the face. Easier: keep the weapon short.
- The chest's turning speed grows by at most 19 degrees per step per step (less when hurt or running).
- A broken-off roll or spin finishes: `left = rest*(1-u)²` over 6 to 16 steps.
- A blow out of a run: hips run on 0.20 H and lean 9 degrees more, back over 16 steps.
- Other figures: weapon at most 8 degrees per step (12 in a roll), the far hand lets go and re-grips slowly.

## A drawn blow, part by part

Keys as (pose, step), contact = 0, for a slow drawn stroke: wind -4.2, over -2.1, hit 0, past +2.4, end +6.5.
Split the pose into feet, hips, chest, arms, head, weapon. Each part reaches every pose earlier by its lead
(2.4, 2.0, 1.2, 0.4, 1.0, 0). Interpolate each number with cubic Hermite, tangent = harmonic mean of both
slopes, 0 where the signs differ. The weapon gets its own keys as direction vectors, so it sweeps an arc.
After contact add `G*e^(-ZWt)*sin(ft)/f * speed into the hit`, `f = W*sqrt(1-Z²)`, W 0.75, Z 0.55, G 0.40, at
most 7 degrees and 0.035 H, for hips, lean, twist, nod. A new blow inherits the old speed `v*t*(1-t/4)²` over 4
steps. Vary chains with two rows of strokes. Tuning this per stroke does not scale: build the plain blow first.

## The plain blow (what the example code does)

- Wind-up 0..1: quick into the pose, then creep. With long warnings (over 24 steps) also pull the near hand back
  0.03 H and lean 3 degrees more, and tremble in the last 8 steps (not in the calm setting).
- Strike: `clamp(startup*0.36, 1.1, 4)` steps (to 5 with a middle pose), progress `k^1.35` (`k^0.95` with one),
  through wind, middle at 0.5, hit. A thrust may stretch 30 %.
- Active: ease from hit toward end over at most 5 steps.
- Recovery: overshoot `1+0.10*sin(min(t/0.36,1)*PI)`, then smoothstep to guard from t = 0.34.
- Each phase has its own face. Nothing is fully still before a hit.

A warning the player can answer needs more than a house light blow of 4 steps: no foe under 10 steps, and a blow the player must read and
answer 20 or more (`painted-duel`). The house timings are for the hero.

## Marks in the air come from the true path

Store weapon hand and tip in world pixels each step, so the mark cannot disagree with the body.
Between two steps add 5 points by turning about the hand, smooth 5 passes of (1,2,1)/4, never below the floor.
Width by weight 0.34, 0.46, 0.54, 0.70 H; profile thin at the old end. It stands 4 steps and crumbles over 10.
Far side darker and under the body, near side over it, thinned over the face. The house rule asks for one smear
step in the figure; a mark that stays after it is an effect, and is your choice. Shape and colour:
`attack-animation`, `hit-sparks-and-dust`.

## Weight that arrives late

- Each step take the chest point; `push` = its second difference, at most 0.05 H, ignore jumps of 0.25 or more.
- Head: `v = (v - off*0.26)*0.60 - push*0.8`, `|off| <= 0.034 H`, the face nods 230 degrees per H of lag (max 9).
- Head tilt: `t = (t - off*0.24)*0.72 + turn change*0.06`, at most 7 degrees.
- Carried weapon: `v = (v - x*0.20)*0.74 - push.y*1.5`, -0.004..0.046 H.
- Squash (trunk `1/sqrt s` wide, `s` tall): spring (0.34, 0.66), 0.78..1.20. Jump 1.10 falling to 1.05 over 14
  steps, fall 1.0 rising to 1.09, land 0.93, landing beat `1-0.17*power` for the head for 7 steps.
- Landing beat: down in 3 steps `1-(1-s/3)^1.6`, hold `5*hard`, up over `8+6*hard` with -0.07 overshoot, arms and
  nod 3 steps late. `hard = clamp(0.42 + fall_steps/24*0.58, 0.42, 1)`, times 0.45 if running on. It plays over
  whatever comes next and never locks input.

## Cloth and hair

Use `cloth-hair-follow-through`. The same idea held in the source game: point chains in world space, three rounds of
length constraints, push out of legs, back, head and eyes, a head sphere so nothing covers the face.
