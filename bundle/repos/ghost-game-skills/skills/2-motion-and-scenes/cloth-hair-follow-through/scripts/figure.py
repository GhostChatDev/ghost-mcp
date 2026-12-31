"""A small painted figure by joint angles, for trying out movement before anyone draws it. No commands: other scripts here import it.
The same file lies beside attack-animation, run-jump-land-animation and cloth-hair-follow-through, so each skill works alone.
Measures: 1 = the height of the body, ground at y 0, up is plus, he looks to the right.
Angles in degrees: 0 hangs straight down, 90 points forward, 180 up, -90 back. A foot: 0 flat, plus = heel up.
A pose: {"hip": (x, y), "lean", "head", "arm_n", "arm_f": (shoulder, elbow), "leg_n", "leg_f": (thigh, knee, foot), "blade": angle or None,
"scale": (wide, tall), "spin": degrees round the middle of the body}. _n is the near side, _f the far side."""
import math
from PIL import Image, ImageDraw, ImageFont

TORSO, NECK, HEAD, UPPER, FORE, THIGH, SHIN, FOOT, ANKLE = .29, .125, .088, .155, .150, .235, .235, .085, .035
BLADE = .56
LOOK = {"line": "#141a2b", "skin": "#f2bd93", "hair": "#7a2f3b", "cloth": "#e8a33d", "leg": "#4f7fa3", "boot": "#7d5a4c",
        "blade": "#f4f7ff", "grip": "#8a5a3c", "eye": "#1b2136"}


def way(angle, length=1.0):
    a = math.radians(angle)
    return (math.sin(a) * length, -math.cos(a) * length)


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def bend(start, end, a, b, knee):
    """Two bones from start to end. knee True: the joint points forward and the lower part folds back; False: an elbow, the other way."""
    x, y = end[0] - start[0], end[1] - start[1]
    far = min(max(math.hypot(x, y), abs(a - b) + 1e-4, .02), (a + b) * .9995)
    base = math.degrees(math.atan2(x, -y))
    inner = math.degrees(math.acos(max(-1, min(1, (a * a + far * far - b * b) / (2 * a * far)))))
    fold = 180 - math.degrees(math.acos(max(-1, min(1, (a * a + b * b - far * far) / (2 * a * b)))))
    return (base + inner, fold) if knee else (base - inner, fold)


def shoulder(pose):
    return add(pose["hip"], way(180 - pose["lean"], TORSO * .93))


def leg_to(pose, x, y=0.0, foot=0.0):
    """Leg angles that put the BALL of the foot at x, y. If the leg is too short for that, the heel comes up, as in a real step."""
    while True:
        c, s = math.cos(math.radians(foot)), math.sin(math.radians(foot))
        ankle = (x - FOOT * c + ANKLE * s, y + FOOT * s + ANKLE * c)
        if math.dist(ankle, pose["hip"]) < (THIGH + SHIN) * .997 or foot >= 80:
            break
        foot += 2
    return bend(pose["hip"], ankle, THIGH, SHIN, True) + (foot,)


def arm_to(pose, angle, reach):
    """Arm angles that hold the hand at this angle from the shoulder, reach 0 to 1 of the whole arm."""
    s = shoulder(pose)
    return bend(s, add(s, way(angle, reach * (UPPER + FORE))), UPPER, FORE, False)


