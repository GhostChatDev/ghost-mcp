#!/usr/bin/env python3
"""One film look for every shot: mend each shot, then put the same colour table (.cube) on all.

  python3 film_look.py demo OUT                        made-up shots, everything below, checks itself
  python3 film_look.py looks                           the looks and their settings
  python3 film_look.py make LOOK OUT.cube              write one look as a colour table
  python3 film_look.py fix PICTURE X,Y,W,H OUT.cube [LIGHT]
        table that mends ONE shot: the box marks something that is plain grey or white in real life;
        LIGHT is how bright it should be, 0 to 255 (grey card 118, white shirt or paper 210)
  python3 film_look.py apply A.cube[,B.cube] OUT_FOLDER PICTURE...   before and after, plus the check
  python3 film_look.py check PICTURE...                lights and darks that lost their detail

Needs Python 3.10, numpy, Pillow. With ffmpeg the demo also proves that a film gets the same colours.
"""
import re, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LUMA = np.array([0.2126, 0.7152, 0.0722])
N = 33  # steps per colour in the table
# contrast: 0 = as filmed. black: lifts (+) or sinks (-) the darkest tone. white: brightest tone allowed.
# dark / light: colour pushed into the shadows and the lights (red, green, blue). colour: 1 = as filmed.
# skin: how much of the skin's own colour direction is kept, 0 to 1. lift: middle tones lighter (+) or darker (-).
LOOKS = {
    "clean-day":     dict(contrast=.22, black=.000, white=1.00, dark=(-.004, .000, .008), light=(.008, .003, -.006), colour=1.06, skin=.8),
    "warm-evening":  dict(contrast=.30, black=.012, white=.985, dark=(-.012, .000, .022), light=(.055, .014, -.062), colour=1.06, skin=.7),
    "cool-morning":  dict(contrast=.18, black=.025, white=.98, dark=(-.030, .004, .046), light=(-.026, .004, .034), colour=.82, skin=.85),
    "faded-paper":   dict(contrast=.08, black=.070, white=.955, dark=(.010, .000, .014), light=(.018, .008, -.022), colour=.78, skin=.75),
    "night-street":  dict(contrast=.32, black=.022, white=.97, dark=(-.045, .000, .070), light=(.040, .008, -.040), colour=.86, skin=.92, lift=-.06),
    "phone-in-sun":  dict(contrast=.34, black=.030, white=1.00, dark=(.000, .000, .004), light=(.004, .002, -.004), colour=1.12, skin=.8, lift=.05),
    "black-and-white": dict(contrast=.70, black=.010, white=.99, dark=(.004, .000, -.002), light=(.006, .002, -.006), colour=.0, skin=.0),
}

def to_light(v):
    return np.where(v <= .04045, v / 12.92, ((np.clip(v, 0, None) + .055) / 1.055) ** 2.4)

def to_screen(v):
    v = np.clip(v, 0, None)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)

def chroma(rgb):
    """Colour without brightness: two axes, like a vectorscope."""
    y = rgb @ LUMA
    return np.stack([(rgb[..., 2] - y) / 1.8556, (rgb[..., 0] - y) / 1.5748], -1), y

def from_chroma(c, y):
    r, b = y + 1.5748 * c[..., 1], y + 1.8556 * c[..., 0]
    return np.stack([r, (y - LUMA[0] * r - LUMA[2] * b) / LUMA[1], b], -1)

def skin_mask(rgb):
    """1 where a colour is skin-like. All skin, deep to light, lies near one direction (about 123 degrees)."""
    c, y = chroma(rgb)
    away = np.abs((np.degrees(np.arctan2(c[..., 1], c[..., 0])) - 123 + 180) % 360 - 180)
    size = np.hypot(c[..., 0], c[..., 1])
    return np.clip((38 - away) / 20, 0, 1) * np.clip((size - .015) / .03, 0, 1) * np.clip((.36 - size) / .1, 0, 1)

