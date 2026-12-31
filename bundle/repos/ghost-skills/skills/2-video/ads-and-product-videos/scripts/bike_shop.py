#!/usr/bin/env python3
"""Drawn pictures for the made-up shop of the demo: a repair shop for bikes, 4 Kettle Street.

  python3 bike_shop.py demo OUT      one still of each picture in each shape

Needs Python 3.10, numpy, Pillow.
"""
import sys
from math import sin, cos, pi, exp
from pathlib import Path
from PIL import Image, ImageDraw

PLAN = {"name": "bike-15", "seconds": 15, "paper": "#F8F0DE", "ink": "#182628", "shots": [
    {"seconds": 3, "job": "problem", "words": "Does your|bike scream?", "art": "scream"},
    {"seconds": 4, "job": "product", "words": "New pads|while you wait.|20 minutes.", "art": "pads", "true_because": "normal time for one pair, from the shop's own notes"},
    {"seconds": 4, "job": "proof", "words": "Wet road.|Stops at the line.", "art": "line", "true_because": "filmed in one take with a customer's bike, not sped up"},
    {"seconds": 4, "job": "now", "words": "Before 10|just walk in.|4 Kettle Street", "art": "shop"}]}
INK, CREAM, MUSTARD, TOMATO, TEAL, DEEP, GREY = (24, 38, 40), (248, 240, 222), (240, 186, 70), (212, 74, 46), (126, 180, 172), (40, 84, 88), (150, 156, 152)
Z = 2                                                                    # drawn twice as big, then made smaller for smooth edges

def ring(d, x, y, r, col, w): d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=max(1, int(w)))
def dot(d, x, y, r, col): d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def wheel(d, x, y, r, turn, rim=GREY, n=18):
    for i in range(n): a = turn + i * 2 * pi / n; b = a + (.35 if i % 2 else -.35); d.line([(x + r * .09 * cos(b), y + r * .09 * sin(b)), (x + r * .9 * cos(a), y + r * .9 * sin(a))], fill=(96, 104, 104), width=max(1, int(r * .012)))
    ring(d, x, y, r, INK, r * .085); ring(d, x, y, r * .92, rim, r * .05); dot(d, x, y, r * .1, INK); dot(d, x, y, r * .045, GREY)
    a = turn * 1.0; dot(d, x + r * .74 * cos(a), y + r * .74 * sin(a), r * .045, TOMATO)                                                # a red reflector shows that it turns

def bike(d, x, y, r, turn, rider=True, lean=0):
    """x, y: ground under the back wheel, riding to the right."""
    back, front = (x, y - r), (x + 2.75 * r, y - r); wheel(d, *back, r, turn); wheel(d, *front, r, turn)
    foot, seat, head = (x + 1.2 * r, y - .95 * r), (x + .85 * r, y - 2.35 * r), (x + 2.35 * r, y - 2.3 * r); w = int(r * .13)
    for a, b in ((back, foot), (back, seat), (foot, seat), (foot, head), (seat, head), (head, front)): d.line([a, b], fill=TOMATO, width=w); dot(d, *a, w / 2, TOMATO); dot(d, *b, w / 2, TOMATO)
    d.line([seat, (seat[0] - .08 * r, seat[1] - .28 * r)], fill=INK, width=w); d.rounded_rectangle([seat[0] - .42 * r, seat[1] - .42 * r, seat[0] + .3 * r, seat[1] - .26 * r], r * .08, fill=INK)
    grip = (head[0] + .28 * r, head[1] - .42 * r); d.line([head, (head[0] - .06 * r, head[1] - .35 * r), grip], fill=INK, width=w, joint="curve")
    if rider:
        hip = (seat[0] - .04 * r, seat[1] - .55 * r); neck = (hip[0] + (.95 + lean) * r, hip[1] - 1.35 * r); a = turn * .4
        for k in (pi, 0):
            ped = (foot[0] + .34 * r * cos(a + k), foot[1] + .34 * r * sin(a + k)); knee = ((hip[0] + ped[0]) / 2 + .55 * r, (hip[1] + ped[1]) / 2 - .18 * r)
            d.line([hip, knee, ped], fill=DEEP if k else (30, 62, 66), width=int(r * .32), joint="curve"); dot(d, *knee, r * .16, DEEP if k else (30, 62, 66)); d.rounded_rectangle([ped[0] - .15 * r, ped[1] - .1 * r, ped[0] + .32 * r, ped[1] + .1 * r], r * .08, fill=INK)
        d.line([hip, neck], fill=MUSTARD, width=int(r * .62)); dot(d, *hip, r * .31, MUSTARD); dot(d, *neck, r * .31, MUSTARD); sh = (neck[0] + .02 * r, neck[1] + .12 * r); el = ((sh[0] + grip[0]) / 2 - .1 * r, (sh[1] + grip[1]) / 2 + .26 * r)
        d.line([sh, el, grip], fill=(222, 160, 50), width=int(r * .22), joint="curve"); dot(d, *grip, r * .12, (150, 98, 70)); hd = (neck[0] + .24 * r, neck[1] - .52 * r); d.line([neck, hd], fill=(150, 98, 70), width=int(r * .22)); dot(d, *hd, r * .33, (150, 98, 70))
        d.pieslice([hd[0] - .42 * r, hd[1] - .46 * r, hd[0] + .42 * r, hd[1] + .34 * r], 178, 362, fill=CREAM)

