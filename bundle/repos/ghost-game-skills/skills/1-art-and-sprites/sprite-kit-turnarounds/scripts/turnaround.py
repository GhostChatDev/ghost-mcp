#!/usr/bin/env python3
"""Beside our Ghost Budget Sprite Kit: draws four views that agree, finds ghost parts before you build, and shows a finished strip turning.

  python3 scripts/turnaround.py demo OUT_FOLDER [--kit PATH_OF_THE_KIT]     a little harbour tug: tug_views.png, with the kit also
                                                                            the strip, a GIF of a whole turn and a picture of 8 sides
  python3 scripts/turnaround.py ghosts SHEET.png --size W,L,H [--scale 8]   which parts your drawing makes that you did not draw
  python3 scripts/turnaround.py turn STRIP.json OUT_FOLDER [--scale 6]      turn.gif, sides.png and turn_00.png .. turn_07.png

The kit itself is not in here: git clone https://github.com/GhostChatDev/ghost-budget-sprite-kit . Needs numpy and Pillow.
A sheet has four boxes in one row on magenta: TOP (nose down), SIDE (nose right), FRONT, BACK; W wide, L long, H high, in cells.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

KEY, GAP, EDGE = (255, 0, 255), 4, 2                       # cells between the boxes, and round the sheet: the same as sheet_template.py of the kit
NAMES = ("top", "side", "front", "back")
W, L, H = 14, 30, 20
RED, TEAL, CREAM, DECK, WOOD = (186, 62, 54), (40, 104, 112), (236, 220, 188), (190, 140, 88), (142, 90, 56)
IRON, GLASS, BRASS, ROPE = (62, 66, 84), (122, 196, 212), (232, 180, 72), (226, 204, 150)


def tug():
    """The model as cells [z][y][x] of a part number, ground first, nose at the greatest y. Built like a cake: each floor stands on the one
    below, so no part has a wider one beside it at its own height. That is what four views can describe without a mistake."""
    z, y, x = np.mgrid[:H, :L, :W] + 0.5
    cells, colours = np.zeros((H, L, W), int), [None]

    def part(where, colour):
        colours.append(colour)
        cells[where] = len(colours) - 1

    def box(x0, x1, y0, y1, z0, z1):
        return (x >= x0) & (x < x1) & (y >= y0) & (y < y1) & (z >= z0) & (z < z1)
    half = np.where(y < 15, 7 - np.clip(4 - y, 0, 4) ** 2 * 0.16, 7 * np.sqrt(np.clip(1 - ((y - 15) / 15) ** 2, 0, 1)))
    hull = np.abs(x - 7) < half
    for z0, z1, colour, less in ((0, 3, RED, 4), (3, 5, TEAL, 1), (5, 7, CREAM, 0)):     # the bow leans out: each floor is longer than the one below
        part(hull & (z >= z0) & (z < z1) & (y < L - less) & (y >= less * 0.5) & (np.abs(x - 7) < 7 - less * 0.25), colour)
    part((np.abs(x - 7) < half - 1.2) & (z >= 6) & (z < 7) & (y > 1.2) & (y < 28), DECK)                   # the planks inside the rail
    part((np.hypot(x - 7, y - 24.5) < 2.6) & (np.hypot(x - 7, y - 24.5) > 0.9) & (z >= 6) & (z < 7), ROPE)     # flat things may lie anywhere
    part(box(3, 7, 3, 7, 7, 9), WOOD)                                              # a crate to the left, a barrel to the right
    part(((x - 9) ** 2 + (y - 5) ** 2 < 4.4) & (z >= 7) & (z < 9), BRASS)
    part(box(3, 11, 10, 20, 7, 13), CREAM)                                          # the cabin with windows on all sides
    for at in (11, 14, 17):
        part(box(3, 11, at, at + 2, 9, 12) & ~box(4, 10, 0, L, 0, H), GLASS)
    part(box(4, 10, 19, 20, 9, 12) & ~box(6.5, 7.5, 0, L, 0, H), GLASS)
    part(box(6, 8, 10, 11, 7, 12), WOOD)                                            # its door is at the back
    part(box(3, 11, 10, 20, 13, 15), RED)                                           # no wider than the cabin: under an overhang the deck gets the roof's red
    part(box(5, 9, 12, 16, 15, 20), IRON)                                           # the funnel stands on the roof, not beside it; and it is
    part(box(5, 9, 12, 16, 17, 19), BRASS)                                          # square: something round above something wide comes out square anyway
    return cells, colours


def views_of(cells, colours):
    """The four flat pictures, h x w x 4. Each cell shows the part that is nearest to the eye; edges to another part get a darker line.
    The top is lit most, the side a little less, front and back least: that is what makes the turning thing look solid."""
    seen = {"top": first(cells[::-1]), "side": first(cells.transpose(2, 0, 1))[::-1], "front": first(cells[:, ::-1].transpose(1, 0, 2))[::-1],
            "back": first(cells.transpose(1, 0, 2))[::-1, ::-1]}
    out = {}
    for name, ids in seen.items():
        p, img = np.pad(ids, 1), np.zeros((*ids.shape, 4), np.uint8)
        below = p[2:, 1:-1]
        for i in range(1, len(colours)):
            here = ids == i
            light = {"top": 1.12, "side": 1.0, "front": 0.9, "back": 0.82}[name] * np.where((below != ids) & (below > 0), 0.8, 1.0)
            lit = np.clip(np.array(colours[i]) * light[..., None] + (light[..., None] - 1) * 40, 6, 250)
            img[here] = np.dstack([lit, np.full(ids.shape, 255)])[here]
        out[name] = img
    return out


def first(stack):
    """Looking along the first axis from its start: the first part that is not empty."""
    hit = (stack > 0).argmax(0)
    return np.take_along_axis(stack, hit[None], 0)[0]


def boxes(w, l, h):
    """Where the four boxes lie on the sheet, in cells; all stand on one line."""
    floor, x, out = EDGE + max(l, h), EDGE, {}
    for name, (bw, bh) in zip(NAMES, ((w, l), (l, h), (w, h), (w, h))):
        out[name] = (x, floor - bh, x + bw, floor)
        x += bw + GAP
    return out, (x - GAP + EDGE, floor + EDGE)


def sheet_of(views, scale):
    h, l, w = views["front"].shape[0], views["top"].shape[0], views["top"].shape[1]
    places, size = boxes(w, l, h)
    im = Image.new("RGB", size, KEY)
    for name, at in places.items():
        v = Image.fromarray(views[name])
        im.paste(v, at[:2], v)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def outlines(path, w, l, h, scale):
    """What is drawn in each box of a sheet -> {name: bool h x w}, read in the middle of every cell."""
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    places, size = boxes(w, l, h)
    if im.shape[1] != size[0] * scale or im.shape[0] != size[1] * scale:
        sys.exit(f"{path} is {im.shape[1]} x {im.shape[0]}, but {w} x {l} x {h} cells of {scale} px need {size[0] * scale} x {size[1] * scale}: "
                 "make the empty sheet with sheet_template.py and the same numbers")
    drawn = np.abs(im - KEY).max(-1)[scale // 2::scale, scale // 2::scale] > 32
    seen = {n: drawn[y0:y1, x0:x1].copy() for n, (x0, y0, x1, y1) in places.items()}
    for x0, y0, x1, y1 in places.values():
        drawn[y0:y1, x0:x1] = False
    if drawn.any() or not all(v[0].any() for v in seen.values()):
        sys.exit(f"{path}: the drawing does not fill boxes of {w} x {l} x {h} cells. Is it --size width,length,height, and does every view reach the top of its box?")
    return seen


def solid_from(o):
    """What four outlines can mean at most: a cell is there when top, side and one of front and back show it."""
    return o["top"][None] & o["side"][::-1][:, :, None] & (o["front"] | o["back"][:, ::-1])[::-1][:, None, :]


def ghosts(o):
    """{height: (things in a row along the length, things side by side)} where both are more than one: the kit then builds every crossing.
    Right for the wheels of a cart; wrong for two chimneys that stand across, which become four."""
    def groups(line):
        return int(np.diff(np.r_[0, line.astype(int)]).clip(0).sum())
    pairs = {z: (groups(o["side"][::-1][z]), groups((o["front"] | o["back"][:, ::-1])[::-1][z])) for z in range(o["side"].shape[0])}
    return {z: p for z, p in pairs.items() if min(p) > 1}


def turned(strip, data, angle, scale, frame=0):
    """One picture of the stack: every slice turned round its middle, pressed flat, and lifted by one more pixel than the one below."""
    w, l, n, flat, lift = data["slice_w"], data["slice_h"], data["count"], data["squash"], data["spacing"]
    r = math.hypot(w, l) / 2
    out = Image.new("RGBA", (2 * math.ceil(r + 1) * scale, math.ceil(2 * r * flat + n * lift + 3) * scale))
    ox, oy = out.width / 2, out.height - (r * flat + 1) * scale
    c, s = math.cos(angle), math.sin(angle)
    for z in range(n):
        piece = strip.crop((z * w, frame * l, z * w + w, frame * l + l))
        up = round(z * lift) * scale                                                 # from the screen back into the slice
        a, b, d, e = c / scale, s / scale / flat, -s / scale, c / scale / flat
        out.alpha_composite(piece.transform(out.size, Image.AFFINE, (a, b, w / 2 - a * ox - b * (oy - up), d, e, l / 2 - d * ox - e * (oy - up)), Image.NEAREST))
    return out


def turn(path, out, scale=6, steps=32):
    os.makedirs(out, exist_ok=True)
    data = json.load(open(path))
    strip = Image.open(path[:-5] + ".png").convert("RGBA")
    if strip.width != data["count"] * data["slice_w"] or strip.height != data.get("frames", 1) * data["slice_h"]:
        sys.exit(f"{path}: the picture is {strip.width} x {strip.height}, the JSON says something else; build both again")
    pictures = [turned(strip, data, 2 * math.pi * i / steps, scale, i // 4 % data.get("frames", 1)) for i in range(steps)]
    ground = []
    for p in pictures:
        im = Image.new("RGBA", p.size, (58, 62, 78, 255))
        im.alpha_composite(p)
        ground.append(im.convert("RGB"))
    ground[0].save(os.path.join(out, "turn.gif"), save_all=True, append_images=ground[1:], duration=80, loop=0)
    w, h = ground[0].size
    sides = Image.new("RGB", (w * 4, h * 2))
    for i in range(8):
        sides.paste(ground[i * steps // 8], (i % 4 * w, i // 4 * h))
        turned(strip, data, math.pi * i / 4, 1).save(os.path.join(out, f"turn_{i:02d}.png"))
    sides.save(os.path.join(out, "sides.png"))
    print(f"{out}: turn.gif, sides.png and 8 single pictures of {turned(strip, data, 0, 1).size}")
    return pictures


def demo(out, kit=None):
    os.makedirs(out, exist_ok=True)
    cells, colours = tug()
    views, sheet = views_of(cells, colours), os.path.join(out, "tug_views.png")
    sheet_of(views, 8).save(sheet)
    o, bad = outlines(sheet, W, L, H, 8), []
    if any((o[n] != (views[n][..., 3] > 0)).any() for n in NAMES):
        bad.append("the sheet does not read back as it was drawn")
    more = int(solid_from(o).sum() - (cells > 0).sum())
    print(f"model {int((cells > 0).sum())} cells, the four views allow {more} more; crossings: {ghosts(o) or 'none'}")
    if more > 0.05 * (cells > 0).sum():
        bad.append(f"the views allow {more} cells too many: some part has a wider one beside it at the same height")
    if (solid_from(o) < (cells > 0)).any():
        bad.append("the views lose cells of the model")
    twin = {n: v.copy() for n, v in o.items()}                                      # the proof for `ghosts`: two chimneys, one behind the other, one left, one right
    for n in NAMES:
        twin[n] = np.zeros_like(o[n])
    twin["top"][4:6, 2:4] = twin["top"][20:22, 10:12] = twin["side"][:, 4:6] = twin["side"][:, 20:22] = True
    twin["front"][:, 2:4] = twin["front"][:, 10:12] = twin["back"][:, 2:4] = twin["back"][:, 10:12] = True
    if len(ghosts(twin)) != H:
        bad.append("ghosts does not see two chimneys that stand across")
    if kit and not os.path.exists(os.path.join(kit, "check_views.py")):
        sys.exit(f"{kit}: the kit is not there. git clone https://github.com/GhostChatDev/ghost-budget-sprite-kit")
    if kit:
        for job in ([os.path.join(kit, "check_views.py"), sheet],
                    [os.path.join(kit, "build.py"), "--sheet", sheet, "--height", str(max(L, H)), "--out", os.path.join(out, "tug_strip.png")]):
            done = subprocess.run([sys.executable, "-B", *job], cwd=kit, capture_output=True, text=True, timeout=50)
            print(done.stdout.strip() + done.stderr.strip())
            if done.returncode:
                bad.append(f"the kit says no: {os.path.basename(job[0])}")
        if not bad:
            pictures = turn(os.path.join(out, "tug_strip.json"), out)
            if any((np.asarray(p)[..., 3] > 0).sum() < 0.2 * p.width * p.height for p in pictures):
                bad.append("a side of the turning picture is nearly empty")
    else:
        print("the views are ready; give --kit PATH to build and turn them (git clone https://github.com/GhostChatDev/ghost-budget-sprite-kit)")
    print("\n".join(bad) or f"OK: look at {out}")
    return 1 if bad else 0


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    a = sys.argv[1:]
    opt = dict(zip(a[2::2], a[3::2])) if a[:1] != ["turn"] else dict(zip(a[3::2], a[4::2]))
    if len(a) >= 2 and a[0] == "demo":
        sys.exit(demo(os.path.abspath(a[1]), os.path.abspath(opt["--kit"]) if "--kit" in opt else None))
    elif len(a) >= 4 and a[0] == "ghosts" and opt.get("--size", "").count(",") == 2:
        found = ghosts(outlines(a[1], *map(int, opt["--size"].split(",")), int(opt.get("--scale", 8))))
        print("\n".join(f"height {z}: {n} x {m} = {n * m} parts will stand there" for z, (n, m) in found.items()) + "\nRight for wheels or table legs."
              " Did you mean fewer? Then move one of them to another height." if found else "clear: nothing is built twice")
    elif len(a) >= 3 and a[0] == "turn":
        turn(a[1], a[2], int(opt.get("--scale", 6)))
    else:
        sys.exit(__doc__)
