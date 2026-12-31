#!/usr/bin/env python3
"""A whole small set drawn by code: a hero who stands and walks, eight things to pick up, three effects. Uses pixel_art.py beside it.

  python3 scripts/hero_icons_effects.py demo OUT_FOLDER

Writes frames (hero/walk_00.png ... every frame the same size, feet on one row), GIFs with the game's timing and enlarged boards to look at.
The hero is Wick, a lamplighter. Change POSE and the paint order below for your own figure.
"""
import json, math, os, sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel_art import Canvas, board, fewer, lonely, ramp  # noqa: E402

GROUND = 55                                   # first row under the soles; the outline of the sole lies on it
SKIN, COAT, HAT = ramp("#e0a47c"), ramp("#c98a35"), ramp("#6b4d8c")
SCARF, BOOT, HAIR = ramp("#c4483f"), ramp("#6e4436"), ramp("#7a3f2a")
IRON, GLOW, TROUSER = ramp("#6d7488"), ramp("#ffc94a", bright=0.2, dark=0.2), ramp("#6a7f96")
GREEN, GEM, GOLD, WOOD, PAPER = ramp("#5f9e4c"), ramp("#35a7a0"), ramp("#e0a92f"), ramp("#8f5f3a"), ramp("#dcc79a")
SMOKE, FIRE = ramp("#bfb09c", dark=0.16), [(94, 24, 60), (168, 38, 54), (226, 78, 42), (249, 138, 48), (255, 200, 84), (255, 244, 190)]


def bend(hip, foot, a, b, way=1):
    """Where the knee is, for a leg of two bones a and b long. way = 1: it bends to the right."""
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    d = min(max(math.hypot(dx, dy), 0.01), a + b - 0.01)
    k = math.atan2(dy, dx) - way * math.acos(min(max((a * a + d * d - b * b) / (2 * a * d), -1), 1))
    return hip[0] + a * math.cos(k), hip[1] + a * math.sin(k)


def step(p, reach=7.0, high=4.5):
    """One foot in a walk, p = 0..1 : on the ground it slides back evenly, then it swings to the front in the air."""
    if p < 0.5:
        return reach * (1 - 4 * p), 0.0
    q = (p - 0.5) * 2
    return reach * (-math.cos(math.pi * q)), high * math.sin(math.pi * q) ** 0.8


