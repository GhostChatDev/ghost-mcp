#!/usr/bin/env python3
"""Puts a few big words on a picture and saves a thumbnail, poster or cover.
Picture models often spell words wrong. This writes them with a real font.

  python3 scripts/make_cover.py demo OUT_FOLDER
  python3 scripts/make_cover.py PICTURE OUT.png --words "7 MIN|NOT 8" [--size 1280x720]
      [--place left|right|top|bottom] [--ink "#FFF4DC"] [--accent "#FFB000"]
      [--shade 0.0] [--focus 0.5,0.5] [--font FONT.ttf] [--small "Saturday 10 to 2|Harbour Hall"]

"|" starts a new line. The last line takes the accent colour. --shade 0 to 1 darkens the
side where the words stand. --focus says which point must survive the cutting.
--small is for posters: when and where, at the other end of the picture, first line larger.
Needs Python 3.10+, numpy, Pillow 10.1+. No network."""
import argparse, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

FONTS = ["/usr/share/fonts/opentype/inter/InterDisplay-Black.otf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "/System/Library/Fonts/Supplemental/Arial Black.ttf", "C:/Windows/Fonts/ariblk.ttf"]


def font(size, path=None):
    for p in ([path] if path else []) + FONTS:
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)          # comes with Pillow, thinner


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def words_box(size, place):
    """Where words may stand: 5 % clear at every edge, 12 % free at the bottom of a wide
    picture (players put the running time there), more room on tall story shapes."""
    w, h = size
    x0, x1, y0, y1 = .05 * w, .95 * w, .06 * h, .94 * h
    if w > h * 1.4:
        y1 = .88 * h
    if h > w * 1.6:
        x1, y0, y1 = .86 * w, .14 * h, .70 * h   # buttons sit on the right
    if place == "left":
        x1 = .52 * w
    elif place == "right":
        x0 = .48 * w
    elif place == "top":
        y1 = y0 + (y1 - y0) * .42
    else:
        y0 = y1 - (y1 - y0) * .42
    return x0, y0, x1, y1


def bright(c):
    v = np.asarray(c, float) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722])


def add_small(pic, small, place, ink, font_path=None):
    """When and where: at the bottom (at the top if the big words stand there below), on a ground
    that is made calmer only as much as needed. Gives (picture, contrast)."""
    w, h = pic.size
    x0, x1, up, low = .06 * w, (.86 if h > w * 1.6 else .94) * w, *((.14 * h, .70 * h) if h > w * 1.6 else (.06 * h, .94 * h))
    rows, d = [], ImageDraw.Draw(pic)
    for i, s in enumerate(t.strip() for t in small.split("|") if t.strip()):
        size = min(h, 1.5 * w) * (.043 if i == 0 else .031)
        f = font(int(size), font_path)
        size *= min(1, (x1 - x0) / d.textlength(s, font=f))
        rows.append((s, font(int(size), font_path), size * 1.22))
    tall = sum(r[2] for r in rows)
    y = up if place == "bottom" else low - tall
    a, b = int(max(0, y - .02 * h)), int(min(h, y + tall + .01 * h))
    px, t = np.asarray(pic, float), np.arange(h)
    veil = np.clip(1 - np.maximum(a - t, 0) / (.10 * h), 0, 1) if y > h / 2 else np.clip(1 - np.maximum(t - b, 0) / (.10 * h), 0, 1)
    goal, k = (0 if bright(rgb(ink)) > .3 else 255), 0.0
    while True:
        now = px * (1 - k * veil[:, None, None]) + goal * k * veil[:, None, None]
        ground = bright(now[a:b, int(x0):int(x1)])
        hard = np.percentile(ground, 90 if goal == 0 else 10)          # the place that is hardest to read
        one, two = sorted((float(hard), float(bright(rgb(ink)))))
        if (two + .05) / (one + .05) >= 4.5 or k > .9:
            break
        k += .05
    pic = Image.fromarray(now.clip(0, 255).astype("uint8")); d = ImageDraw.Draw(pic)
    for s, f, step in rows:
        x = x0 if place in ("left", "right") else (w - d.textlength(s, font=f)) / 2
        d.text((x, y), s, font=f, fill=rgb(ink)); y += step
    return pic, (two + .05) / (one + .05)


