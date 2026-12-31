#!/usr/bin/env python3
"""The example: bakes keeper.py and plays him on a small evening quay with water.
  python3 scripts/example_scene.py OUT        # example.gif, example.png (takes under a minute)
The water arc and the rings are NOT baked: the game draws them from the frame's "tip" point, and sits() says where."""
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake  # noqa: E402
import keeper  # noqa: E402
from paint import Canvas, noise, rgb, smooth  # noqa: E402
from sits import sits  # noqa: E402

W, H, S = 520, 300, 2                       # the scene, and how much larger effects are drawn before shrinking
GROUND, WATER, EDGE = 236, 262, 318         # the quay's top, the water line, where the quay ends
SURFACES = [(0, EDGE, GROUND, "stone"), (EDGE, W, WATER, "water")]
SQUASH = 0.2                                # ring height / width: how flat the view sees the floor
HEIGHT = 150                                # the keeper on screen


def background():
    """Painted by code: evening sky, a far bank, the quay's stones, the water with the bank in it."""
    y, x = np.mgrid[0:H, 0:W].astype(float)
    stroke = noise(x / 38 + noise(x / 60, y / 40) * 2, y / 6) - 0.5
    t = np.clip(y / GROUND + stroke * 0.10, 0, 1)
    stops = [0.0, 0.45, 0.75, 1.0]
    cols = np.array([rgb("#263263"), rgb("#57508a"), rgb("#c3728a"), rgb("#f2b27a")])
    img = np.stack([np.interp(t, stops, cols[:, i]) for i in range(3)], -1)

    def bank(base, amp, seed, colour):
        top = base - amp * (noise(x / 46 + seed, y * 0 + seed) * 0.7 + noise(x / 13, y * 0 + seed + 5) * 0.3)
        m = smooth(-1, 1, y - top)[..., None]
        c = rgb(colour) * (1 + 0.22 * (noise(x / 9 + seed, y / 22) - 0.5))[..., None]
        return img * (1 - m) + c * m

    img = bank(225, 62, 2, "#6b5688")
    img = bank(252, 46, 9, "#3d3a68")
    pic = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(pic)
    rnd = np.random.default_rng(3)
    for hx, hw, hh in ((22, 46, 48), (78, 34, 34), (400, 52, 44), (462, 40, 58)):          # far houses with lit windows
        base = 232
        d.polygon([(hx, base), (hx, base - hh), (hx + hw / 2, base - hh - 20), (hx + hw, base - hh), (hx + hw, base)], fill=(52, 48, 86))
        d.line([(hx - 2, base - hh + 1), (hx + hw / 2, base - hh - 20)], fill=(120, 92, 130), width=2)
        for k in range(3):
            wx, wy = hx + 7 + rnd.integers(0, hw - 18), base - hh + 6 + k * 13
            d.rectangle([wx, wy, wx + 4, wy + 6], fill=(255, 196, 110))
    img = np.asarray(pic.filter(ImageFilter.GaussianBlur(0.6))).astype(float) / 255
    # water: the picture above, upside down, pushed about by small waves, darker the nearer
    depth = np.clip(y - WATER, 0, H)
    sy = np.clip((WATER - depth * 2.2 + np.sin(y * 1.9 + x * 0.05) * 2).astype(int), 0, H - 1)
    sx = np.clip((x + np.sin(y * 0.9) * (1 + depth * 0.14) + (noise(x / 20, y / 3) - 0.5) * 7).astype(int), 0, W - 1)
    water = img[sy, sx] * np.array([0.50, 0.62, 0.78]) + np.array([0.02, 0.06, 0.09])
    dash = smooth(0.70, 0.82, noise(x / 17, y / 2.2))[..., None]
    water += dash * np.array([0.16, 0.18, 0.24]) * (1 - depth / 60)[..., None].clip(0, 1)
    img = np.where((y >= WATER)[..., None], water, img)
    # the quay: stones painted with the same brush as the figure
    c = Canvas(W * S, H * S, (0, 0), S)
    c.line, c.brush = 1.1, 0.4
    img_q = c.cloth([(-9, GROUND + 8), (EDGE, GROUND + 8), (EDGE - 6, H + 9), (-9, H + 9)], (150, GROUND - 60), (150, H + 30))
    c.paint(img_q, rgb("#4b4663"), flat=1.0, seed=3, stroke=(30, 7))
    for row, (top, tall) in enumerate(((GROUND + 10, 17), (GROUND + 29, 18), (GROUND + 49, 20))):
        px = -20.0 - row * 17
        while px < EDGE - 8:
            wide = 34 + rnd.random() * 26
            r = min(px + wide, EDGE - 5 - row * 2)
            stone = c.cloth([(px + 2, top + 1), (r - 2, top), (r - 1, top + tall - 3), (r - 5, top + tall), (px + 3, top + tall - 1)],
                            (px + wide / 2, top - 14), (px + wide / 2, top + tall + 10))
            c.paint(stone, rgb("#6c6280") * (0.88 + rnd.random() * 0.24), flat=0.92, seed=int(px) % 97, stroke=(16, 4))
            px += wide
    cap = c.cloth([(-9, GROUND), (EDGE + 1, GROUND), (EDGE + 2, GROUND + 9), (-9, GROUND + 10)], (150, GROUND - 6), (150, GROUND + 20))
    c.paint(cap, rgb("#9d8b93"), flat=1.0, seed=8, stroke=(24, 3))
    small = c.img.reshape(H, S, W, S, 4).mean((1, 3))
    return img * (1 - small[..., 3:]) + small[..., :3]


