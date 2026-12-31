#!/usr/bin/env python3
"""Three blows (light, middle, heavy) and a chain of them, drawn from the ONE timing table in blows.py, so you see the numbers move.
  python3 attack.py demo OUT     attack.gif, attack_slow.gif (a quarter of the speed), attack_sheet.png, timings.json, then checks itself (exit 1 if wrong)
Under the picture: one block for each step of 1/60 s. Orange: get ready. Red: it can hit. Blue-green: follow through. Gray: recover."""
import json, math, os, sys
from PIL import Image, ImageDraw
from blows import CHAIN, FOE, KEYS, PARTS, STANCE, TIMES, check, check_motion, go_from, key_at, pictures, pose_of, total
from figure import Stage, add, font, joints, save_gif, way


def smear(name, step, table, start):
    """Where the blade has just been, as points (outer, inner): thin at its tail, wide at the blade. Only from the contact on."""
    t = table[name]
    hit = t["ready"]
    if not hit <= step <= hit + t["strike"]:
        return []
    age = step - hit
    left, wide = [(1, .74), (.62, .55), (.42, .30), (.26, .15), (.18, .10)][min(age + (1 if step == hit + t["strike"] else 0), 4)]
    a = go_from(t)
    points = [joints(pose_of(key_at(name, a + (step - a) * i / 90, table, start))) for i in range(91)]
    spin = [0.0]
    for p, q in zip(points, points[1:]):
        spin.append(spin[-1] + math.dist(p["tip"], q["tip"]))
    tail = spin[-1] - min(spin[-1], 1.75) * left
    kept = [(s, p) for s, p in zip(spin, points) if s >= tail]
    low = [i for i, (_, p) in enumerate(kept[:-12]) if p["tip"][1] < .03]
    kept = kept[low[-1]:] if low else kept               # not along the floor: there it would lose its round shape
    tail, out = kept[0][0], []
    for s, p in kept:
        u = (s - tail) / max(spin[-1] - tail, 1e-6)
        w = wide * u ** .8
        out.append((p["tip"], tuple(o + (i - o) * w for o, i in zip(p["tip"], p["hand_n"]))))
    return out


def draw(name, step, table, start, hit_age=None, size=(330, 214), tall=104, weight=1):
    """hit_age: steps since the last contact, for the post that bends; None: it stands still."""
    st = Stage(*size, tall, size[1] - 34)
    x0 = 112
    tilt, white = 0, False
    if hit_age is not None:
        tilt = (9 + 7 * weight) * (math.cos(max(0, hit_age) * .42) * math.exp(-max(0, hit_age) / 11) if hit_age >= 0 else .55)
        white = hit_age < 0
    foot = (FOE[0], 0)
    up = lambda h: st.at(add(foot, way(180 - tilt, h)), x0)
    st.limbs([(up(.02), up(.92), .030, .030, "#8a5a3c")], "#141a2b")
    st.limbs([(up(.36), up(.76), FOE[1] - .02, FOE[1] - .02, "#ffffff" if white else "#b9785a")], "#141a2b")
    if not white:
        for h in (.42, .56, .70):
            a, b = up(h), up(h)
            st.limbs([((a[0] - 34, a[1]), (b[0] + 34, b[1]), .012, .012, "#6b4433")], "#6b4433", edge=0)
    band = smear(name, step, table, start) if name else []
    if len(band) > 2:
        put = lambda ps: [st.at(p, x0) for p in ps]
        outer, inner = [o for o, _ in band], [i for _, i in band]
        rim = [tuple(o + (i - o) * .16 for o, i in zip(*b)) for b in band]
        st.poly(put(outer) + put(inner)[::-1], "#d9ecf2")
        st.poly(put(outer) + put(rim)[::-1], "#5fc3c9")
    p = key_at(name, step, table, start) if name else start
    st.figure(pose_of(p), x0)
    if hit_age is not None and hit_age < 1:              # a small star on the post, where the blade touched it
        tip = joints(pose_of(KEYS[name]["contact"]))
        cx, cy = up(tip["tip"][1] * .8 + tip["hand_n"][1] * .2)
        cx, big = cx - .085 * st.k, (.13 + .05 * weight) * st.k * (1 if hit_age < 0 else .6)
        for r, c in ((big, "#ff9a3d"), (big * .62, "#fff6d8")):
            st.poly([(cx + math.cos(i * math.pi / 8 + .2) * r * (1 if i % 2 == 0 else .34) * (1 if i % 4 == 0 else .7), cy + math.sin(i * math.pi / 8 + .2) * r * (1 if i % 2 == 0 else .34) * (1 if i % 4 == 0 else .7)) for i in range(16)], c)
    return st


