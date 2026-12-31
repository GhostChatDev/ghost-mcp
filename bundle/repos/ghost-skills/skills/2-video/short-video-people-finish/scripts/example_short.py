#!/usr/bin/env python3
"""A whole short video of 11 seconds drawn by code: an advert for an invented little game, "Moth Post".
It shows the rules of the skill at work: movement in the first picture, five changes, words in the
safe part, and an end that flies straight back into the beginning.

  python3 example_short.py demo OUT_FOLDER      moth-post.gif, moth-post.png (9 pictures), moth-post.mp4 if ffmpeg is there
Needs Python 3.10+ and Pillow. No network. Writes only in OUT_FOLDER.
"""
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat

W, H, SS, FPS, LONG = 360, 640, 2, 15, 11.0
NIGHT, NIGHT2, WALL, WALL2 = (13, 17, 40), (38, 44, 92), (30, 30, 58), (22, 22, 46)
LAMP, CREAM, DARKWIN = (255, 190, 84), (246, 236, 214), (44, 46, 82)
RND = random.Random(9)
STARS = [(RND.random(), RND.random() * 1.2, RND.uniform(.6, 1.7)) for _ in range(90)]
ROOM = 190                                              # height of one floor
FLOORS = [(side, k) for k in range(-3, 12) for side in (0, 1)]
A, B, C, E = 2.2, 4.4, 6.6, 8.8                           # four words need 0.8 + 4 x 0.35 = 2.2 s: each line has them
BEATS = [(0.0, "This moth is late."), (A, "Lamps pull\nher in."), (B, "You switch\nthem off."), (C, "Now she\ncan land."), (E, "")]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def back(t):                                             # goes a little too far, then settles
    t = max(0.0, min(1.0, t)) - 1
    return 1 + 2.4 * t ** 3 + 1.4 * t ** 2


