# Faces of about 20 pixels

The grids are in [../scripts/heads.txt](../scripts/heads.txt). A head has layers, back to front: hair back, face (skin only), look (eyes, mouth, blush), hair front, brows.
So 10 looks x 6 hair styles give 60 heads from 20 grids. Everything sits on one field of 20 x 18, neck in the middle at column 10.

## The head from three quarters, row by row

| Rows | What | Numbers |
|---|---|---|
| 0 to 7 | skull and hair | nearly half of the head. Low foreheads look like cavemen |
| 8, 9 | tips of the fringe, brows | tips end just above the lash; let 2 to 4 px of skin show between them |
| 9 to 12 | eyes | lash in row 9. The eyes lie in the lower half of the head: that is what makes it young |
| 13 | blush | below the outer end of the near eye |
| 14 | mouth | in the middle between the eyes, a little to the far side |
| 16 | chin | 5 px wide, 1 to 2 px off the middle, towards the way it looks |
| 17 | neck | 3 px, a shadow tone right under the chin |

The far cheek is a plain skin line. No black line round the face: hair gets a dark line in its own colour, skin a dark red brown.

## Parts of the eye

- **Lash:** upper line only. 4 px for the near eye, 3 for the far one. Dark violet or brown, not black. No line under the eye.
- **Outer end of the lash:** one pixel lower = soft and friendly. Level = cool. Inner end lower = angry.
- **Iris:** 2 px wide, 3 px high, dark on top and bright at the foot. It always hangs from the lash. Three tones of one hue, the brightest as strong as you like.
- **White:** one column on the outer side of the near eye. A light violet grey. The far eye needs none.
- **Catch light:** one white pixel in the upper corner towards the back of the head, the same corner in both eyes.
- **From the front:** lash and white are mirrored, white outside, 4 px of skin between the eyes. The catch light is not mirrored: same side in both.
- **From the side:** a triangle: lash 4 px, one white column behind the iris. The iris is a column of 2 px near the edge of the face, 1 px of skin before it. A nose is 1 px that sticks out, in the row of the bright foot of the iris.
- **13 row head:** lash 2 px, then white and dark, then two bright pixels. That is the whole eye. Mouth 1 px.

## What a feeling changes

| Look | Lash | Iris | Brow | Mouth |
|---|---|---|---|---|
| calm | outer end lower | 3 rows | none | 2 px |
| smile | the same, more blush | 3 rows | none | 3 px and one soft corner up |
| laugh | an arch, 2 rows | gone | none | dark, open downwards, tongue |
| angry | inner end thick and low | 2 rows | falls to the middle | 3 px, straight |
| shout | as angry | 2 rows | as angry | 4 x 3, dark, tongue at the foot |
| hurt | two arrows that point to the nose | gone | rises to the middle | 4 px frame with teeth |
| surprised | as calm | 3 rows | 2 rows above the lash, level | 2 x 2, dark |
| shut | hanging arch in the row of the pupil | gone | none | 2 px |
| sad | one row higher in the middle | 3 rows | rises to the middle | 3 px, tear 2 px |
| cool | level | 2 rows | level and thick | 3 px |

Brows are drawn over the fringe in the dark hair tone. That is a habit of this style, and without it anger is not seen at all.
Men: use `cool` as the resting face, less blush, 1 row less iris. The skull stays the same.
In moves change the look at the contact, not slowly: a face has no pictures in between at this size.

## What makes it go wrong

The last row of [the example](../example.png) shows four faces that are wrong on purpose.

- **Scared:** the iris is an island in white. Also when the lash is as wide as the whole eye and the iris is only 1 px.
- **Doll:** same width of both eyes in three quarters, line all round, eyes that touch each other (under 2 px of skin between them).
- **Stiff:** catch light in the middle of the eye, both lashes flat, mouth exactly as wide as an eye.
- **Old:** any skin shadow between eye and mouth. At this size a nose shadow of 2 px is already a wrinkle.
- **Bearded:** the mouth touches the chin line. Leave one row of light skin between them.
- **Clown:** both corners of a smile up by a full pixel in full colour. Lift one, in the shadow tone of the skin.
- **Cross-eyed:** white on the nose side of one eye only.

## Hair

- Six tones, 0 to 5: line, deep shadow, shadow, body, light, shine. Dark on the back of the head, light towards the front above. White or black hair: keep all six, only closer together.
- The shine is a band in two pieces a third of the way down, with 2 or 3 px of the brightest tone in one of them.
- The fringe has gaps. The hole for the face is what you draw, not the hair.
- Every style needs one thing that breaks the ball: a lock past the chin, a tail, spikes of 2 to 3 px, buns.
- **Your own style:** copy a block in `heads.txt`, change its name (`[hair wave right front]`), keep the columns 7 to 16 of the rows 9 to 13 free for the eyes (one tip at column 11, between the eyes, is fine). A tip over the lash cuts it and the eye looks half asleep, add
  `[hair wave right back] at -3 8` for what lies behind the body. It turns up in `figure.py heads` and as `hair=wave` at once.
- Views: `right` has all six styles, `front` and `side` have bob and messy, `small` has bob, long and messy. To look left, mirror the finished picture.
