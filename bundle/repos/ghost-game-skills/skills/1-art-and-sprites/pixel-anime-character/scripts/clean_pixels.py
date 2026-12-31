#!/usr/bin/env python3
"""Brings a picture that only looks like pixel art (big soft squares, hundreds of colours) back to real pixels. Needs numpy and Pillow.
  python3 clean_pixels.py clean IN.png OUT.png                      finds the size of a square, takes one colour of each, cuts the colours down
  python3 clean_pixels.py clean IN.png OUT.png size=8.2 colours=32 palette=figure.png ground=#8f8580 near=0.05
  python3 clean_pixels.py demo OUT                                  our own figure, enlarged 9.37 times, blurred, with noise and JPEG dirt, and back again
size: if the guess is wrong. colours: the most there may be (default 40). palette: a clean picture or a file with one #rrggbb a line whose colours
are taken. ground: flat background, else the colour of the border; ground=keep leaves it in. near: colours closer than this become one (0.035)."""
import io, os, sys
import numpy as np
from PIL import Image, ImageFilter


def lab(rgb):
    """OKLab: distances in it are near to what the eye sees."""
    c = np.asarray(rgb, float) / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.cbrt(c @ np.array([[0.4122, 0.2119, 0.0883], [0.5363, 0.6807, 0.2817], [0.0515, 0.1074, 0.6300]]))
    return m @ np.array([[0.2105, 1.9780, 0.0259], [0.7936, -2.4286, 0.7828], [-0.0041, 0.4506, -0.8087]])


def edges(rgb, axis):
    """How much changes between each line and the next, along one side of the picture."""
    d = np.abs(np.diff(rgb.astype(float), axis=axis)).sum(2); e = np.clip(d - 18, 0, 120).mean(1 - axis)          # small steps are noise and JPEG blocks
    return e - np.convolve(np.pad(e, 15, mode="edge"), np.ones(31) / 31, "valid")


def comb(e, size):
    """(how well lines `size` apart hit the edges, where the first one lies)"""
    starts = np.arange(0, size, 0.5); at = starts[:, None] + np.arange(int((len(e) - 1 - size) / size)) * size
    i = at.astype(int); part = at - i; score = (e[i] * (1 - part) + e[i + 1] * part).mean(1); return float(score.max()), float(starts[score.argmax()])


def find_size(rgb, low=3.0, high=40.0):
    """The size of a square in the picture, both ways together: the smallest one that hits nearly as many edges as the best."""
    ex, ey = edges(rgb, 1), edges(rgb, 0); high = min(high, min(rgb.shape[:2]) / 12)
    tries = np.arange(low, high, 0.05); score = np.array([comb(ex, s)[0] + comb(ey, s)[0] for s in tries]); top = score.max()
    if top <= 0: sys.exit("no squares found: give size=...")
    first = next(i for i in range(len(tries)) if score[i] >= 0.72 * top); near = slice(max(0, first - 4), first + 14)
    rough = tries[near][score[near].argmax()]; fine = np.arange(rough - 0.06, rough + 0.06, 0.005)
    return float(fine[np.argmax([comb(ex, s)[0] + comb(ey, s)[0] for s in fine])])


def lines(e, size, length):
    """Places of the grid lines. Each may move by a sixth of a square to the edge that is really there: made pictures drift."""
    start = comb(e, size)[1] + 1; at = list(np.arange(start, length - size * 0.4, size)); out = []
    for a in at:
        lo, hi = int(max(0, a - 1 - size / 6)), int(min(len(e), a + size / 6 + 1)); near = e[lo:hi]
        out.append(lo + int(near.argmax()) + 1.0 if len(near) and near.max() > 0.5 * e.max() else a)
    if out[0] > size * 0.6: out.insert(0, max(0.0, out[0] - size))
    if length - out[-1] > size * 0.6: out.append(min(float(length), out[-1] + size))
    return out


def sample(rgb, size):
    """One colour for each square: the middle value of its inner part, so that soft edges do not count."""
    xs, ys = lines(edges(rgb, 1), size, rgb.shape[1]), lines(edges(rgb, 0), size, rgb.shape[0]); out = np.zeros((len(ys) - 1, len(xs) - 1, 3))
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            a, b, c, d = xs[i], xs[i + 1], ys[j], ys[j + 1]; m = 0.32
            box = rgb[int(c + (d - c) * m):max(int(c + (d - c) * m) + 1, int(np.ceil(d - (d - c) * m))), int(a + (b - a) * m):max(int(a + (b - a) * m) + 1, int(np.ceil(b - (b - a) * m)))]
            out[j, i] = np.median(box.reshape(-1, 3), axis=0)
    return out


