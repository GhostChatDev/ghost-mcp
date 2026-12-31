"""The body: a skeleton that can be posed, and every piece of the figure as a TUBE along it.
Units: 1 = height from sole to crown. x = the figure's left, y = up, z = where it looks.
A tube is a grid (rings along x points around). The grid index IS the paint coordinate, so paint made once on the
standing figure moves with the body in every pose."""
import numpy as np

V = lambda *a: np.array(a, float)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def two_bones(root, goal, a, b, pole):
    """Elbow or knee: two bones of fixed length from root to goal, bent toward pole. Returns joint, end."""
    d = goal - root; dist = np.linalg.norm(d)
    dist = np.clip(dist, abs(a - b) + 1e-3, a + b - 1e-4); d = unit(d)
    x = (a * a - b * b + dist * dist) / (2 * dist)
    side = unit(pole - d * np.dot(pole, d))
    return root + d * x + side * np.sqrt(max(a * a - x * x, 0)), root + d * dist


def smooth_path(pts, n):
    """Catmull-Rom curve through the points, n samples evenly by length."""
    p = [2 * pts[0] - pts[1]] + list(pts) + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False):
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    out.append(pts[-1]); out = np.array(out)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    want = np.linspace(0, s[-1], n)
    return np.stack([np.interp(want, s, out[:, k]) for k in range(3)], 1)


class Part:
    def __init__(self, name, group, stuff, grid, closed, dens=1.0, line=1.0, flow=0.0):
        self.name, self.group, self.stuff = name, group, stuff       # group: what the checks call it
        self.grid, self.closed, self.dens, self.line, self.flow = grid, closed, dens, line, flow


