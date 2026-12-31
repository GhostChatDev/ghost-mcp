---
name: robot-and-monster-voices
description: "Makes voices without an actor or a recording: robots, small creatures that babble the text of a speech bubble, old men, growls, roars, monsters that are hurt or die, ghosts, slimes. Made from numbers, free. Use for characters that speak without words, for monster sounds, or \"make it talk\", \"roar sound\", \"dialog beeps\"."
---
# Robot and monster voices

**Needs:** Node 20 or newer, nothing to install. Copy the script together with `lib/sound.mjs` and `lib/cli.mjs` of this repository and keep the folders as they are.

```bash
node skills/1-sound/robot-and-monster-voices/scripts/voices.mjs all voices/
```

## Do it

1. **Speech bubbles:** `babble(text, { pitch, pace, size, lively, shape, seed })` gives one syllable for each letter. The same text always sounds the same, a question goes up at the end. Give every character its own numbers and write them down:

| Character | pitch | pace | size | lively | shape |
|---|---|---|---|---|---|
| small and cheerful | 420 | 0.075 | 1.5 | 0.2 | square |
| old man | 115 | 0.095 | 0.95 | 0.12 | saw |
| cold machine | 180 | 0.07 | 1.1 | 0.02 | square |

   Show one letter every `pace` seconds and the picture and the voice stay together.
2. **Monsters:** `voice(seconds, pitch, vowels, r, { size, breath, shake })`. `size` is the throat: 0.7 is big, 0.5 huge. `vowels` is how the mouth opens: "oaao" opens and closes. Then `drive(..., 3 to 5)` makes it rough.
3. **A roar is two throats:** one normal and one an octave lower, each with its own shaking. One alone sounds like a cow.
4. Make three hurt sounds, one death and one "it saw you" for every foe. The last one matters most: it tells the player without a picture.

## Good to know

- These voices speak no words. For real words: an open speech model on your own computer (look at its licence and whether the voice's owner agreed), or a person.
- Never copy the voice of a real person.
