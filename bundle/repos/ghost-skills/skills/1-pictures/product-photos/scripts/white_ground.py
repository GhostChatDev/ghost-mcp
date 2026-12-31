#!/usr/bin/env python3
"""A phone photo on white paper comes out grey, yellow and darker on one side. This makes the paper white again.

  python3 white_ground.py demo OUT_FOLDER             a jar "photographed" badly, mended, compared with the truth
  python3 white_ground.py mend photo.jpg out.jpg [size] [part]   square picture, e.g. 2000, thing fills part 0.82 of it
  python3 white_ground.py check picture.jpg           ground white? thing big enough, in the middle, not cut off?
The paper is the measure: its light is worked out over the whole picture and divided away. The thing itself is not
repainted, only its light is set right, so its colours come nearer to the truth and its soft shadow stays.
It needs: one thing, plain white or light grey paper to all four edges, no paper that is nearly black or has a pattern.
A white or cream thing on white paper is refused: it would be bleached. Needs Python 3.10, numpy, Pillow.
"""
import math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

to_light = lambda a: np.where(a <= 0.04045, a / 12.92, ((np.maximum(a, 0) + 0.055) / 1.055) ** 2.4)
to_screen = lambda a: np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 0.0031308) ** (1 / 2.4) - 0.055)


def terms(h, w):
    y, x = np.mgrid[0:h, 0:w]
    x, y = x / w * 2 - 1, y / h * 2 - 1
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, y ** 3, x * x * y, x * y * y], 2)


def paper_light(small):
    """The light on the paper everywhere, also behind the thing. small: light values, h x w x 3."""
    h, w = small.shape[:2]
    T, L = terms(h, w), np.log(np.maximum(small, 0.004))
    e = max(2, int(min(h, w) * 0.05))
    use = np.zeros((h, w), bool)
    use[:e] = use[-e:] = use[:, :e] = use[:, -e:] = True
    first = 6  # start with a simple slope from the edge, then take in all paper that fits
    for step in range(9):
        n = first if step < 3 else 10
        c = np.linalg.lstsq(T[use][:, :n], L[use], rcond=None)[0]
        off = L - T[..., :n] @ c
        a, b = off.max(2), off.min(2)
        use = (b > (-0.13 if step < 3 else -0.05)) & (a < (0.13 if step < 3 else 0.05))
        if use.mean() < 0.12:
            return None, None
    return c, use


def flatten(img):
    """The same photo with even, white light. Returns (picture as light values 0..1, trouble)."""
    a = to_light(np.asarray(img.convert("RGB"), np.float32) / 255)
    s = img.convert("RGB")
    s.thumbnail((240, 240), Image.BOX)
    small = to_light(np.asarray(s, np.float32) / 255)
    c, use = paper_light(small)
    if c is None:
        return a, "no plain paper found up to the edges: photograph it again on one big sheet"
    light = np.exp(terms(*a.shape[:2]) @ c).astype(np.float32)
    edge = np.concatenate([light[0], light[-1], light[:, 0], light[:, -1]])
    print(f"  paper before: darkest {to_screen(edge.min()) * 255:.0f}, lightest {to_screen(edge.max()) * 255:.0f} of 255; warm by {to_screen(edge.mean(0))[0] * 255 - to_screen(edge.mean(0))[2] * 255:.0f}")
    if to_screen(edge.mean(0))[0] - to_screen(edge.mean(0))[2] > .2: print("  note: the ground is strongly coloured. Was it white paper? If not, the colours of the thing are wrong now")
    trouble = "the paper is very dark in places: more light, or the colours get coarse" if edge.min() < 0.06 else ""
    a = np.clip(a / light * 1.02, 0, 1)
    pure = np.clip((a.min(2, keepdims=True) - 0.76) / 0.2, 0, 1)  # what is nearly white paper becomes white paper
    return a + (1 - a) * pure * pure * (3 - 2 * pure), trouble


