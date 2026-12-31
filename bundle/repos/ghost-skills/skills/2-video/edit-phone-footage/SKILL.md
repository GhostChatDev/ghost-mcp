---
name: edit-phone-footage
description: "Turn clips from a phone into one good video: choose, cut, join, straighten, sound, captions, speed and size. Use when someone has several clips and wants one video, when a clip is sideways, crooked, too quiet, shaky, too long or the wrong shape for a phone screen, or when joined clips jump, stutter or lose their sound. Safe ffmpeg commands, a cut plan, and a script that joins different clips and checks the film."
---
# Edit phone footage

At the end there is one film that starts fast, plays on every phone and has even sound, and every original is still there, untouched.
With tools: the script joins, you decide. Without tools: hand over the cut plan of step 3 and the clicks for it.

## Do it
1. **Keep the originals.** Copy them to a folder `originals`, work beside it. Every command below uses `-n`: ffmpeg then never writes over a file. Never give the output the name of an input.
2. **Watch everything once and write a list**: file, from, to, what happens, good or not. Keep a part only if it shows something new, the thing is sharp and the light is on it. Expect to keep one tenth to one third.
3. **Write the cut plan before cutting.** Example, a potter called Bruna shows how a mug gets its handle, 24 s:

   | # | Clip | From-to | Why it is here | Sound |
   |---|---|---|---|---|
   | 1 | IMG_2 | 14.0-16.0 | finished handle takes a hard pull, it holds: the end first | clay creak, loud |
   | 2 | IMG_5 | 3.2-7.0 | she rolls and pulls the clay | her voice: "Wet hands, or it tears." |
   | 3 | IMG_5 | 21.0-24.5 | close: scratches on mug and handle | scratching |
   | 4 | IMG_7 | 2.0-8.0 | presses it on, turns the mug | voice: "Press until it stops moving." |
   | 5 | IMG_8 | 0.5-4.2 | thumb smooths the join, very close | wet sound |
   | 6 | IMG_9 | 5.0-10.0 | five mugs on the board, she picks one up | voice: "Tomorrow they go in the kiln." |

4. **Cut on movement**, not in the still before or after it: leave when the hand is halfway, arrive when it is halfway. Change the size of the picture by a lot (far to close), or you get a jump. Shot length 1.5 to 4 s; longer only if something goes on. Keep about 0.2 s of air before the first word and after the last.
5. **Choose the size by where it will be seen:** upright 1080x1920, square 1080x1080, wide 1920x1080. A wide clip in an upright film: `crop` when there is one thing to see (say where it is, `across` 0 left to 1 right), `blur` when both sides matter.
6. **Join** with the script. It handles sideways flags, 24, 25, 30 and 60 pictures a second, clips with no sound, HDR, crooked horizons and loudness:
   ```bash
   python3 scripts/join_clips.py demo out/               # three wrong clips become one good film
   python3 scripts/join_clips.py join plan.json film.mp4
   python3 scripts/join_clips.py sheet film.mp4 sheet.png
   ```
   ```json
   {"size": "1080x1920", "fps": 30, "fill": "blur", "loudness": -14, "clips": [
     {"file": "IMG_2.mov", "from": 14.0, "to": 16.0, "fill": "crop"},
     {"file": "IMG_5.mov", "from": 3.2, "to": 7.0, "fill": "crop", "across": 0.3, "tilt": -1.5},
     {"file": "IMG_7.mov", "from": 2.0, "to": 8.0, "speed": 1.5, "sound": 0.4}]}
   ```
7. **Colour, then words, then the final check.** Captions last, or you cut through them.