def hero(p=None, breath=0, late=0, blink=False):
    """p = place in the walk 0..1, or None when he stands. breath, late: how many pixels chest and head have sunk."""
    c = Canvas(52, 60)
    walk = p is not None
    mid = 24
    sway = math.sin(2 * math.pi * (p or 0))
    down = round(0.5 + 0.6 * math.cos(4 * math.pi * (p - 0.09))) if walk else breath
    head = down if walk else late
    feet = [step(p % 1), step((p + 0.5) % 1)] if walk else [(-3.2, 0), (3.6, 0)]
    # far arm, far leg, near leg. What is far is a little darker (lift) .
    hand = (mid + 3 + 6 * (sway if walk else 0.2), 40 + down)
    c.paint(c.limb((mid + 2, 32 + down), hand, 2.6, 2.4), COAT, lift=-0.28)
    c.paint(c.ball((hand[0] + 0.4, hand[1] + 1.4), 2.1), SKIN, lift=-0.2)
    for (fx, up), far in ((feet[1], True), (feet[0], False)):
        hip, ankle = (mid + (1.5 if far else -0.5), 42 + down), (mid + fx - 0.5, GROUND - 3.4 - up)
        knee, dark = bend(hip, ankle, 5.4, 5.4), -0.28 if far else 0
        c.paint(c.limb(hip, knee, 3, 2.7), TROUSER, lift=dark)
        c.paint(c.limb(knee, ankle, 2.6, 2.3), TROUSER, lift=dark, seam=0)
        tilt = min(up, 2.2) if walk and fx < 2 else 0                              # the toe hangs while the foot swings
        c.paint(c.poly([(ankle[0] - 2.6, GROUND - up - 4.4), (ankle[0] + 2, GROUND - up - 4.4), (ankle[0] + 5.2, GROUND - up - 2 + tilt),
                        (ankle[0] + 5.2, GROUND - up + tilt * 0.6), (ankle[0] - 2.6, GROUND - up)], 2), BOOT, lift=dark)
    # the scarf's end flies behind him and comes late
    wave = math.sin(4 * math.pi * ((p or 0) - 0.2)) if walk else 0.5 * breath
    lift = 3.0 if walk else -4.5
    c.paint(c.poly([(mid - 3, 28 + down), (mid - 11, 31 + down - lift + wave), (mid - 15, 33 + down - lift * 1.3 - wave * 1.6),
                    (mid - 14, 37 + down - lift * 1.2 - wave * 1.6), (mid - 10, 35.5 + down - lift * 0.8 + wave), (mid - 3, 33 + down)], 2), SCARF)
    hem = 2.2 * sway if walk else 0
    back = 2.5 if walk else 0
    coat = c.paint(c.poly([(mid - 4, 28 + down), (mid + 4.5, 28 + down), (mid + 6.5, 35 + down), (mid + 6.6 + hem * 0.6, 44 + down), (mid + 1, 45 + down),
                           (mid - 7.2 - back + hem * 0.6, 44.5 + down), (mid - 6.5, 35 + down)], 5), COAT)
    c.paint(c.poly([(mid - 7, 38 + down), (mid + 7, 38 + down), (mid + 7, 40 + down), (mid - 7, 40 + down)], 1), BOOT, only=coat, lift=0.1)
    c.dots([(mid + 4, 38 + down), (mid + 4, 39 + down), (mid + 3, 38 + down), (mid + 3, 39 + down)], GOLD, 5)
    # head: hair behind, face, ear, eye, cheek, hat
    y = 19 + head
    c.paint(c.ball((mid - 0.5, y), 8.4, 8), HAIR)
    c.paint(c.ball((mid + 1.8, y + 1), 7.2, 7), SKIN, lift=0.06)
    c.paint(c.poly([(mid - 7, y - 2), (mid - 2, y - 4), (mid - 2.4, y + 2), (mid - 3.4, y + 6), (mid - 7, y + 5)], 2), HAIR, seam=1)
    eyes = [(mid + 3, y + 1), (mid + 7, y + 1)]
    c.dots([(ex, ey + 1) for ex, ey in eyes] if blink else [(ex, ey + d) for ex, ey in eyes for d in (0, 1, 2)], HAIR, 0)
    c.dots([(mid, y + 4), (mid + 1, y + 4)], SCARF, 4)
    c.paint(c.limb((mid - 4, 28 + down), (mid + 5, 28 + down), 2.9, 2.7), SCARF)
    lag = head - down
    c.paint(c.poly([(mid - 7.5, y - 4), (mid - 9.5 - lag, y - 14 + lag), (mid - 1, y - 15.5 + lag), (mid + 5.5 - lag, y - 13.5 + lag), (mid + 7.2, y - 4)], 5), HAT)
    c.paint(c.limb((mid - 10.5, y - 3.6), (mid + 12, y - 3), 1.8, 1.5), HAT, lift=0.12)
    c.paint(c.limb((mid - 7, y - 6.4), (mid + 6.4, y - 6), 1.2), GEM, seam=0)
    # near arm with the lantern: it hangs from the hand and swings a little late
    grip = (mid + (10.5 - 1.5 * sway if walk else 9.5), 37 + down)
    swing = 1.6 * math.sin(2 * math.pi * ((p or 0) - 0.15)) if walk else 0
    lamp = (grip[0] + 1 + swing, grip[1] + 7.5)
    c.paint(c.limb((mid - 1, 32 + down), bend((mid - 1, 32 + down), grip, 6.5, 6.5, -1), 3.1, 2.9), COAT, lift=0.08)
    c.paint(c.limb(bend((mid - 1, 32 + down), grip, 6.5, 6.5, -1), grip, 2.9, 2.5), COAT, lift=0.08)
    c.paint(c.poly([(lamp[0] - 3.6, lamp[1] - 4), (lamp[0] - 1.5, lamp[1] - 6), (lamp[0] + 1.5, lamp[1] - 6), (lamp[0] + 3.6, lamp[1] - 4)], 1.5), IRON)
    c.paint(c.ball(lamp, 3.4, 4), GLOW, light=(0, 0.2, 1), lift=0.28, seam=0)
    c.paint(c.poly([(lamp[0] - 3.6, lamp[1] + 3), (lamp[0] + 3.6, lamp[1] + 3), (lamp[0] + 3.6, lamp[1] + 5), (lamp[0] - 3.6, lamp[1] + 5)], 1), IRON)
    c.paint(c.ball(grip, 2.4), SKIN, lift=0.05)
    return c.finish()


