"""The demo comic of comic_page.py: "The race", five pictures drawn by code, words and places in STORY.

  python3 comic_page.py demo OUT_FOLDER    pictures, page.json, the rough page and the finished page
  python3 snail_race.py demo OUT_FOLDER    the same without the finished page
Same figures in every picture: the snail and the bird are one function each, with the same colours and line.
"""
import json, math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw

INK = "#1d1b22"
STORY = {
    "title": "The race",
    "page": {"w": 1200, "h": 1800, "margin": 44, "gap_x": 16, "gap_y": 26, "size": 36, "paper": "#fbf7ee", "ink": INK},
    "rows": [
        {"height": 1.2, "panels": [{"id": "1", "image": "1.png", "what": "Morning. Snail and bird at the foot of a hill, the top far away",
            "keep": [[.2, .5, .34, .8], [.4, .52, .5, .8]], "balloons": [
            {"say": "First one at the top wins!", "at": [.2, .17], "mouth": [.265, .6]},
            {"say": "All right.", "at": [.47, .32], "mouth": [.455, .62]}]}]},
        {"height": .95, "panels": [
            {"id": "2", "width": .8, "image": "2.png", "what": "Bird shoots up, a streak behind it", "keep": [[.42, .3, .8, .62]],
             "balloons": [{"say": "FWIP!", "kind": "sound", "at": [.33, .82], "big": 2.3, "turn": 12}]},
            {"id": "3", "width": 1.2, "image": "3.png", "what": "Close: snail beside big flowers, evening light", "caption": "Four hours later",
             "keep": [[.56, .48, .66, .85]], "balloons": [{"say": "Oh, daisies.", "at": [.36, .34], "mouth": [.605, .51]}]}]},
        {"height": .8, "panels": [{"id": "4", "image": "4.png", "what": "The top at dusk. Bird proud, dark clouds come", "keep": [[.3, .3, .44, .8]],
             "balloons": [{"say": "I won!\nHours ago!", "kind": "shout", "at": [.16, .3], "mouth": [.33, .55]},
                          {"say": "Well done.", "at": [.64, .3], "mouth": [.752, .62]}]}]},
        {"height": 1.45, "panels": [{"id": "5", "image": "5.png", "what": "Night, hard rain. Wet bird; the snail's shell has a lit window", "keep": [[.17, .42, .36, .85], [.5, .38, .86, .9]],
             "balloons": [{"say": "I left my house at the bottom.", "at": [.2, .16], "mouth": [.285, .52]},
                          {"say": "I brought mine.", "at": [.86, .16], "mouth": [.825, .47], "max": .3}]}]}]}


def ell(d, x, y, a, b, fill, w=0):
    d.ellipse((x - a, y - b, x + a, y + b), fill=fill, outline=INK if w else None, width=int(w))


def path(d, pts, fill, w):
    if fill:
        d.polygon(pts, fill=fill)
        pts = pts + pts[:1]
    d.line(pts, fill=INK, width=int(w), joint="curve")
    for x, y in (pts[0], pts[-1]):
        ell(d, x, y, w / 2, w / 2, INK)


def curve(*p, n=24):
    """Smooth line through the points."""
    out = []
    for i in range(len(p) - 1):
        a, b, c, e = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - e[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + e[j]) * t ** 3) for j in (0, 1)))
    return out + [p[-1]]


