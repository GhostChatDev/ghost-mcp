#!/usr/bin/env python3
"""A hero with ponytail and scarf, and one with coat and tail: all of it moves by itself, nobody draws it.
  python3 cloth.py demo OUT      cloth.gif (stands, runs, jumps, lands, stands), run_baked.png and .json (hair and scarf baked into 8 see-through
                                 pictures of a run), strip.png (what to look at), then checks length, rest, body and 30 against 60 pictures a second"""
import json, math, os, sys
from PIL import Image, ImageDraw
import moves as M
from chain import KINDS, STEP, Chain, inside
from figure import HEAD, TORSO, Stage, add, font, joints, save_gif, tone, way

SPEED = 4.2
WEAR = {"first": ["ponytail", "scarf_2", "scarf"], "second": ["tail", "coat_far", "coat"]}
LOOKS = {"first": {}, "second": {"hair": "#c96f3a", "cloth": "#e8a33d", "leg": "#5a6b8f"}}


def place(pose):
    """Where each chain is fastened, how far that place is turned, and the round pieces of the body it may not enter. In body heights."""
    j = joints(pose)
    lean, head = pose["lean"], pose.get("head", 0)
    spine = lambda u, back: add(add(j["hip"], way(180 - lean, TORSO * u)), way(-90 - lean, back))
    at = {"ponytail": (add(j["head"], way(-105 - head, HEAD * 1.12)), -head), "scarf": (spine(.97, .070), -lean), "scarf_2": (spine(.95, .072), -lean),
          "coat": (spine(.10, .012), -lean * .5), "coat_far": (spine(.10, -.006), -lean * .5), "tail": (spine(.04, .062), -lean)}
    return at, [(j["head"], j["head"], HEAD * .95), (add(j["hip"], way(180 - lean, .05)), j["chest"], .066)]


def story():
    """(pose, x, y) for every step of 1/60 s: stands, runs, stops, jumps, lands, stands."""
    out, x, u, old = [], 0.0, 0.0, None
    def put(n, pose_at, speed=lambda k: 0, height=lambda k: 0, blend=0):
        nonlocal x, u, old
        start = old
        for k in range(n):
            x += speed(k) / 60
            u += speed(k) / 60 / M.STRIDE
            p = pose_at(k)
            if start and k < blend:
                p = M.mix(start, p, (k + 1) / (blend + 1))
            old = p
            out.append((p, x, height(k)))
    calm = lambda k: M.idle(k / 54 % 1)
    up, down = 20, 17
    h = lambda k: 1.3 * (1 - (1 - (k + 1) / up) ** 2) if k < up else 1.3 * (1 - ((k + 1 - up) / down) ** 2)
    put(30, calm)
    put(75, lambda k: M.run(u), lambda k: SPEED * min(1, (k + 1) / 6), blend=5)
    put(3, lambda k: M.CROUCH, lambda k: SPEED, blend=2)
    put(4, lambda k: M.TAKEOFF, lambda k: SPEED, h, 3)
    put(9, lambda k: M.RISE, lambda k: SPEED, lambda k: h(k + 4), 4)
    put(10, lambda k: M.APEX, lambda k: SPEED, lambda k: h(k + 13), 6)
    put(14, lambda k: M.FALL, lambda k: SPEED, lambda k: h(k + 23), 6)
    put(7, lambda k: M.LAND, lambda k: max(0, 1.2 - .5 * k), blend=2)
    put(6, lambda k: M.UP, blend=3)
    put(82, lambda k: calm(k), blend=8)
    return out


def shift(body, x, y):
    return [((a[0] + x, a[1] + y), (b[0] + x, b[1] + y), r) for a, b, r in body]


def wind_at(t):
    """A light breeze from the front that swells and fades. 0 = still air."""
    return (-.55 * (1 + .5 * math.sin(t * 1.9) + .3 * math.sin(t * 4.3)), 0)


def follow(steps, names, every=1, wind=wind_at, step=None, warm=90, beat=21.0):
    """The chains along the story. every 2 = only every second step is seen, as with 30 pictures a second."""
    pose, x, y = steps[0]
    at, body = place(pose)
    c = {n: Chain(n, add(at[n][0], (x, y)), at[n][1], step or STEP, beat) for n in names}
    out = []
    for i in range(-warm, len(steps), every):
        pose, x, y = steps[max(i, 0)]
        at, body = place(pose)
        body = shift(body, x, y)
        for n in names:
            c[n].move(every / 60, add(at[n][0], (x, y)), at[n][1], body, wind(i / 60), 1, .03)
        if i >= 0:
            out.append(({n: list(c[n].p) for n in names}, body, i))
    return out