def bar(im, table, names, now, words):
    """The table as coloured blocks under the picture, one block a step, with a pointer."""
    d, w, y = ImageDraw.Draw(im), 5, im.height - 21
    x = 12
    d.text((12, 8), words, font=font(13), fill="#e9eef8")
    for i, (n, end) in enumerate(names):
        t, s = table[n], 0
        for part, colour in PARTS.items():
            for _ in range(t[part]):
                if s < end:
                    on = now == (i, s)
                    d.rectangle((x, y - (4 if on else 0), x + w - 2, y + 9 + (4 if on else 0)), fill="#ffffff" if on else colour)
                    x += w
                s += 1
    return im


def play(table, names, words):
    """All pictures of one blow or a chain, with how long each stands."""
    ims, steps, start, since, weight = [], [], STANCE, None, 1
    ends = [(n, total(table[n]) if i == len(names) - 1 else table[n]["next"]) for i, n in enumerate(names)]
    rest = bar(draw(None, 0, table, STANCE).done(), table, ends, None, words)
    ims.append(rest); steps.append(16)
    for i, (n, end) in enumerate(ends):
        t = table[n]
        for s in range(end):
            hit = s == t["ready"]
            if hit:
                weight, since = 1 + CHAIN.index(n), -1
            im = draw(n, s, table, start, since, weight=weight).done()
            ims.append(bar(im, table, ends, (i, s), words)); steps.append(1 + (t["freeze"] if hit else 0))
            since = None if since is None else since + 1
        start = key_at(n, end, table, start)
    for i in range(14):                                  # the post comes to rest
        ims.append(bar(draw(None, 0, table, STANCE, since + i + 2, weight=weight).done(), table, ends, None, words)); steps.append(1)
    ims.append(rest); steps.append(14)
    return ims, steps


def sheet(table, path):
    rows = {n: pictures(table[n]) for n in table}
    w, h, cut = 250, 212, 18
    big = Image.new("RGB", (w * max(map(len, rows.values())), h * len(rows)), "#1b2234")
    d = ImageDraw.Draw(big)
    for y, (n, marks) in enumerate(rows.items()):
        t = table[n]
        for x, (s, held) in enumerate(marks):
            im = draw(n, s, table, STANCE, None if s < t["ready"] else s - t["ready"] - 1, size=(330, 222), tall=100, weight=1 + CHAIN.index(n) if n in CHAIN else 1).done()
            big.paste(im.crop((cut, 16, cut + w - 4, 16 + h - 24)), (x * w, y * h))
            part = "ready" if s < t["ready"] else "strike" if s < t["ready"] + t["strike"] else "follow" if s < t["ready"] + t["strike"] + t["follow"] else "recover"
            d.rectangle((x * w, y * h + h - 24, x * w + w - 5, y * h + h - 6), fill=PARTS[part])
            d.text((x * w + 6, y * h + h - 24), f"{n}  {'contact' if s == t['ready'] else part}  {held} step{'s' if held > 1 else ''}" + (f" + {t['freeze']} freeze" if s == t["ready"] else ""), font=font(13), fill="#141a2b")
    big.quantize(64, dither=0).save(path, optimize=True)


def main(argv):
    if len(argv) != 2 or argv[0] != "demo":
        sys.exit(__doc__)
    out = argv[1]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "timings.json"), "w", encoding="utf-8") as f:
        json.dump(TIMES, f, indent=1)
    ims, steps = [], []
    for names, words in ((["light"], "light"), (["middle"], "middle"), (["heavy"], "heavy"), (CHAIN, "chain: light, middle, heavy")):
        a, b = play(TIMES, names, words)
        ims += a; steps += b
    save_gif(os.path.join(out, "attack.gif"), ims, steps)
    save_gif(os.path.join(out, "attack_slow.gif"), ims, steps, 80)
    sheet(TIMES, os.path.join(out, "attack_sheet.png"))
    length = sum(TIMES[n]["next"] or total(TIMES[n]) for n in CHAIN) + sum(TIMES[n]["freeze"] for n in CHAIN)
    print(f"chain   {length} steps with freezes, {length / 60:.2f} s")
    bad = check(TIMES) + check_motion(TIMES)
    worse = {**TIMES, "heavy": {**TIMES["heavy"], "ready": 3}}
    if not check(worse):
        bad.append("the check does not notice a heavy blow without a wind-up")
    print("\n".join(bad) or "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
