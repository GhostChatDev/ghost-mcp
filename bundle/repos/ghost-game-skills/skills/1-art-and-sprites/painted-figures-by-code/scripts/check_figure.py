#!/usr/bin/env python3
"""Checks painted figures by code. Exits 1 on a fault, and every fault says what to do.
  python3 check_figure.py                      both example recipes
  python3 check_figure.py my.txt --game 120    your recipe, at 120 px from sole to crown
  python3 check_figure.py --controls           breaks a figure fifteen ways: every check must catch its own break
  --out OUT                                    saves a picture with a ring round any pinhole
It cannot say whether the figure is beautiful. Look at it."""
import argparse, os, sys
import numpy as np
from PIL import ImageDraw
from paint_figure import DAY, EXAMPLES, NIGHT, Figure, on_colour, picture
from render import blur, shift

APART, BG_LIKE, SWIM, COOLER, SPIKY, BOXED, SAME_POSE = .060, .45, .040, 1.08, 34, .70, .93
MISSING, FLAT, STATIC, RECOLOUR, LOOSE = .003, .008, .030, .12, .004


def oklab(c):
    lin = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    a = np.array([[.4122, .5363, .0514], [.2119, .6807, .1074], [.0883, .2817, .6300]])
    b = np.array([[.2105, .7936, -.0041], [1.9780, -2.4286, .4506], [.0259, .7828, -.8087]])
    return np.cbrt(lin @ a.T) @ b.T


def groups(res, parts):
    """One name for every pixel: what the eye takes it for."""
    names = sorted({p.group for p in parts} | {"hair"})
    of = np.array([names.index(p.group) for p in parts])
    g = np.where(res["mask"], of[res["piece"]], -1)
    g[res["mask"] & res["hair"]] = names.index("hair")
    return g, names


def parts_apart(res, parts):
    g, names = groups(res, parts)
    lab = oklab(res["albedo"])
    near = {}                                       # (a, b) -> a's pixels that touch b
    for dy, dx in ((0, 3), (3, 0), (0, -3), (-3, 0)):
        other = shift(g, dy, dx, -1)
        for a, b in {(int(x), int(y)) for x, y in zip(g[(g >= 0) & (other >= 0)], other[(g >= 0) & (other >= 0)]) if x != y}:
            near.setdefault((a, b), np.zeros(g.shape, bool))
            near[a, b] |= (g == a) & (other == b)
    faults = []
    for (a, b), m in near.items():
        if a > b or (b, a) not in near or m.sum() < res["px"] * .08:
            continue
        d = np.linalg.norm(lab[m].mean(0) - lab[near[b, a]].mean(0))
        if d < APART:
            faults.append(f"{names[a]} and {names[b]} look alike where they touch ({d:.3f}, needs {APART}): "
                          "give one of them a lighter, darker or other colour")
    return faults


def backgrounds(res, parts=None):
    """The band just inside the outline, against a day and a night colour."""
    mask = res["mask"]
    deep = [mask]
    for _ in range(3):
        m = deep[-1]
        deep.append(m & shift(m, 1, 0, False) & shift(m, -1, 0, False) & shift(m, 0, 1, False) & shift(m, 0, -1, False))
    band = deep[1] & ~deep[3]
    col = res["rgba"][..., :3][band]
    faults = []
    for name, bg in (("day", DAY), ("night", NIGHT)):
        bg = np.array(bg) / 255
        lum = np.array([.2126, .7152, .0722])
        like = (np.abs(col @ lum - bg @ lum) < .12) & (np.linalg.norm(col - bg, axis=1) < .27)
        if like.mean() > BG_LIKE:
            faults.append(f"lost on the {name} background: {like.mean():.0%} of the edge looks like it "
                          f"(at most {BG_LIKE:.0%}); lighten or darken the big colours, or strengthen the rim")
    return faults