def grade(rgb, contrast, black, white, dark, light, colour, skin, lift=0.):
    c0, y = chroma(rgb)
    y1 = y + lift * 4 * y * (1 - y)                                  # lift the middle, ends stay
    pivot = .43
    s = np.where(y1 < pivot, pivot * (y1 / pivot) ** (1 + contrast),
                 1 - (1 - pivot) * ((1 - y1) / (1 - pivot)).clip(0) ** (1 + contrast * .75))
    y2 = black + s * (white - black)
    low, high = np.clip(1 - y2 / .6, 0, 1) ** 1.3, np.clip((y2 - .25) / .75, 0, 1)
    edge = np.clip((1 - y2) / .12, 0, 1)                             # white stays white, no dirty tint
    ends = edge * np.clip(y2 / .04, 0, 1)
    tint = low[..., None] * np.array(dark) + (high * edge)[..., None] * np.array(light)
    tint = tint * ends[..., None]
    size = np.hypot(c0[..., 0], c0[..., 1])
    calm = colour if colour <= 1 else 1 + (colour - 1) * np.clip(1 - size / .35, 0, 1)   # strong colours do not get stronger
    c1 = chroma(from_chroma(c0 * np.asarray(calm)[..., None], y2) + tint)[0]
    if skin and colour:
        m = skin_mask(rgb) * skin
        new = np.hypot(c1[..., 0], c1[..., 1])
        own = c0 / np.maximum(size, 1e-6)[..., None] * new[..., None]    # its own hue, the new strength
        c1 = c1 * (1 - m[..., None]) + own * m[..., None]
    out = from_chroma(c1, y2)
    # a colour that does not fit on the screen loses strength, not detail
    over = np.maximum(out.max(-1) - 1, -out.min(-1)).clip(0)
    room = np.where(over > 0, 1 / (1 + over / np.maximum(np.abs(out - y2[..., None]).max(-1) - over, 1e-6)), 1)
    return np.clip(y2[..., None] + (out - y2[..., None]) * room[..., None], 0, 1)

def grid():
    a = np.linspace(0, 1, N)
    b, g, r = np.meshgrid(a, a, a, indexing="ij")                    # red runs fastest, as .cube wants
    return np.stack([r, g, b], -1)

def write_cube(table, path, title):
    rows = "\n".join("%.6f %.6f %.6f" % tuple(x) for x in table.reshape(-1, 3))
    Path(path).write_text(f'TITLE "{title}"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n{rows}\n')

def read_cube(path):
    n, rows = 0, []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        p = line.split()
        if p and p[0] == "LUT_3D_SIZE": n = int(p[1])
        elif len(p) == 3 and p[0][0] in "-.0123456789": rows.append([float(x) for x in p])
    if not 2 <= n <= 128 or len(rows) != n ** 3: sys.exit(f"{path}: not a whole 3D colour table")
    return np.array(rows).reshape(n, n, n, 3)

def use(table, rgb):
    """Read the table with a straight mix of the 8 nearest entries."""
    n = len(table); p = rgb * (n - 1); i = np.minimum(p.astype(int), n - 2); f = p - i
    out = 0
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2])
        w = np.prod(np.where(d, f, 1 - f), -1)[..., None]
        j = i + d
        out = out + w * table[j[..., 2], j[..., 1], j[..., 0]]
    return out

def fix_table(rgb, box, target=118):
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) < 4 or x + w > rgb.shape[1] or y + h > rgb.shape[0]: sys.exit("The box is not inside the picture, or smaller than 4 x 4.")
    mean = to_light(rgb[y:y + h, x:x + w].reshape(-1, 3)).mean(0)
    if mean.max() > .93: sys.exit("The box is burnt out (pure white). Choose something less bright.")
    gain = to_light(np.array(target / 255)) / np.maximum(mean, 1e-4)
    L = to_light(grid())
    v = L * gain
    v = v + np.where(gain < 1, 1 - gain, 0) * L ** 5                  # made darker: burnt white stays white, not grey
    knee, top = .75, np.maximum(gain, 1.0001)                         # made brighter: lights bend softly to white
    bend = knee + (1 - knee) * (1 - np.exp(-(v - knee).clip(0) / (1 - knee))) / (1 - np.exp(-(top - knee) / (1 - knee)))
    return np.clip(to_screen(np.where(v > knee, bend, v)), 0, 1), gain

def load(p): return np.asarray(Image.open(p).convert("RGB")) / 255.
def save(a, p): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(p)

