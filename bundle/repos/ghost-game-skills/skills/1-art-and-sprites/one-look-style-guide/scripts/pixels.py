#!/usr/bin/env python3
"""Small helpers for style_page.py and style_check.py: colour maths, and pixel pictures painted from ramps of a palette.

  python3 scripts/pixels.py demo OUT_FOLDER

A ramp is a list of colours from dark to light. A shape gets its middle colour, its light edge at the upper left and its shadow at the
lower right from the same ramp, so everything has one light and no colour from outside the palette."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw


def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def linear(c): c = np.asarray(c, float)[..., :3] / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def light(c):
    """Lightness, 0 black to 100 white (CIE L*)."""
    y = linear(c) @ np.array([0.2126, 0.7152, 0.0722]); return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def lab(c, is_linear=False):
    """Oklab: a colour space where equal distances look equally different. 0.02 is just seen, 0.1 is clearly another colour."""
    v = np.asarray(c, float) if is_linear else linear(c)
    m = v @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376], [0.0514459929, 0.1073969566, 0.6299787005]])
    return np.cbrt(m) @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662], [-0.0040720468, 0.4505937099, -0.8086757660]])


def see_as(c, eye):
    """What colour-blind eyes see (matrices of Machado and others, 2009, for full loss)."""
    m = {"no green": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
         "no red": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]}[eye]
    v = np.clip(np.array(m) @ linear(c), 0, 1); return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055) * 255


class Px:
    """A picture of colour names: each cell holds a hex word or nothing."""
    def __init__(self, w, h, fill=""): self.w, self.h = w, h; self.a = np.full((h, w), fill, dtype="U6")

    def mask(self, draw):
        m = Image.new("1", (self.w, self.h)); draw(ImageDraw.Draw(m)); return np.array(m)

    def put(self, m, ramp, lit=1, dark=2, at=None):
        """Base = the middle of the ramp (or step `at`); lit and dark: how many pixels wide the light edge and the shadow are."""
        k = len(ramp) // 2 if at is None else at; self.a[m] = ramp[k]
        def off(n): o = np.zeros_like(m); o[max(n, 0):self.h + min(n, 0), max(n, 0):self.w + min(n, 0)] = m[max(-n, 0):self.h - max(n, 0), max(-n, 0):self.w - max(n, 0)]; return o
        if dark and k > 0: self.a[m & ~off(-dark)] = ramp[k - 1]
        if lit and k + 1 < len(ramp): self.a[m & ~off(lit)] = ramp[k + 1]
        return m

    def poly(self, pts, ramp, lit=1, dark=2, at=None): return self.put(self.mask(lambda d: d.polygon(pts, fill=1)), ramp, lit, dark, at)
    def oval(self, x, y, rx, ry, ramp, lit=1, dark=2, at=None): return self.put(self.mask(lambda d: d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=1)), ramp, lit, dark, at)
    def box(self, x0, y0, x1, y1, ramp, lit=1, dark=2, at=None): return self.put(self.mask(lambda d: d.rectangle([x0, y0, x1, y1], fill=1)), ramp, lit, dark, at)
    def dots(self, pts, c):
        for x, y in pts: self.a[y, x] = c

    def outline(self, c):
        s = self.a != ""; n = np.zeros_like(s); n[1:] |= s[:-1]; n[:-1] |= s[1:]; n[:, 1:] |= s[:, :-1]; n[:, :-1] |= s[:, 1:]; self.a[n & ~s] = c; return self

    def image(self, _=None):
        o = np.zeros((self.h, self.w, 4), np.uint8)
        for c in np.unique(self.a):
            if c: o[self.a == c] = (*rgb(str(c)), 255)
        return Image.fromarray(o)


def trim(im): return im.crop(im.getchannel("A").getbbox())


def hero(r):
    """The night beekeeper, 48 px high: wide hat, veil behind, smoke pot in front."""
    p = Px(52, 50); far, h, s, l = r["far"], r["hero"], r["skin"], r["loud"]
    p.poly([(12, 13), (30, 13), (22, 30), (5, 41), (9, 26)], far[1:], 0, 3, at=2)                       # veil
    p.box(19, 41, 23, 47, [r["line"][0], r["world"][0], r["world"][1]], 1, 0); p.box(27, 41, 31, 47, [r["line"][0], r["world"][0], r["world"][1]], 1, 0)
    p.dots([(24, 47), (32, 47), (33, 47)], r["world"][0])
    p.poly([(20, 23), (31, 23), (35, 41), (15, 41)], far[:3], 1, 3, at=1); p.a[26:41, 27] = far[0]        # coat
    p.dots([(29, 28), (29, 32), (29, 36)], l[1])
    p.poly([(18, 25), (21, 25), (17, 34), (13, 34)], far[:3], 1, 1, at=1); p.oval(15, 35, 3, 3, h, 1, 2, at=1)
    p.poly([(29, 24), (39, 23), (39, 27), (30, 29)], far[:3], 1, 1, at=1); p.oval(41, 25, 3, 3, h, 1, 2, at=1)
    p.a[28:32, 41] = r["line"][0]; p.poly([(39, 32), (43, 32), (45, 35), (45, 39), (37, 39), (37, 35)], l, 1, 2, at=1); p.a[35:38, [39, 41, 43]] = r["line"][0]
    p.poly([(18, 22), (33, 22), (32, 25), (19, 25)], h, 0, 1, at=1)                                      # collar
    p.oval(26, 17, 7, 6, s, 0, 3, at=1); p.box(18, 13, 20, 19, [r["line"][0], r["world"][0]], 0, 0, at=1)
    p.a[16:19, 25] = r["line"][0]; p.a[16:19, 30] = r["line"][0]
    p.oval(25, 11, 17, 3, h, 1, 2, at=1); p.poly([(18, 10), (18, 6), (21, 2), (28, 2), (32, 6), (32, 10)], h, 1, 2, at=1); p.a[8:10, 18:33] = far[1]
    return trim(p.outline(r["line"][0]).image())


def foe(r):
    """A thorn beetle: points on top, one red eye."""
    p = Px(60, 42); w, e = r["world"], r["danger"]
    for x, k in ((14, -6), (24, -2), (36, 2), (46, 6)): p.poly([(x - 2, 28), (x + 3, 28), (x + k, 40)], [r["line"][0], w[0], w[1]], 1, 0)
    p.poly([(6, 31), (10, 18), (20, 9), (33, 7), (46, 14), (55, 24), (52, 31)], w[1:], 1, 5, at=1)
    for x, y, t in ((14, 15, 3), (23, 9, -8 + 9), (34, 8, 1), (45, 13, 5)): p.poly([(x - 3, y + 4), (x + 4, y + 4), (x + 1, t)], e, 1, 0, at=0)
    p.poly([(4, 24), (13, 19), (17, 27), (12, 33), (1, 34)], w[1:], 1, 2, at=1); p.box(8, 25, 10, 27, e, 0, 0, at=1)
    return trim(p.outline(r["line"][0]).image())


def pot(r, line=True):
    p = Px(24, 24); l = r["loud"]; p.oval(11, 14, 8, 6, l, 1, 3, at=1); p.box(7, 6, 15, 8, r["hero"], 1, 1, at=1); p.box(8, 9, 14, 9, l, 0, 0, at=0)
    p.dots([(7, 12), (8, 11), (8, 12)], l[2]); p.dots([(10, 14), (13, 14), (10, 15), (13, 15)], l[0]); return trim((p.outline(r["line"][0]) if line else p).image())


def hive(r):
    p = Px(28, 32); l = r["loud"]; h = r["hero"]
    for i, w in enumerate((5, 8, 10, 11, 10)): p.box(13 - w, 3 + i * 5, 13 + w, 7 + i * 5, [h[0], h[0], h[1]] if i % 2 else h, 1, 2, at=1)
    p.oval(13, 21, 3, 3, [r["line"][0], l[1]], 0, 0, at=0); p.dots([(12, 22), (13, 22), (14, 22), (13, 21)], l[1]); return trim(p.outline(r["line"][0]).image())


def block(r, noise=False, w=32, h=32):
    p = Px(w, h, r["world"][1]); a = p.a; rnd = np.random.default_rng(3); c = r["world"]
    if noise:
        for i, k in enumerate(c + [r["line"][0]]): a[rnd.random((h, w)) < 0.22] = k
    else:
        a[0], a[:, 0], a[-1], a[:, -1] = c[2], c[2], c[0], c[0]; a[2:4, 2:5] = c[2]
        for x, y in ((18, 20), (21, 20), (19, 23)): a[y, x:x + 3] = c[0]
    return p.image().convert("RGB")


def tree(p, x, base, tall, c, seed):
    """An old fruit tree as one flat shape: trunk, two boughs, round crowns."""
    rnd = np.random.default_rng(seed); t = max(2, tall // 14)
    m = p.mask(lambda d: (d.polygon([(x - t, base), (x - t // 2, base - tall // 2), (x + t // 2, base - tall // 2), (x + t + 1, base)], fill=1),
        d.line([(x, base - tall // 2), (x - tall // 4, base - tall * 3 // 4)], fill=1, width=t), d.line([(x, base - tall // 2), (x + tall // 4, base - tall * 3 // 4)], fill=1, width=t),
        [d.ellipse([x + dx - q, base - tall * 3 // 4 + dy - q * 3 // 4, x + dx + q, base - tall * 3 // 4 + dy + q * 3 // 4], fill=1)
         for dx, dy, q in ((int(rnd.integers(-tall // 3, tall // 3 + 1)), int(rnd.integers(-tall // 6, tall // 8 + 1)), int(rnd.integers(tall // 7, tall // 4))) for _ in range(7))]))
    p.a[m] = c; return m


def scene(r, who, w=500, h=230):
    """The key picture: far is pale and simple, the place to play has the contrast, the front is dark."""
    p = Px(w, h); far, line = r["far"], r["line"][0]; y, x = np.mgrid[0:h, 0:w]; floor = h - 46
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[y % 4, x % 4] / 16
    glow = np.clip(1.15 - np.hypot((x - 352) / 1.25, y - 84) / 150, 0, 1) * 2.0 + 0.1; step = np.clip((np.floor(glow * 3 + bayer * 0.9) / 3).astype(int), 0, 2)
    p.a[:] = np.array(far)[step]; p.oval(352, 72, 25, 25, [far[3], r["hero"][2]], 0, 0, at=0); p.oval(354, 74, 21, 21, r["hero"], 0, 0, at=2)
    p.oval(346, 66, 4, 3, r["hero"], 0, 0, at=1); p.oval(360, 80, 6, 4, r["hero"], 0, 0, at=1)
    hill = 128 + 13 * np.sin(x / 57 + 1) + 7 * np.sin(x / 23); p.a[(y > hill)] = far[1]
    for i, tx in enumerate(range(12, w, 43)): tree(p, tx + i * 7 % 13, 160, 48 + i * 11 % 17, far[1], i)
    ridge = 158 + 8 * np.sin(x / 41 + 4); p.a[y > ridge] = far[0]
    for i, (tx, t) in enumerate(((60, 118), (236, 104), (452, 126))): tree(p, tx, floor + 4, t, far[0], 20 + i)
    p.a[floor:, :] = r["world"][0]                                                            # ground: blocks, lit on top
    for row in range(3):
        o = (row * 23) % 40
        for i, bx in enumerate(range(-o, w, 40)):
            if (i * 7 + row * 5) % 4 or row == 0: p.box(bx + 1, floor + 3 + row * 15, bx + 37 - i % 3 * 2, floor + 15 + row * 15, r["world"][:3] if row == 0 else [line] + r["world"][:2], 1, 2, at=1)
    p.box(404, floor - 26, w, floor + 2, r["world"], 1, 3, at=1); p.box(412, floor - 19, 446, floor - 6, r["world"], 1, 2, at=1); p.box(452, floor - 19, 496, floor - 6, r["world"], 1, 2, at=1)
    def moss(x0, x1, top, seed):
        rnd = np.random.default_rng(seed); g = r["grow"]
        for mx in range(x0, min(x1, w)):
            n = 3 + int(2.4 + 2.4 * np.sin(mx / 3.1 + seed)) * (np.sin(mx / 17 + seed) > -0.45); p.a[top:top + n, mx] = g[1]; p.a[top + n - 1, mx] = g[0]; p.a[top - 1, mx] = g[2]
        for mx in rnd.integers(x0, min(x1, w) - 2, (x1 - x0) // 9): t = int(rnd.integers(2, 6)); p.a[top - t:top, mx] = g[2]; p.a[top - t, mx + (1 if t % 2 else -1)] = g[3]
    moss(0, 404, floor, 2); moss(404, w, floor - 26, 5)
    def stand(pic, px, ground):
        a = np.array(pic); m = a[..., 3] > 127; words = np.array([["%02x%02x%02x" % tuple(c[:3]) for c in row] for row in a]); s = p.a[ground - pic.height:ground, px:px + pic.width]; s[m] = words[m]
    for lx in (226, 238): p.a[0:58, lx] = line                                                 # a hanging lamp: the one warm thing
    gx, gy = 232, 74; ring = np.hypot(x - gx, y - gy); p.a[(ring < 34) & (bayer < 0.55 - ring / 62)] = r["loud"][0]; stand(hive(r), 220, 86)
    stand(who, 120, floor + 1); stand(foe(r), 318, floor + 1); stand(pot(r), 462, floor - 25); stand(pot(r), 436, floor - 25)
    top = p.mask(lambda d: (d.polygon([(0, 0), (150, 0), (96, 9), (40, 16), (14, 50), (0, 96)], fill=1), d.polygon([(w, 0), (390, 0), (436, 10), (478, 26), (490, 80), (w, 90)], fill=1),
        [d.ellipse([ex - q, ey - q * 0.7, ex + q, ey + q * 0.7], fill=1) for ex, ey, q in ((20, 10, 26), (60, 6, 20), (98, 2, 15), (6, 44, 17), (478, 12, 26), (440, 4, 17), (498, 52, 17))])); p.a[top] = line
    return p.image().convert("RGB")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    from style_page import STYLE
    r = {k: v["colours"] for k, v in STYLE["ramps"].items()}; o = sys.argv[2]; os.makedirs(o, exist_ok=True)
    for name, pic in (("hero", hero(r)), ("foe", foe(r)), ("pot", pot(r)), ("hive", hive(r)), ("scene", scene(r, hero(r)))): pic.save(f"{o}/{name}.png")
    sizes = hero(r).height, foe(r).height, pot(r).height, hive(r).height; ok = sizes == (48, 42, 17, 27); print("PASS" if ok else "FAIL", "heights", sizes); sys.exit(0 if ok else 1)