def unmix(small):
    """Takes out what blur has carried over from the four neighbours. How much that is: the amount that leaves the fewest colours."""
    p = np.pad(small, ((1, 1), (1, 1), (0, 0)), mode="edge"); round_it = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    tries = [np.clip((small - leak * round_it) / (1 - 4 * leak), 0, 255) for leak in np.arange(0, 0.075, 0.0075)]
    return min(tries, key=lambda t: len(np.unique(np.round(lab(t).reshape(-1, 3) / 0.02), axis=0)))


def cut_ground(small, ground):
    """True where the figure is. Ground goes that hangs together with the border, and holes of 4 squares or more in exactly its colour."""
    border = np.concatenate([small[0], small[-1], small[:, 0], small[:, -1]])
    g = np.median(border, axis=0) if ground is None else np.array([int(ground[k:k + 2], 16) for k in (1, 3, 5)], float)
    far = np.sqrt(((lab(small) - lab(g)) ** 2).sum(2)); h, w = far.shape; out = np.zeros((h, w), bool)
    def spread(y, x, like):
        seen, todo = {(y, x)}, [(y, x)]
        while todo:
            y, x = todo.pop()
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= q[0] < h and 0 <= q[1] < w and like[q] and not out[q] and q not in seen: seen.add(q); todo.append(q)
        return seen
    for limit, least in ((0.035, 1), (0.018, 4)):
        for y, x in np.argwhere(far < limit):
            if not out[y, x] and (least > 1 or y in (0, h - 1) or x in (0, w - 1)):
                part = spread(int(y), int(x), far < limit)
                if len(part) >= least: out[tuple(np.array(list(part)).T)] = True
    return ~out


def few_colours(pixels, most, near):
    """The two nearest colours become one, again and again, until none are nearer than `near` and there are no more than `most`."""
    _, belongs = np.unique(np.round(lab(pixels) / 0.012), axis=0, return_inverse=True); belongs = belongs.reshape(-1)          # first what is as good as the same
    cols = np.array([pixels[belongs == g].mean(0) for g in range(belongs.max() + 1)]); count = np.bincount(belongs).astype(float); point = lab(cols)
    dist = np.sqrt(((point[:, None] - point[None]) ** 2).sum(2)); np.fill_diagonal(dist, 9)
    left = len(cols)
    while left > 1:
        i, j = np.unravel_index(dist.argmin(), dist.shape)
        if dist[i, j] > near and left <= most: break
        cols[i] = (cols[i] * count[i] + cols[j] * count[j]) / (count[i] + count[j]); count[i] += count[j]; belongs[belongs == j] = i
        dist[j, :] = 9; dist[:, j] = 9; alive = dist[i] < 9; point[i] = lab(cols[i]); d = np.sqrt(((point - point[i]) ** 2).sum(1)); d[~alive] = 9; d[i] = 9; dist[i] = d; dist[:, i] = d; left -= 1
    out = np.zeros_like(pixels)
    for g in np.unique(belongs): out[belongs == g] = np.median(pixels[belongs == g], axis=0)        # the middle one, not the mean: no mud
    return out