def holes(res, parts):
    """Pinholes through the body, and see-through paint inside it. A tiny gap beside a finger or a tool is air."""
    airy = {n for n, p in enumerate(parts) if p.name.startswith(("finger", "thumb", "hand")) or p.group in
            ("thing", "lamp", "lamp_iron")}
    alpha = res["rgba"][..., 3]
    solid = alpha > .5
    H, W = solid.shape
    seen = np.zeros((H, W), bool)
    small = max(4, int((res["px"] * .012) ** 2))
    pinholes, where = 0, []
    for y0, x0 in zip(*np.nonzero(~solid)):
        if seen[y0, x0]:
            continue
        stack, size, edge, beside = [(y0, x0)], 0, False, set()
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop(); size += 1
            edge |= y in (0, H - 1) or x in (0, W - 1)
            for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= a < H and 0 <= b < W:
                    if solid[a, b]:                      # what stands round the gap (the outline has no piece)
                        beside |= set(res["piece"][max(a - 2, 0):a + 3, max(b - 2, 0):b + 3].ravel().tolist())
                    elif not seen[a, b]:
                        seen[a, b] = True; stack.append((a, b))
        if not edge and size <= small and not beside & airy:
            pinholes += 1
            near = sorted({parts[i].name for i in beside if i >= 0})
            where.append((int(x0), int(y0), near))
    inside = blur(solid * 1.0, 3) > .999
    thin = int((inside & (alpha < .98)).sum())
    faults = []
    if pinholes:
        x, y, near = where[0]
        faults.append(f"{pinholes} see-through pinhole(s) in the body, the first at x {x}, y {y} of the {W} x {H} picture "
                      f"between {' and '.join(near) or 'the pieces'}: change the pose a little (less lean or crouch, move that "
                      "hand a few hundredths); --out OUT saves a picture with the place ringed")
        res["marks"] = [(x, y) for x, y, _ in where]
    if thin > res["px"] * .01:                 # a pixel or two half covered beside a finger is not a hole
        faults.append(f"{thin} see-through pixel(s) inside the body: paint must be solid")
    return faults


def eroded(mask, times):
    for _ in range(times):
        mask = mask & shift(mask, 1, 0, False) & shift(mask, -1, 0, False) & shift(mask, 0, 1, False) & shift(mask, 0, -1, False)
    return mask


def painted(res, parts=None):
    """Wherever the body is, there is solid paint: no big hole, no half see-through figure, nothing cut off."""
    inside = eroded(res["mask"], 2)
    missing = float((res["rgba"][..., 3][inside] < .98).mean())
    if missing > MISSING:
        return [f"{missing:.1%} of the body has no solid paint (at most {MISSING:.1%}): a hole, a see-through figure "
                "or a part cut off"]
    return []


def one_shape(res, parts=None):
    """One figure: nothing floats beside it and no paint lies where no piece is."""
    solid = res["rgba"][..., 3] > .5
    mask, grow = res["mask"], res["mask"]
    for _ in range(int(res["px"] * .016) + 3):                       # the outline reaches a little past the body
        grow = grow | shift(grow, 1, 0, False) | shift(grow, -1, 0, False) | shift(grow, 0, 1, False) | shift(grow, 0, -1, False)
    loose = int((solid & ~grow).sum()) / max(int(mask.sum()), 1)
    if loose > LOOSE:
        return [f"paint floats beside the figure ({loose:.1%} of its size, at most {LOOSE:.1%})"]
    left, sizes = solid.copy(), []
    while left.any():
        y, x = np.argwhere(left)[0]
        blob = np.zeros_like(left); blob[y, x] = True
        n = 0
        while blob.sum() > n:
            n = blob.sum()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) * 4:
                blob |= shift(blob, dy, dx, False) & left
        sizes.append(int(n)); left &= ~blob
    sizes.sort(reverse=True)
    if len(sizes) > 1 and sizes[1] > sizes[0] * .005:
        return [f"the figure is in {len(sizes)} separate shapes: join what floats (move the hand to the tool, less flap)"]
    return []


