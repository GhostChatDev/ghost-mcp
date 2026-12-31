---
name: patterns-wallpapers-and-stickers
description: "Patterns that repeat without a seam, wallpapers with room for icons, and sticker sets with a clean outline. Use when someone says seamless pattern, wrapping paper, fabric, phone or desktop wallpaper, background, sticker pack, emoji set, cut out, or transparent PNG. Scripts make and mend tiles, prove the seam, test a wallpaper in use and check sticker edges."
---

# Patterns, wallpapers and stickers

At the end you have a tile that really repeats, a wallpaper on which clock and icons can be read,
or a set of stickers, see-through around, that look clean on white, on dark and on a photo.

## Do it: a pattern

1. **Picture tools do not give a true repeat**, even when you ask. So take one of three ways:
   - **Things** (fruit, cats, tools): order each thing alone on a plain ground, cut it out, let the script throw them. Best result.
   - **Texture** (moss, sand, wool, small confetti): order one picture seen straight from above, then mend it.
   - **By code**: `garden`, `fans` or `party` as they are, or with your own colours in the script.
2. Words for **one thing**: `One [fig, cut in half, one seed falling out], flat gouache, seen straight from the front, whole and not touching the edge, on a flat plain ground in loud green #00C060, no shadow.` Order 3 to 6 things in the same look: one big and bold, one middle, one small filler such as a leaf.
3. Words for **a texture**: `[Heather in bloom] seen straight from above, fills the whole picture evenly, even light, no shadow to one side, no spot that stands out, nothing in the middle.`
4. Run it:
   ```
   python3 scripts/stickers.py cut fig.png fig-cut.png
   python3 scripts/pattern.py own "#16413c" tile.png 1024 3 fig-cut.png leaf-cut.png seed-cut.png
   python3 scripts/seam.py mend heather.png tile.png 0.2
   python3 scripts/seam.py check tile.png proof.png
   ```
   The new file's name always comes before your own pictures. The number after the size is the throw: try 1 to 8 and take the best one.
5. **Three sizes make it rich**: big things about a quarter of the tile, middle ones half of that, fillers a tenth. Turn them. 3 to 5 colours; ground much lighter or much darker than the things.
6. For print: tile at 300 dots per inch. A 15 cm tile is 1772 pixels. Mugs want small patterns, curtains big ones.

## Do it: a wallpaper

1. **Know where things lie.** Phone, 9:19.5, for example 1290 x 2796: clock at 8 to 20% from the top, icons from 28 to 82%. Computer, 16:9, for example 3840 x 2160: icons down the left (or right) side, bar at the bottom. Safest place for the subject: phone the lowest fifth, computer the right half or lower third.
2. **Quiet is the work.** One subject, one light, no small bright spots under the names.
3. Words to copy:
   - `Phone wallpaper, upright 9:19.5. The top four fifths are a calm evening sky from ink blue to dull rose, without clouds. At the very bottom low dunes, their lit sides orange, a small sun half behind the ridge. Little detail. No letters.`
   - `Phone wallpaper, upright 9:19.5. Looking straight up from the bottom of a well: black stone all around, a small round piece of starry sky in the lowest fifth, a frog's outline on the rim. The rest nearly black with a little texture.`
   - `Computer wallpaper, 16:9. A kitchen table at night seen from above, dark green cloth fills the left two thirds, plain. At the right edge a cup, crumbs and a half-finished jigsaw puzzle of the moon, lit by one lamp.`
   - `Computer wallpaper, 16:9. Snow field in flat blue shade, no tracks but one: a fox's, which starts at the lower right and leaves the picture at the top right. Fox not to be seen.`
4. Test in use: `python3 scripts/wallpaper.py phone picture.png preview.png cut.png`. It draws clock, icons and names on it and measures if they can be read.
5. A pattern as wallpaper: ground and things close in lightness (things 10 to 15% lighter), or the names get lost.

## Do it: stickers

1. **A set is one figure with 6 to 12 feelings or one theme with 6 to 12 things.** List what people really send: hello, yes, no, thank you, laughing, tired, love, "on my way", waiting, party. Each must work without words.
2. Words to copy, only the part in [ ] changes: `Sticker of [a red enamel mug with a sleepy face, yawning, steam in the shape of a Z]. Thick even dark outline #2B2233, flat colours, one light spot, big head, short arms, whole figure, nothing cut off, on a flat plain ground in loud green #00C060. No shadow, no white border, no letters.`
   Green figure? Take loud pink `#FF3FB4` as the ground.
3. Cut, outline, check, look:
   ```
   python3 scripts/stickers.py cut mug.png mug-cut.png
   python3 scripts/stickers.py outline mug-cut.png mug-sticker.png 12
   python3 scripts/stickers.py check mug-sticker.png pear-sticker.png
   python3 scripts/stickers.py sheet sheet.png mug-sticker.png pear-sticker.png
   ```
   12 pixels of white around, on 512 x 512. Under 8 it is lost on a phone, over 20 it looks like a cookie.
4. Many chat apps want 512 x 512 and small files (some 100 KB). Save as WebP when PNG is too big; the mug went from 70 KB to 19 KB. Look at what the app takes.
5. For cutting real stickers: outline 3 mm, corners round, no thin arms under 2 mm.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| A thin line every few centimetres | the tile does not repeat | `seam.py check`, then `mend` or `pattern.py own` |
| Half a flower at the seam | `mend` was used for big things | cut the things out and throw them |
| Stripes when you step back | one side of the picture darker, or a gap in a row | even light; another throw number |
| The same red spot again and again | one thing stands out | the loudest thing three times, or not at all |
| Names under the icons vanish | busy or half-light ground | darker, calmer, move the subject down |
| Pale rim around a sticker | cut from a white ground | order it on loud green or pink; never on white |
| A set by five hands | words changed from one to the next | same text, only the part in [ ] changes |
| Tiny in the chat, unreadable | thin lines, whole body, small face | face takes half of the sticker, fewer parts |

## Look
- Pattern: open `proof.png`. In the middle of the left picture the old edges cross: can you find them? On the right, 3 x 3 tiles: step back two metres. Which spot jumps at you nine times?
- Wallpaper: look at `preview.png` at phone size. Read every name.
- Stickers: `sheet.png` shows them on white, dark, busy and at 72 pixels. Can you name each feeling at 72?
Out of 10: 5 repeats, or is cut out. 8 is clean everywhere and one hand. 10 is: you would wrap a present in it, leave it on your phone for a month, or send the sticker today. Mend the weakest first, then look again.

## Limits
Invented figures only: no known characters, logos or teams without the owner's right. No sexual pictures. No sticker of a real person without that person's yes, never one that mocks a child. Say it was made by AI where the shop or the law asks for it.

## Works well with
`picture-looks` for the hand. `same-character-every-time` for the sticker hero. `picture-prompts`, `edit-a-photo`, `one-idea-many-sizes`. `logo-motion-and-loops` to make stickers move.

Tried here with Python 3.13, numpy 2.5, Pillow 13: the demo of all four scripts, looked at large and small; own drawn candles as stickers and as a pattern; a torn seam, a pale rim, a cut-off figure and a busy wallpaper were all found. Cutting was also tried on a JPEG.
Not tried: hair and fur (the cut is made for clear edges), glass, real printing, the words with a paid picture tool.
