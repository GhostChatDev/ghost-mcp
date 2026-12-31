---
name: pictures-from-code
description: "Draws pictures from numbers alone as SVG files: app icons, landscape backdrops, seamless patterns and title cards. No image model, no stock files, free. Use when an app, game or video needs a simple icon, background, wallpaper or title picture, or when someone says \"draw an icon with code\", \"make a background\"."
---
# Pictures from code

**Needs:** Node 20 or newer, nothing to install. Copy the script with `lib/sound.mjs` (its random numbers) and keep the folders.

```bash
node skills/3-pictures/pictures-from-code/scripts/pictures.mjs make icon icon.svg 4
node skills/3-pictures/pictures-from-code/scripts/pictures.mjs make title-card title.svg 2 "Cave Run"
node skills/3-pictures/pictures-from-code/scripts/pictures.mjs check
```

SVG stays sharp at any size and a browser shows it as it is. For a PNG, open it in a browser and save a screenshot, or use any SVG converter.

## Do it

1. Try ten seeds and keep two. A seed is free.
2. Look at it small (an icon at 48 px) and large. What cannot be read small has too much in it.
3. To make a new one, add a function to `PICTURES`: background first, two or three big shapes, one accent colour.

**Not proven:** these are simple flat pictures. For painted characters and places in games use the game skills; for photos use a picture model.
