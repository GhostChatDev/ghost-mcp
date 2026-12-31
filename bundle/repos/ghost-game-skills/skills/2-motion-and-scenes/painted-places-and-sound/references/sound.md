# Sound and music

Learned from a finished painted game. "Loud" means: y = x - .8 x (180 Hz low-pass of x), RMS of the strongest 50 ms of y.

## 1. One synth
Every effect and note is a list of voices added into float samples: wave (pulse, tri, saw, sine, noise, 32-step table),
length, start, volume, pitch f0 sliding to f1 as f1 + (f0 - f1) e^(-bend t), arpeggio, vibrato that fades in, attack,
decay, sustain, release, two one-pole low-passes, high-pass, tanh drive. Phase step at most .45 (noise 1.0); filter and
pitch updated every 32 samples; pulse and saw edges smoothed (polyBLEP). Noise: a 15-bit register clocked at f0, so low
clocks sound gritty. Struck things: resonators [ratio, loud, decay]. A bell: (.5,.45)(1,1)(1.002,.5)(1.19,.55)(1.5,.3)
(2,.85)(2.52,.28)(3.01,.3)(4.1,.2)(5.43,.12). Plucked string: a delay line filled with +.76 for the first 24 % and -.24
after, plus noise, then averaged with an all-pass for tuning. Finish: remove DC (25 Hz), optional tanh squash, fade in 1.5
ms and out 12 ms, gain to the target loudness, peak ceiling .95. Effects at 32,000 to 44,100 Hz.
Mended: the original also forced the peak up to at least .52, which can lift a quiet tail past its target. Here there is
only the ceiling. Weak: `make_blows.py` has plain saw and pulse edges, which alias a little.

## 2. A blow in four layers (weights 1 light, 2 mid, 3 heavy, 4 finisher)

| Part | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| crack: noise, high-pass / decay | 2600/150 | 1500/100 | 900/74 | 600/52 |
| crack: falling tone | sine 1900>620, 14 ms | tri 1300>330, 24 ms | pulse .3 900>170, 35 ms | pulse 760>110, 50 ms |
| crack length s, loud | .035, .09 | .05, .115 | .075, .15 | .11, .18 |
| body: sine, bend, decay | 520>210, 60, 38 | 330>104, 42, 19 | 250>68, 30, 11 | 240>49, 20, 6.5 |
| body length s, loud | .1, .11 | .21, .15 | .38, .22 | .7, .25 |
| tail: low-pass, high-pass, decay | 2600>900, 300, 32 | 2400>600, 200, 15 | 2100>350, 120, 7.5 | 1900>220, 70, 3.6 |
| tail length s, loud | .12, .035 | .28, .05 | .62, .075 | 1.3, .105 |

Extra: weight 3 a second crack at 13 ms (4: at 12 and 29), body tri 660>200, 420>130, 380>98 from weight 2, low noise
1100>260 and 900>170 and drive .8 and 1.0 on 3 and 4, a late tail burst at .115 s (4: also .23). Body starts 2 to 5 ms late.
Materials, from 1.5 ms (modes; ratios at Hz for weights 1-2 / 3-4; loud):
- stone [1,1.58,2.24,3.1,4.3] 1320/640, decay 62/42, noise, 4/12 grains; .125/.145
- wood [1,2.57,4.2] 640/330, decay 24/19, short noise (+7 splinters); .145/.16
- metal [1,1.007,1.53,2.76,2.78,5.4] 1480/690, decay 10/6.5, a click; .12/.14
- cloth noise low-passed 850>330 and sine 260>130 (heavy: 900>300, a faint swish), no ring; .12/.15
- glass [1,1.004,2.32,2.33,4.25] 2050/1180, 4/20 grains; .115/.14. magic: bell 1174.7/587.3, sweep, arpeggio; .115/.13
Variants: crack 3, body 2, tail 2, material 4; same loudness, pitch +-.9 semitone, decay x.9 to 1.12, never the last one.
Block: sine 150>82, wood modes 290 (decay 46), noise under 800.
The test: each weight >1.2 dB louder, >1.3 x more low energy, >1.25 x longer than the one below.
Mended: in the original every target's style said cloth, so ordinary blows never rang, and a blocked blow on cloth picked
the cloth sound. Here `sound_for()` asks the result first and the check proves materials differ.
Weak: `make_blows.py` makes weights 1 to 3 and four materials; "differ" is measured by zero crossings and length, not by
ear.

