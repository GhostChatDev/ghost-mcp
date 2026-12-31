#!/usr/bin/env python3
"""Patterns that repeat exactly: drawn by code, or your own cut-out pictures thrown over a ground colour.

  python3 pattern.py demo OUT_FOLDER                        four patterns, each checked with seam.py
  python3 pattern.py make garden|fans|party out.png [size] [seed]
  python3 pattern.py own "#16413c" out.png [size] [seed] a.png b.png c.png ...
"own": see-through PNG files, the most important first: it comes biggest, the last ones small and often.
Needs Python 3.10, numpy, Pillow, and seam.py beside it.
"""
import math, random, re, sys
from pathlib import Path
from PIL import Image, ImageDraw
from seam import check

SS = 3


def dot(d, x, y, a, b, c):
    d.ellipse((x - a, y - b, x + a, y + b), fill=c)


def leaf(d, x, y, turn, long, wide, c, vein):
    pts = []
    for side in (1, -1):
        for i in range(21):
            t = i / 20 if side == 1 else 1 - i / 20
            pts.append((long * t, side * wide * math.sin(math.pi * t ** 0.8)))
    co, si = math.cos(turn), math.sin(turn)
    P = lambda a, b: (x + a * co - b * si, y + a * si + b * co)
    d.polygon([P(*p) for p in pts], fill=c)
    d.line((P(0, 0), P(long * 0.86, 0)), fill=vein, width=max(2, int(wide * 0.12)))


def motif(kind, r, rnd, pal):
    """One thing on a see-through ground, r = half its size in pixels."""
    im = Image.new("RGBA", (int(r * 2.4), int(r * 2.4)))
    d, m = ImageDraw.Draw(im), r * 1.2
    if kind == "flower":
        c, dark, eye = rnd.choice(pal["flowers"])
        n = 6
        for k in range(n):
            t = 2 * math.pi * k / n
            dot(d, m + math.cos(t) * r * 0.56, m + math.sin(t) * r * 0.56, r * 0.4, r * 0.4, c)
        for k in range(n):
            t = 2 * math.pi * k / n
            d.line((m + math.cos(t) * r * 0.3, m + math.sin(t) * r * 0.3, m + math.cos(t) * r * 0.68, m + math.sin(t) * r * 0.68), fill=dark, width=max(2, int(r * 0.05)))
        dot(d, m, m, r * 0.27, r * 0.27, eye)
        for k in range(8):
            dot(d, m + math.cos(k * math.pi / 4) * r * 0.17, m + math.sin(k * math.pi / 4) * r * 0.17, r * 0.035, r * 0.035, dark)
    elif kind == "lemon":
        leaf(d, m + r * 0.12, m - r * 0.5, -0.6, r * 0.95, r * 0.25, pal["leaf"][0], pal["vein"])
        leaf(d, m - r * 0.1, m - r * 0.5, math.pi + 0.5, r * 0.8, r * 0.22, pal["leaf"][1], pal["vein"])
        dot(d, m, m + r * 0.12, r * 0.56, r * 0.68, pal["fruit"][0])
        dot(d, m, m + r * 0.78, r * 0.15, r * 0.15, pal["fruit"][0])
        dot(d, m - r * 0.1, m + r * 0.05, r * 0.4, r * 0.52, pal["fruit"][1])
        for _ in range(9):
            dot(d, m + rnd.uniform(-0.3, 0.2) * r, m + rnd.uniform(-0.3, 0.45) * r, r * 0.025, r * 0.025, pal["fruit"][0])
    elif kind == "sprig":
        d.line((m - r, m, m + r * 0.75, m), fill=pal["leaf"][1], width=max(2, int(r * 0.07)))
        c = rnd.choice(pal["leaf"])
        for k in range(4):
            for s in (-1, 1):
                leaf(d, m - r * 0.8 + k * r * 0.42, m, s * 0.95, r * 0.55, r * 0.14, c, pal["vein"])
        leaf(d, m + r * 0.6, m, 0, r * 0.5, r * 0.14, c, pal["vein"])
    elif kind == "berries":
        for k, (a, b) in enumerate(((-0.45, 0.3), (0.1, 0.5), (0.45, 0.05))):
            d.line((m - r * 0.1, m - r * 0.75, m + a * r, m + b * r), fill=pal["leaf"][1], width=max(2, int(r * 0.08)))
        for a, b in ((-0.45, 0.3), (0.1, 0.5), (0.45, 0.05)):
            dot(d, m + a * r, m + b * r, r * 0.3, r * 0.3, pal["berry"][0])
            dot(d, m + a * r - r * 0.09, m + b * r - r * 0.09, r * 0.08, r * 0.08, pal["berry"][1])
    elif kind == "bit":
        c, k = rnd.choice(pal["bits"]), rnd.randrange(4)
        lw = int(r * 0.42)
        if k == 0:
            d.rounded_rectangle((m - r, m - r * 0.26, m + r, m + r * 0.26), r * 0.26, fill=c)
        elif k == 1:
            d.arc((m - r * 0.8, m - r * 0.8, m + r * 0.8, m + r * 0.8), 200, 380, fill=c, width=lw)
        elif k == 2:
            d.polygon([(m + r * 0.8 * math.cos(t), m + r * 0.8 * math.sin(t)) for t in (-math.pi / 2, math.pi / 6, math.pi * 5 / 6)], fill=c)
        else:
            d.ellipse((m - r * 0.6, m - r * 0.6, m + r * 0.6, m + r * 0.6), outline=c, width=int(r * 0.3))
    return im


