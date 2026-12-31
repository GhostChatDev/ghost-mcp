#!/usr/bin/env python3
"""The drawn person for talking_figure.py: room, body, head, mouth shapes. Change the drawing here.

  python3 draw_figure.py demo OUT        writes OUT/faces.png: 8 mouths and looks side by side

person(d, K, colours, t, o, wd, hiss, eye, brow, nod, hand, look, short) draws one moment:
o mouth open 0 to 1, wd wide .5 to 1.15, hiss teeth together 0 to 1, eye open 0 to 1, brow lifted 0 to 1,
nod down 0 to 1, hand lifted 0 to 1, look to the side -1 to 1. Needs Python 3.10, numpy, Pillow.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LOOK = dict(skin="e8b08c", hair="3a2430", top="d9952b", wall="2f5d62")
mix = lambda a, b, t: tuple(int(p + (q - p) * t) for p, q in zip(a, b))


def smooth(pts, n=8):
    """A soft closed line through the points."""
    p = np.array(pts, float); a, b, c, d = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0)
    t = np.linspace(0, 1, n, endpoint=False)[None, :, None]
    q = .5 * (2 * b[:, None] + (c - a)[:, None] * t + (2 * a - 5 * b + 4 * c - d)[:, None] * t ** 2 + (3 * b - a - 3 * c + d)[:, None] * t ** 3)
    return q.reshape(-1, 2)


oval = lambda x, y, rx, ry, n=36: np.array([(x + rx * math.cos(k / n * math.tau), y + ry * math.sin(k / n * math.tau)) for k in range(n)])


def room(w, h, wall):
    """Behind the person: calm, a little out of focus, lighter behind the head."""
    im = Image.new("RGB", (540, 960), wall); d = ImageDraw.Draw(im)
    dark, light = mix(wall, (10, 16, 24), .35), mix(wall, (255, 236, 200), .22)
    d.rectangle([0, 250, 540, 262], fill=dark); d.rectangle([0, 470, 540, 482], fill=dark)
    for x, y, c, ww, hh in ((24, 250, (206, 120, 80), 44, 60), (76, 250, (236, 214, 176), 30, 84), (452, 250, (222, 172, 84), 52, 46), (30, 470, (236, 214, 176), 60, 50), (470, 470, (190, 96, 78), 46, 88)):
        d.rounded_rectangle([x, y - hh, x + ww, y], 9, fill=mix(c, wall, .3))
    for k in range(7):
        d.polygon(smooth([(424, 250), (404 + k * 14, 214), (390 + k * 20, 150 + abs(k - 3) * 14), (414 + k * 12, 216)]), fill=mix((96, 150, 96), wall, .25 + k % 2 * .15))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32)
    y, x = np.mgrid[0:960, 0:540]
    glow = np.exp(-(((x - 270) / 250) ** 2 + ((y - 300) / 300) ** 2))[..., None]
    a = a * (.72 + .5 * glow) + (np.array(light) - a) * glow * .25
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)


def person(d, K, c, t, o, wd, hiss, eye, brow, nod, hand, look, short):
    skin, hair, top = c["skin"], c["hair"], c["top"]
    shade, deep, edge = mix(skin, (130, 50, 40), .22), mix(top, (60, 20, 30), .28), mix(hair, (255, 200, 170), .16)
    sway = math.sin(t * 1.1) * 2.5 + math.sin(t * .53) * 3
    breath = math.sin(t * 1.7) * 1.6
    draw = lambda p, col: d.polygon([(float(x) * K, float(y) * K) for x, y in p], fill=col)
    B = lambda p: np.array(p, float) + (270 + sway * .4, 330 - breath)
    turn, up = math.radians(sway * .55 + look * 2.5), nod * 5
    def H(p):                                                       # head: turns about the neck, nods on the strong word
        p = np.array(p, float); x, y = p[:, 0], p[:, 1] - 110
        return np.stack([x * math.cos(turn) - y * math.sin(turn) + 270 + sway, x * math.sin(turn) + y * math.cos(turn) + 440 + up - breath], 1)
    limb = lambda pts, w, col: [d.line([(x * K, y * K) for x, y in pts], fill=col, width=int(w * K), joint="curve")] + [draw(oval(x, y, w / 2, w / 2), col) for x, y in (pts[0], pts[-1])]
    if not short: draw(H(oval(4, -146, 50, 46)), hair)
    draw(H(smooth([(-112, -10), (-96, -92), (0, -134), (96, -92), (112, -10), (100, 70 - short * 60), (0, 40), (-100, 70 - short * 60)])), hair)
    draw(B(smooth([(-34, 84), (34, 84), (40, 170), (0, 196), (-40, 170)])), shade)
    draw(B(smooth([(-58, 148), (0, 172), (58, 148), (140, 178), (182, 260), (196, 460), (190, 700), (-190, 700), (-196, 460), (-182, 260), (-140, 178)])), top)
    draw(B(smooth([(-52, 146), (0, 186), (52, 146), (62, 160), (0, 212), (-62, 160)])), deep)
    apron = (242, 232, 214)
    for s in (-1, 1): draw(B([(s * 74, 164), (s * 98, 168), (s * 92, 300), (s * 70, 300)]), apron)
    draw(B(smooth([(-104, 288), (0, 282), (104, 288), (122, 420), (126, 700), (-126, 700), (-122, 420)])), apron)
    draw(B(smooth([(-46, 330), (46, 330), (42, 392), (0, 402), (-42, 392)])), mix(apron, (120, 90, 60), .14))
    for s in (-1, 1):                                               # arms: the right one lifts an open hand
        h = hand if s == 1 else 0
        a, e = B([(s * 160, 226)])[0], B([(s * (196 + 8 * h), 380 - 20 * h)])[0]
        w = B([(s * (96 + 96 * h), 470 - 258 * h + math.sin(t * 9) * 2 * h)])[0]
        limb([a, e, w], 62, mix(top, deep, .75 if s == -1 else .3))
        g, q = math.radians(-90 + (1 - h) * -70 + math.sin(t * 5) * 4 * h) if s == 1 else math.radians(-20), w
        q = q + 20 * np.array((math.cos(g), math.sin(g)))
        draw(oval(*q, 25, 25), skin)
        for k, r in enumerate((44, 52, 50, 40)):
            v = g + (k - 1.5) * .3
            limb([q, q + r * np.array((math.cos(v), math.sin(v)))], 13.5, skin)
        v = g - 1.25
        limb([q, q + 36 * np.array((math.cos(v), math.sin(v)))], 14, skin)
    for s in (-1, 1):
        draw(H(oval(s * 95, 10, 15, 23)), shade); draw(H(oval(s * 97, 38, 6, 6)), (240, 200, 96))
    drop = o * 9                                                    # the jaw goes down with the mouth
    draw(H(smooth([(-92, -30), (-70, -96), (0, -112), (70, -96), (92, -30), (88, 34), (56, 88 + drop * .7), (0, 108 + drop), (-56, 88 + drop * .7), (-88, 34)])), skin)
    for s in (-1, 1): draw(H(oval(s * 60, 40, 19, 12)), mix(skin, (236, 96, 84), .28))
    gx = look * 7
    for s in (-1, 1):
        x = s * 39
        if eye > .2:
            low = lambda q: np.c_[q[:, 0], np.maximum(q[:, 1], (-14.5 + ((q[:, 0] - x) / 19) ** 2 * 9) * eye)]   # the lid rests on the iris: calm, not staring
            draw(H(low(oval(x, 0, 18.5, 18 * eye))), (255, 252, 246))
            draw(H(low(oval(x + gx + s * -1.5, -1 - look * 3, 12.5, min(12.5, 18 * eye)))), (58, 36, 34)); draw(H(oval(x + gx + 3, -5 - look * 3, 4, 4 * eye)), (255, 255, 255))
        lid = [(x + k, -14.5 * eye + (k / 21) ** 2 * (11 * eye - 5 * (1 - eye)) + 4 * (1 - eye)) for k in range(-21, 22, 6)]
        draw(H(lid + [(px, py - 4.5) for px, py in lid[::-1]]), hair)
        by = -32 - brow * 9
        arch = [(x + k, by + (k / 24) ** 2 * 8 - s * k * .06) for k in range(-23, 24, 6)]
        draw(H(arch + [(px, py - 7) for px, py in arch[::-1]]), hair)
    draw(H(smooth([(-9, 27), (0, 33), (9, 27), (0, 30)])), shade)
    draw(H(smooth([(-98, -4), (-98, -76), (-40, -128), (40, -128), (98, -76), (98, -4), (82, -50), (46, -84), (6, -72), (-44, -52), (-82, -36)])), hair)
    draw(H(smooth([(-60, -96), (-10, -114), (40, -108), (0, -102)])), edge)
    w, o = 31 * wd * (.88 + .12 * min(1, o * 4)) * (1 - .12 * o), max(0, o - .05) / .95           # mouth: corners, upper and lower lip
    lip, u = (176, 66, 66), np.linspace(-1, 1, 21)
    smile = 8 * (1 - o)
    upper = np.stack([u * w, 58 - smile * u ** 2 + smile * .8 - (1 - u ** 2) * (2 + 7 * o)], 1)
    full = 1 - np.abs(u) ** 2.7                                     # a round lower lip, not a pointed one
    lower = np.stack([u * w, 58 - smile * u ** 2 + smile * .8 + full * (1.2 + 31 * o)], 1)
    thin = np.c_[u * 2, full]                                       # lips run out thin at the corners
    draw(H(np.r_[upper + thin * (1, -3), (lower + thin * (1, 4.5))[::-1]]), lip)
    if o > .04:
        draw(H(np.r_[upper + (0, 1), lower[::-1]]), (84, 24, 36))
        h = lower[:, 1:] - upper[:, 1:]
        teeth = upper + (0, 1) + np.c_[np.zeros(21), np.minimum(h[:, 0] * (.34 + .5 * hiss), 11)]
        draw(H(np.r_[upper + (0, 1), teeth[::-1]]), (252, 248, 240))
        if o > .3: draw(H(np.r_[lower - np.c_[np.zeros(21), np.minimum(h[:, 0] * .32, 12)], lower[::-1]]), (214, 98, 98))


def demo(out):
    os.makedirs(out, exist_ok=True)
    looks = [LOOK, dict(skin="8d5a3c", hair="1d1a22", top="3f7f86", wall="d9a066"), dict(skin="f0c4a2", hair="b5562e", top="4d5fa0", wall="7a8f6a")]
    acts = [("rest", 0, .9, 0, 1, 0, 0), ("m, b, p", .02, .7, 0, 1, .3, 0), ("ah", 1, .95, 0, 1, .8, 1), ("ee", .45, 1.15, .4, 1, .3, 0),
            ("oh", .75, .55, 0, 1, .6, 0), ("s, f", .3, 1, 1, 1, 0, 0), ("blink", .3, .9, 0, 0, 0, 0), ("thinks", 0, .7, 0, 1, .9, 1)]
    page = Image.new("RGB", (8 * 270, 3 * 330)); mouths = []
    for r, look in enumerate(looks):
        c = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in look.items()}
        for k, (name, o, wd, hiss, eye, brow, hand) in enumerate(acts):
            im = room(1080, 1920, c["wall"])
            person(ImageDraw.Draw(im), 2, c, 0, o, wd, hiss, eye, brow, 0, hand, 1 if name == "thinks" else 0, r == 1)
            im = im.reduce(2).crop((20, 150, 520, 761)); mouths.append(np.asarray(im.crop((200, 215, 300, 300)), float))
            page.paste(im.resize((270, 330)), (k * 270, r * 330)); ImageDraw.Draw(page).text((k * 270 + 10, r * 330 + 8), name, fill="white")
    page.save(os.path.join(out, "faces.png"))
    return np.abs(mouths[0] - mouths[2]).mean() > 8                 # an open mouth must look other than a shut one


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    sys.exit(0 if demo(sys.argv[2]) else 1)
