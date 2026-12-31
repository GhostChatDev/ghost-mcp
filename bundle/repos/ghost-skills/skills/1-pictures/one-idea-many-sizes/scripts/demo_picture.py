#!/usr/bin/env python3
"""Paints the practice picture for many_sizes.py: a woman in a yellow raincoat lifts a lantern by the sea at dusk.

  python3 demo_picture.py demo OUT        writes OUT/lantern.png (1600x1200) and prints the box to keep

Needs Python 3.10, numpy, Pillow.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

KEEP = (.40, .315, .60, .70)                                        # hood, face, arm and lantern


def paint():
    K, W, H = 2, 1600, 1200
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    stops = [(0, (24, 38, 72)), (.24, (58, 74, 116)), (.42, (168, 118, 132)), (.54, (242, 170, 122)), (.60, (255, 206, 150))]
    sky = np.stack([np.interp(y, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], -1) * np.ones((H, W, 1))
    sun = np.exp(-(((x - .74) * 1.33) ** 2 + (y - .585) ** 2) / .022)[..., None]
    a = sky + sun * np.array([70, 62, 30])
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W * K, H * K), Image.BICUBIC)
    d, rng = ImageDraw.Draw(im), np.random.default_rng(4)
    P = lambda pts: [(px * W * K, py * H * K) for px, py in pts]
    for base, amp, col, seed in ((.555, .055, (150, 112, 134), 1), (.575, .042, (108, 88, 120), 5), (.592, .028, (70, 64, 100), 9)):
        t = np.linspace(0, 1, 160)
        ridge = base - amp * (np.sin(t * 5 + seed) * .5 + .5) * (np.sin(t * 13 + seed * 2) * .18 + .82)
        d.polygon(P([*zip(t, ridge), (1, .62), (0, .62)]), fill=col)
    for i in range(150):                                            # the sea, lighter towards the horizon
        v = i / 149
        d.rectangle(P([(0, .605 + v * .2), (1, .605 + (v + .01) * .2 + .002)]), fill=tuple(int(p + (q - p) * v) for p, q in zip((214, 160, 138), (46, 62, 98))))
    for _ in range(260):                                            # light on the water under the sun
        v = rng.random() ** 1.6
        cx, w = .74 + rng.normal(0, .02 + v * .09), .006 + v * .03 * rng.random()
        yy = .608 + v * .19
        d.rounded_rectangle(P([(cx - w, yy), (cx + w, yy + .0012 + v * .003)]), 6, fill=(255, 214, 160) if rng.random() < .7 else (246, 176, 132))
    t = np.linspace(0, 1, 90)
    d.polygon(P([*zip(t, .79 + .012 * np.sin(t * 7)), (1, 1), (0, 1)]), fill=(196, 160, 150))      # foam
    d.polygon(P([*zip(t, .797 + .012 * np.sin(t * 7 + .1)), (1, 1), (0, 1)]), fill=(66, 58, 84))   # wet sand
    d.polygon(P([*zip(t, .87 + .014 * np.sin(t * 5 + 2)), (1, 1), (0, 1)]), fill=(48, 43, 66))
    glow = Image.new("L", im.size, 0)
    ImageDraw.Draw(glow).ellipse(P([(.52, .868), (.66, .888)]), fill=90)
    im.paste((255, 190, 96), mask=glow.filter(ImageFilter.GaussianBlur(44)))
    d = ImageDraw.Draw(im)
    d.ellipse(P([(.405, .905), (.545, .93)]), fill=(34, 30, 50))                                     # shadow
    coat, dark, light = (242, 182, 40), (196, 128, 30), (255, 214, 96)
    d.rounded_rectangle(P([(.447, .84), (.473, .918)]), 20, fill=(38, 48, 66))                       # boots
    d.rounded_rectangle(P([(.482, .84), (.508, .918)]), 20, fill=(48, 60, 80))
    d.rounded_rectangle(P([(.482, .902), (.52, .92)]), 16, fill=(48, 60, 80))
    d.rounded_rectangle(P([(.447, .902), (.486, .92)]), 16, fill=(38, 48, 66))
    d.polygon(P([(.448, .49), (.507, .49), (.52, .62), (.54, .855), (.415, .855), (.434, .62)]), fill=coat)
    d.polygon(P([(.448, .49), (.468, .49), (.452, .855), (.415, .855), (.434, .62)]), fill=dark)       # side away from the light
    d.line(P([(.489, .5), (.499, .85)]), fill=dark, width=5)
    for yy in (.56, .63, .70, .77): d.ellipse(P([(.499 + (yy - .56) * .03, yy), (.505 + (yy - .56) * .03, yy + .008)]), fill=(120, 74, 26))
    d.line(P([(.452, .52), (.431, .60), (.436, .68)]), fill=dark, width=74, joint="curve")             # hanging arm
    d.ellipse(P([(.425, .672), (.447, .704)]), fill=(222, 160, 128))
    d.line(P([(.50, .525), (.538, .505), (.565, .425)]), fill=coat, width=70, joint="curve")           # lifted arm
    d.line(P([(.506, .508), (.537, .489), (.556, .425)]), fill=light, width=9, joint="curve")
    d.ellipse(P([(.553, .392), (.578, .427)]), fill=(236, 176, 142))
    d.ellipse(P([(.438, .362), (.516, .507)]), fill=dark)                                            # hood
    d.ellipse(P([(.446, .364), (.518, .503)]), fill=coat)
    d.ellipse(P([(.469, .388), (.515, .487)]), fill=(70, 40, 42))                                    # hair
    d.ellipse(P([(.476, .398), (.516, .482)]), fill=(240, 184, 150))                                 # face
    d.pieslice(P([(.470, .386), (.518, .455)]), 175, 330, fill=(70, 40, 42))
    d.ellipse(P([(.498, .432), (.5025, .441)]), fill=(48, 30, 38)); d.ellipse(P([(.509, .432), (.5125, .441)]), fill=(48, 30, 38))
    d.arc(P([(.496, .441), (.512, .463)]), 20, 150, fill=(150, 62, 58), width=6)
    d.ellipse(P([(.487, .444), (.496, .455)]), fill=(240, 152, 124))
    halo = Image.new("L", im.size, 0)
    ImageDraw.Draw(halo).ellipse(P([(.50, .36), (.63, .56)]), fill=150)
    im.paste((255, 196, 104), mask=halo.filter(ImageFilter.GaussianBlur(80)))
    d = ImageDraw.Draw(im)
    d.arc(P([(.552, .398), (.580, .46)]), 180, 360, fill=(40, 34, 48), width=7)                       # lantern
    d.rounded_rectangle(P([(.551, .432), (.581, .443)]), 8, fill=(40, 34, 48))
    d.rounded_rectangle(P([(.553, .443), (.579, .50)]), 10, fill=(255, 226, 140))
    d.ellipse(P([(.561, .455), (.571, .492)]), fill=(255, 252, 226))
    for xx in (.553, .5655, .5785): d.line(P([(xx, .443), (xx, .50)]), fill=(40, 34, 48), width=5)
    d.rounded_rectangle(P([(.549, .499), (.583, .511)]), 8, fill=(40, 34, 48))
    for px, py, s in ((.2, .2, 1), (.245, .165, .8), (.27, .225, .7), (.84, .26, .8)):                 # birds
        d.arc(P([(px, py), (px + .018 * s, py + .02 * s)]), 200, 340, fill=(30, 34, 58), width=6)
        d.arc(P([(px + .016 * s, py), (px + .034 * s, py + .02 * s)]), 200, 340, fill=(30, 34, 58), width=6)
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) + rng.normal(0, 2.2, (H, W, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def demo(out):
    """The whole set of many_sizes.py for this picture."""
    from many_sizes import SHAPES, make
    os.makedirs(out, exist_ok=True)
    pic = paint()
    pic.save(os.path.join(out, "lantern.png"))
    items = make(pic, KEEP, out, "Lantern Walk", "Friday 8 pm, Old Harbour")
    sizes = all(Image.open(os.path.join(out, r["name"] + (".jpg" if r["name"] == "print" else ".png"))).size == SHAPES[r["name"]][:2] for r in items)
    return len(items) == 8 and sizes and not any(r["faults"] for r in items)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    os.makedirs(sys.argv[2], exist_ok=True)
    pic = paint()
    pic.save(os.path.join(sys.argv[2], "lantern.png"))
    a = np.asarray(pic.crop([int(v) for v in (KEEP[0] * 1600, KEEP[1] * 1200, KEEP[2] * 1600, KEEP[3] * 1200)])).reshape(-1, 3).astype(int)
    yellow = ((a[:, 0] > 200) & (a[:, 1] > 140) & (a[:, 2] < 110)).mean()
    print("keep", ",".join(map(str, KEEP)), f"yellow in the box {yellow:.0%}")
    sys.exit(0 if yellow > .15 else 1)
