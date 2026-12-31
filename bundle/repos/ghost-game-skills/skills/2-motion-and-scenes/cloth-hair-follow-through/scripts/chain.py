"""Hair, scarf, coat and tail as chains of points that move by themselves. cloth.py draws, bakes and checks them; cloth_chain.gd is the same for Godot.
Lengths in body heights, times in seconds, angles in degrees: 0 hangs down, 90 forward, -90 back, 180 up."""
import math

STEP = 1 / 120              # the chain always counts in steps of this size, whatever the picture rate is. This is what makes 30 and 60 look the same
TURNS = 8                   # how often the lengths are mended in a step
KINDS = {  # long, links; out: angle in which it leaves the body; swing: the most degrees it turns away from that, back or up and forward or down; stiff: 0 rope to 1 stick at the root; curl: degrees each link turns on; bend: the most degrees between two links, so nothing makes knots; pull: gravity; air: how much the air takes it along; calm: how soon it stops swinging
    "ponytail": {"long": .36, "links": 6, "out": -100, "swing": (80, 85), "stiff": .10, "curl": 0, "bend": 40, "pull": 26, "air": 4.5, "calm": 6, "wave": .10, "wide": [.026, .044, .050, .047, .038, .024, .005], "colour": "#7a2f3b"},
    "scarf":    {"long": .50, "links": 7, "out": -80, "swing": (110, 110), "stiff": .03, "curl": 0, "bend": 45, "pull": 17, "air": 6.5, "calm": 4, "wave": .22, "wide": [.026, .030, .033, .036, .038, .040, .041, .040], "colour": "#d8453f", "flat": True},
    "scarf_2":  {"long": .40, "links": 6, "out": -50, "swing": (110, 110), "stiff": .03, "curl": 0, "bend": 45, "pull": 18, "air": 5.5, "calm": 4, "wave": .20, "wide": [.024, .028, .031, .034, .036, .038, .037], "colour": "#a82f38", "flat": True},
    "coat":     {"long": .37, "links": 4, "out": -14, "swing": (75, 30), "stiff": .12, "curl": 0, "bend": 24, "pull": 30, "air": 4.0, "calm": 9, "wave": .06, "wide": [.066, .080, .092, .100, .104], "colour": "#e8a33d", "flat": True},
    "coat_far": {"long": .35, "links": 4, "out": 4, "swing": (75, 30), "stiff": .12, "curl": 0, "bend": 24, "pull": 30, "air": 3.6, "calm": 9, "wave": .06, "wide": [.060, .074, .086, .094, .098], "colour": "#a8702c", "flat": True},
    "tail":     {"long": .62, "links": 8, "out": -62, "swing": (60, 60), "stiff": .30, "curl": -13, "bend": 32, "pull": 8, "air": 2.5, "calm": 11, "wave": .05, "wide": [.030, .034, .037, .040, .042, .043, .040, .030, .008], "colour": "#c96f3a"}}


def way(angle):
    return math.sin(math.radians(angle)), -math.cos(math.radians(angle))


def push_out(p, body, more=0.0):
    """The nearest place outside the body. body: list of (point, point, radius), round pieces like a head or a chest."""
    x, y = p
    for (ax, ay), (bx, by), r in body:
        dx, dy = bx - ax, by - ay
        u = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
        cx, cy = ax + dx * u, ay + dy * u
        far = math.hypot(x - cx, y - cy)
        if far < r + more:
            k = (r + more) / (far or 1e-6)
            x, y = cx + (x - cx) * k, cy + (y - cy) * k
    return x, y


def inside(p, body):
    """How deep a point is in the body, 0 = outside."""
    q = push_out(p, body)
    return math.dist(p, q)