def font(size):
    for n in ("Inter-ExtraBold.otf", "Inter-Bold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(n, round(size * SS))
        except OSError:
            pass
    return ImageFont.load_default(round(size * SS))


def envelope(d, q, L, s, mid):
    d.polygon([q(-L, mid), q(L, mid), q(L, mid + L * 1.3), q(-L, mid + L * 1.3)], fill=(252, 248, 238), outline=(96, 70, 92), width=max(1, round(s * .02)))
    d.line([q(-L, mid), q(0, mid + L * .72), q(L, mid)], fill=(190, 176, 166), width=max(1, round(s * .025)))
    cx, cy = q(0, mid + L * .72)
    d.ellipse((cx - .23 * L * s, cy - .23 * L * s, cx + .23 * L * s, cy + .23 * L * s), fill=(214, 58, 62))


def moth(d, x, y, s, t, letter=1.0, lean=0.0, dark=0.0):
    """Seen from the front. s is half the wing width, in points of the small picture."""
    x, y, s = x * SS, y * SS, s * SS
    flap = 0.80 + 0.20 * math.sin(t * math.tau * 3)      # 3 beats a second: 33 whole beats in 11 s, so the loop fits

    def c_(*c):                                          # against the moon she is a dark shape
        return tuple(round(v + (n - v) * dark) for v, n in zip(c, (52, 40, 74)))

    def q(a, b):
        a, b = a * s, b * s
        return x + a * math.cos(lean) - b * math.sin(lean), y + a * math.sin(lean) + b * math.cos(lean)
    for side in (-1, 1):
        low = [(.05, .10), (.40, .06), (.86, .28), (.88, .52), (.62, .70), (.36, .62), (.10, .40)]
        top = [(.05, -.20), (.42, -.40), (.98, -.52), (1.30, -.40), (1.22, -.06), (.96, .16), (.44, .24), (.05, .16)]
        d.polygon([q(side * a * (.55 + .45 * flap), b) for a, b in low], fill=c_(196, 170, 150))
        d.polygon([q(side * a * flap, b - (1 - flap) * .25 * a) for a, b in top], fill=c_(236, 218, 190))
        rim = [(.98, -.52), (1.30, -.40), (1.22, -.06), (.96, .16), (.98, -.02), (1.08, -.14), (1.12, -.36)]
        d.polygon([q(side * a * flap, b - (1 - flap) * .25 * a) for a, b in rim], fill=c_(168, 128, 122))
        cx, cy = q(side * .72 * flap, -.16 - (1 - flap) * .18)
        for r, c in ((.15, c_(168, 128, 122)), (.10, (42, 34, 62)), (.04, (255, 214, 130))):
            d.ellipse((cx - r * s * flap, cy - r * s, cx + r * s * flap, cy + r * s), fill=c)
        for k in range(7):                                # feathered feelers
            a = k / 6
            p, p2 = q(side * (.05 + .30 * a), -.36 - .30 * a), q(side * (.05 + .30 * a + .07), -.28 - .30 * a)
            d.line((p, p2), fill=c_(236, 218, 190), width=max(1, round(s * .025)))
        d.line([q(side * .05, -.34), q(side * .35, -.66)], fill=c_(236, 218, 190), width=max(1, round(s * .03)))
    d.polygon([q(.13 * math.cos(a / 18 * math.tau), .16 + .40 * math.sin(a / 18 * math.tau)) for a in range(18)], fill=c_(214, 188, 164))
    d.polygon([q(.17 * math.cos(a / 18 * math.tau), -.22 + .17 * math.sin(a / 18 * math.tau)) for a in range(18)], fill=c_(250, 238, 216))
    for side in (-1, 1):
        cx, cy = q(side * .085, -.24)
        d.ellipse((cx - .055 * s, cy - .065 * s, cx + .055 * s, cy + .065 * s), fill=(30, 24, 48))
        d.ellipse((cx - .035 * s, cy - .045 * s, cx - .003 * s, cy - .010 * s), fill=(255, 255, 255))
    if letter > 0:
        envelope(d, q, .30, s, .36)


def sky(climb):
    img = Image.new("RGB", (W * SS, H * SS))
    d = ImageDraw.Draw(img)
    for y in range(0, H * SS, 4):
        k = y / (H * SS)
        d.rectangle((0, y, W * SS, y + 4), fill=tuple(round(a + (b - a) * k ** 1.4) for a, b in zip(NIGHT, NIGHT2)))
    for x, y, r in STARS:
        yy = ((y * H + climb * .12) % (H * 1.2)) * SS
        d.ellipse((x * W * SS - r * SS, yy - r * SS, x * W * SS + r * SS, yy + r * SS), fill=(190, 194, 226))
    return img, d


def frame(t):
    t %= LONG
    street = A <= t < E
    climb = 0 if t < A else (t - A) * 200 if t < C else 882 + 210 * (1 - (1 - min(1, (t - C) / .9)) ** 2) * .45
    img, d = sky(climb if street else 0)
    glow = Image.new("RGB", (W // 2, H // 2))
    g = ImageDraw.Draw(glow)
    x, y, size, letter, lean, dark, taps = W / 2, 330, 0, 1.0, 0.0, 0.0, []
    if street:
        if t >= C:                                        # the moon and the letter box on the last roof
            up = (1 - ease((t - C) / .8)) * -260
            d.ellipse(((W / 2 - 84) * SS, (258 + up) * SS, (W / 2 + 84) * SS, (426 + up) * SS), fill=(250, 238, 204))
            for a, b, r in ((-34, 312, 17), (30, 360, 25), (28, 292, 10)):
                d.ellipse(((W / 2 + a - r) * SS, (b + up - r) * SS, (W / 2 + a + r) * SS, (b + up + r) * SS), fill=(236, 218, 178))
            g.ellipse((W / 4 - 56, 114 + up / 2, W / 4 + 56, 226 + up / 2), fill=(46, 40, 32))
        for side, k in FLOORS:
            top = H - 170 - k * ROOM + climb
            if t >= C and k > 7 or top > H or top < -ROOM:
                continue
            x1 = 0 if side == 0 else W - 92
            d.rectangle((x1 * SS, top * SS, (x1 + 92) * SS, (top + ROOM + 1) * SS), fill=WALL if side == 0 else WALL2)
            d.rectangle((x1 * SS, (top + ROOM - 7) * SS, (x1 + 92) * SS, (top + ROOM) * SS), fill=(18, 18, 38))
            wx, wy = x1 + (18 if side == 0 else 22), top + 42 + 44 * side
            off = B + .05 + .23 * (k * 2 + side - 4)             # when a finger puts it out
            lit = t < off
            box = (wx * SS, wy * SS, (wx + 52) * SS, (wy + 84) * SS)
            d.rectangle(box, fill=LAMP if lit else DARKWIN)
            if lit:
                g.rectangle((wx / 2 - 4, wy / 2 - 4, wx / 2 + 30, wy / 2 + 46), fill=(210, 130, 50))
            d.rectangle(((wx + 24.5) * SS, wy * SS, (wx + 27.5) * SS, (wy + 84) * SS), fill=WALL)
            d.rectangle((wx * SS, (wy + 38) * SS, (wx + 52) * SS, (wy + 41) * SS), fill=WALL)
            if 0 <= t - off < .4 and 0 < wy < H - 60:
                taps.append((wx + 26, wy + 42, (t - off) / .4))
        size = 50
        pull = math.sin((t - A) / (B - A) * math.tau * 1.5) if t < B else 0.0
        x, y, lean = W / 2 + 74 * pull, 400 + 14 * math.sin(t * 5), .35 * pull
        if t >= C:                                        # she lands, the letter goes in
            y = 400 - 66 * ease((t - C) / .9)
            letter, dark = float(t < C + .9), ease((t - C - .1) / .5) * .92
            bx, by = W / 2, 470 + 260 * (1 - ease((t - C) / .8))
            d.rectangle(((bx - 88) * SS, (by + 70) * SS, (bx + 88) * SS, (by + 400) * SS), fill=WALL)
            d.polygon([((bx + a) * SS, (by + b) * SS) for a, b in ((-104, 70), (104, 70), (84, 52), (-84, 52))], fill=(18, 18, 38))
            d.rounded_rectangle(((bx - 32) * SS, (by - 26) * SS, (bx + 32) * SS, (by + 56) * SS), 16 * SS, fill=(214, 58, 62))
            d.rounded_rectangle(((bx - 21) * SS, (by - 6) * SS, (bx + 21) * SS, (by + 1) * SS), 3 * SS, fill=(74, 16, 34))
            fall = ease((t - C - .9) / .45)
            if t >= C + .9 and fall < 1:
                ly, L = y + 24 + (by - 30 - y) * fall, 19 * SS
                envelope(d, lambda a, b: (bx * SS + a * L, ly * SS + b * L * (1 - .8 * fall)), 1.0 - .2 * fall, L * .3, -.65)
    if t < A:                                             # start: she comes straight at us
        size, y = 114 + 13 * t, 392 + 9 * math.sin(t / LONG * math.tau * 11)
    elif t >= E:                                        # end: title, and she flies back into the first picture
        e = ease((t - E - 1.2) / 1.0)
        size, y, letter = 34 + 80 * e, 470 - 78 * e + 9 * math.sin(t / LONG * math.tau * 11), 1.0
    if size > 0:
        moth(d, x, y, size, t, letter, lean, dark)
    img = ImageChops.screen(img, glow.filter(ImageFilter.GaussianBlur(13)).resize(img.size, Image.BILINEAR))
    d = ImageDraw.Draw(img)
    for px, py, k in taps:
        r = (10 + 30 * ease(k)) * SS
        d.ellipse((px * SS - r, py * SS - r, px * SS + r, py * SS + r), outline=CREAM, width=round((1 - k) * 5 * SS) + 1)
    start, text = [b for b in BEATS if b[0] <= t][-1]
    if text:
        pop = back((t - start) / .22) if start else 1.0    # the first line is there from the first picture
        out = 1 - ease((t - A + .1) / .1) if start == 0 else 1
        f = font(33 * max(.05, pop))
        d.multiline_text((W / 2 * SS, 160 * SS), text, font=f, fill=CREAM if out > .5 else (120, 122, 150), anchor="mm", align="center",
                         spacing=6 * SS, stroke_width=5 * SS, stroke_fill=NIGHT)
    elif t < LONG - .05:
        k = back((t - E) / .28) * (1 - ease((t - LONG + .25) / .2))
        d.text((W / 2 * SS, 205 * SS), "MOTH POST", font=font(max(.6, 50 * k)), fill=LAMP, anchor="mm")
        d.text((W / 2 * SS, 250 * SS), "free demo", font=font(max(.6, 27 * k)), fill=CREAM, anchor="mm")
    return img.resize((W, H), Image.LANCZOS)


def film():
    return [frame(i / FPS) for i in range(round(LONG * FPS))]


def write_mp4(pics, path, fps=FPS):
    run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{pics[0].width}x{pics[0].height}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
    for p in pics:
        run.stdin.write(p.tobytes())
    run.stdin.close()
    return run.wait() == 0


def demo(out):
    out.mkdir(parents=True, exist_ok=True)
    pics = film()
    pal = Image.new("RGB", (W * 3, H))
    for k, t in enumerate((.4, 3.4, 7.8)):
        pal.paste(pics[int(t * FPS)], (k * W, 0))
    pal = pal.quantize(128, dither=Image.Dither.NONE)
    small = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in pics]
    small[0].save(out / "moth-post.gif", save_all=True, append_images=small[1:], duration=[70, 70, 60] * (len(small) // 3), loop=0)
    sheet = Image.new("RGB", (9 * 184 + 4, 324), CREAM)
    for k, t in enumerate((0, 1.7, 2.8, 3.8, 5.2, 6.2, 7.8, 9.6, 10.9)):
        sheet.paste(pics[int(t * FPS)].resize((180, 320), Image.LANCZOS), (4 + k * 184, 2))
    sheet.save(out / "moth-post.png")
    if shutil.which("ffmpeg"):
        write_mp4(pics, out / "moth-post.mp4")
    seam = sum(ImageStat.Stat(ImageChops.difference(pics[-1], pics[0])).mean) / 3
    step = sum(ImageStat.Stat(ImageChops.difference(pics[0], pics[1])).mean) / 3
    print(f"{len(pics)} pictures, {len(pics) / FPS:g} s. Last to first picture: {seam:.1f}, an ordinary step: {step:.1f}")
    return 0 if seam < 2.5 * step + 1 else 1


if __name__ == "__main__":
    sys.exit(demo(Path(sys.argv[2])) if len(sys.argv) == 3 and sys.argv[1] == "demo" else __doc__)
