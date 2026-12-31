#!/usr/bin/env python3
"""The small marker drawings of the storyboard. storyboard.py and animatic.py use this file.

  python3 sketch.py demo OUT_FOLDER      all drawings that a plan can name: words.png

In a plan, "draw" is a list, back to front: a word alone, or a word with [x, y, size] (0 to 1):
  street room hills sea cloth "from above" table rain needle
  person animal umbrella bin lamp door phone cup box house tree sun cloud drop boat text
  person also takes "back", "accent", "glasses": true, "look": "left", "hold": [x, y]; umbrella: "turn", "broken", "closed", "front"; cloud: "dark"
or use "picture": "file.png" to put a picture of yours into the frame.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

INK, PAPER = (38, 35, 40), (249, 246, 239)
G1, G2, G3, G4 = (232, 227, 218), (207, 201, 192), (165, 159, 153), (108, 103, 104)
SS = 2


def font(size, weight="medium"):
    bold = weight == "bold"
    for n in (["Inter-SemiBold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"] if bold else ["Inter-Medium.otf", "DejaVuSans.ttf", "Arial.ttf"]):
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


class Pen:
    """Draws in parts of the frame (0 to 1) with a line that shakes a little, like a hand."""

    def __init__(self, w, h, accent, rnd):
        self.w, self.h, self.rnd, self.accent = w * SS, h * SS, rnd, accent
        self.img = Image.new("RGB", (self.w, self.h), PAPER)
        self.d, self.k = ImageDraw.Draw(self.img), min(self.w, self.h)
        self.lw = max(3, round(self.k * 0.008))

    def line(self, pts, colour=INK, wide=1.0, close=False):
        pts = list(pts) + ([pts[0]] if close else [])
        out = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            n = max(1, int(math.dist((x1, y1), (x2, y2)) / (self.k * .05)))
            for i in range(n):
                j = self.k * 0.0022
                out.append((x1 + (x2 - x1) * i / n + self.rnd.uniform(-j, j), y1 + (y2 - y1) * i / n + self.rnd.uniform(-j, j)))
        out.append(pts[-1])
        self.d.line(out, fill=colour, width=max(2, round(self.lw * wide)), joint="curve")

    def shape(self, pts, fill, edge=INK, wide=1.0):
        self.d.polygon(pts, fill=fill)
        if edge:
            self.line(pts, edge, wide, close=True)

    def oval(self, cx, cy, rx, ry, fill, edge=INK, wide=1.0):
        self.shape([(cx + rx * math.cos(a / 24 * math.tau), cy + ry * math.sin(a / 24 * math.tau)) for a in range(24)], fill, edge, wide)

    def rect(self, x1, y1, x2, y2, fill, edge=INK, wide=1.0):
        self.shape([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], fill, edge, wide)


def place(p, name):
    w, h, k, r = p.w, p.h, p.k, p.rnd
    if name == "street":
        p.rect(0, 0, w, h, G1, None)
        x = -w * .05
        while x < w:
            bw, top = w * r.uniform(.13, .2), h * r.uniform(.02, .26)
            p.shape([(x, h * .7), (x, top + h * .06), (x + bw / 2, top), (x + bw, top + h * .06), (x + bw, h * .7)], G2, G3, .7)
            for i in range(3):
                for j in range(2): p.rect(x + bw * (.2 + .4 * j), h * (.3 + .13 * i), x + bw * (.38 + .4 * j), h * (.37 + .13 * i), G1, G3, .5)
            x += bw
        p.rect(-9, h * .7, w + 9, h + 9, PAPER, G4)
        for _ in range(7):
            x, y = r.uniform(0, w), r.uniform(h * .76, h * .97)
            p.line([(x, y), (x + w * .09, y)], G2, .8)
    elif name == "room":
        p.rect(0, 0, w, h, G2, None)
        for i in range(1, 7): p.line([(w * i / 7, 0), (w * i / 7, h * .8)], (198, 192, 183), .8)
        p.rect(-9, h * .8, w + 9, h + 9, G3, G4)
    elif name == "hills":
        p.rect(0, 0, w, h, G1, None)
        for base, c in ((.55, G2), (.72, G3), (.88, G4)):
            a, b = r.uniform(0, 6), r.uniform(1.2, 2.4)
            p.shape([(0, h)] + [(w * i / 30, h * (base + .07 * math.sin(a + b * i / 7))) for i in range(31)] + [(w, h)], c, None)
    elif name == "sea":
        p.rect(0, 0, w, h, G1, None)
        p.rect(0, h * .55, w, h, G2, None)
        for i in range(16):
            x, y = r.uniform(0, w), h * (.58 + .4 * (i / 16) ** 1.3)
            p.line([(x, y), (x + w * .06, y - h * .012), (x + w * .12, y)], G4, .6)
        p.line([(0, h * .55), (w, h * .55)], G4)
    elif name == "table": p.rect(-9, h * .72, w + 9, h + 9, G3)
    elif name == "rain":
        for _ in range(46):
            x, y, n = r.uniform(0, w * 1.1), r.uniform(-.1, .95) * h, r.uniform(.05, .11) * h
            p.line([(x, y), (x - n * .3, y + n)], G4, .5)
    elif name == "cloth":
        p.rect(0, 0, w, h, p.accent, None)
        for i in range(7):
            y = h * (i + .3) / 6
            p.line([(0, y + h * .1), (w * .5, y), (w, y - h * .14)], (120, 92, 30), .5)
        p.shape([(w * .1, h * .8), (w * .55, h * .62), (w * .5, h * .7), (w * .14, h * .88)], INK, None)
    elif name == "needle":
        p.line([(w * .56, h * .76), (w * .8, h * .1)], PAPER, 3.6)
        p.line([(w * .56, h * .76), (w * .8, h * .1)], INK, 1.2)
        p.line([(w * .8, h * .1), (w * .9, h * .3), (w * .74, h * .5), (w * .52, h * .6), (w * .44, h * .68)], INK, .9)
        for i in range(4):
            x, y = w * (.18 + i * .085), h * (.83 - i * .036)
            p.line([(x, y - h * .06), (x + w * .02, y + h * .07)], PAPER, 1.6)
    elif name == "from above":
        p.rect(0, 0, w, h, G1, None)
        for i in range(-4, 12):
            for a in ([(w * i / 8, 0), (w * i / 8 + w * .3, h)], [(0, h * i / 6 + h * .1), (w, h * i / 6 - h * .1)]): p.line(a, G2, .6)
        spots = [(.12, .2), (.3, .12), (.55, .16), (.82, .18), (.2, .5), (.9, .5), (.13, .82), (.35, .76), (.62, .84), (.85, .8)]
        for x, y in spots: top_umbrella(p, x * w, y * h, k * .085, G3)
        top_umbrella(p, w * .42, h * .54, k * .125, p.accent)


def top_umbrella(p, x, y, r, fill):
    pts = [(x + r * math.cos(i * math.tau / 8 + .2), y + r * math.sin(i * math.tau / 8 + .2)) for i in range(8)]
    p.shape(pts, fill)
    p.line([z for q in pts for z in ((x, y), q)], INK, .6)


def thing(p, name, at, o):
    x, y, s = at[0] * p.w, at[1] * p.h, (at[2] if len(at) > 2 and not isinstance(at[2], str) else .4) * p.k
    d = p.d
    if name == "person":                                                 # y is where the feet are
        def q(a, b):
            return x + a * s, y - b * s
        coat = p.accent if o.get("accent") else G4
        p.shape([q(-.13, .70), q(-.07, .77), q(.07, .77), q(.13, .70), q(.17, .22), q(-.17, .22)], coat)
        for side in (-1, 1):
            p.line([q(side * .06, .22), q(side * .06, .01)], INK, 2.2)
            p.shape([q(side * .10, .72), q(side * .15, .68), q(side * .21, .46), q(side * .17, .34), q(side * .12, .36), q(side * .14, .46)], coat)
        if o.get("hold"):                                                # an arm that reaches to [x, y]
            hx, hy = o["hold"][0] * p.w, o["hold"][1] * p.h
            sx, sy = q(.10 if hx > x else -.10, .66)
            mx, my = (sx + hx) / 2, max(sy, hy) + .05 * s
            for c, k in ((INK, .10), (coat, .10 - p.lw * 1.6 / s)):
                d.line([(sx, sy), (mx, my), (hx, hy)], fill=c, width=max(2, int(k * s)), joint="curve")
            p.oval(hx, hy, .036 * s, .036 * s, PAPER)
        cx, cy = q(0, .87)
        p.oval(cx, cy, .078 * s, .098 * s, INK if o.get("back") else PAPER)
        if not o.get("back"):
            turn = {"left": -.02, "right": .02}.get(o.get("look"), 0) * s
            d.pieslice((cx - .085 * s, cy - .11 * s, cx + .085 * s, cy + .06 * s), 180, 360, fill=INK)
            for side in (-1, 1):
                d.ellipse((cx + turn + side * .03 * s - .008 * s, cy - .0 * s, cx + turn + side * .03 * s + .008 * s, cy + .02 * s), fill=INK)
                if o.get("glasses"):
                    d.ellipse((cx + turn + side * .034 * s - .028 * s, cy - .018 * s, cx + turn + side * .034 * s + .028 * s, cy + .038 * s), outline=INK, width=max(2, p.lw // 2))
            p.line([(cx + turn - .02 * s, cy + .055 * s), (cx + turn + .02 * s, cy + .055 * s)], INK, .7)
    elif name == "umbrella":
        a = math.radians(o.get("turn", 0))
        def q(u, v):
            u, v = u * s, v * s
            return x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
        if o.get("front"): top_umbrella(p, x, y, s * .52, p.accent)
        elif o.get("closed"):
            p.line([q(0, .5), q(0, -.5)], INK, 1.6)
            p.shape([q(0, -.42), q(.09, .22), q(.04, .3), q(-.04, .3), q(-.09, .22)], p.accent)
            p.line([q(0, .5), q(.05, .56), q(.1, .5)], INK, 1.8)
        else:
            p.line([q(0, -.3), q(0, .5), q(.05, .57), q(.1, .5)], INK, 1.8)
            edge = [q(-.5 + i / 4, .02 - (.06 if i % 2 else 0)) for i in range(5)]
            dome = [q(.5 * math.cos(t / 12 * math.pi), .02 - .36 * math.sin(t / 12 * math.pi)) for t in range(13)]
            p.shape(dome + edge[1:4], p.accent)
            for i in (1, 2, 3): p.line([q(0, -.34), edge[i]], INK, .7)
            if o.get("broken"): p.shape([q(.1, -.2), q(.2, -.05), q(.13, -.03)], INK, None)
    elif name == "bin": p.shape([(x - s * .42, y - s), (x + s * .42, y - s), (x + s * .32, y), (x - s * .32, y)], G4)
    elif name == "lamp":
        p.shape([(x - s * .3, y), (x + s * .3, y), (x + s * 1.1, y + s * 2.6), (x - s * 1.1, y + s * 2.6)], (243, 236, 214), None)
        p.shape([(x - 1, 0), (x + 1, 0), (x + 1, y - s * .4), (x + s * .12, y - s * .4), (x + s * .36, y), (x - s * .36, y), (x - s * .12, y - s * .4), (x - 1, y - s * .4)], INK)
        p.oval(x, y + s * .06, s * .1, s * .1, (255, 246, 200))
    elif name == "door":
        for a, c, e, f in ((.3, 1, 0, G1), (.22, .92, .42, PAPER)): p.rect(x - s * a, y - s * c, x + s * a, y - s * e, f)
    elif name in ("phone", "box"):
        r = .5 if name == "phone" else 1.2
        p.rect(x - s * r / 2, y - s / 2, x + s * r / 2, y + s / 2, p.accent if o.get("accent") else (PAPER if name == "phone" else G3))
        if name == "phone": p.rect(x - s * .2, y - s * .4, x + s * .2, y + s * .4, p.accent if not o.get("accent") else PAPER, INK, .6)
        else: p.line([(x - s * .6, y - s * .15), (x + s * .6, y - s * .15)], INK, .8)
    elif name == "cup":
        p.oval(x + s * .42, y - s * .02, s * .16, s * .2, PAPER)
        p.shape([(x - s * .4, y - s * .35), (x + s * .4, y - s * .35), (x + s * .3, y + s * .4), (x - s * .3, y + s * .4)], p.accent if o.get("accent") else PAPER)
    elif name == "house":
        p.rect(x - s * .5, y - s * .6, x + s * .5, y, G1)
        p.shape([(x - s * .62, y - s * .6), (x, y - s), (x + s * .62, y - s * .6)], p.accent if o.get("accent") else G4)
        p.rect(x - s * .1, y - s * .34, x + s * .12, y, INK, None)
    elif name == "tree":
        p.line([(x, y), (x, y - s * .5)], INK, 2.4)
        p.oval(x, y - s * .68, s * .26, s * .32, p.accent if o.get("accent") else G4)
    elif name == "sun": p.oval(x, y, s / 2, s / 2, p.accent)
    elif name == "cloud":
        ring = [(i / 32 * math.tau, 1 + .22 * abs(math.sin(i / 32 * math.tau * 3))) for i in range(33)]
        p.shape([(x + s * .5 * b * math.cos(a), y + s * .28 * b * math.sin(a)) for a, b in ring], G4 if o.get("dark") else PAPER)
    elif name == "drop":
        p.shape([(x, y - s * .55)] + [(x + s * .28 * math.cos(a / 10 * math.pi), y + s * .28 * math.sin(a / 10 * math.pi)) for a in range(-1, 12)], p.accent)
    elif name == "animal":                                               # y is where the feet are
        for a in (-.3, -.2, .2, .3):
            p.line([(x + a * s, y - s * .3), (x + a * s, y)], INK, 1.8)
        fur = p.accent if o.get("accent") else G4
        p.shape([(x + a * s, y - b * s) for a, b in ((-.36, .5), (-.52, .72), (-.42, .3), (-.3, .22), (.3, .22), (.38, .5), (.1, .54))], fur)
        p.shape([(x + a * s, y - b * s) for a, b in ((.22, .5), (.2, .86), (.3, .74), (.4, .74), (.5, .86), (.5, .62), (.6, .54), (.42, .42))], fur)
    elif name == "boat":
        p.shape([(x - s * .5, y), (x + s * .5, y), (x + s * .36, y + s * .2), (x - s * .36, y + s * .2)], INK)
        p.shape([(x, y - s * .04), (x, y - s * .75), (x + s * .4, y - s * .1)], p.accent)
    elif name == "text":
        d.multiline_text((x, y), str(at[2]), font=font(int(p.k * .095), "bold"), fill=INK, anchor="mm", align="center", spacing=p.k * .02)
    else:
        raise SystemExit(f"'{name}' cannot be drawn. Words that work are at the top of sketch.py")


def draw_shot(shot, w, h, accent, rnd):
    if shot.get("picture"):
        return ImageOps.fit(Image.open(shot["picture"]).convert("RGB"), (w, h))
    p = Pen(w, h, accent, rnd)
    for item in shot.get("draw", []):
        if isinstance(item, str):
            place(p, item)
        else:
            name = next(iter(item))
            thing(p, name, item[name], item)
    return p.img.resize((w, h), Image.LANCZOS)


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    places = ["street", "room", "hills", "sea", "cloth", "from above", "table", "rain", "needle"]
    cells = [[q] for q in places] + [["room", {q: [.5, .9 if q in ("person", "bin", "door", "house", "tree", "animal") else .5, .8 if q in ("person", "door", "house", "tree") else .4]}]
                                     for q in ("person", "umbrella", "bin", "lamp", "door", "phone", "cup", "box", "house", "tree", "sun", "boat", "cloud", "drop", "animal")]
    img = Image.new("RGB", (6 * 220 + 10, 4 * 154 + 6), PAPER)
    for i, c in enumerate(cells):
        x, y, label = 10 + i % 6 * 220, 10 + i // 6 * 154, c[-1] if isinstance(c[-1], str) else next(iter(c[-1]))
        img.paste(draw_shot({"draw": c}, 210, 118, "#e8b21e", random.Random(i)), (x, y))
        ImageDraw.Draw(img).text((x, y + 121), label, font=font(17, "bold"), fill=INK)
    img.save(out / "words.png")
    print(f"{len(cells)} drawings: words.png")
    return 0 if (out / "words.png").stat().st_size > 20000 else 1


if __name__ == "__main__":
    sys.exit(demo(Path(sys.argv[2])) if len(sys.argv) == 3 and sys.argv[1] == "demo" else __doc__)
