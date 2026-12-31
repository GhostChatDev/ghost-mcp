"""A small painter for figures: shapes that know how their surface leans, brush strokes that run along the body, warm light,
cool shadow, a dark line round every part. Everything is drawn in FIGURE UNITS: x right, y down, (0, 0) = the foot point,
1.0 = the figure's height. The picture is kept premultiplied, so it can be made smaller without a rim. numpy only."""
import numpy as np

LIGHT = np.array([0.50, -0.68, 0.54]); LIGHT /= np.linalg.norm(LIGHT)   # from the front, above (the figure looks right)
KEY = np.array([1.14, 1.02, 0.86])                                       # warm lamp
SHADE = np.array([0.50, 0.48, 0.80])                                     # cool violet
RIM = np.array([0.55, 0.80, 1.00])                                       # cold light from behind
INK = np.array([0.045, 0.032, 0.055])
_NOISE = np.random.default_rng(7).random((256, 256))


def noise(u, v):
    """Smooth random numbers 0..1; u, v in cells."""
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a = _NOISE[iv & 255, iu & 255] * (1 - fu) + _NOISE[iv & 255, (iu + 1) & 255] * fu
    b = _NOISE[(iv + 1) & 255, iu & 255] * (1 - fu) + _NOISE[(iv + 1) & 255, (iu + 1) & 255] * fu
    return a * (1 - fv) + b * fv


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rgb(hexa):
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)])


