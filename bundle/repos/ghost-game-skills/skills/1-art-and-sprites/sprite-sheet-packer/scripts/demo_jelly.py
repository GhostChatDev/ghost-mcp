#!/usr/bin/env python3
"""The example for sheet.py: draws a little jelly with a leaf (16 frames), packs it, cuts it apart, makes the GIFs and compares.

  python3 scripts/demo_jelly.py demo OUT_FOLDER            the same as: python3 scripts/sheet.py demo OUT_FOLDER
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import sheet  # noqa: E402

W, H, GROUND, MID = 72, 56, 50, 30
JELLY = [(24, 26, 62), (38, 62, 112), (44, 106, 142), (70, 158, 160), (138, 208, 176), (222, 244, 204)]
LEAF = [(22, 52, 50), (36, 98, 62), (92, 158, 70), (170, 206, 96)]
MOUTH = [(70, 22, 52), (190, 70, 80), (240, 130, 104)]


def put(a, mask, colours, tone):
    a[mask, :3], a[mask, 3] = np.array(colours)[np.clip(tone, 0, len(colours) - 1)][mask], 255


def jelly(up=0.0, tall=1.0, lean=0.0, open_=0.0, look=0, seed=None):
    """up: px above the ground. tall: 1 = at rest, 0.75 = squashed (and so much wider). seed: (x, y, size) of what it spits."""
    a = np.zeros((H, W, 4), np.uint8)
    x, y = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    ry, rx = 13.0 * tall, 13.0 / math.sqrt(tall)
    base = GROUND - 1 - up
    v = (base - y) / (2 * ry)                                              # 0 at the ground .. 1 at the top
    nx = (x - MID - lean * v * 10) / rx / (1 - 0.28 * np.clip(v, 0, 1))
    ny = (y - (base - ry * 0.92)) / ry
    round_ = np.abs(nx) ** 2.3 + np.abs(ny) ** 2.3
    body = (round_ <= 1) & (y < base)
    light = -0.5 * nx - 0.65 * ny + 0.5 * np.sqrt(np.clip(1 - round_, 0, 1))
    top = (MID + lean * 10, base - 2 * ry + 1)
    for side, long in ((1, 9), (-1, 6)):                                   # two leaves
        t = np.clip(((x - top[0]) * side * 0.86 - (y - top[1]) * 0.5) / long, 0, 1)
        away = np.hypot(x - top[0] - side * t * long * 0.86, y - top[1] + t * long * 0.5 - math.sin(up) * t)
        put(a, away < 0.6 + 2.6 * np.sin(math.pi * np.clip(t * 0.9 + 0.08, 0, 1)), LEAF, 1 + ((y - top[1] + t * long * 0.5) < 0.3) + (away < 0.7))
    put(a, body, JELLY, 1 + (light > -0.28) + (light > 0.12) + (light > 0.62) + (light > 0.97))
    ex, ey = round(MID + lean * 6 + 2 + look), round(base - ry * 1.05)
    for dx in (-5, 4):
        a[ey - 2:ey + 2, ex + dx:ex + dx + 2] = (*JELLY[0], 255)
        a[ey - 2, ex + dx] = (*JELLY[5], 255)
    m = ((x - ex) / (2 + 2 * open_)) ** 2 + ((y - ey - 3.6 - open_) / (0.8 + 3.2 * open_)) ** 2 < 1
    put(a, m & body, MOUTH, np.where(y > ey + 4 + 2 * open_, 1, 0))
    if seed:
        far = np.hypot(x - seed[0], y - seed[1]) / seed[2]
        put(a, far < 1, LEAF, 1 + (x - seed[0] + y - seed[1] < 1.2) + (x - seed[0] + y - seed[1] < -1.6))
    solid = a[..., 3] > 0
    p = np.pad(solid, 1)
    line = ~solid & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    a[line] = (*JELLY[0], 255)
    return Image.fromarray(a)


FRAMES = {
    "idle": [dict(tall=k) for k in (1.0, 0.96, 0.92, 0.96)],
    "hop": [dict(tall=0.86), dict(tall=0.72), dict(up=4, tall=1.22, lean=0.25), dict(up=13, tall=1.1, lean=0.15), dict(up=15, tall=0.98),
            dict(up=9, tall=1.08, lean=-0.15), dict(tall=0.7), dict(tall=1.04)],
    "spit": [dict(tall=1.12, lean=-0.35, look=-1), dict(tall=0.8, lean=0.5, open_=1.0, look=2, seed=(50, 36, 3.5)),
             dict(tall=0.88, lean=0.35, open_=0.6, look=1, seed=(65, 35, 3.5)), dict(tall=1.03)]}
CLIPS = {"feet": [MID, GROUND], "clips": {"idle": {"ticks": [18, 10, 18, 10]}, "hop": {"ticks": [5, 7, 3, 5, 7, 5, 4, 6]},
                                          "spit": {"ticks": [14, 3, 6, 10], "loop": False, "hit": [1]}}}


def run(out):
    src = os.path.join(out, "frames")
    os.makedirs(src, exist_ok=True)
    for clip, poses in FRAMES.items():
        for i, pose in enumerate(poses):
            jelly(**pose).save(os.path.join(src, f"{clip}_{i:02d}.png"))
    json.dump(CLIPS, open(os.path.join(src, "clips.json"), "w"))
    made = sheet.pack(src, os.path.join(out, "jelly.png"), atlas=True)
    sheet.cut(os.path.join(out, "jelly.json"), os.path.join(out, "apart"))
    sheet.gifs(os.path.join(out, "jelly.json"), out)
    bad = []
    for f in sorted(os.listdir(src)):
        if f.endswith(".png") and sheet.load(os.path.join(src, f)).tobytes() != sheet.load(os.path.join(out, "apart", f)).tobytes():
            bad.append(f"{f}: is not the same after packing and cutting")
    again = sheet.pack(os.path.join(out, "apart"), os.path.join(out, "again", "jelly.png"))
    if again != made:
        bad.append("the cut frames do not pack to the same JSON")
    pic = np.asarray(sheet.load(os.path.join(out, "jelly.png")))[..., 3].copy()
    boxes = {(f["x"], f["y"], f["w"], f["h"]) for f in made["frames"]}
    for x, y, w, h in boxes:
        ring = np.pad(pic, 1)[y:y + h + 2, x:x + w + 2].copy()
        ring[1:-1, 1:-1] = 0
        if ring.any():
            bad.append(f"the frame at {x}, {y} touches its neighbour")
    for clip, c in made["clips"].items():
        g = Image.open(os.path.join(out, clip + ".gif"))
        shown = 0
        for i in range(g.n_frames):
            g.seek(i)
            shown += g.info["duration"]
        should = sum(made["frames"][i]["ticks"] for i in c["frames"]) * 1000 / 60 + (0 if c["loop"] else 500)
        if abs(shown - should) > 10:
            bad.append(f"{clip}.gif lasts {shown} ms, the game {should:.0f} ms")
    grid = W * H * len(made["frames"])
    print(f"sheet {pic.size} px, as a plain grid {grid} px: {100 - 100 * pic.size // grid}% less")
    big = sheet.load(os.path.join(out, "jelly.png"))
    back = Image.new("RGBA", big.size, (58, 62, 78, 255))
    for x, y, w, h in boxes:
        back.paste((78, 84, 104, 255), (x, y, x + w, y + h))               # so that you see where each frame lies
    back.alpha_composite(big)
    back.resize((big.width * 5, big.height * 5), Image.NEAREST).save(os.path.join(out, "sheet_big.png"))
    print("\n".join(bad) or f"OK: {len(made['frames'])} frames went into the sheet and came out the same; look at sheet_big.png and the GIFs in {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[2]) if sys.argv[1:2] == ["demo"] and len(sys.argv) == 3 else __doc__)
