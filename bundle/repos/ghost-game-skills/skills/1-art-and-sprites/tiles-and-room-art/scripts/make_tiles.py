#!/usr/bin/env python3
"""Paints a tile set of 47 ground tiles with variations, and things to put on top, in the colours of your game.

  python3 scripts/make_tiles.py demo OUT_FOLDER
  python3 scripts/make_tiles.py make OUT_FOLDER [style.json]     style.json: ramps "world", "grow", "line", "loud", "hero"

Writes tiles.png (8 columns), decor.png, layout.json. The trick: paint() paints any map as ONE picture, where each pixel knows only
its place in the cell and which of the 8 neighbour cells are air. Tiles are cut out of such pictures, so they fit by themselves."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

T = 32
RAMPS = {"line": ["17182e"], "world": ["382f45", "564c63", "7d7288", "b0a6ab"], "grow": ["1f4245", "2f6a55", "6c9f4f", "b9c65e"],
         "loud": ["b4602c", "f7b43a", "ffe08a"], "hero": ["b8956a", "ead7a6", "fbf3d8"]}
AROUND = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]        # bits 1 2 4 8 16 32 64 128, clockwise from up
RIM = [(0, 0), (10, 1), (21, -1), (1, 11), (-1, 21)]                                   # stones on the border: the same in every variation
HEART = [[(16, 13), (12, 20), (21, 20)], [(12, 12), (20, 14), (15, 21)], [(20, 11), (12, 16), (20, 21)], [(16, 16), (11, 21), (21, 12)]]


def reduce(mask):
    """A corner counts only when both sides next to it are ground. That leaves 47 of 256 cases."""
    for corner, a, b in ((2, 1, 4), (8, 4, 16), (32, 16, 64), (128, 64, 1)):
        if not (mask & a and mask & b): mask &= ~corner
    return mask


MASKS = sorted({reduce(m) for m in range(256)})


def stones(v):
    """Uneven stones that go on over the border: number of the stone, crack, lit edge."""
    y, x = np.mgrid[0:T, 0:T]; pts = RIM + HEART[v % len(HEART)]
    d = np.array([np.hypot((x - px + T // 2) % T - T // 2, ((y - py + T // 2) % T - T // 2) * 1.25) for px, py in pts])
    o = np.sort(d, 0); crack = o[1] - o[0] < 1.3; return d.argmin(0), crack, np.roll(crack, (1, 1), (0, 1)) & ~crack


def wave(seed, low, high):
    """A row of 32 heights that is always `low` at both ends, so any two of them join."""
    r = np.random.default_rng(seed); x = np.arange(T) / T; w = sum(r.uniform(-1, 1) * np.sin(2 * np.pi * (k * x + r.random())) for k in (2, 3, 5))
    w = (w - w.min()) / (np.ptp(w) + 1e-9) * np.clip(np.minimum(x, 1 - x) * 9, 0, 1); return np.round(low + w * (high - low)).astype(int)


def paint(ground, var, ramps):
    """ground: map of 0 and 1 with one extra cell all round. var: which variation each cell gets. Returns hex words, '' = clear."""
    ground, var = np.asarray(ground, bool), np.asarray(var); h, w = ground.shape[0] - 2, ground.shape[1] - 2
    def spread(a): return a.repeat(T, 0).repeat(T, 1)
    ly, lx = np.mgrid[0:h * T, 0:w * T] % T; me, v = spread(ground[1:-1, 1:-1]), spread(var[1:-1, 1:-1]) % 4
    air = [spread(~ground[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]) for dx, dy in AROUND]; d = np.full(me.shape, 99.0)
    for (dx, dy), a in zip(AROUND, air):                                              # way to the nearest air, up to one cell
        ax = {-1: lx + 1, 0: 0, 1: T - lx}[dx]; ay = {-1: ly + 1, 0: 0, 1: T - ly}[dy]; d = np.where(a, np.minimum(d, np.hypot(ax, ay)), d)
    st = [stones(k) for k in range(4)]; num, crack, lit = (np.array([s[i] for s in st])[v, ly, lx] for i in range(3))
    W = np.array(ramps["world"]); G = ramps["grow"]; line = ramps["line"][0]
    e = d + (num * 5 % 7) - 3; step = np.where(e < 10, 2, np.where(e < 19, 1, 0))      # light stones near the air, dark and calm inside
    out = W[step].astype("U6"); near = d < 26
    out[near & lit & (step > 0)] = W[np.minimum(step + 1, 3)][near & lit & (step > 0)]
    c = near & crack; out[c] = np.where(step > 0, W[np.maximum(step - 1, 0)], line)[c]
    full = (d > 40); y0, x0 = ly - 12, lx - 11                                         # quiet marks in the heart of full tiles, never at the rim
    out[full & (v == 1) & ((abs(y0 - x0 // 3) < 1) & (lx > 8) & (lx < 20) | (abs(y0 - 8) < 1) & (lx > 14) & (lx < 24))] = line
    hexa = [np.maximum(abs(ly - cy), abs(ly - cy) / 2 + abs(lx - cx) * 0.87) for cx, cy in ((11, 12), (20, 12), (15, 20))]
    out[full & (v == 2) & (np.min(hexa, 0) < 4.4)] = line; out[full & (v == 2) & (np.min(hexa, 0) < 3.2)] = W[1]
    up, right, down, left = air[0], air[2], air[4], air[6]
    nl, nr, nb = (np.array([wave(s + k, 0, 2) for k in range(4)]) for s in (40, 50, 60)); l, r, b = lx - nl[v, ly], T - 1 - lx - nr[v, ly], T - 1 - ly - nb[v, lx]
    out[left & (l < 2)] = W[2]; out[left & (l < 1)] = W[3]; out[right & (r < 3)] = W[0]; out[right & (r < 1)] = line; out[down & (b < 3)] = W[0]; out[down & (b < 1)] = line
    m = np.array([wave(70 + k, 5, 10) for k in range(4)])[v, lx]; m = m + np.where(left & (l < 5), 5 - l, 0) + np.where(right & (r < 4), 4 - r, 0)
    for lim, col in ((m + 1, W[0]), (m, G[0]), (m - 1, G[1]), (2 + (lx * 7 % 5 < 2) * 1, G[2]), (1, G[3])): out[up & (ly < lim)] = col
    clear = ~me | left & (l < 0) | right & (r < 0) | down & (b < 0) | up & left & (lx + ly < 2) | up & right & (T - 1 - lx + ly < 2)
    out[clear] = ""; return out


def picture(words):
    o = np.zeros((*words.shape, 4), np.uint8)
    for c in np.unique(words):
        if c: o[words == c] = (*(int(c[i:i + 2], 16) for i in (0, 2, 4)), 255)
    return Image.fromarray(o)


def one(mask, v, ramps):
    g = np.ones((3, 3), int)
    for bit, (dx, dy) in enumerate(AROUND): g[1 + dy, 1 + dx] = mask >> bit & 1
    return paint(g, np.full((3, 3), v), ramps)


def decor(r):
    """Things that stand on the edge or hang from it, wider or narrower than a tile on purpose: they hide the grid. foot = the ground line."""
    G, L, H, W, k = r["grow"], r["loud"], r["hero"], r["world"], "#" + r["line"][0]; out = {}; rnd = np.random.default_rng(5)
    def new(name, w, h, hang=False): im = Image.new("RGBA", (w, h)); out[name] = (im, hang); return ImageDraw.Draw(im)
    for name, w, h, n in (("grass_low", 26, 9, 11), ("grass_high", 44, 17, 22), ("grass_mix", 34, 13, 15)):
        d = new(name, w, h)
        for i in range(n):
            x = 2 + i * (w - 5) / (n - 1); tall = h * (0.35 + 0.6 * np.sin(np.pi * (i + 0.7) / (n + 0.4)) * rnd.uniform(0.6, 1)); lean = rnd.integers(-3, 4)
            d.line([(x, h), (x + lean / 3, h - tall / 2), (x + lean, h - tall)], fill="#" + G[1 + i % 2], width=2 if i % 3 == 0 else 1); d.point([(x + lean, h - tall)], fill="#" + G[3])
    d = new("flowers", 30, 20)
    for x, t in ((5, 11), (12, 17), (19, 13), (25, 8)):
        d.line([(x, 20), (x + 1, 20 - t)], fill="#" + G[2]); d.rectangle([x - 1, 19 - t - 2, x + 3, 19 - t], fill="#" + H[2]); d.rectangle([x, 19 - t - 3, x + 2, 19 - t + 1], fill="#" + H[2]); d.rectangle([x, 18 - t, x + 1, 18 - t], fill="#" + L[1])
    d = new("rocks", 40, 15)
    for x, y, a, b in ((1, 7, 15, 15), (26, 9, 39, 16), (11, 1, 29, 16)):
        d.polygon([(x, b), (x + 1, y + 4), (x + 5, y), (a - 4, y + 1), (a, y + 6), (a, b)], fill="#" + W[1], outline=k); d.line([(x + 2, y + 4), (x + 5, y + 1), (a - 6, y + 1)], fill="#" + W[3]); d.line([(x + 3, y + 5), (x + 6, y + 2)], fill="#" + W[2])
    d = new("mushrooms", 26, 18)
    for x, t, s in ((8, 9, 6), (18, 4, 5)):
        d.rectangle([x - 1, 18 - t, x + 1, 18], fill="#" + H[1]); d.pieslice([x - s, 18 - t - s, x + s, 18 - t + s - 1], 180, 360, fill="#" + L[1], outline=k); d.line([(x - s + 2, 16 - t), (x - 1, 19 - t - s)], fill="#" + L[2]); d.line([(x + 1, 17 - t), (x + s - 2, 17 - t)], fill="#" + L[0])
    for name, w, h, n in (("vines_short", 30, 26, 6), ("vines_long", 40, 54, 8)):
        d = new(name, w, h, True)
        for i in range(n):
            x = 2 + i * (w - 5) // (n - 1); t = int(h * rnd.uniform(0.35, 0.98)); xs = [round(x + 1.4 * np.sin(q / 5 + i)) for q in range(t)]
            for q, xx in enumerate(xs):
                d.point([(xx, q)], fill="#" + G[1 if i % 2 else 0])
                if q % 5 == 2 + i % 2: d.rectangle([xx + 1 - 3 * (q % 2), q, xx + 2 - 3 * (q % 2), q + 1], fill="#" + G[2 if i % 2 else 1])
    d = new("lamp", 28, 62, True); d.line([(13, 0), (13, 34)], fill=k); d.line([(15, 0), (15, 34)], fill=k)
    for i, q in enumerate((5, 8, 10, 11, 9)): y = 34 + i * 5; d.rectangle([14 - q - 1, y, 14 + q + 1, y + 5], fill=k); d.rectangle([14 - q, y + 1, 14 + q, y + 4], fill="#" + H[1 if i % 2 else 0]); d.line([(14 - q, y + 1), (14 + q // 2, y + 1)], fill="#" + H[2])
    d.ellipse([10, 47, 18, 55], fill=k); d.ellipse([12, 49, 16, 53], fill="#" + L[1]); return out


def make(out, ramps):
    os.makedirs(out, exist_ok=True); extra = [(255, v) for v in (1, 2, 3)] + [(255 - 1 - 2 - 128, v) for v in (1, 2, 3)] + [(reduce(255 - 64), 1), (reduce(255 - 4), 1), (reduce(255 - 16), 1)]
    cells = [(m, 0) for m in MASKS] + extra; sheet = Image.new("RGBA", (8 * T, (len(cells) + 7) // 8 * T)); tiles = []
    for i, (m, v) in enumerate(cells):
        at = (i % 8, i // 8); sheet.paste(picture(one(m, v, ramps)), (at[0] * T, at[1] * T)); tiles.append({"at": at, "neighbours": m, "variation": v})
    things = decor(ramps); wide = sum(im.width + 2 for im, _ in things.values()); strip = Image.new("RGBA", (wide, max(im.height for im, _ in things.values()))); x = 0; places = {}
    for n, (im, hang) in things.items(): strip.paste(im, (x, 0)); places[n] = {"box": [x, 0, im.width, im.height], "hangs": hang}; x += im.width + 2
    sheet.save(f"{out}/tiles.png"); strip.save(f"{out}/decor.png")
    json.dump({"tile": T, "columns": 8, "bits": "up 1, up right 2, right 4, down right 8, down 16, down left 32, left 64, up left 128: set = ground there", "tiles": tiles, "decor": places}, open(f"{out}/layout.json", "w"), indent=1)
    return sheet, strip, tiles


def demo(out, ramps=RAMPS):
    sheet, strip, tiles = make(out, ramps); a = np.array(sheet); bad = []
    rims = {tuple(np.concatenate([w[0], w[-1], w[:, 0], w[:, -1]])) for w in (one(255, v, ramps) for v in range(4))}
    if len(rims) != 1: bad.append("variations of the full tile differ at the rim")
    tops = [one(255 - 131, v, ramps) for v in range(4)]
    if any((t[:, [0, -1]] != tops[0][:, [0, -1]]).any() for t in tops): bad.append("variations of the top differ at the rim")
    if len(MASKS) != 47 or len({t["neighbours"] for t in tiles}) != 47: bad.append("not 47 cases")
    known = {tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for v in ramps.values() for c in v}
    if {tuple(c) for c in a[a[..., 3] > 0][:, :3]} - known: bad.append("a colour from outside the palette")
    look = Image.new("RGBA", (sheet.width * 3 + 30, sheet.height * 3 + strip.height * 3 + 50), "#6a7fae")
    big = Image.new("RGBA", (8 * (T * 3 + 3), sheet.height // T * (T * 3 + 3)), "#6a7fae")
    for t in tiles: c, r = t["at"]; p = sheet.crop((c * T, r * T, c * T + T, r * T + T)).resize((T * 3, T * 3), Image.NEAREST); big.paste(p, (c * (T * 3 + 3), r * (T * 3 + 3)), p)
    s = strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST); look = Image.new("RGBA", (max(big.width, s.width) + 40, big.height + s.height + 60), "#6a7fae"); look.alpha_composite(big, (20, 20)); look.alpha_composite(s, (20, big.height + 40)); look.save(f"{out}/look.png")
    print("PASS: 47 cases, 9 variations with the same rim, only palette colours" if not bad else "FAIL: " + "; ".join(bad)); return not bad


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]
    if len(v) == 2 and v[0] == "demo": sys.exit(0 if demo(v[1]) else 1)
    if len(v) in (2, 3) and v[0] == "make": sys.exit(0 if demo(v[1], {k: r["colours"] for k, r in json.load(open(v[2]))["ramps"].items()} if len(v) > 2 else RAMPS) else 1)
    sys.exit(__doc__)
