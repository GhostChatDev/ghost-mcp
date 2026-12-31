#!/usr/bin/env python3
"""Finds what an edit really changed: also the things nobody asked for.

  python3 scripts/what_changed.py demo OUT_FOLDER
  python3 scripts/what_changed.py BEFORE AFTER --out SHEET.png [--area 60,40,25,50 ...]

--area is the part that was allowed to change, in percent: left, top, width, height.
Give it more than once for several parts. For a new background give the areas that had to
STAY instead: --stay 30,10,40,85.
The sheet shows before, after, and every changed spot in colour with a number. Picture
models often shift the whole picture by a few pixels or make it a little lighter; both
are taken out first and told in words. Ends with 1 if something changed that should not.
Small changes in a face can be under its limit: always look at the face yourself, large.
Needs Python 3.10+, numpy, Pillow 10.1+. No network."""
import argparse, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

WIDE, TILE = 960, 12


def load(path):
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def shift_of(a, b):
    """How many pixels b stands right of and below a (phase correlation)."""
    ga, gb = (np.asarray(i.convert("L"), float) for i in (a, b))
    win = np.hanning(ga.shape[0])[:, None] * np.hanning(ga.shape[1])[None]
    fa, fb = (np.fft.rfft2((g - g.mean()) * win) for g in (ga, gb))
    x = fb * np.conj(fa)
    c = np.fft.irfft2(x / (np.abs(x) + 1e-6), s=ga.shape)
    c = c + .5 * sum(np.roll(c, j, i) for j in (-1, 1) for i in (0, 1))      # for half pixels
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    h, w = c.shape
    dy, dx = (dy - h if dy > h / 2 else dy), (dx - w if dx > w / 2 else dx)
    return (int(dx), int(dy)) if abs(dx) < .05 * w and abs(dy) < .05 * h else (0, 0)