class Canvas:
    def __init__(self, width, height, foot, unit):
        """width, height and foot in pixels of this (big) picture; unit = pixels in one figure height."""
        self.img = np.zeros((height, width, 4))
        self.foot, self.unit = foot, float(unit)
        self.line = 0.0085                    # outline width in figure units
        self.brush = 0.95                     # how much the brush breaks the edge between light and shade

    # ---- shapes: each gives (x0, y0, inside-distance, nx, ny, u, v); distance > 0 inside, all in figure units
    def _grid(self, pts, pad):
        u, (fx, fy) = self.unit, self.foot
        pts = np.asarray(pts, float)
        lo = np.floor((pts.min(0) - pad) * u + (fx, fy)).astype(int)
        hi = np.ceil((pts.max(0) + pad) * u + (fx, fy)).astype(int) + 1
        h, w = self.img.shape[:2]
        x0, y0 = max(lo[0], 0), max(lo[1], 0)
        x1, y1 = min(hi[0], w), min(hi[1], h)
        xs = (np.arange(x0, max(x1, x0)) + 0.5 - fx) / u
        ys = (np.arange(y0, max(y1, y0)) + 0.5 - fy) / u
        X, Y = np.meshgrid(xs, ys)
        return x0, y0, X, Y

    def limb(self, a, b, r1, r2):
        """A round rod from a to b, r1 thick at a, r2 at b: arms, legs, necks, poles."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        x0, y0, X, Y = self._grid([a, b], max(r1, r2) + 0.03)
        d = b - a
        ln = max(np.hypot(*d), 1e-6)
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / ln ** 2, 0, 1)
        px, py = X - a[0] - d[0] * t, Y - a[1] - d[1] * t
        r = r1 + (r2 - r1) * t
        dist = np.hypot(px, py)
        v = ((X - a[0]) * -d[1] + (Y - a[1]) * d[0]) / ln
        u = ((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / ln
        return x0, y0, r - dist, px / r, py / r, u, v

    def oval(self, c, rx, ry, turn=0.0):
        x0, y0, X, Y = self._grid([c], max(rx, ry) + 0.03)
        cs, sn = np.cos(turn), np.sin(turn)
        a = (X - c[0]) * cs + (Y - c[1]) * sn
        b = -(X - c[0]) * sn + (Y - c[1]) * cs
        q = np.hypot(a / rx, b / ry)
        nx, ny = a / rx, b / ry
        # strokes go round a ball
        return x0, y0, (1 - q) * min(rx, ry), nx * cs - ny * sn, nx * sn + ny * cs, np.arctan2(b, a) * rx, q * ry

    def cloth(self, pts, top, bottom, folds=0.0, count=3.0):
        """A closed outline filled like a tube of cloth round the line top -> bottom; folds = how deep the creases are."""
        pts = np.asarray(pts, float)
        x0, y0, X, Y = self._grid(pts, 0.03)
        dist = np.full(X.shape, 1e9)
        inside = np.zeros(X.shape, bool)
        for p, q in zip(pts, np.roll(pts, -1, 0)):
            e = q - p
            t = np.clip(((X - p[0]) * e[0] + (Y - p[1]) * e[1]) / max(e @ e, 1e-12), 0, 1)
            dist = np.minimum(dist, np.hypot(X - p[0] - e[0] * t, Y - p[1] - e[1] * t))
            cross = (p[1] > Y) != (q[1] > Y)
            inside ^= cross & (X < p[0] + e[0] * (Y - p[1]) / (e[1] if e[1] else 1e-12))
        sd = np.where(inside, dist, -dist)
        top, bottom = np.asarray(top, float), np.asarray(bottom, float)
        d = bottom - top
        ln = max(np.hypot(*d), 1e-6)
        u = ((X - top[0]) * d[0] + (Y - top[1]) * d[1]) / ln
        v = ((X - top[0]) * -d[1] + (Y - top[1]) * d[0]) / ln
        side = np.array([-d[1], d[0]]) / ln
        s = np.clip(v / np.maximum(np.abs(v) + np.maximum(sd, 0), 1e-4), -1, 1)
        if folds:
            fan = v / (0.06 + np.clip(u, 0, 1) * 0.16)         # creases spread towards the hem
            s = np.clip(s + folds * np.sin(fan * count + 1.3) * smooth(0.02, ln, u), -1, 1)
        return x0, y0, sd, side[0] * s, side[1] * s, u, v

    # ---- painting
    def _blend(self, x0, y0, colour, alpha):
        h, w = alpha.shape
        part = self.img[y0:y0 + h, x0:x0 + w]
        part *= (1 - alpha)[..., None]
        part[..., :3] += colour * alpha[..., None]
        part[..., 3] += alpha

    def paint(self, shape, colour, far=0.0, line=True, seed=0, flat=0.0, gloss=0.0, stroke=(0.085, 0.022)):
        """far 0..1: a part behind the body, darker and cooler. flat 0..1: less shading (faces). gloss: one bright stroke."""
        x0, y0, sd, nx, ny, u, v = shape
        if sd.size == 0:
            return
        px = 1.0 / self.unit
        if line:
            self._blend(x0, y0, INK + 0.16 * colour, np.clip((sd + self.line) / px + 0.5, 0, 1))
        cover = np.clip(sd / px + 0.5, 0, 1)
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        # brush: long strokes along u, narrow across v, a little wobbly
        wob = noise(u / 0.09 + seed * 7.1, v / 0.05) - 0.5
        b = noise(u / stroke[0] + seed * 3.7 + wob * 0.6, v / stroke[1] + wob)
        fine = noise(u / (stroke[0] * 0.45) + seed, v / (stroke[1] * 0.55) + 40)
        lam = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        lam = lam * (1 - flat) + 0.55 * flat
        lit = smooth(-0.10, 0.10, lam - 0.30 + (b - 0.5) * self.brush)[..., None]
        base = colour * (1 + 0.34 * (b - 0.5) + 0.20 * (fine - 0.5))[..., None]
        hue = (noise(u / 0.11 + 20 + seed, v / 0.06) - 0.5)[..., None]
        base = base * (1 + hue * np.array([0.16, -0.02, -0.14]))        # patches lean warm or cool
        dark = base * SHADE * 0.80 + np.array([0.012, 0.008, 0.035])
        light = base * KEY * 1.06
        col = dark + (light - dark) * lit
        deep = smooth(0.0, 0.5, -lam + (b - 0.5) * 0.4)[..., None]     # a second, deeper shadow tone
        col = col * (1 - 0.28 * deep)
        high = smooth(0.80, 0.95, lam + (b - 0.5) * 0.45)[..., None]
        col = 1 - (1 - col) * (1 - high * np.array([0.30, 0.24, 0.14]))
        if gloss:
            g = smooth(0.90, 0.97, lam + (fine - 0.5) * 0.25)[..., None] * gloss
            col = col + (np.array([1.0, 0.96, 0.86]) - col) * g
        edge = 1 - smooth(px * 2, 0.030, sd)                           # near the outline
        back = np.clip((-nx * 0.95 - ny * 0.30), 0, 1)
        rim = (smooth(0.35, 0.6, edge * back + (b - 0.5) * 0.5))[..., None]
        col = col + (RIM * (0.45 + 0.55 * colour) - col) * rim * 0.75
        front = np.clip(nx * LIGHT[0] + ny * LIGHT[1], 0, 1) / np.hypot(*LIGHT[:2])
        thin = np.clip(1 - np.abs(sd - 0.0062) / 0.0034, 0, 1) * smooth(0.55, 0.85, front)
        thin *= smooth(0.38, 0.58, noise(u / 0.05 + 9, v / 0.05 + seed))
        col = col + (np.array([1.0, 0.97, 0.90]) - col) * (thin * 0.75 * (1 - flat))[..., None]
        if far:
            col = col * (1 - far * np.array([0.50, 0.46, 0.30])) + far * np.array([0.02, 0.02, 0.07])
        self._blend(x0, y0, np.clip(col, 0, 1), cover)

    def ink(self, *shapes, colour=(0.3, 0.2, 0.2)):
        """Only the dark line round shapes. Ink all parts of one limb first, then paint them with line=False: no seams."""
        for x0, y0, sd, *_ in shapes:
            if sd.size:
                a = np.clip((sd + self.line) * self.unit + 0.5, 0, 1)
                self._blend(x0, y0, INK + 0.16 * np.asarray(colour), a)

    def ribbon(self, points, widths, top=None):
        """A band along a chain of points (scarf, sash, tail): one smooth outline, shaded across."""
        pts = np.asarray(points, float)
        d = np.gradient(pts, axis=0)
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
        side = np.stack([-d[:, 1], d[:, 0]], 1) * (np.asarray(widths) / 2)[:, None]
        return self.cloth(np.vstack([pts + side, (pts - side)[::-1]]), pts[0], pts[-1], folds=0.25, count=1.6)

    def mark(self, shape, colour, alpha=1.0, soft=0.0):
        """Flat paint: eyes, stitches, a glow. soft = width of a blurred edge in figure units."""
        x0, y0, sd = shape[:3]
        if sd.size:
            a = np.clip(sd / (soft or 1.0 / self.unit) + (0.0 if soft else 0.5), 0, 1)
            self._blend(x0, y0, np.asarray(colour, float), a * alpha)

    def glow(self, c, r, colour, strength):
        """Light added on top of what is already painted (never outside it, so the sprite gets no fog edge)."""
        x0, y0, X, Y = self._grid([c], r)
        f = np.clip(1 - np.hypot(X - c[0], Y - c[1]) / r, 0, 1) ** 2 * strength
        part = self.img[y0:y0 + f.shape[0], x0:x0 + f.shape[1]]
        part[..., :3] += np.asarray(colour) * (f * part[..., 3])[..., None] * (1 - part[..., :3])
