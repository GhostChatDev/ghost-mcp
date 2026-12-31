---
name: film-look-and-colour
description: "Mend the light and colour of a video, then give all shots one look, with skin that stays right. Use when a video is too dark, too orange, too blue or pale, when clips from different places or cameras do not match, when someone wants it to look like a film, warm, cold, old or black and white, or when it cannot be seen on a phone in the sun. Slider tables, look words, and a script that writes colour tables (.cube)."
---
# Film look and colour

At the end every shot has right brightness and a white that is white, all shots carry the same look, and faces look like people.
The order is the whole secret: **mend each shot first, then put one look over all of them.** A look on a wrong shot makes it more wrong.

## Do it
1. **Take one still from the middle of each shot** and put them side by side in one sheet. Choose the best one: that is the master shot. All others move towards it.
   ```bash
   ffmpeg -n -ss 2 -i shot1.mp4 -frames:v 1 shot1.png
   ```
2. **Brightness.** Faces decide, not the sky. On a scale of 0 to 255 the lit side of a light face sits near 180 to 215, a middle brown face near 110 to 160, a deep brown face near 65 to 115. Do not pull all faces to one number: deep skin that is made pale is a mistake, deep skin that sinks into the dark is one too.
3. **White.** Find something that is grey or white in real life: a paper, a plate, a shirt, a wall you know. Take a place in even light, not the brightest spot beside a lamp. Its red, green and blue must be within 6 of each other. No such thing in the shot? Match the skin to the master shot.
4. **Contrast.** The darkest real thing (hair, a dark coat) at 12 to 25, white things at 225 to 245. Only lamps, sun and glints may reach 255.
5. **One look.** Pick one row of the table, the same for all shots. Start at half strength. Go up until you notice it, then one step back.
6. **Check on a phone**: brightness of the phone at 40 %, then outside or beside a bright window. Can you still see the eyes? If not, raise the middle tones by 5 to 10 %, not the whole picture.

### Sliders for any editing app (-100 to 100, starting values)
| Look | For | Exposure | Contrast | Lights | Darks | Warmth | Colour | Fade |
|---|---|---|---|---|---|---|---|---|
| Clean day | shops, how-to, food | 0 | +12 | -10 | +5 | +3 | +6 | 0 |
| Warm evening | home, family, craft | 0 | +15 | -15 | 0 | +18 | +4 | 3 |
| Cool morning | calm, health, work | +3 | +8 | -10 | +8 | -14 | -14 | 6 |
| Faded paper | memories, old places | +2 | -10 | -15 | +15 | +8 | -22 | 20 |
| Night street | music, city | -8 | +18 | -5 | +8 | -6 | -10 | 4 |
| Phone in the sun | adverts seen outside | +8 | +20 | -12 | +18 | 0 | +10 | 0 |
| Black and white | faces, shapes, no brands | 0 | +30 | -8 | +5 | 0 | -100 | 0 |

If the app has a skin or orange slider, take back half of what warmth added there.

### With the script (steps 2 to 5 exactly)
```bash
python3 scripts/film_look.py demo out/                                  # see it work first
python3 scripts/film_look.py fix shot1.png 210,200,30,20 fix1.cube 118  # box on something grey; white paper: 210
python3 scripts/film_look.py make warm-evening look.cube
python3 scripts/film_look.py apply fix1.cube,look.cube graded/ shot1.png
ffmpeg -n -i shot1.mp4 -vf "lut3d=fix1.cube:interp=tetrahedral,lut3d=look.cube:interp=tetrahedral,format=yuv420p" \
       -c:v libx264 -crf 18 -c:a copy -movflags +faststart shot1-graded.mp4
```
One `fix` table for each shot, one look table for all. `-n` never writes over a file. The `.cube` files also load in most desktop editing programs. Log or HDR film must be turned into normal colours first (`edit-phone-footage` has the command).

### No tools: say the look when you ask for the picture or video
Put the same line, word for word, at the end of every shot. It names the light, not a style. A look needs a light source, a dark tone, a light tone and one rule for skin.

- **Warm evening:** `Low sun from the left through a dusty window, cream lights, dark brown shadows with a little blue in them, skin natural with a soft warm edge, white shirt still reads white, gentle contrast, fine grain.`
- **Cool morning:** `Overcast light from a large north window, pale grey-blue walls, shadows soft and slightly teal, lips and cheeks keep their red, colours quiet except one mustard-yellow object.`
- **Night street:** `Wet street after rain, one warm shop window lights the face from the right, everything behind falls to deep blue but the buildings stay visible, no neon, skin keeps its own colour on the lit side.`
- **Faded paper:** `Soft noon light through a thin curtain, blacks washed to dark grey, whites like old paper, greens turned towards olive, skin a little pale but not yellow.`
- **Black and white:** `Black and white, hard side light from a single small window, pale plaster wall, dark wool coat with visible weave, bright eyes, wide range of greys between the two.`

## Good and bad
| People notice | Why | Mend it |
|---|---|---|
| Faces like oranges | warmth was put on everything | take warmth back in the skin only, or lower the look to half |
| Colour jumps at every cut | look put on shots that were not mended | step 2 and 3 for each shot, then the same look again |
| A white hole for a sky or cheek | burnt out while filming | cannot be brought back: use another take, crop, or let it be small. The script leaves it white, never dirty grey |
| Grey mist over everything | fade and lifted darks together | one of the two, and put back 10 contrast |
| Grain and blocks in dark parts | shot was made more than 4 times brighter | go less far; a dark scene may be dark if the face reads |
| Dark-skinned person disappears in a night look | the look was judged on one light face | judge on the deepest and lightest face of the film |
| Blue or green edges on white | one colour is full, the others not | lower brightness first, then colour |

## Look
Make two pictures: **(a)** all shots in one column, before, mended, with the look; **(b)** your master shot in three looks. Squint at (a): no row may stand out. In (b) look only at the faces, then only at white things.
Numbers from `check`: burnt lights under 1 %, dead blacks under 2 %, middle over 60 for anything watched on phones.

Score: 10 = the cuts cannot be seen in the colour, whites are white, each face looks healthy and like itself, and nobody says "nice filter". 7 = right but with no feeling of a place. 4 = a strong look with wrong skin. Mend the shot that stands out most, make both pictures again, score again.

Colours tell the truth in adverts: do not make a carpet, paint, food or skin cream look better or different in colour than the real thing. Do not lighten or darken a real person's skin as a "look".
People on film have said yes to it. No sexual pictures, no children in anything unfit. Don't give a new film the look of an old one to pass it off as a real record; say it was made by AI where the law or the place asks for it.

## Works well with
`edit-phone-footage` before this, `video-shot-prompts` and `one-look-for-a-whole-project` for the look line, `picture-looks` for stills, `music-video-and-beat-cuts`, `ads-and-product-videos`.

Tried: script and all ffmpeg lines here with Python 3.13, numpy 2.5, Pillow 13, ffmpeg 6.1, on a scene made by code with four skin tones: skin differed by 71 of 255 between three wrongly lit shots and by 14 after mending (what is left is one burnt cheek). ffmpeg and the script agree within 1 of 255. The first night look let the deepest face sink to 44 of 255; the check found it and it was mended.
Not tried: real camera footage, log or HDR film through these looks, the look lines on paid picture or video models, the slider table in any one app.