class Water:
    """One thrown ladle of water: a falling sheet from the tip, drops with their own floor, rings where they land."""
    G = 0.34

    def __init__(self):
        self.drops, self.rings, self.sheets, self.foam = [], [], [], []
        self.tip = None                    # where the ladle is now: the fresh sheet hangs on it

    def throw(self, x, y, vx, vy):
        rnd = np.random.default_rng(int(x * 7 + y * 3))
        self.sheets.append(dict(p=(x, y), v=(vx, vy), age=0))
        for i in range(34):
            k, spread = rnd.random(), rnd.normal()
            self.drops.append(dict(x=x, y=y, vx=vx * (0.72 + 0.34 * k), vy=vy * (0.8 + 0.3 * k) + spread * 0.45,
                                   wait=int(rnd.random() * 7), r=0.8 + 1.5 * rnd.random() ** 2))

    def step(self):
        for r in self.rings:
            r["age"] += 1
        self.rings = [r for r in self.rings if r["age"] < 55]
        for s in self.sheets:
            s["age"] += 1
        self.sheets = [s for s in self.sheets if s["age"] < 40]
        for f in self.foam:
            f["age"] += 1
        self.foam = [f for f in self.foam if f["age"] < 16]
        left, crown = [], []
        for d in self.drops:
            if d["wait"] > 0:
                d["wait"] -= 1
                left.append(d)
                continue
            d["vy"] += self.G
            floor = sits(SURFACES, d["x"], d["y"])[1]          # ask from where it WAS: a fast drop can jump past a floor
            d["x"] += d["vx"]
            d["y"] += d["vy"]
            if floor is None or d["y"] < floor:
                if d["y"] < H:
                    left.append(d)
            elif sits(SURFACES, d["x"], floor)[0] == "ring":
                if len(self.rings) < 9 and all(abs(d["x"] - r["x"]) > 9 or r["age"] > 8 for r in self.rings):
                    self.rings.append(dict(x=d["x"], y=floor, age=0, big=d["r"]))
                if not d.get("crown") and not self.foam:       # the hit itself: a crown of water thrown UP, and foam
                    rnd = np.random.default_rng(int(d["x"]))
                    self.foam.append(dict(x=d["x"], y=floor, age=0))
                    crown = [dict(x=d["x"] + rnd.uniform(-7, 7), y=floor - 1, vx=rnd.uniform(-1.5, 1.7),
                                  vy=-rnd.uniform(1.8, 3.8), wait=0, r=rnd.uniform(1.0, 2.2), crown=True) for _ in range(16)]
        self.drops = left + crown

    def curve(self, s):
        """The sheet of water as points: its head runs ahead, its tail leaves the ladle later. It ends ON the surface."""
        pts = []
        for i in range(60):
            t = max(0.0, s["age"] - 13) + i * (s["age"] - max(0.0, s["age"] - 13)) / 59
            x, y = s["p"][0] + s["v"][0] * t, s["p"][1] + s["v"][1] * t + self.G * t * t / 2
            floor = sits(SURFACES, x, pts[-1][1] if pts else s["p"][1])[1]
            if floor is not None and y >= floor:
                pts.append((x, floor))
                break
            pts.append((x, y))
        return pts

    def draw(self, over):
        """over: an RGBA layer S times the scene's size."""
        d = ImageDraw.Draw(over)

        def line(pts, colour, width):
            d.line([(x * S, y * S) for x, y in pts], fill=colour, width=max(1, int(width * S)), joint="curve")

        for r in self.rings:
            fade = min(1.0, 1.5 * (1 - r["age"] / 55))
            for k, strength in ((1.0, 1.0), (0.58, 0.8)):
                rx = (7 + r["age"] * 0.85) * k * (0.8 + r["big"] * 0.2)
                ry = rx * SQUASH
                box = [(r["x"] - rx) * S, (r["y"] - ry) * S, (r["x"] + rx) * S, (r["y"] + ry) * S]
                if box[2] - box[0] > 4:
                    d.ellipse(box, outline=(214, 242, 255, int(250 * fade * strength)), width=S + 1)     # one width all round
        for f in self.foam:
            rx = 8 + f["age"] * 1.3
            d.ellipse([(f["x"] - rx) * S, (f["y"] - rx * SQUASH) * S, (f["x"] + rx) * S, (f["y"] + rx * SQUASH) * S],
                      fill=(226, 246, 255, int(230 * (1 - f["age"] / 16))))
        for s in self.sheets:
            pts = self.curve(s)
            if s["age"] < 9 and self.tip and math.dist(self.tip, pts[0]) < 24:
                pts = [self.tip] + pts
            if len(pts) < 3:
                continue
            fade = int(255 * min(1.0, (40 - s["age"]) / 16))
            n = len(pts)
            for wide, colour in ((11.0, (64, 120, 176)), (7.5, (122, 188, 232)), (2.6, (236, 250, 255))):
                for i in range(n - 1):
                    taper = 0.30 + 0.70 * (i / n) ** 0.6
                    off = -1.8 if wide < 3 else 0.0
                    line([(pts[i][0], pts[i][1] + off), (pts[i + 1][0], pts[i + 1][1] + off)], (*colour, fade), wide * taper)
        for p in self.drops:
            if p["wait"] <= 0:
                x, y, r = p["x"] * S, p["y"] * S, p["r"] * S
                line([(p["x"] - p["vx"] * 0.6, p["y"] - p["vy"] * 0.6), (p["x"], p["y"])], (110, 170, 222, 230), p["r"])
                d.ellipse([x - r * 0.7, y - r * 0.7, x + r * 0.7, y + r * 0.7], fill=(214, 240, 255, 255))


