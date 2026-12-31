#!/usr/bin/env python3
"""Draws a set of short effects for a game: sparks, slash, guard, hurt, rings, dust and a gun flash.
  python3 sparks.py demo OUT [TALL]     fx.png and fx.json (see-through sheet for the game), look.png (beside a hero, on dark and light),
                                        busy.png (many hits at once: all of it, and with less), fx.gif, then checks itself (exit 1 if wrong)
TALL = height of your hero in px, 32 to 400, 64 if left out. All sizes are parts of it. Times are steps of 1/60 second."""
import json, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFont
from shapes import KINDS, draw


def less(name, nth):
    """Many hits at once: nth = how many effects began in the last 10 steps before this one. Gives (what to show, size), or None."""
    if nth == 0:
        return name, 1.0
    if name.startswith(("dust", "ring")):
        return None
    return (name, .7) if nth < 3 else ("spark_light", .8) if name.startswith("spark") else None


def body(d, x, ground, tall, colour):
    """Only a shape, to see the size."""
    d.rounded_rectangle((x - tall * .13, ground - tall * .78, x + tall * .13, ground), tall * .11, fill=colour)
    d.ellipse((x - tall * .12, ground - tall, x + tall * .12, ground - tall * .76), fill=colour)


def offset(kind, half):
    """From the point where it happens to the middle of the picture, in px: dust stands on the ground, a flash begins at the muzzle."""
    return [round(half * v, 1) for v in {"gun_flash": (.95, 0), "dust_land": (0, -.46), "dust_step": (0, -.55)}.get(kind, (0, 0))]


def middle(kind, x, ground, tall, half):
    """Where the middle of the picture goes for a hero who stands at x."""
    side = {"contact": (.50, .55), "body": (0, .55), "muzzle": (.30, .56), "feet": (0, 0)}[KINDS[kind][3]]
    y = ground - side[1] * tall
    ox, oy = offset(kind, half)
    return x + side[0] * tall + ox, y + oy


