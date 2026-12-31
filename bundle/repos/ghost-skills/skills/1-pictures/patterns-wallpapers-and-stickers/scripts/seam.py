#!/usr/bin/env python3
"""Does a picture repeat without a seam? Prove it, and mend a texture that does not.

  python3 seam.py demo OUT_FOLDER                  a texture that does not repeat, then the mended one
  python3 seam.py check tile.png [proof.png]       exit code 1 when an edge shows
  python3 seam.py mend picture.png out.png [part]  part: how much of the edge is given up, 0.12 to 0.3
proof.png shows the tile moved by half (the old edges cross in the middle) and, beside it, 3 x 3 tiles.
"mend" is for textures and small things (moss, sand, wool, confetti). Big things get cut: use pattern.py for those.
Needs Python 3.10, numpy, Pillow.
"""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image


def cut_side(a, part):
    """Make the left and right edge meet: lay the right end over the left one, cut along the way they differ least."""
    H, W, o = a.shape[0], a.shape[1], max(8, int(a.shape[1] * part))
    A, B = a[:, :o], a[:, W - o:]
    cost = ((A - B) ** 2).sum(2)
    cost = cost + 0.3 * cost.mean()

    def way(start, end):
        c = np.full((H, o), np.inf)
        c[0] = cost[0] if start is None else np.where(np.arange(o) == start, cost[0], np.inf)
        for y in range(1, H):
            p = np.pad(c[y - 1], 1, constant_values=np.inf)
            c[y] = cost[y] + np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
        x = [int(np.argmin(c[-1])) if end is None else end]
        for y in range(H - 2, -1, -1):
            lo = max(0, x[-1] - 1)
            x.append(lo + int(np.argmin(c[y, lo:x[-1] + 2])))
        return np.array(x[::-1])

    k = int(np.clip(way(None, None)[H // 2], 4, o - 5))  # start and end at one place: the cut itself repeats too
    x = way(k, k)
    soft = max(2, o // 24)
    keep = np.clip((np.arange(o)[None] - x[:, None]) / soft / 2 + 0.5, 0, 1)
    ramp = np.clip(np.arange(o) / soft, 0, 1) * np.clip((o - 1 - np.arange(o)) / soft, 0, 1)  # whole edge columns stay whole
    keep = np.where(np.arange(o) < o / 2, keep * ramp, 1 - (1 - keep) * ramp)[..., None]
    out = a[:, :W - o].copy()
    out[:, :o] = A * keep + B * (1 - keep)
    return out


def mend(img, part=0.2):
    a = np.asarray(img.convert("RGB"), float)
    H, W = a.shape[:2]  # one side darker than the other would show as stripes: take the even slope of light out
    y, x = np.mgrid[0:H, 0:W]
    m = np.stack([np.ones(H * W), x.ravel() / W - 0.5, y.ravel() / H - 0.5], 1)
    slope = (m @ np.linalg.lstsq(m[::7], a.mean(2).ravel()[::7], rcond=None)[0]).reshape(H, W)
    a = a * (slope.mean() / np.maximum(slope, slope.mean() / 3))[..., None]
    a = cut_side(a, part)
    return Image.fromarray(np.clip(cut_side(a.transpose(1, 0, 2), part).transpose(1, 0, 2), 0, 255).round().astype(np.uint8))


def check(img, proof=None):
    """The step over the edge may not be bigger than the steps inside the picture. Returns True when it repeats."""
    a, good = np.asarray(img.convert("RGB"), float), True
    for name, b in (("left/right", a), ("top/bottom", a.transpose(1, 0, 2))):
        n = b.shape[0] // 16 * 16
        step = np.abs(np.roll(b, -1, 1) - b).mean(2)[:n].reshape(16, -1, b.shape[1]).mean(1)  # 16 pieces along the edge
        edge, inside = step[:, -1], step[:, :-1]
        most, usual = np.percentile(inside, 99.5), np.median(inside)
        ok = edge.max() <= most * 1.15 + 1 and edge.mean() <= np.percentile(inside.mean(0), 99) * 1.15 + 1
        good &= bool(ok)
        print(f"  {name}: step over the edge {edge.mean():.1f}, worst piece {edge.max():.1f}; inside usual {usual:.1f}, strong {most:.1f} -> {'no seam' if ok else 'SEAM'}")
    if proof:
        w, h = img.size
        moved = Image.fromarray(np.roll(a, (h // 2, w // 2), (0, 1)).astype(np.uint8))
        s = Image.new("RGB", (1620, 800), "white")
        s.paste(moved.resize((800, 800 * h // w), Image.LANCZOS), (0, 0))
        small = img.convert("RGB").resize((267, 267 * h // w), Image.LANCZOS)
        for i in range(9):
            s.paste(small, (820 + i % 3 * 267, i // 3 * small.height))
        s.save(proof)
    return good


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    rnd, n = np.random.default_rng(4), 720  # heather in bloom: thousands of small strokes, darker on the left
    from PIL import ImageDraw
    im = Image.new("RGB", (n, n), "#24331f")
    d = ImageDraw.Draw(im)
    for i in range(11000):
        x, y, t, r = rnd.random() * n, rnd.random() * n, rnd.random() * 1.6 - 2.4, 5 + 9 * rnd.random()
        far = i / 11000
        c = [(58, 84, 44), (92, 120, 58), (150, 84, 140), (196, 120, 176), (226, 170, 206)][min(4, int(far * 3.2 + rnd.random() * 1.8))]
        d.line((x, y, x + r * np.cos(t), y + r * np.sin(t)), fill=tuple(int(q * (0.55 + 0.5 * far)) for q in c), width=int(3 + 2 * rnd.random()))
    a = np.asarray(im, float) * np.linspace(0.65, 1.2, n)[None, :, None]
    raw = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    raw.save(out / "raw.png")
    print("a picture that does not repeat (must say SEAM)")
    ok = not check(raw, out / "raw-proof.png")
    fixed = mend(raw)
    fixed.save(out / "mended.png")
    print("the same, mended")
    ok &= check(fixed, out / "mended-proof.png")
    print("good" if ok else "BAD", "- look at the proof pictures in", out)
    return 0 if ok else 1


def main(a):
    if len(a) == 2 and a[0] == "demo":
        return demo(Path(a[1]))
    if len(a) >= 2 and a[0] == "check":
        if len(a) > 2:
            apart(a[2], a[1])
        return 0 if check(Image.open(a[1]), a[2] if len(a) > 2 else None) else 1
    if len(a) >= 3 and a[0] == "mend":
        apart(a[2], a[1])
        im, part = Image.open(a[1]), float(a[3]) if len(a) > 3 else 0.2
        if min(im.size) < 64 or not 0.05 <= part <= 0.4:
            sys.exit("the picture must be 64 pixels or more, part between 0.05 and 0.4")
        im = mend(im, part)
        im.save(a[2])
        print("saved", a[2], im.size)
        return 0 if check(im) else 1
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
