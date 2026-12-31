#!/usr/bin/env python3
"""One picture and one message in 8 shapes: story, post, square, video cover, link, banner, channel, A4 print.

  python3 many_sizes.py demo OUT                       a small whole example, checks itself
  python3 many_sizes.py make PIC.jpg OUT --keep 0.42,0.18,0.63,0.66 \
      --title "Lantern Walk" --line "Friday 8 pm, Old Harbour" [--only story,post] [--font F.ttf]

--keep is the box that must stay whole (head, hands, the thing), as parts of width and height: left,top,right,bottom.
The box goes in the safe middle, the words are set anew beside or above it, gaps are filled softly from the edges.
OUT gets the 8 pictures, sheet.png, sheet-safe.png (safe middle green, kept box yellow, words white), report.txt. Where much
was filled: OUT/paint-out/ with the picture without words and a mask (white = paint here) for a model that can extend.
Needs Python 3.10, numpy, Pillow.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# name: width, height, edges to stay out of (left, top, right, bottom, as parts), what covers them
SHAPES = {
    "story":   (1080, 1920, .07, .14, .07, .20, "name on top, buttons and text field below"),
    "post":    (1080, 1350, .07, .06, .07, .06, "the profile grid trims the sides a little"),
    "square":  (1080, 1080, .07, .07, .07, .07, "also a cover for a song or podcast"),
    "cover":   (1280, 720, .05, .08, .05, .14, "video length sits in the lower right corner"),
    "link":    (1200, 630, .06, .09, .06, .09, "some apps cut it to a square"),
    "banner":  (1500, 500, .26, .09, .04, .09, "the round profile picture covers the lower left"),
    "channel": (2560, 1440, .198, .353, .198, .353, "phones show only the middle strip"),
    "print":   (2551, 3579, .065, .046, .065, .046, "A4 at 300 dpi with 3 mm to cut off all round"),
}
FONTS = ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]


def font(size, path=None):
    p = path or next((p for p in FONTS if os.path.exists(p)), None)
    return ImageFont.truetype(p, int(size)) if p else ImageFont.load_default(int(size))


def lum(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return c @ np.array([.2126, .7152, .0722])


contrast = lambda a, b: (max(a, b) + .05) / (min(a, b) + .05)      # 1 = not to be seen, 4.5 = good to read, 21 = black on white


def place(pic, keep, W, H, who):
    """Scale and shift so that keep fits in the who box, and the picture leaves the smallest gaps."""
    pw, ph = pic.size
    fit = min((who[2] - who[0]) / ((keep[2] - keep[0]) * pw), (who[3] - who[1]) / ((keep[3] - keep[1]) * ph))
    low, best = min(fit, max(W / pw, H / ph, fit * .75)), None
    for s in np.linspace(low, fit, 14):                            # the smallest scale without gaps, else the best
        at, gaps = [], 1.0
        for size, k0, k1, w0, w1, full in ((pw * s, keep[0], keep[2], who[0], who[2], W), (ph * s, keep[1], keep[3], who[1], who[3], H)):
            o = (w0 + w1) / 2 - (k0 + k1) / 2 * size               # kept box in the middle of its place
            lo, hi = w0 - k0 * size, w1 - k1 * size                # it may slide this far and stay inside
            o = float(np.clip(min(max(o, full - size), 0) if size >= full else o, lo, hi))
            at.append(o)
            gaps *= max(0, min(full, o + size) - max(0, o)) / full
        if best is None or gaps > best[0] + .004:
            best = (gaps, s, *at)
    return best[1:]


def fill(pic, s, ox, oy, W, H):
    """Picture on the canvas; gaps carry on from the edge and get softer the further out."""
    im = pic.resize((max(1, round(pic.width * s)), max(1, round(pic.height * s))), Image.LANCZOS)
    a = np.asarray(im)
    ox, oy = round(ox), round(oy)
    xs, ys = np.arange(W) - ox, np.arange(H) - oy
    base = a[np.clip(ys, 0, im.height - 1)][:, np.clip(xs, 0, im.width - 1)].copy()
    smooth = np.asarray(im.filter(ImageFilter.GaussianBlur(6)))    # no single grains drawn out into hairs
    far = smooth[np.clip(ys, 0, im.height - 1)][:, np.clip(xs, 0, im.width - 1)]
    gap = np.maximum(np.maximum(-xs, xs - im.width + 1)[None, :], np.maximum(-ys, ys - im.height + 1)[:, None]).clip(0).astype(np.float32)
    base[gap > 0] = far[gap > 0]
    share = float((gap > 0).mean())
    if share == 0: return Image.fromarray(base), 0.0, gap
    unit, out = min(W, H) / 1000, base.astype(np.float32)
    small = Image.fromarray(base).resize((max(1, W // 4), max(1, H // 4)), Image.BILINEAR)
    for radius, start in ((9, 40), (30, 110), (90, 260)):           # softer in three steps
        soft = np.asarray(small.filter(ImageFilter.GaussianBlur(radius * unit / 4)).resize((W, H), Image.BICUBIC), np.float32)
        m = np.clip((gap - start * unit) / (start * unit + 1), 0, 1)[..., None]
        out += (soft - out) * m
    rng = np.random.default_rng(1)
    out += rng.normal(0, 2.2, (H, W, 1)) * (gap > 0)[..., None]    # a little grain, no stripes in smooth colour
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), share, gap


def wrap(d, text, f, width, even=False):
    """Lines that fit; with even also none with one lonely word, but never a line more."""
    rows, row = [], ""
    for w in text.split():
        t = (row + " " + w).strip()
        if row and d.textlength(t, font=f) > width:
            rows.append(row); row = w
        else: row = t
    rows += [row] if row else []
    if even and len(rows) == 2 and ", " in text and max(d.textlength(t + ",", font=f) for t in text.split(", ", 1)) <= width: return text.replace(", ", ",\n", 1).split("\n")
    if even and len(rows) > 1 and all(d.textlength(r, font=f) <= width for r in rows):
        new = wrap(d, text, f, width * .97, True)
        return new if len(new) == len(rows) and all(d.textlength(r, font=f) <= width * .97 for r in new) else rows
    return rows


def set_words(im, box, title, line, path, way, kept):
    """The biggest type that fits the box; a soft shade behind it only when it is hard to read."""
    d = ImageDraw.Draw(im)
    bw, bh = box[2] - box[0], box[3] - box[1]
    for size in range(int(min(bh * .62, bw * .34)), 8, -1):
        ft, fl = font(size, path), font(max(9, size * .4), path)
        rt, rl = wrap(d, title, ft, bw), wrap(d, line, fl, bw)
        h = len(rt) * size * 1.02 + size * .3 + len(rl) * size * .52
        if h <= bh and len(rt) <= 3 and len(rl) <= 2 and all(d.textlength(r, font=ft) <= bw for r in rt) and all(d.textlength(r, font=fl) <= bw for r in rl):
            break
    rt, rl = wrap(d, title, ft, bw, True), wrap(d, line, fl, bw, True)
    w = max([d.textlength(r, font=ft) for r in rt] + [d.textlength(r, font=fl) for r in rl])
    x, y = box[0], box[1] + (bh - h) / 2
    used = (x, y, x + w, y + h)
    a = np.asarray(im).astype(np.float32)
    area = a[int(y):int(y + h), int(x):int(x + w)].reshape(-1, 3)[::7]
    white = contrast(1, np.percentile(lum(area), 97)) >= contrast(.012, np.percentile(lum(area), 3)) * .6
    few = a[::9, ::9].reshape(-1, 3)                               # shade in the picture's own darkest or lightest colour
    few = few[np.argsort(lum(few))]
    end = (few[:len(few) // 12] if white else few[-(len(few) // 12):]).mean(0)
    ink, shade = ((255, 252, 245), end * .7) if white else ((28, 24, 34), 255 - (255 - end) * .5)
    il, pick, (W, H), strength = float(lum(ink)), 97 if white else 3, im.size, 0.0
    # the shade is full from the edge to the words and runs out slowly, gone where the kept box begins
    at, start, end = {"left": (np.arange(W), used[2] - W * .06, kept[0] + W * .015), "right": (-np.arange(W), -used[0] - W * .06, -kept[2] + W * .015),
                      "top": (np.arange(H), used[3] - H * .02, kept[1] + H * .06), "bottom": (-np.arange(H), -used[1] - H * .02, -kept[3] + H * .06)}[way]
    m = 1 - np.clip((at - start) / max(8, end - start), 0, 1)
    m = m * m * (3 - 2 * m)
    m = np.broadcast_to(m[None, :, None] if way in ("left", "right") else m[:, None, None], (H, W, 1))
    cut = (slice(int(y), int(y + h), 5), slice(int(x), int(x + w), 5))
    look = lambda k: contrast(il, float(np.percentile(lum(a[cut] + (shade - a[cut]) * m[cut] * k), pick)))
    while look(strength) < 5 and strength < .94:
        strength += .04
    con = look(strength)
    if strength: im = Image.fromarray(np.clip(a + (shade - a) * m * strength, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i, r in enumerate(rt):
        d.text((x, y + size * 1.02 * i), r, font=ft, fill=ink)
    y += size * 1.02 * len(rt)
    for i, r in enumerate(rl):
        d.text((x, y + size * (.3 + .52 * i)), r, font=fl, fill=ink)
    return im, used, size, con


def one(pic, keep, name, title, line, path):
    W, H, l, t, r, b, why = SHAPES[name]
    safe = (W * l, H * t, W * (1 - r), H * (1 - b))
    sw, sh, best = safe[2] - safe[0], safe[3] - safe[1], None
    tiny = pic.resize((pic.width // 4, pic.height // 4))            # try the places small, make the best one big
    ways = ["none"] if not (title or line) else ["top", "bottom"] if sh > sw * 1.15 else ["left", "right"] if sw > sh * 1.15 else ["top", "bottom", "left", "right"]
    for way in ways:
        part, gut = (.36, .03) if way in ("top", "bottom") else (.41, .12)
        x0, y0, x1, y1 = safe
        words, who = {
            "none": ((0, 0, 0, 0), safe),
            "top": ((x0, y0, x1, y0 + sh * part), (x0, y0 + sh * (part + gut), x1, y1)),
            "bottom": ((x0, y1 - sh * part, x1, y1), (x0, y0, x1, y1 - sh * (part + gut))),
            "left": ((x0, y0, x0 + sw * part, y1), (x0 + sw * (part + gut), y0, x1, y1)),
            "right": ((x1 - sw * part, y0, x1, y1), (x0, y0, x1 - sw * (part + gut), y1))}[way]
        s, ox, oy = place(tiny, keep, W / 4, H / 4, [v / 4 for v in who])
        im, share, _ = fill(tiny, s, ox, oy, W // 4, H // 4)
        under = np.asarray(im.convert("L").crop([int(v / 4) for v in words]).resize((60, 60))).std() if way != "none" else 0
        score = under / 60 + share * 1.5                           # calm behind the words, little made up
        if best is None or score < best[0]:
            best = (score, way, words, who)
    _, way, words, who = best
    s, ox, oy = place(pic, keep, W, H, who)
    bare, share, gap = fill(pic, s, ox, oy, W, H)
    kept = (ox + keep[0] * pic.width * s, oy + keep[1] * pic.height * s, ox + keep[2] * pic.width * s, oy + keep[3] * pic.height * s)
    im, used, size, con = set_words(bare.copy(), words, title, line, path, way, kept) if way != "none" else (bare, None, 0, 99)
    faults, notes = [], []
    inside = lambda a, z: a[0] >= z[0] - 2 and a[1] >= z[1] - 2 and a[2] <= z[2] + 2 and a[3] <= z[3] + 2
    if not inside(kept, safe): faults.append("kept box leaves the safe middle")
    if used:
        if not inside(used, safe): faults.append("words leave the safe middle")
        if used[0] < kept[2] and used[2] > kept[0] and used[1] < kept[3] and used[3] > kept[1]: faults.append("words lie on the kept box")
        if con < 4.5: faults.append(f"words hard to read ({con:.1f}, wanted 4.5)")
        if size * .4 * 360 / W < 9 and name not in ("print", "channel", "banner"): faults.append("second line under 9 px on a phone: fewer words")
    if share > .2: notes.append("much filled: better paint outwards, see paint-out/")
    if s > 1.6: notes.append(f"picture blown up {s:.1f} times: soft, get a bigger one")
    return dict(name=name, im=im, bare=bare, gap=gap, safe=safe, kept=kept, used=used, share=share, way=way, con=con, s=s, faults=faults, notes=notes, why=why)


def sheet(items, file, marks):
    """All shapes at one height per row, so that they can be compared."""
    rows, W, g = [r for r in (items[:4], items[4:]) if r], 1800, 28
    page = Image.new("RGB", (W, 1700), (236, 233, 228))
    d, y, f = ImageDraw.Draw(page), g, font(20)
    for row in rows:
        h = min(620, int((W - g * (len(row) + 1)) / sum(r["im"].width / r["im"].height for r in row)))
        x = g
        for r in row:
            k = h / r["im"].height
            page.paste(r["im"].resize((round(r["im"].width * k), h), Image.LANCZOS), (x, y))
            for box, col in ((r["safe"], (40, 220, 120)), (r["kept"], (255, 214, 0)), (r["used"], (255, 255, 255))) if marks else ():
                if box: d.rectangle([x + box[0] * k, y + box[1] * k, x + box[2] * k, y + box[3] * k], outline=col, width=3)
            d.text((x, y + h + 6), r["name"], font=f, fill=(40, 36, 44))
            x += round(r["im"].width * k) + g
        y += h + 44
    page.crop((0, 0, W, y)).save(file)


def make(pic, keep, out, title, line, only=None, path=None):
    os.makedirs(out, exist_ok=True)
    pic, items = pic.convert("RGB"), []
    for name in only or SHAPES:
        r = one(pic, keep, name, title, line, path)
        r["im"].save(os.path.join(out, name + (".jpg" if name == "print" else ".png")), **({"quality": 93, "dpi": (300, 300)} if name == "print" else {}))
        if r["share"] > .2:
            os.makedirs(os.path.join(out, "paint-out"), exist_ok=True)
            r["bare"].save(os.path.join(out, "paint-out", name + ".png"))
            Image.fromarray(((r["gap"] > 0) * 255).astype(np.uint8)).save(os.path.join(out, "paint-out", name + "-mask.png"))
        items.append(r)
    sheet(items, os.path.join(out, "sheet.png"), False)
    sheet(items, os.path.join(out, "sheet-safe.png"), True)
    text = "\n".join(f"{r['name']:8} {r['im'].width}x{r['im'].height}  words {r['way']:6} filled {r['share']:4.0%}  contrast {r['con']:4.1f}  "
                     + ("RED: " + "; ".join(r["faults"]) if r["faults"] else "good") + ("  note: " + "; ".join(r["notes"]) if r["notes"] else "") + f"  ({r['why']})" for r in items)
    with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as fh: fh.write(text + "\n")
    print(text)
    return items


def plain(kind, e, trace):
    """A wrong file or number gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError)): return sys.__excepthook__(kind, e, trace)
    print("Stopped:", f"not found: {e.filename}" if kind is FileNotFoundError else e, file=sys.stderr)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="job", required=True)
    sub.add_parser("demo").add_argument("out")
    m = sub.add_parser("make"); m.add_argument("picture"); m.add_argument("out")
    for a, v in (("--keep", None), ("--title", ""), ("--line", ""), ("--only", None), ("--font", None)): m.add_argument(a, default=v, required=a == "--keep")
    a = p.parse_args()
    if a.job == "demo":
        from demo_picture import demo; sys.exit(0 if demo(a.out) else 1)
    sys.excepthook = plain
    keep = tuple(float(v) for v in a.keep.split(",") if v.replace(".", "", 1).strip().isdigit())
    if len(keep) != 4 or not (0 <= keep[0] < keep[2] <= 1 and 0 <= keep[1] < keep[3] <= 1): sys.exit("--keep wants left,top,right,bottom between 0 and 1")
    only = a.only.split(",") if a.only else None
    if only and set(only) - set(SHAPES): sys.exit("shapes: " + ", ".join(SHAPES))
    if a.font and not os.path.exists(a.font): sys.exit(f"no letters found at {a.font}")
    if os.path.realpath(a.picture) in [os.path.realpath(os.path.join(a.out, n + e)) for n in [*SHAPES, "sheet", "sheet-safe"] for e in (".png", ".jpg")]:
        sys.exit("that would write over your picture: give another folder for OUT")
    sys.exit(1 if any(r["faults"] for r in make(ImageOps.exif_transpose(Image.open(a.picture)), keep, a.out, a.title, a.line, only, a.font)) else 0)
