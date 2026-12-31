#!/usr/bin/env python3
"""Draws the practice clip for find_flicker.py: a walk past a lit shop, once clean and once with five faults put in.

  python3 demo_clip.py demo OUT      writes OUT/clean/*.png, OUT/faulty/*.png and prints where the faults are

Needs Python 3.10, numpy, Pillow.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, N, CUT = 640, 360, 24, 150, 120
# what was put in, and at which frames
FAULTS = {"jump": (30, 30), "flicker": (54, 65), "change": (84, 84), "patch": (100, 105), "stall": (138, 138)}


def street():
    """The long wall the camera glides along."""
    im = Image.new("RGB", (W * 2, H), (46, 50, 78))
    d, rng = ImageDraw.Draw(im), np.random.default_rng(3)
    for y in range(0, 250, 14):
        for x in range(-20 + (y // 14 % 2) * 16, W * 2, 32):
            t = int(rng.integers(-7, 8))
            d.rectangle([x, y, x + 30, y + 12], fill=(74 + t, 62 + t, 84 + t))
    for x, col in ((70, (255, 206, 120)), (470, (250, 188, 110)), (900, (255, 214, 140))):
        d.rectangle([x, 60, x + 230, 216], fill=(34, 30, 46))
        d.rectangle([x + 8, 68, x + 222, 208], fill=col)
        for k in range(5):
            d.rounded_rectangle([x + 22 + k * 40, 150 - k % 3 * 16, x + 50 + k * 40, 207], 6, fill=((168, 84, 60), (88, 116, 112), (206, 134, 70))[k % 3])
        d.polygon([(x - 8, 44), (x + 238, 44), (x + 252, 76), (x - 22, 76)], fill=(150, 56, 62))
        for k in range(0, 250, 40):
            d.polygon([(x - 8 + k, 44), (x + 12 + k, 44), (x + 11 + k * 1.05, 76), (x - 12 + k * 1.05, 76)], fill=(232, 216, 196))
    d.rectangle([0, 250, W * 2, H], fill=(58, 54, 76))
    for x in range(0, W * 2, 90):
        d.line([(x, 250), (x - 50, H)], fill=(48, 44, 64), width=3)
    return im.filter(ImageFilter.GaussianBlur(.8))


def walker(d, x, y, t, coat):
    s = math.sin(t * 7.5)
    for k, c in ((s, (40, 42, 62)), (-s, (54, 56, 80))):
        d.line([(x, y - 62), (x + k * 9, y - 32), (x + k * 20 - 4, y - 2)], fill=c, width=13, joint="curve")
        d.ellipse([x + k * 20 - 9, y - 8, x + k * 20 + 12, y + 3], fill=(30, 26, 36))
    y += abs(s) * 3 - 3
    d.rounded_rectangle([x - 23, y - 134, x + 23, y - 48], 17, fill=coat)
    d.line([(x + 2, y - 118), (x - s * 14, y - 90), (x - s * 20 + 8, y - 66)], fill=tuple(int(c * .8) for c in coat), width=13, joint="curve")
    d.ellipse([x - 17, y - 174, x + 19, y - 134], fill=(232, 176, 144))
    d.pieslice([x - 21, y - 180, x + 19, y - 138], 150, 330, fill=(66, 38, 40))
    d.ellipse([x + 9, y - 158, x + 13, y - 152], fill=(40, 26, 32))
    d.rounded_rectangle([x - 18, y - 138, x + 18, y - 125], 6, fill=(226, 224, 214))


def frame(i, faulty, wall):
    t = i / FPS
    if i < CUT:
        off = 40 + t * 46
        j = 84 if faulty and i >= FAULTS["change"][0] else 0
        im = wall.crop((int(off), 0, int(off) + W, H))
        walker(ImageDraw.Draw(im), 210 + t * 34, 322, t, (54, 128, 150) if not j else (150, 74, 118))
        a = np.asarray(im, np.float32)
        if faulty and FAULTS["flicker"][0] <= i <= FAULTS["flicker"][1]:
            a = a * (1 + .055 * (-1) ** i)
        if faulty and FAULTS["patch"][0] <= i <= FAULTS["patch"][1]:
            a = a.copy(); a[70:150, 480:590] *= 1 + .16 * (-1) ** i
        if faulty and i == FAULTS["jump"][0]:
            a = np.roll(a, (9, -14), (0, 1))
    else:                                                            # another shot: a real cut, not a fault
        t = (i if not (faulty and i == FAULTS["stall"][0]) else i - 1) / FPS - CUT / FPS
        im = Image.new("RGB", (W, H), (232, 178, 118))
        d = ImageDraw.Draw(im)
        for k in range(9): d.rectangle([k * 80 - 20, 0, k * 80 + 18, 230], fill=(222, 160, 100))
        d.rectangle([0, 230, W, H], fill=(120, 70, 52))
        x = 160 + t * 220
        d.ellipse([x - 70, 200, x + 70, 236], fill=(244, 240, 230)); d.rounded_rectangle([x - 46, 130, x + 46, 222], 22, fill=(70, 108, 124))
        d.arc([x + 28, 146, x + 78, 198], 270, 90, fill=(70, 108, 124), width=10)
        a = np.asarray(im, np.float32)
    a = a + np.random.default_rng(i if not (faulty and i == FAULTS["stall"][0]) else i - 1).normal(0, 2, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def write(out, faulty):
    os.makedirs(out, exist_ok=True)
    wall = street()
    for i in range(N):
        frame(i, faulty, wall).save(os.path.join(out, f"{i:04d}.png"), compress_level=1)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    write(os.path.join(sys.argv[2], "clean"), False)
    write(os.path.join(sys.argv[2], "faulty"), True)
    print(FAULTS, "real cut at", CUT)
    sys.exit(0 if len(os.listdir(os.path.join(sys.argv[2], "faulty"))) == N else 1)
