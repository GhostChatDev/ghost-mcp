#!/usr/bin/env python3
"""A globe with a route that flies along, or places that grow, from a small CSV.

  python3 moving_map.py demo OUT_FOLDER       a bird's flight over the Pacific, 8 seconds, then checks
  python3 moving_map.py my.csv OUT_FOLDER     yours; add --at 2,5.5 to get only these seconds as PNG

The CSV: name,lat,lon for a route in this order, or name,lat,lon,value for places that grow (the AREA of a dot is the value).
Lines with # say the rest:
  #title: One bird. Eleven days. | Not one stop.      #source: who measured it, and when      both must be there
  #count: 0 11 day       a number that runs along with the route: from, to, word in front
  #total: 13560 km       the second number that runs along
  #note: ...             one line above the source: say what is NOT exact
  #land: my-coast.geojson                           finer outlines, needed when you go near
  #zoom: 1.0             1 = the whole globe, 8 = a country; left out, the picture finds its own      #size: 1080x1350      #seconds: 8
The route is the shortest way over the globe. land.json: coasts of Natural Earth (public domain), coarse: about 30 km.
Needs Python 3.10+, numpy, Pillow; ffmpeg for mp4. paint.py and moving_chart.py lie beside it.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True          # nothing is written beside the script
from moving_chart import number, read
from paint import ease, film, font, wrap

PAGE, SEA, NET, LAND, WAY, INK = "#0a2f3d", "#12566a", "#2a6d80", "#cfe0cd", "#ffb52e", "#ffffff"
SOFT = "#a9c9d1"


def vector(lat, lon):
    a, b = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)


NETLINES = [vector(np.linspace(-90, 90, 61), np.full(61, lon)) for lon in range(0, 360, 30)] + \
           [vector(np.full(121, lat), np.linspace(0, 360, 121)) for lat in range(-60, 61, 30)]


def coasts(path):
    """Outlines from our land.json, or from any GeoJSON file with areas."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    rings = d.get("rings") or [ring for f in d["features"] for area in (
        [f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]) for ring in area[:1]]
    return [vector([p[1] for p in r], [p[0] for p in r]) for r in rings]


def between(a, b, k):
    """The point on the shortest way from a to b."""
    w = math.acos(max(-1, min(1, float(a @ b))))
    return a if w < 1e-9 else (math.sin((1 - k) * w) * a + math.sin(k * w) * b) / math.sin(w)


def km(a, b):
    return 6371 * math.acos(max(-1, min(1, float(a @ b))))


def view(middle):
    """Turns the globe so that middle looks at us, north up. Gives x right, y up, z to the eye."""
    z = middle / np.linalg.norm(middle)
    x = np.cross([0, 0, 1], z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z])


def along(p, share):
    """The route's points up to this share of its whole length."""
    parts = [km(a, b) for a, b in zip(p, p[1:])]
    left, out = share * sum(parts), [p[0]]
    for a, b, long in zip(p, p[1:], parts):
        n = max(2, int(long / 150))
        k = min(1, left / long) if long else 1
        out += [between(a, b, k * i / n) for i in range(1, n + 1)]
        left -= long
        if left <= 0:
            break
    return np.array(out)


