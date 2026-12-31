---
name: trailer-and-store-pictures
description: "Cuts a 20 second game trailer that shows play first, makes looping GIFs, and store pictures that read when tiny. Use when someone says make a trailer, teaser, promo video, gameplay GIF for social media, Steam capsule, header, store page art, app icon, screenshots, feature graphic, or nobody clicks on my game. Checks shot order, reading time and small sizes, and says which sizes to look up at the store."
---

# Trailer and store pictures

At the end you have a film of about 20 seconds, a GIF of the best moment, and all store pictures made from one key picture, each tested in the size in which people meet it.
`steam-publish` and `itch-publish` do the upload. This skill makes what is uploaded.

![The same picture before and after, large, small and at arm's length](example.png)

## Do it: the trailer

1. **Say it in one line first:** "You do *this*, in *that place*, and only here you can *that*." The "only here" is the special shot. No line, no trailer.
2. **Record the real game**, 60 frames a second, no debug words, no mouse. In Godot: `mkdir -p take && xvfb-run -a godot --path . --write-movie take/frame.png --fixed-fps 60 --quit-after 600` writes numbered pictures and the sound (Godot does not create the folder). Take each shot three times and keep the best. The hero is at least a third of the picture high: move the camera nearer for the trailer.
3. **Order**, 20 seconds in all:

   | Time | Shot | Words |
   |---|---|---|
   | 0.0 to 2.2 | the best blow of the game; the first hit lands before 0.7 s | none |
   | 2.2 to 4.2 | the main thing you do, again, in another way | none |
   | 4.2 to 7.4 | **the special thing**, one calm, longer shot | "Your lamp is the only day" |
   | 7.4 to 12.4 | two more places, each with its own colour | 3 to 5 words |
   | 12.4 to 15.2 | the largest foe, quiet before it | 3 to 5 words |
   | 15.2 to 16.8 | the quickest cuts | none |
   | 16.8 to 19.8 | name, large, and when or where | name + one short line |

   No logo at the front, no black, no slow fade. The name comes at the end, when they want to know it.
4. **Words:** at most 34 letters, on screen 0.6 s plus 0.35 s for each word, letters about a twelfth of the picture high. The film must be understood without sound: most people see it muted first. No other game's name, no "best ever".
5. **Sound:** music with a clear beat, cuts on the beat (120 beats a minute: every 0.5 s). Hits from the game louder than the music. One moment of quiet before the big foe. Your own music, or a licence that allows adverts.
6. **Cut it:** write `shots.json` (see the top of the script; `"fps"` must be the rate you recorded at, 60 here: the script plays every picture once), then
   `python3 scripts/trailer.py cut shots.json out --sound music.wav`
   It checks the order, writes `sheet.png` (a picture for every half second) and, if ffmpeg is there, `trailer.mp4`.
7. **More cuts** from the same takes: upright (9:16) for phones with the hero in the middle, and one of 6 seconds.

## Do it: GIF

`python3 scripts/trailer.py gif take best.gif --from 40 --to 120 --fps 60 --wide 480 --kb 3000`
One moment, 1.5 to 3 seconds, wind-up, blow, result. Ends where it began, or on a hold. 10 to 20 pictures a second. The script keeps places for small strong colours: a normal colour list turned our orange scarf grey.

## Do it: store pictures

1. **One key picture**, about 3,840 wide, no words: the hero doing the main thing, large, dark against light or light against dark, one strong colour, quiet space for the name. Not a collage.
2. `python3 scripts/store_pictures.py make key.png out --name "Your Game" --focus 0.42,0.5` cuts all sizes and puts the name on. Better: your drawn logo as a clear PNG with `--logo logo.png`.
3. **Read `small_test.png`.** At 120 pixels wide the letters must be 9 pixels high and clearly lighter (4.5 times) than what is behind them.
4. **Sizes change. Open each store's own page on the day** and mend `SIZES` in the script. As found in December 2026:

   | Picture | Size | Name on it |
   |---|---|---|
   | Steam header, small, main, vertical capsule | 920 x 430, 462 x 174, 1232 x 706, 748 x 896 | yes, and nothing else |
   | Steam library, library hero | 600 x 900, 3840 x 1240 | yes, no |
   | Steam screenshots | 1920 x 1080 or larger, 16:9 | real play only |
   | Google Play icon, feature graphic | 512 x 512, 1024 x 500 | no, yes |
   | App Store icon, screenshots | 1024 x 1024; largest iPhone 1320 x 2868 (or lying) | no |

5. **Screenshots:** five to eight, each says something new: the blow, the special thing, two places, the big foe, a choice or map. With the HUD on, no menus, the best one first.
6. **Icon:** one shape, near, no words. Look at it at 48 pixels beside ten others.
7. The person uploads, or says yes to it. Nothing is published by itself.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| They leave after 2 seconds | logo, black, walking | start on the blow |
| "Nice, but what do you do?" | places without play | hands on the enemy in the first two shots |
| "Looks like all the others" | the special thing is missing or late | before 8 seconds, longest shot |
| Words gone before they are read | too many, too short | 5 words, 2.4 seconds |
| The name is a grey line in the list | thin, long, on a busy picture | two lines, thick, dark rim, quiet behind it |
| Tiny hero | normal game camera | nearer, a third of the height |
| The GIF flickers or lost its colours | each picture has its own colours | one colour list for all, with room for strong ones |
| Players feel cheated | the film is prettier than the game | record the game, nothing else |

## Look

- `sheet.png`: cover the words. Can someone who does not know the game say what you do and what is special?
- First picture alone: is it the one you would click on? Is it bright enough?
- Watch the film once muted, once with eyes shut.
- `small_test.png` on a phone at arm's length: name read, hero seen, in one second?
- Ask one person who has not seen the game. Watch where they look away.

Out of 10: 4 is a logo and walking. 7 passes the check and shows the special thing. 9: a stranger tells you the game in one sentence. 10: they ask when it comes out. Mend the first 3 seconds first, always.

## Works well with

`attack-animation` and `film-look-improve` (a better blow makes a better trailer), `steam-publish`, `itch-publish`, `roblox-thumbnails` (Roblox only), `game-sound-by-code`, `one-look-style-guide`, `real-places-with-supersplat` (a slow flight), `game-ideas` (the one line), `phone-game-fit`.

Tried here, December 2026: all three scripts with ffmpeg 6.1 and Pillow 13; `scripts/test_game.py` paints a stand-in game, so the demo needs nothing else. The film was checked picture by picture and for its length; the Steam and iPhone sizes come from a web search, the Google Play ones from our own notes.
Not tried: an upload to any store, and nobody has listened to the demo's stand-in beat.
