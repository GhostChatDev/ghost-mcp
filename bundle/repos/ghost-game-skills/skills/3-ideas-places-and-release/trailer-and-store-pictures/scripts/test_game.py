#!/usr/bin/env python3
"""A small painted stand-in for a game, so that trailer.py and store_pictures.py have something to cut.

  python3 test_game.py demo OUT_FOLDER       frames of seven shots (20 a second, 640 x 360) in folders, and key.png

An invented hero with a lamp and a blade, in black shapes before mist. Your own trailer uses frames of your real game instead.
Needs numpy and Pillow."""
import functools, os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw

W, H, FPS = 640, 360, 20
PLACES = {  # sky above, sky at the ground, three layers from far to near, light
    "wood": ((24, 44, 66), (150, 176, 170), ((94, 130, 134), (48, 80, 90), (10, 20, 28)), (255, 190, 96)),
    "red": ((74, 34, 52), (244, 158, 104), ((184, 96, 82), (112, 48, 56), (28, 12, 22)), (255, 226, 140)),
    "ice": ((14, 26, 58), (120, 172, 208), ((78, 122, 168), (38, 66, 112), (8, 14, 32)), (150, 240, 255))}
GROUND = 292


@functools.lru_cache
def backdrop(kind, big_ones=False, seed=3):
    """Sky and three layers, each wide enough to move past."""
    g = np.random.default_rng(seed); top, low, cols, _ = PLACES[kind]; t = np.clip(np.linspace(0, 1.25, H), 0, 1)[:, None, None]
    sky = Image.fromarray(np.broadcast_to(np.array(top) * (1 - t) + np.array(low) * t, (H, W, 3)).astype(np.uint8)); out = []; big = (3200, H * 2)
    for n, c in enumerate(cols):
        im = Image.new("RGBA", big); d = ImageDraw.Draw(im); base = (250, 272, GROUND)[n] * 2; x = -100
        while x < big[0] + 100 and n < 2:
            s = (.8, 1.25)[n] * g.uniform(.8, 1.3)
            if kind == "wood":
                w = 14 * s; d.polygon([(x - w, base), (x - w * .5, -20), (x + w * .5, -20), (x + w, base)], c)
                for _ in range(4): y = g.uniform(20, 300); e = g.choice([-1, 1]); d.line([x, y, x + e * 60 * s, y - 34 * s], c, int(7 * s)); d.ellipse([x + e * 60 * s - 44 * s, y - 66 * s, x + e * 60 * s + 44 * s, y - 12 * s], c)
                x += g.uniform(90, 190) * s
            elif kind == "red":
                w = g.uniform(60, 130) * s; h = g.uniform(120, 330) * s; d.polygon([(x - w, base), (x - w * .72, base - h * .7), (x - w * .8, base - h), (x + w * .6, base - h * 1.04), (x + w * .55, base - h * .6), (x + w, base)], c); x += g.uniform(170, 330) * s
            else:
                w = g.uniform(20, 44) * s; h = g.uniform(120, 360) * s; d.polygon([(x - w, 0), (x + w, 0), (x + g.uniform(-9, 9), h)], c); h = g.uniform(60, 240) * s; d.polygon([(x + 50 - w, base), (x + 50 + w, base), (x + 58, base - h)], c); x += g.uniform(70, 150) * s
        d.rectangle([0, base - 1, big[0], big[1]], c)
        if n == 2:
            for x in g.uniform(0, big[0], 420): d.line([x, base + 2, x + g.uniform(-6, 6), base - g.uniform(4, 15)], c, 2)
        out.append(im if big_ones else im.reduce(2))
    return sky, out


@functools.lru_cache
def glow(r, col):
    y, x = np.mgrid[-1:1:r * 2j, -1:1:r * 2j]; v = np.clip(1 - np.hypot(x, y), 0, 1) ** 2.2; return Image.fromarray((v[..., None] * np.array(col)).astype(np.uint8))


def bend(a, b, l1, l2, side):
    """Where the knee or elbow is between two points."""
    v = b - a; d = min(np.linalg.norm(v), (l1 + l2) * .999) + 1e-6; k = (l1 * l1 - l2 * l2 + d * d) / (2 * d); u = v / (np.linalg.norm(v) + 1e-6)
    return a + u * k + side * np.array([-u[1], u[0]]) * max(l1 * l1 - k * k, 0) ** .5


