#!/usr/bin/env python3
"""Draws an invented example hero from soft shapes: turnaround sheet, faces, and one weak design to compare with.

  python3 scripts/draw_hero.py demo OUT_FOLDER

The hero is a night beekeeper: one strong idea (a hat as wide as a table, with a long veil) and one thing she carries
(a smoke pot that glows). Shapes are lists of points round a middle line; y = 0 is the ground, 1000 the top of the hat.
Light comes from the top left everywhere: shade() puts it on by moving the shape's own mask."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INK, SHADOW, COAT, COAT_L = "#17182e", "#262a4c", "#3f4c7c", "#6a7fae"
STRAW, STRAW_D, STRAW_L = "#ead7a6", "#b8956a", "#fbf3d8"
SKIN, SKIN_D, SKIN_L = "#d98f6c", "#a65f52", "#f0b48c"
HONEY, HONEY_D, HONEY_L = "#f7b43a", "#b4602c", "#ffe08a"
VEIL, VEIL_D, BOOT, BOOT_L = "#a9c3c4", "#7898a6", "#3a2b3e", "#6b4c57"
W, H, SS = 900, 1080, 2          # one view, in units; drawn twice as big, then made smaller for soft edges


def rgb(c, a=255): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (a,)


def curve(pts, closed=True, n=14):
    """A soft line through the points (Catmull-Rom). A point given as (x, y, 1) is a sharp corner."""
    out, m = [], len(pts)
    for i in range(m if closed else m - 1):
        p = [pts[(i + k) % m] if closed else pts[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2)]
        a, b = np.array(p[1][:2], float), np.array(p[2][:2], float)
        ta = np.zeros(2) if len(p[1]) > 2 else (b - np.array(p[0][:2])) / 2
        tb = np.zeros(2) if len(p[2]) > 2 else (np.array(p[3][:2]) - a) / 2
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple((2*t**3 - 3*t*t + 1)*a + (t**3 - 2*t*t + t)*ta + (3*t*t - 2*t**3)*b + (t**3 - t*t)*tb))
    return out if closed else out + [tuple(pts[-1][:2])]


def oval(x, y, rx, ry, turn=0.0):
    t = np.linspace(0, 2 * np.pi, 64, endpoint=False); c, s = np.cos(turn), np.sin(turn)
    return [(x + rx*np.cos(a)*c - ry*np.sin(a)*s, y + rx*np.cos(a)*s + ry*np.sin(a)*c) for a in t]


class Page:
    def __init__(self, w=W, h=H, ground=50):
        self.w, self.h, self.ground = w, h, ground
        self.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))

    def at(self, pts): return [((self.w / 2 + p[0]) * SS, (self.h - self.ground - p[1]) * SS) for p in pts]

    def shape(self, pts, fill, dark=None, light=None, line=9, depth=26, alpha=255, soft=True, inside=None):
        """One form: line round it, base colour, shadow at the lower right, light at the upper left."""
        q = self.at(curve(pts) if soft else pts)
        m = Image.new("L", self.im.size); ImageDraw.Draw(m).polygon(q, fill=255)
        if inside is not None: m = Image.fromarray(np.minimum(np.array(m), np.array(inside)))
        if line:
            d = ImageDraw.Draw(self.im); d.line(q + q[:2], fill=rgb(INK), width=int(line * 2 * SS), joint="curve")
            for x, y in q: d.ellipse([x - line*SS, y - line*SS, x + line*SS, y + line*SS], fill=rgb(INK))
        a = np.array(m, np.int16); k = int(depth * SS)
        self.over(m, fill, alpha)
        def moved(dx, dy): return np.array(Image.fromarray(a.astype(np.uint8)).transform(m.size, Image.AFFINE, (1, 0, dx, 0, 1, dy)), np.int16)
        if dark: self.over(Image.fromarray(np.clip(a - moved(k, k), 0, 255).astype(np.uint8)), dark, alpha)
        if light: self.over(Image.fromarray(np.clip(a - moved(-k // 3, -k // 3), 0, 255).astype(np.uint8)), light, alpha)
        return m

    def over(self, mask, colour, alpha=255):
        layer = Image.new("RGBA", self.im.size, rgb(colour, 0))
        layer.putalpha(mask.point(lambda v: v * alpha // 255)); self.im.alpha_composite(layer)

    def stroke(self, pts, colour, width, soft=True):
        q = self.at(curve(pts, False) if soft else pts); d = ImageDraw.Draw(self.im); r = width * SS / 2
        d.line(q, fill=rgb(colour), width=int(width * SS))
        for x, y in q: d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(colour))

    def done(self): return self.im.resize((self.w, self.h), Image.LANCZOS)


def face(p, x, y, mood="calm", side=False):
    """Eyes, brows, mouth. At game size only the eyes are left, so they are big and dark on light skin."""
    lid = {"calm": 1.0, "glad": 0.35, "angry": 0.75, "afraid": 1.25, "tired": 0.5}[mood]
    for s in ((1,) if side else (-1, 1)):
        ex = x + s * 50
        if mood == "glad": p.stroke([(ex - 22, y - 6), (ex, y + 16), (ex + 22, y - 6)], INK, 12)
        else:
            p.shape(oval(ex, y, 17, 30 * lid), INK, line=0)
            p.shape(oval(ex - 5, y + 10 * lid, 6, 8 * lid), STRAW_L, line=0)
        tilt = {"calm": 0, "glad": 4, "angry": -20, "afraid": 18, "tired": 10}[mood]; up = 50 if mood != "angry" else 40
        p.stroke([(ex - s * 26, y + up + tilt), (ex + s * 24, y + up - tilt * 0.6)], INK, 10)
    mx = x + (52 if side else 0); my = y - 62
    if mood == "glad": p.shape([(mx - 34, my + 12, 1), (mx + 34, my + 12, 1), (mx, my - 26)], INK, line=0)
    elif mood == "afraid": p.shape(oval(mx, my - 4, 15, 19), INK, line=0)
    else:
        bend = {"calm": -7, "angry": 12, "tired": 6}[mood]
        p.stroke([(mx - 24, my - bend / 2), (mx, my + bend / 2), (mx + 22, my - bend / 2)], INK, 9)


def pot(p, x, y, hand):
    p.shape([(x + 20, y + 56), (x + 74, y + 120), (x + 52, y + 214), (x + 96, y + 300), (x + 70, y + 392, 1), (x + 118, y + 300), (x + 84, y + 214), (x + 112, y + 116), (x + 56, y + 48)],
            VEIL_D, line=0, alpha=115)                                          # smoke: half clear, so no part of the silhouette
    p.stroke([hand, (x + 4, y + 120), (x, y + 74)], INK, 11, soft=False)
    p.shape([(x - 60, y - 52), (x + 60, y - 52), (x + 66, y + 34), (x + 28, y + 72), (x - 28, y + 72), (x - 66, y + 34)], HONEY, HONEY_D, HONEY_L, depth=24)
    for i in (-1, 0, 1): p.stroke([(x + i * 32, y - 26), (x + i * 34, y + 22)], INK, 11)


def hat(p, x, y, back=False, turn=0.0):
    p.shape(oval(x, y, 345, 62, turn), STRAW, STRAW_D, STRAW_L, soft=False, depth=22)
    p.shape([(x - 142, y + 8), (x - 128, y + 112), (x - 40, y + 182), (x + 66, y + 170), (x + 136, y + 92), (x + 142, y + 6), (x, y - 22)],
            STRAW, STRAW_D, STRAW_L, depth=34)
    p.stroke([(x - 138, y + 34), (x, y + 6), (x + 138, y + 32)], COAT, 30)


def boot(p, x, toe):
    p.shape([(x - 44, 150, 1), (x + 44, 150, 1), (x + 48, 60), (x + 50 + max(toe, 0), 10), (x, 0), (x - 50 + min(toe, 0), 10), (x - 48, 60)], BOOT, None, BOOT_L, depth=22)


def hero(view="front", mood="calm"):
    p = Page(); s = {"front": 0, "side": 1, "back": 2}[view]
    veil = {0: [(-250, 742), (-120, 760), (150, 742), (170, 500), (90, 300), (-160, 210), (-372, 150, 1), (-300, 330), (-282, 540)],
            1: [(-300, 742), (30, 760), (20, 520), (-110, 330), (-300, 220), (-436, 210, 1), (-372, 380), (-320, 560)]}.get(s)
    if veil: p.shape(veil, VEIL, VEIL_D, None, depth=40)
    if s == 1: boot(p, -56, 34); boot(p, 62, 40)
    else: boot(p, -78, -14 if s == 0 else 14); boot(p, 78, 14 if s == 0 else -14)
    if s == 0: p.shape([(-96, 556), (-214, 430), (-248, 300), (-168, 286), (-118, 400)], COAT, SHADOW, COAT_L)
    if s != 1:
        p.shape([(-102, 580), (102, 580), (150, 400), (222, 150, 1), (90, 120), (0, 138), (-90, 120), (-222, 150, 1), (-150, 400)], COAT, SHADOW, COAT_L, depth=44)
    else:
        p.shape([(-84, 580), (92, 580), (120, 400), (170, 150, 1), (40, 124), (-80, 130), (-214, 170, 1), (-128, 400)], COAT, SHADOW, COAT_L, depth=44)
    if s == 0:
        p.stroke([(6, 560), (10, 380), (4, 150)], INK, 9)
        for y in (480, 390, 300): p.shape(oval(38, y, 15, 15), HONEY, line=5)
    if s < 2: p.shape([(-120, 566), (0, 520), (122, 566), (108, 622), (-108, 622)], STRAW, STRAW_D, STRAW_L, depth=18)     # collar
    arm = {0: ((112, 548), (238, 520), (300, 556)), 1: ((30, 540), (170, 470), (262, 540)), 2: ((-112, 548), (-238, 520), (-300, 556))}[s]
    hx, hy = arm[2]; k = -1 if s == 2 else 1
    if s == 0: p.shape(oval(-208, 262, 56, 60), STRAW, STRAW_D, STRAW_L)                       # resting glove
    if s == 2: p.shape([(96, 556), (214, 430), (246, 300), (168, 286), (118, 400)], COAT, SHADOW, COAT_L); p.shape(oval(206, 262, 56, 60), STRAW, STRAW_D, STRAW_L)
    p.stroke(arm, INK, 98); p.stroke(arm, COAT, 80); p.stroke([(x - 8, y + 16) for x, y in arm[:2]], COAT_L, 14)
    pot(p, hx + k * 14, hy - 226, (hx, hy))
    p.shape(oval(hx, hy, 60, 54), STRAW, STRAW_D, STRAW_L)
    if s < 2:
        head = oval(0, 672, 140, 132) if s == 0 else [(0, 804), (110, 760), (140, 690), (168, 656), (140, 632), (112, 570), (0, 540), (-100, 580), (-132, 680), (-90, 770)]
        m = p.shape(head, SKIN, SKIN_D, SKIN_L, depth=34, soft=(s == 1))
        p.shape(oval(0, 770, 330, 58), SKIN_D, line=0, inside=m)                # the brim throws a shadow
        p.shape([(-146, 780), (130, 790), (118, 754), (0, 764), (-92, 730), (-124, 610), (-160, 626)], BOOT, None, BOOT_L, depth=16)   # hair
        face(p, 14 + 12 * s, 652, mood, side=(s == 1))
    if s == 2: p.shape([(-262, 742), (0, 770), (262, 742), (250, 540), (196, 330), (120, 204), (20, 250), (-90, 190), (-190, 320), (-250, 540)], VEIL, VEIL_D, None, depth=46)
    if s == 2:
        for x in (-120, 0, 116): p.stroke([(x, 720), (x * 1.1, 480), (x * 0.9 + 6, 300)], VEIL_D, 12)
    hat(p, 0, 790, turn={0: -0.05, 1: 0.05, 2: 0.05}[s])
    return p.done()


def weak():
    """The usual first try: everything has the same width and brightness, nothing is carried, nothing sticks out."""
    p = Page(); g, d = "#5f6478", "#4c5064"
    for x in (-52, 52): p.shape([(x - 44, 420), (x + 44, 420), (x + 42, 10), (x - 42, 10)], d, line=6)
    p.shape([(-120, 760), (120, 760), (112, 380), (-112, 380)], g, line=6)
    for s in (-1, 1): p.shape([(s * 112, 750), (s * 162, 720), (s * 150, 420), (s * 112, 430)], "#666b80", line=6)
    p.shape(oval(0, 880, 92, 108), "#8d7a78", line=6); p.shape([(-96, 900), (-60, 992), (60, 992), (96, 900), (0, 930)], d, line=6)
    for s in (-1, 1): p.shape(oval(s * 34, 876, 8, 10), INK, line=0)
    return p.done()


def sheet(items, title, back="#d8dcd6", scale=0.5, lines=True):
    w, h = int(W * scale), int(H * scale); m = 110 if lines else 0; im = Image.new("RGBA", (m + w * len(items), h + 90), rgb(back)); d = ImageDraw.Draw(im)
    f, big = ImageFont.load_default(20), ImageFont.load_default(28); d.text((24, 14), title, INK, big)
    if lines:                                                                    # the same height lines through all views
        for y, word in ((1000, "hat"), (560, "shoulder"), (150, "hem"), (0, "ground")):
            yy = 50 + h - int((50 + y) * scale); d.line([(0, yy), (im.width, yy)], "#9aa5a8", 2); d.text((14, yy + 3), word, "#66727a", f)
    for i, (name, pic) in enumerate(items):
        im.alpha_composite(pic.resize((w, h), Image.LANCZOS), (m + i * w, 50)); d.text((m + i * w + w // 2, h + 68), name, INK, f, anchor="mm")
    return im


def demo(out):
    os.makedirs(out, exist_ok=True)
    views = {v: hero(v) for v in ("front", "side", "back")}
    for v, im in views.items(): im.save(f"{out}/hero_{v}.png")
    weak().save(f"{out}/weak_front.png")
    sheet(list(views.items()), "Night beekeeper: three views, one height").save(f"{out}/turnaround.png")
    faces = [(m, hero("front", m).crop((90, 20, 810, 560)).resize((W, 675)).crop((0, 0, W, 675))) for m in ("calm", "glad", "angry", "afraid", "tired")]
    wide = Image.new("RGBA", (5 * 300, 290), rgb("#d8dcd6")); d = ImageDraw.Draw(wide)
    for i, (m, im) in enumerate(faces):
        wide.alpha_composite(im.resize((300, 225), Image.LANCZOS), (i * 300, 14)); d.text((i * 300 + 150, 264), m, INK, ImageFont.load_default(22), anchor="mm")
    wide.save(f"{out}/faces.png")
    boxes = {v: im.getbbox() for v, im in views.items()}; tops = [b[1] for b in boxes.values()]; feet = [b[3] for b in boxes.values()]
    ok = max(tops) - min(tops) <= 12 and max(feet) - min(feet) <= 4
    print(f"{'PASS' if ok else 'FAIL'}: tops {tops}, feet {feet} (views must have one height)"); return ok


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    sys.exit(0 if demo(sys.argv[2]) else 1)