def shadow(img, x, y, wide, dark):
    """A soft oval ON the floor, cut where the floor ends."""
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.hypot((xx - x) / wide, (yy - y) / (wide * 0.16)), 0, 1) ** 0.8 * dark
    a[:, EDGE:] = 0
    return img * (1 - a[..., None]) + np.array([0.05, 0.03, 0.10]) * a[..., None]


def compose(back, frames, foot, clip, i, x, face, water):
    img = shadow(shadow(back, x - 5, GROUND + 2, 46, 0.45), x, GROUND + 2, 26, 0.6)
    pic = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
    f = Image.fromarray(frames[clip][i])
    fx = foot[0]
    if face < 0:
        f, fx = f.transpose(Image.FLIP_LEFT_RIGHT), f.width - foot[0]
    pic.paste(f, (int(round(x)) - fx, GROUND + 1 - foot[1]), f)
    over = Image.new("RGBA", (W * S, H * S))
    water.draw(over)
    pic.alpha_composite(over.resize((W, H), Image.LANCZOS))
    return pic.convert("RGB")


def load(folder):
    data = bake.bake(keeper, folder, HEIGHT)
    frames = {n: [np.array(Image.open(os.path.join(folder, "frames", f"{n}_{i:02d}.png"))) for i in range(len(c["ticks"]))]
              for n, c in data["clips"].items()}
    return data, frames


def at_tick(clip, t):
    for i, n in enumerate(clip["ticks"]):
        t -= n
        if t < 0:
            return i
    return len(clip["ticks"]) - 1


