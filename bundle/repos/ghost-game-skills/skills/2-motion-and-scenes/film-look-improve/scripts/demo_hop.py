"""The demo of film_look.py: a small moss hopper jumps from stone to stone. First as beginners make it (one speed, no crouch, no squash,
a hang and a jump in the pictures), then mended (crouch, stretch, arc, squash, ears that follow, dust). Used by film_look.py demo."""
import math, os
from PIL import Image, ImageDraw, ImageFilter

W, H, K = 640, 360, 2       # drawn twice as large, then made small: soft edges
FROM, TO, GROUND = 170, 452, 262


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def room():
    im = Image.new("RGB", (W * K, H * K))
    d = ImageDraw.Draw(im)
    for y in range(H * K):
        d.line([0, y, W * K, y], fill=mix((58, 84, 112), (244, 200, 160), min(1, y / (250 * K)) ** 1.3))
    glow = Image.new("L", im.size)
    ImageDraw.Draw(glow).ellipse([410 * K, 60 * K, 530 * K, 180 * K], fill=150)
    im.paste((255, 232, 190), mask=glow.filter(ImageFilter.GaussianBlur(50)))
    d.ellipse([450 * K, 100 * K, 490 * K, 140 * K], fill=(255, 240, 208))
    for base, tall, tone, f in ((226, 34, (176, 160, 168), 0.012), (252, 24, (120, 128, 150), 0.021), (272, 14, (78, 98, 122), 0.035)):
        d.polygon([(0, H * K)] + [(x * K, (base - tall * (math.sin(x * f + base) + 0.5 * math.sin(x * f * 2.7))) * K) for x in range(0, W + 8, 8)] + [(W * K, H * K)], fill=tone)
    for y in range(292 * K, H * K):
        d.line([0, y, W * K, y], fill=mix((92, 122, 142), (34, 52, 76), (y / K - 292) / 68))
    for k in range(26):
        x, y = (k * 97) % W, 296 + (k * 37) % 60
        d.line([x * K, y * K, (x + 14 + y % 23) * K, y * K], fill=(150, 170, 178), width=2)
    for x in (FROM, TO):
        d.rounded_rectangle([(x - 74) * K, (GROUND + 2) * K, (x + 74) * K, 330 * K], 14 * K, fill=(58, 60, 78))
        d.rounded_rectangle([(x - 74) * K, (GROUND + 2) * K, (x + 74) * K, (GROUND + 26) * K], 12 * K, fill=(92, 92, 108))
        d.rounded_rectangle([(x - 76) * K, (GROUND - 2) * K, (x + 76) * K, (GROUND + 9) * K], 5 * K, fill=(116, 146, 92))
        for m in range(12):
            d.ellipse([(x - 72 + m * 12) * K, (GROUND + 3) * K, (x - 61 + m * 12) * K, (GROUND + 12 + m * 5 % 7) * K], fill=(96, 128, 84))
        d.line([(x - 74) * K, 331 * K, (x + 74) * K, 331 * K], fill=(150, 170, 178), width=3)
    return im


def hopper(back, x, y, squash=1.0, lean=0.0, ears=0.0, legs=0.0, look=0.0, blink=False, dust=()):
    """x, y: the feet. squash over 1 = tall and thin. ears: how far they hang back. legs: 0 folded, 1 long."""
    im = back.copy()
    d = ImageDraw.Draw(im)
    for px, py, r, tone in dust:
        d.ellipse([(px - r) * K, (py - r) * K, (px + r) * K, (py + r) * K], fill=mix((214, 206, 188), (150, 150, 152), tone))
    air = max(0, GROUND - y)
    if FROM - 76 < x < FROM + 76 or TO - 76 < x < TO + 76:
        s = 30 * max(0.35, 1 - air / 150)
        d.ellipse([(x - s) * K, (GROUND - 1) * K, (x + s) * K, (GROUND + 6) * K], fill=(74, 100, 74))
    rx, ry = 27 / squash ** 0.9, 25 * squash
    lift = 6 + legs * 9
    cx, cy = x, y - lift - ry

    def at(u, v):                      # a point of the body, leaned
        return (cx + u * math.cos(lean) - v * math.sin(lean)) * K, (cy + u * math.sin(lean) + v * math.cos(lean)) * K

    def blob(u, v, a, b, fill):
        d.polygon([at(u + a * math.cos(t / 24 * math.tau), v + b * math.sin(t / 24 * math.tau)) for t in range(24)], fill=fill)
    for s in (-13, 11):                # legs and feet
        fx, fy = (x + s - legs * 7) * K, (y - 3) * K
        d.line([at(s * 0.8, ry * 0.6), (fx, fy)], fill=(92, 74, 70), width=8 * K)
        d.ellipse([fx - 7 * K, fy - 4 * K, fx + 11 * K, fy + 4 * K], fill=(92, 74, 70))
    for s, tone in ((-9, (86, 122, 84)), (5, (112, 152, 96))):              # leaf ears
        line = [(s + (-26 * ears) * t * t, -ry * 0.8 - 34 * t * (1 - 0.3 * abs(ears))) for t in (0, 0.25, 0.5, 0.75, 1)]
        left = [at(u - w, v) for (u, v), w in zip(line, (3, 7, 8, 5, 0))]
        d.polygon(left + [at(u + w, v) for (u, v), w in zip(line, (3, 7, 8, 5, 0))][::-1], fill=tone)
    blob(0, 0, rx, ry, (96, 132, 88))
    blob(2, -ry * 0.12, rx * 0.88, ry * 0.8, (128, 164, 100))
    blob(6, -ry * 0.42, rx * 0.55, ry * 0.34, (164, 194, 118))
    blob(8, ry * 0.45, rx * 0.6, ry * 0.42, (232, 214, 176))
    for u in (4, 19):
        if blink:
            d.line([at(u - 3, -2), at(u + 3, -2)], fill=(34, 32, 44), width=3 * K)
        else:
            blob(u, -3 + look, 3.6, 5.2, (34, 32, 44))
            blob(u + 1.2, -5 + look, 1.3, 1.6, (255, 250, 236))
    return im.resize((W, H), Image.LANCZOS)


