#!/usr/bin/env python3
"""Is this character readable when small? Makes a test sheet and measures it.

  python3 scripts/silhouette_sheet.py demo OUT_FOLDER
  python3 scripts/silhouette_sheet.py sheet OUT.png hero.png [foe.png ...] [--dark 1b2140] [--light b9cbc6] [--size 48]

Each picture shows one whole figure. Clear background is best; else the colour of the upper left corner is taken away.
--dark and --light: the darkest and lightest background of your game. --size: height of the figure in the game, in pixels.
Every row: colour, black, grey, the game size (zoomed, on dark and light), true sizes, numbers. Exit 1 if a figure is WEAK."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

LIMITS = {"fill": 0.66, "sticks": 0.18, "thin": 0.10, "steps": 35.0, "apart": 22.0, "twin": 0.78}


def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def light(a):
    """Lightness as the eye sees it, 0 black to 100 white (CIE L*)."""
    c = np.asarray(a, float)[..., :3] / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = c @ np.array([0.2126, 0.7152, 0.0722]); return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def cut_out(path):
    im = Image.open(path).convert("RGBA"); a = np.array(im)
    if a[..., 3].min() > 250:                          # no clear background: take the corner's colour away, from the edges inwards
        key = tuple(map(int, a[0, 0, :3])); flat = Image.fromarray(a[..., :3].copy()); mark = (1, 254, 3) if key != (1, 254, 3) else (254, 1, 3)
        w, h = flat.size
        for xy in [(x, y) for x in range(0, w, 8) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 8) for x in (0, w - 1)]:
            if np.abs(np.array(flat.getpixel(xy), int) - np.array(key, int)).sum() < 60: ImageDraw.floodfill(flat, xy, mark, thresh=60)
        away = (np.array(flat) == mark).all(2)
        if max(key) - min(key) > 180: away |= np.abs(a[..., :3].astype(int) - np.array(key, int)).sum(2) < 60     # loud key colour: holes too
        a[..., 3] = np.where(away, 0, 255)
    solid = Image.fromarray(np.where(a[..., 3] > 127, 255, 0).astype(np.uint8)); box = solid.getbbox()
    if not box: sys.exit(f"{path}: nothing in the picture")
    if box[2] - box[0] > 4 * (box[3] - box[1]): sys.exit(f"{path}: over 4 times as wide as high. Is it a whole sheet? One picture, one figure")
    near = np.array(solid.filter(ImageFilter.MaxFilter(5))) > 0; a[..., 3] = np.where(near, a[..., 3], 0)      # smoke and glow are not the figure
    return Image.fromarray(a).crop(box)


def scaled(im, height, how=Image.LANCZOS): return im.resize((max(1, round(im.width * height / im.height)), height), how)


def mask(im): return np.array(im)[..., 3] > 127


def hull_area(m):
    ys = np.where(m.any(1))[0]; pts = sorted({(int(x), int(y)) for y in ys for x in (np.argmax(m[y]), m.shape[1] - np.argmax(m[y][::-1]))} |
                                             {(int(x), int(y) + 1) for y in ys for x in (np.argmax(m[y]), m.shape[1] - np.argmax(m[y][::-1]))})
    def half(p):
        o = []
        for q in p:
            while len(o) > 1 and (o[-1][0]-o[-2][0])*(q[1]-o[-2][1]) - (o[-1][1]-o[-2][1])*(q[0]-o[-2][0]) <= 0: o.pop()
            o.append(q)
        return o[:-1]
    h = half(pts) + half(pts[::-1]); return abs(sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(h, h[1:] + h[:1]))) / 2


def measure(im, size, dark, bright):
    m = mask(scaled(im, 400))
    unit = 400 / size; k = int(unit * 2) | 1                                                         # parts under 2 game pixels
    pad = Image.fromarray(np.pad(m, k).astype(np.uint8) * 255); kept = np.array(pad.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))) > 0
    small = np.array(scaled(im, size)); l = light(small)[small[..., 3] > 127]; r = {
        "fill": m.mean(), "sticks": 1 - m.sum() / hull_area(m),
        "thin": 1 - kept.sum() / m.sum(), "steps": np.percentile(l, 90) - np.percentile(l, 10),
        # on each background a good third of the figure must be clearly lighter or darker than it
        "apart": min(np.percentile(np.abs(l - float(light(np.array(rgb(b))))), 65) for b in (dark, bright))}
    say = {"fill": "fills {:.0%} of its box (66% or less)", "sticks": "gaps and parts that stick out {:.0%} (18% or more)",
           "thin": "parts thinner than 2 px: {:.0%} (10% or less)",
           "steps": "from dark to light {:.0f} steps of 100 (35 or more)", "apart": "stands off the background by {:.0f} (22 or more)"}
    lower = ("fill", "thin")
    return r, [((r[k] <= LIMITS[k]) if k in lower else (r[k] >= LIMITS[k]), say[k].format(r[k])) for k in say]


def alike(a, b):
    """How much of two black shapes is the same when both stand on the same spot at the same height (1 = twins)."""
    def place(im):
        m = mask(scaled(im, 200)); c = int((m.sum(0) * np.arange(m.shape[1])).sum() / m.sum()); o = np.zeros((200, 1600), bool)
        o[:, 800 - c:800 - c + m.shape[1]] = m; return o
    x, y = place(a), place(b); return (x & y).sum() / (x | y).sum()


def sheet(paths, out, dark="1b2140", bright="b9cbc6", size=48):
    pics = [cut_out(p) for p in paths]; f, s = ImageFont.load_default(19), ImageFont.load_default(16); row = 330; top = 40
    im = Image.new("RGB", (1690, top + row * len(pics)), "#e6e8e2"); d = ImageDraw.Draw(im); good = True
    for x, word in ((130, "colour"), (380, "black"), (620, "grey"), (860, f"{size} px, zoomed"), (1120, "true sizes")): d.text((x, 20), word, "#30354a", f, anchor="mm")
    def paste(pic, cx, bottom): im.paste(pic, (int(cx - pic.width / 2), int(bottom - pic.height)), pic)
    for i, (p, pic) in enumerate(zip(paths, pics)):
        y = top + i * row; b = y + 280; big = scaled(pic, 240) if pic.width < pic.height * 0.98 else pic.resize((235, round(pic.height * 235 / pic.width)), Image.LANCZOS)
        a = np.array(big); black = a.copy(); black[..., :3] = 12; black[..., 3] = np.where(a[..., 3] > 127, 255, 0)
        l = (light(a) * 2.55).astype(np.uint8); gray = np.dstack([l, l, l, a[..., 3]])
        paste(big, 130, b); paste(Image.fromarray(black), 380, b); paste(Image.fromarray(gray), 620, b)
        small = scaled(pic, size); z = max(1, min(210 // size, 125 // small.width)); zoom = small.resize((small.width * z, small.height * z), Image.NEAREST)
        for k, c in enumerate((dark, bright)):
            d.rectangle([740 + k * 128, y + 10, 740 + k * 128 + 127, b + 10], fill=rgb(c)); paste(zoom, 804 + k * 128, b)
            d.rectangle([1010, y + 10 + k * 138, 1250, y + 142 + k * 138], fill=rgb(c)); x = 1018
            for h in (96, 64, 48, 32, 24):
                t = scaled(pic, h) if pic.width <= pic.height else scaled(pic, round(h * pic.height / pic.width)); w = t.width
                if x + w < 1250: im.paste(t, (x, y + 132 + k * 138 - t.height), t)
                x += w + 5
        _, words = measure(pic, size, dark, bright); fails = sum(not ok for ok, _ in words)
        for q, other in zip(paths, pics):
            if q != p and alike(pic, other) > LIMITS["twin"]: words.append((False, f"shape {alike(pic, other):.0%} the same as {os.path.basename(q)}")); fails += 1
        d.text((1275, y + 14), f"{os.path.basename(p)}: {'GOOD' if fails == 0 else 'WEAK'}", "#17182e", ImageFont.load_default(22)); good &= fails == 0
        for n, (ok, w) in enumerate(words): d.text((1275, y + 56 + n * 30), ("ok     " if ok else "mend ") + w, "#2c5a45" if ok else "#b0322c", s)
        print(f"{p}: {'GOOD' if fails == 0 else 'WEAK'}"); [print("   ", "ok  " if ok else "mend", w) for ok, w in words]
    im.save(out); return good


def demo(out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import draw_hero
    os.makedirs(out, exist_ok=True); draw_hero.hero("front").save(f"{out}/hero.png"); draw_hero.weak().save(f"{out}/first_try.png")
    a = sheet([f"{out}/hero.png"], f"{out}/hero_sheet.png"); b = sheet([f"{out}/first_try.png"], f"{out}/first_try_sheet.png")
    sheet([f"{out}/hero.png", f"{out}/first_try.png"], f"{out}/both.png")
    ok = a and not b; print("PASS: the hero is readable, the first try is not" if ok else "FAIL: the test does not tell them apart"); return ok


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]
    if len(v) == 2 and v[0] == "demo": sys.exit(0 if demo(v[1]) else 1)
    if len(v) < 3 or v[0] != "sheet": sys.exit(__doc__)
    opt = {}
    if v and v[-1] in ("--dark", "--light", "--size"): sys.exit(f"{v[-1]} needs a word or a number behind it")
    for k in ("--dark", "--light", "--size"):
        if k in v: i = v.index(k); opt[k[2:]] = v[i + 1]; del v[i:i + 2]
    sys.exit(0 if sheet(v[2:], v[1], opt.get("dark", "1b2140"), opt.get("light", "b9cbc6"), int(opt.get("size", 48))) else 1)
