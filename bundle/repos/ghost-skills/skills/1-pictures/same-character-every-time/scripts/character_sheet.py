#!/usr/bin/env python3
"""Puts all pictures of one character on one sheet, heads side by side, and warns when a
fixed colour is missing. Drift is easy to miss picture by picture and plain on one sheet.

  python3 scripts/character_sheet.py demo OUT_FOLDER
  python3 scripts/character_sheet.py CARD.json --out SHEET.png

CARD.json (paths are looked for next to it; boxes are left, top, width, height in percent):
  {"name": "Mara Voss",
   "colours": {"coat": "#E0A526", "scarf": "#1F7F86"},
   "pictures": [{"file": "1.png", "head": [35, 10, 30, 26], "figure": [20, 8, 60, 90]}]}
The first picture is the reference. "head" and "figure" are optional: with "head" you get
the row of faces, with "figure" colours in the background don't count. "skip": ["boots"]
leaves out what cannot be seen in that picture.
Ends with 1 if a colour is missing somewhere. Strong coloured light can fool the colour
check, and it knows nothing about faces: for those you look at the row of heads.
Needs Python 3.10+, numpy, Pillow 10.1+. No network."""
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

INK, SOFT, RED, GREEN = (32, 34, 40), (110, 114, 122), (206, 30, 50), (22, 128, 88)
rgb = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def linear(a):
    """Amount of light in red, green and blue, 0 to 1."""
    a = np.asarray(a, float) / 255
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def lab(a):
    """Colours as the eye sorts them: lightness, green-red, blue-yellow (from linear light)."""
    x = a @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def cut(pic, box):
    if not box:
        return pic
    w, h = pic.size; x, y, bw, bh = (n / 100 for n in box)
    return pic.crop((round(x * w), round(y * h), round((x + bw) * w), round((y + bh) * h)))


def colours_in(pic, wanted):
    """For every fixed colour: which share of the figure has it, and how it looks there.
    Strong colours are compared as if both had the same amount of light, so that shadow
    and evening don't count as another colour. For black, grey and white light matters."""
    small = pic.copy(); small.thumbnail((220, 220))
    px = np.asarray(small.convert("RGB")).reshape(-1, 3); lin = linear(px); out = {}
    bright = lin @ np.array([.2126, .7152, .0722]) + 1e-4
    for name, h in wanted.items():
        want = linear(rgb(h)); aim = lab(want)
        if np.hypot(aim[1], aim[2]) > 14:
            k = np.clip((want @ np.array([.2126, .7152, .0722])) / bright, .3, 5)
            d = np.sqrt(((lab(lin * k[:, None]) - aim) ** 2).sum(-1)) + 4 * np.abs(np.log(k))
        else:
            d = np.sqrt((((lab(lin) - aim) * [.8, 1.6, 1.6]) ** 2).sum(-1))
        near = d < (23 if np.hypot(aim[1], aim[2]) > 14 else 17)
        best = near & (d <= np.percentile(d[near], 12)) if near.any() else near
        out[name] = (near.mean(), tuple(int(n) for n in np.median(px[best], 0)) if near.any() else None)
    return out


def sheet(card, folder):
    f, b = ImageFont.load_default(17), ImageFont.load_default(26)
    pics = [ImageOps.exif_transpose(Image.open(folder / p["file"])).convert("RGB") for p in card["pictures"]]
    found = [colours_in(cut(i, p.get("figure")), card["colours"]) for i, p in zip(pics, card["pictures"])]
    n, cell, high = len(pics), 250, 320
    names = list(card["colours"])
    heads = any(p.get("head") for p in card["pictures"])
    y2 = 70 + high + 50; y3 = y2 + (cell + 50 if heads else 0)
    s = Image.new("RGB", (20 + n * (cell + 14) + 10, y3 + 34 * len(names) + 20), (244, 245, 247))
    d = ImageDraw.Draw(s); d.text((20, 16), card["name"], font=b, fill=INK)
    warn = []
    for i, (pic, p, got) in enumerate(zip(pics, card["pictures"], found)):
        x = 20 + i * (cell + 14)
        t = ImageOps.contain(pic, (cell, high), Image.LANCZOS)
        s.paste(t, (x, 70)); d.text((x, 76 + high), f"{i + 1}  {p['file']}", font=f, fill=INK)
        if heads and p.get("head"):
            s.paste(ImageOps.pad(cut(pic, p["head"]), (cell, cell), Image.LANCZOS, (244, 245, 247)), (x, y2))
        elif heads:
            d.text((x + 10, y2 + 10), "no head box given", font=f, fill=SOFT)
        for k, name in enumerate(names):
            y = y3 + 34 * k
            seen = [g[name][0] for g, q in zip(found, card["pictures"]) if name not in q.get("skip", [])]
            share, look = got[name]
            d.rectangle((x, y, x + 34, y + 26), fill=rgb(card["colours"][name]))
            if name in p.get("skip", []):
                d.text((x + 82, y + 3), f"{name}: not seen", font=f, fill=SOFT); continue
            if look:
                d.rectangle((x + 36, y, x + 72, y + 26), fill=look)
            missing = share < max(.002, .25 * float(np.median(seen)))
            if missing:
                warn.append((p["file"], name))
                d.rectangle((x + 36, y, x + 72, y + 26), outline=RED, width=3)
            d.text((x + 82, y + 3), f"{name}: " + ("MISSING" if missing else "there"), font=f,
                   fill=RED if missing else GREEN)
        if any(w[0] == p["file"] for w in warn):
            d.rectangle((x - 4, 66, x + t.width + 3, 70 + t.height + 3), outline=RED, width=4)
    return s, warn