def make(picture, words, size=(1280, 720), place="left", ink="#FFF4DC", accent="#FFB000",
         shade=0.0, focus=(.5, .5), font_path=None):
    """Gives (finished picture, box of the words in pixels, letter height in pixels)."""
    pic = ImageOps.fit(picture.convert("RGB"), size, Image.LANCZOS, centering=focus)
    w, h = size
    if shade > 0:
        t = np.linspace(1, 0, w if place in ("left", "right") else h)
        if place in ("right", "bottom"):
            t = t[::-1]
        t = np.clip(t * 1.6 - .35, 0, 1) ** 1.2 * shade
        t = t[None, :, None] if place in ("left", "right") else t[:, None, None]
        pic = Image.fromarray((np.asarray(pic, float) * (1 - t)).astype("uint8"))
    lines = [s.strip() for s in words.split("|") if s.strip()]
    x0, y0, x1, y1 = words_box(size, place)
    probe = ImageDraw.Draw(pic)
    # the biggest letters that fit: every line may use the whole width, but no line may be
    # more than 1.6 times as tall as the smallest one, so that it stays one group
    fits, room = [], x1 - x0
    for s in lines:
        f = font(200, font_path)
        l, t, r, b = probe.textbbox((0, 0), s, font=f)
        fits.append(200 * room / max(1, r - l))
    fits = [min(f, 1.6 * min(fits)) for f in fits]

    def layout(k):
        out, y = [], 0
        for s, f in zip(lines, fits):
            fnt = font(max(8, int(f * k)), font_path)
            l, t, r, b = probe.textbbox((0, 0), s, font=fnt)
            out.append((s, fnt, -l, y - t, b - t, r - l))
            y += (b - t) + int(f * k * .16)
        return out, out[-1][3] and y
    k = 1.0
    while True:
        rows, tall = layout(k)
        if tall <= y1 - y0 or k < .1:
            break
        k -= .02
    top = y0 + (y1 - y0 - tall) / 2 if place in ("left", "right") else y0
    d = ImageDraw.Draw(pic)
    middle = place in ("top", "bottom")
    boxes = []
    for i, (s, fnt, dx, dy, high, wide) in enumerate(rows):
        x = x0 + dx + ((room - wide) / 2 if middle else 0)
        d.text((x, top + dy), s, font=fnt, fill=rgb(accent if i == len(rows) - 1 else ink))
        boxes.append(d.textbbox((x, top + dy), s, font=fnt))
    b = np.array(boxes)
    return pic, (b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()), \
        min(r[4] for r in rows)


# ---------- the demo picture: half a soft egg, drawn with numbers only ----------
def egg(w=1920, h=1080, cx=.745, cy=.46, big=.385):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x / w - cx) * w / h / big, (y / h - cy) / big
    c = np.zeros((h, w, 3), np.float32) + np.array([10, 74, 84], np.float32)
    glow = np.exp(-(u ** 2 + v ** 2) / 2.6)[..., None]
    c = c * (1 - .55 * glow) + np.array([26, 142, 146]) * .75 * glow

    def put(inside, colour, soft=.012):
        nonlocal c
        a = np.clip(inside / soft + .5, 0, 1)[..., None]
        c = c * (1 - a) + np.asarray(colour, np.float32) * a

    def oval(px, py, rx, ry, pointy=0.0):
        yy = (v - py) / ry
        return 1 - np.sqrt(((u - px) / (rx * (1 + pointy * yy))) ** 2 + yy ** 2)
    s = np.clip(oval(.10, .16, 1.02, 1.12, .12) * 3.2, 0, 1)[..., None]      # shadow
    c = c * (1 - .55 * s)
    put(oval(0, 0, .86, 1.03, .13), [222, 176, 134])                       # shell
    lit = np.clip(.5 - .33 * u - .33 * v, 0, 1)[..., None]
    white = np.array([226, 218, 206]) * (1 - lit) + np.array([255, 253, 246]) * lit
    put(oval(0, 0, .80, .97, .13), white)
    ring = np.clip(1 - np.abs(oval(0, .16, .55, .55)) * 9, 0, 1)[..., None]
    c = c * (1 - .20 * ring) + np.array([236, 170, 70]) * .20 * ring
    # yolk with one slow drop running over the edge
    half = .13 + .06 * np.clip((v - .75) / .4, 0, 1)
    run = np.minimum(half - np.abs(u - .20), np.minimum(v - .2, 1.10 - v))
    drop = .205 - np.sqrt((u - .20) ** 2 + (v - 1.09) ** 2)
    ball, run = oval(0, .16, .52, .52) * .52, np.maximum(run, drop)
    mix = np.clip(.5 + .5 * (ball - run) / .16, 0, 1)                      # soft joint
    shape = run * (1 - mix) + ball * mix + .16 * mix * (1 - mix)
    r = np.clip(np.sqrt((u + .16) ** 2 + (v - .02) ** 2) / 1.0, 0, 1)[..., None]
    yolk = np.array([255, 196, 30]) * (1 - r) + np.array([240, 116, 0]) * r
    edge = np.clip(shape / .10, 0, 1)[..., None]
    put(shape, yolk * (.86 + .14 * edge), .01)
    for px, py, rx, ry, a in ((-.20, -.05, .13, .085, .85), (-.02, .0, .035, .03, .7),
                              (.135, 1.03, .03, .07, .8)):
        g = np.clip(oval(px, py, rx, ry) * 5, 0, 1)[..., None] * a
        c = c * (1 - g) + np.array([255, 246, 214]) * g
    rng = np.random.default_rng(3)
    return Image.fromarray(np.clip(c + rng.normal(0, 1.6, c.shape), 0, 255).astype("uint8"))