def brushwork(res, parts):
    """The paint varies inside every piece as brush strokes do: neither a flat fill nor noise from pixel to pixel."""
    g, names = groups(res, parts)
    inside = blur(res["mask"] * 1.0, 3) > .999
    a = res["albedo"].mean(2)
    spread = np.sqrt(np.maximum(blur(a * a, 3) - blur(a, 3) ** 2, 0))
    faults = []
    for n, name in enumerate(names):
        m = inside & (g == n)
        if m.sum() > res["px"] * 2 and np.median(spread[m]) < FLAT:
            faults.append(f"{name} is a flat fill: no brush strokes or folds show on it")
    lum = res["rgba"][..., :3].mean(2)
    jump = (np.abs(lum - shift(lum, 0, 1)) + np.abs(lum - shift(lum, 1, 0))) / 2
    if np.median(jump[inside]) > STATIC:
        faults.append(f"the paint is noise from pixel to pixel ({np.median(jump[inside]):.3f}, at most {STATIC})")
    return faults


def same_colours(a, b, parts):
    """What the eye gets in the other pose has the colours it had standing."""
    def hues(res):
        g, names = groups(res, parts)
        inside = blur(res["mask"] * 1.0, 3) > .999
        out = {}
        for n, name in enumerate(names):
            m = inside & (g == n)
            if m.sum() > 200:
                c = res["rgba"][..., :3][m].mean(0)
                out[name] = (c / max(c.sum(), 1e-6), int(m.sum()))
        return out
    x, y = hues(a), hues(b)
    both = [n for n in x if n in y]
    move = sum(np.abs(x[n][0] - y[n][0]).sum() * x[n][1] for n in both) / max(sum(x[n][1] for n in both), 1)
    if move > RECOLOUR:
        return [f"the colours change between poses ({move:.2f}, at most {RECOLOUR}): every pose wears the same paint"]
    return []


def described(fig):
    if not any(fig.r[w]["on"] for w in ("hair", "coat", "shirt", "skirt", "apron", "hat")):
        return ["the recipe describes nobody: give at least hair, a hat or clothes"]
    return []


def strokes_stay(a, b, parts=None):
    """The same place of the same piece must have the same paint in two poses."""
    def table(res):
        m = res["mask"]
        key = (res["piece"][m].astype(np.int64) << 40) + (np.floor(res["u"][m] / 5).astype(np.int64) << 20) \
            + np.floor(res["v"][m] / 5).astype(np.int64)
        keys, at, n = np.unique(key, return_inverse=True, return_counts=True)
        colour = np.stack([np.bincount(at, res["albedo"][m][:, k]) / n for k in range(3)], 1)
        return keys[n >= 3], colour[n >= 3]
    (ka, ca), (kb, cb) = table(a), table(b)
    _, i, j = np.intersect1d(ka, kb, return_indices=True)
    if len(i) < 60:
        return ["the two poses share too little surface to compare: keep the view angles closer"]
    move = float(np.median(np.abs(ca[i] - cb[j]).mean(1)))
    if move > SWIM:
        return [f"the paint swims between poses (middle difference {move:.3f}, at most {SWIM}): "
                "paint on the piece's own grid, never on the screen"]
    return []


def shadows_cool(res, parts):
    """What light did to the paint: in shade it must be bluer than in light."""
    g, names = groups(res, parts)
    k = (res["rgba"][..., 2] + .02) / (res["albedo"][..., 2] + .02) / ((res["rgba"][..., 0] + .02) / (res["albedo"][..., 0] + .02))
    faults, seen = [], 0
    for n, name in enumerate(names):
        lit, dark = (g == n) & (res["lit"] > .85), (g == n) & (res["lit"] < .15)
        if name.startswith("lamp") or lit.sum() < 150 or dark.sum() < 150:
            continue
        seen += 1
        ratio = float(np.median(k[dark]) / np.median(k[lit]))
        if ratio < COOLER:
            faults.append(f"{name}: the shadow side is not cooler than the light side ({ratio:.2f}, needs {COOLER}): "
                          "shade toward blue violet, not toward grey or black")
    return faults if seen else ["no piece has both a lit and a shaded side: check the light direction"]


def black_shape(res, parts=None):
    m = res["mask"]
    edge = m & ~(shift(m, 1, 0, False) & shift(m, -1, 0, False) & shift(m, 0, 1, False) & shift(m, 0, -1, False))
    ys, xs = np.nonzero(m)
    spiky = edge.sum() ** 2 / m.sum()
    boxed = m.sum() / ((np.ptp(ys) + 1) * (np.ptp(xs) + 1))
    if spiky < SPIKY or boxed > BOXED:
        return [f"as a black shape it is a lump (outline {spiky:.0f}, needs {SPIKY}; fills {boxed:.0%} of its box, "
                f"at most {BOXED:.0%}): move arms off the body, part the legs, add a hat or a tool"]
    return []