GARDEN = {"ground": "#16413c", "flowers": [("#fbeedd", "#e2b79a", "#f2b134"), ("#f08a6c", "#b94f3d", "#fbe3b1")], "fruit": ("#f0b323", "#f8cb4c"),
          "leaf": ("#5fa777", "#3f8562"), "vein": "#2b6650", "berry": ("#d9482f", "#fbc4b0"), "bits": ["#e9c46a"]}
PARTY = {"ground": "#fff4e4", "bits": ["#ef5b4c", "#f6b332", "#2a9d8f", "#264a73", "#f49ab0"]}


def scatter(size, seed, pal, plan, own=()):
    """Things thrown on a ring-shaped floor: what leaves on the right comes in on the left, so it repeats exactly."""
    rnd, S = random.Random(seed), size * SS
    im, placed = Image.new("RGB", (S, S), pal["ground"]), []
    for kind, r0, gap, count in plan:
        r = r0 * size * SS
        for _ in range(count):
            best = None
            for _ in range(240):  # of many places take the one with the most room
                x, y = rnd.random() * S, rnd.random() * S
                room = min((math.hypot(*(min(abs(a), S - abs(a)) for a in (x - px, y - py))) - pr for px, py, pr in placed), default=S)
                if best is None or room > best[0]:
                    best = (room, x, y)
            room, x, y = best
            if room < r * gap:
                break
            placed.append((x, y, r))
            m = own[kind].copy() if own else motif(kind, r, rnd, pal)
            if own:
                m.thumbnail((int(r * 2), int(r * 2)), Image.LANCZOS)
            m = m.rotate(rnd.uniform(-35, 35) if own or kind == "lemon" else rnd.random() * 360, Image.BICUBIC, expand=True)
            for dx in (-S, 0, S):
                for dy in (-S, 0, S):
                    im.paste(m, (int(x - m.width / 2) + dx, int(y - m.height / 2) + dy), m)
    return im