# ---------- the demo: an invented lighthouse keeper, drawn with simple shapes ----------
CARD = {"name": "Mara Voss, lighthouse keeper",
        "colours": {"coat": "#E0A526", "scarf": "#1F7F86", "hair": "#2B2A33", "boots": "#8C2F2B"}}


def mara(d, cx, top, u, turn=0.0, coat="#E0A526", streak=-1, glasses=True, lamp=False, step=0.0):
    """u is the height of her head in pixels; she is 5.4 heads tall. turn -1 to 1."""
    E = lambda x, y, rx, ry, c: d.ellipse((cx + (x - rx) * u, top + (y - ry) * u, cx + (x + rx) * u, top + (y + ry) * u), fill=c)
    P = lambda pts, c: d.polygon([(cx + x * u, top + y * u) for x, y in pts], fill=c)
    R = lambda x0, y0, x1, y1, r, c: d.rounded_rectangle((cx + x0 * u, top + y0 * u, cx + x1 * u, top + y1 * u), r * u, fill=c)
    skin, shade, hair, white = "#C68A68", "#A96F52", "#2B2A33", "#F1EEE6"
    dark = tuple(int(n * .80) for n in rgb(coat))
    for sx in (-1, 1):                                              # legs and boots
        x = sx * .27 + sx * step * .25
        P([(sx * .10, 3.4), (sx * .46, 3.4), (x + sx * .17, 4.7), (x - sx * .17, 4.7)], "#39405A")
        R(x - .21, 4.55, x + .21, 5.36, .09, "#8C2F2B"); R(x - .23 + turn * .1, 5.18, x + .25 + turn * .1, 5.4, .08, "#5E1D1B")
    P([(-.98, 3.55), (-.52, 1.28), (.52, 1.28), (.98, 3.55)], coat)                # coat
    P([(.30, 1.28), (.52, 1.28), (.98, 3.55), (.52, 3.55)], dark)
    m = turn * .22
    d.line([(cx + m * u, top + 1.4 * u), (cx + m * 1.4 * u, top + 3.55 * u)], fill=dark, width=max(2, int(.035 * u)))
    for i in range(3):
        R(m - .15, 1.86 + i * .46, m + .15, 1.95 + i * .46, .04, "#6B4426")       # three wooden toggles
    for sx in (-1, 1):                                              # arms
        hx, hy = (sx * .98, 2.86) if not (lamp and sx == 1) else (1.25, 2.12)
        P([(sx * .40, 1.36), (sx * .60, 1.40), (hx + sx * .13, hy), (hx - sx * .20, hy + .05)], dark if sx == 1 else coat)
        E(hx - sx * .02, hy + .10, .13, .13, skin)
    if lamp:
        d.arc((cx + 1.13 * u, top + 2.12 * u, cx + 1.41 * u, top + 2.6 * u), 180, 360, fill="#3A3D46", width=max(2, int(.04 * u)))
        R(1.10, 2.36, 1.44, 2.98, .06, "#3A3D46"); R(1.15, 2.46, 1.39, 2.88, .04, "#FFC94A")
    E(turn * -.05, .56, .60, .64, hair); R(-.60 - turn * .05, .5, .60 - turn * .05, 1.10, .20, hair)   # bob
    R(-.16, .95, .16, 1.36, .05, shade)
    E(turn * .06, .60, .44, .50, skin)
    P([(-.50, .46), (-.44, .16), (0, .02), (.44, .16), (.50, .46), (.20 + turn * .1, .30), (-.12 + turn * .1, .27)], hair)
    P([(streak * .16, .02), (streak * .34, .08), (streak * .53, .52), (streak * .50, 1.0), (streak * .40, .5)], white)
    ex = turn * .13
    for sx in (-1, 1):
        E(ex + sx * .18, .60, .035, .045, "#1D1B20")
        d.line([(cx + (ex + sx * .18 - .07) * u, top + .455 * u), (cx + (ex + sx * .18 + .07) * u, top + .45 * u)], fill=hair, width=max(2, int(.03 * u)))
        if glasses:
            d.ellipse((cx + (ex + sx * .18 - .135) * u, top + .465 * u, cx + (ex + sx * .18 + .135) * u, top + .735 * u), outline="#DDE3EA", width=max(2, int(.032 * u)))
    if glasses:
        d.line([(cx + (ex - .045) * u, top + .59 * u), (cx + (ex + .045) * u, top + .59 * u)], fill="#DDE3EA", width=max(2, int(.03 * u)))
    P([(ex * 1.2 - .01, .64), (ex * 1.2 + .06, .76), (ex * 1.2 - .04, .76)], shade)
    d.arc((cx + (ex - .12) * u, top + .76 * u, cx + (ex + .12) * u, top + .92 * u), 20, 160, fill="#7E3F33", width=max(2, int(.03 * u)))
    R(-.42, 1.12, .42, 1.42, .14, "#1F7F86"); P([(-.36, 1.34), (-.10, 1.34), (-.16, 2.02), (-.44, 1.98)], "#1A6C73")


