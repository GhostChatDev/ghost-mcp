#!/usr/bin/env python3
"""Three made-up figures (mug, pear, cloud) on a loud ground, as a picture tool would give them, to prove stickers.py.

  python3 demo_stickers.py demo OUT_FOLDER       cut, outline, check, sheet.png, and two mistakes that must be found
Needs Python 3.10, numpy, Pillow, and stickers.py beside it.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from stickers import check, cut, near, outline, outside, sheet


def face(d, x, y, s, ink, asleep=False):
    for k in (-1, 1):
        if asleep:
            d.arc((x + k * s - s * .4, y - s * .4, x + k * s + s * .4, y + s * .3), 10, 170, fill=ink, width=int(s * .2))
        else:
            d.ellipse((x + k * s - s * .24, y - s * .32, x + k * s + s * .24, y + s * .32), fill=ink)
            d.ellipse((x + k * s - s * .02, y - s * .24, x + k * s + s * .14, y - s * .06), fill="white")
        d.ellipse((x + k * s * 1.75 - s * .34, y + s * .35, x + k * s * 1.75 + s * .34, y + s * .72), fill="#f28f7c")
    d.arc((x - s * .42, y - s * .15, x + s * .42, y + s * .65), 20, 160, fill=ink, width=int(s * .2))


def art(kind, g):
    """A figure on the plain ground g, 800 x 800, as a picture tool would give it."""
    im, ink, w = Image.new("RGB", (2400, 2400), g), "#2b2233", 44
    d = ImageDraw.Draw(im)
    if kind == "mug":
        for q, c in ((0, ink), (w, "#e9574a"), (180, ink), (180 + w, g)):
            d.ellipse((1430 + q, 1000 + q, 2080 - q, 1650 - q), fill=c)
        d.rounded_rectangle((480, 820, 1720, 1960), 260, fill="#e9574a", outline=ink, width=w)
        d.rounded_rectangle((560, 900, 700, 1700), 70, fill="#f58a78")
        d.ellipse((480, 690, 1720, 1010), fill="#f7ead6", outline=ink, width=w)
        d.ellipse((590, 760, 1610, 960), fill="#6b3a2a")
        for x, y, r in ((1100, 420, 120), (760, 520, 70)):
            d.polygon([(x - r * 2, y - r * .1), (x, y + r * 2), (x + r * 2, y - r * .1), (x, y - r * .6)], fill="#ffb3a6")
            for k in (-1, 1):
                d.ellipse((x + k * r - r * 1.12, y - r * 1.3, x + k * r + r * 1.12, y + r * .7), fill="#ffb3a6")
        face(d, 1100, 1400, 190, ink)
    if kind == "pear":
        for grow, c in ((w, ink), (0, "#a9c94c")):
            d.ellipse((520 - grow, 960 - grow, 1880 + grow, 2180 + grow), fill=c)
            d.ellipse((800 - grow, 420 - grow, 1600 + grow, 1300 + grow), fill=c)
            d.polygon([(800 - grow, 900), (1600 + grow, 900), (1850 + grow, 1400), (550 - grow, 1400)], fill=c)
        d.ellipse((640, 1180, 860, 1720), fill="#c6e06f")
        d.line((1200, 460, 1240, 170), fill=ink, width=90)
        d.ellipse((1230, 150, 1800, 400), fill="#4f9a5b", outline=ink, width=w)
        face(d, 1200, 1330, 170, ink)
        for x, y in ((1560, 1650), (1640, 1590), (1700, 1700), (1610, 1760), (1520, 1850), (1660, 1850), (1570, 1950)):
            d.ellipse((x, y, x + 26, y + 26), fill="#7d9a30")
    if kind == "cloud":
        parts = ((820, 1300, 420), (1250, 1050, 520), (1680, 1320, 400), (1240, 1420, 430))
        for grow, c in ((w, ink), (0, "#cfe3fb")):
            for x, y, r in parts:
                d.ellipse((x - r - grow, y - r - grow, x + r + grow, y + r + grow), fill=c)
        d.ellipse((980, 640, 1420, 960), fill="#eaf4ff")
        face(d, 1240, 1300, 180, ink, True)
        for x, y, s in ((1720, 640, 200), (1990, 370, 140)):
            d.line((x, y, x + s, y, x, y + s, x + s, y + s), fill=ink, width=int(s * .36), joint="curve")
    return im.resize((800, 800), Image.LANCZOS)


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    ok, files = True, []
    for kind, g in (("mug", "#00c060"), ("pear", "#ff3fb4"), ("cloud", "#00c060")):
        art(kind, g).save(out / f"{kind}-0-picture.png")
        c = cut(art(kind, g))
        c.save(out / f"{kind}-1-cut.png")
        outline(c).save(out / f"{kind}.png")
        files.append(out / f"{kind}.png")
        ok &= check(c, kind + " cut") & check(Image.open(files[-1]), kind + " sticker")
    print("two mistakes on purpose, must say BAD")
    m = np.asarray(art("mug", "#ffffff")).copy()
    rim = np.dstack([m, (~near(outside(m.min(2) > 252), 0)) * 255]).astype(np.uint8)
    ok &= not check(Image.fromarray(rim, "RGBA"), "careless cut from white")
    ok &= not check(Image.open(files[1]).crop((60, 0, 512, 452)), "cut off at the side")
    sheet(files, out / "sheet.png")
    print("good" if ok else "BAD", "- look at", out / "sheet.png")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    sys.exit(demo(Path(sys.argv[2])))