def fans(size, seed):
    """Rows of half circles, every second row moved by half: a whole number of them fits into the tile."""
    rnd, S, n = random.Random(seed), size * SS, 6
    w, h = S / n, S / (n * 2)
    im = Image.new("RGB", (S, S), "#f7efe0")
    d = ImageDraw.Draw(im)
    pals = [("#1f5f6b", "#f7efe0"), ("#2f8f8b", "#f7efe0"), ("#f7efe0", "#1f5f6b"), ("#e8a33d", "#f7efe0"), ("#d8613c", "#f7efe0")]
    pick = {(i, j): rnd.choices(pals, (4, 4, 3, 2, 1))[0] for i in range(n) for j in range(n * 2)}
    for j in range(-1, n * 2 + 3):
        for i in range(-1, n + 1):
            x, y = (i + 0.5 * (j % 2) + 0.5) * w, j * h
            a, b = pick[i % n, j % (n * 2)]
            for k in range(7):
                q = (1 - k / 7) * w / 2 * 0.985
                dot(d, x, y, q, q, a if k % 2 == 0 else b)
    return im


def make(kind, size, seed):
    if kind == "garden":
        im = scatter(size, seed, GARDEN, [("lemon", 0.12, 0.92, 5), ("flower", 0.09, 0.9, 7), ("sprig", 0.075, 0.85, 14), ("berries", 0.045, 0.85, 14), ("bit", 0.012, 1.3, 60)])
    elif kind == "party":
        im = scatter(size, seed, PARTY, [("bit", 0.034, 1.25, 60), ("bit", 0.02, 1.35, 90), ("bit", 0.011, 1.5, 120)])
    else:
        im = fans(size, seed)
    return im.resize((size, size), Image.BOX)  # BOX looks at no neighbour outside the tile, so the edge stays true


def own(ground, files, size, seed):
    pics = []
    for f in files:
        p = Image.open(f).convert("RGBA")
        if not p.getchannel("A").getbbox():
            sys.exit(f"{f} is empty: nothing to throw")
        if p.getextrema()[3][0] > 0:
            sys.exit(f"{f} has no see-through ground: cut it out first")
        pics.append(p.crop(p.getchannel("A").getbbox()))
    n = len(pics)
    plan = [(i, 0.13 - 0.085 * i / max(1, n - 1), 1.0, 5 + 3 * i) for i in range(n)]
    plan += [(n - 1, 0.03, 1.15, 24)]
    return scatter(size, seed, {"ground": ground}, plan, pics).resize((size, size), Image.BOX)


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    ok, rnd = True, random.Random(1)
    for i, kind in enumerate(("berries", "flower", "sprig")):  # stand for pictures of your own
        motif(kind, 300, rnd, GARDEN).save(out / f"own-{i}.png")
    for kind, seed in (("garden", 5), ("fans", 3), ("party", 2), ("own", 4)):
        im = make(kind, 900, seed) if kind != "own" else own("#f6d9cf", [out / f"own-{i}.png" for i in range(3)], 900, seed)
        im.save(out / f"{kind}.png")
        print(kind)
        ok &= check(im, out / f"{kind}-proof.png")
    print("good" if ok else "BAD", "- look at the proof pictures in", out)
    return 0 if ok else 1


def main(a):
    if len(a) == 2 and a[0] == "demo":
        return demo(Path(a[1]))
    if len(a) < 3 or a[0] not in ("make", "own") or a[0] == "make" and a[1] not in ("garden", "fans", "party"):
        print(__doc__)
        return 2
    numbers = [int(q) for q in a[3:5] if q.isdigit()]
    files = a[3 + len(numbers):]
    if a[0] == "own" and not files:
        sys.exit("name the new file first, then your cut-out pictures: own \"#16413c\" out.png 1024 1 a.png b.png")
    apart(a[2], *files)
    size, seed = (numbers + [1024, 1][len(numbers):])[:2]
    im = make(a[1], size, seed) if a[0] == "make" else own(a[1], files, size, seed)
    im.save(a[2])
    print("saved", a[2], im.size)
    return 0 if check(im) else 1


def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "JSONDecodeError": f"the plan is not proper JSON: {e}"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)


def apart(out, *read):
    if any(Path(out).resolve() == Path(r).resolve() for r in read): sys.exit(f"{out} is the original: give the new file another name. Nothing was written.")


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
