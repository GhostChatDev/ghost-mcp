#!/usr/bin/env python3
"""Loops without a visible join, stickers under a size, and the proof.

  python3 perfect_loop.py demo OUT_FOLDER          a loop, a see-through sticker, a broken loop that must be caught
  python3 perfect_loop.py join FILE OUT.png        does the end of this GIF, WebP or video run into its start?
  python3 perfect_loop.py fit IN.gif OUT.gif 500   makes a GIF or WebP smaller until it is under 500 KB, join kept

The whole trick: every moving thing depends on p, which runs from 0 up to (not including) 1, and comes back to
where it began at p = 1. So: whole numbers of turns, waves and hops, and things that fade are born and gone inside.
Needs Python 3.10, numpy, Pillow; ffmpeg only to look at videos. No network.
"""
import io
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageSequence

TURN = 2 * math.pi

def lerp(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))

# ---------- a loop: a paper boat on a night sea ----------

def boat(p, size=480, waves=(1, 1, 2)):
    """waves: how many whole wavelengths each sea layer travels in one loop. 1.3 would break the join."""
    s, n = 2, size * 2
    im = Image.new("RGB", (n, n))
    d = ImageDraw.Draw(im, "RGBA")
    for y in range(n):
        d.line([(0, y), (n, y)], fill=lerp((22, 30, 62), (196, 112, 118), min(1, y / n / 0.62) ** 1.6))
    for i, (x, y) in enumerate(np.random.default_rng(8).random((34, 2)) * (n, n * 0.44)):    # stars: each blinks a whole number of times
        blink = 0.55 + 0.45 * math.sin(TURN * (p * (1 + i % 2) + i * 0.31))
        d.ellipse([x - 2 - i % 3, y - 2 - i % 3, x + 2 + i % 3, y + 2 + i % 3], fill=(255, 240, 214, int(230 * blink)))
    mx, my, r = n * 0.71, n * 0.25, n * 0.085
    d.ellipse([mx - r, my - r, mx + r, my + r], fill=(255, 226, 176))
    x = np.arange(0, n + 8, 8)

    def sea(level, high, k, go, start):
        """A wave with k whole crests over the picture, that moves on by `go` whole crests. A small one rides on it."""
        a = TURN * (k * x / n - go * p) + start
        return n * level + n * high * (np.sin(a) + 0.28 * np.sin(2 * a + 1.1 + TURN * p))

    layers = [(0.60, 0.012, 3, waves[0], 0.4, (112, 82, 122)), (0.68, 0.02, 2, waves[1], 2.1, (66, 66, 112)), (0.79, 0.026, 2, waves[2], 4.0, (31, 45, 84))]
    for i, (level, high, k, go, start, colour) in enumerate(layers):
        y = sea(level, high, k, go, start)
        if i == 1:                                                        # the boat rides this layer, tips with its slope, and sits in the water
            bx = n * 0.36
            at, slope = np.interp(bx, x, y), math.atan((np.interp(bx + 60, x, y) - np.interp(bx - 60, x, y)) / 120)
            c, q, u = math.cos(slope * 1.1), math.sin(slope * 1.1), n * 0.125
            put = lambda pts: [(bx + (a * c - b * q) * u, at - u * 0.02 + (a * q + b * c) * u) for a, b in pts]
            d.polygon(put([(0, -1.75), (0.72, -0.42), (0, -0.42)]), fill=(255, 246, 230))
            d.polygon(put([(0, -1.75), (-0.72, -0.42), (0, -0.42)]), fill=(222, 203, 206))
            d.polygon(put([(-1.35, -0.55), (1.35, -0.55), (0.8, 0.25), (-0.8, 0.25)]), fill=(240, 96, 74))
            d.polygon(put([(-1.35, -0.55), (0, -0.55), (-0.3, 0.25), (-0.8, 0.25)]), fill=(203, 66, 62))
        d.polygon([(0, n), *zip(x.tolist(), y.tolist()), (n, n)], fill=colour)
        d.line(list(zip(x.tolist(), y.tolist())), fill=lerp(colour, (255, 214, 170), 0.45), width=3 * s)
        for g in range(7 if i < 2 else 0):                                # the moon's path: glints that open and close
            on = max(0.0, math.sin(TURN * (p + g * 0.37 + i * 0.2)))
            gy, w = n * (level + 0.035 + 0.011 * g), n * 0.1 * on * (0.4 + 0.6 * (g * 0.7 % 1))
            d.line([(mx - w + g * 3, gy), (mx + w - g * 2, gy)], fill=(255, 226, 176, 170), width=3 * s)
    return im.resize((size, size), Image.LANCZOS)