def play(data, frames):
    """-> pictures, one every 3 ticks: stand, walk out, one blow, stand, turn, walk back. The last meets the first."""
    back, foot, clips = background(), data["feet"], data["clips"]
    water, x, face, out = Water(), 46.0, 1, []
    walk = clips["walk"]
    steps = 2 * sum(walk["ticks"])
    far = x + steps * walk["travel"]
    for clip, ticks, turn in (("idle", 54, 1), ("walk", steps, 1), ("idle", 18, 1), ("blow", sum(clips["blow"]["ticks"]), 1),
                              ("idle", 66, 1), ("walk", steps, -1)):
        face, gone = turn, 0.0
        for t in range(ticks):
            if clip == "walk":
                x += walk["travel"] * face
                gone += walk["travel"]
                i = int(gone / (walk["cycle"] / len(walk["ticks"]))) % len(walk["ticks"])   # by distance: no skating
            else:
                i = at_tick(clips[clip], t % sum(clips[clip]["ticks"]))
            if clip == "blow" and i == clips["blow"]["hit"][1] and at_tick(clips[clip], t - 1) != i:
                tip = clips["blow"]["points"][i]["tip"]
                water.throw(x + tip[0] * face, GROUND + tip[1], 3.2 * face, 0.5)
            tip = clips[clip]["points"][i]["tip"]
            water.tip = (x + tip[0] * face, GROUND + tip[1]) if clip == "blow" else None
            water.step()
            if (len(out) == 0 and t == 0) or t % 3 == 0:
                out.append((compose(back, frames, foot, clip, i, x, face, water), clip, i))
    assert abs(x - (far - steps * walk["travel"])) < 1
    return out


def still(data, frames, ticks_after, wrong=False):
    back, foot, clips = background(), data["feet"], data["clips"]
    x, i = 236.0, clips["blow"]["hit"][1]
    tip = clips["blow"]["points"][i]["tip"]
    water = Water()
    water.throw(x + tip[0], GROUND + tip[1], 3.2, 0.5)
    after = clips["blow"]["points"][i + 1]["tip"]
    water.tip = (x + after[0], GROUND + after[1])
    for _ in range(ticks_after):
        water.step()
    if wrong:     # the fault: rings centred on the end of the arc wherever that end happens to be, and as tall as wide is round
        end = water.curve(water.sheets[0])[-1]
        water.rings = [dict(x=end[0], y=end[1], age=a, big=1.5) for a in (10, 26, 44)]
        water.rings[1]["y"] -= 17
        water.rings[2]["y"] -= 30
    return compose(back, frames, foot, "blow", clips["blow"]["hit"][1] + 1, x, 1, water)


def stills(out):
    with tempfile.TemporaryDirectory() as tmp:
        data, frames = load(tmp)
    for name, wrong, t in (("wrong", True, 17), ("right", False, 27)):
        pic = still(data, frames, t, wrong)
        d = ImageDraw.Draw(pic)
        d.rectangle([6, 6, 62, 22], fill=(150, 40, 40) if wrong else (30, 110, 70))
        d.text((12, 8), name.upper(), fill=(255, 255, 255))
        pic.resize((W * 2, H * 2), Image.LANCZOS).save(os.path.join(out, name + ".png"))
    print(f"{out}: wrong.png right.png")


def main(out):
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        data, frames = load(tmp)
    film = play(data, frames)
    pics = [p for p, _, _ in film]
    splash = [n for n, (_, clip, _) in enumerate(film) if clip == "blow"][-1]        # the water's colours too
    sample = Image.new("RGB", (W, H * 6), (60, 60, 100))
    for k, n in enumerate((3, splash - 4, splash + 6)):
        sample.paste(pics[n], (0, k * H))
    body = pics[3].crop((0, 60, 100, 242))                     # the figure several times: its few pixels get their own colours
    for k in range(10):
        sample.paste(body.resize((200, 364)), (k % 2 * 200 + (k // 4) * 100, H * 3 + (k // 2 % 2) * 360))
    pal = sample.quantize(160, Image.MEDIANCUT)
    q = [p.quantize(palette=pal, dither=Image.NONE) for p in pics]
    q[0].save(os.path.join(out, "example.gif"), save_all=True, append_images=q[1:], duration=50, loop=0, optimize=True)
    # one picture: the splash, and under it the clips as they were baked
    top = still(data, frames, 28)
    w, h = frames["idle"][0].shape[1], frames["idle"][0].shape[0]
    pick = [("idle", 0), ("walk", 0), ("walk", 3), ("blow", 2), ("blow", 4), ("blow", 6)]
    strip = Image.new("RGB", (W * 2, H * 2 + h + 8), (38, 40, 62))
    strip.paste(top.resize((W * 2, H * 2), Image.LANCZOS), (0, 0))
    x = 0
    for n, i in pick:
        f = Image.fromarray(frames[n][i])
        box = f.getchannel("A").getbbox()
        cut = f.crop((box[0], 0, box[2], h))
        strip.paste(cut, (x + 4, H * 2 + 4), cut)
        x += cut.width + 8
    strip.save(os.path.join(out, "example.png"))
    with open(os.path.join(out, "example.gif"), "rb") as f:
        print(f"{out}: example.gif ({len(f.read()) // 1024} KB, {len(pics)} pictures), example.png")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