def icons():
    out = {}

    def new(name):
        out[name] = Canvas(26, 26)
        return out[name]
    c = new("potion")
    c.paint(c.poly([(10, 4), (16, 4), (16, 12), (10, 12)], 2), IRON, lift=0.2)
    b = c.paint(c.ball((13, 16), 7.8), IRON, lift=0.45)
    b = c.paint(c.ball((13, 16), 6.2), SCARF, only=b, seam=0)
    c.paint(c.poly([(5, 9), (21, 9), (21, 13), (5, 13)], 0.1), IRON, only=b, lift=-0.1, seam=0)
    c.paint(c.poly([(10.5, 2), (15.5, 2), (15.5, 5), (10.5, 5)], 1.5), WOOD)
    c.dots([(9, 15), (9, 16), (10, 14)], PAPER, 5)
    c = new("sword")
    c.paint(c.poly([(21, 2), (23.5, 2), (23.5, 4.5), (11, 17), (8.6, 14.6)], 1.6), IRON, lift=0.3)
    c.paint(c.limb((8, 18), (4.6, 21.4), 1.5), WOOD)
    c.paint(c.limb((6.5, 12.5), (13, 19), 1.5), GOLD)
    c.paint(c.ball((3.8, 22.2), 2), SCARF)
    c = new("key")
    c.paint(c.limb((12, 13), (22, 13), 1.6), GOLD)
    for x in (18, 21.5):
        c.paint(c.poly([(x - 1.2, 13), (x + 1.2, 13), (x + 1.2, 19), (x - 1.2, 19)], 1), GOLD)
    c.paint(c.ball((8, 13), 5.8), GOLD)
    hole = c.ball((8, 13), 2.6)[0]
    c.part[hole] = -1
    c = new("coin")
    c.paint(c.ball((14, 13.5), 9), GOLD, lift=-0.3)
    b = c.paint(c.ball((12.5, 13), 9), GOLD, light=(-0.4, -0.5, 0.75), lift=0.1)
    c.paint(c.ball((12.5, 13), 6.8), GOLD, only=b, light=(0, 0, 0), lift=-0.2)
    c.paint(c.poly([(12.5, 7.5), (16.5, 13), (12.5, 18.5), (8.5, 13)], 2.5), GOLD, only=b + 1, lift=0.2)
    c.dots([(7, 9), (6, 10), (6, 11)], PAPER, 5)
    c = new("gem")
    top, low = 8.5, 23
    for pts, k in (([(8, 3.5), (18, 3.5), (16, top), (10, top)], 5), ([(8, 3.5), (10, top), (3, top)], 4), ([(18, 3.5), (23, top), (16, top)], 3),
                   ([(3, top), (10, top), (13, low)], 3), ([(10, top), (16, top), (13, low)], 2), ([(16, top), (23, top), (13, low)], 1)):
        c.paint(c.poly(pts, 0.1), [GEM[0], GEM[k], GEM[k]], seam=0)                # facets are flat: one tone each
    c.dots([(9, 5), (10, 5), (9, 6)], PAPER, 5)
    c = new("shield")
    rim = [(3.5, 4), (13, 2), (22.5, 4), (21.5, 14), (13, 24), (4.5, 14)]
    b = c.paint(c.poly(rim, 2), GOLD)
    c.paint(c.poly([(13 + (x - 13) * 0.74, 12 + (y - 12) * 0.74) for x, y in rim], 6), HAT, only=b, lift=0.1)
    c.paint(c.poly([(11.6, 5), (14.4, 5), (14.4, 20), (11.6, 20)], 1.2), PAPER, only=b + 1)
    c.paint(c.poly([(6, 9.6), (20, 9.6), (20, 12.4), (6, 12.4)], 1.2), PAPER, only=b + 1, seam=0)
    c = new("apple")
    c.paint(c.ball((9.8, 15), 6.6, 7.6), SCARF)
    c.paint(c.ball((15.6, 15), 7, 7.8), SCARF, seam=0)
    c.paint(c.limb((12.8, 9), (14, 4), 1, 0.9), WOOD)
    c.paint(c.poly([(14.5, 6), (18, 2.5), (22, 3.5), (20, 7)], 2), GREEN)
    c.dots([(8, 11), (7, 12), (7, 13)], PAPER, 5)
    c = new("scroll")
    c.paint(c.poly([(6, 5), (20, 5), (20, 21), (6, 21)], 4), PAPER, dither=0.06)
    for y in (9, 12, 15):
        c.dots([(x, y) for x in range(9, 17 if y < 15 else 14)], WOOD, 2)
    for y in (4.5, 21.5):
        c.paint(c.limb((4.5, y), (21.5, y), 2), PAPER)
        for x in (3.8, 22.2):
            c.paint(c.ball((x, y), 1.9, 2.3), SCARF)
    return {n: c.finish() for n, c in out.items()}


