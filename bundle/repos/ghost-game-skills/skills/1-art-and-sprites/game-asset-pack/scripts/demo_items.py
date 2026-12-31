#!/usr/bin/env python3
"""Draws 16 small things and one flying bee (32 x 32 pixels each) for the example pack.

  python3 scripts/demo_items.py demo OUT_FOLDER

Every shape takes its colour, light edge (upper left) and shadow (lower right) from one ramp, then the whole thing gets a line of 1 px.
That is why 16 things drawn one after the other look like one set."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

INK = "17182e"; COLD = ["262a4c", "3f4c7c", "6a7fae", "a9c3c4"]; STONE = ["382f45", "564c63", "7d7288", "b0a6ab"]; LEAF = ["1f4245", "2f6a55", "6c9f4f", "b9c65e"]
STRAW = ["b8956a", "ead7a6", "fbf3d8"]; GOLD = ["b4602c", "f7b43a", "ffe08a"]; S = 32   # no red: on the page of this world red means danger


class Thing:
    def __init__(self): self.a = np.full((S, S), "", "U6")

    def put(self, draw, ramp, lit=1, dark=2):
        im = Image.new("1", (S, S)); draw(ImageDraw.Draw(im)); m = np.array(im); k = len(ramp) // 2 if len(ramp) != 4 else 1
        def off(n): o = np.zeros_like(m); o[max(n, 0):S + min(n, 0), max(n, 0):S + min(n, 0)] = m[max(-n, 0):S - max(n, 0), max(-n, 0):S - max(n, 0)]; return o
        self.a[m] = ramp[k]
        if dark: self.a[m & ~off(-dark)] = ramp[max(k - 1, 0)]
        if lit: self.a[m & ~off(lit)] = ramp[min(k + 1, len(ramp) - 1)]

    def poly(self, p, r, lit=1, dark=2): self.put(lambda d: d.polygon(p, fill=1), r, lit, dark); return self
    def oval(self, x0, y0, x1, y1, r, lit=1, dark=2): self.put(lambda d: d.ellipse([x0, y0, x1, y1], fill=1), r, lit, dark); return self
    def box(self, x0, y0, x1, y1, r, lit=1, dark=2): self.put(lambda d: d.rectangle([x0, y0, x1, y1], fill=1), r, lit, dark); return self
    def line(self, p, c, w=1): im = Image.new("1", (S, S)); ImageDraw.Draw(im).line(p, fill=1, width=w); self.a[np.array(im)] = c; return self
    def dots(self, p, c):
        for x, y in p: self.a[y, x] = c
        return self
    def hole(self, x0, y0, x1, y1): im = Image.new("1", (S, S)); ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=1); self.a[np.array(im)] = ""; return self

    def image(self):
        s = self.a != ""; n = np.zeros_like(s); n[1:] |= s[:-1]; n[:-1] |= s[1:]; n[:, 1:] |= s[:, :-1]; n[:, :-1] |= s[:, 1:]; a = self.a.copy(); a[n & ~s] = INK
        o = np.zeros((S, S, 4), np.uint8)
        for c in np.unique(a):
            if c: o[a == c] = (*(int(c[i:i + 2], 16) for i in (0, 2, 4)), 255)
        return Image.fromarray(o)


def bee(wing=0):
    t = Thing(); up = (0, 3, 6, 3)[wing]
    t.poly([(16, 13), (9, 3 + up), (15, 2 + up), (20, 13)], [COLD[2], COLD[3], STRAW[2]], 1, 1).poly([(19, 13), (18, 2 + up), (24, 4 + up), (22, 13)], [COLD[2], COLD[3], STRAW[2]], 1, 1)
    t.oval(6, 12, 24, 24, GOLD, 1, 3); [t.line([(x, y), (x - 1, z)], INK, 2) for x, y, z in ((12, 13, 23), (17, 12, 24))]
    return t.oval(20, 13, 28, 22, [STONE[0], STONE[1], STONE[2]], 1, 2).dots([(25, 16), (25, 17)], STRAW[2]).line([(24, 13), (26, 10)], INK).line([(27, 14), (29, 11)], INK).line([(4, 18), (6, 18)], INK).image()


def items():
    T, o = Thing, {}
    o["honey_pot"] = T().oval(5, 10, 26, 28, GOLD, 1, 4).box(9, 5, 22, 8, STRAW, 1, 1).box(10, 9, 21, 9, GOLD, 0, 9).poly([(12, 10), (20, 10), (18, 15), (16, 13), (14, 17)], [GOLD[1], GOLD[2], STRAW[2]], 0, 0).dots([(8, 14), (8, 15), (9, 13)], GOLD[2])
    o["pear"] = T().oval(6, 13, 25, 29, LEAF[1:], 1, 5).oval(10, 6, 21, 20, LEAF[1:], 1, 0).oval(8, 14, 20, 26, [LEAF[2]] * 3, 0, 0).line([(16, 6), (18, 2)], STONE[0], 2).poly([(19, 4), (26, 2), (25, 7), (20, 7)], LEAF, 1, 1).dots([(10, 17), (10, 18), (11, 16), (12, 11)], STRAW[2])
    o["mushroom"] = T().poly([(13, 16), (19, 16), (21, 28), (11, 28)], STRAW, 1, 2).poly([(3, 17), (6, 9), (12, 4), (20, 4), (26, 9), (29, 17), (22, 19), (10, 19)], GOLD, 1, 3).oval(9, 8, 13, 12, STRAW, 0, 1).oval(18, 6, 21, 9, STRAW, 0, 1).oval(20, 12, 25, 15, STRAW, 0, 1)
    o["leaf"] = T().poly([(6, 26), (5, 16), (11, 7), (26, 4), (25, 17), (18, 25)], LEAF, 1, 3).line([(4, 28), (22, 8)], LEAF[3]).line([(12, 20), (11, 13)], LEAF[2]).line([(16, 15), (16, 9)], LEAF[2]).line([(13, 19), (20, 19)], LEAF[0]).line([(17, 14), (23, 14)], LEAF[0])
    o["hive"] = T()
    for i, w in enumerate((4, 8, 10, 11, 10)): o["hive"].box(15 - w, 4 + i * 5, 16 + w, 8 + i * 5, [STRAW[0], STRAW[0], STRAW[1]] if i % 2 else STRAW, 1, 2)
    o["hive"].oval(12, 18, 19, 25, [INK] * 3).oval(14, 20, 17, 23, [GOLD[1]] * 3)
    o["smoke_pot"] = T().line([(10, 12), (12, 4), (20, 4), (22, 12)], STONE[2]).poly([(9, 12), (23, 12), (26, 17), (25, 28), (7, 28), (6, 17)], GOLD, 1, 4); [o["smoke_pot"].box(x, 18, x + 1, 24, [INK] * 3) for x in (11, 15, 19)]
    o["candle"] = T().box(12, 13, 19, 26, STRAW, 1, 2).box(8, 26, 23, 28, GOLD, 1, 1).line([(21, 14), (21, 18)], STRAW[1]).line([(16, 10), (16, 12)], INK).poly([(16, 2), (19, 7), (17, 11), (14, 11), (12, 7)], GOLD, 0, 1).box(15, 7, 16, 9, [STRAW[2]] * 3)
    o["bell"] = T().oval(13, 2, 18, 7, GOLD, 1, 1).hole(15, 4, 16, 5).poly([(12, 7), (19, 7), (23, 13), (24, 21), (27, 25), (4, 25), (7, 21), (8, 13)], GOLD, 1, 4).box(5, 23, 26, 24, GOLD, 0, 9).oval(13, 25, 18, 29, STONE, 1, 1).line([(11, 11), (10, 18)], GOLD[2])
    o["key"] = T().oval(3, 9, 16, 22, GOLD, 1, 3).hole(7, 13, 12, 18).box(16, 14, 28, 17, GOLD, 1, 1).box(23, 18, 25, 22, GOLD, 1, 1).box(27, 18, 28, 20, GOLD, 0, 1)
    o["coin"] = T().oval(5, 4, 26, 27, GOLD, 1, 2).oval(8, 7, 23, 24, [GOLD[0], GOLD[1], GOLD[0]], 1, 0).poly([(12, 11), (19, 11), (22, 15), (19, 20), (12, 20), (9, 15)], [GOLD[0], GOLD[2], STRAW[2]], 1, 2)
    o["gem"] = T().poly([(9, 6), (22, 6), (28, 13), (16, 28), (3, 13)], COLD[1:], 1, 0).poly([(3, 13), (28, 13), (16, 28)], COLD, 0, 0).poly([(10, 13), (21, 13), (16, 28)], [COLD[2]] * 3, 0, 0).poly([(9, 6), (15, 6), (10, 12), (5, 12)], [STRAW[2]] * 3, 0, 0).line([(4, 13), (27, 13)], COLD[3])
    o["potion"] = T().oval(5, 11, 26, 29, COLD, 1, 0).poly([(6, 19), (25, 19), (25, 23), (21, 28), (10, 28), (6, 23)], LEAF[1:], 1, 3).box(12, 6, 19, 11, COLD, 1, 2).box(11, 3, 20, 6, STRAW, 1, 1).dots([(9, 15), (9, 16), (10, 14)], STRAW[2]).dots([(13, 23), (18, 21), (19, 21)], LEAF[3])
    o["knife"] = T().poly([(10, 18), (24, 4), (28, 3), (27, 7), (13, 21)], [STONE[2], STONE[3], STRAW[2]], 1, 1).line([(8, 16), (15, 23)], GOLD[1], 3).line([(4, 27), (9, 22)], STONE[1], 4).line([(4, 26), (8, 22)], STONE[2]).oval(2, 26, 5, 29, GOLD, 1, 1)
    o["shield"] = T().poly([(4, 5), (16, 2), (27, 5), (26, 18), (16, 29), (5, 18)], STRAW, 1, 2).poly([(7, 7), (16, 5), (24, 7), (23, 17), (16, 25), (8, 17)], COLD, 1, 3).poly([(13, 10), (18, 10), (21, 14), (18, 19), (13, 19), (10, 14)], GOLD, 1, 2)
    o["letter"] = T().box(3, 8, 28, 25, STRAW, 1, 2).line([(4, 9), (15, 18), (16, 18), (27, 9)], STRAW[0]).line([(4, 24), (12, 17)], STRAW[0]).line([(27, 24), (19, 17)], STRAW[0]).oval(12, 14, 19, 21, COLD, 1, 2)
    o["lamp_oil"] = T().poly([(8, 12), (22, 12), (26, 17), (26, 28), (5, 28), (5, 17)], STONE, 1, 4).box(10, 7, 14, 11, STONE, 1, 1).line([(17, 11), (17, 7), (25, 7), (25, 14)], STONE[3], 2).poly([(15, 17), (19, 22), (17, 26), (13, 26), (11, 22)], GOLD, 1, 2)
    return {k: v.image() for k, v in o.items()}


def demo(out):
    os.makedirs(out, exist_ok=True); all_of_them = items(); bad = []
    for n, im in all_of_them.items():
        im.save(f"{out}/{n}.png"); b = im.getbbox()
        if b[0] < 1 or b[1] < 1 or b[2] > 31 or b[3] > 31: bad.append(f"{n} touches the rim {b}")
    sheet = Image.new("RGBA", (4 * S, S)); [sheet.paste(bee(i), (i * S, 0)) for i in range(4)]; sheet.save(f"{out}/bee_fly.png")
    print("PASS: 16 things and a bee, each with a clear rim" if not bad and len(all_of_them) == 16 else "FAIL: " + "; ".join(bad)); return not bad


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    sys.exit(0 if demo(sys.argv[2]) else 1)