def demo(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    jobs = [("thumbnail.png", egg(), "7 MIN|NOT 8", (1280, 720), "left"),
            ("square-cover.png", egg(1500, 1500, .5, .675, .235), "SOFT EGG|CLUB", (1500, 1500), "top"),
            ("poster.png", egg(1200, 1800, .5, .565, .215), "EGG NIGHT|FRIDAY 7", (1200, 1800), "top")]
    bad = 0
    for name, pic, words, size, place in jobs:
        img, box, high = make(pic, words, size, place)
        clear = 9
        if name == "poster.png":
            img, clear = add_small(img, "Doors at 19:00, bring a spoon|The Boat House, Mill Quay 3", place, "#FFF4DC")
        img.save(out / name)
        at160 = high * 160 / size[0]
        x0, y0, x1, y1 = box
        inside = x0 >= .045 * size[0] and x1 <= .955 * size[0] and y0 >= .045 * size[1]
        ok = img.size == size and inside and at160 >= 9 and clear >= 4.5
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {name}: {size[0]}x{size[1]}, smallest letters are "
              f"{at160:.0f} pixels high when the picture is 160 wide")
    return 1 if bad else 0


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
    p.add_argument("picture"); p.add_argument("out"); p.add_argument("--words", required=True)
    p.add_argument("--size", default="1280x720"); p.add_argument("--font")
    p.add_argument("--place", default="left", choices=["left", "right", "top", "bottom"])
    p.add_argument("--ink", default="#FFF4DC"); p.add_argument("--accent", default="#FFB000")
    p.add_argument("--shade", type=float, default=0.0); p.add_argument("--focus", default=".5,.5")
    p.add_argument("--small", default="")
    a = p.parse_args()
    size = tuple(int(n) for n in a.size.lower().split("x"))
    if not a.words.replace("|", "").strip():
        sys.exit("--words is empty: give 1 to 5 words")
    if Path(a.out).resolve() == Path(a.picture).resolve():
        sys.exit(f"{a.out} is the picture itself: give the new one another name. Nothing was written.")
    img, box, high = make(Image.open(a.picture), a.words, size, a.place, a.ink, a.accent,
                          min(1, max(0, a.shade)), tuple(float(n) for n in a.focus.split(",")), a.font)
    if a.small:
        img, clear = add_small(img, a.small, a.place, a.ink, a.font)
        print(f"small lines: contrast {clear:.1f} (4.5 or more is good)")
    img.save(a.out)
    print(f"{a.out}: words in x {box[0]:.0f} to {box[2]:.0f}, y {box[1]:.0f} to {box[3]:.0f}; "
          f"{high * 160 / size[0]:.0f} pixels high at 160 wide (9 or more is good)")
    print("--text for small_size_sheet.py: " + ",".join(
        f"{n:.1f}" for n in (100 * box[0] / size[0], 100 * box[1] / size[1],
                             100 * (box[2] - box[0]) / size[0], 100 * (box[3] - box[1]) / size[1])))
