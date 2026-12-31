# Proportions and clothes

## Rows and widths in pixels

Made by `python3 scripts/figure.py sizes`. Rows are counted from the crown, the ground is the row of the height. "Head" is crown to chin with hair. Widths are of the body; a coat adds 1 to 2 px on
each side. "Hand" is its width; it is as long as wide or 1 px longer.

| Height | Build | Head | Shoulder row | Waist row | Crotch row | Knee row | Ankle row | Shoulders wide | Waist wide | Thigh, shin | Hand |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 48 | woman | 13 | 15 | 22 | 28 | 37 | 45 | 8 | 5 | 4, 2 | 2 |
| 48 | man | 13 | 15 | 24 | 28 | 37 | 45 | 10 | 6 | 4, 3 | 2 |
| 48 | broad | 13 | 14 | 24 | 29 | 38 | 45 | 12 | 7 | 5, 3 | 2 |
| 48 | child | 17 | 19 | 28 | 33 | 40 | 45 | 6 | 5 | 3, 2 | 2 |
| 64 | woman | 13 | 16 | 27 | 34 | 48 | 60 | 12 | 7 | 5, 4 | 3 |
| 64 | man | 13 | 15 | 28 | 35 | 48 | 60 | 14 | 8 | 6, 4 | 3 |
| 64 | broad | 13 | 15 | 29 | 37 | 49 | 60 | 18 | 11 | 7, 5 | 4 |
| 64 | child | 17 | 19 | 34 | 41 | 51 | 59 | 10 | 7 | 5, 3 | 3 |
| 75 | woman | 17 | 20 | 33 | 41 | 56 | 70 | 14 | 8 | 6, 4 | 3 |
| 75 | man | 17 | 20 | 34 | 43 | 57 | 70 | 16 | 10 | 6, 4 | 4 |
| 75 | broad | 17 | 19 | 36 | 44 | 58 | 70 | 20 | 12 | 8, 5 | 4 |
| 75 | child | 17 | 20 | 38 | 47 | 59 | 69 | 12 | 8 | 6, 4 | 3 |
| 96 | woman | 17 | 21 | 38 | 50 | 71 | 90 | 19 | 12 | 8, 5 | 5 |
| 96 | man | 17 | 21 | 41 | 52 | 72 | 90 | 22 | 13 | 9, 6 | 5 |
| 96 | broad | 17 | 19 | 42 | 54 | 73 | 90 | 28 | 16 | 11, 7 | 6 |
| 96 | child | 17 | 21 | 45 | 58 | 75 | 88 | 16 | 12 | 8, 6 | 4 |

- **Neck:** 3 to 4 px wide and 3 rows long for woman and child, 4 to 5 px for the man, 7 px and only 2 rows for the broad fighter. A long neck is graceful, up to 4 rows.
- **Slim woman:** legs are more than half of what is below the chin. Waist high, at a quarter of the way from chin to ground.
- **Slim man:** shoulders 1.14 times as wide, waist lower and less narrow, legs the same width. Not more, else the look is gone.
- **Broad fighter:** shoulders 1.45 times, thighs 1.3 times, hands 1.2 times, but the same small head. The small head makes him big, not the muscles.
- **Child:** the big head on 46 to 56 px (2.7 to 3.3 heads high), short legs, narrow shoulders. The child in the table at 75 and 96 px is only an older child: draw it at 54 beside a woman of 75.
- **Hands and boots** a third larger than real ones. A hand under 3 px disappears, so give it a light cuff.
- **Standing:** the far foot 1 to 2 rows higher and a little to the front. One arm hangs clear of the body, the other does something. Both arms hanging = a paper doll.
- 96 px looks grown-up and cool because the head stays 17 rows. For a sweeter 96 a head of 21 rows is needed; it is not in this skill.

## Clothes: which big shape

| Clothes | Black shape | What shows inside | The light part near the face | Careful |
|---|---|---|---|---|
| Long open coat | bell: hem 2 times the shoulders, ends between knee and ankle | dark dress and dark lining, so that the opening is seen | wide collar, 5 to 6 rows high, wider than the shoulders | legs must come out below by 12 px or more, else she has no legs in a run |
| Robe | column, sleeves down to the hip that open like bells | dark lining in the sleeve, sash 5 rows high in the loud colour | bare neck in a V, or light cloth | the feet only just show. Leave air between sleeve and body |
| Cape | triangle hung on the shoulders, longer at the back | the figure in front of it in a cooler colour | ruff or hood | one side only, else a tent |
| Armour | two balls on the shoulders, narrow at the waist | dark cloth in every joint: shoulder, elbow, knee | scarf in the loud colour | plates have 1 fold line each. Rivets are mush |
| Hoodie | egg on two thin legs, widest at the hem | shorts darker than the top | the hood lies like a thick ring round the neck | bare legs need socks and thick shoes, else they are sticks |

## Black shape test

`black.png` of the demo, or `silhouette_sheet.py` of `character-design-for-games` for your own. At real size you must see: where the front is, whether it is coat, cape or armour, one hand,
both legs. If the arm is lost, turn the elbow out by 3 px. If the thing in the hand is lost, let it hang free of the body by 3 px.

## Colours

- 3 big areas: middle tone (coat), dark (dress, legs), light (collar). Skin and hair come on top. Then one loud small one: belt, sash, scarf.
- Ramp of 5: line at a fifth to a third of the brightness of the body tone, then two shadows, the body, one light. Example coat: `#17203a #1f4450 #2c6f66 #46a07c #8fd39a`: green goes to
  blue in the dark and to yellow in the light.
- Skin has 4 tones and turns to red: `#7c3b4c #b8665f #eaa586 #ffdcbf`. Dark skin the same way: `#54283a #8a4a44 #bc7650 #e4a470`. The blush stays redder than the skin.
- Lines are the darkest tone of their own material, never one black for all. On the side of the light the line is one tone softer.
- White cloth has violet shadows, metal has blue ones and the largest steps between tones.

## Your own outfit

Copy a block in [../scripts/outfits.json](../scripts/outfits.json). It is drawn for the slim woman of 75 px and stretched to every other build and height. x = 0 is the middle of the neck, y is the row
from the crown: shoulder 20, waist 33, crotch 41, knee 56, ankle 70, ground 75. Parts are painted in the order of the list, `"hair back"` and `"head"` are places in it.

| Word | Says |
|---|---|
| `m`, `p` | material of the palette, corner points |
| `base` | tone of the flat area, 3 if left out; 1 or 2 for inside and far things |
| `shade`, `light` | px of shadow on the left, 1 or 0 for light on the right |
| `folds` | list of [tone, width, points] |
| `edge` | tone of the line towards the light, 0 = no line at all |
| `line` | a stroke of this width instead of an area |
| `hand` | instead of a part: here the thing in the hand is painted, before the skin of the hand. `own` = what it holds if nobody asks, `flip` = mirrored |

**A thing for the hand:** copy a block in `"items"`. 0, 0 is the middle of the fist, x to the front, y down. Spear and staff stand on the ground: their y is the row from the crown, as for
clothes, and 75 is the ground. For another long thing add its name beside `"spear", "staff"` in `figure()`. A shaft is 3 px: line, body, line. Under 3 px it is only a black line.
**A thing for the head:** copy `[add right hat]` in [../scripts/heads.txt](../scripts/heads.txt), give it a new name and put that name in `ADD` and in the line `for a in ("beard", "hat")` of `figure.py`.
Brim or band must end above row 8, else the eyes are lost. A copy with `small` is needed below 70 px.