def joints(pose):
    """Every joint as a point."""
    j = {"hip": pose["hip"]}
    up = 180 - pose["lean"]
    j["chest"] = add(j["hip"], way(up, TORSO * .86))
    s = shoulder(pose)
    j["head"] = add(add(j["hip"], way(up, TORSO)), way(180 - pose.get("head", 0), NECK * .8))
    for side in "nf":
        a, e = pose["arm_" + side]
        j["shoulder_" + side] = s
        j["elbow_" + side] = add(s, way(a, UPPER))
        j["hand_" + side] = add(j["elbow_" + side], way(a + e, FORE))
        t, k, f = pose["leg_" + side]
        j["knee_" + side] = add(j["hip"], way(t, THIGH))
        j["ankle_" + side] = add(j["knee_" + side], way(t - k, SHIN))
        r = math.radians(f)
        j["ball_" + side] = add(j["ankle_" + side], (FOOT * math.cos(r) - ANKLE * math.sin(r), -FOOT * math.sin(r) - ANKLE * math.cos(r)))
        j["heel_" + side] = add(j["ankle_" + side], (-.02 * math.cos(r) - ANKLE * math.sin(r), .02 * math.sin(r) - ANKLE * math.cos(r)))
    if pose.get("blade") is not None:
        j["base"] = add(j["hand_n"], way(pose["blade"], .05))
        j["tip"] = add(j["hand_n"], way(pose["blade"], BLADE))
    if pose.get("spin"):
        mid, c, n = add(j["hip"], way(up, .10)), math.cos(math.radians(-pose["spin"])), math.sin(math.radians(-pose["spin"]))
        j = {k: (mid[0] + (x - mid[0]) * c - (y - mid[1]) * n, mid[1] + (x - mid[0]) * n + (y - mid[1]) * c) for k, (x, y) in j.items()}
    if pose.get("scale"):
        w, t = pose["scale"]
        j = {k: (j["hip"][0] + (x - j["hip"][0]) * w, y * t) for k, (x, y) in j.items()}
    return j


def tone(colour, f):
    c = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple(int(v * f) if f <= 1 else int(v + (255 - v) * (f - 1)) for v in c)


