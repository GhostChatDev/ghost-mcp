# Feet, contact, the struck one, camera

## Feet

- All walking and running advances by distance gone. Keys (phase, value) are joined by a smooth ring.
- A person's run: stride 2.05 H per cycle, each foot down for 0.50 of it, lift 0.27 H, heel -14, 0, +46 degrees,
  air height `lift*sin(PI*u^0.72)^1.25` with a small back-kick. Walk: 0.92, 0.62, lift 0.07. The example uses
  stride 1.6 and stance 0.22 because its legs are short: check `|hip - foot| < 0.995*(thigh+shin)` at both ends.
- A hopping or galloping animal: put its down times and landing places as numbers (one round 1.36 H, each foot
  down 0.42 of it) and compute the foot as `front - round*u`.
- Planted feet: more than 0.075 H from where the pose wants it, step in 5 steps, 0.045 H high, one foot at a
  time (both beyond 0.20).
- Brake: the far heel digs in at step 3, the near at 5, slide to step 15, then step home.
- Jump: leave the ground at once, but keep the drawn feet on the floor until the body has risen 0.42 H of the
  crouch-to-stretch range. The crouch hides inside the rise, so the button never waits.
- The pop scales trunk, head, arms and weapon. Planted feet stay, or the pop makes them slide.

## Two fighters touching

1. Rules pick the contact point. Correct the attacker to reach it in up to 8 rounds: 5 move the hand (0.20 H) and
   hips (-0.20..+0.12), 3 turn the weapon by 0.95 of the error. Leave 0.10 H of weapon past the contact.
2. Freeze both. House rule 3, 6, 8. (The source game used 0, 2, 4, 6, 8 by weight for crowds, 8 to 16 in duels and at
   most 2 during a chain of 10 hits or more.)
3. A heavy stab straight down stops with the point just inside what it hits, so it never freezes in empty air.
4. A blow may step in at most 0.5 H toward the target, never off a ledge.

## The struck one

Contact point: a quarter into the overlap of hit box and body, on the side the blow came from. If the weapon
line is known, take 13 points from 0.28 to 1.0 of it and use the one nearest the body.

| Part | Numbers |
|---|---|
| Flash | warm white at 0.88, 0.62, 0.30 over 3 steps, then none for 9. Outline stays dark. Never a white screen |
| Jolt | 10 steps (5 on a block), `s=(jolt/10)²`, 1.4 times for heavy: wide `1+0.17s`, tall `1-0.13s`, shove `0.075 H * s` |
| Fold | springs: trunk (stiff 0.11, keep 0.76), head (0.16, 0.72). 65 % of the trunk fold at once; the head trails |
| High or low | `top = smoothstep(0.52, 0.78, hit height)`: low folds him round the blow, high snaps him back |
| Star | 4 thin triangles and two discs, 0.27 H (heavy 0.40), 6 steps, random turn. Not on a block |
| Bits | 7 (heavy 12), away from the blow, 1.5 to 7 px per step at 240 px height, gravity 0.22, 14 to 26 steps |
| Scratch | 4 + 2*weight lines fanned over 3.6 rad, 0.10 to 0.15 H, 11 steps |
| Sound | weapon, crack, body, material, tail; at most 3 hit sounds at once; pitch 4.5 % either way |

Each answers one question: where (star), which way (bits, shove), how hard (size, hold), what was hit (bits,
sound). Draw all of it in one painter, not several. Effect art: `hit-sparks-and-dust`.

## Camera

On a 180-line picture; multiply by height/180.

- Hero held hard sideways. Look-ahead starts after 12 steps of one facing, eases 0.12, returns at a third of
  that speed, does not change during a blow. In the air let the hero rise 34 px before following.
- Kick: added along the blow, then `v = (v - kick*0.25)*0.7; kick += v` (back in about 4 steps with a small
  overshoot). By weight 1.4, 1.9, 2.6, 3.0 px.
- Trauma 0..1, added by weight 0.28, 0.44, 0.60, 0.76, fades 0.05 per step, through freezes too.
  `power = 4*t*(0.4+0.6t)*(1-min(|kick|/4,1))`, times `0.6 sin(0.61c+2.4k)+0.4 sin(1.07c+4.1k)` per axis k.
  Total at most 4 px.
- Duel (foe within 3.2 H): zoom to 1.42 between the two (0.045 of the gap per step), 1.60 for the last stroke
  (0.16), feet at 0.74 of the height.
- A "less motion" setting removes shake, kick, flash and halves particles.
