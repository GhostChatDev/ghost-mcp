#!/usr/bin/env python3
"""The proof for sprite_check.py: draws a small shore bird (10 frames), which must pass; then puts in one fault after the other. Each must
be found in its frame, nothing else may be found, and after mending the picture must be like the good one again.

  python3 scripts/plant_faults.py demo OUT_FOLDER          the same as: python3 scripts/sprite_check.py demo OUT_FOLDER
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import sprite_check as sc  # noqa: E402

W, H, GROUND = 44, 46, 42                     # to draw on; then 3 px of air at the sides and 4 above
FLOOR = GROUND + 5                            # the first row under the outline of the feet, in the finished picture
INK = (34, 28, 56)
BACK = [(52, 60, 104), (74, 98, 150), (112, 146, 188), (160, 194, 214)]
BELLY = [(150, 128, 150), (206, 188, 180), (240, 228, 204), (255, 250, 232)]
BEAK = [(156, 62, 48), (224, 116, 52), (250, 178, 84)]


def bird(step=None, sunk=0):
    """step: place in the walk 0..1, or None when it stands. sunk: px the body is lower (it breathes)."""
    a = np.zeros((H, W, 4), np.uint8)
    x, y = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)

    def ball(cx, cy, rx, ry, colours, only=None):
        nx, ny = (x - cx) / rx, (y - cy) / ry
        m = nx * nx + ny * ny <= 1
        m = m if only is None else m & only
        light = -0.5 * nx - 0.62 * ny + 0.45 * np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        tone = (light > -0.2).astype(int) + (light > 0.3) + (light > 0.8)
        a[m, :3], a[m, 3] = np.array(colours)[np.minimum(tone, len(colours) - 1)][m], 255
        return m
    walk = step is not None
    body = sunk if not walk else round(0.5 - 0.6 * math.cos(4 * math.pi * step + 0.6))
    for off, tone in ((0.5, 0), (0.0, 1)):                                   # the far leg first, darker
        p = ((step or 0) + off) % 1
        fx, up = (7 * (1 - 4 * p), 0) if p < 0.5 else (-7 * math.cos(math.pi * (2 * p - 1)), 4 * math.sin(math.pi * (2 * p - 1)))
        if not walk:
            fx, up = (3.5 if off else -2.5), 0
        fx, up = round(fx * 0.8), round(up)
        for i in range(30, GROUND - up):                                     # a thin leg, then three toes
            k = (i - 30) / (GROUND - 1 - up - 30)
            a[i, 20 + round(fx * k):22 + round(fx * k)] = (*BEAK[tone], 255)
        a[GROUND - 2 - up:GROUND - up, 19 + fx:25 + fx] = (*BEAK[tone + (1 if tone else 0)], 255)
    ball(12, 26 + body, 8, 3.4, BACK)                                        # tail
    m = ball(20, 24 + body, 11.5, 9.5, BACK)
    ball(24, 28 + body, 11, 7.5, BELLY, only=m)
    ball(16.5, 24 + body + (math.sin(2 * math.pi * step) if walk else 0), 7.5, 5, BACK[:3], only=m)
    ball(34.5, 14 + body, 6.5, 2.4, BEAK)
    ball(26.5, 13 + body, 7.5, 7, BELLY)
    cap = ball(26.5, 13 + body, 7.5, 7, BACK, only=y < 11 + body)
    a[12 + body:15 + body, 28:30] = (*INK, 255)
    s = a[..., 3] > 0
    a[~s & np.any([sc.moved(s, *d, False) for d in sc.CROSS], 0)] = (*INK, 255)
    return np.pad(a, ((4, 0), (3, 3), (0, 0)))


def good_frames():
    return {**{f"idle_{i:02d}": bird(None, k) for i, k in enumerate((0, 0, 1, 1))} | {"idle_01": blink(bird(None, 0))} | {"idle_03": blink(bird(None, 1), 1)},
            **{f"walk_{i:02d}": bird(i / 6) for i in range(6)}}


def blink(a, low=0):
    a = a.copy()
    a[16 + low:18 + low, 31:33, :3] = BELLY[2]
    return a


def mixed(a, colour, share):
    """What is left when a picture on a coloured ground was cut out carelessly."""
    a, r = a.copy(), sc.rim(a[..., 3] > 0)
    a[r, :3] = np.round(a[r, :3] * (1 - share) + np.array(colour) * share)
    return a


def plant(frames):
    """-> [(fault, frame, all frames with this one fault, how many pixels may differ after mending)]"""
    def one(name, a):
        return {**{n: f.copy() for n, f in frames.items()}, name: a}
    rnd = np.random.default_rng(5)
    a = frames["walk_01"].copy()
    r = sc.rim(a[..., 3] > 0)
    a[r, 3] = rnd.integers(140, 230, r.sum())
    yield "soft edge", "walk_01", one("walk_01", a), 0
    yield "halo", "idle_01", one("idle_01", mixed(frames["idle_01"], (255, 0, 255), 0.45)), 0
    yield "halo", "walk_05", one("walk_05", mixed(frames["walk_05"], (255, 255, 255), 0.5)), 0
    a = frames["walk_00"].copy()
    for y, x in ((8, 8), (8, 9), (13, 46), (20, 5)):
        a[y, x] = (*BACK[2], 255)
    yield "stray", "walk_00", one("walk_00", a), 0
    a = frames["idle_00"].copy()
    a[28, 23] = a[32, 28] = 0
    yield "hole", "idle_00", one("idle_00", a), 2
    a = frames["walk_03"].copy()
    for i, (y, x) in enumerate(((26, 19), (30, 23), (33, 27), (16, 27), (17, 29))):
        a[y, x, :3] = np.clip(a[y, x, :3].astype(int) + (9, -7, 6 + i), 0, 255)
    yield "colour", "walk_03", one("walk_03", a), 0
    yield "empty", "walk_06", one("walk_06", np.zeros_like(a)), 0
    yield "double", "walk_06", one("walk_06", frames["walk_05"].copy()), 0
    yield "size", "walk_04", one("walk_04", sc.resized(frames["walk_04"], 1.12, (25, FLOOR))), 260
    yield "size", "idle_02", one("idle_02", sc.resized(frames["idle_02"], 0.88, (25, FLOOR))), 260
    yield "feet", "walk_02", one("walk_02", sc.shift(frames["walk_02"], 0, -1)), 0
    yield "side", "idle_02", one("idle_02", sc.shift(frames["idle_02"], -3, 0)), 0


def differ(a, b):
    return sum(int((a[n] != b[n]).any(-1).sum()) if n in a else b[n].size for n in b)


def prove(out):
    os.makedirs(os.path.join(out, "good"), exist_ok=True)
    os.makedirs(os.path.join(out, "bad"), exist_ok=True)
    good, bad = good_frames(), []
    for n, a in good.items():
        Image.fromarray(a).save(os.path.join(out, "good", n + ".png"))
    found, same = sc.look(good)
    if found or differ(same, good):
        bad.append(f"the good sheet is not left alone: {[(f['frame'], f['say']) for f in found]}")
    print(f"good sheet: {len(good)} frames, {len(found)} findings, {differ(same, good)} pixels changed")
    everything = {n: a.copy() for n, a in good.items()}
    for fault, frame, frames, may in plant(good):
        found, mended = sc.look(frames)
        kinds = {(f["frame"], f["fault"]) for f in found}
        left, rest = sc.look(mended)[0], differ(mended, good)
        ok = kinds == {(frame, fault)} and not left and rest <= may
        print(f"{'ok ' if ok else 'BAD'} {fault:10} in {frame}: found {sorted(kinds)}, after mending {len(left)} faults, {rest} pixels unlike the good one")
        if not ok:
            bad.append(f"{fault} in {frame}")
        if fault not in ("double",):
            everything[frame] = frames[frame]
    for n, a in everything.items():
        Image.fromarray(a).save(os.path.join(out, "bad", n + ".png"))
    print("\nall at once:")
    if sc.run("mend", os.path.join(out, "bad"), out):
        bad.append("all at once: something is left")
    for name, frames in (("before", everything), ("after", sc.read(os.path.join(out, "mended")))):
        big = []
        for n in frames:
            if n.startswith("walk"):
                im = Image.new("RGBA", (W + 6, H + 4), (92, 98, 116, 255))
                im.paste((60, 64, 80, 255), (0, FLOOR, W + 6, H + 4))
                im.alpha_composite(Image.fromarray(frames[n]))
                big.append(im.resize((im.width * 6, im.height * 6), Image.NEAREST).convert("RGB"))
        big[0].save(os.path.join(out, f"walk_{name}.gif"), save_all=True, append_images=big[1:], duration=100, loop=0)
    print("\n".join("NOT PROVEN: " + b for b in bad) or f"OK: every planted fault was found and mended; look at marked.png and mended.png in {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(prove(sys.argv[2]) if sys.argv[1:2] == ["demo"] and len(sys.argv) == 3 else __doc__)
