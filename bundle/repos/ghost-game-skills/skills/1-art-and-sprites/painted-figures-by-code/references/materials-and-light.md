# Materials, strokes, light and lines

H = figure height, sole to crown. All of this is in `scripts/brush.py` and `scripts/render.py`; change it there.

## Strokes by stuff (half length, half width, how much strokes differ, shine)

| Stuff | half L | half W | differs | shine |
|---|---|---|---|---|
| skin | .022 | .0065 | .032 | .2 |
| face | .018 (x.7) | .0060 (x.7) | .024 | .2 |
| hair | .060 | .0040 | .18 | .5 |
| cloth | .052 | .0085 | .10 | 0 |
| wool | .040 | .0080 | .12 | 0 |
| leather | .034 | .0070 | .11 | .45 |
| metal | .030 | .0060 | .10 | 1.0 |
| wood | .055 | .0042 | .12 | .2 |
| bread crust | .024 | .0080 | .10 | .15 |
| glow | .012 | .0060 | .05 | 0 |

Three passes (size, cover, strength): (1.35, 1.6, .85), (.85, 1.2, .80), (.6, .45, .75). Count per piece = cover x area / (1.6 L W),
6 to 2600. Turn jitter .30 rad. Bend .35 u^2 x chance. Bristles .66 + .34 sin(9v + phase). The stroke runs dry toward its end.
Colour = base colour under its middle x (1 + differs x g) + differs x .25 x g2 x (1, .1, -1), the second part moving warm or cool.
Every stroke also writes a height, which later makes the shadow edge ragged.

## Base colour, before the strokes

- Cloth, wool, leather: lighter blots 28 % (size .15 H), darker 18 % (.09 H). More looks like camouflage.
- Hanging cloth: 8 painted folds round (3 on an apron), dark 92 %, light beside them 66 %, growing from the belt down.
- Other cloth: short creases in patches: a dark line along the zero line of noise, a light twin beside it.
- Hair: wave stripes round, lighter 55 %, darker 55 %. Wood: noise stretched along, dark 55 %. Metal: light and dark blots. Bread: browned
  and pale patches.
- Bottom of hanging cloth and legs: 35 % toward shade.

## Light

- Key from the upper left and front: (-.50, .62, .60), made length 1.
- shade(c) = c x (.52, .47, .62) + (.012, .006, .040). bright(c) = 1 - (1 - c) x (.62, .68, .80).
- lit = smoothstep(.02, .44, N.key + .55 height - .75 cast shadow - .30 hollow + .22 on the face). On the face height counts
  a fifth and shadows 45 %.
- Dark tone: 25 % the paint x (.66, .60, .84) + 75 % shade(paint); on face and skin 65 % and 35 %. Lit tone: paint x (1.08, 1.02, .93).
- After: a little warm light thrown up from the ground into the shade, lighter toward the face (.88 to 1.05), colour x 1.2 away from grey.
- Then: core shadow where turned away, bright() where facing, a shine by the stuff, a cool rim (.62, .84, 1.0) on the far side.
- A lamp lights what is near it in all three directions: warm (1.0, .69, .38), reach .24 H.

## Lines and smoothing

- Draw at twice the size and shrink.
- Smoothing: each pixel takes the mean of the calmest of four windows at its corners; not on the face.
- Outline colour .7 x (.055, .034, .068) + .30 of the paint beside it; width 1.9 px, kept between .0048 and .013 H, thin toward the
  light (.46) and heavy away from it (1.14), never under 1.5 px (a thinner line turns into a dim rim in small sprites).
- A shut-in see-through speck under (.012 H)^2 px is filled.
- Inner line where a nearer piece lies .016 H over another, thinner; none for the nose, faint on the face, none where a sleeve grows out of
  the trunk.
- Just inside the outline: broken warm white (1, .96, .84) on the lit side, cool on the other.

## The checks and their limits

| Check | Fails when |
|---|---|
| parts apart | two pieces that touch differ by under .060 in OKLab |
| backgrounds | over 45 % of the edge band is like day (196,214,226) or night (27,29,58): brightness under .12 and colour under .27 apart |
| holes | a see-through gap under (.012 H)^2 px not beside a hand or tool, or half-covered pixels inside |
| strokes stay | the same place of the paint sheet differs by over .040 (middle value) between two poses |
| shadows cool | in any piece, shade is not at least 8 % bluer against red than light |
| black shape | outline squared / area under 34, or it fills over 70 % of its box |
| pose reads | a pose shares over 93 % of its black shape with standing |
| painted | over .3 % of the body has no solid paint (hole, see-through figure, part cut off) |
| one shape | paint outside the figure, or a second loose shape |
| brushwork | a piece is a flat fill, or the paint is noise from pixel to pixel |
| same colours | a pose's colours differ from standing by over .12 |
| described | the recipe gives no hair, hat or clothes |

The checks do not see: a wrong but solid shape, a face that is ugly, a part missing in every pose.