class Chain:
    def __init__(self, kind, root, turn=0.0, step=STEP, beat=21.0):
        self.k, self.h, self.time, self.left = KINDS[kind], step, 0.0, 0.0
        self.beat, n = beat, self.k["links"]                  # beat: how fast it flutters
        self.link = self.k["long"] / n
        o = way(self.k["out"] + turn)
        self.p = [(root[0] + o[0] * self.link * i, root[1] + o[1] * self.link * i) for i in range(n + 1)]
        self.old, self.root, self.turn, self.body, self.wind = list(self.p), root, turn, None, None

    def move(self, delta, root, turn=0.0, body=(), wind=(0.0, 0.0), side=1, floor=-99.0):
        """One picture further. root: where it is fastened now; turn: how far that place of the body is turned; side: 1 looks right, -1 left."""
        if math.dist(root, self.root) > 1.2:                  # put somewhere else (a door, a new life): it comes along, no whip through the room
            dx, dy = root[0] - self.root[0], root[1] - self.root[1]
            self.p = [(x + dx, y + dy) for x, y in self.p]
            self.old = [(x + dx, y + dy) for x, y in self.old]
            self.root, self.body = root, None
        self.left += min(delta, .1)                           # after a hang it goes on, it does not catch up for seconds
        n = int(self.left / self.h + 1e-6)
        self.left -= n * self.h
        r0, t0, b0, w0 = self.root, self.turn, self.body or body, self.wind or wind
        mix = lambda a, b, u: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        for i in range(1, n + 1):                             # root, body and wind go the way in between too, also with few pictures a second
            u = i / n
            between = [(mix(a, c, u), mix(b, d, u), r) for (a, b, _), (c, d, r) in zip(b0, body)]
            self._step(mix(r0, root, u), t0 + (turn - t0) * u, between, mix(w0, wind, u), side, floor)
        if n:
            self.root, self.turn, self.body, self.wind = root, turn, body, wind

    def _step(self, root, turn, body, wind, side, floor):
        k, h, p, old, link = self.k, self.h, self.p, self.old, self.link
        self.time += h
        gx, gy = (root[0] - old[0][0]) / h, (root[1] - old[0][1]) / h                # how fast the place goes where it is fastened
        p[0], old[0] = root, root
        for i in range(1, len(p)):
            vx, vy = (p[i][0] - old[i][0]) / h, (p[i][1] - old[i][1]) / h
            rx, ry = wind[0] - vx, wind[1] - vy               # the air as this point feels it
            wave = k["wave"] * math.sin(self.time * self.beat - i * 1.25) * i / len(p)      # it flutters in fast air, and only there
            ax, ay = k["air"] * (rx - ry * wave) + k["calm"] * (gx - vx), k["air"] * (ry + rx * wave) - k["pull"] + k["calm"] * (gy - vy)
            old[i] = p[i]
            p[i] = (p[i][0] + (vx + ax * h) * h, p[i][1] + (vy + ay * h) * h)
        for i in range(1, len(p)):                            # stiff at the root, soft at the end
            if i == 1:
                a = way((k["out"] + turn) * side)
            else:
                a = (p[i - 1][0] - p[i - 2][0]) / link, (p[i - 1][1] - p[i - 2][1]) / link
                c, s = math.cos(math.radians(k["curl"] * side)), math.sin(math.radians(k["curl"] * side))
                a = a[0] * c - a[1] * s, a[1] * c + a[0] * s
            s = k["stiff"] * (1 - (i - 1) / len(p)) ** 2
            p[i] = (p[i][0] + (p[i - 1][0] + a[0] * link - p[i][0]) * s, p[i][1] + (p[i - 1][1] + a[1] * link - p[i][1]) * s)
        for _ in range(TURNS):
            for i in range(1, len(p)):
                dx, dy = p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]
                far = math.hypot(dx, dy) or 1e-6
                w, wrong = (1, 0) if i == 1 else (.5, .5), (far - link) / far
                p[i] = (p[i][0] - dx * wrong * w[0], p[i][1] - dy * wrong * w[0])
                p[i - 1] = (p[i - 1][0] + dx * wrong * w[1], p[i - 1][1] + dy * wrong * w[1])
                p[i] = push_out(p[i], body)
        for i in range(1, len(p)):                            # last: no sharp bend, beside the body, every link exactly as long as it is
            a = math.atan2(p[i][1] - p[i - 1][1], p[i][0] - p[i - 1][0])
            o = way((k["out"] + turn) * side)
            before = math.atan2(p[i - 1][1] - p[i - 2][1], p[i - 1][0] - p[i - 2][0]) if i > 1 else math.atan2(o[1], o[0])
            lo, hi = (k["bend"], k["bend"]) if i > 1 else k["swing"][::side]
            a = before + max(-math.radians(lo), min(math.radians(hi), (a - before + math.pi) % (2 * math.pi) - math.pi))
            for n in range(12):                               # laid beside the body: pushed out, turned there, again
                q = (p[i - 1][0] + math.cos(a) * link, p[i - 1][1] + math.sin(a) * link)
                x, y = push_out(q, body, .001)
                y = max(y, floor)
                if math.dist(q, (x, y)) < .0005:
                    break
                a = math.atan2(y - p[i - 1][1], x - p[i - 1][0])
            p[i] = q