def health(rgb):
    v = np.round(rgb * 255)
    return dict(burnt=100 * (v.min(-1) >= 253).mean(), one=100 * ((v.max(-1) >= 254) & (v.min(-1) < 253)).mean(),
                black=100 * (v.max(-1) <= 3).mean(), middle=float(np.median(v @ LUMA)))

def words(h):
    s = []
    if h["burnt"] > 1: s.append("burnt lights over 1 %: film again darker, or accept only for lamps and sun")
    if h["one"] > 2: s.append("one colour is full: lower colour or brightness")
    if h["black"] > 2: s.append("dead blacks over 2 %: raise black a little")
    if h["middle"] < 60: s.append("dark on a phone in the sun")
    return "; ".join(s) or "good"

def report(name, h):
    print(f"{name:28} burnt {h['burnt']:5.2f} %  one colour full {h['one']:5.2f} %  dead black {h['black']:5.2f} %  middle {h['middle']:4.0f}  {words(h)}")

def sheet(rows, path, heads):
    w, h = rows[0][0].shape[1], rows[0][0].shape[0]; g = 8; top = 34
    im = Image.new("RGB", (len(heads) * (w + g) - g, top + len(rows) * (h + g) - g), (24, 24, 26))
    d = ImageDraw.Draw(im); font = ImageFont.load_default(20)
    for i, t in enumerate(heads): d.text((i * (w + g) + 8, 5), t, fill=(235, 235, 235), font=font)
    for j, row in enumerate(rows):
        for i, a in enumerate(row): im.paste(Image.fromarray((a * 255 + .5).astype(np.uint8)), (i * (w + g), top + j * (h + g)))
    im.save(path)

def apply_all(cubes, folder, pictures):
    out = Path(folder); out.mkdir(parents=True, exist_ok=True); rows = []; bad = 0
    tables = [read_cube(c) for c in cubes]
    for p in pictures:
        a = load(p); b = a
        for t in tables: b = use(t, b)
        name = out / (Path(p).stem + "-graded.png")
        if name.resolve() == Path(p).resolve(): sys.exit("Would overwrite the original.")
        save(b, name); ha, hb = health(a), health(b); report(Path(p).name, ha); report(name.name, hb)
        if hb["burnt"] > ha["burnt"] + 1 or hb["black"] > ha["black"] + 2:
            bad += 1; print("   the look itself eats detail here: use less contrast")
        k = 640 / a.shape[1]; size = (640, max(1, round(a.shape[0] * k)))
        rows.append([np.asarray(Image.fromarray((x * 255 + .5).astype(np.uint8)).resize(size, Image.LANCZOS)) / 255. for x in (a, b)])
    same = [r for r in rows if r[0].shape == rows[0][0].shape]
    sheet(same, out / "before-after.png", ["before", "after"])
    return bad

