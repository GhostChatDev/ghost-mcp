---
name: talking-person-videos
description: "Make a video in which someone talks to the viewer: a filmed speaker, a made-up presenter or a drawn figure. Use when someone wants a talking head, an avatar, a presenter for an ad or a lesson, a picture or a cartoon that speaks, lip sync, the same clip in other languages, or says the mouth doesn't fit, the eyes stare, the hands look odd or the speaker seems like a doll."
---
# Talking person videos

At the end you have a clip of 10 to 60 seconds in which the mouth fits the words, the eyes live, and it is clear who (or
what) speaks. A drawn figure is made here by a script; for the others you get ready words and a list to check.

## Do it

1. **Choose who speaks.**

   | Who | Good for | Needs |
   |---|---|---|
   | A real person, filmed | trust, a shop, a thank you | 20 minutes and a window |
   | A real person, moved or dubbed by a machine | other languages, a slip of the tongue | that person's yes to these exact words |
   | A made-up presenter | lessons, news of a product, many versions | a picture of nobody who exists, said openly |
   | A drawn figure | rules, children, dull or hard subjects | the script below |

2. **A real person says yes first**, in writing, to the words and not to "a video". Copy:
   "May I make a clip in which your face and your voice say exactly this: '[words]'? It will be shown on [place] until [date], also in
   [languages]. Nothing else will be made with your face or voice, and if you say stop I take it down." New words or a new
   language: ask again and show the text in a language they read. No yes, no clip: also for a boss, a politician, a dead singer or an ex.
3. **Write for one breath.** 2.4 words a second. One clip: 5 to 10 s, 12 to 22 words, ends on a full stop. The first sentence names
   something the viewer has just seen or done: "Your bread is flat. The yeast is fine. It was cold." More: `voice-over-and-captions`.
4. **Voice first, picture second.** Make or record the sound, cut it, then let the mouth follow it. Never the other way round.
5. **Make the still of a made-up presenter** (Words to copy), then the movement from still and sound. Choose the face with the
   mouth just closed and the hands in sight; a still with a wide grin keeps grinning through bad news.
6. **Eyes.** Eye height of the camera = eyes of the speaker. Eyes at a third from the top, a hand's width of air above the head.
   They look at the lens, and away for 0.3 s where the speaker thinks, before a number or a name. A blink every 2 to 5 s, at the end of a thought.
7. **Hands and head.** One movement for one sentence. The hand is up 0.2 s BEFORE its word, holds, goes down after it. The head nods on the
   strong word, the brows lift with it. Hands rest in sight at the belly between two sentences. If hands turn out badly: a cup, a tool, or frame at the chest.
8. **Cut every 4 to 8 s.** Clip to clip a change that one sees: chest to face (at least a third bigger), or the thing talked about for 2 s
   while the voice goes on. Hide every seam between two made clips under such a thing. Never the same size twice in a row.
9. **Ground and light.** A place where this person would be, 2 m behind them, a little soft, no letters, nothing growing out of the head. Light on the
   face from the same side as in the room. Sound of that room under the voice, very low.
10. **Captions** at two thirds of the height, not over mouth or hands. Say it is made: "Presenter and voice made by AI" for the first 3 s or in the
    corner, and tick the box of the place. For a drawing one line is enough: "I'm a drawing, and my voice is made by a computer."
11. **Languages.** German, French or Spanish need about 15 to 30 % more time than English: shorten the text, don't speed up the voice. Say it anew, don't
    translate word by word; jokes and measures change. A native speaker hears it before it goes out. Mouth made anew for each language, on
    far shots leave it. Check the hands: a thumb up or a ring of two fingers is rude in some places. Right-to-left writing: captions on the right.

## A drawn figure by script

