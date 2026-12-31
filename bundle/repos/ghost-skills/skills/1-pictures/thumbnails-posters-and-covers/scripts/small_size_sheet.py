#!/usr/bin/env python3
"""Shows thumbnails, posters or covers as small as people really see them, on one sheet.

  python3 scripts/small_size_sheet.py demo OUT_FOLDER
  python3 scripts/small_size_sheet.py A.png [B.png C.png] --out SHEET.png [--text 5,15,48,60]

Each picture gets a row: the safe edges, 320 wide, 160 wide on a light and a dark page,
160 without colour, and 160 blurred (what is left when you squint). --text is the box
around the words in percent: left, top, width, height (one box for all, or one per
picture, separated by "/"; "-" for a picture without words). make_cover.py prints it.
With --text it measures contrast (3 or more is needed for big letters, 4.5 is better)
and the height of the smallest line at 160 wide (9 pixels or more), and ends with 1 if
one is too low. It is a help for the eye, not a judge of beauty.
Needs Python 3.10+, numpy, Pillow 10.1+. No network."""
import argparse, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_cover import egg, font, make  # noqa: E402

INK, SOFT, PAPER = (28, 30, 34), (105, 110, 118), (236, 238, 240)


def light(a):
    """How bright each pixel is for the eye, 0 to 1."""
    a = np.asarray(a, float) / 255
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    return a @ np.array([.2126, .7152, .0722])


def split(values):
    """The brightness that parts letters from ground best (Otsu)."""
    v = np.sort(values.ravel()); n = len(v)
    total, sums = v.sum(), np.cumsum(v)
    k = np.arange(1, n)
    left, right = sums[:-1] / k, (total - sums[:-1]) / (n - k)
    return v[int(np.argmax(k * (n - k) * (left - right) ** 2))]