def find(a):
    """Box of the thing: darker or more coloured than white paper with its soft shadow."""
    s = Image.fromarray((to_screen(np.clip(a, 0, 1)) * 255).astype(np.uint8))
    k = max(1, max(s.size) / 500)
    q = np.asarray(s.resize((max(1, int(s.width / k)), max(1, int(s.height / k))), Image.BOX).filter(ImageFilter.MedianFilter(5)), float)
    thing = (np.ptp(q, 2) > 26) | (q.mean(2) < 165)
    ys, xs = np.where(thing.sum(1) > 2)[0], np.where(thing.sum(0) > 2)[0]
    if not len(ys) or not len(xs):
        return None
    pale = q.min(2) < 249  # not paper, but too light to count as the thing: a shadow, or a white thing nobody saw
    pale[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] = False
    find.pale = pale.sum() / ((ys[-1] + 1 - ys[0]) * (xs[-1] + 1 - xs[0]))
    return [int(v * k) for v in (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1)]


def square(a, size, part):
    """Put the thing in the middle of a white square; the longer side fills "part" of it."""
    box = find(a)
    if not box:
        return a, "no thing found on the paper"
    if find.pale > 0.55:
        return a, "no thing found whole: much of it is as light as the paper. White things need a grey card behind them, not this script"
    x0, y0, x1, y1 = box
    side = max(x1 - x0, y1 - y0) / part
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    im = Image.fromarray((to_screen(a) * 255 + 0.5).astype(np.uint8))
    sq = Image.new("RGB", (round(side), round(side)), "white")
    sq.paste(im, (round(side / 2 - cx), round(side / 2 - cy)))
    note = f"only {side:.0f} px of real picture for {size}: go nearer or ask for a smaller size" if side < size * 0.6 else ""
    v = to_light(np.asarray(sq.resize((size, size), Image.LANCZOS), np.float32) / 255)
    q = np.minimum(np.arange(size), np.arange(size)[::-1]) / size
    keep = np.clip((np.minimum.outer(q, q) - 0.012) / 0.06, 0, 1)[..., None]  # the shadow fades out before the edge
    return 1 - (1 - v) * keep, note


