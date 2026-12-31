#!/usr/bin/env python3
"""Lays the frames of a filmed move side by side, compares before and after, finds frozen, jumping and odd frames.
  python3 film_look.py demo OUT                          draws a small hop, bad and mended, and makes all pictures of it
  python3 film_look.py sheet FRAMES OUT.png [fps=60] [cells=15]       contact sheet: pictures, way of the body, change per frame
  python3 film_look.py check FRAMES [fps=60]             the numbers and faults as text and as JSON on the last line
  python3 film_look.py compare BEFORE AFTER OUT.png [fps=60] [cells=8]     the same moments, before above, after below
FRAMES is a folder of .png or .jpg in the order of their names. Needs Python 3.10, numpy, Pillow. Changes nothing in FRAMES."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SMALL = 480                 # frames are measured at this width
HIT_STOP = 0.17             # s: a shorter stop can be meant (a blow), a longer one looks like a hang
PAPER, INK, SOFT, RED, BLUE, GOLD = (24, 26, 34), (236, 236, 228), (140, 146, 160), (240, 84, 76), (88, 160, 232), (250, 190, 90)


def font(size):
    return ImageFont.load_default(size=size)


def read(folder):
    names = sorted(n for n in (os.listdir(folder) if os.path.isdir(folder) else sys.exit(f"{folder}: there is no such folder")) if n.lower().endswith((".png", ".jpg", ".jpeg")))
    if len(names) < 3:
        sys.exit(f"{folder}: needs at least 3 pictures, has {len(names)}")
    first = Image.open(os.path.join(folder, names[0])).size
    small = np.empty((len(names), max(1, round(first[1] * min(1, SMALL / first[0]))), min(SMALL, first[0]), 3), np.int16)
    for i, n in enumerate(names):
        im = Image.open(os.path.join(folder, n)).convert("RGB")
        if im.size != first:
            sys.exit(f"{n}: is {im.size}, the first picture is {first}")
        small[i] = np.asarray(im.resize((small.shape[2], small.shape[1]), Image.BOX))
    return [os.path.join(folder, n) for n in names], small


def near(values, i, reach=4):          # the usual value around i, without i itself
    around = [values[k] for k in range(max(0, i - reach), min(len(values), i + reach + 1)) if k != i]
    return float(np.median(around)) if around else 0.0


def measure(small, fps):
    """All numbers of a film. Steps are counted like frames: step 7 leads from frame 6 to frame 7."""
    n, high, wide = small.shape[:3]
    back = np.median(small[:: max(1, n // 40)], axis=0)                 # what stays: the room, if the camera stands
    seen = np.abs(small - back).max(axis=3) > 26                        # what moves in front of it
    moves = np.array([0.0] + [float((np.abs(small[i] - small[i - 1]).max(axis=2) > 14).mean()) for i in range(1, n)])
    camera = float(np.median(seen.mean(axis=(1, 2)))) > 0.4
    middle = np.full((n, 2), np.nan)
    box = [wide, high, 0, 0]
    for i in range(n):
        ys, xs = np.nonzero(seen[i])
        if len(xs) > 12 and not camera:
            middle[i] = xs.mean(), ys.mean()
            a, b, c, d = np.percentile(xs, 1), np.percentile(ys, 1), np.percentile(xs, 99), np.percentile(ys, 99)
            box = [min(box[0], a), min(box[1], b), max(box[2], c), max(box[3], d)]
    way = np.nan_to_num(np.r_[0.0, np.hypot(*(np.diff(middle, axis=0).T))])
    faults, notes, holds, poses = [], [], [], []
    still = moves < 0.0002
    usual = float(np.median(moves[~still])) if (~still).any() else 1.0
    fault = lambda kind, a, b, says: faults.append({"kind": kind, "from": int(a), "to": int(b), "says": says})
    busy = lambda a, b: int((moves[max(1, a):b] > 0.4 * usual).sum()) >= 2     # is there real movement in these steps?
    i = 1
    while i < n:                                                         # frozen: the same picture again and again
        to = i
        while still[i] and to + 1 < n and still[to + 1]:
            to += 1
        if still[i] and i > 1 and to < n - 1 and to > i:
            if (to - i + 1) / fps > HIT_STOP and busy(i - 3, i) and busy(to + 1, to + 4):
                fault("frozen", i - 1, to, f"frames {i - 1} to {to} are the same picture, {(to - i + 1) / fps:.2f} s, in the middle of a movement: looks like a hang")
            else:
                holds.append(f"{i - 1} to {to}")
        i = to + 1
    for i in range(1, n):
        if i + 1 < n and moves[i] > 0.004:                               # one picture that does not belong here
            over = float((np.abs(small[i + 1] - small[i - 1]).max(axis=2) > 14).mean())
            if over < moves[i] * 0.3 and over < moves[i + 1] * 0.3 and moves[i] > 2 * near(moves, i):
                fault("odd", i, i, f"frame {i} differs from both neighbours, and they are alike: a wrong picture or a flicker")
                continue
        if any(f["kind"] == "odd" and f["from"] == i - 1 for f in faults):
            continue
        if way[i] > 3 * near(way, i) + high * 0.03 or moves[i] > 4 * near(moves, i) + 0.02:
            if way[i] > high * 0.03 and not still[max(1, i - 2):i + 3].any():
                fault("jump", i - 1, i, f"the body jumps {way[i] / high * 100:.0f} % of the picture's height from frame {i - 1} to {i}, usual here: {near(way, i) / high * 100:.1f} %")
            else:
                poses.append(f"{i - 1} to {i}")
    if holds:
        notes.append({"kind": "hold", "frames": holds, "says": f"held pictures, right for a blow that lands, a wind-up or a drawn clip: {', '.join(holds)}"})
    if poses:
        notes.append({"kind": "pose", "frames": poses, "says": f"much changes at once, is that a strike, a flash or a cut you want? {', '.join(poses)}"})
    going = way[way > high * 0.002]
    even = float(going.std() / going.mean()) if len(going) >= 8 else None
    if even is not None and even < 0.25:
        notes.append({"kind": "even", "says": f"the body moves the same way in every frame (spread {even:.2f}): no slow start, no slow end"})
    return {"frames": n, "seconds": round(n / fps, 2), "new_pictures_a_second": round(float((~still[1:]).mean()) * fps, 1), "camera_moves": camera, "spread_of_steps": None if even is None else round(even, 2),
            "faults": faults, "notes": notes, "_moves": moves, "_middle": middle, "_box": box, "_seen": seen}


def view(facts, shape):                # the part of the picture where something happens, wider than high, as shares of the picture
    n, high, wide = shape[:3]
    a, b, c, d = facts["_box"] if not facts["camera_moves"] and facts["_box"][2] > 0 else (0, 0, wide, high)
    edge = 0.1 * (d - b) + 0.03 * high
    a, b, c, d = max(0, a - edge), max(0, b - edge * 1.5), min(wide, c + edge), min(high, d + edge * 1.5)
    if (c - a) < (d - b):
        mid, half = (a + c) / 2, (d - b) / 2
        a, c = max(0, mid - half), min(wide, mid + half)
    return a / wide, b / high, c / wide, d / high


def cell(path, part, width):
    im = Image.open(path).convert("RGB")
    im = im.crop([round(part[0] * im.width), round(part[1] * im.height), round(part[2] * im.width), round(part[3] * im.height)])
    return im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS if im.width > width else Image.NEAREST)


def trail(small, facts, part, width):
    """All bodies over one another, dark blue first and gold last, a dot for the middle of the body in every frame: far dots = fast."""
    n, high, wide = small.shape[:3]
    page = np.median(small[:: max(1, n // 40)], axis=0) * 0.35 if not facts["camera_moves"] else small[n // 2] * 0.4
    for i in range(0, 0 if facts["camera_moves"] else n, max(1, n // 14)):      # a moving camera hides the way of the body
        tone = np.array(BLUE) * (1 - i / n) + np.array(GOLD) * (i / n)
        mask = facts["_seen"][i]
        page[mask] = page[mask] * 0.45 + tone * 0.4
    k = width / ((part[2] - part[0]) * wide)
    im = Image.fromarray(page.clip(0, 255).astype(np.uint8)).crop([round(part[0] * wide), round(part[1] * high), round(part[2] * wide), round(part[3] * high)])
    im = im.resize((width, round(im.height * k)), Image.BICUBIC)
    draw = ImageDraw.Draw(im)
    for i, (x, y) in enumerate(facts["_middle"]):
        if x == x:
            x, y = (x - part[0] * wide) * k, (y - part[1] * high) * k
            draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=tuple(int(a * (1 - i / n) + b * i / n) for a, b in zip(BLUE, GOLD)), outline=INK)
    return im


def bars(facts, width, height):        # how much changes in every frame; red where a fault is
    im = Image.new("RGB", (width, height), (32, 35, 46))
    draw = ImageDraw.Draw(im)
    moves, n = facts["_moves"], facts["frames"]
    top = max(float(np.percentile(moves, 97)), 0.002)
    red = {k for f in facts["faults"] for k in range(f["from"], f["to"] + 1)}
    for i in range(n):
        x = i * width / n
        tall = max(2, min(1.0, moves[i] / top) * (height - 6))
        draw.rectangle([x, height - (height if i in red else tall), x + max(1, width / n - 1.5), height], fill=(92, 40, 44) if i in red else SOFT)
        draw.rectangle([x, height - tall, x + max(1, width / n - 1.5), height], fill=RED if i in red else BLUE)
    return im


def row(files, facts, picks, part, width, fps, gap=8):
    red = {k for f in facts["faults"] for k in range(f["from"], f["to"] + 1)}
    cells = [cell(files[min(i, len(files) - 1)], part, width) for i in picks]
    im = Image.new("RGB", (len(picks) * (width + gap) - gap, cells[0].height + 22), PAPER)
    draw = ImageDraw.Draw(im)
    for k, (i, c) in enumerate(zip(picks, cells)):
        x = k * (width + gap)
        im.paste(c, (x, 0))
        if i in red:
            draw.rectangle([x, 0, x + width - 1, c.height - 1], outline=RED, width=3)
        draw.text((x + 2, c.height + 4), f"{i}   {i / fps:.2f} s" if i < len(files) else "ended", fill=RED if i in red else SOFT, font=font(13))
    return im


def sheet(folder, to, fps=60, cells=15):
    files, small = read(folder)
    facts = measure(small, fps)
    part = view(facts, small.shape)
    across, width = 5, 300
    picks = [round(k * (len(files) - 1) / (cells - 1)) for k in range(cells)]
    rows = [row(files, facts, picks[k:k + across], part, width, fps) for k in range(0, cells, across)]
    wide = across * (width + 8) - 8
    way, lines = trail(small, facts, part, wide // 2 - 4), ["(the camera moves: the way of the body cannot be drawn)"] * facts["camera_moves"] + [f["says"] for f in facts["faults"]] + ["(maybe) " + f["says"] for f in facts["notes"]]
    im = Image.new("RGB", (wide + 24, 24 + sum(r.height + 8 for r in rows) + way.height + 96), PAPER)
    y = 12
    for r in rows:
        im.paste(r, (12, y))
        y += r.height + 8
    im.paste(way, (12, y))
    draw, x = ImageDraw.Draw(im), 12 + wide // 2 + 8
    draw.text((x, y), f"{facts['frames']} frames, {facts['seconds']} s, {facts['new_pictures_a_second']} new pictures a second", fill=INK, font=font(16))
    at = y + 28
    for text in lines or ["no frozen, jumping or odd frames found"]:
        words, line = text.split(), ""
        for w in words + [None]:
            if w is None or draw.textlength(line + " " + w, font=font(15)) > wide // 2 - 20:
                if at < y + way.height - 12:
                    draw.text((x, at), line, fill=SOFT if text.startswith(("(", "no ")) else RED, font=font(15))
                at, line = at + 19, "   " + (w or "")
            else:
                line = (line + " " + w).strip() if line.strip() else w
        at += 5
    y += way.height + 10
    im.paste(bars(facts, wide, 44), (12, y))
    draw.text((12, y + 48), "left: all bodies in one picture, a dot per frame (far apart = fast).  bars: how much changes in each frame, red = look here", fill=SOFT, font=font(13))
    im.save(to)
    return facts


def compare(before, after, to, fps=60, cells=8):
    a, b = (read(f) for f in (before, after))
    facts = [measure(x[1], fps) for x in (a, b)]
    parts = [view(f, x[1].shape) for f, x in zip(facts, (a, b))]
    part = [min(parts[0][0], parts[1][0]), min(parts[0][1], parts[1][1]), max(parts[0][2], parts[1][2]), max(parts[0][3], parts[1][3])]
    last = max(len(a[0]), len(b[0])) - 1
    picks = [round(k * last / (cells - 1)) for k in range(cells)]
    blocks = []
    for word, x, f in (("before", a, facts[0]), ("after", b, facts[1])):
        half = (cells + 1) // 2
        rows = [row(x[0], f, p, part, 230, fps) for p in (picks[:half], picks[half:])]
        w = trail(x[1], f, part, 460)
        high = sum(r.height + 4 for r in rows)
        block = Image.new("RGB", (rows[0].width + w.width + 12, max(high + 68, w.height + 30)), PAPER)
        block.paste(w, (0, 26))
        block.paste(rows[0], (w.width + 12, 26))
        block.paste(rows[1], (w.width + 12, 30 + rows[0].height))
        block.paste(bars(f, rows[0].width, 34), (w.width + 12, high + 28))
        ImageDraw.Draw(block).text((0, 0), f"{word}: {len(f['faults'])} faults, {f['new_pictures_a_second']} new pictures a second", fill=INK, font=font(17))
        blocks.append(block)
    im = Image.new("RGB", (max(b.width for b in blocks) + 24, sum(b.height + 14 for b in blocks) + 12), PAPER)
    im.paste(blocks[0], (12, 12))
    im.paste(blocks[1], (12, 26 + blocks[0].height))
    im.save(to)
    return facts


def tell(facts):
    for word in ("faults", "notes"):
        for f in facts[word]:
            print("FAULT " if word == "faults" else "maybe ", f["says"])
    print(json.dumps({k: v for k, v in facts.items() if k[0] != "_"}))


def main(words):
    given = [w for w in words if w.startswith(("fps=", "cells="))]
    words = [w for w in words if w not in given]
    options = {k: int(v) if v.isdigit() else 0 for k, v in (w.split("=") for w in given)}
    if options.get("fps", 60) < 1 or options.get("cells", 8) < 2: sys.exit("fps must be a whole number from 1, cells a whole number from 2")
    if len(words) == 2 and words[0] == "demo":
        import demo_hop
        sys.exit(demo_hop.run(words[1], sheet, compare, tell))
    if len(words) == 3 and words[0] == "sheet":
        tell(sheet(words[1], words[2], **options))
    elif len(words) == 2 and words[0] == "check":
        tell(measure(read(words[1])[1], options.get("fps", 60)))
    elif len(words) == 4 and words[0] == "compare":
        for name, f in zip(("before", "after"), compare(*words[1:], **options)):
            print(name); tell(f)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
