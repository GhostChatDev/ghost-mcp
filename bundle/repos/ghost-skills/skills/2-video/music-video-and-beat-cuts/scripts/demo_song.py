#!/usr/bin/env python3
"""A made-up song with a known beat, and a rough film from its cut list, to prove beat_cuts.py.

  python3 demo_song.py demo OUT      song.wav, cuts.csv, beat-map.png, film.mp4, sheet.png, then checks

Song "Lamp on the Hill": 108 beats a minute, first beat at 0.31 s, 16 bars. Needs numpy, Pillow, ffmpeg.
"""
import json, re, shutil, subprocess, sys
from math import sin, cos, pi
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import beat_cuts as bc

BPM, FIRST, SR = 108, .31, bc.SR
FORM = [("quiet", 2), ("verse", 4), ("chorus", 4), ("break", 2), ("chorus", 4)]
WORDS = [(2, 0, "I left a lamp"), (3, 0, "on the hill tonight"), (4, 0, "so the road"), (5, 0, "would know your name"),
         (6, 0, "Come home"), (7, 0, "by the small light"), (8, 0, "come home"), (9, 0, "by the slow light"), (10, 0, "(wind)"),
         (12, 0, "Come home"), (13, 0, "by the small light"), (14, 0, "come home"), (15, 0, "I am still up")]

