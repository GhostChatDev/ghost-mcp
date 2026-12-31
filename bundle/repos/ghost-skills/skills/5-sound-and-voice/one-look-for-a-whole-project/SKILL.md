---
name: one-look-for-a-whole-project
description: "Keep one look across all pictures, videos, pages and music of a project, with one card for every prompt. Use when someone makes a brand, a series, a channel, a shop, an event or an app and the pieces should belong together, or says that each picture looks different, or asks for a style guide, brand colours, a mood board, a palette, fonts or a common look."
---
# One look for a whole project

At the end you have one look card, as a picture and as words. It fixes colours, light, letters, shapes, motion and
music, and its words go unchanged into every prompt, so that ten pieces look as if one hand had made them.

## Do it

1. **Ask three things at once:** what is it and for whom; which pieces are needed; one place, object or moment that it should
   feel like. Is there a logo, a font or a colour already? Then that is fixed and all the rest is built around it.
   Without answers: choose yourself, say what you chose, go on.
2. **Find one real scene that holds it all**, seen by somebody who was there. Not "calm and fresh" but "the first ferry at 5:40,
   deck still wet, one lamp in the wheelhouse". Every choice below comes from that scene. If it would suit ten other projects
   as well, look for a stranger one.
3. **Decide these nine things**, each in one line that a person could check with their eyes or ears:

   | Thing | How to say it | From the ferry |
   |---|---|---|
   | Colours | 5, each with a name, a hex number, a job and a share | wet fog 45 %, harbour green 25 %, old zinc 18 %, buoy orange 7 %, wheelhouse lamp yellow 5 % |
   | Light | from where, how high, hard or soft, what it does to the ground | one low sun from the left just after rain, long soft shadows |
   | Letters | one for titles, one for reading, and one rule | heavy and wide, set tight from the left edge like a name on a hull |
   | Shapes | 2 or 3 forms, how round the corners are, how much stays empty | long flat blocks, worn corners, round portholes, one empty third |
   | Surface | what it would feel like | chalky paint, small scratches, fine grain |
   | Camera | height, lens, level or tilted | eye height, 35 mm, level horizon |
   | Motion | length in seconds, a curve, where from, what never happens | 0.8 s, glides in from the left, settles, no bounce |
   | Music and voice | beats a minute, 3 or 4 players, one odd sound, one voice | 84, double bass, felt piano, brushes, a far foghorn |
   | Never | 3 to 6 things | neon, purple gradients, lens flares |

   Jobs of the five colours: `background`, `text`, `second`, `accent` (only what one should touch or look at first), `light` (the glow).
   The shares do the work: the same five colours in other amounts are another project.
4. **Make the card.** Without tools: write the block of step 5 by hand. With Python: run the demo, change its `look.json`, make your own.

   ```
   python3 scripts/look_card.py demo out
   python3 scripts/look_card.py make my-look.json my-out
   ```

   It checks that text can be read (contrast 4.5), that no two colours are taken for each other, that the shares are 100 and that no
   empty words such as "stunning" stand in it. It writes `look-card.png`, `look-card.txt` and `look.css`.
5. **Put the same words into every prompt.** New is only the first sentence: who does what, where. Never write the look anew "in other
   words": small changes add up. Ready for a picture:

   > A woman in a yellow raincoat ties the first rope at the pier, seen from behind, breath visible. Light: one low sun from the
   > left just after rain, long soft shadows to the right, wet ground that mirrors a little. Colours: mostly wet fog grey-green
   > (#D5E0DB), large areas of deep harbour green (#0F3B3D), some old zinc (#7FA09C), a little buoy orange (#AD3511), one touch of
   > lamp yellow (#F6C65B). Shapes: long flat blocks with softly worn corners, round portholes, one empty third on the right.
   > Surface: chalky paint, small scratches, fine film grain. Camera: eye height of a person who stands, 35 mm, level horizon.

   For the other kinds, one new line each and the rest as it is:
   - **Video:** the same, then "The rope pulls tight once, water drips from it, the camera does not move. 5 seconds." and the motion line.
   - **Title or clip by code:** the letters, `--move` from `look.css`, the accent for one word only.
   - **Music:** "Instrumental, 84 beats a minute, warm double bass, soft felt piano, brushed snare, one far foghorn note in D, much air."
   - **Page or app:** the values of `look.css`; pictures get the same crop, the accent only on buttons.
   - "Never" goes into the field for unwanted things if the model has one. Without it, say what is there instead: "plain sky" for "no neon".
   - Models do not hit hex numbers exactly. The colour's name does most; correct the last bit afterwards.
6. **Make one picture first, until it is right.** Give it along as a reference with every later one, if the model takes pictures.
   Then one of each kind (a picture, 5 s of video, a page) and compare before you make the other twenty.
7. **Change only on purpose.** One person keeps the card. A new version gets a number and a date, and says what changed.

### Three more starts, as unlike as possible
- **A radio show about insects:** soot plum, moth cream, wine felt, radio-dial green, bulb pink. One bare bulb from the upper right, hard
  edges. A bookish serif, set close. Square cabinets, one perfect dial. 0.3 s, clicks into place. Plucked cello and toy organ, 112.
- **A swimming course for people over 60:** pale tile, deep-end blue, rubber-cap red, towel ochre, noon white. Light from above, broken by
  water, no hard shadow. Round, wide, large letters. Circles and lane lines. 1.2 s, everything floats up. Vibraphone and slow clarinet, 72.
- **A shop for used tools:** packing-paper brown, blue-black ink, enamel green, chalk white, rust. Flat light of a grey day from above.
  Letters like stencils on crates. Everything lies in rows at right angles, seen from straight above. 0.2 s, set down with a thud, 100.

Always: brands, logos and fonts only with the owner's right. No artist, film or studio as the name of the style: say what one sees.
Real people as they are, and only if they agree; nothing sexual, no child in anything unfit. Say it was made by AI where the law or the place asks for it.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| Same colours, still two worlds | light and shares differ | light word for word the same, compare the shares |
| It looks like everybody's page | the scene of step 2 could belong to anyone | another scene, one colour that comes only from there |
| All is loud | the accent is everywhere | accent under 10 %, one place in each picture |
| Video and page feel strange together | the page jumps, the film glides | one length and one curve for both |
| Text can't be read on the colours | chosen by eye | let the script check, or take the darkest on the lightest |
| It drifts after ten pictures | prompts copied from the last one and changed | always copy from the card, never from the last prompt |

## Look

Open `look-card.png`: the same still life as a picture, as a film frame and on a page. Then lay at least 6 real pieces side by side, small
as thumbnails, and look with half-closed eyes. Which one falls out? Score out of 10: 3 for light, 3 for colours and shares, 2 for
letters and shapes, 1 for motion, 1 for sound. A 10: with the name covered, a stranger still picks out the pieces that belong
together. Mend the one that falls out, or the card if three do.

## Works well with
`picture-prompts`, `same-character-every-time`, `thumbnails-posters-and-covers`, `video-shot-prompts`, `motion-basics`, `music-and-song-prompts`, `sound-effects-and-mix`; for pages `frontend-design`

Tried here: the script with Python 3.13, numpy 2.5 and Pillow 13.0, for the ferry (bright) and the radio show (dark, light from the right).
If a font of the card is not on the machine, the picture shows another one. Not tried: the prompts in a real picture or video model.