def ribbon(st, pts, kind, x0, flip=False, look=None):
    """A band along the points, as wide as the table says: dark edge, colour, light on top."""
    k = KINDS[kind]
    line, wide = [], []
    for i in range(len(pts) - 1):                            # a smooth line through all points
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for n in range(6):
            t = n / 6
            line.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
            wide.append(k["wide"][i] + (k["wide"][i + 1] - k["wide"][i]) * t)
    line.append(pts[-1]); wide.append(k["wide"][-1])
    p = [st.at(q, x0, flip) for q in line]
    side = []
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
        n = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        side.append((-(b[1] - a[1]) / n, (b[0] - a[0]) / n))
    band = lambda more, lo=-1, hi=1: [(q[0] + s[0] * (w * hi + more) * st.k, q[1] + s[1] * (w * hi + more) * st.k) for q, s, w in zip(p, side, wide)] + \
                                     [(q[0] + s[0] * (w * lo - more) * st.k, q[1] + s[1] * (w * lo - more) * st.k) for q, s, w in zip(p[::-1], side[::-1], wide[::-1])]
    e = (.013 + (0 if k.get("flat") else wide[-1])) * st.k
    colour = k["colour"]
    if k.get("flat"):                                        # the dark edge goes round the end too
        q, s, w = p[-1], side[-1], wide[-1] + .013
        d = (s[1] * .013 * st.k, -s[0] * .013 * st.k)
        st.poly([(q[0] + s[0] * w * st.k, q[1] + s[1] * w * st.k), (q[0] - s[0] * w * st.k, q[1] - s[1] * w * st.k), (q[0] - s[0] * w * st.k + d[0], q[1] - s[1] * w * st.k + d[1]), (q[0] + s[0] * w * st.k + d[0], q[1] + s[1] * w * st.k + d[1])], "#141a2b")
    st.poly(band(.013), "#141a2b")
    st.poly(band(0), tone(colour, .80))
    st.poly(band(-.006, -.35, .75) if (p[-1][0] < p[0][0]) != flip else band(-.006, -.75, .35), tone(colour, 1.0))


def dress(st, pose, chains, who, x0, flip=False):
    """The figure with its chains at the right depth: far things behind him, the near coat over the legs and under the front arm."""
    def behind(j):
        for n in WEAR[who]:
            if n != "coat":
                ribbon(st, chains[n], n, x0, flip)
    def between(j):
        if "coat" in chains:
            ribbon(st, chains["coat"], "coat", x0, flip)
            st.limbs([(j["hip"], j["hip"], .058, .058, KINDS["coat"]["colour"])], KINDS["coat"]["colour"], edge=0)
        if "scarf" in chains:                                # the scarf goes round the neck
            a, b = st.at(chains["scarf"][0], x0, flip), j["shoulder_n"]
            f = (b[0] + (b[0] - a[0]) * .75, b[1] - .012 * st.k)
            st.limbs([((a[0], a[1] - .012 * st.k), f, .034, .034, KINDS["scarf"]["colour"])], "#141a2b")
    return st.figure(pose, x0, flip, LOOKS[who], behind, between)


def film(steps, both, path, tall=128):
    w, h, ims = 300, 250, []
    for i, (pose, x, y) in enumerate(steps):
        big = Image.new("RGB", (w * 2, h))
        for n, who in enumerate(WEAR):
            up = max(0, y - .15)                              # the camera follows him up a little later
            st = Stage(w, h, tall, h - 34 + up * tall, ss=3)
            for m in range(-3, 6):
                gx = (150 + (m * .5 - x % .5) * tall) * 3
                st.d.rectangle((gx, st.ground, gx + 6, st.ground + 24), fill="#46557a")
            chains = {k: [(a - x, b) for a, b in v] for k, v in both[who][i][0].items()}
            st_pose = dict(pose)
            keep = st.ground
            for_body = {k: [(a, b - y) for a, b in v] for k, v in chains.items()}
            st.ground -= y * st.k
            dress(st, st_pose, for_body, who, 165)
            st.ground = keep
            big.paste(st.done(), (n * w, 0))
        ims.append(big)
    save_gif(path, ims, [1] * len(ims))
    return ims


