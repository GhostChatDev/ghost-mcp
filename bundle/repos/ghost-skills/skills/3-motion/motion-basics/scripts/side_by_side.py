#!/usr/bin/env python3
"""Shows bad and good motion next to each other, as GIFs.

  python3 side_by_side.py demo OUT_FOLDER            three GIFs, their picture sheets, curves.png, then a check
  python3 side_by_side.py curve OUT_FOLDER 0.2,0.8,0.2,1 300
                                                     how one CSS curve feels: where the thing is at each picture

Left is always the flat way, right is the same idea in the same time with weight.
The small ticks are the spacing: one tick for each picture. Wide gaps are fast, tight gaps are slow.
Needs Python 3.10, numpy, Pillow. No network. Writes only into OUT_FOLDER.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

STEP = 30            # ms for one picture in the GIF (33 pictures a second)
W, H, S = 360, 330, 2  # one half in pixels, and how much bigger it is drawn before shrinking
SKY, SKY2, INK, SUN, BRICK, PALE = "#d5e6e3", "#c3d9d6", "#12343b", "#f2a541", "#c44536", "#8fb3b0"

# name: (x1, y1, x2, y2, ms) as in CSS cubic-bezier(). Use these in pages, video and code alike.
CURVES = {
    "linear (only for spin and belts)": (0, 0, 1, 1, 300),
    "arrive: comes in, lands soft": (0.16, 1, 0.3, 1, 300),
    "travel: from place to place": (0.65, 0, 0.35, 1, 400),
    "leave: goes away for good": (0.5, 0, 0.9, 0.4, 200),
    "pop: small things, a little too far": (0.34, 1.56, 0.64, 1, 260),
}

def bezier(x, x1, y1, x2, y2):
    """Height of a CSS cubic-bezier curve at time x (0..1)."""
    x = min(1.0, max(0.0, x))
    lo, hi = 0.0, 1.0
    for _ in range(40):
        u = (lo + hi) / 2
        early = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3 < x
        lo, hi = (u, hi) if early else (lo, u)
    return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3

def part(t, start, ms):
    """How far a move is (0..1) that begins at start and takes ms."""
    return min(1.0, max(0.0, (t - start) / ms))

class Pen:
    """Draws in small-picture units on a big picture."""
    def __init__(self, title, sub):
        self.im = Image.new("RGB", (W * S, H * S), SKY)
        self.d = ImageDraw.Draw(self.im)
        self.d.text((20 * S, 16 * S), title, font=ImageFont.load_default(19 * S), fill=INK)
        self.d.text((20 * S, 40 * S), sub, font=ImageFont.load_default(12 * S), fill="#3f6167")
    def box(self, x0, y0, x1, y1, fill, r=0):
        if x1 > x0 and y1 > y0:
            self.d.rounded_rectangle([v * S for v in (x0, y0, x1, y1)], r * S, fill=fill)
    def ball(self, x, y, rx, ry, fill):
        self.d.ellipse([v * S for v in (x - rx, y - ry, x + rx, y + ry)], fill=fill)
    def line(self, pts, fill, w):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(w * S), joint="curve")
    def done(self):
        return self.im.resize((W, H), Image.LANCZOS)

# 1. WEIGHT: a ball falls. Flat: same speed all the way, stops dead. Good: speeds up, squashes, hops twice, rests.
FLOOR, TOP, R = 262, 92, 24
FALL = 420  # ms
def ball_height(t, good):
    """Height of the ball's lowest point above the floor, and squash (0 = round)."""
    full = FLOOR - TOP - R
    if not good:
        return full * (1 - part(t, 300, 1200)), 0.0
    t -= 300
    if t < 0:
        return full, 0.0
    if t < FALL:
        return full * (1 - (t / FALL) ** 2), -0.13 * (t / FALL) ** 3
    t -= FALL
    for keep, press in ((0.24, 0.34), (0.05, 0.16), (0.0, 0.07)):   # height kept after each hit, squash of the hit
        hold = 90 if keep else 150
        if t < hold:
            return 0.0, press * math.sin(math.pi * t / hold)
        t -= hold
        air = 2 * FALL * math.sqrt(keep)
        if t < air:
            return full * keep * (1 - (2 * t / air - 1) ** 2), 0.0
        t -= air
    return 0.0, 0.0

def weight(t, good):
    p = Pen("With weight" if good else "Flat", "speeds up, lands, hops, rests" if good else "one speed, then a dead stop")
    p.box(0, FLOOR, W, H, SKY2)
    h, q = ball_height(t, good)
    near = 1 - h / (FLOOR - TOP - R)
    p.ball(180, FLOOR + 5, 10 + 18 * near + 14 * max(q, 0), 2 + 2 * near, "#7fa19f")
    p.ball(180, FLOOR - h - R * (1 - q), R * (1 + q), R * (1 - q), BRICK)
    for k in range(0, int(t) + 1, STEP):
        y = FLOOR - ball_height(k, good)[0] - R
        p.box(300, y - 0.6, 318, y + 0.6, INK)
    return p.done()