# ---------- a sticker: a kettle that boils, with a white edge, see-through around it ----------

def kettle(p, size=512):
    n = size * 2
    im = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(im)
    u, ink, red, dark, light = n / 100, (52, 32, 44, 255), (232, 92, 74, 255), (190, 58, 58, 255), (255, 168, 138, 255)
    shake = math.sin(TURN * 6 * p) * 1.4 * math.sin(math.pi * p) ** 2      # shivers most in the middle, still at the join
    hop = [max(0.0, math.sin(TURN * 1.5 * ((p - a) % 1) / 0.5)) if (p - a) % 1 < 1 / 6 else 0 for a in (0.3, 0.5)]
    lift = 6.5 * hop[0] + 4 * hop[1]
    for i in range(5):                                                    # puffs: born small, rise, swell, thin out, gone
        life = (p + i / 5) % 1
        r = 8.4 * math.sin(math.pi * min(1, life * 1.04)) ** 0.7 * (0.75 + 0.35 * (i % 2))
        x, y = 81 + 5 * life + 3 * math.sin(TURN * life + i), 41 - 32 * life
        if r > 0.8:
            d.ellipse([(x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u], fill=(214, 234, 242, 255))
            d.ellipse([(x - r * 0.72) * u, (y - r * 0.8) * u, (x + r * 0.55) * u, (y + r * 0.42) * u], fill=(244, 251, 253, 255))
    box = lambda x0, y0, x1, y1, **k: d.ellipse([(x0 + shake) * u, y0 * u, (x1 + shake) * u, y1 * u], **k)
    pts = lambda *v: [((a + shake) * u, b * u) for a, b in v]
    d.arc([(24 + shake) * u, 18 * u, (68 + shake) * u, 74 * u], 184, 356, fill=ink, width=round(5 * u))      # handle
    d.polygon(pts((62, 58), (80, 40), (87, 45), (72, 76)), fill=dark)                                       # spout
    box(17, 42, 75, 90, fill=red)
    d.chord([(17 + shake) * u, 42 * u, (75 + shake) * u, 90 * u], 20, 160, fill=dark)
    d.arc([(23 + shake) * u, 47 * u, (69 + shake) * u, 86 * u], 185, 235, fill=light, width=round(3 * u))
    d.rounded_rectangle([(28 + shake) * u, 86 * u, (64 + shake) * u, 91 * u], 2 * u, fill=ink)
    top = 44 - lift
    d.chord([(32 + shake) * u, (top - 7) * u, (60 + shake) * u, (top + 9) * u], 180, 360, fill=dark)
    box(42.5, top - 12, 49.5, top - 5, fill=ink)
    happy = 1 if p < 0.28 or p > 0.72 else 0                               # eyes closed while quiet, wide open at the boil
    for ex in (37, 55):
        if happy:
            d.arc([(ex - 3.4 + shake) * u, 60 * u, (ex + 3.4 + shake) * u, 67 * u], 10, 170, fill=ink, width=round(1.7 * u))
        else:
            box(ex - 2.6, 59.5, ex + 2.6, 66.5, fill=ink)
            box(ex - 0.4, 60.5, ex + 1.7, 63, fill=(255, 255, 255, 255))
    mouth = 1.2 + 3.2 * max(hop)
    box(46 - 2.6, 69, 46 + 2.6, 69 + 2 * mouth, fill=ink)
    im = im.resize((size, size), Image.LANCZOS)
    edge = im.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda a: max(0, min(255, (a - 22) * 14)))
    back = Image.new("RGBA", im.size, (255, 255, 255, 0))
    back.putalpha(edge)
    return Image.alpha_composite(back, im)