def demo(folder):
    from test_scene import scene, camera, CARD, SKIN
    out = Path(folder); out.mkdir(parents=True, exist_ok=True); fails = []
    def need(ok, text):
        print(("ok    " if ok else "WRONG ") + text)
        if not ok: fails.append(text)
    light = scene()
    shots = {"shot-1-dark-orange": (.42, (1.5, .95, .5)), "shot-2-bright-blue": (1.25, (.8, 1., 1.35)), "shot-3-greenish": (.8, (.86, 1.14, .82))}
    for f, l in LOOKS.items(): write_cube(grade(grid(), **l), out / f"{f}.cube", f)
    skin = lambda a: np.array([a[y:y + h, x:x + w].reshape(-1, 3).mean(0) for x, y, w, h in SKIN])
    before, fixed, rows = [], [], []
    evening = read_cube(out / "warm-evening.cube")
    for name, (gain, cast) in shots.items():
        a = camera(light, gain, cast); save(a, out / f"{name}.png"); a = load(out / f"{name}.png")
        t, _ = fix_table(a, CARD); write_cube(t, out / f"fix-{name}.cube", "fix " + name)
        b = use(read_cube(out / f"fix-{name}.cube"), a); c = use(evening, b)
        save(b, out / f"{name}-fixed.png"); save(c, out / f"{name}-look.png")
        report(name, health(a)); report("  mended", health(b)); report("  with the look", health(c))
        before.append(skin(a)); fixed.append(skin(b)); rows.append([a, b, c])
    sheet(rows, out / "one-look-over-three-shots.png", ["1 as filmed", "2 each shot mended", "3 the same look on all"])
    spread = lambda s: 255 * np.abs(np.array(s) - np.mean(s, 0)).max()
    need(spread(fixed) < spread(before) / 4, f"skin between the shots differs by {spread(before):.0f} before, {spread(fixed):.0f} after mending (of 255)")
    good = camera(light, .8, (1, 1, 1)); save(good, out / "good-shot.png"); good = load(out / "good-shot.png"); cells = [("as filmed", good)]
    for n in LOOKS:
        t = read_cube(out / f"{n}.cube"); g = use(t, good); cells.append((n, g)); h, h0 = health(g), health(good)
        need(h["burnt"] <= h0["burnt"] + 1 and h["black"] <= 2, f"{n}: no new burnt lights ({h['burnt']:.2f} %) or dead blacks ({h['black']:.2f} %)")
        grey = t[range(N), range(N), range(N)] @ LUMA
        need((np.diff(grey) > 0).all(), f"{n}: every step of grey gets brighter")
        if LOOKS[n]["skin"]:
            c0, c1 = chroma(skin(good))[0], chroma(skin(g))[0]
            turn = np.degrees(np.abs((np.arctan2(c1[:, 1], c1[:, 0]) - np.arctan2(c0[:, 1], c0[:, 0]) + np.pi) % (2 * np.pi) - np.pi)).max()
            deep = 255 * (skin(g) @ LUMA).min()
            need(turn < 8 and deep > 50, f"{n}: skin turns {turn:.1f} degrees at most (limit 8), deepest skin still at {deep:.0f} (at least 50)")
    h, w = good.shape[:2]
    big = Image.new("RGB", (w * 4 + 24, (h + 34) * 2))
    for i, (n, g) in enumerate(cells):
        x, y = (i % 4) * (w + 8), (i // 4) * (h + 34)
        big.paste(Image.fromarray((g * 255 + .5).astype(np.uint8)), (x, y + 30))
        ImageDraw.Draw(big).text((x + 8, y + 3), n, fill=(235, 235, 235), font=ImageFont.load_default(20))
    big.save(out / "all-looks.png")
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "good-shot.png", "-vf", "lut3d=warm-evening.cube:interp=trilinear", "ffmpeg-look.png"], cwd=out, check=True)
        off = 255 * np.abs(load(out / "ffmpeg-look.png") - use(evening, good)).mean()
        need(off < 1, f"ffmpeg gives the same colours, mean difference {off:.2f} of 255")
    else: print("ffmpeg not found: film check left out")
    print("Look at:", out / "one-look-over-three-shots.png", "and", out / "all-looks.png")
    return 1 if fails else 0

def main(a):
    if len(a) == 2 and a[0] == "demo": return demo(a[1])
    if a == ["looks"]:
        for n, l in LOOKS.items(): print(f"{n:16}", l)
    elif len(a) == 3 and a[0] == "make" and a[1] in LOOKS: write_cube(grade(grid(), **LOOKS[a[1]]), a[2], a[1])
    elif len(a) in (4, 5) and a[0] == "fix":
        box = [int(x) for x in a[2].split(",")]; apart(a[3], a[1])
        if len(box) != 4: sys.exit("The box needs four numbers: X,Y,WIDTH,HEIGHT")
        t, g = fix_table(load(a[1]), box, int(a[4]) if len(a) == 5 else 118); write_cube(t, a[3], "fix")
        print("brightness changed by (red, green, blue) x", np.round(g, 2), "- more than x4 brings out grain" if g.max() > 4 else "")
    elif len(a) >= 4 and a[0] == "apply": return 1 if apply_all(a[1].split(","), a[2], a[3:]) else 0
    elif len(a) >= 2 and a[0] == "check":
        for p in a[1:]: report(Path(p).name, health(load(p)))
    elif len(a) == 3 and a[0] == "make": sys.exit(f"No look called {a[1]}. There are: " + ", ".join(LOOKS))
    else: print(__doc__); return 2
    return 0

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
