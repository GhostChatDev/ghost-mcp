#!/usr/bin/env python3
"""Pixel art from shapes: ramps with hue shift, light from one side, dither, seams, outline. Needs numpy and Pillow.
  python3 scripts/pixel_art.py demo OUT_FOLDER          ramps.png and shapes.png, and checks itself
  python3 scripts/pixel_art.py ramp "#c8553d" [5]       prints one ramp, dark to light

As a library (hero_icons_effects.py beside this file is a whole example):
  c = Canvas(48, 56)
  c.paint(c.limb((20, 30), (22, 44), 4, 3), ramp("#3f6eb5"))      # later parts lie in front of earlier ones
  c.finish().save("leg.png")
Pixel x, y covers the square from x to x + 1: a limb 4 px thick around x = 20 has its middle line on the edge between two pixels.
"""
import math, os, re, sys

import numpy as np
from PIL import Image

LIGHT = (-0.55, -0.70, 0.46)                 # where the light comes from: left, above, a bit in front. One for the whole game.
STEPS = (0.16, 0.40, 0.68, 0.90)             # how much light a pixel needs for tone 1, 2, 3, 4
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


# ---- colour ----------------------------------------------------------------------------------------------------------
def to_oklch(hexa):
    """'#rrggbb' -> lightness 0..1, strength 0..0.3, hue in degrees, in a space where equal steps look equal."""
    r, g, b = [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
               for v in (int(hexa.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))]
    l = (0.4122 * r + 0.5363 * g + 0.0514 * b) ** (1 / 3)
    m = (0.2119 * r + 0.6807 * g + 0.1074 * b) ** (1 / 3)
    s = (0.0883 * r + 0.2817 * g + 0.6300 * b) ** (1 / 3)
    a, k = 1.9780 * l - 2.4286 * m + 0.4506 * s, 0.0259 * l + 0.7828 * m - 0.8087 * s
    return 0.2105 * l + 0.7936 * m - 0.0041 * s, math.hypot(a, k), math.degrees(math.atan2(k, a)) % 360


def from_oklch(light, strength, hue):
    """Back to (r, g, b) in 0..255. A colour no screen can show gets weaker until one can."""
    for _ in range(40):
        a, k = strength * math.cos(math.radians(hue)), strength * math.sin(math.radians(hue))
        l, m, s = (light + 0.3963 * a + 0.2158 * k) ** 3, (light - 0.1056 * a - 0.0639 * k) ** 3, (light - 0.0895 * a - 1.2915 * k) ** 3
        rgb = (4.0767 * l - 3.3077 * m + 0.2310 * s, -1.2684 * l + 2.6098 * m - 0.3413 * s, -0.0042 * l - 0.7034 * m + 1.7076 * s)
        if all(-0.002 <= v <= 1.002 for v in rgb):
            break
        strength *= 0.94
    rgb = [min(max(v, 0), 1) for v in rgb]
    return tuple(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)) for v in rgb)


def ramp(hexa, tones=5, cool=285, warm=95, turn=26, dark=0.27, bright=0.17):
    """The colour in the middle, darker tones that lean to blue violet, lighter ones that lean to yellow.
    First comes one extra tone, the line colour. So ramp(...)[0] is the outline and [1] to [5] are the shading."""
    light, strength, hue = to_oklch(hexa)
    out = []
    for i in range(-1, tones):
        t = (i - (tones - 1) / 2) / ((tones - 1) / 2)                      # -1 the shadow .. 0 the colour .. 1 the light
        goal = cool if t < 0 else warm
        way = (goal - hue + 180) % 360 - 180                               # the short way round the colour wheel
        h = hue + math.copysign(min(abs(way), turn * abs(t)), way)
        l = light + (t * min(dark, light * 0.5) if t < 0 else t * min(bright, (0.985 - light) * 0.8))
        out.append(from_oklch(max(l, 0.13), strength * (1 - 0.22 * abs(t) if t > 0 else 1 - 0.12 * abs(t)), h))
    return out


