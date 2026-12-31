#!/usr/bin/env python3
"""Three made-up phone clips of a small harbour, each wrong in its own way, to practise joining on.

  python3 demo_clips.py demo OUT

lighthouse.mov  upright 540x960, stored lying down with a turn flag, 30 pictures a second, loud
ferry.mp4       wide 960x540, 25 pictures a second, held 4 degrees crooked, very quiet
buoy.mp4        square 480x480, 24 pictures a second, no sound at all
Needs Python 3.10, numpy, Pillow, ffmpeg.
"""
import json, subprocess, sys, wave
from math import sin, cos, pi, radians
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

def ground(w, h, top, low, sea):
    """Sky that fades, and sea that gets darker towards us."""
    y = np.linspace(0, 1, h)[:, None]; s = np.clip(y / sea, 0, 1); d = np.clip((y - sea) / (1 - sea), 0, 1)
    sky = np.array(top) * (1 - s) + np.array(low) * s; wet = np.array((96, 142, 150)) * (1 - d) + np.array((18, 52, 74)) * d
    return Image.fromarray(np.repeat(np.where(y < sea, sky, wet)[:, None], w, 1).astype(np.uint8))

def waves(d, w, h, sea, t, unit):
    for i in range(9):
        y = sea * h + (h - sea * h) * (i / 9) ** 1.5 + 6; k = .5 + i / 6
        for x in range(int(-unit), w + int(unit), int(unit * k) + 4):
            q = x + (i * 53 + t * 26 * k) % (unit * k + 4); b = sin(q * .03 + t * 2.2 + i) * 3 * k
            d.line([(q, y + b), (q + unit * .28 * k, y + b)], fill=(150 - i * 8, 190 - i * 9, 194 - i * 8), width=max(1, int(1.6 * k)))

def lighthouse(t, w, h):
    im = ground(w, h, (64, 98, 140), (246, 196, 150), .66); d = ImageDraw.Draw(im, "RGBA")
    beam = sin(t * 2.4) * .5
    for wide in (.16, .10, .05): d.polygon([(w * .56, h * .255), (w * (.56 - 1.2 * cos(beam)), h * (.255 + beam * .5 - wide)), (w * (.56 - 1.2 * cos(beam)), h * (.255 + beam * .5 + wide))], fill=(255, 240, 190, 34))
    waves(d, w, h, .66, t, w * .12)
    d.polygon([(w * .2, h * .74), (w * .34, h * .655), (w * .8, h * .64), (w * 1.02, h * .72), (w * 1.02, h * .8), (w * .5, h * .79)], fill=(52, 50, 58))
    a, b = (w * .465, w * .655), (w * .5, w * .62)
    for i in range(6):
        y0, y1 = h * (.65 - .06 * i), h * (.65 - .06 * (i + 1)); m = lambda k, i=i: (a[k] + (b[k] - a[k]) * i / 6, a[k] + (b[k] - a[k]) * (i + 1) / 6)
        l, r = m(0), m(1); d.polygon([(l[0], y0), (r[0], y0), (r[1], y1), (l[1], y1)], fill=(196, 62, 48) if i % 2 else (240, 232, 218))
        d.polygon([(r[0] - (r[0] - l[0]) * .35, y0), (r[0], y0), (r[1], y1), (r[1] - (r[1] - l[1]) * .35, y1)], fill=(40, 30, 60, 60))
    d.rectangle([w * .475, h * .278, w * .645, h * .29], fill=(44, 42, 52)); d.rectangle([w * .515, h * .232, w * .605, h * .278], fill=(255, 232, 160))
    d.polygon([(w * .495, h * .234), (w * .625, h * .234), (w * .56, h * .198)], fill=(150, 44, 40))
    return im