def picture(c, t):
    (W, H), S = c["size"], 2                                          # painted twice as large, then made small: soft edges
    k, pad, p = min(W, H) / 1080, round(min(W, H) * .065), c["points"]
    im = Image.new("RGB", (W, H), PAGE)
    share = min(1, max(0, (t - .8) / (c["seconds"] - 3)))
    share = share * share * (3 - 2 * share)
    route = c["values"] is None
    way = along(p, share) if route else p
    small = [x for part in (c.get("note"), "Source: " + c["source"]) if part for x in wrap(part, int((W - 2 * pad) / (14.6 * k)))]
    size = 76 * k
    title = wrap(c["title"], (W - 2 * pad) / (size * .55))
    top, foot = pad + (len(title) * 90 + 35) * k, H - pad - (36 * len(small) + 120) * k
    globe, M = min(W / 2 - pad * .6, (foot - top) / 2), view(p.sum(0) if np.linalg.norm(p.sum(0)) > .1 else p[0])
    spread = np.abs(p @ M.T)[:, :2].max(0) / [W * .27, (foot - top) * .3]    # near enough to fill the picture, but no nearer than our coasts allow
    R = globe * float(c["zoom"]) if "zoom" in c else min(8 * globe, max(globe if route else 0, 1 / max(spread.max(), 1e-6)))
    turns = route and len(p) == 2 and R <= globe * 1.05                # one long way: the globe turns along
    if turns:                                                         # seen a little more from the side of the equator
        M = view(between(p[0], p[-1], .12 + .76 * share) * [1, 1, .75])
    cx, cy, half = W / 2, (top + foot) / 2, int(min(W / 2, (foot - top) / 2 + 10 * k))
    g = Image.new("RGB", (2 * int(W / 2) * S, 2 * half * S), PAGE)
    d, ox, oy = ImageDraw.Draw(g), g.width / 2, g.height / 2
    r = R * S

    def flat(v, rim=False):
        q = v @ M.T
        if rim:                                                       # what lies behind slides to the rim of the globe
            back = q[:, 2] < 0
            q[back, :2] /= np.maximum(1e-9, np.linalg.norm(q[back, :2], axis=1, keepdims=True))
        return np.stack([ox + q[:, 0] * r, oy - q[:, 1] * r], -1), q[:, 2]
    d.ellipse((ox - r, oy - r, ox + r, oy + r), fill=SEA)
    for v in NETLINES:
        xy, z = flat(v)
        for a, b, s in zip(xy, xy[1:], z):
            if s > 0:
                d.line((*a, *b), fill=NET, width=round(3 * k))
    for v in c["land"]:
        xy, z = flat(v, True)
        if (z > 0).any():
            d.polygon([tuple(q) for q in xy], fill=LAND)
    names = []

    def dot(q, rad, colour, edge=PAGE):
        d.ellipse((q[0] - rad - 5 * k * S, q[1] - rad - 5 * k * S, q[0] + rad + 5 * k * S, q[1] + rad + 5 * k * S), fill=edge)
        d.ellipse((q[0] - rad, q[1] - rad, q[0] + rad, q[1] + rad), fill=colour)
    spots, depth = flat(p)
    if route:
        xy, z = flat(way)
        for wide, colour in ((26, PAGE), (13, WAY)):
            for a, b, s in zip(xy, xy[1:], z):
                if s > 0:
                    d.line((*a, *b), fill=colour, width=round(wide * k * S / 1.4))
                    e = wide * k * S / 2.8
                    d.ellipse((b[0] - e, b[1] - e, b[0] + e, b[1] + e), fill=colour)
        legs = [km(a, b) for a, b in zip(p, p[1:])]
        for i, q in enumerate(spots):
            late = share - sum(legs[:i]) / sum(legs)                  # over 0: the line has come by here
            if depth[i] > 0 and (late >= 0 or i == 0):
                dot(q, 13 * k * S, INK)
            if depth[i] > 0:
                names.append((q, c["names"][i], ease((late + .03) / .03) if i else 1, 13 * k))
        dot(xy[-1], (17 + 3 * math.sin(t * 9)) * k * S, WAY)
    else:
        most = max(c["values"])
        for q, z, v, n in sorted(zip(spots, depth, c["values"], c["names"]), key=lambda s: -s[2]):
            if z > 0:
                rad = 92 * k * math.sqrt(min(v, most * share) / most)     # area, not width, and one clock for all
                dot(q, rad * S, WAY)
                names.append((q, f"{n}  {number(min(v, most * share), c['values'])}", ease(share * 6), 92 * k * math.sqrt(v / most)))
    im.paste(g.reduce(S), (0, round(cy - half)))
    d = ImageDraw.Draw(im)
    taken = []
    for q, text, seen, rad in names:
        f, up = font(42 * k), round(cy - half)
        px, py, w, h = q[0] / S, q[1] / S + up, d.textlength(text, f) + 6 * k, 25 * k
        right, left, mid = px + rad + 22 * k, px - rad - 22 * k - w, min(max(px - w / 2, pad / 2), W - pad / 2 - w)
        spot = [(right, py), (left, py), (mid, py + rad + 44 * k), (mid, py - rad - 44 * k)][:2 if turns else 4]

        def bad(at):                                                  # a name keeps off the edge, the other names and the other dots
            x, y = at
            cost = 1e5 * max(0, pad / 2 - x, x + w - W + pad / 2)
            cost += sum(1e4 for a1, a2, b in taken if abs(y - b) < 2 * h and x < a2 and x + w > a1)
            return cost + sum(1e3 + r2 for q2, _, _, r2 in names if q2 is not q and x - r2 < q2[0] / S < x + w + r2 and abs(q2[1] / S + up - y) < h + r2)
        x, y = min(spot, key=bad)
        taken.append((x, x + w, y))
        if seen > 0:
            with_name = im.copy()
            ImageDraw.Draw(with_name).text((x, y), text, font=f, fill=INK, anchor="lm", stroke_width=round(7 * k), stroke_fill=PAGE)
            im = Image.blend(im, with_name, min(1, seen))
    d = ImageDraw.Draw(im)
    d.multiline_text((pad, pad), "\n".join(title), font=font(size), fill=INK, spacing=size * .18)
    if "count" in c:
        a, b, word = c["count"].split(maxsplit=2)
        d.text((pad, foot + 48 * k), f"{word} {math.floor(float(a) + (float(b) - float(a)) * share + 1e-6)}", font=font(84 * k), fill=WAY, anchor="lm")
    if "total" in c:
        v, unit = c["total"].split(maxsplit=1)
        d.text((W - pad, foot + 48 * k), f"{number(float(v) * share, [1])} {unit}", font=font(84 * k), fill=INK, anchor="rm")
    d.multiline_text((pad, H - pad + 6 * k), "\n".join(small), font=font(27 * k, "text"), fill=SOFT, anchor="ld", spacing=9 * k)
    return im


