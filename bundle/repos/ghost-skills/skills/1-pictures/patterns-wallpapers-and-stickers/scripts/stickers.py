#!/usr/bin/env python3
"""Stickers: cut a figure off its plain ground, give it an even outline, check the edge, show the set.

  python3 stickers.py demo OUT_FOLDER                     three small stickers from start to end, checked
  python3 stickers.py cut picture.png cut.png [tol]       plain ground (best: flat green or pink) becomes see-through
  python3 stickers.py outline cut.png sticker.png [px] [colour]   px on a 512 picture, 12 is a good start
  python3 stickers.py check a.png b.png ...               exit code 1 when an edge is bad
  python3 stickers.py sheet sheet.png a.png b.png ...     the set on white, dark, photo-like ground, and small
Stickers come out as 512 x 512 PNG, see-through around. Needs Python 3.10, numpy, Pillow.
"""
import math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

N = 512


def near(mask, r):
    """True wherever the mask is not further away than r pixels, equally far to all sides."""
    if r <= 0:
        return mask
    p, (h, w) = int(math.ceil(r)) + 1, mask.shape
    fast = lambda n: next(q for q in sorted(a * 2 ** b for a in (1, 3, 5, 9, 15) for b in range(16)) if q >= n)  # sizes the FFT likes
    m = np.zeros((fast(h + 2 * p), fast(w + 2 * p)), np.float32)
    m[p:p + h, p:p + w] = mask
    y, x = np.mgrid[-p:p + 1, -p:p + 1]
    disc = np.zeros_like(m)
    disc[y, x] = x * x + y * y <= r * r
    hit = np.fft.irfft2(np.fft.rfft2(m) * np.fft.rfft2(disc), m.shape) > 0.5
    return hit[p:p + h, p:p + w]


def outside(free):
    """Of the free places, those that can be reached from the edge of the picture."""
    f = Image.fromarray(np.pad(free, 1, constant_values=True).astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(f, (0, 0), 100)
    return (np.asarray(f) == 100)[1:-1, 1:-1]


def cut(img, tol=40):
    a = np.asarray(img.convert("RGB"), float)
    ground = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]), 0)
    far = np.abs(a - ground).max(2)
    out = outside(far < tol)
    if np.ptp(ground) > 90:  # a loud ground colour is not in the figure: take it out of closed holes too
        out |= far < tol * 0.5
    solid = ~near(out, 3)
    sm = lambda b: np.asarray(Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), float) / 255
    w = np.maximum(sm(solid * 1.0), 1e-3)[..., None]
    inner = np.stack([sm(a[..., c] / 255 * solid) for c in range(3)], 2) / w * 255  # the clean colour just inside the edge
    d = inner - ground
    share = np.clip(((a - ground) * d).sum(2) / np.maximum((d * d).sum(2), 1), 0, 1)
    band = ~solid & near(solid, 5)
    alpha = np.where(solid, 1.0, np.where(band, share, 0))
    alpha = np.where(out & (alpha < 0.12), 0, alpha)
    rgb = np.where(band[..., None], inner, a)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")


