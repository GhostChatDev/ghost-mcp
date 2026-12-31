#!/usr/bin/env python3
"""Is there room for the clock, the icons and their names? Cut a picture to a screen and look at it in use.

  python3 wallpaper.py demo OUT_FOLDER                          a calm wallpaper (good) and a busy one (must fail)
  python3 wallpaper.py phone picture.png preview.png [cut.png]     1290 x 2796, home screen: clock and icons drawn on top
  python3 wallpaper.py computer picture.png preview.png [cut.png]  3840 x 2160, icons down the left side, bar below
Exit code 1 when the names under the icons can't be read or the ground under them is too busy.
Needs Python 3.10, numpy, Pillow 10.1 or newer.
"""
import math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = {"phone": (1290, 2796), "computer": (3840, 2160)}
NAMES = ["Mail", "Photos", "Maps", "Music", "Notes", "Camera", "Files", "Weather"]
COL = ["#4c8bf5", "#f2a33c", "#4fb477", "#e4576b", "#8d6be8", "#5b6472"]


def places(kind):
    """Icon places (x, y of the middle), icon size, size of the names."""
    w, h = SIZE[kind]
    if kind == "phone":
        return [(w * (0.155 + 0.23 * c), h * (0.31 + 0.112 * r)) for r in range(5) for c in range(4)], 190, 44
    return [(w * 0.035, h * (0.07 + 0.125 * r)) for r in range(6)], 150, 42


def look(img, kind):
    (w, h), k = SIZE[kind], max(SIZE[kind][0] / img.width, SIZE[kind][1] / img.height)
    if k > 1.35:
        print(f"  note: the picture is small, it is blown up {k:.1f} times: make it bigger first")
    img = img.convert("RGB").resize((math.ceil(img.width * k), math.ceil(img.height * k)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    img = img.crop((x, y, x + w, y + h))
    spots, s, t = places(kind)
    a = (np.asarray(img, float) / 255) ** 2.2 @ np.array([0.2126, 0.7152, 0.0722])  # light, as the eye weighs it
    spans = [a[int(cy + s * 0.6):int(cy + s * 0.6 + t * 1.3), max(0, int(cx - s * 0.6)):int(cx + s * 0.6)] for cx, cy in spots]
    if kind == "phone":
        spans.append(a[int(h * 0.08):int(h * 0.19), int(w * 0.2):int(w * 0.8)])
    white = [1.05 / (np.percentile(q, 95) + 0.05) for q in spans]
    black = [(np.percentile(q, 5) + 0.05) / 0.05 for q in spans]
    use, pen = (white, "white") if sum(q < 3 for q in white) <= sum(q < 3 for q in black) else (black, "#111111")
    busy = [np.std(q ** (1 / 2.2)) for q in spans]
    weak, wild = sum(q < 3 for q in use), sum(b > 0.09 for b in busy)
    p = img.copy()
    d, f = ImageDraw.Draw(p), ImageFont.load_default(t)
    if kind == "phone":
        d.text((w / 2, h * 0.135), "9:41", font=ImageFont.load_default(300), fill=pen, anchor="mm")
    for i, (cx, cy) in enumerate(spots):
        d.rounded_rectangle((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), s * 0.23, fill=COL[i * 5 % 6 if i % 3 else i % 6])
        d.text((cx, cy + s * 0.6 + t * 0.6), NAMES[i % 8], font=f, fill=pen, anchor="mm")
    if kind == "computer":
        d.rounded_rectangle((w * 0.33, h * 0.925, w * 0.67, h * 0.99), 40, fill="#e9e9ee")
    good = weak == 0 and wild == 0
    print(f"  {kind}: names in {pen}, weakest contrast {min(use):.1f} to 1 (3 is the least), busiest place {max(busy):.2f} (0.09 is the most)"
          f" -> {'good' if good else f'BAD: {weak} place(s) hard to read, {wild} too busy'}")
    return img, p.resize((w // 3, h // 3), Image.LANCZOS), good


def dunes(w, h, line=0.86):
    """Evening dunes: a calm dark sky above, all the detail below the line, where no names stand."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / h * 2.2 + 0.35, y / h
    mix = lambda a, b, t: np.array(a, np.float32) + (np.array(b, np.float32) - np.array(a, np.float32)) * np.clip(t, 0, 1)[..., None]
    im = mix((20, 28, 62), (122, 62, 98), v / line) + mix((0, 0, 0), (64, 40, 0), (v - line + 0.2) / 0.2)
    d = np.hypot((x - w * 0.5) / h, v - line + 0.005)
    im = im + (90 * np.exp(-d * 14))[..., None] * np.array((1, 0.55, 0.2), np.float32)
    im = im + (np.array((255, 214, 150), np.float32) - im) * np.clip((0.034 - d) * h, 0, 1)[..., None]
    low = 1 - line
    for i, (at, lit, dark) in enumerate(((0.1, (214, 118, 96), (112, 58, 82)), (0.36, (186, 88, 76), (80, 40, 66)), (0.68, (112, 54, 60), (36, 22, 46)))):
        s = i * 2.1 + 0.6
        ridge = line + low * (at + 0.17 * np.sin(u * (2.9 - i * 0.4) + s) + 0.05 * np.sin(u * 6.1 + s * 2))
        crest = ridge + low * (0.3 + 0.42 * np.sin(u * 3.1 + s + (v - ridge) * 6))  # where the lit side meets the shadow side
        lit_side = np.clip((crest - v) * h / (2 + (v - ridge) * h * 0.1) + 0.5, 0, 1)
        c = mix(dark, lit, lit_side * (1 - (v - ridge) / low * 0.45))
        rip = 5 * np.sin(np.maximum((v - ridge) / low, 0) ** 0.7 * 60 + 7 * np.sin(u * 5 + s)) * lit_side if i else 0 * v
        cover = np.clip((v - ridge) * h, 0, 1)[..., None]
        im = im * (1 - cover) + (c + rip[..., None]) * cover
    im += np.random.default_rng(1).normal(0, 1.1, im.shape)  # a little grain: no stripes in the sky
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    ok = True
    for kind in SIZE:
        w, h = SIZE[kind]
        cut, view, good = look(dunes(w, h, 0.86 if kind == "phone" else 0.78), kind)
        cut.save(out / f"{kind}.jpg", quality=92)
        view.save(out / f"{kind}-preview.png")
        ok &= good
    print("busy on purpose, must say BAD")
    rnd = np.random.default_rng(2)
    busy = Image.fromarray(rnd.integers(0, 256, (47, 22, 3), np.uint8)).resize((1290, 2796), Image.NEAREST)
    ok &= not look(busy, "phone")[2]
    print("good" if ok else "BAD", "- look at the previews in", out)
    return 0 if ok else 1


def main(a):
    if len(a) == 2 and a[0] == "demo":
        return demo(Path(a[1]))
    if len(a) < 3 or a[0] not in SIZE:
        print(__doc__)
        return 2
    for out in a[2:]:
        apart(out, a[1])
    cut, view, good = look(ImageOps.exif_transpose(Image.open(a[1])), a[0])
    view.save(a[2])
    if len(a) > 3:
        cut.save(a[3])
    return 0 if good else 1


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
