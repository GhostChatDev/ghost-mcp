---
name: weather-and-places
description: "Makes background sounds of places as loops without a seam: rain, storm with thunder, wind, sea, fire, cave with drops, forest with birds, night with crickets, machine room. Made from numbers, free. Use when a level, scene or video feels empty, or for \"ambience\", \"rain sound\", \"background sound\"."
---
# Weather and places

**Needs:** Node 20 or newer, nothing to install. Copy the script together with `lib/sound.mjs` and `lib/cli.mjs` of this repository and keep the folders as they are.

```bash
node skills/1-sound/weather-and-places/scripts/places.mjs all places/      # nine loops of 12 seconds
node skills/1-sound/weather-and-places/scripts/places.mjs make cave cave.wav 5
```

## Do it

1. **A place is a bed and some guests.** The bed is soft noise that never stops (air, water, hum). The guests are small sounds at random moments (drops, birds, sparks). Beds alone are boring, guests alone sound broken.
2. **Pick the nearest place**, change the guests: how often (`often(r, 0.9, ...)` is about one a second), how high, how far left and right.
3. **Loop it.** What rings on after 12 seconds is added to the beginning, so nobody hears a seam. In Godot set `loop_mode` to Forward on import, on the web `source.loop = true`, never `<audio loop>`: many browsers leave a gap.
4. **Two loops of different length** (12 and 17 seconds, change `LEN`) laid over each other repeat only after 204 seconds.
5. **Change places slowly:** old one down and new one up over 1 to 2 seconds. Indoors: the outside loop through a low filter at 500 Hz, half as loud. That alone makes a house.

## What makes it good

- Air is never even. Every bed moves slowly (`slow()`), and only in whole turns, or the loop jumps.
- The left and the right side come from different noise. The same noise on both sides sits in the middle of the head.
- Softer than you think: about 10 LUFS under the sound effects, see `mixing-and-loudness`.