def make(out, tall):
    cell = int(tall * 1.5 * 1.08 + 5) // 4 * 4
    pics = {k: [draw(k, i, cell, v[1] * tall / 2) for i in range(len(v[2]))] for k, v in KINDS.items()}
    sheet = Image.new("RGBA", (cell * 7, cell * len(KINDS)), (0, 0, 0, 0))
    font, gap = ImageFont.load_default(max(11, tall // 5)), int(cell * .98)
    look = Image.new("RGB", (gap * 14 + 150, gap * len(KINDS)), "#2b3550")
    d = ImageDraw.Draw(look)
    d.rectangle((130 + gap * 7, 0, look.width, look.height), fill="#d7dbe0")
    for y, (k, v) in enumerate(KINDS.items()):
        ground = y * gap + gap * .84
        d.text((8, y * gap + gap * .4), f"{k}\n{v[0]}\n{sum(v[2])} steps", font=font, fill="#e9eef8")
        for x, im in enumerate(pics[k]):
            sheet.paste(im, (x * cell, y * cell))
            for right in (0, 7):                             # once on dark, once on light
                cx = 130 + gap * (x + right) + gap * .42
                body(d, cx, ground, tall, "#a2acc0" if right else "#5b6d94")
                mx, my = middle(k, cx, ground, tall, v[1] * tall / 2)
                look.paste(im, (int(mx - cell / 2), int(my - cell / 2)), im)
    sheet.save(os.path.join(out, "fx.png"), optimize=True)
    look.save(os.path.join(out, "look.png"), optimize=True)
    # "frames" and "clips": the form all our tools read; px, py = the point where it happens. The rest is for fx_player.gd.
    frames, clips = [], {}
    for y, (k, v) in enumerate(KINDS.items()):
        ox, oy = offset(k, v[1] * tall / 2)
        clips[k] = {"frames": list(range(len(frames), len(frames) + len(v[2]))), "loop": False}
        frames += [{"x": x * cell, "y": y * cell, "w": cell, "h": cell, "px": round(cell / 2 - ox, 1), "py": round(cell / 2 - oy, 1), "ms": round(n * 1000 / 60, 1)} for x, n in enumerate(v[2])]
    with open(os.path.join(out, "fx.json"), "w", encoding="utf-8") as f:
        json.dump({"image": "fx.png", "frames": frames, "clips": clips, "cell": cell, "tall": tall, "kinds": {k: {"row": y, "steps": v[2], "means": v[0], "at": v[3], "offset": offset(k, v[1] * tall / 2)} for y, (k, v) in enumerate(KINDS.items())}}, f, indent=1)
    return pics, cell


def busy(out, pics, cell, tall):
    """Five foes hit within a few steps, with everything and with less(). Returns how much of the foes is hidden in both."""
    w, h, hidden, both = tall * 9, int(tall * 2.4), [], Image.new("RGB", (tall * 9, int(tall * 2.4) * 2 + 4), "#111")
    for row in (0, 1):
        im, cover, foes = Image.new("RGB", (w, h), "#2b3550"), Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
        ground, nth = int(h * .84), 0
        for n in range(6):
            body(ImageDraw.Draw(im), tall * (1.2 + n * 1.35), ground, tall, "#f0b45a" if n == 0 else "#7d6f9e")
            body(ImageDraw.Draw(foes), tall * (1.2 + n * 1.35), ground, tall, 255)
        for n in range(1, 6):
            for k in ("dust_land", "ring_air", "spark_heavy"):
                got = less(k, nth) if row else (k, 1.0)
                nth += k == "spark_heavy"
                if not got:
                    continue
                pic = pics[got[0]][1].resize([int(cell * got[1])] * 2, Image.LANCZOS)
                mx, my = middle(got[0], tall * (1.2 + n * 1.35) - tall * .62, ground, tall, KINDS[got[0]][1] * tall / 2)
                at = (int(mx - pic.width / 2 + (tall * .62 if k == "dust_land" else 0)), int(my - pic.height / 2))
                im.paste(pic, at, pic)
                cover.paste(255, at, pic)
        hidden.append(ImageChops.multiply(cover, foes).histogram()[255] / foes.histogram()[255])
        ImageDraw.Draw(im).text((8, 6), ("less(): the first in full, the others small" if row else "everything for each hit") + f", {hidden[-1]:.0%} of the bodies hidden", font=ImageFont.load_default(14), fill="#e9eef8")
        both.paste(im, (0, row * (h + 4)))
    both.save(os.path.join(out, "busy.png"), optimize=True)
    return hidden


def film(out, pics, cell, tall):
    """All kinds beside each other, again and again; a step is shown 20 ms."""
    ims, cols, gap = [], 4, int(cell * 1.15)
    for step in range(0, 44):
        im = Image.new("RGB", (gap * cols, gap * 3), "#2b3550")
        for n, (k, v) in enumerate(KINDS.items()):
            x, ground, s = gap * (n % cols) + gap * .38, gap * (n // cols) + gap * .84, step - 6
            body(ImageDraw.Draw(im), x, ground, tall, "#5b6d94")
            i = next((i for i in range(len(v[2])) if s < sum(v[2][:i + 1])), None)
            if s >= 0 and i is not None:
                mx, my = middle(k, x, ground, tall, v[1] * tall / 2)
                im.paste(pics[k][i], (int(mx - cell / 2), int(my - cell / 2)), pics[k][i])
        ims.append(im)
    ims[0].save(os.path.join(out, "fx.gif"), save_all=True, append_images=ims[1:], duration=20, loop=0)


def check(pics, cell, hidden, tall):
    bad = []
    for k, v in KINDS.items():
        mass = [sum(a * n for a, n in enumerate(im.getchannel("A").histogram())) / 255 / tall ** 2 for im in pics[k]]
        box = [im.getbbox() for im in pics[k]]
        size = max(max(b[2] - b[0], b[3] - b[1]) for b in box if b) / tall
        edge = any(b and (b[0] < 1 or b[1] < 1 or b[2] > cell - 1 or b[3] > cell - 1) for b in box)
        print(f"{k:12} {len(mass)} pictures, {sum(v[2]):2} steps, {size:.2f} body heights, colour filled " + " ".join(f"{m:.2f}" for m in mass))
        for ok, words in ((4 <= len(mass) <= 8, "4 to 8 pictures are right"), (not edge, "is cut off at the edge of its cell"), (size < 1.6, "is bigger than 1.6 body heights"),
                          (k.startswith("ring") or mass.index(max(mass)) <= len(mass) // 3 + (k == "dust_land"), "must be biggest at its beginning"), (mass[-1] < max(mass) * .45, "must be nearly gone in its last picture"),
                          (sum(v[2]) <= 28, "lasts longer than 28 steps"), (mass[-1] > 0, "its last picture is empty")):
            if not ok:
                bad.append(f"{k}: {words}")
    print(f"five at once: {hidden[0]:.0%} of the bodies hidden, with less() {hidden[1]:.0%}")
    if hidden[1] > .22 or hidden[1] > hidden[0] * .6:
        bad.append("less() still hides too much")
    return bad


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or sys.argv[1] != "demo":
        sys.exit(__doc__)
    folder, high = sys.argv[2], sys.argv[3] if len(sys.argv) == 4 else "64"
    if not high.isdigit() or not 32 <= int(high) <= 400:
        sys.exit(f"{high}: TALL is the height of the hero in px, a whole number from 32 to 400")
    high = int(high)
    os.makedirs(folder, exist_ok=True)
    all_, size_ = make(folder, high)
    film(folder, all_, size_, high)
    wrong = check(all_, size_, busy(folder, all_, size_, high), high)
    print("\n".join(wrong) or "PASS")
    sys.exit(1 if wrong else 0)