# ---- shapes: each gives (which pixels, how the surface looks there: right, down, to the eye) --------------------------
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.x, self.y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        self.tone, self.part = np.zeros((h, w), int), np.full((h, w), -1)  # part: which paint call this pixel belongs to
        self.ramps, self.seam = [], []

    def limb(self, a, b, ra, rb=None):
        """A sausage from a to b with radius ra at a and rb at b: arms, legs, handles, tails."""
        rb = ra if rb is None else rb
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((self.x - a[0]) * dx + (self.y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        r = ra + (rb - ra) * t
        nx, ny = (self.x - a[0] - t * dx) / r, (self.y - a[1] - t * dy) / r
        return self._round(nx, ny)

    def ball(self, middle, rx, ry=None):
        return self._round((self.x - middle[0]) / rx, (self.y - middle[1]) / (ry or rx))

    def _round(self, nx, ny):
        far = nx * nx + ny * ny
        return far <= 1.0, nx, ny, np.sqrt(np.clip(1 - far, 0, 1))

    def poly(self, points, edge=3.0):
        """Any outline, flat in the middle and rounded over `edge` pixels at the rim: coats, blades, hats, boxes."""
        inside = np.zeros((self.h, self.w), bool)
        best, nx, ny = np.full((self.h, self.w), 1e9), np.zeros((self.h, self.w)), np.zeros((self.h, self.w))
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            inside ^= ((ay > self.y) != (by > self.y)) & (self.x < (bx - ax) * (self.y - ay) / ((by - ay) or 1e-9) + ax)
            t = np.clip(((self.x - ax) * (bx - ax) + (self.y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9), 0, 1)
            ox, oy = ax + t * (bx - ax) - self.x, ay + t * (by - ay) - self.y
            d = np.hypot(ox, oy)
            near = d < best
            best = np.where(near, d, best)
            nx, ny = np.where(near, ox / np.maximum(d, 1e-6), nx), np.where(near, oy / np.maximum(d, 1e-6), ny)
        lean = np.clip(1 - best / max(edge, 1e-6), 0, 0.95)
        return inside, nx * lean, ny * lean, np.sqrt(1 - lean * lean)

    def paint(self, shape, colours, dither=0.0, lift=0.0, seam=1, only=None, light=LIGHT):
        """Shades a shape and lays it in front. dither 0 = clean steps, 0.12 = rough (stone, cloth, glow). lift: lighter or darker as
        a whole. seam: how many tones the thing behind gets darker along the edge. only: a part number, to paint inside that part."""
        mask, nx, ny, nz = shape
        mask = mask if only is None else mask & (self.part == only)
        lit = 0.52 + 0.56 * (nx * light[0] + ny * light[1] + nz * light[2] - 0.3) + lift
        if dither:
            lit = lit + BAYER[self.y.astype(int) % 4, self.x.astype(int) % 4] * dither * 2
        tone = 1 + sum((lit > s).astype(int) for s in STEPS)
        if not dither:
            tone = calm(tone, mask)
        self.tone = np.where(mask, np.minimum(tone, len(colours) - 1), self.tone)
        self.part = np.where(mask, len(self.ramps), self.part)
        self.ramps, self.seam = self.ramps + [colours], self.seam + [seam]
        return len(self.ramps) - 1

    def dots(self, points, colours, tone):
        """Single pixels by hand: eyes, sparkle, stitches. They cost nothing and make the face."""
        for x, y in points:
            if 0 <= x < self.w and 0 <= y < self.h:
                self.tone[int(y), int(x)], self.part[int(y), int(x)] = tone, len(self.ramps)
        self.ramps.append(colours)
        self.seam.append(0)

    def finish(self, outline="soft"):
        """outline: 'soft' = each pixel takes the line colour of the part beside it, and one tone lighter where the light comes from;
        'black' = the same nearly black line everywhere; None = no line."""
        tone, solid = self.tone.copy(), self.part >= 0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):                  # a seam: what is behind gets darker beside what is in front
            other = moved(self.part, dy, dx, -1)
            deep = np.array(self.seam + [0])[other]
            tone = np.where(solid & (other > self.part) & (deep > 0), np.maximum(self.tone - deep, 1), tone)
        img = np.zeros((self.h, self.w, 4), np.uint8)
        for i, colours in enumerate(self.ramps):
            here = self.part == i
            img[here, :3], img[here, 3] = np.array(colours)[tone[here]], 255
        if outline:
            lit = moved(solid, 1, 1, False)                                # the figure lies below right of it: the light side
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                other = moved(self.part, dy, dx, -1)
                for i, colours in enumerate(self.ramps):
                    for side in (True, False):
                        colour = (21, 18, 32) if outline == "black" else colours[1 if side and len(colours) > 3 else 0]
                        img[~solid & (other == i) & (lit == side)] = (*colour, 255)
        see = img[..., 3] == 0                                             # one see-through pixel shut in on four sides looks like dirt
        img[see & ~np.any([moved(see, *d, True) for d in ((0, 1), (0, -1), (1, 0), (-1, 0))], 0)] = (*self.ramps[0][0], 255)
        return Image.fromarray(img)


def moved(a, dy, dx, fill):
    """The neighbour's value: moved(a, 0, 1, fill)[y, x] is a[y, x + 1]."""
    h, w = a.shape
    return np.pad(a, 1, constant_values=fill)[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]


def calm(tone, mask):
    """No single pixel alone in its tone inside a shape: it takes the tone of most of its neighbours."""
    for _ in range(2):
        beside = np.stack([np.where(moved(mask, *d, False), moved(tone, *d, 0), 0) for d in ((0, 1), (0, -1), (1, 0), (-1, 0))])
        alone = mask & ~(beside == tone).any(0) & (beside > 0).any(0)
        tone = np.where(alone, np.sort(beside, 0)[2], tone)
    return tone


def lonely(img):
    """How many pixels inside the figure (not in its outline) have no neighbour of 8 in their own colour: noise. Eyes and seams count
    too, so a few per hundred are fine."""
    a = np.asarray(img).astype(int)
    v = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    v = np.where(a[..., 3] > 0, v, -1)
    same = sum(moved(v, dy, dx, -2) == v for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    inside = np.min([moved(v, dy, dx, -1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0) >= 0
    return int(((same == 0) & inside).sum())


def fewer(images, most, keep=()):
    """The same pictures with at most `most` colours together: again and again the two that look most alike become one.
    keep: colours that stay as they are; put the skin here, or face and coat run into each other."""
    used = {}
    for a in map(np.asarray, images):
        for c, n in zip(*np.unique(a[a[..., 3] > 0][:, :3], axis=0, return_counts=True)):
            used[tuple(int(v) for v in c)] = used.get(tuple(int(v) for v in c), 0) + int(n)
    keys = list(used)
    lch = np.array([to_oklch("#%02x%02x%02x" % k) for k in keys])
    place = np.c_[lch[:, 0], lch[:, 1] * np.cos(np.radians(lch[:, 2])), lch[:, 1] * np.sin(np.radians(lch[:, 2]))]
    apart = np.hypot(np.hypot(*(place[:, None, :2] - place[None, :, :2]).transpose(2, 0, 1)), place[:, None, 2] - place[None, :, 2])
    np.fill_diagonal(apart, 9)
    kept, goes = np.array([k in keep for k in keys]), list(range(len(keys)))
    apart[kept, :] = apart[:, kept] = 9
    for _ in range(len(keys) - most):
        i, j = np.unravel_index(np.argmin(apart), apart.shape)
        i, j = (i, j) if used[keys[i]] >= used[keys[j]] else (j, i)        # the rarer one gives way
        goes, used[keys[i]] = [i if g == j else g for g in goes], used[keys[i]] + used[keys[j]]
        apart[j, :] = apart[:, j] = 9
    out = [np.array(im) for im in images]
    for k, g in zip(keys, goes):
        for a, im in zip(out, images):
            a[(np.asarray(im)[..., :3] == k).all(-1) & (a[..., 3] > 0), :3] = keys[g]
    return [Image.fromarray(a) for a in out]


def board(pictures, columns, scale, back=(58, 62, 78), gap=2):
    """Pictures of one size beside each other, enlarged by a whole number, on a quiet ground."""
    w, h = max(p.width for p in pictures) + gap, max(p.height for p in pictures) + gap
    rows = -(-len(pictures) // columns)
    out = Image.new("RGBA", (columns * w + gap, rows * h + gap), (*back, 255))
    for i, p in enumerate(pictures):
        out.alpha_composite(p.convert("RGBA"), (gap + i % columns * w, gap + i // columns * h))
    return out.resize((out.width * scale, out.height * scale), Image.NEAREST)


def demo(out):
    os.makedirs(out, exist_ok=True)
    names = ["#c8553d", "#d99a3e", "#5f9e4c", "#3f8f9f", "#4a63b8", "#9a5bb0", "#9b7a5a", "#8b93a3", "#e2b08f"]
    chips = []
    for h in names:
        chip = Image.new("RGBA", (6 * 10, 10))
        for i, c in enumerate(ramp(h)):
            chip.paste((*c, 255), (i * 10, 0, i * 10 + 10, 10))
        chips.append(chip)
    board(chips, 1, 8).save(os.path.join(out, "ramps.png"))
    shapes, faults = [], []
    for outline in ("soft", "black", None):
        for dither in (0, 0.12):
            c = Canvas(64, 26)
            c.paint(c.ball((13, 13), 10), ramp(names[0]), dither)
            c.paint(c.limb((30, 6), (36, 20), 5, 3), ramp(names[3]), dither)
            c.paint(c.poly([(44, 4), (60, 6), (59, 21), (45, 22)], 4), ramp(names[7]), dither)
            shapes.append(c.finish(outline))
            if not dither and lonely(shapes[-1]) > 2:
                faults.append(f"lonely pixels with outline {outline}")
    board(shapes, 2, 7).save(os.path.join(out, "shapes.png"))
    for h in names:
        lights = [to_oklch("#%02x%02x%02x" % c)[0] for c in ramp(h)]
        if any(b - a < 0.03 for a, b in zip(lights, lights[1:])):
            faults.append(f"ramp {h}: two tones look the same {[round(v, 2) for v in lights]}")
    print("\n".join(faults) or f"OK: {len(names)} ramps with 6 clearly different tones, 6 boards; look at ramps.png and shapes.png in {out}")
    return 1 if faults else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["ramp"] and len(sys.argv) > 2:
        if not re.fullmatch("#?[0-9a-fA-F]{6}", sys.argv[2]) or not re.fullmatch("[3-9]?", "".join(sys.argv[3:])):
            sys.exit(f"{' '.join(sys.argv[2:])}: a colour is written like \"#c8553d\" (with the quotes), the number of tones 3 to 9")
        print(" ".join("#%02x%02x%02x" % c for c in ramp(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5)))
    elif sys.argv[1:2] == ["demo"] and len(sys.argv) == 3:
        sys.exit(demo(sys.argv[2]))
    else:
        sys.exit(__doc__)