def measure(pic, box):
    w, h = pic.size
    x, y, bw, bh = (n / 100 for n in box)
    part = pic.crop((int(x * w), int(y * h), int((x + bw) * w), int((y + bh) * h)))
    part.thumbnail((500, 500))
    L = light(part)
    cut = split(L)
    hi, lo = np.median(L[L > cut]), np.median(L[L <= cut])
    contrast = (hi + .05) / (lo + .05)
    # letters are the group that covers less of the outer edge of the box
    edge = np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]])
    letters = L > cut if (edge > cut).mean() < .5 else L <= cut
    row = letters.mean(1) > .02
    runs, start = [], None
    for i, on in enumerate(list(row) + [False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            if i - start > len(row) * .03:
                runs.append(i - start)
            start = None
    high = min(runs) / len(row) * bh * h * 160 / w if runs else 0
    return contrast, high


def safe(pic):
    """Marks what the page or the player may cover."""
    w, h = pic.size
    pic = pic.convert("RGBA"); top = Image.new("RGBA", pic.size); d = ImageDraw.Draw(top)
    red = (255, 40, 60, 90)
    if h > w * 1.6:                              # tall: names above, buttons below and right
        for b in ((0, 0, w, .14 * h), (0, .78 * h, w, h), (.86 * w, .14 * h, w, .78 * h)):
            d.rectangle(b, fill=red)
    elif w > h * 1.4:                            # wide: running time bottom right
        d.rectangle((.84 * w, .85 * h, w, h), fill=red)
    m = .05
    d.rectangle((m * w, m * h, (1 - m) * w, (1 - m) * h), outline=(255, 255, 255, 230),
                width=max(2, w // 300))
    return Image.alpha_composite(pic, top).convert("RGB")


def sheet(files, boxes=None):
    pics = [(Path(f).name, Image.open(f).convert("RGB")) for f in files]
    boxes = boxes or [None] * len(pics)
    small = lambda p, w: p.resize((w, max(1, round(p.height * w / p.width))), Image.LANCZOS)
    rows = [max(300, small(p, 320).height + 80, small(p, 160).height * 2 + 96) for _, p in pics]
    s = Image.new("RGB", (1500, 60 + sum(rows)), PAPER); d = ImageDraw.Draw(s)
    f, b = font(15), font(20)
    heads = [(30, "Safe edges"), (520, "320 wide"), (880, "160 wide, light and dark page"),
             (1280, "No colour, blurred")]
    for x, t in heads:
        d.text((x, 20), t, font=f, fill=SOFT)
    results, y = [], 60
    for i, ((name, p), box, tall) in enumerate(zip(pics, boxes, rows)):
        guide = safe(p); guide.thumbnail((460, tall - 70), Image.LANCZOS)
        s.paste(guide, (30, y + 34))
        s.paste(small(p, 320), (520, y + 34))
        t = small(p, 160); g = t.convert("L").convert("RGB")
        d.rectangle((870, y + 24, 1050, y + 74 + t.height), fill=(255, 255, 255))
        d.rectangle((1060, y + 24, 1240, y + 74 + t.height), fill=(15, 15, 17))
        for x, c in ((880, (205, 208, 212)), (1070, (62, 64, 70))):
            s.paste(t, (x, y + 34))
            d.rounded_rectangle((x, y + 42 + t.height, x + 140, y + 50 + t.height), 4, fill=c)
            d.rounded_rectangle((x, y + 56 + t.height, x + 90, y + 63 + t.height), 3, fill=c)
        s.paste(g, (1280, y + 34))
        s.paste(t.filter(ImageFilter.GaussianBlur(4)), (1280, y + 44 + t.height))
        text = f"{'ABCDEFGH'[i % 8]}  {name}"
        if box:
            c, high = measure(p, box)
            good = c >= 3 and high >= 9
            results.append(good)
            note = f"contrast {c:.1f}, smallest line {high:.0f} px at 160 wide: " + \
                ("can be read" if good else "too weak")
            text += "   " + note
            print(name + ": " + note)
        d.text((30, y + 4), text, font=b, fill=INK)
        y += tall
    return s, results


def demo(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    pic = egg()
    good, box, _ = make(pic, "7 MIN|NOT 8")
    good.save(out / "a-one-idea.png")
    # B says the same as people often do it: everything in, small and pale
    many = Image.new("RGB", (1920, 1080), (196, 178, 140))
    for i, (x, y) in enumerate(((60, 330), (680, 480), (1300, 330), (380, 40), (1010, 40))):
        many.paste(egg(560, 420, .5, .47, .36), (x, y))
    many = many.resize((1280, 720), Image.LANCZOS)
    d = ImageDraw.Draw(many)
    d.text((60, 640), "How to cook the perfect soft boiled egg at home (easy!)", font=font(34),
           fill=(226, 214, 186))
    many.save(out / "b-everything.png")
    w, h = good.size
    boxes = [[100 * (box[0] - 8) / w, 100 * (box[1] - 8) / h, 100 * (box[2] - box[0] + 16) / w,
              100 * (box[3] - box[1] + 16) / h], [4, 87.5, 82, 8.5]]
    s, res = sheet([out / "a-one-idea.png", out / "b-everything.png"], boxes)
    s.save(out / "sheet.png")
    ok = res == [True, False] and s.width == 1500
    print("ok: A passes and B is caught" if ok else f"BAD: expected A good, B weak, got {res}")
    return 0 if ok else 1


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the picture",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the picture is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film. Is the name right?"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        sys.exit(demo(sys.argv[2]))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("pictures", nargs="+"); p.add_argument("--out", required=True); p.add_argument("--text")
    a = p.parse_args()
    if Path(a.out).resolve() in [Path(n).resolve() for n in a.pictures]:
        p.error("--out is one of your pictures: give the sheet another name. Nothing was written")
    boxes = None
    if a.text:
        boxes = [None if t.strip() == "-" else [float(n) for n in t.split(",")] for t in a.text.split("/")]
        boxes = boxes * len(a.pictures) if len(boxes) == 1 else boxes
        if len(boxes) != len(a.pictures) or any(b and len(b) != 4 for b in boxes):
            p.error("--text needs left,top,width,height in percent, once or once per picture")
    s, res = sheet(a.pictures, boxes)
    s.save(a.out); print("Look at", a.out)
    sys.exit(0 if all(res) else 1)