def limb(d, pts, w0, w1, col):
    for (a, b), wa, wb in zip(zip(pts, pts[1:]), np.linspace(w0, w1, len(pts))[:-1], np.linspace(w0, w1, len(pts))[1:]):
        n = np.array([a[1] - b[1], b[0] - a[0]]); n = n / (np.linalg.norm(n) + 1e-6); d.polygon([tuple(p) for p in (a + n * wa, b + n * wb, b - n * wb, a - n * wa)], col)
        for p, w in ((a, wa), (b, wb)): d.ellipse([p[0] - w, p[1] - w, p[0] + w, p[1] + w], col)


def figure(d, x, y, h, t, face, blade, col, scarf, run=1.0, air=0.0, lean=0.12, lamp=True):
    """h: body height in px. blade: angle in degrees, 0 is forwards, 90 is up. Gives back where the lamp and the tip are."""
    f = np.array([face, 1.0]); at = lambda px, py: np.array([x, y]) + f * [px * h, -py * h]; step = t * 2 * np.pi * 1.7; bob = .02 * run * abs(np.sin(step))
    hip = at(0, .47 - bob - .03 * run); neck = at(.02 + lean * .9, .80 - bob); head = at(.05 + lean * 1.15, .915 - bob); feet = []
    for s in (0, np.pi):
        a = step + s; feet.append(at(.02 + .30 * run * np.cos(a) + (.10 if s else -.10) * (1 - run), max(0, .20 * np.sin(a) * run) * (1 - air) + air * (.24 if s else .08)))
    tail = [neck + f * [-.02 * h, .01 * h]]                                             # the scarf: a wave that runs to its end
    for i in range(1, 7): tail.append(tail[-1] + f * [-.075 * h * (.55 + .45 * run), h * (.026 * np.sin(t * 15 - i * .95) + .045 * (1 - run) + .004)])
    limb(d, tail, .035 * h, .008 * h, scarf)
    limb(d, [hip, bend(hip, feet[1], .25 * h, .25 * h, -face), feet[1]], .055 * h, .026 * h, col); far = at(.20 + lean, .60 - bob + .03 * np.sin(step))
    if lamp: limb(d, [neck + f * [0, .05 * h], bend(neck, far, .17 * h, .17 * h, face), far], .032 * h, .02 * h, col)
    limb(d, [hip, (hip + neck) / 2, neck], .068 * h, .085 * h, col); limb(d, [hip + f * [-.05 * h, 0], hip + f * [-(.10 + .1 * run) * h, .15 * h]], .055 * h, .02 * h, col)
    limb(d, [hip, bend(hip, feet[0], .25 * h, .25 * h, -face), feet[0], feet[0] + f * [.055 * h, 0]], .058 * h, .024 * h, col); r = .078 * h
    d.ellipse([head[0] - r, head[1] - r * 1.1, head[0] + r, head[1] + r * 1.1], col); d.polygon([tuple(head + f * q * r) for q in (np.array([-1.95, -.75]), np.array([-.2, -1.28]), np.array([.8, -.8]), np.array([-.5, 1.0]), np.array([-1.0, .1]))], col)
    a = np.radians(blade); u = f * [np.cos(a), -np.sin(a)]; sh = neck + f * [.01 * h, .03 * h]; hand = sh + u * h * .27; limb(d, [sh, bend(sh, hand, .15 * h, .15 * h, face), hand], .036 * h, .022 * h, col)
    tip = hand + u * h * .62; n = np.array([-u[1], u[0]]) * h * .017; d.polygon([tuple(hand + n), tuple(tip), tuple(hand - n)], (238, 246, 250))
    return far + [0, .05 * h], tip, sh


def arc(d, mid, r, a0, a1, face, col):
    """The light a blade leaves: full at the blade, nothing at the other end."""
    k = np.linspace(0, 1, 60); a = np.radians(a0 + (a1 - a0) * k); out = [(mid[0] + face * r * np.cos(v), mid[1] - r * np.sin(v)) for v in a]; inn = [(mid[0] + face * r * (1 - .42 * q ** 1.5) * np.cos(v), mid[1] - r * (1 - .42 * q ** 1.5) * np.sin(v)) for v, q in zip(a, k)]
    d.polygon(out + inn[::-1], col)