def poses_differ(stand, other, name):
    def place(res):                                    # feet on the same spot
        out = np.zeros((600, 600), bool)
        x0, _, _, y1 = res["frame"]
        ys, xs = np.nonzero(res["mask"])
        out[np.clip(ys - int(y1 * res["px"]) + 450, 0, 599), np.clip(xs + int(x0 * res["px"]) + 300, 0, 599)] = True
        return out
    a, b = place(stand), place(other)
    same = (a & b).sum() / (a | b).sum()
    if same > SAME_POSE:
        return [f"pose '{name}' has the same black shape as standing ({same:.0%} shared, at most {SAME_POSE:.0%}): "
                "move a hand or foot further out"]
    return []


def renders(fig, game):
    big = {n: fig.draw(n, 420, lines=False) for n in fig.poses}
    small = {n: fig.draw(n, game) for n in fig.poses}
    return big, small


def mark(res, path):
    """The picture with a red ring round every pinhole."""
    im = on_colour(picture(res), (170, 164, 160), 0)
    d = ImageDraw.Draw(im)
    for x, y in res["marks"]:
        d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(230, 20, 40), width=2)
    im.save(path)


def check(fig, game, out=None):
    big, small = renders(fig, game)
    parts = fig.rest
    faults = [f"{fig.name}: {f}" for f in described(fig)]
    for n in fig.poses:
        found = shadows_cool(big[n], parts) + parts_apart(big[n], parts) if n == "stand" else []
        full = fig.draw(n, 420)
        found += holes(full, parts) + painted(full) + one_shape(full) + brushwork(full, parts)
        found += backgrounds(small[n]) + black_shape(small[n])
        if out and full.get("marks"):
            mark(full, os.path.join(out, f"{fig.name}_{n}_holes.png"))
        if n != "stand":
            # the same view for both, so that only the pose differs
            view = fig.poses[n].get("view", 28)
            found += strokes_stay(fig.draw("stand", 420, lines=False, view=view), big[n])
            found += poses_differ(small["stand"], small[n], n)
            found += same_colours(fig.draw("stand", 420, view=view), full, parts)
        faults += [f"{fig.name}/{n}: {f}" for f in found]
    return faults


