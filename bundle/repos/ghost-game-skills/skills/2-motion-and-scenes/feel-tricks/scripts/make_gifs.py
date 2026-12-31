#!/usr/bin/env python3
"""python3 make_gifs.py -> ../gifs/*.gif (OFF left, ON right), ../18-off-then-on.wav, ../example.png.
Pillow and the standard library. Normal pass, held key moment, slow replay.
`make_gifs.py check [folder]` fails on a GIF with fewer than 24 frames."""
import math, os, random, struct, sys, wave
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREAM, BLUE, PALE, BLACK = "#FCFBF7", "#2445F5", "#C9CDF0", "#0A0A0A"
BIG, SMALL = ImageFont.load_default(size=16), ImageFont.load_default(size=13)
G = 150   # floor line


def man(d, x, y, c=BLACK, hollow=False, lean=0):
    """Blocky figure, feet at (x, y), about 40 px tall."""
    kw = {"outline": c, "width": 2} if hollow else {"fill": c}
    d.rectangle((x - 6 + lean, y - 40, x + 6 + lean, y - 28), **kw)
    d.rectangle((x - 8 + lean // 2, y - 27, x + 8 + lean // 2, y - 12), **kw)
    d.rectangle((x - 8, y - 11, x - 3, y), **kw)
    d.rectangle((x + 3, y - 11, x + 8, y), **kw)


def box(d, x0, y0, x1, y1, c=BLACK, fill=None):
    d.rectangle((x0, y0, x1, y1), outline=c, fill=fill, width=2)


def say(d, x, y, t, c=BLACK, f=SMALL):
    d.text((x - d.textlength(t, font=f) / 2, y), t, font=f, fill=c)


def rays(d, x, y, r, c=BLUE):
    for a in range(0, 360, 45):
        v, w = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.line((x + v * 4, y + w * 4, x + v * r, y + w * r), fill=c, width=3)


def arc(n, start, length, h):
    p = (n - start) / length
    return h * 4 * p * (1 - p) if 0 < p < 1 else 0


# Each scene draws one side: s = step (1/60 s), x = left edge, on = trick used.
def coyote(d, x, s, on):
    d.line((x, 110, x + 100, 110), fill=BLACK, width=4)
    d.line((x, G, x + 240, G), fill=PALE, width=2)
    px, t = x + 40 + s * 1.6, s - 40          # edge at s=38, press 4 steps later
    y = 110 if s <= 38 else min(G, 110 + (s - 38) ** 2 / 6)
    if on and t >= 2:
        y = 110 + 4 * (s - 42) ** 2 / 40 - (s - 42) * 2.6
    man(d, px, min(G, y), BLUE if on else BLACK)
    if 42 <= s < 54: say(d, px, 36, "jump!", BLUE)


def buffer(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    y = G - 68 * (1 - (s / 30) ** 2) if s < 30 else G - (arc(s, 30, 36, 60) if on else 0)
    man(d, x + 120, y, BLUE if on else BLACK)
    if 22 <= s < 36: say(d, x + 120, 34, "press (early)", BLUE)


def freeze(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    hold = 10 if on else 0
    t = s if s < 30 else max(30, s - hold)
    reach = min(30, max(0, t - 18) * 2.5)
    fx = x + 140 + max(0, t - 30) * 2
    man(d, x + 90, G)
    d.line((x + 98, G - 22, x + 104 + reach, G - 22), fill=BLACK, width=6)
    man(d, min(fx, x + 215), G, BLUE, lean=8 if t >= 30 else 0)
    if 30 <= s < 30 + max(4, hold): rays(d, x + 134, G - 22, 18); say(d, x + 120, 46, "hold" if on else "", BLUE)


def fall(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    up = 30
    down = 18 if on else 30
    t = s - 6
    if 0 <= t < up: h = 66 * (1 - (1 - t / up) ** 2)
    elif up <= t < up + down: h = 66 * (1 - ((t - up) / down) ** 2)
    else: h = 0
    for k in range(0, max(0, t), 6):          # dotted path
        hh = 66 * (1 - (1 - k / up) ** 2) if k < up else 66 * (1 - min(1, (k - up) / down) ** 2)
        d.ellipse((x + 40 + k * 2.4, G - 22 - hh, x + 44 + k * 2.4, G - 18 - hh), fill=BLUE)
    man(d, x + 42 + min(max(t, 0), up + down) * 2.4, G - h, BLUE if on else BLACK)


def height(d, x, s, on):
    """Both sides tap for the first jump then hold; OFF has one height only."""
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    tap = arc(s, 4, 26, 30) if on else arc(s, 4, 40, 65)
    y = G - (tap if s < 40 else arc(s, 42, 36, 65))
    man(d, x + 120, y, BLUE if on else BLACK)
    say(d, x + 120, G + 12, "tap" if s < 40 else "hold", BLUE)


def camera(d, x, s, on):
    lead = min(70, max(0, s - 4) * 3) if on else 0
    scroll = min(s * 2.2, 116) + lead      # the hero stops short of the spikes
    box(d, x + 10, 50, x + 230, G + 14)
    d.line((x + 12, G, x + 228, G), fill=BLACK, width=3)
    for k in range(10):
        sx = x + 250 + k * 12 - scroll
        if x + 14 < sx < x + 220: d.polygon((sx, G, sx + 6, G - 14, sx + 12, G), fill=BLUE)
    man(d, x + 120 - lead, G)


def cancel(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    cut = 22
    rolling = on and s >= cut
    px = x + 110 - (min(60, (s - cut) * 3) if rolling else 0)
    man(d, x + 150, G, BLUE, lean=6 if s >= 18 else 0)
    if rolling:
        d.ellipse((px - 14, G - 28, px + 14, G), fill=BLACK)
    else:
        man(d, px, G)
        if 14 <= s < 50: d.line((px + 6, G - 22, px + 34, G - (30 if s < 22 else 8)), fill=BLACK, width=6)
    if 18 <= s < 24: rays(d, x + 142, G - 24, 14)
    hit = x + 118
    if 40 <= s < 56:
        box(d, hit - 16, G - 50, hit + 10, G, BLUE)
        say(d, x + 120, 40, "dodged" if on else "stuck: hit", BLUE)


def warning(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    strike = 46 if on else 14
    man(d, x + 150, G, lean=-6 if s >= strike else 0)
    up = (10 <= s < strike) if on else False
    end = (x + 158, G - 72) if up else ((x + 104, G - 8) if s >= strike else (x + 168, G - 40))
    d.line((x + 148, G - 22, *end), fill=BLACK, width=5)
    box(d, end[0] - 9, end[1] - 9, end[0] + 9, end[1] + 9, BLACK, BLACK)
    dodge = on and s >= 34
    man(d, x + (60 if dodge else 100), G, BLUE, lean=8 if (not on and s >= strike) else 0)
    if up: say(d, x + 150, 36, "!", BLUE, BIG)
    if strike <= s < strike + 8: rays(d, x + 104, G - 14, 20)


def safe(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    d.polygon((x + 110, G, x + 120, G - 18, x + 130, G), fill=BLACK)
    hits = [20] if on else [20, 34, 48]
    blink = on and 20 <= s < 66
    man(d, x + 120, G - 16, BLUE, hollow=blink and s // 4 % 2 == 0)
    for k in range(3):
        box(d, x + 20 + k * 22, 40, x + 36 + k * 22, 56, BLUE, BLUE if k >= sum(s >= h for h in hits) else None)


def bullet(d, x, s, on):
    tx, ty = x + 190, 80
    d.ellipse((tx - 12, ty - 12, tx + 12, ty + 12), outline=BLACK, width=3)
    man(d, x + 30, G)
    end = (x + 230, 93)
    p = min(1, s / 40)
    bx = x + 40 + 190 * p
    by = 128 + (end[1] - 128) * p - (24 * p * p if on else 0)
    if on and bx >= tx - 4: bx, by = tx, ty; rays(d, tx, ty, 24)
    for k in range(0, 190, 14): d.line((x + 40 + k, 128 - k * 35 / 190, x + 46 + k, 128 - (k + 6) * 35 / 190), fill=PALE, width=2)
    d.ellipse((bx - 5, by - 5, bx + 5, by + 5), fill=BLUE)
    if p == 1: say(d, x + 120, 40, "hit" if on else "near miss", BLUE)


def bar(d, x, y, frac, pale=0.0):
    box(d, x + 30, y, x + 210, y + 18)
    if pale > frac: d.rectangle((x + 32, y + 2, x + 32 + 176 * pale, y + 16), fill=PALE)
    if frac > 0: d.rectangle((x + 32, y + 2, x + 32 + 176 * frac, y + 16), fill=BLUE)


def chance(d, x, s, on):
    hp = 42 if s < 30 else (1 if on else 0)
    bar(d, x, 60, hp / 100)
    say(d, x + 120, 40, f"{hp} HP", BLUE, BIG)
    man(d, x + 120, G, BLACK, hollow=(s >= 30 and not on))
    if 30 <= s < 40: rays(d, x + 120, G - 24, 30)


def ghost(d, x, s, on):
    hp = 0.8 if s < 16 else 0.35
    pale = 0.8 if s < 46 else max(0.35, 0.8 - (s - 46) * 0.02)
    bar(d, x, 70, hp, pale if on and s >= 16 else 0)
    man(d, x + 120, G, BLACK, lean=6 if 16 <= s < 28 else 0)
    if 16 <= s < 24: rays(d, x + 120, G - 24, 28)


def slots(d, x, s, on):
    man(d, x + 120, 135, BLUE)
    for k, (ex, ey) in enumerate(((40, 135), (200, 135), (50, 100), (190, 100), (60, 188), (180, 188))):
        near = min(1, s / 40) * (0.65 if (not on or k < 2) else 0.2)
        man(d, x + ex + (120 - ex) * near, ey + (135 - ey) * near, BLACK, hollow=on and k >= 2)
    say(d, x + 120, 40, "2 attack, 4 wait" if on else "all 6 attack")


def offscreen(d, x, s, on):
    box(d, x + 50, 60, x + 190, G + 10)
    man(d, x + 120, G - (arc(s, 58, 22, 40) if on else 0), BLUE, lean=-8 if (not on and s >= 40) else 0)
    ex = x + 225 - (max(0, s - 30) * 1.5 if on else 0)
    man(d, ex, G)
    t = s - (58 if on else 16)
    if 0 <= t < 24:
        bx = ex - 12 - t * 4
        d.line((bx, G - 24, bx + 14, G - 24), fill=BLACK, width=4)
    say(d, x + 120, 40, "seen first" if on else "shot from nowhere")


def pickup(d, x, s, on):
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    px = x + 20 + s * 2.6
    for k in range(4):
        cx, cy = x + 80 + k * 40, G - 62
        near = (px - cx) > -50
        if on and near:
            q = min(1, (px - cx + 50) / 40)
            cx, cy = cx + (px - cx) * q, cy + (G - 22 - cy) * q
            if q == 1: continue
        d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), outline=BLUE, width=3)
    man(d, px, G)


def dash(d, x, s, on):
    """OFF: nothing tells you the dash is spent. ON: colour shows it, landing refills."""
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    t = s - 10
    px = x + 30 + min(max(t, 0), 12) * 8 + max(0, min(s - 22, 30)) * 1.5
    y = G - (arc(s, 0, 52, 62))
    spent = 10 <= s < 52
    man(d, px, y, (PALE if spent else BLUE) if on else BLACK)
    if 10 <= s < 22:
        for k in (0, 8, 16): d.line((px - 40, y - 10 - k, px - 14, y - 10 - k), fill=BLUE, width=3)
    if on:
        say(d, x + 120, 34, "spent" if spent else "ready", BLUE)
        if 52 <= s < 62: rays(d, px, G, 24)


def retry(d, x, s, on):
    d.line((x + 10, G, x + 150, G), fill=BLACK, width=4)
    d.line((x + 190, G, x + 232, G), fill=BLACK, width=4)
    mark = x + (120 if on else 20)
    d.line((mark, G, mark, G - 50), fill=BLACK, width=2)
    d.polygon((mark, G - 50, mark + 18, G - 43, mark, G - 36), fill=BLUE)
    if s < 16: px, y = x + 140 + s * 2, G - arc(s, 0, 12, 24) + max(0, s - 10) * 8
    else: px, y = min(x + 140, mark + (s - 16) * 1.6), G
    man(d, px, y, BLUE)
    if s >= 16: say(d, x + 120, 40, "back at the jump" if on else "long walk again")


def teach(d, x, s, on):
    """Not OFF/ON: the right panel is the three rooms, the left has the hard one first."""
    stage = min(2, s // 27) if on else 2
    t = s % 27
    d.line((x, G, x + 240, G), fill=BLACK, width=3)
    bx = x + 120 + (math.sin(s / 6) * 30 if stage == 2 else 0)
    if stage >= 1: box(d, bx - 12, G - 24, bx + 12, G, BLACK, PALE)
    px = x + 20 + t * 8
    dead = not on and s % 54 > 16
    man(d, min(px, x + 90) if dead else px, G - (0 if dead else arc(t, 7, 12, 60)), BLUE, hollow=dead)
    say(d, x + 120, 33, ("teach", "test", "twist")[stage] if on else "twist first", BLUE, BIG)


SCENES = [("01-coyote-time", coyote), ("02-input-buffer", buffer), ("03-hit-stop", freeze),
          ("05-faster-falling", fall), ("06-jump-height", height), ("07-camera-look-ahead", camera),
          ("08-animation-cancel", cancel), ("09-telegraph", warning), ("10-invincibility", safe),
          ("11-bullet-magnetism", bullet), ("12-last-chance", chance), ("13-delayed-bar", ghost),
          ("14-attack-slots", slots), ("15-offscreen-attacks", offscreen), ("16-pickup-magnet", pickup),
          ("17-dash-reset", dash), ("19-instant-retry", retry), ("20-teach-test-twist", teach)]


def frame(name, scene, s, slow=False):
    """One picture at step s."""
    im = Image.new("RGB", (480, 200), CREAM)
    d = ImageDraw.Draw(im)
    for on in (False, True):
        part = Image.new("RGB", (240, 200), CREAM)      # each side is clipped to its half
        scene(ImageDraw.Draw(part), 0, s, on)
        im.paste(part, (240 * on, 0))
    say(d, 240, 3, name[3:].replace("-", " "), BLACK, BIG)
    say(d, 120, 20, "OFF", BLACK)
    say(d, 360, 20, "ON", BLUE)
    d.line((240, 22, 240, 200), fill=BLACK, width=2)
    d.rectangle((0, 190, int(479 * s / 79), 193), fill=PALE)      # where in the move we are
    if slow: say(d, 445, 3, "SLOW", BLUE, BIG)
    return im


def film(name, scene):
    """Normal pass with the key moment held, then a slow replay of the 32 steps around it.
    Same speed in every GIF: 30 ms for 2 steps, slow 60 ms for 1 step."""
    key = TELL[scene.__name__] * 2
    frames, times = [], []
    for s in range(0, 80, 2):
        frames.append(frame(name, scene, s)); times.append(700 if s == key else 30)
    first = max(0, min(key - 16, 48))
    for s in range(first, first + 32):
        frames.append(frame(name, scene, s, True)); times.append(700 if s == key else 60)
    return frames, times


def count(path):
    with Image.open(path) as im: return im.n_frames


def sound(path, rate=22050):
    """OFF (the thump alone) twice, a pause, then ON (crack + thump + room echo) twice."""
    def hit(on):
        r, out = random.Random(1), []
        for i in range(int(rate * 0.8)):
            t = i / rate
            thump = math.sin(math.tau * (90 - 40 * t) * t) * math.exp(-t * 14) * 0.45
            crack = r.uniform(-1, 1) * math.exp(-t * 90) * 0.5 if on else 0
            echo = r.uniform(-1, 1) * 0.12 * math.exp(-(t - 0.08) * 7) if on and t > 0.08 else 0
            out.append(max(-0.95, min(0.95, crack + thump + echo)))
        return out
    out = hit(False) * 2 + [0.0] * int(rate * 0.7) + hit(True) * 2
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in out))


# the picture of each GIF that shows the difference best
TELL = {"coyote": 26, "buffer": 24, "freeze": 17, "fall": 25, "height": 9, "camera": 20, "cancel": 22,
        "warning": 16, "safe": 26, "bullet": 24, "chance": 18, "ghost": 16, "slots": 30, "offscreen": 16,
        "pickup": 25, "dash": 8, "retry": 30, "teach": 4}

LEAST = 24      # fewer decoded pictures than this is a choppy GIF


def check(folder):
    """Reads the saved GIFs back and names every one with too few pictures."""
    paths = [(n, os.path.join(folder, n + ".gif")) for n, _ in SCENES]
    bad = []
    for n, p in paths:
        try:
            frames = count(p)
        except OSError:      # missing, empty or not a picture: name it and go on
            bad.append(f"{n}: missing or not a GIF")
            continue
        if frames < LEAST:
            bad.append(f"{n}: {frames} frames, needs {LEAST}")
    return bad


def every_frame(folder, out):
    """One sheet for each GIF with ALL its frames, six in a row, to look at them one by one."""
    os.makedirs(out, exist_ok=True)
    for n, _ in SCENES:
        with Image.open(os.path.join(folder, n + ".gif")) as gif:
            shots = []
            for i in range(gif.n_frames):
                gif.seek(i)
                shots.append(gif.convert("RGB"))
        w, h = shots[0].size
        sheet = Image.new("RGB", (w * 6, h * ((len(shots) + 5) // 6)), BLACK)
        for i, shot in enumerate(shots):
            sheet.paste(shot, (i % 6 * w, i // 6 * h))
        sheet.save(os.path.join(out, n + ".png"))
        print(f"{n}: {len(shots)} frames")


if __name__ == "__main__":
    folder = os.path.join(OUT, "gifs")
    if sys.argv[1:2] == ["frames"]:   # python3 make_gifs.py frames OUTFOLDER
        every_frame(folder, sys.argv[2])
        sys.exit(0)
    if sys.argv[1:2] == ["check"]:
        bad = check(sys.argv[2] if len(sys.argv) > 2 else folder)
        print("\n".join(bad) or f"OK: {len(SCENES)} GIFs have {LEAST}+ frames")
        sys.exit(1 if bad else 0)
    os.makedirs(folder, exist_ok=True)
    sheet = Image.new("RGB", (1440, 1200), BLACK)
    for i, (name, scene) in enumerate(SCENES):
        frames, times = film(name, scene)
        path = os.path.join(folder, name + ".gif")
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=times, loop=0, optimize=True)
        sheet.paste(frame(name, scene, TELL[scene.__name__] * 2), (i % 3 * 480, i // 3 * 200))
    sheet.save(os.path.join(OUT, "example.png"), optimize=True)
    sound(os.path.join(OUT, "18-off-then-on.wav"))
    bad = check(folder)
    bad += [n + " over 300 KB" for n, _ in SCENES if os.path.getsize(os.path.join(folder, n + ".gif")) > 300_000]
    print("\n".join(bad) or f"OK: {len(SCENES)} GIFs, 1 sound, example.png")
    sys.exit(1 if bad else 0)