def bake(out, tall=64):
    """The run as 8 pictures with hair and scarf in them. The chain runs some rounds first, so the last picture fits the first."""
    round_, names = round(M.STRIDE / SPEED * 60), WEAR["first"]
    speed = M.STRIDE * 60 / round_
    steps = [(M.run(i / round_), i * speed / 60, 0) for i in range(round_ * 7)]
    # the wave in the air must fit the round as well, or the loop jumps: here two waves for each round
    got = follow(steps, names, wind=lambda t: (0, 0), warm=0, beat=2 * math.pi * 2 / (round_ / 60))
    a, b = [{n: [(x - steps[i][1], y) for x, y in got[i][0][n]] for n in names} for i in (round_ * 5, round_ * 6)]
    gap = max(math.dist(p, q) for n in names for p, q in zip(a[n], b[n]))
    cw, ch, fx, fy = 120, 88, 74, 80
    sheet = Image.new("RGBA", (cw * 8, ch), (20, 26, 43, 0))
    for i in range(8):
        k = round_ * 5 + round(i * round_ / 8)
        st = Stage(cw, ch, tall, fy, back=None)
        dress(st, steps[k][0], {n: [(x - steps[k][1], y) for x, y in got[k][0][n]] for n in names}, "first", fx)
        sheet.paste(st.done(), (i * cw, 0))
    sheet.save(os.path.join(out, "run_baked.png"), optimize=True)
    with open(os.path.join(out, "run_baked.json"), "w", encoding="utf-8") as f:
        frames = [{"x": i * cw, "y": 0, "w": cw, "h": ch, "px": fx, "py": fy, "ms": round(round_ * 1000 / 60 / 8, 1)} for i in range(8)]
        json.dump({"image": "run_baked.png", "frames": frames, "clips": {"run": {"frames": list(range(8)), "loop": True}}, "cell": [cw, ch], "feet": [fx, fy], "tall": tall, "pictures": 8, "stride_px": M.STRIDE * tall}, f)
    edge = any(sheet.crop((i * cw, 0, i * cw + 1, ch)).getchannel("A").getextrema()[1] for i in range(8))
    return gap, edge


def apart(a, b):
    """How far the same points lie apart in two films at the times both have: mean, and the limit that 95 of 100 keep."""
    by = {i: p for p, _, i in b}
    d = sorted(math.dist(p, q) for pts, _, i in a if i in by for n in pts for p, q in zip(pts[n], by[i][n]))
    return sum(d) / len(d), d[int(len(d) * .95)]


def check(steps, both, gap, edge):
    bad, names = [], list(KINDS)
    film_ = [(dict(a[0], **b[0]), a[1], a[2]) for a, b in zip(both["first"], both["second"])]
    long = max(abs(math.dist(p, q) / (KINDS[n]["long"] / KINDS[n]["links"]) - 1) for c, _, _ in film_ for n in c for p, q in zip(c[n], c[n][1:]))
    deep = max(inside(p, body) for c, body, _ in film_ for n in ("ponytail", "scarf", "scarf_2", "tail") for p in c[n][1:])
    still = [(M.idle(0), 0, 0)] * 150
    pushed = [(M.run(i / 30), i * SPEED / 60, 0) for i in range(60)]
    end = pushed[-1][1]
    rest = follow(pushed + [(p, end, 0) for p, _, _ in still], names, wind=lambda t: (0, 0))
    late = max(math.dist(p, q) for n in names for p, q in zip(rest[-1][0][n], rest[-30][0][n]))
    one, other = follow(steps, names), {}
    for fps in (30, 20, 15):
        other[fps] = apart(one, follow(steps, names, 60 // fps))
    plain = apart(follow(steps, names, 1, step=1 / 60), follow(steps, names, 2, step=1 / 30))
    print(f"longest error of a link {long:.2%}, deepest point in head or chest {deep:.3f} body heights, movement in the last half second at rest {late:.4f}")
    for fps, (mean, most) in other.items():
        print(f"{fps} against 60 pictures a second: mean {mean:.3f}, 95 of 100 points within {most:.3f} body heights")
    print(f"30 against 60 without fixed small steps (one step a picture): mean {plain[0]:.3f}, 95 of 100 within {plain[1]:.3f}")
    print(f"baked run: first and last picture {gap:.3f} apart")
    for ok, words in ((long < .001, "links change their length"), (deep < .006, "a chain goes through the body"), (late < .004, "it does not come to rest"),
                      (other[30][0] < .010 and other[30][1] < .06, "30 and 60 pictures a second look different"), (plain[0] > other[30][0] * 3, "the small steps bring nothing"),
                      (gap < .02, "the baked run does not close"), (not edge, "a baked picture is cut off")):
        if not ok:
            bad.append(words)
    return bad


def main(argv):
    if len(argv) != 2 or argv[0] != "demo":
        sys.exit(__doc__)
    out = argv[1]
    os.makedirs(out, exist_ok=True)
    steps = story()
    both = {who: follow(steps, names) for who, names in WEAR.items()}
    ims = film(steps, both, os.path.join(out, "cloth.gif"))
    strip = Image.new("RGB", (600 * 2, 250 * 4))
    marks = [("stands", 20), ("sets off: everything stays behind", 36), ("runs", 90), ("goes up: all is pulled down", 110), ("falls: it flies up", 143), ("lands: it still falls", 150), ("whips past", 158), ("rests", 235)]
    for i, (words, k) in enumerate(marks):
        im = ims[k].copy()
        ImageDraw.Draw(im).text((10, 8), words, font=font(15), fill="#e9eef8")
        strip.paste(im, (i % 2 * 600, i // 2 * 250))
    strip.quantize(128, dither=0).save(os.path.join(out, "strip.png"), optimize=True)
    bad = check(steps, both, *bake(out))
    print("\n".join(bad) or "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