def tube(name, group, stuff, pts, radii, front=V(0, 0, 1), arc=None, caps=(1.0, 1.0), rings=40, seg=40, **kw):
    """pts: the path. radii: [(where 0..1, half width, half depth)]. front: which way angle 0 looks.
    arc: (from, to) degrees for an open sheet; None = closed all round. caps: how round the two ends are (0 = open)."""
    path = smooth_path([np.asarray(p, float) for p in pts], rings)
    tan = unit(np.gradient(path, axis=0))
    where = np.linspace(0, 1, rings)
    at = [r[0] for r in radii]
    rx = np.interp(where, at, [r[1] for r in radii]); rz = np.interp(where, at, [r[2] for r in radii])
    # round caps: extra rings that shrink and run on past the end
    for end, round_ in ((0, caps[0]), (-1, caps[1])):
        if round_ <= 0 or max(rx[end], rz[end]) < .004:
            continue
        a = np.linspace(np.pi / 2 * .94, 0, 7)[:-1]
        step = -tan[end] if end == 0 else tan[end]
        deep = min(rx[end], rz[end]) * round_
        more = path[end] + np.outer(np.sin(a) * deep, step)
        mx, mz, mt = rx[end] * np.cos(a), rz[end] * np.cos(a), np.repeat(tan[end][None], 6, 0)
        if end == 0:
            path, rx, rz, tan = (np.concatenate([x, y]) for x, y in ((more, path), (mx, rx), (mz, rz), (mt, tan)))
        else:
            path, rx, rz, tan = (np.concatenate([y, x[::-1]]) for x, y in ((more, path), (mx, rx), (mz, rz), (mt, tan)))
    f = unit(front - tan * (tan @ front)[:, None])
    side = unit(np.cross(tan, f))
    if side[len(side) // 2] @ V(1, 0, 0) < 0 and abs(side[len(side) // 2][0]) > .5:
        side = -side
    closed = arc is None
    lo, hi = (-180, 180) if closed else arc
    th = np.radians(np.linspace(lo, hi, seg, endpoint=not closed))
    grid = (path[:, None] + side[:, None] * (rx[:, None] * np.sin(th))[..., None]
            + f[:, None] * (rz[:, None] * np.cos(th))[..., None])
    return Part(name, group, stuff, grid, closed, **kw)


def folds(part, J, waves, deep):
    """Real waves in hanging cloth, small at the waist and wide at the hem, so the light finds them."""
    g = part.grid
    centre = g.mean(1, keepdims=True) if part.closed else np.zeros_like(g[:, :1]) + J.hip
    d = g - centre; d[..., 1] = 0
    d = unit(d)
    th = np.arctan2(d[..., 0], d[..., 2])
    down = np.linspace(0, 1, g.shape[0])[:, None]
    wave = np.sin(th * waves + .9 * np.sin(th * 3)) * deep * (.001 + .017 * down ** 1.2)
    g += d * wave[..., None]


def clear_legs(part, J, thick):
    """Pushes a hanging cloth out wherever a leg would come through it."""
    pts = []
    for hj, knee, ankle in J.leg.values():
        for a, b, r in ((hj, knee, thick), (knee, ankle, .040)):
            pts += [(a + (b - a) * t, r) for t in np.linspace(0, 1, 16)]
    at, rad = np.array([q for q, _ in pts]), np.array([q for _, q in pts])
    g = part.grid
    push, out = np.zeros(g.shape[:2]), np.zeros_like(g)
    for i in range(g.shape[0]):
        y = g[i, :, 1].mean()
        centre = g[i].mean(0) if part.closed else np.array([J.hip[0], y, J.hip[2]])
        near = np.abs(at[:, 1] - y) < .035
        if not near.any():
            continue
        d = g[i] - centre; d[:, 1] = 0
        have = np.linalg.norm(d, axis=1); d = unit(d)
        rel = at[near] - centre; rel[:, 1] = 0
        along = d @ rel.T                                          # how far each leg point lies in each direction
        off = np.sqrt(np.maximum((rel ** 2).sum(1)[None] - along ** 2, 0))
        need = np.where((off < rad[near] * 1.6) & (along > 0), along + rad[near] + .008, 0).max(1)
        push[i], out[i] = np.clip(need - have, 0, .2), d
    for i in range(1, g.shape[0]):
        push[i] = np.maximum(push[i], push[i - 1] * .97)
        out[i] = np.where((np.abs(out[i]).sum(1) > 0)[:, None], out[i], out[i - 1])
    for _ in range(8):                                   # no kinks: average with the neighbours
        wide = np.pad(push, ((1, 1), (1, 1)), mode="wrap" if part.closed else "edge")
        push = np.maximum(push * .6, (wide[:-2, 1:-1] + wide[2:, 1:-1] + wide[1:-1, :-2] + wide[1:-1, 2:] + push * 2) / 6)
    g += out * push[..., None]


def scaled(add, centre, k):
    """The same `add`, with the piece made k times larger round a point."""
    def go(name, group, stuff, pts, radii, **kw):
        add(name, group, stuff, [centre + (np.asarray(p, float) - centre) * k for p in pts],
            [(a, x * k, z * k) for a, x, z in radii], **kw)
    return go


def hand(k, wrist, d, grip, inward, front, add):
    """A palm, four fingers and a thumb. With something to hold, the fingers go round it."""
    add = scaled(add, wrist, 1.22)
    skin = dict(dens=1.8, line=.55, rings=12, seg=12)
    if grip is None:
        across = unit(np.cross(d, inward))
        add("hand_" + k, "skin", "skin", [wrist - d * .004, wrist + d * .020, wrist + d * .036],
            [(0, .019, .016), (.6, .026, .016), (1, .024, .013)], front=inward, dens=1.8, line=.8)
        for i, long_ in enumerate((.026, .032, .031, .024)):
            a = wrist + d * .034 + across * (i - 1.5) * .0115
            add("finger_%s%d" % (k, i), "skin", "skin", [a, a + d * long_ * .6 + inward * .004, a + d * long_ + inward * .013],
                [(0, .0075, .0075), (1, .0060, .0060)], front=inward, **skin)
        t = wrist + d * .014 + front * .012
        add("thumb_" + k, "skin", "skin", [t, t + d * .022 + front * .016 + inward * .006],
            [(0, .0095, .0095), (1, .0070, .0070)], front=inward, **skin)
        return
    c = wrist + d * .030
    u = unit(d - grip * (d @ grip)); v = unit(np.cross(grip, u))
    if v @ front < 0:
        v = -v
    add("hand_" + k, "skin", "skin", [wrist - d * .004, c - u * .006 + v * .002],
        [(0, .019, .016), (1, .022, .019)], front=front, dens=1.8, line=.8)
    for i in range(4):
        o = c + grip * (i - 1.5) * .0125
        arc = [o + u * .015 * np.cos(a) + v * .017 * np.sin(a) for a in np.radians((165, 110, 55, 5))]
        add("finger_%s%d" % (k, i), "skin", "skin", arc, [(0, .0078, .0078), (1, .0062, .0062)], front=grip, **skin)
    t = c + grip * .024 - u * .010
    add("thumb_" + k, "skin", "skin", [t, t + v * .020 + u * .008, c + grip * .020 + u * .014 + v * .012],
        [(0, .0095, .0095), (1, .0070, .0070)], front=grip, **skin)


def stand_of(stout):
    """The relaxed standing pose: weight a little on one leg, arms soft at the elbow, head a little tilted."""
    return {"hand_l": (.200 * stout, .435, .050), "hand_r": (-.200 * stout, .435, .045), "foot_l": (.098, .045, .030),
            "foot_r": (-.088, .045, -.012), "aim": (-.30, 1, .10), "tilt": 4}


class Pose:
    """Where the joints are. Numbers come from the pose line of the recipe; anything left out stands still."""
    def __init__(self, p, stout, tall):
        self.p = p
        lean, crouch = p.get("lean", 0), p.get("crouch", 0)
        self.hip = V(0, .46 * tall - crouch, 0)
        self.torso = rot("y", p.get("turn", 0) * .5) @ rot("x", lean)
        breath = p.get("breath", 0)
        up = lambda x, y, z: self.hip + self.torso @ V(x, y * tall + breath * min(1.0, max(0.0, y) / .2), z)
        self.t = up
        self.neck = up(0, .295, 0)
        self.head_R = self.torso @ rot("x", -lean * .7 + p.get("nod", 0)) @ rot("y", p.get("turn", 0)) @ rot("z", p.get("tilt", 4))
        self.head = self.neck + self.head_R @ V(0, .126, .010)
        self.arm, self.leg = {}, {}
        for s, k in ((1, "l"), (-1, "r")):
            sh = up(s * .112 * stout, .255, -.005)
            goal = V(*p.get("hand_" + k, stand_of(stout)["hand_" + k]))
            elbow, wrist = two_bones(sh, goal, .150 * tall, .135 * tall, self.torso @ V(s * .7, -.35, -.6))
            if elbow[1] > sh[1] - .03 and wrist[1] < sh[1]:        # an elbow over the shoulder reads as a hump
                elbow, wrist = two_bones(sh, goal, .150 * tall, .135 * tall, V(s * .8, -1, -.15))
            self.arm[k] = (sh, elbow, wrist)
            hj = self.hip + V(s * .055 * stout, -.005, 0)
            foot = V(*p.get("foot_" + k, stand_of(stout)["foot_" + k]))
            knee, ankle = two_bones(hj, foot, .208 * tall, .208 * tall, V(s * .1, 0, 1))
            self.leg[k] = (hj, knee, ankle)


def build(r, p):
    """All parts of the figure described by recipe r in pose p. Order and grid sizes never change between poses."""
    stout, tall = r["body"]["stout"], r["body"]["tall"]
    J = Pose(p, stout, tall)
    out = []
    add = lambda *a, **k: out.append(tube(*a, **k))
    on = lambda w: r[w]["on"]
    t, st = J.t, stout
    face_front = J.torso @ V(0, 0, 1)
    coat = on("coat")
    top = "coat" if coat else "shirt"
    top_stuff = "wool" if coat else "cloth"
    more = .014 if coat else .004

    # legs and boots
    for s, k in ((1, "l"), (-1, "r")):
        hj, knee, ankle = J.leg[k]
        if on("skirt"):                     # under a skirt only a stockinged shin can ever show
            add("leg_" + k, "trousers", "cloth", [knee, ankle], [(0, .030, .032), (1, .028, .030)], front=V(0, 0, 1))
        else:
            add("leg_" + k, "trousers", "cloth", [hj, knee, ankle],
                [(0, .058 * st, .060 * st), (.45, .043, .045), (.55, .044, .046), (1, .032, .034)], front=V(0, 0, 1))
        shin = unit(knee - ankle)
        add("boot_" + k, "boots", "leather", [ankle + shin * .085, ankle + shin * .03, ankle - V(0, .012, 0)],
            [(0, .045, .048), (.25, .038, .041), (1, .044, .048)], caps=(.15, .6), dens=1.2)
        add("boot_top_" + k, "boots", "leather", [ankle + shin * .098, ankle + shin * .068],
            [(0, .050, .053), (.6, .053, .056), (1, .046, .049)], caps=(.25, .25), rings=12, seg=32, dens=1.3)
        toe = rot("y", s * 9) @ V(0, 0, 1)
        sole = ankle - V(0, .019, 0)
        add("foot_" + k, "boots", "leather", [sole - toe * .018, sole + toe * .034, sole + toe * .082 + V(0, .002, 0)],
            [(0, .040, .028), (.6, .051, .030), (1, .042, .027)], front=V(0, 1, 0), dens=1.2)

    # trunk
    add("seat", "trousers", "cloth", [t(0, -.022, 0), t(0, .070, 0)],
        [(0, .088 * st, .068 * st), (1, .082 * st, .064 * st)], front=face_front, caps=(.7, 0))
    add("trunk", top, top_stuff, [t(0, .060, 0), t(0, .12, 0), t(0, .20, .004), t(0, .262, 0), t(0, .30, 0)],
        [(0, .086 * st + more, .068 * st + more), (.2, .083 * st + more, .066 * st + more),
         (.66, .106 * st + more, .076 * st + more), (.86, .108 + more, .062 + more), (1, .040, .038)], front=face_front)
    add("neck", "skin", "skin", [J.neck - J.torso @ V(0, .02, 0), J.head - J.head_R @ V(0, .05, 0)],
        [(0, .037, .036), (1, .033, .033)], front=face_front)

    # what hangs: the bottom ring grows round the knees
    knees = (J.leg["l"][1] + J.leg["r"][1]) / 2
    spread = np.abs(J.leg["l"][1] - J.leg["r"][1])

    def hang(name, group, stuff, low, flare, arc=None, extra=0.0, **kw):
        waist = t(0, .075, 0)
        end = V(knees[0], max(low * tall, .05) - p.get("crouch", 0) * .3, knees[2] * .7)
        sway = p.get("sway", 0)
        end = end + V(0, 0, sway)
        mid = (waist + end) / 2 + V(0, 0, knees[2] * .12 - sway * .35)
        bx = max(.095 * st + flare, spread[0] / 2 + .05) + extra
        bz = max(.075 * st + flare * .8, spread[2] / 2 + .048) + extra
        add(name, group, stuff, [waist, mid, end],
            [(0, .088 * st + more + extra, .070 * st + more + extra), (.35, .102 * st + more + extra, .082 * st + more + extra),
             (1, bx, bz)], front=face_front, arc=arc, caps=(0, 0), seg=72, rings=40, **kw)
        folds(out[-1], J, waves=3 if name == "apron" else 8, deep=.35 if name == "apron" else 1.25)
        g = out[-1].grid                                   # an uneven hem that swings: a shape, not a tin can
        th = np.arctan2(g[..., 0] - J.hip[0], g[..., 2] - J.hip[2])
        down = np.linspace(0, 1, g.shape[0])[:, None] ** 3
        g[..., 1] += down * ((.008 if name == "apron" else .017) * np.sin(3 * th + 1.1)
                             + p.get("flap", 0) * np.sin(2 * th + .4))
        clear_legs(out[-1], J, .060 * st + extra)

    if on("skirt"):
        hang("skirt", "skirt", "cloth", r["skirt"]["low"], .095)
    if coat:
        low = r["coat"]["low"] if r["coat"]["style"] != "short" else .36
        hang("tails", "coat", "wool", low, .070, arc=(22, 338), extra=.004)
    if on("apron"):
        hang("apron", "apron", "cloth", max(r["skirt"]["low"] if on("skirt") else .2, .1) + .055, .098, arc=(-56, 56), extra=.011)
        add("bib", "apron", "cloth", [t(0, .075, .004), t(0, .16, .006), t(0, .222, .004)],
            [(0, .097 * st + more, .080 * st + more), (.7, .112 * st + more, .086 * st + more), (1, .108 * st, .081 * st)],
            front=face_front, arc=(-40, 40), caps=(0, 0))
        for s in (1, -1):                       # straps from the bib over the shoulders
            add("strap_%d" % s, "apron", "cloth", [t(s * .060 * st, .214, .074 * st), t(s * .058 * st, .252, .060 * st),
                t(s * .048, .283, .026)], [(0, .012, .006), (1, .010, .006)], front=face_front, rings=20, seg=12, dens=1.3, line=.5)
    if on("belt"):
        add("belt", "belt", "leather", [t(0, .062, 0), t(0, .092, 0)],
            [(0, .092 * st + more + .012, .073 * st + more + .013), (1, .092 * st + more + .012, .073 * st + more + .013)],
            front=face_front, caps=(0, 0), rings=8, seg=72, dens=1.5, flow=90)

    # arms and hands
    for s, k in ((1, "l"), (-1, "r")):
        sh, elbow, wrist = J.arm[k]
        in_ = sh + J.torso @ V(-s * .022, -.006, 0)
        add("arm_" + k, top, top_stuff, [in_, sh + (elbow - sh) * .25, elbow, wrist],
            [(0, .030 + more, .032 + more), (.2, .036 + more * .8, .036 + more * .8), (.45, .029 + more * .6, .030 + more * .6),
             (.78, .032 + more * .8, .032 + more * .8), (1, .042 + more, .040 + more)], front=face_front, caps=(1, .05))
        d = unit(wrist - elbow)
        holds = k == "r" and r["thing"]["style"]
        hand(k, wrist, d, unit(V(*p.get("aim", (-.08, 1, .10)))) if holds else None, J.torso @ V(-s, 0, 0), face_front, add)

    head(r, J, add)
    if coat and not on("scarf"):
        for s in (1, -1):
            add("lapel_%d" % s, "coat", "wool", [t(s * .030, .292, .052), t(s * .075, .262, .086 * st), t(s * .050, .200, .100 * st)],
                [(0, .014, .007), (.5, .030, .008), (1, .002, .002)], front=face_front, rings=20, seg=16, dens=1.4, line=.6)
    if on("apron"):
        back = -.078 * st - more
        for s in (1, -1):
            lift = p.get("flap", 0) * s - p.get("sway", 0) * .8
            add("tie_%d" % s, "apron", "cloth", [t(s * .012, .075, back), t(s * .045, .045 + lift * .4, back - .045),
                t(s * .060, -.010 + lift, back - .060 - p.get("sway", 0))], [(0, .010, .007), (.6, .022, .007), (1, .014, .006)],
                front=face_front, rings=20, seg=14, dens=1.3, line=.6)
    if on("scarf"):
        n = J.neck + J.torso @ V(0, .004, .004)
        add("collar", "scarf", "wool", [n - J.torso @ V(0, .022, 0), n + J.torso @ V(0, .018, 0)],
            [(0, .070, .064), (.5, .068, .063), (1, .048, .046)], front=face_front, flow=90, dens=1.3, caps=(.3, .3))
        sw = p.get("lean", 0) * .002 - p.get("sway", 0) * .7
        add("scarf_end", "scarf", "wool", [n + J.torso @ V(-.045, -.008, .055), t(-.066, .21, .100 * st + sw),
                                          t(-.074, .13, .105 * st + sw * 2)],
            [(0, .022, .012), (.6, .031, .009), (1, .030, .006)], front=face_front, dens=1.2)
    things(r, J, p, add)
    return out, J


HEAD = 1.20                       # heads, faces and hats larger than life: a face has to read at game size


def head(r, J, add):
    R, C = J.head_R, J.head
    add = scaled(add, C, HEAD)
    w = lambda x, y, z: C + R @ V(x, y, z)
    front = R @ V(0, 0, 1)
    old = r["body"]["age"] >= 55
    add("head", "skin", "face", [w(0, -.092, .004), w(0, 0, 0), w(0, .097, -.004)],
        [(0, .030, .034), (.12, .050, .058), (.3, .072, .075), (.52, .083, .083), (.74, .078, .082),
         (.9, .056, .062), (1, .014, .016)], front=front, caps=(.7, .5), rings=56, seg=64, dens=2.6, line=.8)
    add("nose", "skin", "skin", [w(0, .004, .078), w(0, -.014, .091), w(0, -.026, .095)],
        [(0, .007, .006), (.6, .011, .010), (1, .013, .010)], front=front, dens=2.6, line=0, rings=14, seg=20)
    for s in (1, -1):
        add("ear_%d" % s, "skin", "skin", [w(s * .083, -.02, -.006), w(s * .089, .004, -.01), w(s * .086, .022, -.01)],
            [(0, .007, .012), (.6, .011, .019), (1, .007, .012)], front=front, dens=2.0, line=.7, rings=12, seg=18)

    def on_skull(az, el, lift):
        a, e = np.radians(az), np.radians(el)
        return w((.083 + lift) * np.sin(a) * np.cos(e), (.097 + lift) * np.sin(e), (.083 + lift) * np.cos(a) * np.cos(e))

    hat = r["hat"]["style"]
    style = r["hair"]["style"] or "short"
    if r["hair"]["on"] and style != "none":
        rng = np.random.default_rng(r["seed"]["seed"] + 11)
        def lock(name, pts, wide, thick=.012):
            if hat == "scarf":                              # the kerchief covers the crown: hair starts under its edge
                pts = [(az, min(el, 17 + 15 * np.cos(np.radians(az))), min(lift, .014) if el > 0 else lift) for az, el, lift in pts]
            elif hat:
                pts = [(az, min(el, 52), lift) for az, el, lift in pts]
            add(name, "hair", "hair", [on_skull(*p) for p in pts], [(0, wide * .55, thick * .8), (.4, wide, thick), (.78, wide * .7, thick * .8),
                (1, .0015, .0015)], front=unit(on_skull(pts[1][0], pts[1][1], .02) - C), dens=1.9, line=.32, rings=28, seg=20)

        # the mass of the hair behind: many locks from the crown, the ends curling out and up like brush flicks
        for i, az in enumerate((95, 116, 138, 160, 180, -160, -138, -116, -95)):
            j = rng.uniform(-5, 5, 3)
            low = -30 + j[1] + (6 if i % 2 else -6)
            lock("lock_%d" % i, [(az * .7, 66, .000), (az + j[0], 24, .020), (az * 1.02 + j[2], low + 6, .016),
                                 (az * 1.10 + j[2], low, .044)], rng.uniform(.026, .032))
        # a fringe swept to one side, and a lock before each ear that curls onto the cheek
        fringe = [((38, 70), (8, 54), (-20, 46), (-44, 44)), ((40, 68), (20, 50), (4, 42), (-12, 37)),
                  ((34, 72), (52, 52), (62, 38), (66, 27)), ((-22, 68), (-46, 52), (-60, 36), (-62, 24))]
        for i, path in enumerate(fringe):
            if hat and i == 0:
                path = ((30, 58),) + path[1:]
            lock("fringe_%d" % i, [(az, el + rng.uniform(-2, 2), lift) for (az, el), lift in zip(path, (.0, .016, .016, .010))],
                 (.022, .018, .017, .019)[i])
        for s in (1, -1):
            end = rng.uniform(-6, 4)
            lock("side_%d" % s, [(s * 66, 48, .002), (s * 80, 12, .016), (s * 74, -18 + end, .012), (s * 60, -26 + end, .026)], .019)
            if not hat:
                lock("top_%d" % s, [(s * 20, 80, .0), (s * 70, 62, .020), (s * 100, 34, .018), (s * 112, 14, .040)], .032)
        if style == "bun":
            add("bun", "hair", "hair", [w(0, .045, -.088), w(0, .068, -.112), w(0, .084, -.128)],
                [(0, .034, .032), (.5, .044, .040), (1, .024, .022)], front=R @ V(0, 1, 0), flow=90, dens=1.6, line=.6)
    if r["beard"]["on"]:
        for i, (x, y, long_, wide) in enumerate([(0, -.060, .100, .044), (.033, -.052, .072, .026), (-.033, -.052, .072, .026),
                                                 (.056, -.034, .05, .018), (-.056, -.034, .05, .018)]):
            z = .072 - abs(x) * .45
            add("beard_%d" % i, "hair", "hair", [w(x, y, z - .006), w(x * .95, y - long_ * .45, z + .016),
                w(x * .7, y - long_, z + .004)], [(0, wide * .8, .012), (.35, wide, .022), (1, .004, .004)],
                front=front, dens=1.9, line=.5, rings=24, seg=24)
        for s in (1, -1):
            add("mouth_hair_%d" % s, "hair", "hair", [w(s * .002, -.035, .087), w(s * .025, -.043, .082), w(s * .046, -.062, .064)],
                [(0, .008, .006), (.4, .012, .008), (1, .002, .002)], front=front, dens=2.2, line=.4, rings=16, seg=14)
    if hat == "brim":
        R = R @ rot("z", -7) @ rot("x", -8)                       # worn at a slant
        w = lambda x, y, z: C + R @ V(x, y + .008, z)
        front = R @ V(0, 0, 1)
        add("brim", "hat", "wool", [w(0, .053, -.002), w(0, .063, -.004)], [(0, .146, .150), (1, .137, .140)],
            front=front, caps=(.04, 0), rings=10, seg=64, flow=90, dens=1.1)
        add("brim_top", "hat", "wool", [w(0, .063, -.004), w(0, .069, -.004)], [(0, .138, .141), (1, .084, .084)],
            front=front, caps=(0, 0), rings=10, seg=64, flow=90)
        add("crown", "hat", "wool", [w(0, .062, -.006), w(0, .118, -.014), w(.028, .166, -.052)],
            [(0, .088, .090), (.45, .070, .073), (.75, .062, .064), (1, .030, .034)], front=front, caps=(0, .7),
            flow=90, dens=1.2)
        add("band", "band", "cloth", [w(0, .066, -.006), w(0, .087, -.008)], [(0, .088, .090), (1, .084, .086)],
            front=front, caps=(0, 0), rings=8, seg=64, flow=90, dens=1.4)
    elif hat == "scarf":
        add("kerchief", "hat", "cloth", [w(0, .030, .000), w(0, .066, -.006), w(0, .104, -.014)],
            [(0, .0905, .0945), (.55, .0800, .0860), (1, .040, .048)], front=front, caps=(0, .42), flow=90, dens=1.3, seg=64)
        add("tail", "hat", "cloth", [w(.052, .030, -.096), w(.098, .002, -.122), w(.128, -.048, -.112)],
            [(0, .016, .008), (.55, .024, .008), (1, .002, .002)], front=front, dens=1.3, rings=18, seg=14)
        add("knot", "hat", "cloth", [w(.040, .036, -.082), w(.066, .022, -.108), w(.066, -.040, -.110)],
            [(0, .017, .015), (.4, .030, .012), (1, .010, .005)], front=front, dens=1.3, rings=18, seg=18)


def things(r, J, p, add):
    """What the right hand holds. J.tip: the point effects start from."""
    _, elbow, wrist = J.arm["r"]
    grip = wrist + unit(wrist - elbow) * .030
    J.tip = grip
    kind = r["thing"]["style"]
    if not kind:
        return
    aim = unit(V(*p.get("aim", stand_of(1)["aim"])))
    front = V(0, 0, 1)

    def butt(length):                                  # an upright pole stands on the floor, never through it
        if aim[1] > .2:
            length = min(length, max(.06, (grip[1] - .012) / aim[1]))
        return grip - aim * length

    def pole(name, length, thick=.012):
        neck = grip + aim * length
        add(name, "thing", "wood", [butt(.30), grip, neck], [(0, thick, thick), (1, thick * .9, thick * .9)],
            dens=1.3, rings=50, seg=16)
        return neck

    flat = unit(front - aim * (front @ aim))
    side = unit(np.cross(aim, flat))
    if kind == "lantern":
        tip = pole("pole", .46)
        out_ = unit(V(-1, .06, .2))
        hook = tip + out_ * .085 + V(0, .012, 0)
        add("hook", "thing", "metal", [tip - aim * .006, tip + out_ * .045 + V(0, .038, 0), hook],
            [(0, .007, .007), (1, .006, .006)], dens=2.0, rings=20, seg=12)
        L = hook - V(0, .012, 0)
        J.tip = L - V(0, .056, 0)
        add("cap", "lamp_iron", "metal", [L, L - V(0, .026, 0)], [(0, .008, .008), (1, .042, .042)],
            caps=(.6, 0), dens=2.0, rings=10, seg=24, flow=90)
        add("glass", "lamp", "glow", [L - V(0, .024, 0), L - V(0, .056, 0), L - V(0, .088, 0)],
            [(0, .027, .027), (.5, .036, .036), (1, .027, .027)], caps=(0, 0), dens=2.0, seg=24, rings=16)
        add("tray", "lamp_iron", "metal", [L - V(0, .086, 0), L - V(0, .100, 0)], [(0, .036, .036), (1, .022, .022)],
            caps=(.2, .5), dens=2.0, rings=8, seg=24, flow=90)
        for i, a in enumerate((-55, 30)):
            off = rot("y", a) @ V(0, 0, .036)
            add("bar_%d" % i, "lamp_iron", "metal", [L - V(0, .025, 0) + off * .8, L - V(0, .056, 0) + off * 1.06,
                L - V(0, .088, 0) + off * .8], [(0, .0045, .0045), (1, .0045, .0045)], dens=2.0, rings=14, seg=8, line=.4)
    elif kind == "peel":
        neck = pole("handle", .27)
        add("blade", "thing", "wood", [neck - aim * .008, neck + aim * .045, neck + aim * .135],
            [(0, .014, .008), (.35, .062, .008), (1, .056, .006)], front=flat, dens=1.3)
        J.tip = neck + aim * .135
        if r["thing"].get("loaf"):
            c = neck + aim * .085 + flat * .027
            add("loaf", "bread", "crust", [c - side * .052, c, c + side * .052],
                [(0, .022, .020), (.5, .042, .030), (1, .022, .020)], front=flat, dens=2.0)
    elif kind == "paddle":
        neck = pole("handle", .20)
        add("blade", "thing", "wood", [neck - aim * .008, neck + aim * .09, neck + aim * .20],
            [(0, .013, .010), (.55, .050, .008), (1, .034, .005)], front=flat, dens=1.3)
        J.tip = neck + aim * .20
    elif kind == "ladle":
        neck = pole("handle", .30, .010)
        cup = neck + aim * .050
        add("bowl", "lamp_iron", "metal", [cup + flat * .052, cup, cup - flat * .040],
            [(0, .058, .058), (.55, .047, .047), (1, .016, .016)], front=aim, caps=(0, .7), dens=1.7, flow=90)
        J.tip = neck + aim * .098
    else:                                                  # a staff with a knob
        neck = pole("handle", .46, .013)
        add("knob", "thing", "wood", [neck - aim * .012, neck + aim * .020, neck + aim * .052],
            [(0, .016, .016), (.5, .036, .036), (1, .018, .018)], dens=1.6)
        J.tip = neck + aim * .052