def compare(before, after):
    """Gives notes in words, the two pictures laid on each other, and the changed spots."""
    notes = []
    ra, rb = before.width / before.height, after.width / after.height
    if abs(ra / rb - 1) > .01:
        notes.append(f"the shape changed from {ra:.2f} to {rb:.2f} (width by height): cut or stretched")
    size = (WIDE, max(1, round(WIDE / ra)))
    a, b = before.resize(size, Image.LANCZOS), after.resize(size, Image.LANCZOS)
    dx, dy = shift_of(a, b)
    if dx or dy:
        notes.append(f"the whole picture moved {abs(dx)} pixels {'right' if dx > 0 else 'left'} and "
                     f"{abs(dy)} {'down' if dy > 0 else 'up'} (at {WIDE} wide)")
        moved = b.copy(); moved.paste(b, (-dx, -dy)); b = moved
    soft = [np.asarray(i.filter(ImageFilter.GaussianBlur(1.2)), np.float32) for i in (a, b)]
    A, B = soft
    # lightness and tint of the whole: fit on the pixels that agree best
    keep = np.ones(A.shape[:2], bool)
    for _ in range(4):
        fit = [np.polyfit(B[..., c][keep][::7], A[..., c][keep][::7], 1) for c in range(3)]
        B2 = np.stack([B[..., c] * fit[c][0] + fit[c][1] for c in range(3)], -1)
        err = np.abs(B2 - A).sum(-1)
        keep = err <= np.percentile(err, 70)
    tone = (B - B2)[keep].mean(0)
    if np.abs(tone).max() > 3:
        notes.append("the whole picture changed its tone: red {:+.0f}, green {:+.0f}, blue {:+.0f} "
                     "(of 255)".format(*tone))
    # smallest difference within 1 pixel, so that edges don't count as changes
    diff = np.min([np.abs(np.roll(B2, (y, x), (0, 1)) - A).max(-1)
                   for y in (-1, 0, 1) for x in (-1, 0, 1)], 0)
    m = max(4, abs(dx) + 2, abs(dy) + 2)
    diff[:m] = diff[-m:] = 0; diff[:, :m] = diff[:, -m:] = 0
    h, w = diff.shape
    gh, gw = h // TILE, w // TILE
    tiles = (diff[:gh * TILE, :gw * TILE] > 20).reshape(gh, TILE, gw, TILE).mean((1, 3)) > .18
    seen, spots = np.zeros_like(tiles), []
    for y, x in zip(*np.nonzero(tiles)):
        if seen[y, x]:
            continue
        stack, cells = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop(); cells.append((cy, cx))
            for ny in range(max(0, cy - 2), min(gh, cy + 3)):
                for nx in range(max(0, cx - 2), min(gw, cx + 3)):
                    if tiles[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True; stack.append((ny, nx))
        if len(cells) >= 3:
            c = np.array(cells)
            x0, y0 = c[:, 1].min() * TILE, c[:, 0].min() * TILE
            x1, y1 = (c[:, 1].max() + 1) * TILE, (c[:, 0].max() + 1) * TILE
            spots.append({"box": (100 * x0 / w, 100 * y0 / h, 100 * (x1 - x0) / w, 100 * (y1 - y0) / h),
                          "cells": cells, "share": 100 * len(cells) / (gh * gw)})
    return notes, a, b, sorted(spots, key=lambda s: -s["share"])


def judge(spots, shape, area, stay):
    """A spot is wrong if more than a third of it lies where nothing should change."""
    gh, gw = shape
    inside = lambda c, r: r[0] - 2 <= 100 * (c[1] + .5) / gw <= r[0] + r[2] + 2 and \
        r[1] - 2 <= 100 * (c[0] + .5) / gh <= r[1] + r[3] + 2
    for s in spots:
        if area:
            out = [c for c in s["cells"] if not any(inside(c, r) for r in area)]
            s["wrong"] = len(out) > len(s["cells"]) / 3 or len(out) > 25
        else:
            s["wrong"] = sum(any(inside(c, r) for r in stay) for c in s["cells"]) > 3 if stay else False


def sheet(a, b, spots, notes, asked):
    h, f = a.height, ImageFont.load_default(24)
    third = Image.blend(b.convert("L").convert("RGB"), Image.new("RGB", b.size, "white"), .45)
    d = ImageDraw.Draw(third)
    for i, s in enumerate(spots):
        for cy, cx in s["cells"]:
            r = (cx * TILE, cy * TILE, (cx + 1) * TILE, (cy + 1) * TILE)
            third.paste(b.crop(r), r)
        x, y, bw, bh = s["box"]
        r = (x * WIDE / 100, y * h / 100, (x + bw) * WIDE / 100, (y + bh) * h / 100)
        col = (214, 30, 50) if s["wrong"] else (20, 130, 90) if asked else (40, 80, 200)
        d.rectangle(r, outline=col, width=5)
        ty = r[1] - 34 if r[1] > 34 else r[1]
        d.rectangle((r[0], ty, r[0] + 34, ty + 34), fill=col)
        d.text((r[0] + 17, ty + 17), str(i + 1), font=f, fill="white", anchor="mm")
    s = Image.new("RGB", (WIDE * 3 + 80, h + 80 + 36 * max(1, len(notes))), "white"); d = ImageDraw.Draw(s)
    for i, (t, p) in enumerate((("Before", a), ("After", b), ("What changed: red was not asked for", third))):
        s.paste(p, (20 + i * (WIDE + 20), 50)); d.text((20 + i * (WIDE + 20), 12), t, font=f, fill="black")
    for i, n in enumerate(notes or ["The whole picture kept its place, shape and tone."]):
        d.text((20, h + 62 + i * 36), "Also: " + n, font=f, fill="black")
    return s


def run(before, after, out, area=(), stay=()):
    notes, a, b, spots = compare(load(before), load(after))
    judge(spots, (a.height // TILE, a.width // TILE), area, stay)
    sheet(a, b, spots, notes, bool(area or stay)).save(out)
    for n in notes:
        print("note:", n)
    for i, s in enumerate(spots):
        x, y, w, h = s["box"]
        where = ("top", "middle", "bottom")[min(2, int((y + h / 2) / 33.4))] + " " + \
            ("left", "centre", "right")[min(2, int((x + w / 2) / 33.4))]
        print(f"{i + 1}. {where}, box {x:.0f},{y:.0f},{w:.0f},{h:.0f}, {s['share']:.1f} % of the picture"
              + ("  NOT ASKED FOR" if s["wrong"] else ""))
    print("Look at", out)
    return notes, spots


def beach(bin_there=True, stripes=(214, 48, 49), size=(1200, 800)):
    """The demo photo: a beach, a sunshade, a boat and an ugly bin."""
    k = 2; w, h = size[0] * k, size[1] * k
    t = np.linspace(0, 1, h)[:, None, None]
    pic = np.zeros((h, w, 3)) + np.array([116, 178, 214]) * (1 - t) + np.array([255, 226, 190]) * t
    hz, sh = int(.42 * h), int(.60 * h)
    q = np.linspace(0, 1, sh - hz)[:, None, None]
    pic[hz:sh] = np.array([24, 96, 128]) * (1 - q) + np.array([92, 190, 186]) * q
    q = np.linspace(0, 1, h - sh)[:, None, None]
    pic[sh:] = np.array([232, 204, 158]) * (1 - q) + np.array([206, 168, 118]) * q
    rng = np.random.default_rng(5)
    pic += np.asarray(Image.fromarray(rng.normal(128, 40, (h // 8, w // 8)).clip(0, 255).astype("uint8"))
                      .resize((w, h), Image.BICUBIC), float)[..., None] / 8 - 16
    im = Image.fromarray(pic.clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im)
    P = lambda *n: [(n[i] * w / 100, n[i + 1] * h / 100) for i in range(0, len(n), 2)]
    for _ in range(70):
        x, y = rng.uniform(0, 100), 42 + 17 * rng.uniform(0, 1) ** .7
        d.line(P(x, y, x + 1 + (y - 42) * .35, y), fill=(196, 232, 230), width=int(1 + (y - 42) * .3))
    d.line(P(0, 60, 25, 60.8, 50, 59.7, 75, 60.9, 100, 60), fill=(250, 250, 244), width=14)
    d.polygon(P(20, 40.8, 27, 40.8, 25.8, 43.2, 21, 43.2), fill=(70, 52, 46))
    d.polygon(P(23.2, 24, 23.2, 40, 19.4, 40), fill=(252, 250, 242))
    d.polygon(P(23.8, 26, 23.8, 40, 27.6, 40), fill=(238, 232, 220))
    d.ellipse(P(30, 84, 62, 91), fill=(176, 138, 96))
    d.polygon(P(52, 78, 66, 76, 72, 86, 56, 88.5), fill=(38, 110, 150))
    d.polygon(P(54.5, 80.9, 67.7, 78.9, 68.9, 80.9, 55.3, 82.9), fill=(240, 236, 224))
    d.line(P(43, 38, 47, 87), fill=(236, 226, 206), width=18)
    q = np.radians(np.linspace(0, 90, 24)); side = np.linspace(-1, 1, 6)      # six ribs, five strips
    rib = lambda s: np.stack([43 + 17 * s * np.sin(q), 47 - 24 * np.cos(q) + 1.4 * (s * s - 1) * np.sin(q)], 1)
    for i in range(5):
        d.polygon(P(*np.vstack([rib(side[i]), rib(side[i + 1])[::-1]]).ravel()),
                  fill=stripes if i % 2 else (250, 244, 232))
    if bin_there:
        d.ellipse(P(79, 86, 95, 91), fill=(170, 132, 92))
        d.polygon(P(80, 66, 91, 66, 90, 89, 81, 89), fill=(74, 84, 80))
        for x in (82.5, 85.2, 87.9):
            d.line(P(x, 69, x + .1, 87), fill=(52, 60, 58), width=12)
        d.rectangle(P(79.3, 63.6, 91.7, 66.6), fill=(98, 108, 102))
        d.polygon(P(83, 64, 82, 58.5, 86, 57.5, 88.6, 60, 88, 64), fill=(228, 230, 226))
    return im.resize(size, Image.LANCZOS)


def demo(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    beach().save(out / "before.png")
    # the edit "take away the bin": done, but the sunshade turned orange, all moved and got lighter
    e = np.pad(np.asarray(beach(False, (238, 136, 30)), float), ((0, 3), (4, 0), (0, 0)), "edge")[3:, :1200]
    Image.fromarray((e * 1.02 + 5).clip(0, 255).astype("uint8")).save(out / "after.jpg", quality=88)
    notes, spots = run(out / "before.png", out / "after.jpg", out / "sheet.png", area=[(77, 55, 20, 38)])
    wrong = [s for s in spots if s["wrong"]]
    ok = len(spots) - len(wrong) == 1 and len(wrong) >= 1 and all(20 < s["box"][0] < 62 for s in wrong) \
        and any("moved" in n for n in notes)
    still, same = run(out / "before.png", out / "before.png", out / "same.png")
    (out / "same.png").unlink()
    ok = ok and not same and not still
    print("ok: the bin counts as asked for, the sunshade is caught" if ok else "BAD: wrong spots found")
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
    box = lambda t: tuple(float(n) for n in t.split(","))
    p.add_argument("before"); p.add_argument("after"); p.add_argument("--out", required=True)
    p.add_argument("--area", type=box, action="append", default=[])
    p.add_argument("--stay", type=box, action="append", default=[])
    a = p.parse_args()
    if any(len(b) != 4 for b in a.area + a.stay):
        p.error("a box has four numbers: left,top,width,height in percent")
    if Path(a.out).resolve() in (Path(a.before).resolve(), Path(a.after).resolve()):
        p.error("--out is one of your pictures: give the sheet another name. Nothing was written")
    sys.exit(1 if any(s["wrong"] for s in run(a.before, a.after, a.out, a.area, a.stay)[1]) else 0)
