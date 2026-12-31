#!/usr/bin/env python3
"""Bakes a figure that Python code paints into sprite frames. One camera, one scale, one canvas for all moves.

  python3 scripts/bake.py OUT [--figure keeper.py] [--height 170] [--only idle,walk]
  OUT/frames/<clip>_NN.png + clips.json   for sprite-sheet-packer and check_bake.py
  OUT/sheet_check.png                     one row per clip, on grey, with the foot line: LOOK at it

A figure is a .py file with: CLIPS, start(), step(state, pose, move), paint(canvas, pose, state) -> {name: point}.
CLIPS[name] = {"frames": [pose dicts of numbers], "ticks": [60 = 1 s], "loop": bool, "from": clip it follows,
  "travel": forward per tick in figure heights, "planted": per frame the feet on the ground, "hit": frames, "air": bool}
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paint import Canvas  # noqa: E402

K = 3                       # painted this many times larger, made smaller once
ROOM = (4.2, 2.7)           # the big render picture in figure heights: room for any pose
UNDER = 0.55                # how much of it lies under the foot point
PREROLL, WARM = 40, 2       # ticks held before a clip; whole rounds of a loop before recording


def mix(a, b, k):
    return {n: a[n] + (b[n] - a[n]) * k for n in b}


def shrink(img, foot, k=K):
    """Premultiplied float picture -> straight RGBA bytes k times smaller, and the foot in it. Averaging premultiplied
    colour and dividing afterwards is what keeps the edge clean."""
    h, w = img.shape[:2]
    small = img.reshape(h // k, k, w // k, k, 4).mean((1, 3))
    a = small[..., 3]
    a = np.where(a < 6 / 255, 0, a)
    col = np.where(a[..., None] > 0, small[..., :3] / np.maximum(a, 1e-6)[..., None], 0)
    out = np.dstack([np.clip(col, 0, 1), a])
    return (out * 255 + 0.5).astype(np.uint8), (foot[0] // k, foot[1] // k)


def bleed(a, rounds=3):
    """Copies the neighbouring colour into empty pixels: engines that filter straight alpha then find no black there."""
    col, got = a[..., :3].astype(float), a[..., 3] > 0
    for _ in range(rounds):
        total, n = np.zeros_like(col), np.zeros(got.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g = np.roll(got, (dy, dx), (0, 1))
            total += np.roll(col, (dy, dx), (0, 1)) * g[..., None]
            n += g
        new = ~got & (n > 0)
        col[new] = total[new] / n[new][:, None]
        got = got | new
    out = a.copy()
    out[..., :3] = (col + 0.5).astype(np.uint8)
    return out


def render(fig, name, height):
    """All frames of one clip -> [(rgba, foot, points)], simulating every tick."""
    clips = fig.CLIPS
    clip = clips[name]
    unit = height * K
    W, H = int(ROOM[0] * height) * K, int(ROOM[1] * height) * K
    foot = (W // 2, int((ROOM[1] - UNDER) * height) * K)
    state = fig.start()
    frames, ticks = clip["frames"], clip["ticks"]
    if len(frames) != len(ticks):
        raise SystemExit(f"{name}: {len(frames)} poses but {len(ticks)} tick numbers")
    move = (clip.get("travel", 0.0), 0.0)
    before = clips[clip["from"]] if clip.get("from") else clip
    prev = before["frames"][-1]
    for _ in range(PREROLL):
        fig.step(state, prev, (before.get("travel", 0.0), 0.0))
    out = []
    rounds = WARM + 1 if clip["loop"] else 1
    if clip["loop"]:
        prev = frames[-1]
    for r in range(rounds):
        for goal, n in zip(frames, ticks):
            for s in range(1, n + 1):
                p = mix(prev, goal, s / n)
                fig.step(state, p, move)
            prev = goal
            if r < rounds - 1:
                continue
            cv = Canvas(W, H, foot, unit)
            points = fig.paint(cv, goal, state)
            rgba, small_foot = shrink(cv.img, foot)
            edge = rgba[..., 3]
            if edge[0].any() or edge[-1].any() or edge[:, 0].any() or edge[:, -1].any():
                raise SystemExit(f"{name} frame {len(out)}: the figure leaves the render picture; make ROOM larger")
            out.append((rgba, small_foot, {k: [round(float(v[0]) * height, 2), round(float(v[1]) * height, 2)]
                                           for k, v in points.items()}))
    return out


def common_canvas(baked, pad=2):
    """One size for every frame of every clip, mirrorable round the foot -> (width, height, foot)."""
    left = right = up = down = 0
    for frames in baked.values():
        for rgba, (fx, fy), _ in frames:
            ys, xs = np.nonzero(rgba[..., 3])
            left, right = max(left, fx - xs.min()), max(right, xs.max() + 1 - fx)
            up, down = max(up, fy - ys.min()), max(down, ys.max() + 1 - fy)
    half = int(max(left, right)) + pad
    return 2 * half, int(up + down) + 2 * pad, (half, int(up) + pad)


def place(rgba, foot, size, at):
    """Puts the frame on the common canvas, foot on foot. Only transparent pixels are cut away."""
    out = np.zeros((size[1], size[0], 4), np.uint8)
    dx, dy = at[0] - foot[0], at[1] - foot[1]
    ys, xs = np.nonzero(rgba[..., 3])
    out[ys + dy, xs + dx] = rgba[ys, xs]
    return out


def check_sheet(path, placed, foot, size, points):
    w, h = size
    cols = max(len(f) for f in placed.values())
    sheet = Image.new("RGB", (70 + cols * w, len(placed) * h), (128, 128, 128))
    d = ImageDraw.Draw(sheet)
    for row, (name, frames) in enumerate(placed.items()):
        d.line([(0, row * h + foot[1]), (sheet.width, row * h + foot[1])], fill=(70, 70, 70))
        d.text((4, row * h + 4), name, fill=(0, 0, 0))
        for i, f in enumerate(frames):
            im = Image.fromarray(f)
            sheet.paste(im, (70 + i * w, row * h), im)
            for p in points[name][i].values():
                x, y = 70 + i * w + foot[0] + p[0], row * h + foot[1] + p[1]
                d.line([(x - 3, y), (x + 3, y)], fill=(0, 255, 255))
                d.line([(x, y - 3), (x, y + 3)], fill=(0, 255, 255))
    sheet.save(path)


def bake(fig, out, height=170, only=None):
    names = only or list(fig.CLIPS)
    baked = {n: render(fig, n, height) for n in names}
    w, h, foot = common_canvas(baked)
    folder = os.path.join(out, "frames")
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".png"):
            os.remove(os.path.join(folder, f))
    data = {"feet": list(foot), "height": height, "clips": {}}
    placed, points = {}, {}
    for n in names:
        c = fig.CLIPS[n]
        placed[n] = [place(rgba, ft, (w, h), foot) for rgba, ft, _ in baked[n]]
        points[n] = [p for _, _, p in baked[n]]
        for i, f in enumerate(placed[n]):
            Image.fromarray(bleed(f)).save(os.path.join(folder, f"{n}_{i:02d}.png"))
        rec = {"ticks": c["ticks"], "loop": c["loop"], "points": points[n]}
        for k in ("hit", "planted", "air"):
            if k in c:
                rec[k] = c[k]
        if c.get("travel"):
            rec["travel"] = round(c["travel"] * height, 4)                    # pixels per tick
            rec["cycle"] = round(c["travel"] * sum(c["ticks"]) * height, 3)   # pixels one round covers
        data["clips"][n] = rec
    with open(os.path.join(folder, "clips.json"), "w") as f:
        json.dump(data, f)
    check_sheet(os.path.join(out, "sheet_check.png"), placed, foot, (w, h), points)
    print(f"{folder}: {sum(map(len, placed.values()))} frames of {w} x {h}, feet at {foot}, clips {', '.join(names)}")
    return data


def load_figure(path):
    if not os.path.exists(path):
        path = os.path.join(HERE, path)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location("figure", path)
    fig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fig)
    return fig


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--figure", default="keeper.py")
    a.add_argument("--height", type=int, default=170, help="the figure's height on screen, px")
    a.add_argument("--only")
    o = a.parse_args()
    bake(load_figure(o.figure), o.out, o.height, o.only.split(",") if o.only else None)
