#!/usr/bin/env python3
"""Small, true movement from one still picture, with no video model: the picture itself stays exactly as it is.

  python3 move_picture.py demo OUT_FOLDER
  python3 move_picture.py photo.jpg OUT_FOLDER --move push --seconds 5
  python3 move_picture.py back.png OUT_FOLDER --near man.png --near reeds.png --move loop --water 0.62
  --move     push  pull  left  right  loop (sways and comes back: the end is the beginning)
  --near     a see-through PNG of the same size, cut out of the picture; far ones first. Near things move more: this gives depth
  --water    ripples below this height (0 top, 1 bottom), only in the back picture
  --strength 1 is calm, 2 is much
Makes moved.gif, moved.png (six pictures) and moved.mp4 if ffmpeg is there.
Needs Python 3.10+, numpy and Pillow. No network. Writes only in OUT_FOLDER.
"""
import argparse
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FPS = 24


def place(img, zoom, dx, dy, size):
    """The part of the picture that the camera sees. Moves by parts of a pixel, so it never stutters."""
    w, h = img.size
    cw, ch = w / zoom, h / zoom
    x, y = (w - cw) / 2 + dx * w, (h - ch) / 2 + dy * h
    return img.transform(size, Image.AFFINE, (cw / size[0], 0, x, 0, ch / size[1], y), Image.BICUBIC)


def ripple(img, top, t, loops):
    a = np.asarray(img)
    h, w = a.shape[:2]
    y = np.arange(h)
    deep = np.clip((y / h - top) / max(.01, 1 - top), 0, 1)
    turn = 2 * math.pi * loops * t
    near = 26 * (deep + .12) ** .55                        # waves are longer near the camera
    shift = (y / h > top) * w * (.0012 + .0042 * deep) * (np.sin(near * 3.1 + turn * 2) + .6 * np.sin(near * 7.3 - turn * 3))
    x = np.arange(w)[None, :] + shift[:, None]
    x0 = np.clip(np.floor(x), 0, w - 2).astype(int)
    f = np.clip(x - x0, 0, 1)[..., None]
    rows = y[:, None]
    return Image.fromarray((a[rows, x0] * (1 - f) + a[rows, x0 + 1] * f).round().astype(np.uint8))


def path(move, t, k, strength):
    """Zoom and shift of layer k (0 is far away) at time t (0 to 1)."""
    much = strength * (.35 + .65 * k)
    base, soft = 1.10 + .05 * strength, t - .12 * math.sin(2 * math.pi * t) / (2 * math.pi)     # starts and stops a little softly
    if move == "push":
        return base + .08 * much * soft, 0, 0
    if move == "pull":
        return base + .08 * much * (1 - soft), 0, 0
    if move in ("left", "right"):
        return base, (soft - .5) * .05 * much * (1 if move == "right" else -1), 0
    a = 2 * math.pi * t
    return base + .010 * much * (1 - math.cos(a)), .016 * much * math.sin(a), .004 * much * math.cos(a)


def frames(back, near, move, seconds, strength, water, size):
    n = round(seconds * FPS)
    for i in range(n):
        t = i / n if move == "loop" else i / (n - 1)
        img = place(ripple(back, water, t, max(1, round(seconds / 4))) if water else back, *path(move, t, 0, strength), size)
        for k, layer in enumerate(near, 1):
            top = place(layer, *path(move, t, k, strength), size)
            img.paste(top, (0, 0), top)
        yield img