### Single jobs, safe to copy
```bash
# look at a file: size, turn flag, pictures a second, length
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate:stream_side_data=rotation:format=duration -of default=nw=1 in.mov
# cut exactly. (With "-c copy" it is quick but starts at the nearest key picture, often up to 2 s too early.)
ffmpeg -n -ss 1 -to 2.5 -i in.mp4 -c:v libx264 -crf 18 -c:a aac -b:a 192k cut.mp4
# wide to upright; 0.35 says how far to the right the window sits, 0 to 1
ffmpeg -n -i in.mp4 -vf "crop=ih*9/16:ih:(iw-ow)*0.35:0,scale=1080:1920:flags=lanczos,setsar=1" -c:v libx264 -crf 18 -c:a copy upright.mp4
# straighten a wide clip by 4 degrees to the right, enlarged so that no empty corners show
# (enlarge by about 1.03 for each degree in a wide or upright clip, 1.02 in a square one)
ffmpeg -n -i in.mp4 -vf "scale=iw*1.15:ih*1.15,rotate=4*PI/180:ow=iw/1.15:oh=ih/1.15" -c:v libx264 -crf 18 -c:a copy straight.mp4
# one and a half times as fast, voice keeps its pitch
ffmpeg -n -i in.mp4 -filter_complex "[0:v]setpts=PTS/1.5[v];[0:a]atempo=1.5[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -c:a aac fast.mp4
# cleaner, even sound; the picture is not touched
ffmpeg -n -i in.mp4 -af "highpass=f=90,afftdn=nr=10,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" -c:v copy -c:a aac -b:a 192k -shortest sound.mp4
# calm a shaky hand, two passes; costs about 5 % of the edge
ffmpeg -n -i in.mp4 -vf "vidstabdetect=result=shake.trf" -f null -
ffmpeg -n -i in.mp4 -vf "vidstabtransform=input=shake.trf:smoothing=15:zoom=3,unsharp=5:5:0.4" -c:v libx264 -crf 18 -c:a copy steady.mp4
# captions into the picture, clear of the buttons at the bottom of an upright screen
ffmpeg -n -i in.mp4 -vf "subtitles=words.srt:force_style='FontName=Inter,FontSize=15,Bold=1,Outline=2,MarginV=70'" -c:v libx264 -crf 18 -c:a copy words.mp4
# HDR phone film (looks grey or glaring elsewhere) to normal colours
ffmpeg -n -i in.mov -vf "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.7:desat=0:peak=10,zscale=t=bt709:m=bt709:r=tv,format=yuv420p" -c:v libx264 -crf 18 -c:a copy normal.mp4
```

## Good and bad
| People notice | Why | Mend it |
|---|---|---|
| "When does it start?" | greeting, walking up, camera shake at the front | first shot is the best moment; cut everything before the action |
| Jump, as if the film hiccups | two shots of nearly the same size after each other | put a close-up or the thing itself between them |
| Clicks or a hole in the sound at a cut | sound cut hard, or one clip has none | the script fades 0.02 s and gives silent clips a silent track; better: lay 1 s of room sound under all |
| Voice late after a few clips | clips with different speeds glued with `-c copy` | make them alike first; that is what the script does |
| Lying on its side | the turn flag was lost | read `rotation` with ffprobe; ffmpeg turns it by itself when it encodes again |
| Soft, muddy picture | small clip blown up more than 1.6 times | `blur` instead of `crop`, or show it shorter |
| Slow motion stutters | too few pictures: 30 a second slowed to half is only 15 new ones | slow down only 60 or 120 film |

## Look
Look at the sheet of 12 frames, then at the film once **without sound** and once **with eyes closed**. In the sheet: is the main thing visible in each frame, is the horizon level, is a head cut off? Without sound: do you know what is happening? Eyes closed: does the loudness stay even?
The script checks size, steady pictures, length, sound length, black holes, loudness (-14, within 1.5), peaks and that the originals are the same byte for byte.

Score: 10 = starts in the first second with something to see, no shot could be left out, no cut is noticed, every word is understood on a phone in the kitchen. 7 = clean but one shot too long. 4 = all clips in the order they were filmed. Mend the weakest shot, make the sheet again.

People in the clips must have said yes to being shown; blur strangers' faces, number plates and screens with private things. Music needs a right to use it. Children only with their parents' yes, nothing sexual. Don't cut words together so that somebody says what they did not say, and don't copy a voice. Say so when a part was made by AI, where the law or the place asks for it.

## Works well with
`film-look-and-colour` after the cut, `short-video-people-finish` for order and first second, `voice-over-and-captions`, `sound-effects-and-mix`, `music-video-and-beat-cuts` for cuts to a song, `titles-and-text-motion`.

Tried: script and every command above with ffmpeg 6.1 and Python 3.13 on clips made by code: upright with a turn flag, wide and 4 degrees crooked, square with no sound, an HDR one (HLG), names with spaces and quotes, half and double speed. The HDR command came within 4 of 255 of the normal film.
Not tried: clips from real phones, Dolby Vision, the steady command on film that really shakes, the noise filter on a real voice.
