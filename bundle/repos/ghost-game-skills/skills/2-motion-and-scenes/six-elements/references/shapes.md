# The six shapes, with numbers

Radius words: r = 0 at the fist, 1 at the point of the weapon. v = 0 at the tail of the trail, 1 at its head.

## Tones (bright = fresh, deep = older), dark line, light thrown on the place
| Element | bright | deep | line | light |
|---|---|---|---|---|
| ice | #8370b4 #bfb6e9 #e5e2ff #fcf8fe | #6a5eb1 #ad9bd9 #dcd6f3 #fcf8fe | #2b1250 | #b0aaf9 |
| water | #06646c #02a6ad #7fe3da #e3fffa | #004b57 #00869a #57c5c5 #d7f6ee | #00212b | #00b8bd |
| fire | #9c0b4a #ee3e2c #feba08 #f5f3d2 | #740945 #ca2844 #f79103 #f2ebba | #3c0025 | #fe672b |
| earth | #53532c #8a8240 #bdb177 #eceec5 | #383b1c #60642d #a2a369 #dbd6af | #171907 | #bdb967 |
| wind | #489b52 #91d985 #d9faca #f5feeb | #2e8247 #72c172 #c2f1b6 #f5feeb | #0b3b14 | #9eed7d |
| light | #a0aa3b #e4e842 #f1fda2 #fdfef0 | #879627 #cbd13b #f2f381 #fdfef0 | #404809 | #f1f064 |

Tone roles: 0 dark body, 1 middle, 2 light face, 3 sparkle and paling edge. The line is darker than tone 0.

## Ice
- Trail: 7 crystals at v = .14 .27 .40 .53 .66 .79 .93, long axis pointing out, length 22 to 62 px at H 160
  (0.14H to 0.39H), width 0.36 of length (at most 19 px), paling to the tail. One hair line at r = 1.12.
- A crystal: six corners, two facet tones, a white ridge, a 1.8 px line.
- Weapon: spike with two side thorns, a six-corner lump on the fist.

## Water
- Trail: one mass from r = 1.06 inward, width 0.56 x sin(PI x 0.62v)^0.8, dark core, mid outer part, white rim
  on a 6 px dark line, two thin streaks inside, 12 teardrops at r 1.13 to 1.29 on the lower two thirds.
- A drop: round head, pointed tail three radii long against its motion, a light dot up and left.
- Weapon: an S-curved blade 15 px wide at the middle, a round fist 0.08H across.

## Fire
- Trail: 8 flame tongues at v = .08 + .122 i, height (34 + 42v) px x 1.3 or 0.8 by turns, pointing UP whatever
  way the blade went; a narrow sweep (width 0.20 x smoothstep(0, .7, v)) in three hard tone steps.
- A tongue: ten points with two side teeth, three nested layers (1, .68, .38).
- Weapon: four saw teeth, a hot middle line, three small flames on the fist.

## Earth
- Trail: rocks along r = 1.01, radius 5 to 17 px, the next one laid before the last ends (1.45 radii apart),
  3 px in and out by turns, a spike on every third, three clods flying outside.
- A rock: five uneven corners, faces light from up-left and dark below, a 2.6 px line. Never a neat square.
- Weapon: a rod with three rocks that grow toward the end, a big rock fist.

## Wind
- Trail: three thin crescents at r = 1.05, .78, .52, half widths 4.6, 3.4, 2.4 px, pale core on a dark green
  line 1.7 px wider; two curls (22 points, radius 17 to 4 px); four leaves outside. Keep the air between.
- Weapon: a blade drawn as an outline only, three chevrons inside, two rings for the fist.

## Light
- Trail: arc from r = 1.04 inward, width 0.17 x smoothstep(0, .8, v), white outer part, a faint halo,
  7 rays from r = 1.11 (long and short by turns), five four-point stars of 10 to 19 px at r .5 and 1.36.
- A star: waist 0.24 of the radius, a dark olive line, a white middle of 0.55.
- Weapon: a straight narrow beam, a cross guard, a star on the fist, a faint outer wedge.

## Thrusts and punches (they sweep no area)
A lance of three nested six-point spindles (width 1, .62, .28) with two flat rings behind the point, made one
step before contact. u = age/13: length lerp(.62, .30, u^2)h, half width .085h(1-u), rings at (.14+.10u)h and
(.34+.10u)h with radii .20h and .13h. h = H for a thrust, .62H for a punch. Give its bits the element's shape.
This part is not drawn by the example.