def spark(i):
    """A hit: biggest in its first picture, then only thin rays that fly out."""
    c, m = Canvas(40, 40), 20
    long, thick, hole = [(17, 4.4, 0), (18, 3.0, 6), (18.5, 1.6, 11), (18.5, 0.8, 15.5)][i]
    for colours, less in ((FIRE[:4], 0), (FIRE, 1.5)):                             # orange star first, a smaller hot one on it
        for k in range(8):
            a, far = math.radians(k * 45 + 12), long * (1.0 if k % 2 == 0 else 0.66) - less * 2
            if far > hole + 1 and thick - less > 0.4:
                ends = [(m + d * math.cos(a), m + d * math.sin(a)) for d in (hole + less, far)]
                c.paint(c.limb(*ends, max(thick - less, 0.75), 0.75), colours, light=(0, 0, 0), lift=0.6 if i == 0 else 0.45, seam=0)
        if i < 2:
            c.paint(c.ball((m, m), 7.5 - 3.6 * i - less), colours, light=(0, 0, 0), lift=0.6, seam=0)
    return c.finish(None)


def dust(i, n=6):
    """A puff at the feet: balls that roll away from the heel, rise a little, and shrink to nothing instead of getting see-through."""
    c, t = Canvas(40, 24), i / (n - 1)
    for k, (way, size, high) in enumerate(((-1, 5, 0.3), (0.9, 4.4, 0.2), (-0.45, 5.6, 0.75), (0.4, 5.2, 0.6))):
        go = 1 - (1 - t) ** 2
        r = size * (0.62 + 0.5 * math.sin(math.pi * min(t * 1.5 + 0.12, 1))) * (1 - t ** 3 * 0.55)
        if r > 1.2:
            c.paint(c.ball((20 + way * (4 + 11 * go), 22 - r * 0.8 - high * 9 * go), r, r * 0.86), SMOKE, lift=0.12, seam=0)
    return c.finish(None)


