"""The flat paint of one piece: base colour, painted folds, face, brush strokes, sewn details.
It is painted ONCE, on the standing figure, on the piece's own grid (rows along, columns around), so it moves with it."""
import numpy as np

S = 640          # paint texels per figure height (times the piece's own density)

# stuff: half length, half width of a stroke (in figure heights), how much strokes differ, shine
STUFF = {"skin": (.022, .0065, .032, .2), "face": (.018, .0060, .024, .2), "hair": (.060, .0040, .18, .5),
         "cloth": (.052, .0085, .100, 0), "wool": (.040, .0080, .120, 0), "leather": (.034, .0070, .110, .45),
         "metal": (.030, .0060, .10, 1.0), "wood": (.055, .0042, .12, .2), "crust": (.024, .0080, .10, .15),
         "glow": (.012, .0060, .05, 0)}
PASSES = ((1.35, 1.6, .85), (.85, 1.2, .80), (.6, .45, .75))     # size factor, cover, strength
INK = np.array([.10, .06, .09])
from body import HEAD


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def soft(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(c, to, k):
    return c + (to - c) * np.clip(k, 0, 1)[..., None]


def shade(c):                       # cooler and darker, never grey
    return c * np.array([.52, .47, .62]) + np.array([.012, .006, .040])


def bright(c):                      # warm
    return 1 - (1 - c) * np.array([.62, .68, .80])


def noise(P, size, seed):
    """Sum of five waves in random directions, about -1..1, fixed to the 3D place (so no seams)."""
    rng = np.random.default_rng(seed)
    out = 0
    for _ in range(5):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        out = out + np.sin((P @ d) * (2 * np.pi / size) * rng.uniform(.7, 1.4) + rng.uniform(0, 7))
    return out / 2.6


class Flat:
    """rows = along the piece (0 at the start), columns = around it."""
    def __init__(self, part):
        g = part.grid
        n, m, _ = g.shape
        along = np.linalg.norm(np.diff(g, axis=0), axis=2).sum(0).mean()
        ring = np.concatenate([g, g[:, :1]], 1) if part.closed else g
        circ = np.linalg.norm(np.diff(ring, axis=1), axis=2).sum(1)
        k = S * part.dens
        self.along, self.circ, self.k = along, circ.mean(), k
        self.nu = max(6, int(along * k) + 2)
        self.nv = max(8, int(np.percentile(circ, 85) * k) + 2)
        i = np.linspace(0, n - 1, self.nu)
        j = np.arange(self.nv) / (self.nv if part.closed else self.nv - 1) * (m if part.closed else m - 1)
        i0 = np.minimum(i.astype(int), n - 2); fi = (i - i0)[:, None, None]
        j0 = j.astype(int) if part.closed else np.minimum(j.astype(int), m - 2); fj = (j - j0)[None, :, None]
        a, b = g[i0], g[i0 + 1]
        j1 = (j0 + 1) % m
        self.P = ((a[:, j0 % m] * (1 - fj) + a[:, j1] * fj) * (1 - fi) + (b[:, j0 % m] * (1 - fj) + b[:, j1] * fj) * fi)
        self.t = np.linspace(0, 1, self.nu)[:, None] * np.ones((1, self.nv))          # 0..1 along
        self.a = np.ones((self.nu, 1)) * (j / (m if part.closed else m - 1))[None]    # 0..1 around
        self.closed = part.closed
        self.col = np.zeros((self.nu, self.nv, 3))
        self.height = np.full((self.nu, self.nv), .5)
        self.hair = np.zeros((self.nu, self.nv), bool)


HAIRLINE = ((0, 25, 48, 62, 78, 95, 115, 180), (29, 28, 26, 14, 3, 1, -26, -38))


def base(f, part, r, head):
    """Stuff colour, its patches, painted folds; on the head also hairline and face."""
    seed = r["seed"]["seed"]
    g = part.group
    colour = {"skin": r["skin"], "trousers": r["trousers"], "coat": r["coat"], "shirt": r["shirt"],
              "skirt": r["skirt"], "apron": r["apron"], "boots": r["boots"], "belt": r["belt"],
              "scarf": r["scarf"], "hair": r["hair"], "hat": r["hat"]}.get(g)
    hexa = (colour or {}).get("colour") or {"band": "#c9963f", "thing": "#8a5d36", "lamp": "#ffd77a",
                                            "lamp_iron": "#b0843c", "bread": "#c98a43"}.get(g, "#888888")
    if g == "band":
        hexa = r["hat"].get("band", hexa)
    c = np.ones((f.nu, f.nv, 3)) * rgb(hexa)
    P, st = f.P, part.stuff
    if st in ("cloth", "wool", "leather"):
        c = mix(c, bright(c), .28 * soft(noise(P, .15, seed + 1), .2, .7))
        c = mix(c, shade(c), .18 * soft(noise(P, .09, seed + 2), .3, .7))
    if st in ("cloth", "wool"):
        if part.name in ("skirt", "tails", "apron"):                      # long hanging folds, growing downwards
            k = f.a * 2 * np.pi * (8 if part.name != "apron" else 3) + .9 * np.sin(4 * f.t + 21 * f.a)
            grow = soft(f.t, .06, .55)
            k = k + 2.2 * f.t * np.sin(f.a * 11 + 1.0)                    # folds that fan and bend, not stripes
            much = .45 if part.name == "apron" else .92                   # linen falls in few soft folds
            c = mix(c, shade(c), much * soft(np.sin(k), .25, .9) * grow)
            c = mix(c, bright(c), .7 * much * soft(np.sin(k + 1.9), .45, .95) * grow)
        else:                                                             # short creases in patches
            nz = noise(P * np.array([1, 1.9, 1]), .10, seed + 3)
            where = soft(noise(P, .13, seed + 4), -.1, .4)
            c = mix(c, shade(c), .58 * np.clip(1 - np.abs(nz) * 5, 0, 1) * where)
            c = mix(c, bright(c), .42 * np.clip(1 - np.abs(nz - .22) * 5.5, 0, 1) * where)
    elif st == "hair":
        c = mix(c, bright(bright(c)), .60 * np.exp(-((f.t - .30) / .09) ** 2))        # one band of shine across the locks
        c = mix(c, shade(c), .50 * soft(f.t, .62, 1.0))                              # darker tips
        wave = np.sin(f.a * 2 * np.pi * 9 + 2.2 * noise(P, .05, seed + 5) + f.t * 3)
        c = mix(c, bright(bright(c)), .55 * soft(wave, .45, 1))
        c = mix(c, shade(c), .55 * soft(-wave, .4, 1))
    elif st == "wood":
        grain = noise(P * np.array([1, .12, 1]), .012, seed + 6)
        c = mix(c, shade(c), .55 * soft(grain, .1, .6))
    elif st == "metal":
        c = mix(c, bright(bright(c)), .55 * soft(noise(P, .035, seed + 7), .1, .6))
        c = mix(c, shade(c), .45 * soft(noise(P, .022, seed + 8), .2, .7))
    elif st == "crust":
        c = mix(c, rgb("#8a4a1e"), .6 * soft(noise(P, .045, seed + 9), 0, .6))
        c = mix(c, rgb("#e9bd73"), .5 * soft(noise(P, .03, seed + 10), .2, .7))
    elif st == "glow":
        c = mix(c, np.array([1, .98, .84]), 1 - np.abs(f.t - .5) * 2.4)
    if part.name == "apron":                                           # floury hands wiped on it, warm not grey
        c = mix(c, rgb("#c99a6a"), .35 * soft(noise(P, .11, seed + 11), .25, .8))
    if part.name in ("tails", "skirt", "apron", "leg_l", "leg_r"):     # worn and damp at the bottom
        c = mix(c, shade(c), .35 * soft(f.t, .72, 1))
    f.col = c
    if head is not None:
        _head(f, r, head)


def _head(f, r, head):
    R, C = head
    L = (f.P - C) @ R / HEAD                   # back into the head's own frame
    x, y, z = L[..., 0], L[..., 1], L[..., 2]
    c = f.col
    if r["hair"]["on"] and r["hair"]["style"] != "none":
        az = np.degrees(np.abs(np.arctan2(x, z)))
        el = np.degrees(np.arctan2(y, np.hypot(x, z) * 1.15))
        f.hair = el > np.interp(az, *HAIRLINE) + 3 * noise(f.P, .03, 5)
        hc = np.ones_like(c) * rgb(r["hair"]["colour"])
        wave = np.sin(np.arctan2(x, y + .01) * 26 + 2.4 * noise(f.P, .05, 6) + z * 60)
        hc = mix(hc, bright(bright(hc)), .5 * soft(wave, .5, 1))
        hc = mix(hc, shade(hc), .5 * soft(-wave, .4, 1))
        c = np.where(f.hair[..., None], hc, c)
    f.col = c


def face(f, r, head, mood="calm"):
    """Painted after the strokes, small and clean: a face smeared by big strokes is no face."""
    R, C = head
    L = (f.P - C) @ R / HEAD
    x, y, z = L[..., 0], L[..., 1], L[..., 2]
    front = (z > .030) & ~f.hair
    c = f.col
    skin = rgb(r["skin"]["colour"])
    age = r["body"]["age"]
    dot = lambda x0, y0, rx, ry: np.exp(-(((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2))
    put = lambda col, k: mix(c, col, k * front)
    flat = lambda d: np.clip(.5 - d / .0014, 0, 1)                  # soft edge of about one texel
    oval = lambda x0, y0, rx, ry: flat((np.hypot((x - x0) / rx, (y - y0) / ry) - 1) * min(rx, ry))
    wide_eye = 1.18 if mood == "surprised" else 1.0
    for s in (-1, 1):
        ex, ey = s * .033, -.006
        c = put(skin * np.array([1.10, .70, .68]), .70 * dot(s * .050, -.030, .018, .014))       # blush
        c = put(shade(skin), .45 * dot(ex, ey + .014, .024, .009))                                # under the brow
        u = (x - ex) / .0215
        if mood == "glad":                                                       # shut with joy: two upward arcs
            c = put(INK, flat(np.abs(y - (ey + .0060 - .0100 * u * u)) - .0024) * (np.abs(u) < .95))
        else:
            tall_eye = .0140 * wide_eye * (.72 if mood == "effort" else 1.0)
            white = oval(ex, ey, .0180 * wide_eye, tall_eye)
            c = put(INK, .85 * oval(ex, ey, .0198 * wide_eye, tall_eye * 1.13))
            c = put(np.array([.98, .96, .93]), white)
            c = put(shade(rgb(r["eyes"]["colour"])), oval(ex + .001, ey - .0008, .0116, .0130) * white)
            c = put(rgb(r["eyes"]["colour"]) * 1.15, oval(ex + .001, ey - .0046, .0086, .0074) * white)
            c = put(INK, oval(ex + .001, ey, .0062, .0072) * white)
            c = put(np.ones(3), oval(ex - .0036, ey + .0052, .0038, .0038))                       # the light in the eye
            c = put(np.ones(3), .8 * oval(ex + .0044, ey - .0052, .0018, .0018))
            lid = ey + tall_eye * (1 - np.clip(u * s * .2 + u * u, 0, 1.4)) + .0008
            c = put(INK, flat(np.abs(y - lid) - .0024 - .0010 * np.clip(u * s, 0, 1)) * (np.abs(u) < 1.05))
            low = ey - tall_eye * .96 * (1 - np.clip(u * u, 0, 1.4))
            c = put(shade(skin), .6 * flat(np.abs(y - low) - .0006) * (np.abs(u) < .9))
        u = (x - s * .036) / .023                                                                 # brow
        lift = {"surprised": .008, "glad": .003, "keen": -.001, "effort": -.004}.get(mood, 0)
        slant = {"keen": .007, "effort": .010}.get(mood, 0)
        arch = .0215 + lift + .0045 * (1 - (u - s * .15) ** 2) + slant * u * s
        hair = rgb(r["hair"]["colour"]) if r["hair"]["on"] else skin * .5
        brow = hair * .55 if hair.mean() < .6 else hair * .72
        c = put(brow, flat(np.abs(y - arch) - .0038 * np.clip(1.1 - .5 * (u * s + .6), .3, 1)) * (np.abs(u) < 1))
        if age >= 45:
            c = put(shade(skin), .50 * flat(np.abs(y - (ey - .0210 + .004 * ((x - ex) / .018) ** 2)) - .0006)
                    * (np.abs(x - ex) < .014))
            fold = x * s - (.018 + (-.024 - y) * .55)
            c = put(shade(skin), .50 * flat(np.abs(fold) - .0008) * (y < -.026) * (y > -.054))
            for hy in (.042, .052):
                c = put(shade(skin), .35 * flat(np.abs(y - hy - .002 * np.cos(x * 90)) - .0006) * (np.abs(x) < .034))
    c = put(shade(skin), .50 * dot(.004, -.031, .011, .005))                                      # under the nose
    lips = skin * np.array([.86, .52, .52])
    if mood in ("glad", "keen", "surprised"):                                    # an open mouth
        round_ = mood == "surprised"
        half, deep = (.011, .012) if round_ else (.024, .017)
        mouth = oval(0, -.050, half, deep) * (1 if round_ else (y < -.046 + .006 * (x / half) ** 2))
        c = put(INK, oval(0, -.050, half + .0026, deep + .0026) * (1 if round_ else (y < -.044 + .006 * (x / half) ** 2)))
        c = put(np.array([.45, .10, .14]), mouth)
        c = put(np.array([.90, .42, .44]), oval(0, -.050 - deep * .7, half * .7, deep * .5) * mouth)
        if not round_:
            c = put(np.array([.98, .95, .90]), mouth * (y > -.052))
    elif mood == "effort":                                                       # teeth set
        c = put(INK, oval(0, -.051, .019, .0078))
        c = put(np.array([.95, .92, .86]), oval(0, -.051, .016, .0052))
        c = put(INK * 1.6, flat(np.abs(y + .051) - .0007) * (np.abs(x) < .016))
    else:
        smile = -.049 + .0095 * (x / .022) ** 2
        wide = np.clip(1 - (x / .022) ** 2, 0, 1)
        c = put(lips * 1.08, flat(np.abs(y - smile + .0042 * wide) - .0036 * wide) * (np.abs(x) < .018))
        c = put(INK * 1.4, flat(np.abs(y - smile) - .0014) * (np.abs(x) < .0235))
        c = put(bright(lips), .7 * dot(-.004, -.0525, .006, .0018))
    c = put(shade(skin), .40 * dot(0, -.062, .016, .005))
    f.col = c


def strokes(f, part, seed):
    """Brush strokes that follow the piece: along it, or round it where part.flow is 90."""
    rng = np.random.default_rng(seed)
    nu, nv, k = f.nu, f.nv, f.k
    before = f.col.copy()                                # a stroke takes its colour from under its middle
    stuff = np.where(f.hair, "hair", part.stuff)
    area = f.along * f.circ
    for size, cover, strength in PASSES:
        L0, W0 = STUFF[part.stuff][:2]
        count = int(np.clip(cover * area / (1.6 * L0 * W0 * size * size), 6, 2600))
        for _ in range(count):
            i, j = rng.integers(nu), rng.integers(nv)
            st = stuff[i, j]
            L, W, differs, _gloss = STUFF[st]
            small = .7 if st == "face" else 1.0
            Lt, Wt = max(L * size * small * k, 2.5), max(W * size * small * k, 1.3)
            ang = np.radians(part.flow if not f.hair[i, j] else 0) + .30 * rng.normal()
            ca, sa = np.cos(ang), np.sin(ang)
            ri = int(abs(ca) * Lt + abs(sa) * Wt * 2) + 2
            rj = int(abs(sa) * Lt + abs(ca) * Wt * 2) + 2
            di = np.arange(max(-ri, -i), min(ri, nu - 1 - i) + 1)
            dj = np.arange(-min(rj, nv // 2 - 1), min(rj, nv // 2 - 1) + 1)
            if not f.closed:
                dj = dj[(j + dj >= 0) & (j + dj < nv)]
            DI, DJ = di[:, None], dj[None, :]
            u = (DI * ca + DJ * sa) / Lt
            v = (-DI * sa + DJ * ca) / Wt + .35 * u * u * rng.normal()
            o = u * u + v * v
            a = strength * np.clip(3.5 * (1 - o), 0, 1) * (.66 + .34 * np.sin(9 * v + rng.uniform(0, 7))) \
                * np.clip(1.45 - .38 * (u + 1), 0, 1) * (o < 1)
            g0, g1 = rng.normal(size=2)
            colour = before[i, j] * (1 + differs * g0) + differs * .25 * g1 * np.array([1, .1, -1])
            at = np.ix_(i + di, (j + dj) % nv)
            a *= f.hair[at] == f.hair[i, j]                  # hair strokes stay on the hair, skin strokes on skin
            f.col[at] += (colour - f.col[at]) * a[..., None]
            f.height[at] += (np.clip(.5 + .22 * g0 + .16 * np.sin(9 * v + g1), 0, 1) - f.height[at]) * a
    f.col = np.clip(f.col, 0, 1)


def details(f, part, r):
    """Seams, buttons, borders, buckle: on top of the strokes, else nobody can read them."""
    x = (f.a - .5) * f.circ                  # distance round from the front, in figure heights
    y = f.t * f.along
    c = f.col
    px = 1.3 / f.k

    def line(d, half, col, k=1.0, where=True):
        nonlocal c
        c = mix(c, col, k * np.clip((half - np.abs(d)) / px + .5, 0, 1) * where)

    def disc(x0, y0, rad, col):
        nonlocal c
        d = np.hypot(x - x0, y - y0)
        c = mix(c, INK, np.clip((rad * 1.4 - d) / px + .5, 0, 1))
        c = mix(c, col, np.clip((rad - d) / px + .5, 0, 1))
        c = mix(c, bright(bright(col)), np.clip((rad * .42 - np.hypot(x - x0 + rad * .25, y - y0 - rad * .3)) / px + .5, 0, 1))

    def seam(d, where=True):
        line(d, .0014, shade(shade(c)), .75, where)
        line(d - .0055, .0009, bright(c), .8, where & (np.mod(y + x, .0095) < .0055))

    name, gold = part.name, rgb("#e2b255")
    coat = r["coat"]
    if name == "trunk":
        seam(x - .008, y < .25)
        for h in (.020, .070, .120, .170):
            disc(-.006, h, .0058, rgb(coat.get("trim", "#e2b255")) if coat["on"] else rgb("#efe6d0"))
    if name == "tails":
        trim = rgb(coat.get("trim", "#d9a44a"))
        for edge in (f.a, 1 - f.a):
            line(edge * f.circ * .8, .014, trim)
        line(y - f.along + .016, .011, trim)
        line(y - f.along + .036, .002, shade(trim))
    if name.startswith("arm_"):
        cuff = rgb(coat.get("trim", "#d9a44a")) if coat["on"] else bright(rgb(r["shirt"]["colour"]))
        line(f.t - .90, .045, cuff)
        line(f.t - .84, .006, INK, .8)
    if name == "skirt":
        band = rgb(r["skirt"].get("band", "#d9c27a"))
        line(y - f.along + .040, .013, band)
        line(y - f.along + .040 - .006 * np.sin(x * 2 * np.pi / .034), .0022, shade(shade(band)))
    if name == "apron":
        seam(y - f.along + .020)
        patch = rgb(r["apron"].get("patch", "#c9704a"))
        d = np.maximum(np.abs(x - .040), np.abs(y - .150) * 1.1)
        c = mix(c, patch, np.clip((.027 - d) / px + .5, 0, 1))
        line(d - .027, .0016, INK, .8)
        line(d - .020, .0010, bright(patch), .9, np.mod(x + y, .009) < .005)
    if name == "bib":
        seam(y - f.along + .012)
    if name.startswith("leg_"):
        seam(x - .045)
        kx = np.hypot((x + .0) / 1.0, (y - f.along * .52) * 1.2)
        c = mix(c, bright(c), .35 * np.clip(1 - kx / .045, 0, 1))
    if name.startswith("boot_"):
        line(y - .020, .006, shade(c))
        for h in (.040, .056, .072):
            line(y - h - x * .5, .0016, bright(bright(c)), .9, np.abs(x) < .016)
    if name.startswith("foot_"):
        line(y - f.along * .66, .0016, shade(shade(c)))
    if name == "belt":
        d = np.maximum(np.abs(x) / 1.25, np.abs(y - f.along / 2))
        c = mix(c, gold, np.clip((.017 - d) / px + .5, 0, 1))
        c = mix(c, shade(rgb(r["belt"]["colour"])), np.clip((.009 - d) / px + .5, 0, 1))
        seam(y - .006)
    if name == "band":
        disc(.050, f.along / 2, .011, gold)
    if name == "collar":
        line(np.mod(x + y * .6, .020) - .010, .0030, shade(c), .7)
    if name == "scarf_end":
        line(f.t - .86, .025, bright(bright(c)))
        line(f.t - .95, .030, shade(c), 1.0, np.mod(x, .010) < .005)
    if name == "loaf":
        for s in (-.025, 0, .025):
            d = y - f.along / 2 - s - x * .35
            line(d, .0042, rgb("#f2cf8c"), .95, np.abs(x) < .034)
            line(d + .0048, .0016, rgb("#6e3814"), .8, np.abs(x) < .034)
    f.col = np.clip(c, 0, 1)


def paint(parts, r, head):
    """head: (rotation, centre) of the standing head. Returns one Flat per part."""
    flats = []
    for n, part in enumerate(parts):
        f = Flat(part)
        base(f, part, r, head if part.name == "head" else None)
        strokes(f, part, r["seed"]["seed"] * 1000 + n)
        details(f, part, r)
        if part.name == "head":
            f.unfaced = f.col.copy()                      # so that a pose may wear another face
            face(f, r, head)
        flats.append(f)
    return flats