def outline(img, px=12, colour="#ffffff"):
    """The figure in the middle of 512 x 512, an even band around it. Narrow cracks are closed: easier to cut and to see."""
    img = img.convert("RGBA")
    box = img.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    if not box:
        sys.exit("the picture is empty: nothing to put an outline around")
    img = img.crop(box)
    K, room = 2, N - 2 * (px + 12)  # K: worked twice as big, for a smooth edge
    k = room * K / max(img.size)
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    big = Image.new("RGBA", (N * K, N * K))
    big.paste(img, ((N * K - img.width) // 2, (N * K - img.height) // 2))
    shape = near(np.asarray(big)[..., 3] > 128, (px + 10) * K)
    shape = ~near(~shape, 10 * K)
    shape = ~outside(~shape)  # holes, like in the handle of a mug, become part of the band
    band = Image.new("RGBA", big.size, colour)
    band.putalpha(Image.fromarray(shape.astype(np.uint8) * 255))
    return Image.alpha_composite(band, big).resize((N, N), Image.LANCZOS)


def check(img, name=""):
    bad = []
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    a = np.asarray(img, float)
    al, (h, w) = a[..., 3], a.shape[:2]
    if al.min() > 0:
        print(f"  {name}: BAD the ground is not see-through")
        return False
    full = al > 128
    if not full.any():
        print(f"  {name}: BAD nothing is left: the figure has the colour of its ground")
        return False
    ys, xs = np.where(full)
    gap = min(xs.min(), ys.min(), w - 1 - xs.max(), h - 1 - ys.max()) / max(w, h)
    if gap < 0.01:
        bad.append("touches the edge of the picture: it looks cut off")
    out = outside(al < 128)
    clear, r = al < 10, 4 * w / N
    closed = clear & ~out
    pin = closed & ~near(~near(~closed, r), r + 1)  # closed holes too small to be meant
    ghost = (((al < 245) & ~near(clear, r)) | pin).sum() / full.sum()
    if ghost > 0.002:
        bad.append(f"{ghost:.1%} of the inside is half see-through or has holes")
    dust = (al > 0) & (al < 128) & ~near(full, r)
    if dust.sum() > 0.0005 * w * h:
        bad.append("dust or a soft shadow lies around it")
    small = np.asarray(Image.fromarray(full.astype(np.uint8) * 255).resize((256, 256), Image.BOX)) > 100
    left, crumbs = Image.fromarray(small.astype(np.uint8) * 255).copy(), 0
    while True:
        rest = np.argwhere(np.asarray(left) == 255)
        if not len(rest):
            break
        ImageDraw.floodfill(left, (int(rest[0][1]), int(rest[0][0])), 1)
        q = np.asarray(left) == 1
        crumbs += q.sum() < 0.004 * small.sum()
        left.paste(0, mask=Image.fromarray(q.astype(np.uint8) * 255))
    if crumbs:
        bad.append(f"{crumbs} loose crumb(s)")
    ring = near(out, 5 * w / N) & (al > 250)
    cols = a[ring][:, :3]
    main = np.median(cols, 0)
    even = (np.abs(cols - main).max(1) < 40).mean()
    first = near(out, 1.6 * w / N) & (al > 60)
    inner = near(out, 7 * w / N) & ~near(out, 4 * w / N)
    lift = a[first][:, :3].mean() - a[inner][:, :3].mean()
    band = "even outline" if even > 0.97 else "no even outline"
    if even <= 0.97 and lift > 25:
        bad.append(f"a pale rim is left from the old ground (+{lift:.0f}): seen on dark")
    print(f"  {name}: {'BAD ' + '; '.join(bad) if bad else 'good'} ({band} {even:.0%}, free edge {gap:.1%})")
    return not bad


def sheet(files, out):
    n, c = len(files), 260
    s = Image.new("RGB", (c * n, c * 3 + 90), "white")
    y, x = np.mgrid[0:c, 0:c * n]
    busy = np.stack([120 + 60 * np.sin(x / 23 + y / 41), 130 + 50 * np.sin(y / 17 - x / 60), 90 + 40 * np.cos(x / 31)], 2)
    s.paste("#17161c", (0, c, c * n, 2 * c))
    s.paste(Image.fromarray(busy.astype(np.uint8)), (0, 2 * c))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA")
        for row in range(3):
            q = im.resize((c - 20, c - 20), Image.LANCZOS)
            s.paste(q, (i * c + 10, row * c + 10), q)
        q = im.resize((72, 72), Image.LANCZOS)
        s.paste(q, (i * c + 94, 3 * c + 9), q)
    s.save(out)


def main(a):
    if len(a) == 2 and a[0] == "demo":
        from demo_stickers import demo
        return demo(Path(a[1]))
    if len(a) >= 3 and a[0] in ("cut", "outline"):
        apart(a[2], a[1])
        if Path(a[2]).suffix.lower() not in (".png", ".webp"):
            sys.exit("only .png and .webp can be see-through: name the new file so")
    if len(a) >= 3 and a[0] == "cut":
        cut(ImageOps.exif_transpose(Image.open(a[1])), float(a[3]) if len(a) > 3 else 40).save(a[2])
        a = ["check", a[2]]
    elif len(a) >= 3 and a[0] == "outline":
        outline(Image.open(a[1]), int(a[3]) if len(a) > 3 else 12, a[4] if len(a) > 4 else "#ffffff").save(a[2])
        a = ["check", a[2]]
    if len(a) >= 2 and a[0] == "check":
        return 0 if all([check(Image.open(f), Path(f).name) for f in a[1:]]) else 1
    if len(a) >= 3 and a[0] == "sheet":
        apart(a[1], *a[2:])
        if Path(a[1]).exists() and Image.open(a[1]).height != 870:
            sys.exit(f"{a[1]} is there and is no sheet: name the new sheet first, then the stickers. Nothing was written.")
        sheet(a[2:], a[1])
        return 0
    print(__doc__)
    return 2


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