def demo(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    w, h = 1000, 1280                            # drawn large, saved at half size
    scenes = [("1-reference.png", "#ECE9E2", None, dict(cx=500, top=150, u=185)),
              ("2-cliff.png", "#BFD9DE", "#6E8F62", dict(cx=430, top=330, u=150, turn=.8, step=.6, lamp=True)),
              ("3-close.png", "#D8C9B4", None, dict(cx=500, top=240, u=560, turn=-.6)),
              ("4-drift.png", "#C9D3E4", "#8A8F98", dict(cx=500, top=200, u=170, turn=.3, coat="#D9572B", streak=1, glasses=False)),
              ("5-evening.png", "#B7AFC4", "#7C7467", dict(cx=560, top=430, u=135, turn=-.7, lamp=True, step=.3))]
    card = dict(CARD, pictures=[])
    for name, sky, ground, o in scenes:
        im = Image.new("RGB", (w, h), sky); d = ImageDraw.Draw(im)
        cx, top, u = o["cx"], o["top"], o["u"]
        if ground:
            d.polygon([(0, 900), (420, 860), (w, 940), (w, h), (0, h)], fill=ground)
        if ground or name[0] == "1":
            d.ellipse((cx - .95 * u, top + 5.25 * u, cx + .95 * u, top + 5.55 * u), fill=tuple(int(n * .82) for n in rgb(ground or sky)))
        mara(d, **o)
        im = im.resize((w // 2, h // 2), Image.LANCZOS)
        if name[0] == "5":
            y, x = np.mgrid[0:h // 2, 0:w // 2]                 # evening, with light from her lamp
            r2 = ((x - (cx + 1.27 * u) / 2) ** 2 + (y - (top + 2.66 * u) / 2) ** 2) / (.42 * u) ** 2
            light = np.array([.62, .60, .72]) + np.exp(-r2)[..., None] * np.array([.75, .55, .20])
            im = Image.fromarray((np.asarray(im) * light).clip(0, 255).astype("uint8"))
        im.save(out / name)
        box = lambda x0, y0, x1, y1: [round(100 * max(0, x0) / w, 1), round(100 * max(0, y0) / h, 1),
                                      round(100 * (min(w, x1) - max(0, x0)) / w, 1), round(100 * (min(h, y1) - max(0, y0)) / h, 1)]
        p = {"file": name, "head": box(cx - .75 * u, top - .1 * u, cx + .75 * u, top + 1.4 * u),
             "figure": box(cx - 1.1 * u, top - .1 * u, cx + 1.1 * u, top + 5.5 * u)}
        if name[0] == "3":
            p["skip"] = ["boots"]
        card["pictures"].append(p)
    (out / "card.json").write_text(json.dumps(card, indent=1))
    s, warn = sheet(card, out); s.save(out / "sheet.png")
    ok = warn == [("4-drift.png", "coat")]
    print("missing:", warn)
    print("ok: only the changed coat is caught" if ok else "BAD: expected the coat of 4-drift.png and nothing else")
    return 0 if ok else 1


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the card",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the card is not proper JSON: {e}",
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
    p.add_argument("card"); p.add_argument("--out", required=True)
    a = p.parse_args()
    card, folder = json.loads(Path(a.card).read_text()), Path(a.card).resolve().parent
    if Path(a.out).resolve() in [(folder / q["file"]).resolve() for q in card["pictures"]] + [Path(a.card).resolve()]:
        p.error("--out is one of your files: give the sheet another name. Nothing was written")
    s, warn = sheet(card, folder)
    s.save(a.out)
    for file, name in warn:
        print(f"{file}: the colour of {name} is missing or far off")
    print("Look at", a.out, "and compare the row of heads yourself")
    sys.exit(1 if warn else 0)
