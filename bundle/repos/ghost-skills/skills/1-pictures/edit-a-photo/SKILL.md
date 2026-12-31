---
name: edit-a-photo
description: "Change a photo and keep the rest as it is: new background, better light, remove things, repair old photos, colours. Use when someone has a picture and says remove this, change the background, make it brighter, fix this old photo, put these photos together, or when an edit also changed things nobody asked for."
---

# Change one thing in a photo, keep the rest

At the end you have the photo with the change that was wished for, everything else as before, and a check that shows it.

## Do it

1. **Look at the photo first** and write down what is there: who, clothes, where the light comes from, how high the camera is, what is cut at the edges. Without this list you can't say later what went wrong.
2. **Ask whose photo it is** if a real person is in it (see "Real people").
3. **Write the order in four parts**, always in this sequence:
   - CHANGE: one thing, with its place in the picture.
   - TO: what is there afterwards, described as you would see it.
   - KEEP: the things that matter, by name. "Keep the rest" alone is too weak.
   - FIT: light, shadow, grain and sharpness like the rest of the photo.
4. **One change for each go.** Biggest first: things out or in, then background, then light, then colours, then sharpness and size.
5. **Always start from the best early version, not from the fifth copy.** Every pass softens skin and small letters. If three changes are found, put them together in one order for the untouched original.
6. **Mark the place** if the tool lets you paint over it. Paint a little larger than the thing, with its shadow and its mirror image.
7. **Check** (see "Look"), then keep the original, always.

What code can do exactly, do with code or sliders, not with a picture model: cutting, turning, brighter or darker as a whole, black and white, size, words on top. There nothing else can change.

## Orders to copy
Change what stands in [ ].

**Take something out.** Remove [the grey rubbish bin at the right edge, with the paper in it and its shadow on the sand]. Where it stood, continue [the sand with its small ripples and the line of foam behind it]. Keep the sunshade with its red stripes, the towel, the boat, the horizon and the picture's edges exactly as they are. Same light and same grain.

**New background.** Replace only the background with [a quiet garden wall with climbing roses, out of focus, about four metres behind her]. Keep her face, expression, hair with every loose strand, clothes, hands and pose exactly as they are, same size, same place in the picture. The new place has the same light as she has: [soft, from the left, cool]. Put [a soft shadow on the ground to the right of her shoes].

**Shop photo.** Put [this mug] on a plain [very light grey] ground. Keep its shape, colour, printing, scratches and handle exactly. Light: one large soft lamp from the left, a short soft shadow to the right that touches the foot of the mug. The mug fills 70 percent of the height, same space left and right.

**Better light.** Same photo, taken [an hour before sunset]: warm light from [the right, where the sun was already], longer soft shadows to the left, the sky a little darker than the faces. Lift the shadows [under the hats] so that eyes can be seen. Keep all people, faces, clothes and things as they are. Skin stays its own colour, only the light on it is warmer.

**Other time or weather.** The same street, same camera place, same houses, windows and parked bicycles, now [after rain in the evening]: [wet stones that mirror the windows, lights on in three rooms, dark blue sky]. No building moves, no window is added.

**Old photo, step 1, repair.** Repair this old photo: take away [the crease through the middle, the white specks and the brown stain at top left]. Keep every face exactly as it is, also where it is blurred. Keep grain, black and white, and the white border. Where something is torn away, continue only [the plain wall]; leave missing parts of a face missing.
**Old photo, step 2, colour (only if wished).** Give this black and white photo soft natural colours, as in a faded colour print: [her dress was dark green, the door was blue]. Skin, hair and all lines stay. What we don't know stays muted: grey, brown, cream.