def flame(i, n=6):
    """A loop: what leaves the picture at the end comes in again at the start, so nothing jumps."""
    c, h = Canvas(26, 34), 30.0
    x, y = c.x, c.y
    up = np.clip((h - y) / 26, 0, 1)
    bend_x = 13 + 2.4 * up * np.sin(2 * math.pi * (i / n + 0) - up * 5) + 1.1 * up * np.sin(4 * math.pi * i / n - up * 9)
    wide = 8.4 * np.clip(1 - up, 0, 1) ** 0.75 * (0.55 + 0.75 * np.sqrt(np.clip(up * 3, 0, 1))) * (1 - 0.35 * up)
    heat = 1 - np.abs(x - bend_x) / np.maximum(wide, 0.1)
    body = (heat > 0) & (y < h) & (up < 0.95)
    c.paint((body, 0 * x, 0 * x, np.clip(heat, 0, 1)), FIRE, light=(0, 0, 1.35), lift=0.12 - 0.5 * up, seam=0)
    return c.finish(None)


def gif(frames, ticks, path, scale=6, back=(58, 62, 78)):
    big = [board([f], 1, scale, back, 0).convert("RGB") for f in frames]
    big[0].save(path, save_all=True, append_images=big[1:], duration=[round(t * 1000 / 60 / 10) * 10 for t in ticks], loop=0)


def demo(out):
    idle = [hero(None, b, l, k) for b, l, k in ((0, 0, False), (1, 0, False), (1, 1, False), (0, 1, False))]
    walk = [hero(i / 8) for i in range(8)]
    small = fewer(idle + walk, 32, SKIN)                                                  # one palette of 32 for the whole hero
    idle, walk = small[:4], small[4:]
    things, fx = icons(), {"spark": [spark(i) for i in range(4)], "dust": [dust(i) for i in range(6)], "flame": [flame(i) for i in range(6)]}
    times = {"idle": [22, 10, 22, 10], "walk": [6] * 8, "spark": [2, 3, 3, 4], "dust": [3, 4, 4, 5, 5, 6], "flame": [5] * 6}
    for folder, clips in {"hero": {"idle": idle, "walk": walk}, **{n: {n: f} for n, f in fx.items()}}.items():
        os.makedirs(os.path.join(out, folder), exist_ok=True)                             # one folder for each picture size, ready for the packer
        for name, frames in clips.items():
            gif(frames, times[name], os.path.join(out, name + ".gif"))
            for i, f in enumerate(frames):
                f.save(os.path.join(out, folder, f"{name}_{i:02d}.png"))
        with open(os.path.join(out, folder, "clips.json"), "w") as f:
            json.dump({"clips": {n: {"ticks": times[n], "loop": n not in ("spark", "dust")} for n in clips}}, f, indent=1)
    for name, f in things.items():
        f.save(os.path.join(out, f"icon_{name}.png"))
    board(idle + walk, 4, 5).save(os.path.join(out, "hero.png"))
    board(list(things.values()), 4, 8).save(os.path.join(out, "icons.png"))
    board(fx["spark"] + fx["dust"] + fx["flame"], 6, 5).save(os.path.join(out, "effects.png"))
    faults = []
    for name, frames in (("idle", idle), ("walk", walk)):
        soles = {int(np.nonzero(np.asarray(f)[..., 3].any(1))[0][-1]) for f in frames}
        if len(soles) != 1:
            faults.append(f"{name}: the soles stand on different rows {sorted(soles)}")
    for name, f in {**{f"idle {i}": f for i, f in enumerate(idle)}, **{f"walk {i}": f for i, f in enumerate(walk)}, **things}.items():
        a = np.asarray(f)
        colours = len({tuple(v) for v in a[a[..., 3] > 0]})
        if set(np.unique(a[..., 3])) - {0, 255}:
            faults.append(f"{name}: half see-through pixels")
        if a[0, :, 3].any() or a[-1, :, 3].any() or a[:, 0, 3].any() or a[:, -1, 3].any():
            faults.append(f"{name}: drawn over the edge of its picture")
        print(f"{name:7} {f.width}x{f.height}  {colours:2} colours  {lonely(f)} lonely pixels")
    print("\n".join(faults) or f"OK: look at hero.png, walk.gif, icons.png, effects.png in {out}")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(demo(sys.argv[2]) if sys.argv[1:2] == ["demo"] and len(sys.argv) == 3 else __doc__)