def draw(name, W, H, box, t):
    """One picture. The words get their place from ad_check; the thing itself sits in the art box."""
    W, H = W * Z, H * Z; x0, y0, x1, y1 = [v * Z for v in box]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; s = min(x1 - x0, y1 - y0)
    back = {"scream": MUSTARD, "pads": TEAL, "line": (110, 134, 142), "shop": (232, 154, 96)}[name]; im = Image.new("RGB", (W, H), back); d = ImageDraw.Draw(im, "RGBA")
    if name == "scream":
        r = s * .52; x, y = cx, cy + s * .24; j = s * .006 * sin(t * 90); wheel(d, x, y, r, t * 5)
        for k in (-1, 1): d.polygon([(x + k * r * .06 + j, y - r * 1.24), (x + k * r * .34 + j, y - r * 1.02), (x + k * r * .30 + j, y - r * .86), (x + k * r * .10 + j, y - r * .86)], fill=INK); d.rectangle([x + k * r * .2 - r * .13 + j, y - r * 1.0, x + k * r * .2 + r * .13 + j, y - r * .87], fill=TOMATO)
        for i in range(8):                                               # the scream, jagged and out of step
            a = pi + .32 + i * (pi - .64) / 7; q = 1 + .07 * sin(t * 40 + i * 2); w = r * .09
            if abs(a - 1.5 * pi) < .28: continue
            pts = [(x + (r * (1.14 + .075 * k) * q) * cos(a) - (w if k % 2 else -w) * sin(a), y + (r * (1.14 + .075 * k) * q) * sin(a) + (w if k % 2 else -w) * cos(a)) for k in range(6)]; d.line(pts, fill=TOMATO, width=int(s * .016), joint="curve")
    elif name == "pads":
        r = s * .44; x, y = cx, cy + s * .03; near = max(0, 1 - t / 1.1) ** 2 * s * .16; hold = 1 if t < 1.1 else exp(-(t - 1.1) * 2.2); d.rectangle([x - s * .07, 0, x + s * .07, H], fill=(196, 202, 198)); d.rectangle([x - s * .07, 0, x - s * .04, H], fill=(226, 230, 226)); d.rectangle([x + s * .05, 0, x + s * .07, H], fill=(140, 148, 146))
        mark = (t * 1.6 * hold % 1) * H; d.rectangle([x - s * .03, mark, x + s * .03, mark + s * .05], fill=TOMATO)
        for k in (-1, 1):                                                # two new pads close on the rim
            e = x + k * (s * .075 + near); d.rounded_rectangle(sorted((e, e + k * s * .085)) [:1] + [y - s * .2] + sorted((e, e + k * s * .085))[1:] + [y + s * .2], s * .02, fill=INK)
            [d.line([(e + k * s * .004, y - s * .15 + i * s * .06), (e + k * s * .05, y - s * .15 + i * s * .06)], fill=(74, 90, 92), width=int(s * .012)) for i in range(6)]
            d.rectangle(sorted((e + k * s * .085, e + k * s * .17))[:1] + [y - s * .06] + sorted((e + k * s * .085, e + k * s * .17))[1:] + [y + s * .06], fill=GREY); d.polygon([(e + k * s * .17, y - s * .11), (e + k * s * 1.8, y - s * .72), (e + k * s * 1.8, y - s * .44), (e + k * s * .17, y + s * .11)], fill=DEEP); dot(d, e + k * s * .2, y, s * .045, MUSTARD)
        qx, qy, q = x + s * .32, y + s * .32, s * .135; dot(d, qx, qy, q, CREAM); ring(d, qx, qy, q, INK, s * .016); go = min(1, max(0, (t - .3) / 2.6)); go = go * go * (3 - 2 * go)
        d.pieslice([qx - q * .8, qy - q * .8, qx + q * .8, qy + q * .8], -90, -90 + 120 * go, fill=MUSTARD); a = -pi / 2 + 2 * pi / 3 * go; d.line([(qx, qy), (qx + q * .72 * cos(a), qy + q * .72 * sin(a))], fill=INK, width=int(s * .014)); [dot(d, qx + q * .86 * cos(i * pi / 6), qy + q * .86 * sin(i * pi / 6), s * .006, INK) for i in range(12)]
    elif name == "line":
        g = y0 + (y1 - y0) * .80; r = min(s * .125, (x1 - x0) * .13); stop = 1.7; u = min(t, stop) / stop; roll = 1 - (1 - u) ** 2; line = cx + 2.25 * r; x = line - 3.86 * r - (1 - roll) * W * .75
        d.rectangle([0, 0, W, g - s * .30], fill=(146, 168, 172)); [d.rectangle([i * W / 6 + 8, g - s * (.42 + .16 * ((i * 5) % 3)), (i + 1) * W / 6 - 8, g], fill=(92, 116, 124)) for i in range(-1, 7)]
        d.rectangle([0, g - s * .03, W, H], fill=(58, 72, 80)); d.rectangle([line - r * .10, g - s * .03, line + r * .16, H], fill=CREAM); [d.line([((i * 137) % W, g + s * .03 + (i * 61) % max(1, int(H - g))), ((i * 137) % W + s * .12, g + s * .03 + (i * 61) % max(1, int(H - g)))], fill=(120, 142, 150, 110), width=3) for i in range(26)]
        dip = .28 * exp(-((t - stop) / .22) ** 2); bike(d, x, g, r, -(line - x) / r * -1, True, dip)
        if t < stop: [d.line([(x - r * (1 + .5 * i), g - r * (.1 + .25 * i)), (x - r * (.6 + .3 * i), g)], fill=(200, 220, 226, 170), width=4) for i in range(1, 4)]
        for i in range(46): px, py = (i * 211 + t * 90) % W, (i * 97 + t * H * 1.5) % H; d.line([(px, py), (px - s * .012, py + s * .055)], fill=(220, 232, 236, 120), width=3)
    else:
        g = y0 + (y1 - y0) * .84; w = min(s * .80, (x1 - x0) * .86); L, R, T = cx - w / 2, cx + w / 2, g - w * .74; d.rectangle([0, g, W, H], fill=(120, 72, 54)); d.rectangle([L, T, R, g], fill=DEEP); d.rectangle([L - w * .03, T - w * .05, R + w * .03, T], fill=INK)
        d.rectangle([L + w * .06, T + w * .26, L + w * .55, g - w * .10], fill=(255, 224, 150)); wheel(d, L + w * .22, T + w * .42, w * .10, 0); wheel(d, L + w * .42, T + w * .42, w * .07, 1); d.rectangle([L + w * .06, T + w * .53, L + w * .55, T + w * .55], fill=INK); [d.line([(L + w * (.10 + .06 * i), T + w * .55), (L + w * (.10 + .06 * i), T + w * (.60 + .015 * (i % 3)))], fill=INK, width=int(w * .014)) for i in range(7)]
        go = min(1, max(0, (t - .5) / .7)); go = go * go * (3 - 2 * go); a, b = L + w * .64, L + w * .92; d.rectangle([a, T + w * .22, b, g], fill=(255, 236, 184)); e = b - (b - a) * (1 - .72 * go); d.polygon([(b, T + w * .22), (e, T + w * (.22 + .05 * go)), (e, g + w * .05 * go), (b, g)], fill=TOMATO); dot(d, e + (b - e) * .16, T + w * .5, w * .014, MUSTARD)
        d.polygon([(a, g), (b, g), (b - w * .12 * go + w * .02, g + w * .2), (a - w * .16 * go, g + w * .2)], fill=(255, 226, 150, int(110 * go)))
        for i in range(8): p, q = L + w * i / 8, L + w * (i + 1) / 8; col = CREAM if i % 2 else TOMATO; d.polygon([(p, T + w * .05), (q, T + w * .05), (q - w * .0, T + w * .18), (p, T + w * .18)], fill=col); d.pieslice([p, T + w * .14, q, T + w * .22], 0, 180, fill=col)
        bike(d, L - w * .02, g + w * .05, w * .085, .4, False)
    return im.reduce(Z)

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    o = Path(sys.argv[2]); o.mkdir(parents=True, exist_ok=True)
    for n in ("scream", "pads", "line", "shop"): draw(n, 540, 540, (0, 0, 540, 540), 2.5).save(o / f"{n}.png")
    print("Made four stills in", o); sys.exit(0 if len(list(o.glob("*.png"))) >= 4 else 1)
