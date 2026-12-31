#!/usr/bin/env python3
"""Paints figures from recipe files.
  python3 paint_figure.py OUT                          both example recipes, every pose, and example.png
  python3 paint_figure.py OUT my.txt [more.txt] --px 560
Each recipe gets OUT/<name>_<pose>.png (see-through background). The paint is made once, on the standing figure."""
import argparse, copy, os, sys, time
import numpy as np
from PIL import Image, ImageDraw
import body, brush, recipe, render

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = [os.path.join(HERE, "recipes", n) for n in ("lantern_keeper.txt", "baker.txt")]
MOVES = ("windup", "hit", "settle")
DAY, NIGHT = (196, 214, 226), (27, 29, 58)


class Figure:
    def __init__(self, path):
        self.r = recipe.read(path)
        self.name = self.r["name"]
        self.poses = {"stand": {}, **self.r["poses"]}
        parts, joints = body.build(self.r, {})
        self.flats = brush.paint(parts, self.r, (joints.head_R, joints.head))
        self.rest = parts
        self.head = (joints.head_R, joints.head)
        self.faces = {"calm": self.flats}

    def parts(self, pose):
        return body.build(self.r, self.poses[pose])[0]

    def draw(self, pose, px, **kw):
        p = self.poses[pose]
        kw.setdefault("view", p.get("view", 28))
        return render.draw(self.parts(pose), self.wearing(p.get("face", "calm")), px, **kw)

    def wearing(self, mood):
        """The paint with another face on it; everything else is the same paint."""
        if mood not in self.faces:
            out = []
            for part, f in zip(self.rest, self.flats):
                if part.name == "head":
                    g = copy.copy(f); g.col = f.unfaced.copy()
                    brush.face(g, self.r, self.head, mood); f = g
                out.append(f)
            self.faces[mood] = out
        return self.faces[mood]


def picture(res):
    return Image.fromarray((res["rgba"] * 255 + .5).astype(np.uint8), "RGBA")


def on_colour(im, colour, pad=10):
    bg = Image.new("RGB", (im.width + pad * 2, im.height + pad * 2), colour)
    bg.paste(im, (pad, pad), im)
    return bg


def sheet(figures, big, small=150):
    """One row per figure: every pose large, then every pose at game size on a day and a night colour."""
    rows = []
    for fig, shots in zip(figures, big):
        cells = [picture(s) for s in shots.values()]
        tiny = [picture(fig.draw(n, small)) for n in shots]
        tw, th = sum(t.width for t in tiny), max(t.height for t in tiny)
        h = max(c.height for c in cells)
        row = Image.new("RGB", (sum(c.width for c in cells) + tw, max(h, th * 2) + 24), (170, 164, 160))
        d = ImageDraw.Draw(row)
        x = 0
        for n, c in zip(shots, cells):
            row.paste(c, (x, 24 + h - c.height), c)
            d.text((x + 6, 6), f"{fig.name} / {n}", fill=(30, 22, 40))
            x += c.width
        for k, colour in enumerate((DAY, NIGHT)):
            y = 24 + k * (row.height - 24) // 2
            d.rectangle((x, y, row.width, y + (row.height - 24) // 2), fill=colour)
            tx = x
            for t in tiny:
                row.paste(t, (tx, y + (row.height - 24) // 2 - t.height - 8), t)
                tx += t.width
        rows.append(row)
    out = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), (170, 164, 160))
    y = 0
    for r in rows:
        out.paste(r, (0, y)); y += r.height
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out"); ap.add_argument("recipes", nargs="*")
    ap.add_argument("--px", type=int, default=520, help="pixels from sole to crown (default 520)")
    ap.add_argument("--pose", help="only this pose")
    a = ap.parse_args()
    if not 60 <= a.px <= 900:
        sys.exit("--px must be 60 to 900")
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    figures, big = [], []
    for path in a.recipes or EXAMPLES:
        fig = Figure(path)
        names = [a.pose] if a.pose else [n for n in fig.poses if n not in MOVES]   # a move's poses are for the bake
        if a.pose and a.pose not in fig.poses:
            sys.exit(f"{fig.name} has no pose '{a.pose}'; it has: {', '.join(fig.poses)}")
        shots = {n: fig.draw(n, a.px) for n in names}
        for n, s in shots.items():
            picture(s).save(os.path.join(a.out, f"{fig.name}_{n}.png"))
        figures.append(fig); big.append(shots)
        print(f"{fig.name}: {len(names)} pose(s), {time.time() - t:.0f} s")
    page = sheet(figures, big).quantize(256, Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)    # a third of the bytes
    page.save(os.path.join(a.out, "example.png"), optimize=True)
    print(f"wrote {a.out}/example.png in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