def swing(t, start):
    """Blade angle at time t for a blow at 'start': 0.20 s drawn back, 0.10 s across, then a hold."""
    p = t - start
    if p < -.20 or p > .45: return 40.0, None
    if p < 0: return 40 + 110 * min((p + .20) / .14, 1), None
    if p < .10: a = 150 - 200 * (p / .10) ** .8; return a, (150 if p < .05 else 60, a)
    return -50 + 90 * max(p - .22, 0) / .23, ((-10 + 200 * (p - .15), -50) if p < .15 else None)


def horned(d, bx, by, k, col, eyes):
    """The old thing: shoulders, horns, two eyes."""
    P = lambda *q: [(bx + x * k, by + y * k) for x, y in q]
    d.polygon(P((-400, 900), (-330, 280), (-250, 80), (-110, -20), (0, -60), (130, -10), (300, 110), (380, 300), (440, 900)), col)
    for e in (-1, 1):
        limb(d, [np.array(p) for p in P((e * 60, -20), (e * 150, -120), (e * 130, -230), (e * 210, -290))], 26 * k, 4 * k, col); d.polygon(P((e * 24, 40), (e * 84, 12), (e * 78, 46)), eyes)


def shine(img, lamps):
    for X, Y, r, c in lamps:
        q = Image.new("RGB", img.size); q.paste(glow(int(r), tuple(c)), (int(X) - int(r), int(Y) - int(r))); img = ImageChops.add(img, q)
    return img


def frame(kind, t, seconds):
    """One picture of a shot. kind: hook, leap, light, red, ice, boss, combo."""
    place = {"red": "red", "ice": "ice", "combo": "red", "boss": "ice"}.get(kind, "wood"); sky, lay = backdrop(place); light = PLACES[place][3]; dark = kind in ("light", "boss")
    speed = {"boss": 40, "light": 70, "combo": 60}.get(kind, 190); hits = {"hook": (.5, 1.15), "leap": (1.45,), "red": (1.6,), "ice": (.7, 1.5), "combo": (.35, .7, 1.05)}.get(kind, ()); near = [h for h in hits if 0 <= t - h < .4]
    img = sky.convert("RGBA"); cam = t * speed; px = 210 + (40 * t / seconds if speed > 100 else 0); y = GROUND + 3; air = 0.0; shake = 0
    if near: k = t - near[-1]; shake = 6 * np.exp(-k * 14) * np.cos(k * 60)
    if kind == "leap": q = np.clip((t - .55) / .95, 0, 1); y -= 480 * q * (1 - q); air = float(0 < q < 1)
    for n, im in enumerate(lay): ox = int((cam * (.25, .55, 1.0)[n] + 60 * n) % (im.width - W)); img.alpha_composite(im.crop((ox, 0, ox + W, H)))
    top = Image.new("RGBA", (W * 2, H * 2)); d = ImageDraw.Draw(top); eyes = []
    if kind == "boss":
        q = np.clip(t / 1.6, 0, 1); q = q * q * (3 - 2 * q); by = 2 * (345 - 215 * q); horned(d, 900, by, 1, (6, 10, 24, 255), (190, 250, 255, 255)); eyes = [(450 + e * 28, by / 2 + 16, 60, light) for e in (-1, 1)]
    for i, h in enumerate(hits):
        gone = t - h; fx = px + 92 - min(gone, 0) * (speed if speed > 100 else 90)
        if gone < .05 and fx < W + 60: figure(d, (fx + max(gone, 0) * 150) * 2, (GROUND + 3) * 2, 212, t + i, -1, 70 + 20 * np.sin(t * 6), (26, 12, 22, 255), (170, 44, 60, 255), run=.35, lean=.10 if gone < 0 else -.12, lamp=False)
        elif .05 <= gone < .5:
            g = np.random.default_rng(i + 5); q = gone - .02
            for _ in range(34):
                v = g.uniform(60, 330); a = g.uniform(-.4, 1.3); X, Y = fx + v * np.cos(a) * q * 1.3, GROUND - 42 - v * np.sin(a) * q + 330 * q * q; r = g.uniform(2, 7.5) * (1 - gone / .5)
                d.polygon([((X + r * c) * 2, (Y + r * e) * 2) for c, e in ((1.8, 0), (0, 1), (-1.4, 0), (0, -1.1))], (26, 12, 22, 255) if g.random() < .65 else light + (255,))
    blade, trail = (-20 if kind == "light" else 35.0), None
    for h in hits:
        if -.20 <= t - h <= .45: blade, trail = swing(t, h)
    lamp, tip, sh = figure(d, px * 2, y * 2, 224, t, 1, blade, (8, 12, 18, 255), (226, 84, 52, 255), run=.45 if speed < 100 else 1.0, air=air); lamp = lamp / 2
    if trail: arc(d, sh, 224 * .89, trail[0], trail[1], 1, (255, 252, 240, 235))
    img = img.convert("RGB")
    if dark:                                                                           # light only round the lamp: the special thing of this game
        r = int(60 + 330 * np.clip((t - .7) / .5, 0, 1) ** .6) if kind == "light" else 150; m = Image.new("L", (W, H), 34 if kind == "light" else 95)
        spot = glow(r, (255, 255, 255)).convert("L").point(lambda v: min(int(v * 2.2), 255)); m.paste(255, (int(lamp[0]) - r, int(lamp[1]) - r), spot); img = ImageChops.multiply(img, Image.merge("RGB", (m, m, m)))
    img = shine(img, [(*lamp, 80, light)] + [(px + 94, GROUND - 58, 100, (255, 240, 210)) for h in hits if 0 <= t - h < .10]); img.paste(top.reduce(2), (0, 0), top.reduce(2)); img = shine(img, eyes)
    d = ImageDraw.Draw(img); X, Y = lamp; d.ellipse([X - 3, Y - 4, X + 3, Y + 4], (255, 246, 214))
    return ImageChops.offset(img, int(shake), int(shake * .5)).crop((8, 5, W - 8, H - 4)).resize((W, H)) if abs(shake) > 1 else img


