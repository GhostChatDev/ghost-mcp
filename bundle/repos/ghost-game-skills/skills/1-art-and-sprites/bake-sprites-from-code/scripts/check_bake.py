#!/usr/bin/env python3
"""Checks baked frames: python3 scripts/check_bake.py OUT/frames        (exit 1 on a fault)

Reads the folder bake.py or bake.gd wrote: <clip>_NN.png and clips.json ("feet", "height", "clips").
  canvas  every frame has one size, and no clip is missing a picture
  edge    nothing opaque touches the border (else something is cut off)
  foot    in every frame with a foot on the ground, the lowest solid pixel is on the foot line
  halo    the half-clear edge pixels have the colour of the solid ones beside them (no dark or light rim on black or white)
  loop    the step from the last picture to the first is like the other steps
  slide   a planted foot moves back exactly as fast as the game moves the figure ("points": near/far + "planted")
  bleed   the empty pixels beside the figure carry its colour (engines filter them in)
  size    every move is as large as idle, and no frame grows or loses a part
  jump    the middle of the figure does not leap sideways from one frame to the next
  colour  no frame is painted in other colours than the rest
  solid   the body is solid paint, not see-through
  cut     no dead straight hard edge: nothing is sliced off
  hole    no frame has a hole that the frames before and after do not have
  step    in a loop no frame is unlike both its neighbours (a frame of another move slipped in)
A bake whose clips.json says "dark_line" (bake.gd) has a black line drawn round it: the near-black rim is not looked for
and black empty pixels beside it are its own bled colour, so bleed is not looked for either.
NOT checked: a hole or a missing part that is the same in every frame, a wrong pose that is as large and in the same
place in a move that does not loop, whether it is beautiful. Look at sheet_check.png.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

LUM = np.array([0.30, 0.59, 0.11])
# clip against idle: usual area and any one frame; how far the middle moves in one step (share of the height), loop and not;
# one frame's colour against all; see-through paint inside; solid share; a hole that only one frame has; a straight cut
SIZE, FRAME, JUMP_LOOP, JUMP, COLOUR, THIN, SOLID, HOLE, CUT = (.80, 1.25), (.65, 1.5), .04, .25, 35, .015, .65, .006, .22
ODD, RIM = 1.45, .15         # a loop frame unlike both neighbours; a near-black rim on the soft edge


def enclosed(a):
    """The see-through pixels that cannot be reached from the border."""
    clear = a < 128
    seen = np.zeros_like(clear)
    seen[0], seen[-1], seen[:, 0], seen[:, -1] = clear[0], clear[-1], clear[:, 0], clear[:, -1]
    n = -1
    while seen.sum() > n:
        n = seen.sum()
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)) * 4:
            seen |= np.roll(seen, step, axis) & clear
    return clear & ~seen


def longest_cut(a):
    """The longest dead straight hard edge, upright or level: what a slice leaves and a painted edge never does."""
    best = 0
    for arr in (a, a[:, ::-1], a.T, a.T[:, ::-1]):
        run = np.zeros(arr.shape[1])
        for row in (arr >= 250) & (np.roll(arr, 1, 1) == 0):
            run = (run + 1) * row
            best = max(best, run.max())
    return int(best)


def one_figure(clips, frames, height):
    """The same figure, whole, in every frame: size, place, colour, solid paint."""
    bad = []
    ref = frames.get("idle") or next(iter(frames.values()))
    area = lambda f: int((f[..., 3] > 127).sum())
    usual = max(float(np.median([area(f) for f in ref])), 1.0)
    colours = {n: [f[..., :3][f[..., 3] >= 250].mean(0) if (f[..., 3] >= 250).any() else np.zeros(3) for f in v]
               for n, v in frames.items()}
    middle = np.median(np.array([c for v in colours.values() for c in v]), 0)
    for name, v in frames.items():
        loop = clips[name].get("loop")
        sizes = [area(f) / usual for f in v]
        if not SIZE[0] <= np.median(sizes) <= SIZE[1]:
            bad.append(f"size: {name} is {np.median(sizes):.0%} of the figure's size: one camera and one scale for all moves")
        xs = [float(np.nonzero(f[..., 3] > 127)[1].mean()) if area(f) else 0.0 for f in v]
        for i in range(len(v)):
            a = v[i][..., 3]
            if not FRAME[0] <= sizes[i] <= FRAME[1]:
                bad.append(f"size: {name}_{i:02d} is {sizes[i]:.0%} of the figure's size: a part is missing or it grew")
            if (i or loop) and len(v) > 1:
                far = abs(xs[i] - xs[i - 1]) / height
                if far > (JUMP_LOOP if loop else JUMP):
                    bad.append(f"jump: {name}_{i:02d} jumps {far * height:.0f} px sideways from the frame before")
            if np.abs(colours[name][i] - middle).sum() > COLOUR:
                bad.append(f"colour: {name}_{i:02d} has other colours than the rest of the figure")
            mid, clear = (a > 20) & (a < 235), a < 20
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    mid &= ~np.roll(clear, (dy, dx), (0, 1))
            if mid.sum() > THIN * max(area(v[i]), 1) or (a >= 250).sum() < SOLID * max((a > 0).sum(), 1):
                bad.append(f"solid: {name}_{i:02d} is see-through where it should be solid")
            if longest_cut(a) > CUT * height:
                bad.append(f"cut: {name}_{i:02d} has a dead straight edge {longest_cut(a)} px long: sliced off")
        if loop and len(v) > 3:
            q = [premultiplied(f).astype(float) for f in v]
            odd = [float(np.abs(q[i] - q[i - 1]).mean() + np.abs(q[i] - q[(i + 1) % len(q)]).mean()) / 2 for i in range(len(q))]
            if max(odd) > ODD * float(np.median(odd)) + .1:
                bad.append(f"step: {name}_{int(np.argmax(odd)):02d} is unlike both its neighbours: a wrong frame in the loop")
        if len(v) > 2:
            holes = [enclosed(f[..., 3]) for f in v]
            for i in range(len(v) if loop else len(v) - 2):
                j = i if loop else i + 1
                before, after = v[j - 1][..., 3], v[(j + 1) % len(v)][..., 3]
                new = holes[j] & (before > 127) & (after > 127)
                if new.sum() > HOLE * usual:
                    bad.append(f"hole: {name}_{j:02d} has a hole of {int(new.sum())} px that its neighbours do not have")
    return bad


def near_solid(lum, solid, reach=2):
    """The darkest and the lightest solid pixel within `reach` of every place, and where there is any."""
    low, high = np.full(lum.shape, 9.0), np.full(lum.shape, -9.0)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            s, v = np.roll(solid, (dy, dx), (0, 1)), np.roll(lum, (dy, dx), (0, 1))
            low, high = np.where(s, np.minimum(low, v), low), np.where(s, np.maximum(high, v), high)
    return low, high, low < 9


def halo(frames):
    """-> shares of the half-clear edge pixels darker than EVERY solid pixel beside them, and lighter than every one.
    A dark drawn line is itself solid, so it does not count as a rim."""
    dark = light = seen = judged = 0
    for f in frames:
        lum, a = (f[..., :3] / 255.0) @ LUM, f[..., 3]
        low, high, has = near_solid(lum, a >= 250)
        edge = (a > 25) & (a < 200) & has
        here, low, high = lum[edge], low[edge], high[edge]
        bright = low > 0.22                       # beside a near-black line a dark rim cannot be told, nor seen
        dark += int(((here < low * 0.75) & (low - here > 0.06) & bright).sum())
        judged += int(bright.sum())
        light += int((here - high > 0.18).sum())
        seen += int(edge.sum())
    return dark / max(judged, 1), light / max(seen, 1), judged, seen


def premultiplied(f):
    a = f[..., 3:] / 255.0
    return np.dstack([f[..., :3] * a, f[..., 3:]])


def check(folder):
    """-> list of faults, each starting with the name of its check."""
    with open(os.path.join(folder, "clips.json")) as fh:
        data = json.load(fh)
    (fx, fy), height, clips = data["feet"], data.get("height", 150), data["clips"]
    bad, frames, sizes = [], {}, set()
    for name, c in clips.items():
        frames[name] = []
        for i in range(len(c["ticks"])):
            p = os.path.join(folder, f"{name}_{i:02d}.png")
            if not os.path.exists(p):
                bad.append(f"canvas: {name}_{i:02d}.png is missing")
                continue
            f = np.array(Image.open(p).convert("RGBA"))
            sizes.add((f.shape[1], f.shape[0]))
            frames[name].append(f)
    if len(sizes) != 1:
        bad.append(f"canvas: the frames have {len(sizes)} sizes {sorted(sizes)}; one camera means one canvas")
    if bad:
        return bad
    tol = max(1.5, height * 0.012)
    bad += one_figure(clips, frames, height)
    for name, c in clips.items():
        planted = c.get("planted")
        for i, f in enumerate(frames[name]):
            a = f[..., 3]
            if not a.any():
                bad.append(f"canvas: {name}_{i:02d} is empty")
                continue
            if max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) > 0:
                bad.append(f"edge: {name}_{i:02d} touches the border: something is cut off")
            grounded = planted[i] if planted else not c.get("air")
            low = int(np.nonzero((a > 127).any(1))[0].max()) + 1
            if grounded and abs(low - fy) > tol:
                bad.append(f"foot: {name}_{i:02d} stands {low - fy:+d} px from the foot line (allowed {tol:.1f})")
        if c.get("loop") and len(frames[name]) > 2:
            q = [premultiplied(f) for f in frames[name]]
            steps = [float(np.abs(q[i] - q[i - 1]).mean()) for i in range(1, len(q))]
            seam = float(np.abs(q[0] - q[-1]).mean())
            usual = max(steps[:-1])            # not the step into the last picture: it may be the broken one
            limit = usual * 1.4 + 0.15
            if seam > limit:
                bad.append(f"loop: {name} does not close: last to first changes {seam:.2f}, the other steps at most {usual:.2f}")
        if c.get("travel") and not (planted and c.get("points")):
            bad.append(f"slide: {name} travels but lists no 'planted' feet or no 'points': nothing can show that they hold")
        if planted and "points" in c:
            n = len(planted)
            pairs = n if c.get("loop") else n - 1
            for i in range(pairs):
                j = (i + 1) % n
                for foot in set(planted[i]) & set(planted[j]):
                    a, b = c["points"][i].get(foot), c["points"][j].get(foot)
                    if not a or not b:
                        bad.append(f"slide: {name} says '{foot}' is planted but gives no point of that name")
                        continue
                    slip = b[0] - a[0] + c.get("travel", 0.0) * c["ticks"][j]
                    if abs(slip) > tol:
                        bad.append(f"slide: {name} frames {i}->{j}, foot '{foot}' slides {slip:+.1f} px")
            for i in range(n):                              # the points must be where pixels are
                for foot in planted[i]:
                    p = c["points"][i].get(foot)
                    if p:
                        x, y = int(fx + p[0]), int(fy + p[1])
                        box = frames[name][i][max(y - 6, 0):y + 3, max(x - 6, 0):x + 7, 3]
                        if not (box > 127).any():
                            bad.append(f"slide: {name}_{i:02d} has no pixels at the point of foot '{foot}'")
    every = [f for fs in frames.values() for f in fs]
    bare = empty = rim = soft = 0
    for f in every:
        a = f[..., 3]
        beside = (a == 0) & np.logical_or.reduce([np.roll(a, s, x) > 0 for x in (0, 1) for s in (1, -1)])
        bare, empty = bare + int((f[..., :3][beside].sum(1) == 0).sum()), empty + int(beside.sum())
        lum = (f[..., :3] / 255.0) @ LUM
        low, _, has = near_solid(lum, a >= 250)
        edge = (a > 25) & (a < 200) & has & (low > .05)
        rim += int(((lum[edge] < low[edge] * .5) & (low[edge] - lum[edge] > .04)).sum())
        soft += int(edge.sum())
    if soft > 50 and rim > RIM * soft and not data.get("dark_line"):   # a line drawn in black ends black
        bad.append(f"halo: {rim / soft:.0%} of the soft edge is near black beside a lighter figure: a black rim")
    dark, light, judged, seen = halo(every)
    if judged > max(50, 0.2 * seen) and dark > 0.12:   # a figure with a black line all round has no rim to see
        bad.append(f"halo: {dark:.0%} of the edge pixels are darker than the figure beside them: a dark rim "
                   "(made smaller without premultiplying, or premultiplied colour saved as straight)")
    if seen > 50 and light > 0.08:
        bad.append(f"halo: {light:.0%} of the edge pixels are lighter than the figure beside them: a light rim "
                   "(cut out of a light background)")
    if empty and bare > .5 * empty and not data.get("dark_line") and not any(f.startswith("halo") for f in bad):   # a halo fault explains it already
        bad.append(f"bleed: {bare / empty:.0%} of the empty pixels beside the figure are black: bleed the colour outward")
    return bad


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    faults = check(sys.argv[1])
    ran = "canvas, edge, foot, halo, bleed, size, jump, colour, solid, cut, hole, step, loop"
    if not faults:
        with open(os.path.join(sys.argv[1], "clips.json")) as fh:
            if json.load(fh).get("dark_line"):
                ran = ran.replace("halo, bleed", "halo (no near-black rim: black drawn line)")
        clips = json.load(open(os.path.join(sys.argv[1], "clips.json")))["clips"]
        slid = [n for n, c in clips.items() if c.get("planted") and c.get("points")]
        print(f"PASS: {ran}, slide" if slid else f"PASS: {ran}\nnot run: slide (no clip lists planted feet)")
    print("\n".join(faults[:30]), end="\n" if faults else "")
    if faults:
        print(f"FAIL: {len(faults)} faults")
    sys.exit(1 if faults else 0)