def song():
    beat = 60 / BPM; bars = sum(n for _, n in FORM); x = np.zeros(int((FIRST + bars * 4 * beat + 1.2) * SR)); r = np.random.default_rng(1)
    def put(t, s):
        i = int((FIRST + t * beat) * SR); n = min(len(s), len(x) - i); x[i:i + n] += s[:n]
    T = lambda s: np.arange(int(s * SR)) / SR
    def tone(m, s, soft, over=(1, .4, .2, .1)):
        t = T(s); return sum(a * np.sin(2 * pi * 440 * 2 ** ((m - 69) / 12) * (k + 1) * t) for k, a in enumerate(over)) * np.minimum(t / soft, 1) * np.minimum((s - t) / .06, 1).clip(0) * np.exp(-t * .5)
    t = T(.28); kick = np.sin(2 * pi * (48 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t * 13); t = T(.2); snare = (r.normal(0, .6, len(t)) + .5 * np.sin(2 * pi * 190 * t)) * np.exp(-t * 24)
    t = T(.05); hat = np.diff(r.normal(0, .5, len(t) + 1)) * np.exp(-t * 90); chords = [(57, 60, 64), (53, 57, 60), (48, 55, 64), (55, 59, 62)]; bar = 0
    tune = [76, 74, 72, 74, 76, 79, 76, 72]
    for part, n in FORM:
        for k in range(n):
            c = chords[bar % 4]; b = bar * 4; pad = {"quiet": .05, "verse": .06, "chorus": .10, "break": .06}[part]
            for m in c: put(b, tone(m, 4 * beat, .08) * pad)
            if part != "quiet" and part != "break":
                loud = 1.0 if part == "chorus" else .5
                for q in range(4):
                    if q in (0, 2) or part == "chorus" and q == 1 and k % 2: put(b + q, kick * .75 * loud)
                    if q in (1, 3): put(b + q, snare * .32 * loud)
                    put(b + q, tone(c[0] - 24, beat * .8, .01, (1, .5, .2)) * .26 * loud)
                    for h in ((0, .5) if part == "verse" else (0, .25, .5, .75)): put(b + q + h, hat * .12 * loud)
            else: [put(b + q * 1.0, tone(c[int(q) % 3] + 12, beat, .005) * .06) for q in range(4)]
            if part == "chorus":
                for q in range(2): put(b + q * 2, tone(tune[(bar * 2 + q) % 8], beat * 1.8, .03) * .13)
            bar += 1
    x /= np.abs(x).max() / .9; starts = np.cumsum([0] + [n for _, n in FORM])[:-1] * 4 * beat + FIRST
    return x, FIRST + np.arange(bars * 4) * beat, starts

W, H = 640, 360
def base(top, low):
    y = np.linspace(0, 1, H)[:, None]; return Image.fromarray(np.repeat((np.array(top) * (1 - y) + np.array(low) * y)[:, None], W, 1).astype(np.uint8))
SKY = {"A": base((16, 22, 48), (70, 62, 96)), "B": base((26, 30, 40), (120, 82, 66)), "C": base((20, 40, 52), (36, 66, 76)), "D": base((214, 150, 92), (244, 204, 146)), "E": base((90, 116, 132), (206, 202, 186)), "F": base((60, 28, 18), (150, 74, 30))}

def shot(name, t, hit):
    """One rough picture. t: seconds since the cut, hit: 1 on the beat and falling to 0."""
    im = SKY[name].copy(); d = ImageDraw.Draw(im, "RGBA"); dark = (12, 14, 24)
    if name == "A":                                                   # the lamp on the hill, the one that comes back
        for i in range(40): d.point([((i * 97) % W, (i * 53) % 190)], fill=(230, 228, 210))
        d.ellipse([-120, 230 - t * 3, W + 200, 900], fill=(20, 26, 34)); x, y = 400, 205 - t * 3
        for r in (110, 74, 44, 22): d.ellipse([x - r * (1 + .25 * hit), y - r * (1 + .25 * hit), x + r * (1 + .25 * hit), y + r * (1 + .25 * hit)], fill=(255, 196, 96, 38))
        d.rectangle([x - 2, y + 6, x + 2, y + 44], fill=dark); d.polygon([(x - 11, y - 10), (x + 11, y - 10), (x + 8, y + 8), (x - 8, y + 8)], fill=(255, 226, 150)); d.polygon([(x - 14, y - 10), (x + 14, y - 10), (x, y - 21)], fill=dark)
    elif name == "B":                                                 # road seen from a car
        d.rectangle([0, 200, W, H], fill=(24, 24, 32)); d.polygon([(W * .5 - 6, 200), (W * .5 + 6, 200), (W * .92, H), (W * .08, H)], fill=(44, 44, 54))
        for i in range(7): z = ((i + t * 2.4) % 7) / 7; y = 200 + 160 * z ** 2.2; k = z ** 2.2; d.polygon([(320 - 9 * k, y), (320 + 9 * k, y), (320 + 12 * k, y + 34 * k), (320 - 12 * k, y + 34 * k)], fill=(240, 214, 150))
        for i in range(5): z = ((i + t * 1.4) % 5) / 5; k = z ** 2.4; [d.line([(320 + s * (14 + 380 * k), 200 + 60 * k), (320 + s * (14 + 380 * k), 200 - 170 * k)], fill=dark, width=max(1, int(9 * k))) for s in (-1, 1)]
    elif name == "C":                                                 # rain on glass
        for i in range(70): x, y = (i * 83 + 7) % W, (i * 47 + t * (60 + i % 5 * 50)) % (H + 30) - 15; d.line([(x, y - 10 - i % 9), (x, y)], fill=(190, 216, 220, 150), width=2); d.ellipse([x - 3, y - 2, x + 3, y + 5], fill=(214, 234, 236, 190))
        d.ellipse([410, 110, 530, 230], fill=(255, 196, 96, 60)); d.ellipse([440, 140, 500, 200], fill=(255, 214, 130, 120)); d.rectangle([0, 0, 22, H], fill=dark); d.rectangle([W * .32, 0, W * .32 + 14, H], fill=dark)
    elif name == "D":                                                 # walker against the evening
        d.rectangle([0, 268, W, H], fill=(66, 42, 40)); x, s = 150 + 62 * t, sin(t * 7.2); y = 268
        d.line([(x, y - 78), (x + 24 * s, y - 4)], fill=dark, width=12); d.line([(x, y - 78), (x - 24 * s, y - 4)], fill=dark, width=12); d.polygon([(x - 17, y - 140), (x + 15, y - 140), (x + 20, y - 66), (x - 22, y - 66)], fill=dark)
        d.ellipse([x - 13, y - 171, x + 15, y - 142], fill=dark); d.line([(x + 4, y - 132), (x + 30 - 8 * s, y - 88)], fill=dark, width=8); d.ellipse([490, 60, 560, 130], fill=(255, 236, 196))
    elif name == "E":                                                 # birds leave the wires on the beat
        for k in range(3): d.line([(0, 130 + 46 * k), (W / 2, 146 + 46 * k), (W, 126 + 46 * k)], fill=(40, 44, 52), width=2)
        for i in range(11):
            go = max(0, t - .12 * i); x, y = 60 + i * 52 + go * 60, 134 + 46 * (i % 3) - go * 120; f = 12 * sin(t * 16 + i) if go else 3
            d.line([(x - 13, y - f), (x, y), (x + 13, y - f)], fill=(26, 28, 34), width=4)
    else:                                                             # hand's breadth from the flame
        h = 118 + 26 * hit + 6 * sin(t * 11); x = 320 + 7 * sin(t * 3.1)
        for k, col in ((1.9, (255, 150, 50, 40)), (1.4, (255, 160, 60, 60)), (1, (255, 178, 74, 255)), (.58, (255, 232, 168, 255))): d.polygon([(320 + k * 52 * sin(a) * (1 - .0 * a), 262 - (h * k * .5) * (1 - cos(a))) if a < pi / 2 or a > 3 * pi / 2 else (x + k * 52 * sin(a) * (1 + cos(a)) ** .6, 262 - (h * k * .5) * (1 - cos(a)) * 1.15) for a in np.linspace(0, 2 * pi, 40)], fill=col)
        d.line([(320, 262), (320, 300)], fill=dark, width=5); d.rectangle([210, 296, 430, H], fill=(40, 22, 18))
    return im

def rough_film(r, song_file, out):
    """Every picture of the cut list, in its place, with the words of the song."""
    fps, beats = r["fps"], np.array(r["beats"]); beat = 60 / r["bpm"]; one = r["first_one"]; font = ImageFont.load_default(30)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", str(song_file), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    say = [(beats[one + 4 * b] + q * beat, w) for b, q, w in WORDS if one + 4 * b < len(beats)]
    for c in r["cuts"]:
        for f in range(c["frames"]):
            t = c["start"] + f / fps; since = t - beats[max(0, np.searchsorted(beats, t + .02) - 1)]; im = shot(c["picture"], f / fps, max(0, 1 - since / beat) ** 2); w = [(a, s) for a, s in say if a <= t < a + 3.6 * beat][-1:]
            if w and w[0][1][0] != "(":
                n = 1 + int((t - w[0][0]) / (beat / 2)); s = " ".join(w[0][1].split()[:n]); d = ImageDraw.Draw(im)
                d.text((34, H - 58), s, font=font, fill=(255, 246, 226), stroke_width=3, stroke_fill=(14, 12, 18))     # words come with the voice, two a beat
            p.stdin.write(im.tobytes())
    p.stdin.close(); return p.wait()

def demo(folder):
    out = Path(folder); out.mkdir(parents=True, exist_ok=True); bad = []
    def need(ok, s): print(("ok    " if ok else "WRONG ") + s); ok or bad.append(s)
    x, true, starts = song(); bc.write(out / "song.wav", x); r = bc.analyse(out / "song.wav", out); found = np.array(r["beats"])
    off = np.array([np.abs(found - t).min() for t in true]); need(abs(r["bpm"] - BPM) < .5, f"tempo {r['bpm']} (made with {BPM})"); need(off.max() < .035, f"every beat found, worst is {1000 * off.max():.0f} ms away")
    d = (r["first_bar_starts"] - FIRST) % (240 / BPM); need(min(d, 240 / BPM - d) < .05, "bars start on the right beat")
    miss = [min(abs(p["start"] - s) for p in r["parts"]) for s in starts[1:]]; need(max(miss) < .1 and len(r["parts"]) == len(FORM), f"all {len(FORM)} parts found, and no others")
    late = [c["start"] - found[np.abs(found - c["start"]).argmin()] for c in r["cuts"][1:] if c["on_beat"]]; need(max(late) < .012 and min(late) > -.045, f"cuts on the beat sit {-1000 * min(late):.0f} ms early to {1000 * max(late):.0f} ms late")
    need(sum(c["picture"] == "A" for c in r["cuts"]) >= 3 and any(not c["on_beat"] for c in r["cuts"]), "picture A comes back, and some cuts go against the beat")
    need(all(a["picture"] != b["picture"] for a, b in zip(r["cuts"], r["cuts"][1:])), "no picture follows itself"); bc.click(out / "song.wav", out / "cuts.json", out / "song-with-clicks.wav")
    if shutil.which("ffmpeg"):
        film = out / "film.mp4"; need(rough_film(r, out / "song.wav", film) == 0, "rough film made")
        log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(film), "-vf", "scale=160:-2,select='gt(scene,0.12)',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
        seen = np.array([float(v) for v in re.findall(r"pts_time:([\d.]+)", log)] or [-9]); need(all(np.abs(seen - c["start"]).min() < .5 / r["fps"] for c in r["cuts"][1:]), f"all {len(r['cuts']) - 1} cuts are really in the film, on the planned frame")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-vf", "select='" + "+".join(f"eq(n,{c['frame'] + c['frames'] // 2})" for c in r["cuts"]) + f"',scale=320:-2,tile=6x{-(-len(r['cuts']) // 6)}:padding=4", "-frames:v", "1", str(out / "sheet.png")], check=True)
    print("Look at:", out / "beat-map.png", "and", out / "sheet.png"); return 1 if bad else 0

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    sys.exit(demo(sys.argv[2]))