## 3. Events and the mixer
Data lines: `part -4 x0.9 @2 | part` = dB, pitch times, steps late, with blanks {ground} {material} {blade}. Look up from
specific to general, but result before material. Play: another variant than last time, pitch +-4.5 %, level +-.9 dB, pitch
/ sqrt(size) so giants are deeper. At once per event: hit 3, step 2, warn 2, swing 2, others 1 (sounds within 30 steps
compete); -6 dB after the same within 2 steps or a stronger one within 12; a stronger one cannot be evicted for 12 steps;
a hit turns swings down to -10 dB. 8 voices per player, hard limiter on the master. 2D pan .6, hearing distance the larger
of 1400 px and 1.25 window widths; map through the game's camera or the hero goes silent while running.
3D: `AudioStreamPlayer3D` at the source, warnings also audible from behind the camera. Not proven in a finished game.

## 4. Sound bound to the frame
The attacker says "wind" (with its startup steps), "swing", "hit". On "wind": touch = now + startup;
start = touch + late - 2 - peak_seconds x 60 / pitch; pitch x clamp((8 / startup)^.15, .85, 1.2). Each physics step play
what has ceil(start) <= now from offset (now - start)/60, so a late one keeps its peak; drop it if past the end. Delete it
if the attacker is hurt, dies or starts again. No startup given: remember the shortest seen wind-to-swing for that move.
Feet: add distance moved; a step each time int(walked / (stride/2)) changes, feet taking turns. Landing weight 1 to 4 for
falls of .4, 1, 2.5, 5 H. Skid when the stick is let go at .7 of top speed.
Mended: a wind-up shorter than the whoosh's climb cannot put the peak in time, so `fitting_whoosh()` picks a shorter one.
Weak: speaker latency is not measured; check on a phone. The 2 step lead is by feel.

## 5. Air, feet and small parts
Swings (air 1 to 4): noise whose low-pass opens 1500>11000, 1000>8500, 600>6000, 380>4200 (high-pass 1300, 750, 380, 190)
over .05, .075, .12, .2 s ending at the peak, then decays while closing 12650>2200, 9775>1500, 6900>900, 4830>500; 3 and 4
add a low rising saw. Length .13 to .42 s, loud .05 to .12.
Grounds: stone (modes 1150, 30 ms, sine 190>95, noise 34 ms later), wet (modes 1050, hiss over 2600, 3 drops), wood (235),
metal (820), earth (noise under 1500, thump, 5 crumbs), grass (5 brushes 2600 to 8500), sand (two presses), snow (22 tiny
cracks 480 to 1150 Hz in .17 s), water (slap, spray, 6 bubbles rising x1.8). Length .1 to .32 s, loud .042 to .055, 4 each.
Unknown word: stone and one warning. Soft ground replaces the landing thud by body and louder feet on heavy falls only.
Mended: in the original only stone was ever heard because nothing told the floor. Make each floor box carry its ground.

## 6. Duel sounds
Parry: click over 3500 Hz (12 ms), bite 1500 to 8000 (50 ms), thump 240>95, short modes [1,2.71,4.9] at half the ring
(decay 22), 1.5 s of modes at the ring [1,1.0035,1.503,2.137,2.142,2.94,3.86,5.05,6.4] (decay 5.2; near pairs shimmer),
faint air. Only the long ring grows (.95 to 1.14); level -2.6 dB rising .25 a step to -1.35; past six stays at six; the last
blow of a row, chain 3 or more, adds a thump, a 3321 Hz ring and 110>44; it uses 2217 Hz in a hall with decay 3.4.
Block -5 dB, warnings -5. Pitch jitter only 1 %. Play from the game's signals, never from the button.
Ladder as shipped: 1480, 1661, 1865, 1976, 2217, 2489 Hz. Weak: its notes said another scale than the files held, and two
notes rubbed against the fight tune. Mended: write the ladder as note names of your tune's scale (here D6 E6 G6 A6 C7 D7)
and let the check measure the ring in the file.
Warnings: thrust saw 98>196 opening 900>2600 with sine 65>98; sweep three pulses .17 s apart (110>82, soft noise, 330>247);
grab saws 73>55 and 311>233 with 11 Hz wobble of a semitone and sine 52>46. They differ in shape, not only pitch.
Mended: the check counts the beats (1, 3, 1), rise and sink, and that something is above 300 Hz for phone speakers.

## 7. Characters and abilities
Keep body, cloth and tail; swap only the top layer per character (a slash and cut for a blade, a frost click and glassy
modes for ice), and swap the style when the playable form changes. Abilities are scored in the animation's own step numbers
(freeze 5 steps, step n at (n + 5)/60 s), notes from D E G A C, 28 Hz high-pass, tanh(1.25 x), peak .89, no pitch jitter.
Events were reported within 7 ms of the picture (not re-measured).
Weak: hand-synced numbers drift when the animation changes: read the step numbers from the move's data.