def bad(i):                            # one speed all the way, a stiff body, 14 frames of hang, a jump of 50 px
    if 22 <= i <= 35:
        i = 22
    t = max(0, min(1, (i - 8) / 38))
    x = FROM + (TO - FROM) * t + (50 if 40 <= i < 46 else 0)
    return dict(x=min(x, TO), y=GROUND - (1 - abs(2 * t - 1)) * 92)


def good(i):
    ease = lambda a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (i - a) / (b - a))))
    if i <= 11:                        # crouch and look up: slow in, held
        c = ease(1, 7)
        return dict(x=FROM - 4 * c, y=GROUND, squash=1 - 0.32 * c, lean=-0.08 * c, ears=0.15 + 0.35 * c, look=-3 * c)
    if i <= 36:                        # in the air: a true arc, slow at the top
        t = (i - 11) / 25
        v = 1 - 2 * t
        dust = [(FROM + s * (10 + 34 * t), GROUND - 2 - 8 * t, max(0.1, 7 * (1 - t * 2.4)), t) for s in (-1.2, -0.7, 0.8)] if t < 0.4 else []
        return dict(x=FROM + (TO - FROM) * t, y=GROUND - 4 * t * (1 - t) * 128, squash=1.02 + 0.24 * abs(v) ** 1.5, lean=0.26 * -v, ears=0.5 * math.copysign(abs(v) ** 0.7, v) + 0.15, legs=abs(v) ** 1.2, dust=dust)
    t = i - 36                         # land: flat at once, up past the middle, calm; the ears come later
    spring = math.exp(-t / 5.0) * math.cos(t / 2.6)
    late = math.exp(-t / 7.0) * math.cos((t - 3.2) / 3.0)
    dust = [(TO + s * (22 + 5.5 * t ** 0.8), GROUND - 2 - t * 0.9 * abs(s), max(0.1, 8.5 * (1 - t / 13)), t / 13) for s in (-1.5, -1.1, 1.0, 1.45)] if t < 13 else []
    return dict(x=TO, y=GROUND, squash=1 - 0.4 * spring, ears=0.15 + 0.7 * late, blink=2 <= t <= 6, dust=dust)


def run(out, sheet, compare, tell):
    back = room()
    folders = []
    for name, pose in (("before", bad), ("after", good)):
        folder = os.path.join(out, name)
        os.makedirs(folder, exist_ok=True)
        folders.append(folder)
        for i in range(60):
            hopper(back, **pose(i)).save(os.path.join(folder, f"{i:04d}.png"), compress_level=1)
    a = sheet(folders[0], os.path.join(out, "sheet_before.png"))
    b = sheet(folders[1], os.path.join(out, "sheet_after.png"))
    compare(*folders, os.path.join(out, "before_after.png"))
    tell(a)
    tell(b)
    frozen = [f for f in a["faults"] if f["kind"] == "frozen"]
    jumps = [f for f in a["faults"] if f["kind"] == "jump"]
    right = len(frozen) == 1 and (frozen[0]["from"], frozen[0]["to"]) == (22, 35) and any(f["to"] == 40 for f in jumps) and not b["faults"]
    print("PASS: the hang (22 to 35) and the jump (39 to 40) were found, the mended film has no fault" if right else "FAIL: the planted faults were not found, or the mended film is blamed")
    return 0 if right else 1