def clean(rgb, size=None, most=40, palette=None, ground=None, near=0.035):
    """(picture with alpha, size of a square found)"""
    size = size or find_size(rgb); small = unmix(sample(rgb, size)); inside = np.ones(small.shape[:2], bool) if ground == "keep" else cut_ground(small, ground); pix = small[inside]
    if palette is None: pix = few_colours(pix, most, near)
    else: pix = palette[np.concatenate([np.sqrt(((lab(part)[:, None] - lab(palette)[None]) ** 2).sum(2)).argmin(1) for part in np.array_split(pix, 1 + len(pix) // 2000)])]
    out = np.zeros((*small.shape[:2], 4), np.uint8); out[inside] = np.concatenate([np.round(pix), np.full((len(pix), 1), 255)], 1); return out, size


def read_palette(path):
    if path.endswith((".hex", ".txt")): return np.array([[int(l.strip().lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)] for l in open(path) if l.strip()], float)
    a = np.asarray(Image.open(path).convert("RGBA")); return np.unique(a[a[..., 3] > 0][:, :3], axis=0).astype(float)


def crop(a):
    ys, xs = np.nonzero(a[..., 3]); return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def same(a, b, off):
    """How many of 100 pixels of the figure are the same: solid in both, and no channel further off than `off`."""
    a, b = crop(a), crop(b)
    if a.shape != b.shape: return 0.0
    use = (a[..., 3] > 0) | (b[..., 3] > 0); return 100 * float(((a[..., 3] == b[..., 3]) & (np.abs(a[..., :3].astype(int) - b[..., :3]).max(2) <= off))[use].mean())


def demo(out):
    import figure
    os.makedirs(out, exist_ok=True); bad = []; rng = np.random.default_rng(4); shown = []
    for name, hair, zoom, blur in (("coat", "bob", 9.37, 2.0), ("robe", "long", 7.0, 1.6), ("armour", "spiky", 12.6, 3.0)):
        good = figure.crop(figure.figure(name, hair, "calm")[0], 5); im = Image.new("RGB", good.shape[1::-1], (143, 133, 128)); im.paste(Image.fromarray(good), (0, 0), Image.fromarray(good))
        w, h = (round(v * zoom) for v in im.size); im = im.resize((im.width * 40, im.height * 40), 0).resize((w, h), Image.BOX).filter(ImageFilter.GaussianBlur(blur))
        soft = np.clip(np.asarray(im, float) + rng.normal(0, 4, (h, w, 3)), 0, 255).astype(np.uint8); box = io.BytesIO(); Image.fromarray(soft).save(box, "JPEG", quality=90); soft = np.asarray(Image.open(box).convert("RGB"))
        back, size = clean(soft); known, _ = clean(soft, palette=np.unique(good[good[..., 3] > 0][:, :3], axis=0).astype(float))
        a, b = same(good, back, 16), same(good, known, 0); n = lambda p: len(np.unique(p[p[..., 3] > 0][:, :3], axis=0))
        print(f"{name}: square {size:.2f} px (true {zoom}), {len(np.unique(soft.reshape(-1, 3), axis=0))} colours -> {n(back)} (true {n(good)}); same pixels {a:.1f} of 100, with the palette given {b:.1f} exactly")
        if min(a, b) < 97 or abs(size - zoom) > 0.1: bad.append(name)
        for f, p in (("made", soft), ("clean", back), ("true", good)): Image.fromarray(p).save(os.path.join(out, f"{name}_{f}.png"))
        shown += [np.dstack([np.asarray(Image.fromarray(soft).resize((good.shape[1] * 6, good.shape[0] * 6), Image.BILINEAR)), np.full((good.shape[0] * 6, good.shape[1] * 6), 255, np.uint8)])] + [np.asarray(Image.fromarray(p).resize((p.shape[1] * 6, p.shape[0] * 6), 0)) for p in (back, good)]
    figure.board(shown, 1, 3, (143, 133, 128), real=False).save(os.path.join(out, "before_after.png")); print("WRONG: " + ", ".join(bad) if bad else "OK"); sys.exit(1 if bad else 0)


def flat(im, size):
    """Without see-through parts: they become one grey, or black lines would melt into black ground."""
    if size * 12 > min(im.size): sys.exit(f"size={size}: too large for a picture of {im.width} x {im.height}")
    im = im.convert("RGBA"); on = Image.new("RGBA", im.size, (143, 133, 128, 255)); on.alpha_composite(im); return on.convert("RGB")


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is not known here" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err)
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    a = sys.argv[1:]; o = dict(x.split("=", 1) for x in a if "=" in x); files = [x for x in a[1:] if "=" not in x]
    for k, v in o.items():
        if k not in ("size", "colours", "palette", "ground", "near"): sys.exit(f"{k}=: not a word I know. There is: size, colours, palette, ground, near")
        if k in ("size", "colours", "near") and not (v.replace(".", "", k != "colours").isdigit() and float(v) > (k == "size")): sys.exit(f"{k}={v}: a number is needed, size more than 1")
        if k == "ground" and v != "keep" and not (len(v) == 7 and v[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in v[1:])): sys.exit(f"ground={v}: write #rrggbb or keep")
    if a[:1] == ["demo"] and files: demo(files[0])
    elif a[:1] == ["clean"] and len(files) == 2:
        pic, size = clean(np.asarray(flat(Image.open(files[0]), float(o.get("size", 0)))), float(o["size"]) if "size" in o else None, int(o.get("colours", 40)), read_palette(o["palette"]) if "palette" in o else None, o.get("ground"), float(o.get("near", 0.035)))
        Image.fromarray(crop(pic)).save(files[1]); print(f"square {size:.2f} px, figure {crop(pic).shape[1]} x {crop(pic).shape[0]} pixels, {len(np.unique(pic[pic[..., 3] > 0][:, :3], axis=0))} colours: {files[1]}" + ("\nvery small: the guess may be wrong, or the picture was clean already. Give size=" if crop(pic).shape[0] < 40 else ""))
    else: sys.exit(__doc__)
