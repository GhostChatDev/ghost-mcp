#!/usr/bin/env python3
"""Builds a room of 640 x 360 from the tile set, in depth layers, and proves that the tiles leave no seams.

  python3 scripts/example_room.py demo OUT_FOLDER [style.json]

Proof: the ground is painted twice, once as one big picture and once laid tile by tile. Not one pixel may differ. Writes room.png
(shown twice as big), room_grey.png, room_layers.png and room_plain.png: the same map with one tile and no decoration."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from make_tiles import AROUND, RAMPS, T, make, paint, picture, reduce

ROOM = """
####################
#######....#########
####.........#######
###...........######
###............####.
...................
...................
.............###....
#####..........#####
######........######
#######.......######
####################
""".strip("\n").split("\n")
FAR = ["262a4c", "3f4c7c", "6a7fae", "a9c3c4"]
PUT = [("grass_high", 11, 8), ("flowers", 72, 8), ("grass_low", 126, 8), ("grass_low", 163, 9), ("mushrooms", 194, 10), ("grass_low", 262, 11), ("rocks", 292, 11),
       ("grass_high", 344, 11), ("flowers", 392, 11), ("grass_low", 450, 9), ("grass_low", 420, 7), ("mushrooms", 484, 7), ("grass_high", 520, 8), ("rocks", 590, 8),
       ("vines_long", 42, 5), ("vines_short", 140, 2), ("lamp", 300, 1), ("vines_short", 366, 2), ("vines_long", 484, 5), ("vines_short", 552, 5), ("vines_short", 428, 8)]


def cells():
    w = max(map(len, ROOM)); g = np.array([[c == "#" for c in row.ljust(w, row[-1])] for row in ROOM]); return np.pad(g, 1, mode="edge").astype(int)


def pick(g):
    """Which variation: from the place, mixed well. x + y or a fixed order would show as stripes. Marks deep in the ground are rare: 1 tile in 8 or fewer."""
    y, x = np.mgrid[0:g.shape[0], 0:g.shape[1]]; n = (x * 374761393 + y * 668265263) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; v = (n >> 16) % 4
    deep = np.ones_like(g, bool)
    for dx, dy in AROUND: deep &= np.roll(g, (-dy, -dx), (0, 1)) > 0
    return np.where(deep & ((n >> 20) % 6 > 0), 0, v)


def lay(sheet, tiles, g, var):
    """The way a game does it: look at the 8 neighbours, take the tile for them."""
    where = {(t["neighbours"], t["variation"]): t["at"] for t in tiles}; h, w = g.shape[0] - 2, g.shape[1] - 2; im = Image.new("RGBA", (w * T, h * T)); used = np.zeros_like(var)
    for y in range(1, h + 1):
        for x in range(1, w + 1):
            if g[y, x]:
                m = reduce(sum(1 << b for b, (dx, dy) in enumerate(AROUND) if g[y + dy, x + dx])); v = int(var[y, x]) if (m, int(var[y, x])) in where else 0
                c, r = where[m, v]; used[y, x] = v; im.paste(sheet.crop((c * T, r * T, c * T + T, r * T + T)), ((x - 1) * T, (y - 1) * T))
    return im, used


def back(ramps, far, w, h):
    """What lies behind, from far to near. The farther, the fewer steps and the closer to the sky. Behind the hero it stays calm."""
    y, x = np.mgrid[0:h, 0:w]; b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[y % 4, x % 4] / 16; line = ramps["line"][0]
    glow = np.clip(1.1 - np.hypot((x - 408) / 1.3, y - 130) / 210, 0, 1) * 2.0 + 0.2; sky = np.array(far)[np.clip(np.floor(glow + b * 0.35).astype(int), 0, 2)].astype("U6")
    r = np.hypot(x - 408, y - 116); sky[r < 30] = far[3]; sky[np.hypot(x - 410, y - 118) < 26] = ramps["hero"][2]; sky[np.hypot(x - 402, y - 110) < 4] = ramps["hero"][1]; sky[np.hypot((x - 418) / 1.5, y - 126) < 4] = ramps["hero"][1]
    hills = np.full((h, w), "", "U6"); hills[y > 206 + 15 * np.sin(x / 71 + 0.4) + 6 * np.sin(x / 29)] = far[1]
    m = Image.new("1", (w, h)); d = ImageDraw.Draw(m); rnd = np.random.default_rng(8)
    for tx, base, t in ((150, 300, 96), (236, 300, 78), (352, 300, 84), (498, 300, 104), (590, 300, 86)):
        d.polygon([(tx - 5, base), (tx - 3, base - t), (tx + 3, base - t), (tx + 6, base)], fill=1); d.line([(tx, base - t), (tx - t // 4, base - t - 22)], fill=1, width=4); d.line([(tx, base - t), (tx + t // 4, base - t - 20)], fill=1, width=4)
        for _ in range(9): q = int(rnd.integers(13, 23)); cx, cy = tx + int(rnd.integers(-t // 3, t // 3)), base - t - 22 + int(rnd.integers(-15, 13)); d.ellipse([cx - q, cy - q * 0.7, cx + q, cy + q * 0.7], fill=1)
    hills[np.array(m) & (hills == "")] = far[1]; hills[y > 262 + 9 * np.sin(x / 47 + 2)] = far[0]
    bright = int(far[0][2:4], 16) > int(ramps["world"][1][2:4], 16); cell, seam = (ramps["world"][0], line) if bright else (line, far[0])     # day or night
    wall = np.full((h, w), seam, "U6"); cy = np.round(y / 26).astype(int); cx = x - (cy % 2) * 15                  # a wall of old comb cells, one step from the dark
    hx = np.abs((cx + 15) % 30 - 15); hy = np.abs(y - cy * 26); inside = np.maximum(hx, hx / 2 + hy * 0.87) < 12; wall[inside] = cell
    rim = (np.maximum(hx, hx / 2 + hy * 0.87) >= 12) & ((cx + 15) % 30 < 5); wall[rim] = line if bright else ramps["world"][0]
    hole = np.zeros((h, w), bool); edge = np.zeros((h, w), bool)
    for ax, half, top in ((176, 62, 176), (408, 122, 146), (642, 62, 176)):
        for grow_by, into in ((0, hole), (9, edge)): into |= (np.hypot(x - ax, np.minimum(y - top, 0) * 1.05) < half + grow_by)
    ring = edge & ~hole; wall[ring] = ramps["world"][0]; wall[ring & ((x + y) % 23 < 2)] = line; wall[ring & ~np.roll(edge, (2, 2), (0, 1))] = ramps["world"][1]; wall[hole] = ""
    front = Image.new("1", (w, h)); d = ImageDraw.Draw(front)
    for cx, cy, q, s in ((-4, 352, 60, 1), (40, 366, 40, 1), (640, 356, 54, 1), (596, 368, 34, 1), (640, 2, 40, 1), (600, -8, 30, 1)):
        for k in range(15): a = k * 2 * np.pi / 15 + cx; t = q * (0.8 + 0.25 * np.sin(k * 2.3)); px, py = cx + t * np.cos(a), cy + t * np.sin(a) * 0.8; d.polygon([(cx - 5 * np.sin(a), cy + 5 * np.cos(a)), ((cx + px) / 2 - 6 * np.sin(a), (cy + py) / 2 + 6 * np.cos(a)), (px, py), ((cx + px) / 2 + 6 * np.sin(a), (cy + py) / 2 - 6 * np.cos(a))], fill=1)
    near = np.where(np.array(front), line, ""); return [picture(k) for k in (sky, hills, wall, near)]


def figure(ramps, far):
    """48 px high, only for the size."""
    im = Image.new("RGBA", (44, 50)); d = ImageDraw.Draw(im); k, H, L = "#" + ramps["line"][0], ramps["hero"], ramps["loud"]
    d.polygon([(8, 14), (24, 14), (18, 32), (1, 42)], fill="#" + far[3], outline=k); d.rectangle([14, 40, 19, 48], fill="#" + ramps["world"][0], outline=k); d.rectangle([23, 40, 28, 48], fill="#" + ramps["world"][0], outline=k)
    d.polygon([(16, 22), (27, 22), (32, 42), (10, 42)], fill="#" + far[1], outline=k); d.line([(15, 26), (12, 40)], fill="#" + far[2]); d.ellipse([15, 12, 29, 25], fill="#d98f6c", outline=k); d.rectangle([22, 17, 23, 19], fill=k); d.rectangle([26, 17, 27, 19], fill=k)
    d.ellipse([3, 8, 40, 15], fill="#" + H[1], outline=k); d.pieslice([13, 1, 30, 19], 180, 360, fill="#" + H[1], outline=k); d.line([(6, 10), (20, 9)], fill="#" + H[2]); d.line([(16, 4), (20, 2)], fill="#" + H[2])
    d.line([(26, 27), (36, 27)], fill=k, width=5); d.line([(26, 27), (36, 27)], fill="#" + far[1], width=3); d.ellipse([33, 24, 39, 30], fill="#" + H[1], outline=k); d.line([(37, 30), (37, 33)], fill=k); d.rectangle([33, 33, 41, 40], fill="#" + L[1], outline=k); return im


def demo(out, ramps=RAMPS, far=FAR):
    sheet, strip, tiles = make(out, ramps); g = cells(); layout = json.load(open(f"{out}/layout.json")); W, H = 640, 360
    laid, used = lay(sheet, tiles, g, pick(g)); whole = picture(paint(g, used, ramps)); diff = int((np.array(laid) != np.array(whole)).any(2).sum())
    layers = back(ramps, far, W, H); top = Image.new("RGBA", (W, H))
    for name, x, row in PUT:                                                                  # row: the ground (or ceiling) line in tiles
        bx, by, bw, bh = layout["decor"][name]["box"]; pic = strip.crop((bx, by, bx + bw, by + bh)); hang = layout["decor"][name]["hangs"]; top.alpha_composite(pic, (x, max(0, row * T - 1 if hang else row * T - bh + 1)))
    who = figure(ramps, far); mid = Image.new("RGBA", (W, H)); mid.alpha_composite(who, (232, 11 * T - who.height + 1)); mid.alpha_composite(laid.crop((0, 0, W, H)))
    stack = [layers[0], layers[1], layers[2], mid, top, layers[3]]; room = Image.new("RGBA", (W, H))
    for l in stack: room.alpha_composite(l)
    room.resize((W * 2, H * 2), Image.NEAREST).save(f"{out}/room.png"); room.convert("L").resize((W * 2, H * 2), Image.NEAREST).save(f"{out}/room_grey.png")
    plain = Image.new("RGBA", (W, H), "#" + far[1]); same, _ = lay(sheet, [dict(t, neighbours=m, variation=0) for t in tiles if t["neighbours"] == 124 and t["variation"] == 0 for m in {reduce(k) for k in range(256)}], g, pick(g) * 0)
    plain.alpha_composite(same.crop((0, 0, W, H))); plain.resize((W * 2, H * 2), Image.NEAREST).save(f"{out}/room_plain.png")
    board = Image.new("RGBA", (3 * 650 + 10, 2 * 400 + 10), "#e9e8e0"); d = ImageDraw.Draw(board)
    for i, (l, word) in enumerate(zip(stack, ("1 sky: moves 0.05 x the camera", "2 far orchard: 0.2", "3 back wall: 0.6, dark, calm", "4 ground and hero: 1.0", "5 decoration: 1.0, hides the grid", "6 front: 1.2, black shapes, only at the rim"))):
        x, y = 10 + i % 3 * 650, 10 + i // 3 * 400; d.rectangle([x, y, x + 639, y + 359], fill="#7f8a94"); board.alpha_composite(l, (x, y)); d.text((x + 4, y + 366), word, "#17182e", ImageFont.load_default(20))
    board.save(f"{out}/room_layers.png")
    print(f"{'PASS' if diff == 0 else 'FAIL'}: laid tile by tile and painted whole differ in {diff} of {W * laid.height} pixels"); return diff == 0


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]
    if len(v) not in (2, 3) or v[0] != "demo": sys.exit(__doc__)
    r = {k: x["colours"] for k, x in json.load(open(v[2]))["ramps"].items()} if len(v) > 2 else None
    sys.exit(0 if (demo(v[1], r, r["far"]) if r else demo(v[1])) else 1)