def load(path):
    c = read(path, "map")
    if len(c["head"]) not in (3, 4) or any(not -90 <= r[0] <= 90 or not -180 <= r[1] <= 360 for r in c["data"]):
        sys.exit("WRONG: the columns are name, lat (-90 to 90), lon (-180 to 180), for places that grow also value")
    if "land" in c and not (Path(path).parent / c["land"]).is_file():
        sys.exit(f"WRONG: no file {c['land']} beside {path}")
    for key, form, like in (("count", r"-?[\d.]+ -?[\d.]+ \S.*", "0 11 Day"), ("total", r"[\d.]+ \S.*", "13560 km"), ("zoom", r"[\d.]+", "1.0")):
        if key in c and not re.fullmatch(form, c[key]):
            sys.exit(f"WRONG: write #{key}: {like}, not {c[key]}")
    c["points"] = vector([r[0] for r in c["data"]], [r[1] for r in c["data"]])
    c["land"] = coasts(Path(path).parent / c["land"] if "land" in c else Path(__file__).parent / "land.json")
    c["values"] = [r[2] for r in c["data"]] if len(c["data"][0]) > 2 else None
    return c


def demo(out):
    way = km(vector(61, -165.5), vector(-41.05, 148.29))
    (out / "flight.csv").write_text("#title: One bird. Eleven days. | Not one stop.\n#count: 0 11 Day\n#total: 13560 km\n"
        f"#note: Line: shortest way, {number(way, [1])} km. The bird took a longer one, {number(13560, [1])} km.\n"
        "#source: Guinness World Records and USGS, bar-tailed godwit 234684, October 2022\nplace,lat,lon\nAlaska,61,-165.5\nTasmania,-41.05,148.29\n", encoding="utf-8")
    if abs(km(vector(0, 0), vector(0, 90)) - 10007.5) > 1 or abs(km(vector(51.5, 0), vector(40.7, -74)) - 5570) > 30:
        sys.exit("WRONG: distances on the globe are not right")
    x, y, z = view(vector(10, 20)) @ vector(10, 21)
    if not (x > 0 and abs(y) < .01 and z > .99):
        sys.exit("WRONG: east is not to the right")
    return out / "flight.csv"


def main():
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    f = demo(out) if sys.argv[1] == "demo" else Path(sys.argv[1])
    c = load(f)
    if len(sys.argv) == 5:
        return [picture(c, float(t)).save(out / f"{f.stem}-at-{float(t):.2f}.png") for t in sys.argv[4].split(",")]
    print("GOOD:", film(lambda t: picture(c, t), c["seconds"], 30, out, f.stem), "and", out / f"{f.stem}-sheet.png")


if __name__ == "__main__":
    main()