def controls(fig, game):
    """Each check must fail on a figure broken in exactly its own way."""
    if len(fig.poses) < 2:
        sys.exit(f"{fig.name}: the controls need at least one pose line in the recipe")
    big, small = renders(fig, game)
    parts, name = fig.rest, [n for n in fig.poses if n != "stand"][0]
    good, tiny = big["stand"], small["stand"]
    ok = True

    def say(label, faults):
        nonlocal ok
        ok &= bool(faults)
        print(f"{'caught' if faults else 'MISSED'}  {label}" + (f": {faults[0]}" if faults else ""))

    g, names = groups(good, parts)
    bad = dict(good, albedo=good["albedo"].copy())
    pair = ("coat", "trousers") if "coat" in names else ("shirt", "apron")
    if not all(n in names for n in pair): sys.exit("--controls needs a recipe with a coat and trousers, or a shirt and an apron: try it with one of the examples in recipes/")
    a, b = (names.index(n) for n in pair)
    bad["albedo"][(g == a) | (g == b)] = good["albedo"][g == a].mean(0)
    say("two pieces painted the same", parts_apart(bad, parts))

    bad = dict(tiny, rgba=tiny["rgba"].copy())
    bad["rgba"][..., :3] = np.array(NIGHT) / 255
    say("a figure in the night colour", backgrounds(bad))

    bad = dict(good, rgba=good["rgba"].copy())
    ys, xs = np.nonzero(blur(good["mask"] * 1.0, 6) > .999)
    y, x = ys[len(ys) // 2], xs[len(xs) // 2]
    bad["rgba"][y:y + 3, x:x + 3, 3] = 0
    say("a pinhole in the body", holes(bad, parts))

    def screen_paint(res):                             # brush marks fixed to the screen, not to the body
        yy, xx = np.mgrid[0:res["mask"].shape[0], 0:res["mask"].shape[1]]
        marks = .25 * np.sin(xx / 3.1 + 2 * np.sin(yy / 5.0)) * np.sin(yy / 7.3)
        return dict(res, albedo=np.clip(res["albedo"] + marks[..., None], 0, 1))
    view = fig.poses[name].get("view", 28)
    say("strokes painted on the screen",
        strokes_stay(screen_paint(fig.draw("stand", 420, lines=False, view=view)), screen_paint(big[name])))

    bad = dict(good, rgba=good["rgba"].copy())
    bad["rgba"][..., :3] = good["albedo"] * (.55 + .45 * good["lit"])[..., None]
    say("grey shadows", shadows_cool(bad, parts))

    yy, xx = np.mgrid[0:tiny["mask"].shape[0], 0:tiny["mask"].shape[1]]
    ball = (xx - xx.mean()) ** 2 + (yy - yy.mean()) ** 2 < (min(tiny["mask"].shape) * .45) ** 2
    say("a ball instead of a figure", black_shape(dict(tiny, mask=ball)))
    say("a pose that moves nothing", poses_differ(tiny, tiny, "copy"))

    def changed(res, key):
        return dict(res, **{key: res[key].copy()})
    full = fig.draw("stand", 420)
    ys, xs = np.nonzero(eroded(full["mask"], 12))
    cy, cx = int(np.median(ys)), int(xs[np.abs(ys - int(np.median(ys))) < 2].mean())
    bad = changed(full, "rgba"); bad["rgba"][cy - 14:cy + 14, cx - 14:cx + 14, 3] = 0
    say("a big hole through the body", painted(bad))
    bad = changed(full, "rgba"); bad["rgba"][..., 3] *= .45
    say("a figure half see-through", painted(bad))
    bad = changed(full, "rgba"); bad["rgba"][:int(full["mask"].any(1).argmax()) + 80, :, 3] = 0
    say("head and hat cut off", painted(bad))
    bad = changed(full, "rgba"); bad["rgba"][4:40, 4:40] = 1.0
    say("a block floating beside the figure", one_shape(bad))
    g, names = groups(full, parts)
    bad = changed(full, "albedo")
    for n in range(len(names)):
        if (g == n).any():
            bad["albedo"][g == n] = full["albedo"][g == n].mean(0)
    say("flat fills without brush strokes", brushwork(bad, parts))
    rng = np.random.default_rng(1)
    bad = changed(full, "rgba")
    bad["rgba"][..., :3] = np.clip(bad["rgba"][..., :3] + rng.uniform(-.2, .2, bad["mask"].shape)[..., None], 0, 1)
    say("static noise over the paint", brushwork(bad, parts))
    other = fig.draw(name, 420, view=fig.poses[name].get("view", 28))
    bad = changed(other, "rgba"); bad["rgba"][..., :3] = other["rgba"][..., 2::-1]
    say("red and blue swapped in a pose", same_colours(fig.draw("stand", 420, view=fig.poses[name].get("view", 28)), bad, parts))
    empty = type("Nobody", (), {"r": {w: {"on": False} for w in fig.r if isinstance(fig.r[w], dict)}})
    say("a recipe that holds only a name", described(empty))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recipes", nargs="*")
    ap.add_argument("--game", type=int, default=150, help="pixels from sole to crown in the game (default 150)")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", help="a folder for pictures that mark a fault")
    a = ap.parse_args()
    if a.out:
        os.makedirs(a.out, exist_ok=True)
    if not 40 <= a.game <= 600:
        sys.exit("--game must be 40 to 600")
    figures = [Figure(p) for p in a.recipes or EXAMPLES]
    if a.controls:
        ok = all([controls(f, a.game) for f in figures])
        print("PASS: every check caught its break" if ok else "FAIL: a check let a broken figure through")
        sys.exit(0 if ok else 1)
    faults = [x for f in figures for x in check(f, a.game, a.out)]
    print("\n".join(faults))
    print(f"FAIL: {len(faults)} fault(s)" if faults else f"PASS: {len(figures)} figure(s), every pose")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
