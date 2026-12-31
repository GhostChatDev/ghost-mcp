#!/usr/bin/env python3
"""Store pictures out of one key picture, and a hard look at them in the small sizes where people really meet them.

  python3 store_pictures.py demo OUT_FOLDER
  python3 store_pictures.py make key.png OUT_FOLDER --name "Name of the game" --focus 0.3,0.5 [--logo logo.png] [--only steam]
  python3 store_pictures.py test capsule.png out.png --box 0.05,0.6,0.9,0.3 [--lines 1]

--focus: where the most important thing is, in parts of the width and height. --box: left, top, wide and high of the letters, tight
round them, --lines: how many lines of letters are in it. Sizes change: read each store's own page on the day, then mend SIZES.
Needs numpy and Pillow."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SEEN = "December 2026"                                  # when these were looked up; ask the store again on the day
SIZES = {  # name: (wide, high, with the game's name on it)
    "steam_header": (920, 430, True), "steam_small": (462, 174, True), "steam_main": (1232, 706, True), "steam_vertical": (748, 896, True),
    "steam_library": (600, 900, True), "steam_library_hero": (3840, 1240, False), "play_feature": (1024, 500, True), "play_icon": (512, 512, False), "iphone_icon": (1024, 1024, False)}
SMALL = (231, 184, 120)                                 # widths in which lists and phones show a capsule
LETTER, CONTRAST = 9, 4.5                               # letters at least so many px high at 120 px width; light against dark


def crop(key, wh, focus, up=0.0, zoom=1.0):
    """Fills the size, keeps the focus in sight. up: moves the focus upwards, to make room for the name below."""
    w, h = wh; k = max(w / key.width, h / key.height) * zoom; cw, ch = w / k, h / k
    x = min(max(focus[0] * key.width - cw / 2, 0), key.width - cw); y = min(max(focus[1] * key.height - ch * (.5 - up), 0), key.height - ch)
    return key.resize(wh, Image.Resampling.LANCZOS, (x, y, x + cw, y + ch))


def lettering(name, wide, high):
    """The name as large as the space allows, one or two lines, thick, with a dark rim. Your own drawn logo is better: --logo."""
    ways = [[name]] + ([[" ".join(name.split()[:i]), " ".join(name.split()[i:])] for i in range(1, len(name.split()))]); best = None; d = ImageDraw.Draw(Image.new("L", (1, 1)))
    for lines in ways:
        f = int(min(high / len(lines) / .80, wide / max(d.textlength(t, font_size=100) for t in lines) * 100 * .93))
        if best is None or f > best[0] * 1.15: best = (f, lines)                      # two lines only if that makes the letters clearly larger
    f, lines = best; im = Image.new("RGBA", (int(wide), int(high))); d = ImageDraw.Draw(im); step = min(f * .84, high / len(lines)); rim = max(f // 14, 2)
    for i, t in enumerate(lines):
        y = high / 2 + (i - (len(lines) - 1) / 2) * step; d.text((wide / 2, y), t, (10, 14, 22, 255), anchor="mm", font_size=f, stroke_width=rim + max(f // 24, 1), stroke_fill=(10, 14, 22, 255))
    for i, t in enumerate(lines): y = high / 2 + (i - (len(lines) - 1) / 2) * step; d.text((wide / 2, y), t, (255, 246, 226, 255), anchor="mm", font_size=f, stroke_width=max(f // 24, 1), stroke_fill=(255, 246, 226, 255))
    return im, len(lines)


def capsule(key, wh, focus, name, logo=None):
    """One picture with the name on it. Gives back where the letters are, for the test."""
    w, h = wh; tall = h > w; side = w / h > 1.9; im = crop(key, wh, focus, .16 if tall else (0 if side else .08), 1.0)
    if side: area = (int(w * .50), int(h * .14), int(w * .47), int(h * .72)); im = crop(key, wh, (focus[0] + .17, focus[1]), 0, 1.12)      # wide and flat: hero left, name right
    else: area = (int(w * .05), int(h * (.70 if tall else .66)), int(w * .90), int(h * (.27 if tall else .31)))
    logo = logo.copy() if logo else None
    if logo: logo.thumbnail(area[2:], Image.Resampling.LANCZOS); lines = 1
    else: logo, lines = lettering(name, *area[2:])
    x, y = area[0] + (area[2] - logo.width) // 2, area[1] + (area[3] - logo.height) // 2
    quiet = Image.new("L", wh); m = logo.getchannel("A").filter(ImageFilter.MaxFilter(9)); quiet.paste(m, (x, y)); quiet = quiet.filter(ImageFilter.GaussianBlur(h * .09)).point(lambda v: int(v * .85))
    im = Image.composite(Image.new("RGB", wh, (8, 14, 22)), im, quiet).convert("RGBA"); im.alpha_composite(logo, (x, y)); b = logo.getbbox()                # quiet and dark behind the letters
    return im.convert("RGB"), ((x + b[0]) / w, (y + b[1]) / h, (b[2] - b[0]) / w, (b[3] - b[1]) / h), lines


def light(im): v = np.asarray(im.convert("RGB"), float) / 255; v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); return v @ [.2126, .7152, .0722]


def judge(im, box, lines=1):
    """Shrinks it as a store does and measures the letters: how high, and how light against what is round them."""
    small = im.resize((120, round(im.height * 120 / im.width)), Image.Resampling.LANCZOS); l, t, w, h = box; px = h * small.height / lines * .86; bad = []
    v = light(small.crop((round(l * 120), round(t * small.height), round((l + w) * 120), max(round((t + h) * small.height), round(t * small.height) + 2)))); lo, hi = np.percentile(v, [20, 92]); con = (hi + .05) / (lo + .05)
    if px < LETTER: bad.append(f"letters {px:.0f} px high at 120 px width, wanted {LETTER}")
    if con < CONTRAST: bad.append(f"letters hardly lighter than what is behind them ({con:.1f}, wanted {CONTRAST})")
    whole = light(small)
    if np.percentile(whole, 95) - np.percentile(whole, 5) < .12: bad.append("all of it is about equally light: no shape stands out")
    return bad, px, con


def sheet(items, path):
    """Each capsule as it is, then really small, then the smallest one three times as large with a blur: a phone at arm's length."""
    hh = 232; out = Image.new("RGB", (1230, hh * len(items) + 10), (28, 30, 38)); d = ImageDraw.Draw(out)
    for n, (name, im, bad) in enumerate(items):
        y = 10 + n * hh; big = im.copy(); big.thumbnail((400, 187), Image.Resampling.LANCZOS); out.paste(big, (10, y)); x = 430
        for w in SMALL if im.width > im.height else [v // 2 for v in SMALL]: s = im.resize((w, round(im.height * w / im.width)), Image.Resampling.LANCZOS); out.paste(s, (x, y)); d.text((x, y + s.height + 3), f"{w} px", (170, 175, 190), font_size=12); x += w + 16
        far = im.resize((120, round(im.height * 120 / im.width)), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.8)); far.thumbnail((120, 95)); far = far.resize((far.width * 5 // 3, far.height * 5 // 3)); out.paste(far, (1020, y)); d.text((1020, y + far.height + 3), "at arm's length", (170, 175, 190), font_size=12)
        d.text((10, y + 191), name + ": " + ("; ".join(bad) or "reads well"), (255, 130, 115) if bad else (130, 235, 175), font_size=14)
    out.save(path)


def make(key, out, name, focus, logo=None, only=""):
    os.makedirs(out, exist_ok=True); items = []; wrong = []
    for n, (w, h, named) in SIZES.items():
        if not n.startswith(only): continue
        if named:
            im, box, lines = capsule(key, (w, h), focus, name, logo); bad = judge(im, box, lines)[0]; items.append((f"{n} {w} x {h}", im, bad)); wrong += [f"{n}: {b}" for b in bad]
        else: im = crop(key, (w, h), focus, 0, 1.0 if w > h else 2.3)                       # an icon shows one thing, near
        im.save(os.path.join(out, f"{n}_{w}x{h}.png"))
        if im.size != (w, h): wrong.append(n + ": wrong size")
    if items: sheet(items, os.path.join(out, "small_test.png"))
    if max(w / key.width for n, (w, _, _) in SIZES.items() if n.startswith(only)) > 2.1: print("the key picture is small for the largest size: draw it larger")
    print("\n".join(wrong) or f"OK. Sizes as of {SEEN}: check them at the store today"); return wrong


def demo(out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import test_game; os.makedirs(out, exist_ok=True); key = test_game.key(); key.save(os.path.join(out, "key.png"))
    wrong = make(key, out, "QUIET LAMP", (.42, .50))
    poor = crop(key, (920, 430), (.5, .5)); d = ImageDraw.Draw(poor); d.text((460, 212), "The Chronicles of the Quiet Lamp", (150, 170, 170), anchor="mm", font_size=30); found, px, con = judge(poor, (.24, .46, .52, .07))
    good, box, lines = capsule(key, (920, 430), (.42, .50), "QUIET LAMP"); sheet([("before", poor, found), ("after", good, judge(good, box, lines)[0])], os.path.join(out, "before_after.png"))
    print("a thin grey name is found:", found); return wrong + ([] if found else ["the test is blind"])


if __name__ == "__main__":
    a = sys.argv[1:]; o = {a[i]: a[i + 1] for i in range(len(a) - 1) if a[i].startswith("--")}; nums = lambda s: tuple(float(v) for v in s.split(","))
    if len(a) < 2 or a[0] not in ("demo", "make", "test") or (a[0] != "demo" and len(a) < 3): sys.exit(__doc__)
    if a[0] == "demo": sys.exit(1 if demo(a[1]) else 0)
    try: im = Image.open(a[1]).convert("RGB"); at = nums(o.get("--focus", ".5,.5")); box = nums(o.get("--box", "0,0,1,1"))
    except OSError as e: sys.exit(f"{a[1]}: cannot be read as a picture ({type(e).__name__})")
    except ValueError: sys.exit("--focus is two numbers such as 0.4,0.5 and --box four such as 0.05,0.6,0.9,0.3")
    if len(at) != 2 or len(box) != 4: sys.exit("--focus is two numbers such as 0.4,0.5 and --box four such as 0.05,0.6,0.9,0.3")
    if a[0] == "make": sys.exit(1 if make(im, a[2], o.get("--name", "NAME"), at, Image.open(o["--logo"]).convert("RGBA") if "--logo" in o else None, o.get("--only", "")) else 0)
    bad = judge(im, box, int(o.get("--lines", 1)))[0]; sheet([(os.path.basename(a[1]), im, bad)], a[2]); print("\n".join(bad) or "OK"); sys.exit(1 if bad else 0)
