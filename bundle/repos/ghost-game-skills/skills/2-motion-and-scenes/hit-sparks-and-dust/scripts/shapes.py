"""The shapes of the effects and the table of kinds: what each one means, how big it is, how long each picture stands. sparks.py makes the sheet from it.
A new kind: one row in KINDS, one branch in draw(). A new look: other colours in COLOURS."""
import math, random
from PIL import Image, ImageDraw

SS = 4
COLOURS = {  # what it means -> core, main, edge
    "you hit": ("#fffdf0", "#ffc83d", "#e8622a"), "you are hurt": ("#fff0f0", "#ff5a6b", "#a3123f"), "blocked": ("#f4fbff", "#8ecbff", "#3b6fc4"),
    "your blade": ("#ffffff", "#bff3ec", "#2fa8a4"), "ground": ("#e9dcc3", "#c4ae8c", "#86705a"), "force": ("#ffffff", "#ffe9b0", "#d99a3f")}
KINDS = {  # name -> meaning, size in body heights, steps for each picture (their number = the number of pictures), where its middle lies
    "spark_light": ("you hit", .50, [2, 2, 2, 3], "contact"), "spark_mid": ("you hit", .80, [2, 2, 3, 3, 3], "contact"),
    "spark_heavy": ("you hit", 1.20, [3, 2, 3, 3, 4, 4], "contact"), "slash": ("your blade", 1.30, [1, 2, 2, 2, 3], "contact"),
    "guard": ("blocked", .55, [2, 2, 3, 3], "contact"), "hurt": ("you are hurt", .85, [3, 2, 3, 3, 3], "body"),
    "gun_flash": ("you hit", .60, [1, 2, 2, 3], "muzzle"), "ring_air": ("force", 1.20, [2, 2, 2, 3, 3], "contact"),
    "ring_ground": ("force", 1.50, [2, 2, 2, 3, 3, 3], "feet"), "dust_step": ("ground", .40, [3, 3, 4, 4, 5], "feet"),
    "dust_land": ("ground", 1.30, [2, 3, 3, 4, 4, 5, 5], "feet")}


class Pic:
    """One picture. 1 = half of the size of the effect, middle at 0, 0, y down."""
    def __init__(self, cell, half):
        self.im = Image.new("RGBA", (cell * SS, cell * SS), (0, 0, 0, 0))
        self.d, self.m, self.k = ImageDraw.Draw(self.im), cell * SS / 2, half * SS

    def poly(self, pts, colour):
        self.d.polygon([(self.m + x * self.k, self.m + y * self.k) for x, y in pts], fill=colour)

    def disc(self, x, y, r, colour, flat=1.0):
        self.d.ellipse([self.m + (x - r) * self.k, self.m + (y - r * flat) * self.k, self.m + (x + r) * self.k, self.m + (y + r * flat) * self.k], fill=colour)

    def star(self, r, colour, points, turn=0, thin=.30, uneven=0, seed=1):
        rnd, pts = random.Random(seed), []
        for i in range(points * 2):
            a = turn + math.pi * i / points
            long = r * (1 - uneven * rnd.random()) if i % 2 == 0 else r * thin
            pts.append((math.cos(a) * long, math.sin(a) * long))
        self.poly(pts, colour)

    def shard(self, a, near, far, wide, colours, x=0, y=0, flat=1.0):
        """A splinter that flies out: thick in front, thin behind."""
        c, s = math.cos(a), math.sin(a)
        for colour, w, cut in ((colours[2], wide, 0), (colours[1], wide * .62, .04), (colours[0], wide * .30, .08)):
            n, f = near + cut * (far - near), far - cut * (far - near)
            mid = n + (f - n) * .68
            self.poly([(x + c * n, y + s * n * flat), (x + c * mid - s * w, y + (s * mid + c * w) * flat), (x + c * f, y + s * f * flat), (x + c * mid + s * w, y + (s * mid - c * w) * flat)], colour)

    def done(self, cell):
        a = self.im.convert("RGBa").resize((cell, cell), Image.BOX).convert("RGBA")   # RGBa: no dark seams at the edges
        return a


def ring(p, r, wide, c, flat):
    """Two half moons that touch: thicker below, so it is a wave and not a hoop."""
    n = 72
    for colour, w in ((c[2], wide), (c[1], wide * .66), (c[0], wide * .30)):
        turn = [2 * math.pi * i / n for i in range(n + 1)]
        w_at = lambda a: w * (.55 + .45 * math.sin(a))
        p.poly([(math.cos(a) * (r - (wide - w_at(a)) / 2), math.sin(a) * (r - (wide - w_at(a)) / 2) * flat) for a in turn]
               + [(math.cos(a) * (r - wide / 2 - w_at(a) / 2), math.sin(a) * (r - wide / 2 - w_at(a) / 2) * flat) for a in turn[::-1]], colour)


def puffs(p, list_, c):
    """Clouds: first all edges, then the bodies, then light on top. So they grow together to one shape."""
    for x, y, r in list_:
        p.disc(x, y, r + .045, c[2])
    for x, y, r in list_:
        p.disc(x, y, r, c[1])
    for x, y, r in list_:
        p.disc(x - r * .16, y - r * .26, r * .62, c[0])