def check(a, name):
    h, w = a.shape[:2]
    v, e, bad = to_screen(a) * 255, max(2, min(h, w) // 40), []
    rim = np.concatenate([v[:e].reshape(-1, 3), v[-e:].reshape(-1, 3), v[:, :e].reshape(-1, 3), v[:, -e:].reshape(-1, 3)])
    white = (rim.min(1) >= 250).mean()
    if white < 0.97:
        bad.append(f"only {white:.0%} of the edge is white")
    box = find(a)
    if box:
        x0, y0, x1, y1 = box
        part, off = max((x1 - x0) / w, (y1 - y0) / h), max(abs((x0 + x1) / 2 / w - 0.5), abs((y0 + y1) / 2 / h - 0.5))
        if min(x0, y0, w - x1, h - y1) < 0.01 * w:
            bad.append("the thing touches the edge")
        if part < 0.7:
            bad.append(f"the thing fills only {part:.0%}, 75 to 90% sells better")
        if off > 0.03:
            bad.append(f"the thing is {off:.0%} out of the middle")
        print(f"  {name}: {'BAD ' + '; '.join(bad) if bad else 'good'} (edge white {white:.0%}, thing fills {part:.0%})")
    else:
        bad.append("nothing found")
        print(f"  {name}: BAD nothing found on the ground")
    return not bad


def jar(n):
    """The truth: a jar of plum jam on perfectly lit paper, as light values, and where the jar stands."""
    k = 2
    im = Image.new("RGB", (n * k, n * k), "white")
    u = n * k / 1000
    sh = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh).ellipse((300 * u, 760 * u, 800 * u, 860 * u), fill=120)
    im.paste("#6d6a72", mask=sh.filter(ImageFilter.GaussianBlur(22 * u)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((330 * u, 330 * u, 670 * u, 820 * u), 60 * u, fill="#5b1a35")
    y, x = np.mgrid[0:n * k, 0:n * k] / u
    a = np.asarray(im, np.float32).copy()
    inside = np.abs(a - (0x5b, 0x1a, 0x35)).max(2) < 8
    t = (x - 500) / 170
    glass = 1.0 - 0.5 * np.abs(t) ** 3 + 0.9 * np.exp(-((t + 0.62) / 0.07) ** 2) + 0.35 * np.exp(-((t - 0.7) / 0.05) ** 2)
    a[inside] = np.clip(a[inside] * glass[inside][:, None] + 14 * np.exp(-((t[inside] + 0.62) / 0.07) ** 2)[:, None], 0, 255)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((318 * u, 230 * u, 682 * u, 345 * u), 22 * u, fill="#d8a441")
    for i in range(24):
        q = 500 + 180 * math.sin((i - 11.5) / 24 * math.pi)
        d.line((q * u, 238 * u, q * u, 337 * u), fill="#b9852d", width=int(4 * u))
    d.rectangle((331 * u, 440 * u, 669 * u, 700 * u), fill="#f4ead6")
    d.rectangle((331 * u, 452 * u, 669 * u, 460 * u), fill="#5b1a35")
    d.rectangle((331 * u, 680 * u, 669 * u, 688 * u), fill="#5b1a35")
    for s, yy, t in ((74, 530, "PLUM"), (30, 592, "with a little clove"), (30, 640, "250 g")):
        d.text((500 * u, yy * u), t, font=ImageFont.load_default(int(s * u)), fill="#5b1a35", anchor="mm")
    m = np.zeros((n, n), bool)
    m[int(n * 0.25):int(n * 0.8), int(n * 0.35):int(n * 0.65)] = True
    return to_light(np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255), m


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    true, m = jar(1000)
    y, x = np.mgrid[0:1000, 0:1000] / 1000
    light = (0.24 + 0.42 * np.exp(-((x - 0.1) ** 2 + (y - 0.15) ** 2) / 0.8))[..., None] * np.array([1.08, 0.96, 0.7])  # a lamp from the left
    photo = np.clip(true * light, 0, 1) + np.random.default_rng(3).normal(0, 0.004, true.shape)
    Image.fromarray((np.clip(to_screen(photo), 0, 1) * 255).astype(np.uint8)).save(out / "photo.jpg", quality=90)
    mended, trouble = flatten(Image.open(out / "photo.jpg"))
    miss = lambda a: np.abs(to_screen(a) - to_screen(true))[m].mean() * 255
    print(f"  colours of the jar are wrong by {miss(photo):.0f} steps before, {miss(mended):.0f} after")
    done, note = square(mended, 1200, 0.82)
    pic = Image.fromarray((to_screen(done) * 255 + 0.5).astype(np.uint8))
    pic.save(out / "mended.jpg", quality=93)
    ok = not trouble and not note and miss(mended) < 8 and miss(mended) < miss(photo) / 4
    print("the photo as it came (must say BAD)")
    ok &= not check(to_light(np.asarray(Image.open(out / "photo.jpg"), np.float32) / 255), "photo.jpg")
    ok &= check(to_light(np.asarray(Image.open(out / "mended.jpg"), np.float32) / 255), "mended.jpg")
    s = Image.new("RGB", (1620, 800), "#3a3a44")
    s.paste(Image.open(out / "photo.jpg").resize((800, 800)), (0, 0))
    s.paste(pic.resize((800, 800)), (820, 0))
    s.save(out / "before-after.png")
    print("good" if ok else "BAD", "- look at", out / "before-after.png")
    return 0 if ok else 1


def main(a):
    if len(a) == 2 and a[0] == "demo":
        return demo(Path(a[1]))
    if len(a) >= 3 and a[0] == "mend":
        apart(a[2], a[1])
        mended, trouble = flatten(ImageOps.exif_transpose(Image.open(a[1])))
        done, note = square(mended, int(a[3]) if len(a) > 3 else 2000, min(0.85, float(a[4])) if len(a) > 4 else 0.82)
        if "no plain paper" in trouble or note.startswith("no thing"):
            print("  BAD nothing saved:", trouble or note)
            return 1
        Image.fromarray((to_screen(done) * 255 + 0.5).astype(np.uint8)).save(a[2], quality=93)
        for t in filter(None, (trouble, note)):
            print("  look out:", t)
        return 0 if check(done, Path(a[2]).name) and not trouble else 1
    if len(a) == 2 and a[0] == "check":
        return 0 if check(to_light(np.asarray(ImageOps.exif_transpose(Image.open(a[1])).convert("RGB"), np.float32) / 255), Path(a[1]).name) else 1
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