def snail(d, x, y, r, w, face=1, home=False, calm=False):
    """x, y: under the shell. r: shell radius. face: 1 looks right, -1 left. home: lit window, looking out."""
    P = lambda *q: [(x + face * a * r, y + b * r) for a, b in q]
    skin, shell = "#f2c48d", "#d9603b"
    for ex, ey in ((1.62, -1.75), (2.08, -1.62)):
        path(d, curve(*P((1.62, -.8), (1.6 + (ex - 1.6) * .5, -1.25), (ex, ey))), None, w * 2.6)
        d.line(curve(*P((1.62, -.75), (1.6 + (ex - 1.6) * .5, -1.25), (ex, ey))), fill=skin, width=int(w * 1.3))
    path(d, curve(*P((-1.75, 0), (-1.1, -.34), (0, -.4), (1, -.5), (1.3, -.98), (1.72, -1.12), (2.08, -.84), (2.02, -.42), (1.62, -.06), (1.2, 0), (0, 0), (-1.75, 0))), skin, w)
    ell(d, x, y - r * 1.12, r, r, shell, w)
    spiral = [(x + face * r * (1 - t / 120) * .98 * math.cos(t / 9.5 - .4), y - r * 1.12 + r * (1 - t / 120) * .98 * math.sin(t / 9.5 - .4)) for t in range(0, 112, 2)]
    if not home:
        d.line(spiral, fill="#8f2f1e", width=int(w * 1.6), joint="curve")
    else:
        for k in range(12):
            ell(d, x, y - r * 1.15, r * (.66 - k * .012), r * (.66 - k * .012), (217 + k * 3, 96 + k * 8, 59 + k * 3))
        ell(d, x, y - r * 1.15, r * .46, r * .46, "#ffe08a", w)
        d.line((x, y - r * 1.61, x, y - r * .69), fill=INK, width=int(w))
        d.line((x - r * .46, y - r * 1.15, x + r * .46, y - r * 1.15), fill=INK, width=int(w))
        d.rectangle((x - face * r * .55 - r * .12, y - r * 2.32, x - face * r * .55 + r * .12, y - r * 1.92), fill="#8f2f1e", outline=INK, width=int(w))
    for ex, ey in ((1.62, -1.78), (2.08, -1.65)):
        q = P((ex, ey))[0]
        ell(d, *q, r * .2, r * .2, "white", w)
        if calm:
            d.pieslice((q[0] - r * .2, q[1] - r * .2, q[0] + r * .2, q[1] + r * .2), 180, 360, fill=skin, outline=INK, width=int(w))
        ell(d, q[0] + face * r * .06, q[1] + r * .05, r * .08, r * .08, INK)
    d.line(curve(*P((1.66, -.62), (1.82, -.53), (1.98, -.66))), fill=INK, width=int(w))
    ell(d, *P((1.5, -.7))[0], r * .1, r * .07, "#ee9a78")


def bird(d, x, y, r, w, face=1, fly=False, wet=False):
    P = lambda *q: [(x + face * a * r, y + b * r) for a, b in q]
    blue, dark = ("#4f86c6", "#2f5f9b") if not wet else ("#41699c", "#2b4b78")
    if not fly:
        for lx in (-.25, .3):
            path(d, P((lx, -.3), (lx, 0), (lx + .28, 0)), None, w * 1.3)
    base = -1.15
    path(d, curve(*P((-.7, base + .1), (-1.5, base - .45), (-1.75, base - .1), (-1.45, base + .15), (-.8, base + .45))), dark, w)
    ell(d, *P((0, base))[0], r, r * .92, blue, w)
    ell(d, *P((.32, base + .32))[0], r * .5, r * .46, "#f6ead2")
    path(d, P((.86, base - .32), (1.5, base - .08 if not wet else base + .02), (.88, base + .14)), "#f5b13d", w)
    ex, ey = P((.44, base - .3))[0]
    ell(d, ex, ey, r * .24, r * .24, "white", w)
    ell(d, ex + face * r * .08, ey + (r * .06 if wet else 0), r * .1, r * .1, INK)
    if wet:
        path(d, P((.14, base - .72), (.66, base - .5)), None, w * 1.4)
        path(d, curve(*P((-.1, base - .86), (.12, base - 1.0), (.42, base - .74))), None, w * 1.5)
    else:
        for k in (-.3, -.08, .14):
            path(d, curve(*P((-.02, base - .85), (k * .7, base - 1.15), (k * 1.5 - .1, base - 1.38))), None, w * 1.3)
    if fly:
        path(d, curve(*P((-.5, base), (-1.15, base - 1.0), (-1.5, base - 1.7), (-.75, base - 1.45), (.2, base - .1), (-.1, base + .2), (-.5, base))), dark, w)
    else:
        path(d, curve(*P((-.62, base - .1), (-.1, base - .1), (.1, base + .3), (-.45, base + .62), (-.75, base + .3), (-.62, base - .1))), dark, w)


