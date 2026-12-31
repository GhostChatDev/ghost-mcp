#!/usr/bin/env python3
"""A made-up kitchen table with four people-like figures, a grey card and a bright window, to try looks on.

  python3 test_scene.py demo OUT     writes scene.png and checks it

Nobody real is shown. Light is counted in real amounts, so the window can really burn out.
Needs Python 3.10, numpy, Pillow.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

W, H = 960, 540                                              # drawn at this size, handed over at half for smooth edges
CARD = (214, 201, 30, 20)                                     # x, y, width, height of the grey card's middle
FACES = [(-2.5, (.74, .45, .31)), (-.85, (.50, .27, .155)), (.85, (.26, .13, .075)), (2.5, (.84, .58, .45))]
SKIN = [(126, 102, 12, 9), (207, 102, 12, 9), (262, 102, 12, 9), (345, 102, 12, 9)]  # cheeks
SUN = np.array([-.62, .52, -.62]) / np.linalg.norm([-.62, .52, -.62])

def things():
    """Ellipsoids: middle, half sizes, colour (light it gives back), gloss."""
    s = []
    hair = [(.10, .055, .03), (.02, .016, .014), (.012, .011, .012), (.42, .25, .10)]
    shirt = [(.10, .22, .42), (.72, .68, .60), (.62, .16, .10), (.14, .30, .20)]
    for (x, skin), hr, sh in zip(FACES, hair, shirt):
        s += [((x, 1.05, 3), (.50, .64, .52), skin, .10), ((x, 1.32, 3.16), (.56, .56, .54), hr, .12),
              ((x, .35, 3.05), (.20, .40, .2), skin, .05), ((x, -.62, 3.15), (.80, .86, .5), sh, .02),
              ((x, .98, 2.47), (.075, .13, .10), skin, .14)]
        s += [((x + d, 1.13, 2.545), (.062, .035, .03), (.03, .022, .02), .5) for d in (-.19, .19)]
        s += [((x, .70, 2.60), (.15, .032, .05), (skin[0] * .8, skin[1] * .52, skin[2] * .52), .15)]
    s += [((-1.75, -1.02, 1.5), (.24, .24, .24), (.80, .27, .02), .15), ((-1.35, -1.04, 1.2), (.22, .22, .22), (.82, .30, .02), .15),
          ((1.75, -1.0, 1.4), (.42, .26, .42), (.03, .09, .30), .5), ((1.18, -1.09, 1.0), (.17, .17, .17), (.50, .02, .015), .4)]
    return s

def hit(o, d, c, r):
    o2, d2 = (o - c) / r, d / r
    a, b, k = (d2 * d2).sum(-1), (o2 * d2).sum(-1), (o2 * o2).sum(-1) - 1
    q = b * b - a * k
    t = (-b - np.sqrt(np.maximum(q, 0))) / a
    return np.where((q > 0) & (t > 1e-3), t, np.inf)

def scene():
    """Light that reaches the camera, not yet a picture. 1.0 = white paper in the window's light."""
    x, y = np.meshgrid((np.arange(W) + .5 - W / 2) / H, (H / 2 - np.arange(H) - .5) / H)
    d = np.stack([x, y - .035, np.full_like(x, .92)], -1).astype(np.float32); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    o = np.array([0, .55, -2.2], np.float32); obj = things()
    best = np.full((H, W), np.inf); who = np.full((H, W), -1)
    for i, (c, r, _, _) in enumerate(obj):
        t = hit(o, d, np.array(c), np.array(r)); m = t < best; best[m], who[m] = t[m], i
    with np.errstate(divide="ignore"):
        table = np.where(d[..., 1] < -1e-4, (-1.26 - o[1]) / d[..., 1], np.inf); wall = (4.6 - o[2]) / d[..., 2]
    table = np.where(o[2] + table * d[..., 2] < 3.0, table, np.inf)
    who[table < best] = -2; best = np.minimum(best, table); who[wall < best] = -3; best = np.minimum(best, wall)
    p = o + best[..., None] * d; n = np.zeros_like(p); col = np.zeros_like(p); gloss = np.zeros((H, W))
    for i, (c, r, k, g) in enumerate(obj):
        m = who == i; v = (p[m] - c) / np.array(r) ** 2; n[m] = v / np.linalg.norm(v, axis=-1, keepdims=True); col[m] = k; gloss[m] = g
    m = who == -2; n[m] = (0, 1, 0); q = p[m]
    grain = .5 + .5 * np.sin(q[:, 2] * 34 + 2.2 * np.sin(q[:, 0] * 1.7) + 1.5 * np.sin(q[:, 0] * .6 + 9 * np.floor(q[:, 2] * 1.6)))
    col[m] = np.array([.30, .165, .08]) * (.72 + .4 * grain[:, None]); gloss[m] = .06
    m = who == -3; n[m] = (0, 0, -1); col[m] = (.40, .43, .38)
    shade = np.ones((H, W)); near = np.ones((H, W))
    for c, r, _, _ in obj:                                    # shadow of the window light, and dark where things touch
        c, r = np.array(c), np.array(r); shade *= np.where(np.isfinite(hit(p + n * .02, SUN, c, r * .97)), .0, 1)
        if r[0] < .5:
            far = np.linalg.norm((p + n * .02 - c) / r, axis=-1); near *= 1 - .45 * np.exp(-((far - 1).clip(0)) * 2.2) * (who == -2)
    b = shade.copy()
    for k in (1, 2, 3, 4, 6, 8): b += np.roll(shade, k, 1) + np.roll(shade, -k, 1) + np.roll(shade, k, 0) + np.roll(shade, -k, 0)
    shade = np.where(who == -2, b / 25, np.where(who == -3, b / 25, shade))
    face = (n @ SUN); wrap = np.clip((face + .18) / 1.18, 0, 1)
    light = wrap * (.12 + .88 * shade) * 1.05 + (.16 + .10 * n[..., 1] + .05 * n[..., 0]) * near
    out = col * light[..., None]
    half = SUN - d; half /= np.linalg.norm(half, axis=-1, keepdims=True)
    out += (gloss * np.clip((n * half).sum(-1), 0, 1) ** 38 * shade)[..., None] * .9
    w = who == -3; X, Y = p[..., 0], p[..., 1]                # window with a pale sky and hills, cross bars
    glass = w & (abs(X) < 1.15) & (Y > .35) & (abs(X) > .04) & (abs(Y - 1.75) > .035)
    frame = w & (abs(X) < 1.24) & (Y > .26) & ~glass
    sky = np.stack([1.0 + .25 * Y, 1.12 + .25 * Y, 1.3 + .25 * Y], -1) * .72
    hill = Y < .95 + .16 * np.sin(X * 2.4 + .8)
    sky = np.where(hill[..., None], np.array([.34, .46, .30]) * (1 + .1 * np.sin(X * 9))[..., None], sky)
    out[glass] = sky[glass]; out[frame] = (.62, .60, .56)
    x0, y0, cw, ch = (2 * v for v in CARD); out[y0 - 8:y0 + ch + 8, x0 - 10:x0 + cw + 10] = .02    # grey card standing in the window's light
    out[y0 - 5:y0 + ch + 5, x0 - 7:x0 + cw + 7] = .225
    return out.reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3))

def camera(light, gain, cast, seed=3):
    """Exposure, colour of the light, soft top end, grain, 8 bit."""
    v = light * gain * np.array(cast)
    v = np.where(v > .7, .7 + .3 * (1 - np.exp(-(v - .7) / .24)), v)
    s = np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055)
    return np.clip(np.round((s + np.random.default_rng(seed).normal(0, .004, s.shape)) * 255), 0, 255) / 255

def main(a):
    if len(a) != 2 or a[0] != "demo": print(__doc__); return 2
    out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
    v = camera(scene(), .8, (1, 1, 1)); Image.fromarray((v * 255).astype(np.uint8)).save(out / "scene.png")
    x, y, w, h = CARD; card = v[y:y + h, x:x + w].reshape(-1, 3).mean(0)
    ok = np.ptp(card) < .01 and .35 < card.mean() < .6
    print("grey card", np.round(card * 255), "ok" if ok else "WRONG"); return 0 if ok else 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
