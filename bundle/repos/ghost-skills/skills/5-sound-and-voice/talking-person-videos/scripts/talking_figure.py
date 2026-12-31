#!/usr/bin/env python3
"""A drawn person who says your words: mouth from the sound, eyes, brows, nods, a hand, captions.

  python3 talking_figure.py demo OUT                         9 seconds with a computer voice, checks itself
  python3 talking_figure.py make VOICE.wav OUT --words "The words that are said, with full stops." \
      [--skin e8b08c --hair 3a2430 --top d9952b --wall 2f5d62 --short-hair --width 1080]

VOICE.wav: 16 bit, any speed (other files: ffmpeg -i voice.mp3 voice.wav). OUT gets talk.mp4 (talk.gif without ffmpeg),
sheet.png (12 frames), track.png (sound above, mouth below) and captions.srt. The drawing is 9:16.
The word times are worked out from the sound and are right to about a quarter of a second.
Needs Python 3.10, numpy, Pillow.
"""
import argparse, math, os, re, shutil, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True          # nothing is written beside the script
from draw_figure import LOOK, person, room

FPS = 24
WORDS = "Hello, I am Nila. I am a drawing, and my voice is made by a computer. Today: why bread rises. Yeast eats sugar, and breathes out tiny bubbles!"
SMALL = set("a an the to of in on at by for from with and or but if as is are was my your his her its our their this that not no very".split())      # never the last word of a caption
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))


def load(path):
    try: w = wave.open(path)
    except (wave.Error, EOFError): sys.exit(path + " is no plain wav: ffmpeg -i in.mp3 -c:a pcm_s16le voice.wav")
    with w:
        if w.getsampwidth() != 2: sys.exit("the voice must be 16 bit WAV: ffmpeg -i in.mp3 -c:a pcm_s16le voice.wav")
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).mean(1) / 32768
        if not len(a) or np.abs(a).max() < .005: sys.exit("no sound in " + path)
        return a, w.getframerate()


def listen(a, sr):
    """Per film frame: how open, how wide, how much hiss (s, f), and whether someone speaks."""
    n = int(len(a) / sr * FPS) + 1
    win = int(sr * .04)
    a = np.pad(a, (win, win * 2))
    rows = []
    for i in range(n):
        s = int(i / FPS * sr) + win // 2
        p = np.abs(np.fft.rfft(a[s:s + win] * np.hanning(win))) ** 2
        f = np.fft.rfftfreq(win, 1 / sr)
        band = lambda lo, hi: p[(f >= lo) & (f < hi)].sum() + 1e-12
        rows.append((10 * math.log10(band(90, 7000)), band(550, 1100) / band(200, 550), band(1700, 3000) / band(550, 1500), band(3500, 8000) / band(90, 3500)))
    db, low, front, hiss = np.array(rows).T
    top = np.percentile(db, 92)
    loud = np.clip((db - top + 30) / 30, 0, 1)
    talk = loud > .28
    hiss = np.clip((hiss - .8) / 2, 0, 1)
    opened = np.where(talk, np.clip(loud ** 1.6 * (.45 + .5 * np.clip(low, 0, 1.2)), 0, 1) * (1 - .7 * hiss), 0)
    wide = np.clip(.8 + .5 * np.clip(np.log10(front + .05) + .55, -.7, .7), .5, 1.15)
    soft = lambda v: np.convolve(np.pad(v, 1, mode="edge"), (.2, .6, .2), "valid")
    opened, wide = soft(opened), soft(soft(wide))
    lead = lambda v: np.r_[v[1:], v[-1]]                            # the mouth goes one frame ahead of the sound, never after it
    return lead(opened), lead(wide), lead(hiss * talk), talk, loud


def word_times(words, talk):
    """Spread the words over the frames in which someone speaks, by their length."""
    ws = words.split()
    size = np.cumsum([0] + [len(w) + 1.5 for w in ws]) / sum(len(w) + 1.5 for w in ws)
    run = np.cumsum(talk) / max(1, talk.sum())
    at = [int(np.searchsorted(run, s + 1e-6)) for s in size[:-1]] + [int(np.flatnonzero(talk)[-1]) + 1 if talk.any() else len(talk)]
    lines, row = [], []
    for w, s, e in zip(ws, at, at[1:]):
        row.append((w, s, e))
        if w[-1] in ".!?": lines += halve(row); row = []
    return lines + (halve(row) if row else [])


def halve(row, most=28):
    """A long sentence becomes captions of about one length, cut at a comma or where one breathes; no word stands alone."""
    text = lambda r: " ".join(x[0] for x in r)
    if len(text(row)) <= most or len(row) < 2: return [row]
    cost = lambda i: abs(2 * len(text(row[:i])) - len(text(row))) - 16 * (row[i - 1][0][-1] in ",;:") + 14 * (row[i - 1][0].lower() in SMALL)
    i = min(range(1, len(row)), key=cost)
    return halve(row[:i], most) + halve(row[i:], most)


