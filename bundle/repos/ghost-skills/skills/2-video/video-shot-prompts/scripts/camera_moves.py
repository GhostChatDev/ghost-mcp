#!/usr/bin/env python3
"""Show eight camera moves side by side, so that a person can point at the one they mean.

  python3 camera_moves.py demo OUT_FOLDER               all eight: camera-moves.gif + camera-moves.png
  python3 camera_moves.py one push-in OUT_FOLDER        one move, bigger
  names: still push-in pull-back pan tilt orbit follow rise
Needs Python 3.10+ and Pillow. No network. Writes only in OUT_FOLDER.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

W, H, SS = 320, 180, 2            # one small picture, drawn twice as big and then made smaller
FRAMES, FPS = 40, 12
SKY, SKYLOW, GROUND, FARGROUND = (28, 38, 74), (238, 158, 116), (38, 52, 62), (92, 88, 104)
WORDS = {                         # name: (label, words to copy into a prompt)
    "still": ("Still", "camera fixed, nothing moves but her"),
    "push-in": ("Push in", "slow push in, from whole body to face"),
    "pull-back": ("Pull back", "slow pull back until the place is seen"),
    "pan": ("Pan", "camera stays put and turns to the right"),
    "tilt": ("Tilt up", "tilts up from her boots to the sky"),
    "orbit": ("Orbit", "quarter circle around her, same distance"),
    "follow": ("Follow", "moves beside her at walking pace"),
    "rise": ("Rise", "rises straight up, looking down at her"),
}
RND = random.Random(4)
TREES = [(math.cos(a) * r, math.sin(a) * r, h) for a, r, h in
         ((i * 0.449 + RND.uniform(-.12, .12), RND.uniform(8, 15), RND.uniform(2.6, 5)) for i in range(14))]
TREES = [q for q in TREES if not (q[1] < -5 and abs(q[0]) < 7)]      # none in the camera's way
HILLS = [(RND.uniform(0, 6.28), RND.uniform(.05, .10), k) for k in (3, 5, 9)]


def ease(t):
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def camera(move, t):
    """Where the camera is at t (0 to 1): x, height, z, turn, tilt, and where the person is."""
    e, walk = ease(t), 0.0
    x, y, z, turn, tilt = 0.0, 1.5, -6.5, 0.0, -0.03
    if move == "still":
        walk = -2.1 + 4.2 * t
    elif move == "push-in":
        z, tilt = -8.5 + 6.6 * e, -0.05 + 0.05 * e
    elif move == "pull-back":
        z, y, tilt = -2.0 - 11 * e, 1.5 + 1.2 * e, -0.06 * e
    elif move == "pan":
        turn = -0.42 + 0.84 * e
    elif move == "tilt":
        z, y, tilt = -4.2, 1.1, -0.30 + 0.82 * e
    elif move == "orbit":
        a = -0.8 + 1.6 * e
        x, z, turn = 5.6 * math.sin(a), -5.6 * math.cos(a), -a
    elif move == "follow":
        walk = -4 + 8 * t
        x = walk
    elif move == "rise":
        y, tilt, z = 1.4 + 7.6 * e, -0.03 - 0.80 * e, -6.6
    return x, y, z, turn, tilt, walk


def frame(move, t, w=W, h=H):
    sw, sh = w * SS, h * SS
    cx, cy, cz, turn, tilt, walk = camera(move, t)
    focus = sw * 0.95
    ct, st, cp, sp = math.cos(turn), math.sin(turn), math.cos(tilt), math.sin(tilt)

    def view(p):
        dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
        dx, dz = dx * ct - dz * st, dx * st + dz * ct
        return dx, dy * cp - dz * sp, dy * sp + dz * cp

    def spot(p):
        a, b, d = view(p)
        d = max(d, 0.15)
        return sw / 2 + a / d * focus, sh / 2 - b / d * focus, focus / d

    img = Image.new("RGB", (sw, sh))
    d = ImageDraw.Draw(img)
    horizon = sh / 2 + math.tan(tilt) * focus
    for y in range(0, sh, 2):                                         # sky, then ground
        if y < horizon:
            c = mix(SKYLOW, SKY, ((horizon - y) / (sh * 0.75)) ** 0.75)
        else:
            c = mix(FARGROUND, GROUND, ((y - horizon) / (sh * 0.45)) ** 0.6)
        d.rectangle((0, y, sw, y + 2), fill=c)
    for i in range(60):                                               # stars, fixed to the sky
        a, up = i * 2.4, 0.42 + (i * 0.37 % 0.8)
        px, py, _ = spot((cx + 90 * math.sin(a), cy + 90 * math.tan(up), cz + 90 * math.cos(a)))
        if view((cx + 90 * math.sin(a), cy + 90 * math.tan(up), cz + 90 * math.cos(a)))[2] > 1:
            d.ellipse((px - 1.3, py - 1.3, px + 1.3, py + 1.3), fill=(206, 210, 232))
    ridge = []
    for px in range(0, sw + 8, 8):                                    # far hills
        a = turn * -1 + math.atan((px - sw / 2) / focus)
        up = 0.07 + sum(amp * 0.5 * math.sin(k * a + ph) for ph, amp, k in HILLS)
        ridge.append((px, horizon - max(up, 0.01) * focus))
    d.polygon(ridge + [(sw, horizon + 1), (0, horizon + 1)], fill=(88, 74, 108))
    for k in range(-14, 15):                                          # planks of a path: they show depth
        a, b = k * 1.1, k * 1.1 + 0.86
        quad = [(a, 0, -.75), (b, 0, -.75), (b, 0, .75), (a, 0, .75)]
        if min(view(p)[2] for p in quad) > 0.3:
            d.polygon([spot(p)[:2] for p in quad], fill=(126, 104, 98))

    things = [(view((x, 1, z))[2], "tree", (x, z, hh)) for x, z, hh in TREES if abs(z) > 2]
    things += [(view((walk, 1, 0))[2], "person", walk), (view((3.6, 1, 4.6))[2], "hut", (3.6, 4.6))]
    for depth, kind, info in sorted(things, key=lambda q: -q[0]):
        if depth < 0.7:
            continue
        if kind == "tree":
            x, z, hh = info
            px, py, s = spot((x, 0, z))
            tx, ty, _ = spot((x, hh, z))
            c = mix((22, 38, 48), (84, 78, 104), (depth - 6) / 20)
            for k, wide in ((0.12, 1.0), (0.38, 0.8), (0.62, 0.55)):
                ax, ay = px + (tx - px) * k, py + (ty - py) * k
                top = min(1.0, k + 0.45)
                bx, by = px + (tx - px) * top, py + (ty - py) * top
                r = s * hh * 0.26 * wide
                d.polygon([(ax - r, ay), (ax + r, ay), (bx, by)], fill=c)
        elif kind == "hut":
            x, z = info
            a, b, ht = 1.7, 1.3, 2.0
            sides = [((-a, -b), (a, -b), (74, 62, 80)), ((-a, b), (-a, -b), (56, 50, 70)),
                     ((a, -b), (a, b), (98, 76, 86)), ((a, b), (-a, b), (50, 46, 64))]
            sides.sort(key=lambda q: -view((x + (q[0][0] + q[1][0]) / 2, 1, z + (q[0][1] + q[1][1]) / 2))[2])
            for (x1, z1), (x2, z2), c in sides:
                d.polygon([spot(p)[:2] for p in ((x + x1, 0, z + z1), (x + x2, 0, z + z1 * 0 + z2),
                                                 (x + x2, ht, z + z2), (x + x1, ht, z + z1))], fill=c)
                if z1 == z2 == -b:                                     # a lit window looks at us
                    d.polygon([spot(p)[:2] for p in ((x - .5, .8, z - b), (x + .4, .8, z - b),
                                                     (x + .4, 1.5, z - b), (x - .5, 1.5, z - b))], fill=(255, 206, 120))
                d.polygon([spot(p)[:2] for p in ((x + x1 * 1.15, ht, z + z1 * 1.15),
                                                 (x + x2 * 1.15, ht, z + z2 * 1.15), (x, ht + 1.3, z))], fill=mix(c, (30, 28, 46), .55))
        else:
            step = math.sin(t * FRAMES / FPS * 7.5) if move in ("still", "follow") else 0

            def q(dx, yy):                                             # a flat figure that looks at the camera
                a, b, s = spot((walk, yy, 0))
                return a + dx * s, b
            _, _, s = spot((walk, 1, 0))
            d.ellipse((*q(-.42, .05), q(.42, 0)[0], q(0, 0)[1] + .1 * s), fill=(30, 36, 48))
            for side in (-1, 1):
                d.line([q(side * .10, .55), q(side * .10 + side * step * .17, .04)], fill=(28, 26, 40), width=max(2, int(.13 * s)))
            d.polygon([q(-.17, 1.38), q(.17, 1.38), q(.34, .42), q(-.34, .42)], fill=(214, 62, 54))
            d.polygon([q(.02, 1.38), q(.17, 1.38), q(.34, .42), q(.08, .42)], fill=(172, 44, 50))
            d.line([q(.17, 1.25), q(.40, .92)], fill=(172, 44, 50), width=max(2, int(.11 * s)))
            hx, hy = q(0, 1.55)
            d.ellipse((hx - .155 * s, hy - .17 * s, hx + .155 * s, hy + .17 * s), fill=(236, 186, 154))
            d.pieslice((hx - .19 * s, hy - .22 * s, hx + .19 * s, hy + .18 * s), 180, 360, fill=(44, 34, 48))
            if s > 60:
                for side in (-1, 1):
                    d.ellipse((hx + side * .06 * s - .014 * s, hy + .02 * s, hx + side * .06 * s + .014 * s, hy + .055 * s), fill=(44, 34, 48))
                d.arc((hx - .05 * s, hy + .05 * s, hx + .05 * s, hy + .11 * s), 20, 160, fill=(150, 80, 70), width=max(1, int(.012 * s)))
            lx, ly = q(.42, .80)                                       # her lantern
            for r, c in ((.17, (150, 104, 84)), (.10, (255, 214, 130)), (.05, (255, 246, 214))):
                d.ellipse((lx - r * s, ly - r * s, lx + r * s, ly + r * s), fill=c)
    return img.resize((w, h), Image.LANCZOS)


def font(size, bold=False):
    names = (["Inter-SemiBold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"] if bold else ["Inter-Medium.otf", "DejaVuSans.ttf", "Arial.ttf"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def sheet(moves, t, w=W, h=H, cols=4):
    gap, text = 14, 50
    rows = math.ceil(len(moves) / cols)
    img = Image.new("RGB", (cols * (w + gap) + gap, rows * (h + text + gap) + gap), (246, 243, 237))
    d = ImageDraw.Draw(img)
    for i, m in enumerate(moves):
        x, y = gap + i % cols * (w + gap), gap + i // cols * (h + text + gap)
        img.paste(frame(m, t, w, h), (x, y))
        d.text((x, y + h + 6), WORDS[m][0], font=font(17, True), fill=(34, 32, 44))
        d.text((x, y + h + 28), WORDS[m][1], font=font(13), fill=(98, 92, 104))
    return img


def save(moves, out, name, **kw):
    out.mkdir(parents=True, exist_ok=True)
    big = [sheet(moves, i / (FRAMES - 1), **kw) for i in range(FRAMES)]
    three = Image.new("RGB", (big[0].width, big[0].height * 3))
    for k, i in enumerate((0, FRAMES // 2, FRAMES - 1)):
        three.paste(big[i], (0, k * big[0].height))
    pal = three.quantize(220, dither=Image.Dither.NONE)                 # colours of the beginning, middle and end
    small = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in big]
    ms = [1000 // FPS] * FRAMES
    ms[0], ms[-1] = 700, 1100
    small[0].save(out / f"{name}.gif", save_all=True, append_images=small[1:], duration=ms, loop=0, optimize=False)
    three.save(out / f"{name}.png")


def check():
    bad = []
    for m in WORDS:                                                    # each move must really change the picture
        a, b = frame(m, 0), frame(m, 1)
        diff = sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3
        print(f"  {m:10s} change from first to last picture: {diff:5.1f}")
        if diff < 1.0:
            bad.append(m)
    return bad


def main(a):
    if len(a) == 2 and a[0] == "demo":
        save(list(WORDS), Path(a[1]), "camera-moves")
        bad = check()
        size = (Path(a[1]) / "camera-moves.gif").stat().st_size
        print(f"camera-moves.gif {size // 1024} KB, camera-moves.png: first, middle, last")
        return 1 if bad or size < 20000 else 0
    if len(a) == 3 and a[0] == "one" and a[1] in WORDS:
        save([a[1]], Path(a[2]), a[1], w=640, h=360, cols=1)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