**Colours only.** Change only the colour of [the sofa] from [beige] to [dark green #2F4F3E]. Its cloth, folds, seams, shadows and highlights stay. No green shine on the wall or on the person sitting there.

**From wide to upright.** Make this photo 9:16. Don't squeeze it. Keep [the dancer] at the same size in the middle, and continue [the stage floor below and the dark curtain above]. Add no other people.

**Several photos in one.** Number them and give each one job:
> Image 1 is the place and gives camera, light and size: a long table in a yard. Image 2 gives only the cake. Image 3 gives only the blue jug. Put the cake from image 2 in the middle of the table in image 1, about as wide as two plates, and the jug from image 3 behind it on the left. Keep the shape, colour and decoration of both. Their light comes from the upper right as in image 1, with short shadows to the lower left on the cloth. Nothing else from images 2 and 3 comes along: no hands, no background.

## A whole example
Wish: "make my beach photo nicer, that bin is awful". A bin is one thing, "nicer" is another. Order 1 is "Take something out", above. The check showed: bin gone, but the sunshade had turned orange. Order 2, again from the original photo: the same words, and in KEEP "the sunshade with two red and three white stripes, red stays the red of a letter box". Then "nicer": level the horizon and make the whole a little warmer with sliders, so that nothing else can change. (The script's demo draws this case, bin and sunshade, and checks it.)

## Real people: where the line is
- Fine: light, colours, background, dust, a passing spot on the skin, for a photo of yourself, or with that person's yes.
- Ask first and leave out without a yes: body shape, age, skin colour, clothes that say something else, a smile that was not there, putting someone next to people they never met.
- Never: nude or sexual pictures of anyone; someone doing or saying what they did not; papers, proofs, receipts, photos of damage or news that show something untrue; taking away another person's name or watermark; anything unfit with children.
- A dead relative: a repair is fine; new expressions, movement or colours only if the family wants them. Say what was guessed.
- When a place asks for it (news, shops, contests, some networks and laws), write next to it that it was changed with AI.
Say no to that part only, in one friendly sentence, and offer what is possible: "I can't undress or slim her, but I can make the light softer and take the bags away."

## Good and bad

| People notice | Why | Mend it with |
|---|---|---|
| "She looks like her sister" | the model painted the face anew | name the face in KEEP, mark only the background, or lay the old face over it with a mask |
| Looks glued on | light from another side, no shadow at the feet | say where light comes from and where the shadow touches |
| A bright line around the hair | cut too hard | "every loose strand", background colour near the old one |
| A ghost where the thing was | its shadow or mirror image stayed | name thing, shadow and mirror image |
| Something else is another colour | not in KEEP | go back to the original, name it with its colour |
| Wax skin | many passes, "make it better" | back to the original, one pass, "keep pores and grain" |
| Letters became rubbish | small print was painted anew | mark round them, or lay the original print on top |
| The picture got cut or stretched | the tool has its own sizes | say the shape, or lengthen the edges first |

## Look
```
python3 scripts/what_changed.py demo OUT_FOLDER
python3 scripts/what_changed.py before.jpg after.jpg --out sheet.png --area 77,55,20,38
python3 scripts/what_changed.py before.jpg after.jpg --out sheet.png --stay 30,10,40,85
```
`--area` is where change was allowed, `--stay` what had to stay (left, top, width, height in percent). The sheet shows every changed spot in colour, red if nobody asked for it; it also tells if the whole picture moved or got another tone. Then look yourself at twice the size, before and after side by side: each face, hands, letters, the edge between new and old, feet and shadows. Without tools: go through your list from step 1, line by line.
Score out of 10. 10 is: a person who knows the photo sees the wished change and finds no second one. A changed face is never more than 3. Mend the weakest thing first, from the original again.

## Works well with
`picture-prompts` to describe the new background. `same-character-every-time` if the person or figure comes back in more pictures. `thumbnails-posters-and-covers` for words on it. `picture-to-video` when the finished photo should move.

Tried: the script with Python 3.13, numpy 2.5 and Pillow 13 on a drawn beach scene: it caught the changed sunshade although the whole picture had been moved by 3 pixels and lightened. It compares place by place, so a picture that was zoomed or cut must get its old shape and size back first.
Not tried: the orders with a paid picture model, and the script with real photos of people.