def acting(n, talk, loud, lines):
    """When to blink, look away, lift the brows, nod and lift the hand. All of it hangs on the words."""
    rng = np.random.default_rng(7)
    eye, brow, nod, hand, look = np.ones(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    ends, t = [r[-1][2] for r in lines], int(FPS * 1.2)
    while t < n - 4:                                                # a blink each 2 to 5 seconds, at the end of a line if one is near
        t = min(ends, key=lambda e: abs(e - t)) if ends and min(abs(e - t) for e in ends) < 14 else t
        for k, v in enumerate((.35, 0, 0, .5)):
            if 0 <= t + k < n: eye[t + k] = v
        t += int(FPS * rng.uniform(1.8, 3.6))
    for i, row in enumerate(lines):
        s, e = row[0][1], max(row[-1][2], row[0][1] + 1)
        top = s + int(np.argmax(loud[s:e]))                         # the strongest moment of the line
        for f in range(n):
            brow[f] += ease(1 - abs(f - top + 1) / 9)
            nod[f] += math.exp(-((f - top) / 3.2) ** 2) - .45 * math.exp(-((f - top + 7) / 4) ** 2)
            if i % 2 == 1: hand[f] = max(hand[f], ease((f - s + 7) / 8) * ease((e + 8 - f) / 11))
            if i % 3 == 2: look[f] += ease(1 - abs(f - s + 4) / 7)
    return eye, np.clip(brow, 0, 1), nod, hand, look


def caption(d, K, lines, f, ft):
    now = [r for r in lines if r[0][1] - 2 <= f <= r[-1][2] + 5]
    if not now: return
    row = now[-1]; x = 270 * K - d.textlength(" ".join(w for w, _, _ in row), font=ft) / 2
    for w, s, e in row:
        d.text((x, 694 * K), w, font=ft, fill=(255, 208, 74) if s <= f < e else (255, 255, 255), stroke_width=int(4.5 * K), stroke_fill=(26, 22, 34))
        x += d.textlength(w + " ", font=ft)


def make(voice, out, words, look, short=False, width=540):
    if not words.split(): sys.exit("--words is empty: give the words that are said")
    if not 240 <= width <= 2160: sys.exit("--width must be between 240 and 2160")
    for k, v in look.items():
        if not re.fullmatch(r"#?[0-9a-fA-F]{6}", v): sys.exit(f"--{k} must look like 8d5a3c, not {v}")
    look = {k: v.lstrip("#") for k, v in look.items()}
    os.makedirs(out, exist_ok=True)
    a, sr = load(voice)
    o, wd, hiss, talk, loud = listen(a, sr)
    n, lines = len(o), word_times(words, talk)
    eye, brow, nod, hand, gaze = acting(n, talk, loud, lines)
    c = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in {**LOOK, **look}.items()}
    W = width // 2 * 2; H = W * 16 // 9 // 2 * 2; K = W * 2 / 540
    back = room(W * 2, H * 2, c["wall"])
    bold = next((p for p in ("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf") if os.path.exists(p)), None)
    font = lambda s: ImageFont.truetype(bold, int(s)) if bold else ImageFont.load_default(int(s))
    d = ImageDraw.Draw(back)
    size = min([38 * K] + [38 * K * 480 * K / max(1, d.textlength(" ".join(w for w, _, _ in r), font=font(38 * K))) for r in lines])
    ft, film = font(size), shutil.which("ffmpeg")
    if film:
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", os.path.join(out, "talk.mp4")], stdin=subprocess.PIPE)
    keep, pick, gif = [], set(np.linspace(6, n - 4, 12).astype(int)), []
    for f in range(n):
        im = back.copy(); d = ImageDraw.Draw(im)
        person(d, K, c, f / FPS, o[f], wd[f], hiss[f], eye[f], brow[f], nod[f], hand[f], gaze[f], short)
        caption(d, K, lines, f, ft)
        im = im.reduce(2)
        if f in pick: keep.append((f, im.resize((270, 480))))
        if film: p.stdin.write(im.tobytes())
        elif f % 2 == 0: gif.append(im.resize((270, 480)))
    if film: p.stdin.close(); p.wait()
    else: gif[0].save(os.path.join(out, "talk.gif"), save_all=True, append_images=gif[1:], duration=int(2000 / FPS), loop=0)
    sheet = Image.new("RGB", (6 * 280 + 10, 2 * 510 + 10), (240, 238, 234)); d = ImageDraw.Draw(sheet)
    for i, (f, im) in enumerate(keep):
        sheet.paste(im, (10 + i % 6 * 280, 28 + i // 6 * 510)); d.text((12 + i % 6 * 280, 8 + i // 6 * 510), f"{f / FPS:.2f} s", font=ImageFont.load_default(16), fill=(50, 46, 56))
    sheet.save(os.path.join(out, "sheet.png"))
    track = Image.new("RGB", (1400, 330), (250, 248, 244)); d = ImageDraw.Draw(track); x = lambda f: 20 + f / n * 1360
    for f in range(n):
        d.rectangle([x(f), 130 - loud[f] * 100, x(f + 1) - 1, 130], fill=(70, 120, 140)); d.rectangle([x(f), 170, x(f + 1) - 1, 170 + o[f] * 100], fill=(190, 76, 76))
        if eye[f] == 0: d.rectangle([x(f), 144, x(f + 1), 156], fill=(30, 28, 36))
    d.text((20, 8), "blue: how loud   black: eyes shut   red: how open the mouth   below: words", font=ImageFont.load_default(16), fill=(50, 46, 56))
    for i, (w, s, e) in enumerate(q for r in lines for q in r): d.text((x(s), 280 + i % 2 * 22), w, font=ImageFont.load_default(14), fill=(50, 46, 56))
    track.save(os.path.join(out, "track.png"))
    stamp = lambda f: f"{int(f / FPS // 3600):02d}:{int(f / FPS // 60 % 60):02d}:{f / FPS % 60:06.3f}".replace(".", ",")
    with open(os.path.join(out, "captions.srt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(f"{i}\n{stamp(r[0][1])} --> {stamp(max(r[-1][2], r[0][1] + 6))}\n{' '.join(w for w, _, _ in r)}\n" for i, r in enumerate(lines, 1)))
    real = np.r_[0, o[:-1]]                                         # without the lead of one frame
    match = float(np.corrcoef(real, loud * talk)[0, 1])
    quiet = np.convolve(~talk, np.ones(5), "same") == 5             # real pauses
    shut = float((real[quiet] < .1).mean()) if quiet.any() else 1.0
    blinks = int(((eye == 0) & (np.r_[1, eye[:-1]] > 0)).sum())
    print(f"{n / FPS:.1f} s, mouth follows sound {match:.2f} (good above 0.7), shut in pauses {shut:.0%}, blinks {blinks}, caption size {size / 2:.0f} px of {W}")
    ok = match > .7 and shut > .9 and blinks >= n / FPS / 6 and size > 22 * K
    if film:
        q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", os.path.join(out, "talk.mp4")], capture_output=True, text=True).stdout.split()
        times = [float(r.split(",")[1]) for r in q]; ok &= len(times) == 2 and abs(times[0] - times[1]) < .15
    return ok


def demo_voice(path):
    """The free voice inside many ffmpeg builds; else a mumbling voice made of a few tones, good enough to test with."""
    if shutil.which("ffmpeg"):
        text = WORDS.replace(",", "\\,").replace(":", " .").replace("'", "")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"flite=text='{text}':voice=slt", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", path], capture_output=True)
        if r.returncode == 0 and os.path.getsize(path) > 50000: return
    sr, rng, bits = 24000, np.random.default_rng(2), []
    for w in WORDS.split():
        for _ in range(max(1, len(w) // 3)):
            t = np.arange(int(sr * rng.uniform(.13, .2))) / sr; f1, f2 = rng.uniform(300, 850), rng.uniform(900, 2300)
            s = sum(np.sin(math.tau * 190 * h * t) * (math.exp(-((190 * h - f1) / 160) ** 2) + .5 * math.exp(-((190 * h - f2) / 220) ** 2)) for h in range(1, 18))
            bits.append(s * np.sin(np.pi * np.arange(len(t)) / len(t)) ** .6)
        bits.append(np.zeros(int(sr * (.4 if w[-1] in ".:!,?" else .03))))
    a = np.concatenate(bits); a = (a / np.abs(a).max() * 20000).astype(np.int16)
    with wave.open(path, "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes(a.tobytes())


def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError, wave.Error)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "Error": f"no WAV file this script can read: {e}. Make one: ffmpeg -i in.mp3 -c:a pcm_s16le out.wav"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="job", required=True)
    sub.add_parser("demo").add_argument("out")
    m = sub.add_parser("make"); m.add_argument("voice"); m.add_argument("out"); m.add_argument("--words", required=True)
    for k in LOOK: m.add_argument("--" + k, default=LOOK[k])
    m.add_argument("--short-hair", action="store_true"); m.add_argument("--width", type=int, default=720)
    a = p.parse_args()
    if a.job == "demo":
        os.makedirs(a.out, exist_ok=True); v = os.path.join(a.out, "voice.wav"); demo_voice(v)
        sys.exit(0 if make(v, a.out, WORDS, {}) else 1)
    sys.exit(0 if make(a.voice, a.out, a.words, {k: getattr(a, k) for k in LOOK}, a.short_hair, a.width) else 1)