def sign(d, x, y, s, w):
    d.rectangle((x - s * .07, y - s, x + s * .07, y), fill="#9b6a43", outline=INK, width=int(w))
    path(d, [(x - s * .4, y - s * 1.05), (x + s * .4, y - s * 1.05), (x + s * .4, y - s * .62), (x - s * .4, y - s * .62)], "#e9c58c", w)
    path(d, [(x - s * .16, y - s * .74), (x, y - s * .95), (x + s * .16, y - s * .74)], None, w * 1.6)


def daisy(d, x, y, s, w, tall):
    d.line(curve((x, y), (x + s * .15, y - tall * .5), (x, y - tall)), fill="#3f7d43", width=int(w * 2))
    for k in range(9):
        t = k * 2 * math.pi / 9
        ell(d, x + math.cos(t) * s * .62, y - tall + math.sin(t) * s * .62, s * .3, s * .3, "white", w * .7)
    ell(d, x, y - tall, s * .42, s * .42, "#f7c53b", w * .7)


def draw(pid, w0, h0):
    W, H, rnd = w0 * 2, h0 * 2, random.Random(int(pid))
    w = 7  # the same line in every picture
    top, low, hill = {"1": ("#8fd3ee", "#fdf1cf", "#8cc35d"), "2": ("#57b7e6", "#c9ecf5", "#8cc35d"), "3": ("#f7a66b", "#fde2a6", "#7fae52"),
                      "4": ("#6d5b95", "#f29a7a", "#5f8f5a"), "5": ("#141c3a", "#33466f", "#2e5550")}[pid]
    rgb = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    strip = Image.new("RGB", (1, 64))
    for y in range(64):
        strip.putpixel((0, y), tuple(round(a + (b - a) * (y / 63) ** .8) for a, b in zip(rgb(top), rgb(low))))
    im = strip.resize((W, H), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    if pid == "1":
        ell(d, W * .62, H * .2, H * .1, H * .1, "#fff6c4")
        path(d, curve((W * .3, H * 1.1), (W * .55, H * .72), (W * .76, H * .3), (W * .86, H * .2), (W * .96, H * .3), (W * 1.1, H * .8), (W * 1.1, H * 1.1)), "#a9d673", w)
        d.line(curve((W * .52, H * .9), (W * .68, H * .72), (W * .73, H * .58), (W * .82, H * .47), (W * .82, H * .34), (W * .86, H * .22)), fill="#f3e2a9", width=26, joint="curve")
        sign(d, W * .865, H * .215, H * .11, w * .7)
        path(d, curve((-20, H * .84), (W * .3, H * .78), (W * .7, H * .87), (W + 20, H * .8)) + [(W + 20, H + 20), (-20, H + 20)], hill, w)
        bird(d, W * .22, H * .84, H * .115, w)
        snail(d, W * .4, H * .85, H * .105, w)
        for x in (.06, .6, .69, .93):
            daisy(d, W * x, H * .95, H * .035, w, H * .07)
    if pid == "2":
        for k in range(16):
            t = k * math.pi / 8 + .2
            d.polygon([(W * .58, H * .46), (W * .58 + 2 * W * math.cos(t), H * .46 + 2 * W * math.sin(t)), (W * .58 + 2 * W * math.cos(t + .14), H * .46 + 2 * W * math.sin(t + .14))], fill="#8fd4ef")
        for k, c in enumerate(("white", "#d8f1fa", "white")):
            o = (k - 1) * H * .06
            d.line(curve((W * .02, H * 1.02 + o), (W * .25, H * .78 + o), (W * .5, H * .53 + o)), fill=c, width=16)
        bird(d, W * .6, H * .66, H * .165, w, fly=True)
    if pid == "3":
        ell(d, W * .9, H * .45, H * .16, H * .16, "#fff0b8")
        path(d, curve((-20, H * .9), (W * .5, H * .8), (W + 20, H * .74)) + [(W + 20, H + 20), (-20, H + 20)], hill, w)
        for x, t in ((.79, .5), (.9, .36), (.965, .56), (.06, .22)):
            daisy(d, W * x, H * .97, H * .085, w, H * t)
        snail(d, W * .42, H * .9, H * .2, w)
    if pid == "4":
        for x, y, s in ((.5, .02, .2), (.62, .05, .24), (.78, -.02, .26), (.92, .06, .24), (1.0, .0, .2)):
            ell(d, W * x, H * y, H * s * 1.7, H * s, "#514773")
        path(d, curve((-20, H * 1.02), (W * .2, H * .86), (W * .5, H * .78), (W * .8, H * .86), (W + 20, H * 1.05)) + [(W + 20, H + 20), (-20, H + 20)], hill, w)
        sign(d, W * .47, H * .8, H * .42, w)
        bird(d, W * .355, H * .82, H * .2, w, face=-1)
        snail(d, W * .845, H * .92, H * .165, w, face=-1, calm=True)
        for k in range(26):
            x, y = rnd.random() * W * .55 + W * .45, rnd.random() * H * .8
            d.line((x, y, x - 8, y + 34), fill="#cfd6f2", width=5)
    if pid == "5":
        path(d, curve((-20, H * .92), (W * .3, H * .83), (W * .7, H * .83), (W + 20, H * .93)) + [(W + 20, H + 20), (-20, H + 20)], hill, w)
        glow = Image.new("L", (W, H))
        g = ImageDraw.Draw(glow)
        for k in range(40):
            ell(g, W * .63, H * .56, H * (.62 - k * .0135), H * (.62 - k * .0135), 3 + k * 3)
        im.paste(Image.new("RGB", (W, H), "#ffcf70"), (0, 0), glow)
        d = ImageDraw.Draw(im)
        sign(d, W * .43, H * .84, H * .3, w)
        for k in range(110):
            x, y, q = rnd.random() * W * 1.1, rnd.random() * H, rnd.random()
            d.line((x, y, x - 22, y + 60 + 40 * q), fill="#8ea6d6" if q < .6 else "#c3d3f2", width=4)
        bird(d, W * .245, H * .87, H * .155, w, wet=True)
        snail(d, W * .635, H * .88, H * .2, w, home=True, calm=True)
        for a, b in ((-.06, .52), (.052, .5), (-.075, .62)):
            ell(d, W * (.245 + a), H * b, 8, 13, "#c3d3f2")
    return im.resize((w0, h0), Image.LANCZOS)


def demo(out):
    """Pictures, page.json and rough page; then two mistakes on purpose, which the checks must see."""
    from comic_page import build, layout
    out.mkdir(parents=True, exist_ok=True)
    for q, _, _, w, h in layout(STORY):
        draw(q["id"], w, h).save(out / q["image"])
    (out / "page.json").write_text(json.dumps(STORY, indent=1))
    rough = json.loads(json.dumps(STORY))
    for r in rough["rows"]:
        for q in r["panels"]:
            q.pop("image")
    build(rough, out)[0].save(out / "rough.png")
    rough["page"]["size"] = 20  # tiny letters, and the answer before the question
    rough["rows"][0]["panels"][0]["balloons"][1]["at"] = [0.1, 0.2]
    found = " ".join(build(rough, out)[1])
    ok = "too small" in found and "before the balloon" in found
    print("two mistakes made on purpose were found" if ok else f"BAD  the checks did not see two mistakes made on purpose: {found}")
    return ok


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    sys.exit(0 if demo(Path(sys.argv[2])) else 1)