## 8. Songs as text
Header: title, tempo, `voice name wave key=value`. Lines `pattern channel notes |`: two melody, bass, two organ, bell, drums.
Notes a to g, sharps and flats, lengths, dots, ties, octave marks, volume, @voice, rests, repeats, chords; `play I A B A B`.
Each bar line on a whole number of whole notes; a pattern's channels equally long. Voices: plucked string (decay 1.7,
bright .5), low string (1.3, .28, x1.5), flute (tri, attack .05, vibrato 5 Hz after .25 s), box, bells, fiddle (saw, lp
2900, only overtones under .94 of half the rate, so no false tones). Note length x.95 plus ring; start +-4 ms, loud .84 to
1.0, drums .8 to 1.0. 58 to 166 bpm: title 92, fight 142, bosses 84 to 166. Arrangement: accompaniment first, melody in A,
eighth arpeggios, root bass, organ offbeats, bells double the melody later.
Weak: an "echo" header and per-tune loudness in data were read by nobody. Read every setting or delete it.

## 9. Stereo, room, loops
Pans melody .08 and -.38, bass 0, organ .36 and -.2, bell .45, drums -.05; levels .34 .34 .40 .16 .22 .50. Room impulse .7 s,
hall 2.2 s, first echoes 11 ms left, 15 right; wet .26 music, .2 effects. For a loop write the dry file twice, add reverb
(ffmpeg afir), limit to .89 with the lookahead compensated, keep only the second pass. Test the seam: in 3 ms windows within
12 ms, loudness stays over 30 % of just before and no jump is larger than elsewhere.
Weak: three reverb methods side by side, and duel sounds balanced by peak and hand-set dB. Use one method and loudness.

## 10. Music that follows
Fight tune cuts in; after the last foe wait 2.5 s (drop the wish if a newer one comes); keep each tune's position and seek
back with a .6 s fade; old tune fades 1.2 s; music at -5 dB; boss pitch x1.10. Beat games read the audio clock: position +
time since last mix - output latency. State loops (day, night, lamp hum): one looping player, volume from an amount 0 to 1,
pause at .004. `Tunes` in `rules.gd` does the choosing and positions; you connect the players.

## 11. A band that grows (built, not used in a finished game, so unproven)
Layers as synced loops, volumes change on bar lines, decided 4 steps before. Heat: bass .30-.45, drums .45-.60, high .70-.85;
per hit weight .10 .14 .20 .30 over a floor .35; cools in 14 s. Each combo hit plays the next phrase note fitted to the
chord. 120 bpm = 30 steps a beat.

## 12 and 13. Spoken voices
A cast row per person: voice, pace, pitch, pitch width, throat size, roughness, room. A vocoder changes pitch and throat
apart, so one voice gives many ages. A speech recogniser listens back; under .8 words right, try again up to 11 times. Speak
a line only if its stored words still match the text. Narration -18 LUFS, peak under -1.5 dB. Moods (pace, pitch, width):
glad 1.03 1.07 1.18, sad .89 .93 .75, angry 1.06 1.03 1.25, shout 1.06 1.16 1.35.
One voice at a time by rank (shout < whisper < talk < narrator), cut fade .08 s, music -9 dB down in .35 s, up in .9 s,
mouth shut at -42 dB, open at -14 dB, 1.2 s breath after a shout. Shout chance and wait: grunt .12, 3 s; heavy .3, 4 s;
parry .35, 6 s; hurt .5, 2.5 s; low health 1.0, 25 s. Volume = (setting/10)^2.
Weak: needs outside tools and model files; the project alone cannot rebuild the voices.

## 14. Wordless mumbles
Per person: pitch 105 to 520 Hz, mouth size, breath. Per mood: two vowels, length .2 to .55 s, pitch at start, middle, end
(glad "oa" .9 1.5 1.25; worried "um" 1.2 1.0 .75). Buzz plus breath through three resonators (bandwidths 90, 140, 190;
gains 1, .7, .35), vowels morph from 15 to 75 %. Vowels Hz: a 800/1200/2500, e 480/1900/2500, i 300/2200/3000,
o 450/850/2500, u 320/700/2300, m 250/1000/2200. Play at -10 dB, pitch jitter 6 %.

## Still unproven
Nobody has listened to the files `make_blows.py` writes. In the original game the sounds were also checked by number and
rarely by ear. Listen on a phone speaker and on earbuds, then change one thing at a time.
Parts 8 to 14 are method only: no code here makes songs, bands or voices. For a tune and loops see `game-sound-by-code`.
