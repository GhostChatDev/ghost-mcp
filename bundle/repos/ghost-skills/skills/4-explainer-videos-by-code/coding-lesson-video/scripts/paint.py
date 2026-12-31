#!/usr/bin/env python3
"""Painting and filming with Pillow: soft edges, fonts that are here, pictures straight into ffmpeg.
The same file is in the skills coding-lesson-video and charts-and-maps-that-move.

  python3 paint.py demo OUT_FOLDER      a one second film of a ball, and checks of size, length and soft edges

film(picture, seconds, fps, folder, name): picture(t) gives a Pillow image for the second t and must need nothing else.
Makes name.mp4 (without ffmpeg name.gif) and name-sheet.png with 12 pictures of it, and stops with exit code 1 if the file is wrong.
"""
import functools
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

PLAIN = ["-calt"] if features.check("raqm") else None      # keeps != two signs instead of one joined sign
FONTS = {"mono": ["JetBrainsMono-Bold.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf", "Menlo.ttc", "consolab.ttf"],
         "bold": ["Inter-ExtraBold.otf", "Inter-ExtraBold.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"],
         "text": ["Inter-Medium.otf", "Inter-Medium.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf"]}


@functools.lru_cache(None)
def font(size, kind="bold"):
    for name in FONTS[kind]:
        try:
            return ImageFont.truetype(name, round(size))
        except OSError:
            pass
    return sys.exit("WRONG: no font with equal letter widths; install JetBrains Mono or DejaVu Sans Mono") if kind == "mono" else ImageFont.load_default(size)


def mix(a, b, k):
    """Colour between a and b: k 0 is a, k 1 is b. Takes #rrggbb or (r, g, b)."""
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else c for c in (a, b))
    return tuple(round(x + (y - x) * min(1, max(0, k))) for x, y in zip(a, b))


def wrap(text, letters):
    """Lines of about the same length, so that no single word is left over at the end. A | in the text breaks the line there."""
    if "|" in text:
        return [x for part in text.split("|") for x in wrap(part.strip(), letters)]
    lines = textwrap.wrap(text, max(4, int(letters)))
    for n in range(max(4, int(letters)), 3, -1):
        if len(textwrap.wrap(text, n)) > len(lines):
            break
        lines = textwrap.wrap(text, n)
    return lines


def ease(x):
    """0 to 1: quick start, soft arrival."""
    return 1 - (1 - min(1, max(0, x))) ** 3


@functools.lru_cache(300)
def _corners(w, h, r):
    m = Image.new("L", (w * 3, h * 3))
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), r * 3, 255)
    return m.reduce(3)


def corners(w, h, r):
    return _corners(int(w), int(h), int(min(r, h // 2, w // 2)))


def box(im, x, y, w, h, r, colour):
    if w >= 1 and h >= 1:
        im.paste(mix(colour, colour, 0), (round(x), round(y)), corners(w, h, r))


def line(im, points, wide, colour, ends=True):
    """A line with soft edges and round ends; one point gives a dot."""
    if not points:
        return
    r, xs, ys = wide / 2, [p[0] for p in points], [p[1] for p in points]
    x0, y0 = max(0, int(min(xs) - r - 2)), max(0, int(min(ys) - r - 2))
    x1, y1 = min(im.width, int(max(xs) + r + 3)), min(im.height, int(max(ys) + r + 3))
    if x1 <= x0 or y1 <= y0:
        return
    m = Image.new("L", ((x1 - x0) * 3, (y1 - y0) * 3))
    d, p = ImageDraw.Draw(m), [((x - x0) * 3, (y - y0) * 3) for x, y in points]
    if len(p) > 1:
        d.line(p, 255, round(wide * 3), "curve")
    for x, y in ({p[0], p[-1]} if ends or len(p) == 1 else ()):
        d.ellipse((x - r * 3, y - r * 3, x + r * 3, y + r * 3), 255)
    im.paste(mix(colour, colour, 0), (x0, y0), m.reduce(3))


def film(picture, seconds, fps, folder, name, still=lambda t: False):
    """still(t) may say: nothing moved since the picture before, take the same again."""
    folder, count = Path(folder), round(seconds * fps)
    W, H = picture(0).size
    small = lambda im, w: im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
    pics = [small(picture((i + .5) * seconds / 12), 270 if H > W else 480) for i in range(12)]
    cols, (pw, ph) = 6 if H > W else 3, pics[0].size
    sheet = Image.new("RGB", (cols * (pw + 8), 12 // cols * (ph + 8)))
    for i, p in enumerate(pics):
        sheet.paste(p, (i % cols * (pw + 8), i // cols * (ph + 8)))
    sheet.save(folder / f"{name}-sheet.png")
    if not shutil.which("ffmpeg"):
        frames = [small(picture(i / 10), 480) for i in range(int(seconds * 10))]
        frames[0].save(folder / f"{name}.gif", save_all=True, append_images=frames[1:], duration=100, loop=0)
        return folder / f"{name}.gif"
    path, raw = folder / f"{name}.mp4", None
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
    for i in range(count):
        raw = picture(i / fps).tobytes() if raw is None or not still(i / fps) else raw
        ff.stdin.write(raw)
    ff.stdin.close()
    if ff.wait():
        sys.exit("WRONG: ffmpeg could not make the video")
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,nb_frames:format=duration", "-of", "json", str(path)], capture_output=True, text=True).stdout)
    v = info["streams"][0]
    if (v["width"], v["height"], int(v["nb_frames"])) != (W, H, count) or abs(float(info["format"]["duration"]) - seconds) > .1:
        sys.exit(f"WRONG: size, length or number of pictures: {info}")
    return path


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)

    def ball(t):
        im = Image.new("RGB", (320, 240), "#ffd23f")
        box(im, 40, 190, 240, 14, 7, "#17132b")
        line(im, [(160, 160 - 100 * (1 - (2 * t - 1) ** 2))], 60, "#c92a52")
        return im
    if len({p for _, p in ball(0).getcolors(9999)}) < 9:
        sys.exit("WRONG: the edges are not soft")
    print("GOOD:", film(ball, 1, 30, sys.argv[2], "ball"))