class Stage:
    """A picture drawn four times too big and made small at the end, so edges are smooth. tall: px of the body. back None: see-through."""
    def __init__(self, w, h, tall, ground, back="#2f3a52", floor="#232b3f", ss=4):
        self.ss, self.size, self.k, self.ground = ss, (w, h), tall * ss, ground * ss
        self.img = Image.new("RGB", (w * ss, h * ss), back) if back else Image.new("RGBA", (w * ss, h * ss), (20, 26, 43, 0))
        self.d = ImageDraw.Draw(self.img)
        if back:
            self.d.rectangle((0, min(self.ground, h * ss), w * ss, h * ss), fill=floor)

    def at(self, p, x=0, flip=False):
        return (x * self.ss + p[0] * self.k * (-1 if flip else 1), self.ground - p[1] * self.k)

    def cap(self, p, q, r1, r2, colour):
        """A limb: two round ends and what lies between."""
        r1, r2 = r1 * self.k, r2 * self.k
        dx, dy = q[0] - p[0], q[1] - p[1]
        far = math.hypot(dx, dy) or 1
        nx, ny = -dy / far, dx / far
        self.d.polygon([(p[0] + nx * r1, p[1] + ny * r1), (q[0] + nx * r2, q[1] + ny * r2), (q[0] - nx * r2, q[1] - ny * r2), (p[0] - nx * r1, p[1] - ny * r1)], fill=colour)
        for (x, y), r in ((p, r1), (q, r2)):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=colour)

    def limbs(self, parts, line, shade=1.0, edge=.013):
        """First all dark edges, then the colours, then the light from above: so parts of one layer grow together."""
        for p, q, r1, r2, _ in parts:
            self.cap(p, q, r1 + edge, r2 + edge, line)
        for p, q, r1, r2, c in parts:
            self.cap(p, q, r1, r2, tone(c, shade * .80))
        for p, q, r1, r2, c in parts:
            up = lambda s, r: (s[0] - r * self.k * .10, s[1] - r * self.k * .28)
            self.cap(up(p, r1), up(q, r2), r1 * .70, r2 * .70, tone(c, shade))

    def poly(self, points, colour):
        self.d.polygon(points, fill=colour)

    def figure(self, pose, x=0, flip=False, look=None, behind=None, between=None):
        """behind and between: functions that draw cloth or light at the right depth. They get the joints in px of the big picture."""
        c = dict(LOOK, **(look or {}))
        raw = joints(pose)
        j = {k: self.at(p, x, flip) for k, p in raw.items()}
        ln = c["line"]
        arm = lambda s: [(j["shoulder_" + s], j["elbow_" + s], .038, .032, c["cloth"]), (j["elbow_" + s], j["hand_" + s], .029, .025, c["skin"]), (j["hand_" + s], j["hand_" + s], .034, .034, c["boot"])]
        leg = lambda s: [(j["hip"], j["knee_" + s], .056, .043, c["leg"]), (j["knee_" + s], j["ankle_" + s], .040, .033, c["boot"]), (j["heel_" + s], j["ball_" + s], .028, .024, c["boot"])]
        if behind:
            behind(j)
        self.limbs(arm("f"), ln, .66)
        self.limbs(leg("f"), ln, .66)
        self.limbs(leg("n"), ln)
        self.limbs([(j["hip"], j["chest"], .063, .078, c["cloth"])], ln)
        self._head(j, pose, c, flip)
        if between:
            between(j)
        if "tip" in j:
            self._blade(j, c)
        self.limbs(arm("n"), ln)
        return j

    def _head(self, j, pose, c, flip):
        turn = pose.get("head", 0) + pose.get("spin", 0)
        a, side, r, m = math.radians(turn), -1 if flip else 1, HEAD * self.k, j["head"]
        put = lambda u, v: (m[0] + side * r * (u * math.cos(a) + v * math.sin(a)), m[1] - r * (v * math.cos(a) - u * math.sin(a)))
        self.limbs([(m, m, HEAD, HEAD, c["skin"])], c["line"])
        hair = [(.62, .72), (.98, .66), (.72, 1.12), (.1, 1.30), (-.62, 1.16), (-1.18, .66), (-1.42, -.12), (-1.02, -.10), (-1.02, -.62), (-.52, -.55), (-.34, .10), (-.05, .02), (.12, .48)]
        big = [(u * 1.07 + (.03 if u > 0 else -.05), v * 1.07 + (.05 if v > 0 else -.05)) for u, v in hair]
        self.poly([put(u, v) for u, v in big], c["line"])
        self.poly([put(u, v) for u, v in hair], tone(c["hair"], 1.0))
        self.poly([put(u, v) for u, v in ((-.95, .55), (-.55, .98), (.08, 1.12), (.45, .98), (.02, .84), (-.5, .62))], tone(c["hair"], 1.28))
        e = put(.56, .02)
        self.d.ellipse((e[0] - r * .13, e[1] - r * .22, e[0] + r * .13, e[1] + r * .22), fill=c["eye"])

    def _blade(self, j, c):
        (hx, hy), (tx, ty) = j["hand_n"], j["tip"]
        dx, dy = tx - hx, ty - hy
        n = math.hypot(dx, dy) or 1
        u, v = (dx / n, dy / n), (-dy / n, dx / n)
        put = lambda a, b: (hx + (u[0] * a + v[0] * b) * self.k, hy + (u[1] * a + v[1] * b) * self.k)
        self.cap(put(-.075, 0), put(.05, 0), .022, .022, c["line"])
        self.cap(put(-.075, 0), put(.05, 0), .012, .012, c["grip"])
        end = n / self.k
        self.poly([put(.05, .030), (put(end - .07, .026)), put(end + .02, 0), put(end - .07, -.026), put(.05, -.030)], c["line"])
        self.poly([put(.06, .017), (put(end - .075, .014)), put(end - .005, 0), put(end - .075, -.014), put(.06, -.017)], c["blade"])
        self.cap(put(.05, -.045), put(.05, .045), .022, .022, c["line"])
        self.cap(put(.05, -.045), put(.05, .045), .011, .011, "#d8a24a")

    def done(self):
        return self.img.resize(self.size, Image.LANCZOS)


def font(px):
    return ImageFont.load_default(px)


def save_gif(path, pictures, steps, ms=20):
    """One step of 1/60 s is shown for 20 ms, because browsers do not play GIFs faster. So 60 steps last 1.2 s. Equal neighbours become one."""
    out, times = [], []
    for im, n in zip(pictures, steps):
        if out and im is out[-1]:
            times[-1] += n * ms
        else:
            out.append(im)
            times.append(n * ms)
    seen = {}                                            # one palette for all pictures, or the colours flicker; rare colours count more
    for im in out[::max(1, len(out) // 24)]:
        for n, c in im.getcolors(1 << 24):
            seen[c] = seen.get(c, 0) + n
    line = [c for c, n in seen.items() for _ in range(int(n ** .55))]
    mix = Image.new("RGB", (len(line), 1))
    mix.putdata(line)
    pal = mix.quantize(255, dither=0)
    small = [im.quantize(palette=pal, dither=0) for im in out]
    small[0].save(path, save_all=True, append_images=small[1:], duration=times, loop=0, optimize=False, disposal=1)