# 2. ORDER: a page opens. Flat: all things drift in together. Good: what matters first, the rest follows close behind.
def card(t, i, good):
    """How far thing i has come in (0..1). 0 = the heading, 1..3 = rows, 4 = the button."""
    soft = CURVES["arrive: comes in, lands soft"][:4]
    return bezier(part(t, 300 + (60 + 60 * i if i else 0), 300), *soft) if good else part(t, 300, 1000)

def order(t, good):
    p = Pen("One after another" if good else "All at once", "heading, rows, button: 60 ms apart" if good else "nothing leads the eye")
    mix = lambda a, b, k: tuple(round(x + (y - x) * k) for x, y in zip(a, b))
    base = (213, 230, 227)
    for i, (y, h) in enumerate(((78, 34), (124, 38), (170, 38), (216, 38), (268, 36))):
        k = card(t, i, good)
        seen = min(1.0, k * 1.6) if good else k
        y += (1 - k) * (22 if good else 60)
        if i == 0:
            p.box(20, y, 190, y + 13, mix(base, (18, 52, 59), seen), 3)
            p.box(20, y + 20, 130, y + 27, mix(base, (143, 179, 176), seen), 3)
        elif i == 4:
            p.box(20, y, 340, y + h, mix(base, (196, 69, 54), seen), 10)
            p.box(145, y + 14, 215, y + 22, mix(base, (255, 255, 255), seen), 4)
        else:
            p.box(20, y, 340, y + h, mix(base, (246, 251, 250), seen), 8)
            p.ball(41, y + 19, 11, 11, mix(base, (242, 165, 65), seen))
            p.box(62, y + 15, 62 + (150, 190, 120)[i - 1], y + 23, mix(base, (18, 52, 59), seen), 3)
    return p.done()

# 3. OVERLAP: a cart with a lamp on a soft rod drives off. Good: leans back first, rod drags behind, swings out, rests.
A, B, MOVE = 76, 268, 620
def cart_x(t, good):
    if not good:
        return A + (B - A) * part(t, 300, 1100)
    back = 14 * math.sin(math.pi / 2 * part(t, 300, 200)) if t < 500 else 14 * (1 - part(t, 500, 160))
    return A - back + (B - A) * bezier(part(t, 500, MOVE), *CURVES["travel: from place to place"][:4])

def rod_angles():
    """The rod is a spring pulled by the cart's change of speed. One number for each ms."""
    ang, vel, out = 0.0, 0.0, []
    for ms in range(0, 3400):
        push = cart_x(ms + 8, True) - 2 * cart_x(ms, True) + cart_x(ms - 8, True)
        vel += (-0.00021 * ang - 0.0088 * vel) + -0.000115 * push
        ang += vel
        out.append(ang * (1 - part(ms, 500 + MOVE, 700)))    # dies out fully, so that nothing trembles at rest
    return out

ROD = rod_angles()

def overlap(t, good):
    p = Pen("Parts follow" if good else "Stiff", "leans back, goes, the lamp swings out" if good else "all parts move as one block")
    p.box(0, FLOOR, W, H, SKY2)
    x, a = cart_x(t, good), ROD[int(t)] if good else 0.0
    pts = [(x + math.sin(a * u) * 92 * u, FLOOR - 52 - math.cos(a * u) * 92 * u) for u in np.linspace(0, 1, 14)]
    p.line(pts, INK, 4)
    p.ball(*pts[-1], 21, 21, "#f7c987")
    p.ball(*pts[-1], 14, 14, SUN)
    p.box(x - 38, FLOOR - 54, x + 38, FLOOR - 14, BRICK, 8)
    for wx in (-22, 22):
        p.ball(x + wx, FLOOR - 11, 11, 11, INK)
        p.ball(x + wx + 5 * math.cos(x / 11), FLOOR - 11 + 5 * math.sin(x / 11), 2.5, 2.5, PALE)
    for k in range(0, int(t) + 1, STEP):
        p.box(cart_x(k, good) - 0.6, 296, cart_x(k, good) + 0.6, 312, INK)
    return p.done()

# name: (drawing, whole length in ms, the part its picture sheet shows)
SCENES = {"1-weight": (weight, 2700, (540, 1530)), "2-order": (order, 2100, (300, 960)), "3-overlap": (overlap, 3000, (360, 1680))}