def ferry(t, w, h):
    im = ground(w * 5 // 4, h * 5 // 4, (90, 140, 176), (222, 226, 214), .55); W, H = im.size; d = ImageDraw.Draw(im, "RGBA")
    d.polygon([(0, H * .55), (0, H * .47), (W * .2, H * .42), (W * .42, H * .5), (W * .7, H * .45), (W, H * .51), (W, H * .55)], fill=(98, 128, 132))
    waves(d, W, H, .55, t, W * .07); x, y, u = W * (.30 + .09 * t), H * .6 + 3 * sin(t * 2.6), W * .01
    d.polygon([(x - 15 * u, y - 4 * u), (x + 17 * u, y - 4 * u), (x + 13 * u, y + 2 * u), (x - 13 * u, y + 2 * u)], fill=(28, 58, 92)); d.rectangle([x - 13 * u, y - 8 * u, x + 11 * u, y - 4 * u], fill=(244, 240, 230))
    d.rectangle([x - 6 * u, y - 11 * u, x + 7 * u, y - 8 * u], fill=(244, 240, 230)); d.rectangle([x - 4 * u, y - 15 * u, x - u, y - 11 * u], fill=(222, 120, 40))
    for i in range(6): d.rectangle([x + (-11 + 3.6 * i) * u, y - 7 * u, x + (-9 + 3.6 * i) * u, y - 5.4 * u], fill=(74, 104, 124))
    for i in range(7): d.ellipse([x - (3 + 3.4 * i + 1.5 * (t % 1)) * u - i * u, y - (17 + 1.5 * i) * u, x - (1 + 3.4 * i) * u + i * u, y - (14.5 + 1.2 * i) * u], fill=(236, 236, 232, 130 - 17 * i))
    im = im.rotate(4, Image.BICUBIC); return im.crop(((W - w) // 2, (H - h) // 2, (W + w) // 2, (H + h) // 2))      # held crooked

def buoy(t, w, h):
    im = ground(w, h, (232, 168, 120), (250, 218, 170), .4); d = ImageDraw.Draw(im, "RGBA"); waves(d, w, h, .4, t, w * .16)
    a = radians(9 * sin(t * 2.5)); cx, cy = w * .5, h * (.70 + .02 * sin(t * 2.5 + 1))
    p = lambda x, y: (cx + (x * cos(a) - y * sin(a)) * w, cy + (x * sin(a) + y * cos(a)) * w)
    d.ellipse([cx - w * .27, cy + h * .02, cx + w * .27, cy + h * .13], fill=(12, 40, 58, 110))
    d.polygon([p(-.21, 0), p(.21, 0), p(.15, .09), p(-.15, .09)], fill=(214, 74, 40)); d.polygon([p(-.21, 0), p(.21, 0), p(.2, -.035), p(-.2, -.035)], fill=(246, 206, 92))
    for x in (-.13, .13): d.line([p(x, -.03), p(x * .3, -.40)], fill=(190, 60, 36), width=int(w * .022))
    d.line([p(-.09, -.18), p(.09, -.18)], fill=(190, 60, 36), width=int(w * .016)); q = p(0, -.42); r = w * (.045 + .012 * max(0, sin(t * 6)))
    d.ellipse([q[0] - 2.2 * r, q[1] - 2.2 * r, q[0] + 2.2 * r, q[1] + 2.2 * r], fill=(255, 236, 170, 70)); d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=(255, 244, 200))
    return im

def surf(path, seconds, level, horn):
    """Sea noise that swells, and a soft ship's horn."""
    n = int(48000 * seconds); t = np.arange(n) / 48000; r = np.random.default_rng(5).normal(0, 1, n)
    f = np.fft.rfft(r); hz = np.fft.rfftfreq(n, 1 / 48000); r = np.fft.irfft(f / (1 + (hz / 500) ** 1.2), n); r /= np.abs(r).max()
    s = r * (.55 + .35 * np.sin(2 * pi * t / 1.7))
    if horn: s = s * .5 + .5 * sum(np.sin(2 * pi * k * t) / (i + 1) for i, k in enumerate((147, 185, 294))) / 1.9 * np.clip((t - .8) * 6, 0, 1) * np.clip((2.2 - t) * 4, 0, 1)
    with wave.open(str(path), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((s * level * 32767).astype("<i2").tobytes())

def film(draw, out, w, h, fps, seconds, sound=None):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", *(["-i", str(sound)] if sound else []),
                          "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-pix_fmt", "yuv420p", *(["-c:a", "aac", "-shortest"] if sound else []), str(out)], stdin=subprocess.PIPE)
    for i in range(int(fps * seconds)): p.stdin.write(draw(i / fps).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("ffmpeg could not make " + str(out))

def make(out):
    surf(out / "loud.wav", 3, .9, False); surf(out / "quiet.wav", 3, .03, True)
    film(lambda t: lighthouse(t, 540, 960).transpose(Image.ROTATE_90), out / "lying.mp4", 960, 540, 30, 3, out / "loud.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-display_rotation", "-90", "-i", str(out / "lying.mp4"), "-c", "copy", str(out / "lighthouse.mov")], check=True)
    film(lambda t: ferry(t, 960, 540), out / "ferry.mp4", 960, 540, 25, 3, out / "quiet.wav"); film(lambda t: buoy(t, 480, 480), out / "buoy.mp4", 480, 480, 24, 3)
    for n in ("loud.wav", "quiet.wav", "lying.mp4"): (out / n).unlink()
    plan = {"size": "540x960", "fps": 30, "fill": "blur", "loudness": -14, "clips": [{"file": "lighthouse.mov", "from": .3, "to": 2.5, "fill": "crop"},
            {"file": "ferry.mp4", "from": .4, "to": 2.8, "tilt": 4}, {"file": "buoy.mp4", "from": 0, "to": 2.4, "fill": "crop", "down": .6}]}
    (out / "plan.json").write_text(json.dumps(plan, indent=1)); return out / "plan.json", [out / c["file"] for c in plan["clips"]]

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    o = Path(sys.argv[2]); o.mkdir(parents=True, exist_ok=True); _, files = make(o); print("Made:", *files); sys.exit(0 if all(f.stat().st_size > 9999 for f in files) else 1)