# ---------- saving, reading, shrinking ----------

def save(frames, path, ms, colours=128):
    """GIF or WebP that runs for ever. See-through pictures keep a hard edge in GIF and a soft one in WebP."""
    path, clear = Path(path), frames[0].mode == "RGBA"
    if path.suffix == ".webp":
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, quality=max(20, colours * 0.62), method=4)
        return path.stat().st_size
    flat = [Image.alpha_composite(Image.new("RGBA", f.size, "white"), f).convert("RGB") if clear else f for f in frames]
    some = Image.fromarray(np.hstack([np.asarray(flat[i * len(flat) // 5]) for i in range(5)]))      # one set of colours: no flicker
    pal = some.quantize(colours - 1, dither=Image.Dither.NONE)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in flat]
    extra = {}
    if clear:
        for q, f in zip(out, frames):
            q.paste(colours - 1, mask=f.getchannel("A").point(lambda a: 255 * (a < 128)))
        extra = {"transparency": colours - 1, "disposal": 2}
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=False, **extra)
    return path.stat().st_size

def read(path):
    """All pictures as RGBA, and the time of one in ms. Pictures that were stored once for a longer time are put back."""
    if Path(path).suffix.lower() in (".gif", ".webp"):
        with Image.open(path) as im:
            got = [(f.convert("RGBA"), f.info.get("duration", 100)) for f in ImageSequence.Iterator(im)]
        ms = min(t for _, t in got)
        return [f for f, t in got for _ in range(max(1, round(t / ms)))], ms
    if not shutil.which("ffmpeg"):
        sys.exit("For videos ffmpeg must be there. Without it: make a GIF first.")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=320:320", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return [Image.fromarray(a).convert("RGBA") for a in np.frombuffer(raw, np.uint8).reshape(-1, 320, 320, 3)], None

def fit(frames, ms, path, kb):
    """Fewer colours first (hardly seen), then smaller, then half as many pictures (seen most)."""
    halves = (1, 2) if len(frames) % 2 == 0 else (1,)
    for skip in halves:
        for scale in (1, 0.8, 0.625, 0.5):
            use = [f if scale == 1 else f.resize([round(v * scale) for v in f.size], Image.LANCZOS) for f in frames[::skip]]
            for colours in (128, 64, 32):
                size = save(use, path, ms * skip, colours)
                if size <= kb * 1024:
                    return f"{Path(path).name}: {size / 1024:.0f} KB, {use[0].width} x {use[0].height}, {len(use)} pictures, {colours} colours"
    return f"WRONG {Path(path).name}: still {size / 1024:.0f} KB. Make it shorter or calmer."

# ---------- the proof ----------

def join(frames, picture=None):
    """Compares the step last -> first with the steps next to it. Returns (good, words)."""
    a = [np.asarray(Image.alpha_composite(Image.new("RGBA", f.size, "#808080"), f.convert("RGBA")).convert("RGB").resize((240, 240)), float) for f in frames]
    step = [float(np.abs(a[(i + 1) % len(a)] - a[i]).mean()) for i in range(len(a))]     # the last one is the join
    near = (step[-2], step[0])
    jump, stop = step[-1] > 1.5 * max(near) + 0.35, step[-1] < 0.2 * min(near) and min(near) > 0.1
    words = f"step over the join {step[-1]:.2f}, steps beside it {near[0]:.2f} and {near[1]:.2f}, biggest step {max(step[:-1]):.2f}"
    words += ": JUMPS" if jump else ": STANDS STILL (first picture twice?)" if stop else ": joins"
    if picture:
        show = [Image.alpha_composite(Image.new("RGBA", f.size, "#808080"), f.convert("RGBA")).convert("RGB").resize((200, 200)) for f in (frames[-2], frames[-1], frames[0], frames[1])]
        im = Image.new("RGB", (830, 390), "white")
        d = ImageDraw.Draw(im)
        for i, (f, name) in enumerate(zip(show, ("one before last", "last", "first", "second"))):
            im.paste(f, (10 + i * 205, 30))
            d.text((12 + i * 205, 8), name, font=ImageFont.load_default(15), fill="black")
        for i, v in enumerate(step):
            x, w = 10 + i * 810 / len(step), 810 / len(step)
            d.rectangle([x, 350 - 100 * v / max(step + [0.01]), x + w * 0.75, 350], fill="#e85c4a" if i == len(step) - 1 else "#4b5f8a")
        d.text((10, 362), "how much changes from each picture to the next; red is the join: " + ("BAD" if jump or stop else "good"), font=ImageFont.load_default(15), fill="black")
        im.save(picture)
    return not (jump or stop), words

def sheet(frames, path, n=12):
    w = 240
    im = Image.new("RGB", (6 * w, 2 * w), "#7a8a94")
    for i in range(n):
        f = frames[i * len(frames) // n].convert("RGBA").resize((w, w), Image.LANCZOS)
        im.paste(f, (i % 6 * w, i // 6 * w), f)
    im.save(path)

def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    good = True
    sea = [boat(i / 60) for i in range(60)]                                # 60 x 50 ms = 3 s
    tin = [kettle(i / 40) for i in range(40)]                              # 40 x 50 ms = 2 s
    for name, frames, ms, kb in (("boat.gif", sea, 50, 1500), ("kettle.gif", tin, 50, 500), ("kettle.webp", tin, 50, 300)):
        words = fit(frames, ms, out / name, kb)
        ok, told = join(read(out / name)[0], out / f"{name.replace('.', '-')}-join.png")
        print("ok   " if ok and "WRONG" not in words else "WRONG", words, "|", told)
        good &= ok and "WRONG" not in words
    sheet(sea, out / "boat-sheet.png")
    sheet(tin, out / "kettle-sheet.png")
    for why, bad in (("1.3 waves", [boat(i / 60, 240, (1, 1.3, 2)) for i in range(60)]), ("first picture twice", sea + sea[:1])):
        ok, told = join(bad, out / f"broken-{why.split()[0]}-join.png")
        print("WRONG not caught:" if ok else "ok    caught:", why, "|", told)
        good &= not ok
    same = ImageChops.difference(boat(0.0, 240), boat(1.0, 240)).getextrema()
    good &= max(m for _, m in same) <= 2
    print("ok    " if max(m for _, m in same) <= 2 else "WRONG ", "picture at p = 1 is the picture at p = 0")
    return 0 if good else 1

def main(a):
    if len(a) == 2 and a[0] == "demo":
        return demo(Path(a[1]))
    if len(a) == 3 and a[0] == "join":
        ok, words = join(read(a[1])[0], a[2])
        print(words)
        return 0 if ok else 1
    if len(a) == 4 and a[0] == "fit" and all(Path(v).suffix in (".gif", ".webp") for v in a[1:3]) and a[3].replace(".", "", 1).isdigit():
        words = fit(*read(a[1]), a[2], float(a[3]))
        print(words)
        return 1 if "WRONG" in words else 0
    print(__doc__)
    return 2

def plain(kind, e, trace):
    """A wrong file or number gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", f"not found: {e.filename}" if kind is FileNotFoundError else e, file=sys.stderr)

if __name__ == "__main__":
    sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