def burst(p, u, c, n, seed, way=None, spread=math.pi, heavy=0.0):
    """Sparks: a full star, a star with splinters, splinters alone, dots. u: 0 to 1. way: they fly there, not all around."""
    rnd = random.Random(seed)
    if u < .45:
        r = (.98, .60)[u > .12] * (1 - .5 * max(0, u - .2))
        for colour, k, thin in ((c[2], 1, .36), (c[1], .84, .34), (c[0], .62, .40)):
            p.star(r * k, colour, 5 + int(heavy * 3), .35 + seed, thin, .42, seed)
    if u > .12:
        fly = 1 - (1 - u) ** 2.2
        for i in range(n):
            a = (way or 0) + (2 * spread * ((i + .5) / n - .5)) + rnd.uniform(-.24, .24)
            far = (.55 + .45 * fly) * rnd.uniform(.66, .99)
            long = (.52 * (1 - u) ** .8 + .06) * rnd.uniform(.8, 1.2)
            p.shard(a, far - long, far, (.115 + .02 * heavy) * (1 - u * .66), c)


def draw(name, i, cell, half):
    meaning, _, steps, _ = KINDS[name]
    c, p, n = COLOURS[meaning], Pic(cell, half), len(steps)
    u = i / (n - 1)
    if name.startswith("spark"):
        heavy = {"light": 0, "mid": .5, "heavy": 1}[name[6:]]
        burst(p, u, c, 6 + int(heavy * 5), 3, None, math.pi, heavy)
    elif name == "hurt":
        burst(p, u, c, 7, 8, None, math.pi, .3)
    elif name == "guard":                                 # flat like a pane: a tall lens, splinters only go back to the one who hit
        if u < .7:
            for colour, k in ((c[2], 1), (c[1], .72), (c[0], .40)):
                w = .26 * k * (1 - u)
                p.poly([(0, -.95 * (1 - u * .3)), (w, 0), (0, .95 * (1 - u * .3)), (-w, 0)], colour)
        if u > 0:
            for a in (-.75, -.25, .25, .75):
                p.shard(math.pi + a, .20 + .3 * u, .50 + .42 * u, .07 * (1.1 - u), c)
    elif name == "slash":
        a0, a1 = [(-2.6, -.5), (-2.75, .95), (-1.6, 1.05), (-.5, 1.12), (.35, 1.16)][i]
        wide = (.30, .46, .34, .20, .10)[i]
        for colour, k in ((c[2], 1), (c[1], .74), (c[0], .52)):
            pts = [a0 + (a1 - a0) * j / 40 for j in range(41)]
            w = [wide * k * math.sin(math.pi * min(1, (j / 40) ** 1.6)) ** .8 for j in range(41)]     # thick near its head, thin at its tail
            off = wide * (1 - k) * .55                           # the colour lies outside, where the edge of the blade was
            at = lambda a, r: (math.cos(a) * r * .97, math.sin(a) * r * .74)
            p.poly([at(a, .97 - off) for a in pts] + [at(a, .97 - off - v) for a, v in zip(pts[::-1], w[::-1])], colour)
        if i in (2, 3):
            p.shard(-1.9 + .5 * (i - 2), .62, .86, .035, c)
    elif name == "gun_flash":                             # its back end lies at the muzzle: the middle of the left side
        if i < 2:
            for colour, k in ((c[2], 1), (c[1], .74), (c[0], .46)):
                far = (.70, .98)[i]
                p.poly([(-.95, 0), (-.62, -.30 * k), (-.2, -.17 * k), (.10, -.42 * k * (1 - i * .4)), (.16, -.10 * k), (-.95 + (far + .95) * (.5 + k / 2), 0), (.16, .10 * k), (.10, .42 * k * (1 - i * .4)), (-.2, .17 * k), (-.62, .30 * k)], colour)
        else:
            for a in (-.38, 0, .34):
                p.shard(a, .55 + .3 * (i - 2), (.95 if i == 2 else 1.25) + .25 * (a == 0), .06, c, -.95)
            puffs(p, [(-.72 + .10 * (i - 2), -.05 - .10 * (i - 2), .17 - .09 * (i - 2)), (-.50 + .12 * (i - 2), -.12 - .1 * (i - 2), .12 - .07 * (i - 2))], ("#d9d6d2", "#a9a5a6", "#6c6a72"))
    elif name.startswith("ring"):
        fly = 1 - (1 - u) ** 2
        ring(p, .34 + .62 * fly, .26 * (1 - u) + .045, c, 1 if name == "ring_air" else .26)
    elif name == "dust_step":                             # kicked back, up a little, then smaller
        puffs(p, [(x - .60 * u * k, .55 - r * .6 - .60 * u * h, r * (1 - .80 * u)) for x, k, h, r in ((-.12, 1, .5, .38), (.16, .7, 1.05, .32), (.42, .5, .35, .24))], c)
    else:                                                 # dust_land: to both sides along the ground, never up into the picture of the hero
        out, list_ = 1 - (1 - u) ** 2.4, []
        for side in (-1, 1):
            for k, (far, r, up) in enumerate(((1, .20, .12), (.78, .17, .30), (.55, .15, .10), (.36, .12, .20))):
                size = r * (1 - u) ** .7 * (.7 if i == 0 else 1.05)
                list_.append((side * (.16 + .64 * out * far), .46 - size - up * out * .62, max(size, .012)))
        puffs(p, list_, c)
    return p.done(cell)