def pictures(draw, ms):
    out = []
    for t in range(0, ms, STEP):
        im = Image.new("RGB", (W * 2 + 8, H), "white")
        im.paste(draw(t, False), (0, 0))
        im.paste(draw(t, True), (W + 8, 0))
        out.append(im)
    return out

def save_gif(frames, path):
    some = np.vstack([np.asarray(frames[k]) for k in (0, len(frames) // 3, -1)])    # one set of colours for all
    pal = Image.fromarray(some).quantize(96, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=STEP, loop=0, optimize=False)

def save_sheet(frames, path, span, n=12):
    pick = [round((span[0] + (span[1] - span[0]) * i / (n - 1)) / STEP) for i in range(n)]
    w, h = frames[0].width // 2, H // 2
    sheet = Image.new("RGB", (3 * (w + 8), n // 3 * (h + 24)), "white")
    d = ImageDraw.Draw(sheet)
    for i, k in enumerate(pick):
        x, y = i % 3 * (w + 8), i // 3 * (h + 24)
        d.text((x + 4, y + 4), f"{k * STEP} ms", font=ImageFont.load_default(14), fill="black")
        sheet.paste(frames[k].resize((w, h), Image.LANCZOS), (x, y + 22))
    sheet.save(path)

def save_curves(curves, path):
    im = Image.new("RGB", (1800, 168 * len(curves)), SKY)
    d = ImageDraw.Draw(im)
    for i, (name, (x1, y1, x2, y2, ms)) in enumerate(curves.items()):
        y = i * 168
        d.text((40, y + 16), f"{name}   {ms} ms   cubic-bezier({x1}, {y1}, {x2}, {y2})", font=ImageFont.load_default(28), fill=INK)
        d.line([(100, y + 112), (1500, y + 112)], fill=PALE, width=3)
        n = max(2, round(ms / (1000 / 60)))
        for k in range(n + 1):
            x = 100 + 1400 * bezier(k / n, x1, y1, x2, y2)
            d.ellipse([x - 13, y + 99, x + 13, y + 125], fill=BRICK if k in (0, n) else INK, outline=SKY, width=3)
    im.resize((900, 84 * len(curves)), Image.LANCZOS).save(path)

def check(out):
    bad = []
    say = lambda ok, text: (print(("ok    " if ok else "WRONG ") + text), ok or bad.append(text))
    fall = [ball_height(t, True)[0] for t in range(300, 300 + FALL, STEP)]
    gaps = -np.diff(fall)
    say(all(np.diff(gaps) > 0), "good ball: each gap in the fall is wider than the one before")
    flat = -np.diff([ball_height(t, False)[0] for t in range(300, 1500, STEP)])
    say(np.ptp(flat) < 0.01, "flat ball: all gaps are the same")
    say(min(cart_x(t, True) for t in range(0, 900)) < A - 10, "good cart leans back before it goes")
    late = int(np.argmax(ROD))
    say(late > 500 + MOVE * 0.6 and max(ROD) > 0.12, f"lamp swings past the cart ({late} ms, {math.degrees(max(ROD)):.0f} degrees)")
    for name, (_, ms, _) in SCENES.items():
        with Image.open(out / f"{name}.gif") as g:
            time, seen = 0, []
            for k in range(g.n_frames):       # equal pictures in a row are stored once with a longer time
                g.seek(k)
                seen.append((time, np.asarray(g.convert("RGB"), int)[70:290, W + 8:]))
                time += g.info["duration"]
        last = seen[-1][1]
        moved = max(t for t, im in seen if np.abs(im - last).max() > 40)
        say(time == ms, f"{name}.gif runs {time} ms")
        say(time - moved >= 600, f"{name}.gif: the good side is at rest for the last {time - moved} ms")
    return not bad

def main(a):
    if len(a) < 2 or a[0] not in ("demo", "curve"):
        print(__doc__)
        return 2
    out = Path(a[1])
    out.mkdir(parents=True, exist_ok=True)
    if a[0] == "curve":
        try:
            nums, ms = [float(v) for v in a[2].split(",")], int(a[3])
            assert len(nums) == 4 and ms > 0 and 0 <= nums[0] <= 1 and 0 <= nums[2] <= 1
        except (ValueError, IndexError, AssertionError):
            sys.exit("Stopped: give four numbers and the milliseconds, like 0.2,0.8,0.2,1 300 (the first and third number from 0 to 1)")
        save_curves({"linear": CURVES["linear (only for spin and belts)"][:4] + (ms,), "yours": (*nums, ms)}, out / "curve.png")
        return print(out / "curve.png")
    for name, (draw, ms, span) in SCENES.items():
        frames = pictures(draw, ms)
        save_gif(frames, out / f"{name}.gif"), save_sheet(frames, out / f"{name}-sheet.png", span)
    save_curves(CURVES, out / "curves.png")
    return 0 if check(out) else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