`python3 scripts/talking_figure.py make voice.wav out --words "What the voice says." --skin 8d5a3c --hair 1d1a22 --top 3f7f86 --wall d9a066 --short-hair`
The voice must be a plain WAV: `ffmpeg -i voice.mp3 -c:a pcm_s16le voice.wav`. It opens the mouth by the loudness and shapes it by the tones, shuts it in pauses, blinks at line ends, lifts brows and
hand on the strong words and sets captions word by word. Film upright, 720 wide; `--width 1080` for the last one.
`demo OUT` makes 9 seconds. Another face, hat or coat: `scripts/draw_figure.py` (`demo OUT` shows all mouths). Bring your own drawing:
keep the six mouths rest, m, ah, ee, oh, s, and swap them by the same track.

## Words to copy

**Still, repair shop:** "A woman of about sixty with a grey plait and reading glasses pushed up into her hair, in a dark blue work coat with one pen in the
pocket, behind the counter of a small radio repair shop. Chest and both hands in the picture, hands flat on the counter beside an opened radio. She looks
straight into the lens, mouth closed, as if you had just come in and she already knows what is broken. Window light from the left, shelves with
drawers 2 m behind her, soft. Real skin, no make-up. Upright 9:16, eyes at a third from the top. No letters."

**Still, allotment:** "A man of about thirty with a round face, short black beard and sunburnt nose, green rain jacket open over a striped jumper, sits on an upturned
bucket between rows of leeks. Holds a muddy carrot like a pencil. Flat morning light, mist behind, breath just visible. Looks into the
lens, mouth closed, about to say something he finds funny. Upright 9:16. No letters."

**Movement, calm:** "She talks to the lens, quietly, as to one customer. Small nods on the strong words. Her right hand lifts the back of the radio before
'inside', holds it, lays it down. She looks down at it once, then back. Blinks now and then. Shoulders breathe. Camera on a stand, it does not move.
Face, coat, plait and shelves stay as they are. She closes her mouth at the end and waits for one second."

**Movement, lively:** "He leans in on the first word, points at the lens with the carrot, laughs with the eyes before the mouth. One shrug. The mist moves slowly. Camera held by
hand, hardly any sway. Nothing new enters. Ends with closed mouth, brows up."

Always: nobody's face, voice or words without their yes; no made-up doctor, officer, reporter or "customer" who recommends something; no child
as a speaker for goods; nothing sexual; no clip that could pass for news of a real event.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| Mouth and sound don't fit | mouth later than the sound, or lips open at m, b, p | move the picture 1 or 2 frames earlier; make that clip anew; cut to the thing on that word |
| It stares | no blink, eyes fixed | ask for blinks and one look down; hide 1 s with a cut |
| It sways like seaweed | "lively" with nothing to do | one act with a named thing, "camera does not move" |
| Teeth swim, more than one row | face too close, too big a laugh | frame at the chest, smaller smile, say "teeth mostly hidden" |
| Face changes over the clip | too long in one piece | 5 to 8 s, start each from the same still |
| Voice like in a cupboard, picture outside | no sound of the place | room sound low under it all |
| A nice person says nothing | text written for a page | rewrite the first two sentences with a thing in them |

## Look

Drawn: open `sheet.png` (12 moments) and `track.png` (red mouth must lie under blue sound, a gap in both at each pause). Others: save
frames at three m, b or p, three open vowels and the last second (`find-and-mend-ai-faults` shows shots side by side).
Watch once without sound: is it alive, does nothing swim? Once with closed eyes: would you go on listening? Then ask: is it clear who speaks and that it is made?
Score out of 10: 3 mouth and sound, 3 eyes and hands, 2 words, 1 place and light, 1 honesty. A 10: people answer the speaker, not the technique. Weakest first.

## Works well with
`voice-over-and-captions`, `podcast-and-audio-stories`, `same-character-every-time`, `picture-to-video`, `find-and-mend-ai-faults`, `short-video-people-finish`, `sound-effects-and-mix`, `explainer-video-by-code`

Tried here: both scripts with Python 3.13, numpy 2.5, Pillow 13.0 and ffmpeg 6.1, once also without ffmpeg (then a GIF without sound), with ffmpeg's simple built-in voice in English.
Not tried: paid presenter, voice or dubbing services and the words to copy with them; recorded human voices; other languages in the figure.