def paint(w=1280, h=720):
    """The demo picture: a lake at first light, painted in three layers."""
    rnd, grain = random.Random(3), np.random.default_rng(3)
    y = np.linspace(0, 1, h)[:, None, None]
    stops = [(0, (36, 48, 84)), (.30, (120, 104, 136)), (.50, (246, 178, 132)), (.585, (255, 222, 168)), (.60, (214, 156, 134)), (.78, (92, 88, 124)), (1, (26, 36, 66))]
    a = np.stack([np.interp(y[:, 0, 0], [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], -1)[:, None, :].repeat(w, 1)
    xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    sun = np.exp(-(((xx - 820) / 210) ** 2 + ((yy - 405) / 150) ** 2))[..., None]
    a = a + sun * np.array([70, 48, 18])
    back = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(back)
    d.ellipse((786, 352, 858, 424), fill=(255, 244, 214))
    line = int(h * .59)
    for base, high, c, seed in ((line, 150, (136, 112, 142), 2), (line, 92, (92, 82, 118), 5), (line, 46, (56, 58, 92), 8)):
        r = random.Random(seed)
        ph = [r.uniform(0, 6) for _ in range(5)]
        ridge = [(x, base - high * (.52 + .30 * math.sin(x / 210 + ph[0]) + .16 * math.sin(x / 83 + ph[1]) + .06 * math.sin(x / 31 + ph[2]) + .03 * math.sin(x / 11 + ph[3]))) for x in range(0, w + 6, 6)]
        d.polygon([(0, base)] + ridge + [(w, base)], fill=c)
    up = back.crop((0, line - 285, w, line)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(4))
    back.paste(Image.blend(back.crop((0, line, w, line + 285)), up, .62), (0, line))
    d = ImageDraw.Draw(back)
    for i in range(120):                                      # light on the water
        yy = line + 4 + (i / 120) ** 1.6 * 200
        half = (6 + i * .5) * rnd.uniform(.3, 1)
        x = 822 + rnd.uniform(-1, 1) * (10 + i * .55)
        d.line((x - half, yy, x + half, yy), fill=(255, 226, 176), width=2)
    a = np.asarray(back, float) + grain.normal(0, 3.2, (h, w, 1))
    back = Image.fromarray(a.clip(0, 255).astype(np.uint8))

    boat = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))    # painted twice as big: smooth edges
    d = ImageDraw.Draw(boat)
    bx, by, ink = 860, 1010, (30, 30, 54, 255)
    d.polygon([(bx - 250, by - 34), (bx - 190, by + 34), (bx + 170, by + 34), (bx + 262, by - 48), (bx + 160, by - 14), (bx - 160, by - 12)], fill=ink)
    d.polygon([(bx - 190, by + 38), (bx + 170, by + 38), (bx + 120, by + 74), (bx - 140, by + 74)], fill=(24, 28, 54, 120))
    d.polygon([(bx - 70, by - 6), (bx - 62, by - 118), (bx - 26, by - 152), (bx + 14, by - 118), (bx + 40, by - 6)], fill=(44, 38, 62, 255))
    d.ellipse((bx - 52, by - 206, bx + 4, by - 142), fill=(44, 38, 62, 255))
    d.polygon([(bx - 78, by - 178), (bx + 32, by - 178), (bx - 18, by - 226)], fill=(66, 50, 70, 255))
    d.line((bx + 6, by - 96, bx + 118, by - 74, bx + 250, by + 60), fill=(44, 38, 62, 255), width=11)
    d.line((bx + 214, by - 44, bx + 214, by - 150, bx + 236, by - 158), fill=ink, width=6)
    for r, c in ((74, (255, 190, 96, 26)), (48, (255, 196, 104, 44)), (28, (255, 206, 120, 90)), (15, (255, 238, 190, 255))):
        g = Image.new("RGBA", boat.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((bx + 236 - r, by - 136 - r, bx + 236 + r, by - 136 + r), fill=c)
        boat = Image.alpha_composite(boat, g)
    reeds = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(reeds)
    for i in range(74):
        x = rnd.choice((rnd.triangular(-60, 560, 40), rnd.triangular(2080, 2640, 2600)))
        tall, lean, c = rnd.uniform(280, 760), rnd.uniform(-90, 120), rnd.choice(((16, 22, 42, 255), (20, 28, 50, 255), (12, 17, 34, 255)))
        curve = [(x + lean * (s / 12) ** 2, h * 2 + 30 - tall * s / 12) for s in range(13)]
        for s, (p, q) in enumerate(zip(curve, curve[1:])):
            d.line((p, q), fill=c, width=max(3, int(13 - s * .8)))
        if i % 3 == 0:
            tx, ty = curve[-1]
            d.rounded_rectangle((tx - 11, ty - 74, tx + 11, ty + 34), 11, fill=(52, 34, 44, 255))
    reeds = reeds.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
    return back, [boat.resize((w, h), Image.LANCZOS), reeds]


def save(pics, out, name="moved"):
    out.mkdir(parents=True, exist_ok=True)
    pics = list(pics)
    small = [p.resize((560, round(560 * p.height / p.width)), Image.LANCZOS) for p in pics[::2]]
    pal = small[0].quantize(200)
    gif = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in small]
    gif[0].save(out / f"{name}.gif", save_all=True, append_images=gif[1:], duration=2000 // FPS, loop=0)
    sheet = Image.new("RGB", (small[0].width * 3 + 16, small[0].height * 2 + 12), (246, 243, 237))
    for k in range(6):
        sheet.paste(small[k * (len(small) - 1) // 5], (4 + k % 3 * (small[0].width + 4), 4 + k // 3 * (small[0].height + 4)))
    sheet.save(out / f"{name}.png")
    if shutil.which("ffmpeg"):
        w, h = pics[0].size
        run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                                "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", str(out / f"{name}.mp4")], stdin=subprocess.PIPE)
        for p in pics:
            run.stdin.write(p.tobytes())
        run.stdin.close()
        run.wait()
    return pics


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("picture")
    p.add_argument("out", type=Path)
    p.add_argument("--move", default="loop", choices=("push", "pull", "left", "right", "loop"))
    p.add_argument("--near", action="append", default=[])
    p.add_argument("--seconds", type=float, default=4)
    p.add_argument("--strength", type=float, default=1)
    p.add_argument("--water", type=float, default=0)
    o = p.parse_args()
    demo = o.picture == "demo"
    if not .5 <= o.seconds <= 60:
        p.error("--seconds goes from 0.5 to 60")
    if demo:
        (back, near), o.water, o.strength, o.seconds = paint(), .60, 1.3, 3
    else:
        back, near = Image.open(o.picture).convert("RGB"), [Image.open(n).convert("RGBA") for n in o.near]
        if any(n.size != back.size for n in near):
            sys.exit("every --near picture must be exactly as big as the back picture")
    w = min(720 if demo else 1280 if back.width >= back.height else 720, back.width) // 2 * 2
    pics = save(frames(back, near, o.move, o.seconds, o.strength, o.water, (w, round(w * back.height / back.width / 2) * 2)), o.out)
    g = [np.asarray(q.convert("L").resize((320, 180)), float) for q in pics]
    steps = [np.abs(a - b).mean() for a, b in zip(g, g[1:])]
    seam = np.abs(g[-1] - g[0]).mean()
    print(f"{len(pics)} pictures. A step: middle {np.median(steps):.2f}, biggest {max(steps):.2f}. Last to first: {seam:.2f}")
    if demo:
        back.save(o.out / "back.png")
        return 0 if max(steps) < 3 * np.median(steps) and seam < 2 * np.median(steps) else 1
    return 0


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the picture",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the picture is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film. Is the name right?"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    sys.exit(main())
