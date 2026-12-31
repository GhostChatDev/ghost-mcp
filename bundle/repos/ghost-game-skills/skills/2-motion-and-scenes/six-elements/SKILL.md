---
name: six-elements
description: Use when a game needs ice, water, fire, earth, wind or light powers, or when elemental effects look like one shape in six colours. Six own outlines with exact numbers - weapon, swing trail from the true path, hit bits, what stays on the foe, a big form and a sound idea, one JSON row each, a Godot 4 example in 2D (3D is only a mesh sketch), and a measured test picture (light, middle, dark, grey, black).
---

# six-elements

Each element is its own creature: its own outline, its own way of falling, then its own colour.
Order of work: **outline first, then fall, then colour**. H = the hero's body height. A step is 1/60 second.

![Six swings on a light, middle and dark place, then as black shapes](example.png)

## The six

| Element | Trail outline | Weapon | Bits (fall) | Stays on the foe | Big form | Sound idea |
|---|---|---|---|---|---|---|
| Ice | separate faceted crystals, air between, one hair line | spike with thorns | shards (2.2) | six-arm stars, rime spikes at the feet | crystals marching | glassy crack |
| Water | one smooth unbroken crescent, drops round it | curved blade, round fist | drops (1.4) | drips, rings at the feet | rolling waves | splash, rising bubbles |
| Fire | thin sweep, tall flames that point UP | saw edge, flame fist | sparks (-0.6, rise) | five flames | wall of flames, embers | roar and crackle |
| Earth | chain of uneven rocks and spikes | knuckled rod, rock fist | stones (1.8) | hopping rocks, dust | teeth of stone | low thud, gravel |
| Wind | three thin crescents and curls, hollow | outline blade, chevrons | leaves (-0.2) | bands round the body | stacked funnel | swelling air |
| Light | narrow glowing arc, rays, big four-point stars | straight beam, star guard | stars (0, they hang) | stars orbiting the head | rays, rings, great star | bell chord |

The numbers for every shape: [shapes](references/shapes.md).

## Steps

1. Copy `elements.json`. One row per element holds 4 fresh tones, 4 older tones, the dark line, the light colour,
   weapon, trail, bits and fall, status, big form and sound. One "current element" reads the row, so the parts
   cannot drift apart. Change the numbers and colours; keep six DIFFERENT names in each column.
2. Record the weapon every step while it swings: `(grip, tip)`. Between two steps add 4 samples, **turning**
   the fist round the shoulder and turning the blade. The trail is built from these samples only.
   Life, record window, weapon growth: [trail and weapon](references/trail-and-weapon.md).
3. Build the six trail builders and six weapons (`scripts/shapes.gd`). Never one polygon recoloured.
4. Add the hit bits, the foe's status and its answer to the blow: [on the foe](references/on-the-foe.md).
5. Add the big form in a back and a front layer, and the sound: [big form and sound](references/big-and-sound.md).
6. Make it readable: every effect has its own dark line, takes 28% of the place's light, and in a dark place
   the line turns into a pale rim. No additive glow over the foe: [readable](references/readable.md).
7. Render the test picture, run the check, LOOK at the picture at full size and in grey. Name all six with the
   colour gone, or mend the outline. Then ask someone who did not make it.
8. In 3D read [3d](references/3d.md). It is not proven in a finished game.

## Run the example (Godot 4)

Open this folder in Godot and press Play: six swings loop. Keys `1 2 3` light, middle, dark place,
`B` black shapes, `F` big forms. Data: `elements.json`. Path: `scripts/swing.gd`. Shapes: `scripts/shapes.gd`.

```gdscript
var path := Swing.record(swing_u)          # true samples of (grip, tip), 0 = wound up, 1 = contact
var now: Array = path[path.size() - 1]
Shapes.trail(pen, row, path)               # behind the hero
Shapes.weapon(pen, row, now[0], now[1])    # on top
Shapes.bits(pen, row, now[1], steps_since_hit)
Shapes.status(pen, row, foe_feet, foe_w, foe_h, steps_since_hit)
```

The shapes are drawn for a 160 px hero facing right. In your game keep your own `(grip, tip)` of every step, and:

```gdscript
var to := Swing.fit(shoulder_px, hero_height_px, facing)     # facing: 1 or -1
draw_set_transform_matrix(to)
Shapes.trail(pen, row, Swing.from_samples(samples, to))
```

Positions you pass to `bits`, `status` and `big` then go in drawing space too: `to.affine_inverse() * point`.

## Check

All must end in `PASS`. A limit is never raised or lowered to let a shape in: mend the shape.

```
godot --headless --path . -s scripts/check.gd                  # rows, path, fall numbers
python3 scripts/make_sounds.py /tmp/six-sounds                 # writes six WAV files
godot --path . -s scripts/picture.gd -- /tmp/six               # needs a display
godot --path . -s scripts/picture3d.gd -- /tmp/six             # needs a display
```

On a machine with no screen: `xvfb-run -a godot --path . --rendering-driver opengl3 -s scripts/picture.gd -- /tmp/six`.

`picture.gd` writes `test-picture.png`, `test-grey.png` and `big-forms.png`, and fails when:
an effect's mean brightness step from the place around it is under 0.20; under 60% of its outline steps 0.15;
over 2% of a panel is burnt white; trail, weapon and bits cover over 45% of the foe or 34% of the hero (a little stricter than the 35% film limit in `our-game-formula`); two
black shapes (swing or big form) share over 45% of their joined area. It also renders trail, weapon, bits and status alone: each must be there and be six
different shapes. Add `same`, `one=weapon` (or `one=trail`, `one=bits`, `one=status`) or `no=trail` after the folder
to break it on purpose: each must end in `FAIL`.

## Where water, dust and fire marks sit

A ring, puddle, dust cloud or shadow belongs on the surface under the point, flattened, and only once something touches it.
In mid-air draw only drops that fall: [where-it-sits](../../1-art-and-sprites/bake-sprites-from-code/references/where-it-sits.md).

## What is still unproven

- The source game used one trail and arm shape, only recoloured. The six outlines here are a mend made
  for this skill. They passed the checks above and the author's own eye. No stranger has named them yet.
- Stand-out is measured by brightness only, on flat made-up places, on one frame of one swing. Big forms are
  checked for different shapes, not for stand-out. A busy painted background may need a wider line.
- The margins are thin in places (water and earth share 43% of 45%, so do the big water and fire forms; wind stands out on 74% of its outline on the light place).
- Not played in a fight with many foes, not timed on a phone, the sounds not listened to.
- 3D: a sketch. Meshes render and differ in one fixed view; they read only the row's colours, not its trail,
  weapon, bits or status fields, and their weapons are not held by an arm. No 3D game has used them.