SHOTS = {"hook": 2.2, "leap": 2.0, "light": 3.2, "red": 2.6, "ice": 2.4, "boss": 2.8, "combo": 1.6}


def key():
    """Key art without words, 1920 x 1080: the hero large before the light, the old thing behind him, quiet sky above for the title."""
    w, h, z = 1920, 1080, 1.5; sky, lay = backdrop("wood", True); img = sky.resize((w, h), Image.Resampling.LANCZOS); top = Image.new("RGBA", (w * 2, h * 2)); d = ImageDraw.Draw(top); light = PLACES["wood"][3]
    for n in (0, 1): c = lay[n].crop((560 + n * 700, 0, 1840 + n * 700, 720)).resize((w, h), Image.Resampling.LANCZOS); img.paste(c, (0, 0), c)
    img = Image.blend(img, Image.new("RGB", (w, h), (30, 52, 66)), .42); back = Image.new("RGBA", (w * 2, h * 2)); horned(ImageDraw.Draw(back), 2900, 900, 1.7, (17, 34, 46, 255), (255, 214, 140, 255)); back = back.reduce(2); img.paste(back, (0, 0), back)
    lamp, tip, sh = figure(d, 1240, 1830, 1080, .215, 1, 38, (8, 12, 18, 255), (232, 84, 48, 255), run=.95, lean=.16); arc(d, sh, 1080 * .89, 165, 38, 1, (255, 250, 236, 240)); lamp = lamp / 2
    img = shine(img, [(lamp[0], lamp[1], 640, (190, 130, 66)), (lamp[0], lamp[1], 230, (150, 120, 70))]); c = lay[2].crop((300, 0, 1580, 720)).resize((w, h), Image.Resampling.LANCZOS); img.paste(c, (0, 40), c); top = top.reduce(2); img.paste(top, (0, 0), top)
    img = shine(img, [(1450 + e * 90, 450 + 45, 90, (255, 180, 90)) for e in (-.52, .52)]); d = ImageDraw.Draw(img); X, Y = lamp; d.ellipse([X - 17, Y - 22, X + 17, Y + 22], (255, 246, 214)); return img


def make(out):
    for name, sec in SHOTS.items():
        f = os.path.join(out, name); os.makedirs(f, exist_ok=True)
        for i in range(int(sec * FPS)): frame(name, i / FPS, sec).save(os.path.join(f, f"{i:04d}.png"), compress_level=1)
    key().save(os.path.join(out, "key.png"))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    make(sys.argv[2]); n = sum(len(os.listdir(os.path.join(sys.argv[2], k))) for k in SHOTS); print(n, "frames"); sys.exit(0 if n == sum(int(v * FPS) for v in SHOTS.values()) else 1)
