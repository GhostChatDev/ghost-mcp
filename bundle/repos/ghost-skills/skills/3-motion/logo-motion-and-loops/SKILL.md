---
name: logo-motion-and-loops
description: "Moves a logo in 2 to 4 seconds and makes loops, stickers and GIFs whose end runs into the start without a jump. Use when someone wants a logo intro, animated logo, a GIF, sticker, endless background, looping video or a smaller GIF, or says that their loop jumps or their file is too big. The scripts make them, shrink them under a size and prove the join."
---
# Logo motion and loops

You end with a logo film that stops on the plain logo, or a loop or sticker that can run all day, small enough to send, with a picture that proves the join.
No tools? Then the ideas and words to copy below are the work.

## Do it: a logo in 2 to 4 seconds

1. **Ask one question: what do the hands of this shop do?** The motion comes from there, not from sparks and swooshes. Ideas to start from:

| Who | What happens |
|---|---|
| Lamp mender | a hanging lamp swings over the dark name, each letter stays lit once the light has passed |
| Baker | the o rises like dough, tears open once on top, and the tear is the ear of wheat in the mark |
| Tailor | one thread runs through all letters, is pulled tight, and the word moves 3 percent closer together |
| Piano tuner | the letters stand slightly off the line, one note is struck, they tremble and settle exactly |
| Locksmith | letters sit at different heights like pins, a line slides in under them, all click to one height |
| Ferry | the ramp comes down, letters roll off by weight, and the water line stays as the underline |
| Bicycle shop | a wheel runs out slowly until its valve stands where the dot of the i belongs |

2. **Times**: 0 to 0.3 s almost nothing, 0.3 to 1.6 s one single event, 1.6 to 2.4 s it settles, then at least 1 s of the finished logo. For an app start screen: 1 s in all, or none.
3. **Do not touch the logo.** Its last picture is the owner's file: same shapes, colours and distances. Only use a logo whose owner said yes.
4. **Sound**: one sound that belongs to the event, on the same picture. No long whoosh.
5. `python3 scripts/logo_sting.py demo OUT` makes the lamp logo as GIF, MP4 and last picture. With another name: `make OUT "your name" "small line" Font.ttf`. For another trade, rewrite `lamp()` and `angle()` in it.

## Do it: a loop

1. **Think of a clock hand, called p.** It goes from 0 to 1 and at 1 stands where it was at 0. Everything depends only on p:
   - turns, waves, hops, blinks: a whole number of them in one loop;
   - things that travel: come in on one side as they leave on the other, or move by whole pattern lengths;
   - smoke, drops, sparks: each is born and gone inside the loop, all with different starts (`(p + i / count) % 1`).
2. **Do not save p = 1.** With 60 pictures p is 0/60 up to 59/60. The first picture saved twice makes a small stop that people feel.
3. **Length**: sticker 1 to 3 s, background 4 to 10 s. Give two or three things different whole numbers (1, 2, 3) and the loop seems longer.
4. **A video that does not loop**: lay its end over its start. For a clip of 6 s with 1 s of overlap (the result has 5 s):

```
ffmpeg -i clip.mp4 -filter_complex "[0]split[a][b];[a]trim=1:6,setpts=PTS-STARTPTS[x];[b]trim=0:1,setpts=PTS-STARTPTS[y];[x][y]xfade=transition=fade:duration=1:offset=4" -an loop.mp4
```
   Works for water, clouds, fire, crowds far away. With a face or a walking person you see double: there film a move that comes back by itself.
5. **Prove it**: `python3 scripts/perfect_loop.py join my.gif join.png` compares the step from last to first with its neighbours. It works for GIF, WebP and, with ffmpeg, video.
6. **Make it small**: `python3 scripts/perfect_loop.py fit big.gif small.gif 500` (KB). It takes away colours first, then size, then every second picture, and the join stays.

Starting sizes, check the app you send it to: sticker 512 x 512 see-through, up to 3 s, under 500 KB; GIF for a message 480 wide, under 2 MB. Flat colours are small. Soft light, grain and photos are big: send them as MP4 (the lamp logo has 1.8 MB as GIF and 0.13 MB as MP4).
Stickers: a white edge of 6 px, one feeling, readable at 100 px, 20 pictures a second are enough.

### Words to copy when a video model makes the loop

Give the same picture as first and last picture if the picked model can do it. Say what comes back.

- `Fixed camera, inside a night train. Rain runs back along the window. Every two seconds one yellow lamp passes from right to left, always at the same height. A cup of tea trembles on the sill. First and last picture: a lamp just leaving on the left.`
- `Fixed camera, a cat asleep on a warm radiator. Its side rises and sinks twice, one ear turns once and turns back. Snow falls evenly outside. The last picture is the first one again.`
- `Seen straight from above: a spoon goes round in a pot of plum jam, one full turn in four seconds, always the same speed. One bubble opens and closes at the edge. No hand in the picture. Starts and ends with the handle at twelve o'clock.`

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| The loop jumps | a wave with 1.3 turns, chance without a fixed start | whole numbers, `(p + i / count) % 1` |
| The loop hiccups | first picture saved twice | leave p = 1 out |
| "Seen it before" | sparks, spinning, glass letters | what do the hands of this shop do? |
| Logo gone before it is read | film ends with the motion | 1 s of rest, GIF that plays once |
| Light has rings in the GIF | too few colours for a soft shade | fine fixed grain as in the script, or MP4 |
| Dirty edge around a sticker | half see-through edge in a GIF | white edge under it, or WebP |
| File too big | long, large, everything moves | keep the background still |

## Look

Look at the sheet of pictures, at the join picture (red bar as low as its neighbours), and at the last logo picture next to the owner's file. Then let the loop run ten times and look away and back: if you find the join, it is not done.

Score: join or rest 3, idea belongs to this shop 3, weight 2, size and edges 2. A 10: people let it run one more time on purpose. Mend the lowest first, then look again.

## Works well with

`motion-basics`, `titles-and-text-motion`, `picture-to-video` (first and last picture), `sound-effects-and-mix`, `one-look-for-a-whole-project`, `thumbnails-posters-and-covers`, `motion-for-apps-and-sites`.

Always: brands only with the owner's right, no more than 3 flashes in one second, no stickers of real people without their yes, nothing sexual.

Tried here: Python 3.13, Pillow 13, numpy 2.5, ffmpeg 6.1. The scripts also make two broken loops on purpose, and both were caught. The boat, the kettle and the shop are invented.
Not tried: uploading to any message app, a real customer's logo, the words for video models.
