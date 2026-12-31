#!/usr/bin/env python3
"""Do the buttons fit the thumbs? Puts one layout on five screen shapes, checks it in millimetres and draws it.

  python3 check_layout.py demo OUT_FOLDER             a bad, a good and a one-hand layout: .json and .png of each
  python3 check_layout.py check layout.json out.png   your own; ends with 1 if something is wrong

A layout: {"name": "...", "turn": "landscape" or "portrait", "hands": 2 or 1, "parts": [...]}. A part:
  {"name": "HIT", "kind": "button" | "stick" | "text" | "bar", "at": "bottom_right", "x": 30, "y": 24, "w": 76, "h": 76, "main": true}
  at: top/middle/bottom, then _left/_center/_right. x, y: how far in from there, in points. Points (dp on Android, pt on iPhone) are
  what stays the same size on every phone: about 0.16 mm. "from": "screen" measures from the glass instead of the safe area.
  main: used all the time in play. For text h is the height of the letters. "hold_to": true: may be far away on purpose (pause).
Needs Pillow."""
import json, os, sys
from PIL import Image, ImageDraw

# name, points wide and high (landscape), millimetres per point, unsafe edges in landscape and in portrait (left, top, right, bottom)
SCREENS = [("small phone 16:9", 640, 360, .159, (0, 0, 0, 0), (0, 24, 0, 0)), ("phone with a hole 20:9", 915, 412, .159, (36, 0, 0, 24), (0, 36, 0, 24)),
           ("phone with a wide cut-out 19.5:9", 852, 393, .156, (59, 0, 59, 21), (0, 59, 0, 34)), ("folded open, nearly square", 840, 700, .159, (0, 24, 0, 24), (0, 24, 0, 24)),
           ("tablet 4:3", 1080, 810, .192, (0, 24, 0, 20), (0, 24, 0, 20))]
LEAST, MAIN, GAP, EASY, FAR, SMALL_TEXT = 7.5, 10.0, 1.3, 55.0, 72.0, 2.0      # millimetres: smallest button, main button, gap, thumb easy, thumb at most, letters
EDGE = 2.5                                                                     # millimetres off the glass's edge: a swipe from there belongs to the phone


def place(layout, screen):
    """Every part as a rectangle in points, and the safe rectangle."""
    name, w, h, mm, land, port = screen; ins = land
    if layout.get("turn") == "portrait": w, h, ins = h, w, port
    safe = (ins[0], ins[1], w - ins[2], h - ins[3]); out = []
    for p in layout["parts"]:
        l, t, r, b = safe if p.get("from", "safe") == "safe" else (0, 0, w, h); v, _, s = p["at"].partition("_"); k = p.get("tablet", 1.0) if mm * min(w, h) > 100 else 1.0
        pw, ph, px, py = p["w"] * k, p["h"] * k, p.get("x", 0) * k, p.get("y", 0) * k
        x = l + px if s == "left" else r - px - pw if s == "right" else (l + r - pw) / 2 + px
        y = t + py if v == "top" else b - py - ph if v == "bottom" else (t + b - ph) / 2 + py
        out.append((p, (x, y, x + pw, y + ph)))
    return out, safe, w, h, mm


def faults(layout, screen):
    """[(name of the part, what is wrong)]"""
    parts, safe, w, h, mm = place(layout, screen); bad = []
    hands = [(w, h)] if layout.get("hands", 2) == 1 else [(0, h), (w, h)]                  # thumbs come from the lower corners
    touch = [(p, r) for p, r in parts if p["kind"] in ("button", "stick")]
    for p, r in parts:
        n = p["name"]; wide, high = (r[2] - r[0]) * mm, (r[3] - r[1]) * mm; cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        if r[0] < safe[0] - .5 or r[1] < safe[1] - .5 or r[2] > safe[2] + .5 or r[3] > safe[3] + .5: bad.append((n, "under the cut-out, the corner or the home bar"))
        if p["kind"] in ("text", "bar"):
            if p["kind"] == "text" and high < SMALL_TEXT: bad.append((n, f"letters only {high:.1f} mm high, wanted {SMALL_TEXT}"))
            for q, o in touch:
                if r[0] < o[2] and o[0] < r[2] and r[1] < o[3] and o[1] < r[3]: bad.append((n, f"lies under the thumb on {q['name']}"))
            continue
        need = MAIN if p.get("main") else LEAST
        if min(wide, high) < need - .05: bad.append((n, f"{min(wide, high):.1f} mm, wanted {need}"))
        if min(r[0], r[1], w - r[2], h - r[3]) * mm < EDGE: bad.append((n, "too near the edge: swipes of the phone start there"))
        far = min(((cx - a) ** 2 + (cy - b) ** 2) ** .5 for a, b in hands) * mm; most = EASY if p.get("main") else FAR
        if far > most and not p.get("hold_to"): bad.append((n, f"{far:.0f} mm from the thumb's corner, at most {most:.0f}"))
        if layout.get("turn") != "portrait" and w * .36 < cx < w * .64 and h * .25 < cy: bad.append((n, "in the middle: covers the hero"))
    for i, (p, a) in enumerate(touch):
        for q, b in touch[i + 1:]:
            round_ = p["kind"] == q["kind"] == "button" and p["w"] == p["h"] and q["w"] == q["h"]
            if round_: gap = (((a[0] + a[2] - b[0] - b[2]) / 2) ** 2 + ((a[1] + a[3] - b[1] - b[3]) / 2) ** 2) ** .5 - (a[2] - a[0] + b[2] - b[0]) / 2
            else: gap = (max(a[0] - b[2], b[0] - a[2], 0) ** 2 + max(a[1] - b[3], b[1] - a[3], 0) ** 2) ** .5
            if gap * mm < GAP: bad.append((p["name"], f"{max(gap * mm, 0):.1f} mm from {q['name']}, wanted {GAP}"))
    return bad


def scene(w, h):
    """A quiet stand-in for the game: sky, hills, ground, a hero and a foe, each about a fifth of the picture high."""
    img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img); tall = h > w; g = int(h * (.62 if tall else .8))
    for y in range(h): t = y / h; d.line([0, y, w, y], (int(74 + 90 * t), int(98 + 70 * t), int(132 + 30 * t)))
    for c, up, step in (((92, 112, 132), .60, .31), ((66, 88, 104), .69, .23)):
        for i in range(-1, 6): x = i * step * w; d.polygon([(x - .2 * w, h), (x + .02 * w, up * g * 1.2 * (1 + .05 * (i % 3))), (x + .26 * w, h)], c)
    d.rectangle([0, g, w, h], (52, 58, 58)); d.rectangle([0, g, w, g + max(2, h // 90)], (116, 140, 92)); b = min(w, h) * .2
    for x, face, body, scarf in ((.46, 1, (34, 38, 50), (226, 92, 70)), (.62, -1, (70, 48, 62), (240, 196, 90)))[:1 if tall else 2]:
        x *= w; d.ellipse([x - b * .12, g - b, x + b * .12, g - b * .76], (232, 200, 170)); d.rounded_rectangle([x - b * .15, g - b * .77, x + b * .15, g - b * .36], b * .08, body)
        for s in (-1, 1): d.line([x + s * b * .06, g - b * .4, x + s * b * .13, g], body, max(int(b * .11), 2))
        d.line([x + face * b * .1, g - b * .62, x + face * b * .55, g - b * .82], (222, 228, 236), max(int(b * .05), 2)); d.rectangle([x - b * .15, g - b * .77, x + b * .15, g - b * .68], scarf)
    return img


def draw(layout, path):
    """All five to the same scale, as large beside each other as they are in the hand. Red is wrong, the arcs are the thumbs."""
    px = 4.4; shots = []; total = 0                                                                              # pixels in one millimetre
    for sc in SCREENS:
        parts, safe, w, h, mm = place(layout, sc); bad = faults(layout, sc); total += len(bad); k = px * mm; red = {n for n, _ in bad}; W, H = int(w * k), int(h * k)
        img = scene(W, H).convert("RGBA"); lay = Image.new("RGBA", img.size); d = ImageDraw.Draw(lay)
        for a, b in ([(w, h)] if layout.get("hands", 2) == 1 else [(0, h), (w, h)]):
            for far, c in ((FAR, (255, 255, 255, 16)), (EASY, (255, 255, 255, 26))): f = far * px; d.ellipse([a * k - f, b * k - f, a * k + f, b * k + f], c, (255, 255, 255, 70))
        for x0, y0, x1, y1 in ((0, 0, safe[0], h), (safe[2], 0, w, h), (safe[0], 0, safe[2], safe[1]), (safe[0], safe[3], safe[2], h)):
            if x1 > x0 and y1 > y0: d.rectangle([x0 * k, y0 * k, x1 * k, y1 * k], (20, 20, 26, 150))
        for p, r in parts:
            r = [v * k for v in r]; c = (255, 92, 80) if p["name"] in red else (120, 235, 170); mid = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
            if p["kind"] == "text": d.text((r[0], mid[1]), p["name"], c + (255,), anchor="lm", font_size=max((r[3] - r[1]) * 1.35, 7), stroke_width=2, stroke_fill=(20, 22, 30, 255))
            elif p["kind"] == "bar": d.rounded_rectangle(r, 3, (20, 22, 30, 200), c + (255,), 2); d.rectangle([r[0] + 3, r[1] + 3, r[0] + (r[2] - r[0]) * .7, r[3] - 3], (214, 74, 66, 255) if c[0] < 200 else c + (255,))
            else:
                d.ellipse(r, (18, 22, 32, 130), c + (255,), 3)
                if p["kind"] == "stick": q = (r[2] - r[0]) * .28; d.ellipse([mid[0] - q + q * .5, mid[1] - q, mid[0] + q + q * .5, mid[1] + q], c + (190,))
                else: d.text(mid, p["name"], (255, 255, 255, 255), anchor="mm", font_size=min((r[2] - r[0]) * 1.25 / max(len(p["name"]), 3), 17))
        img.alpha_composite(lay); shots.append((sc[0], img, bad))
    pad = 22; rows = [shots[:3], shots[3:]] if layout.get("turn") != "portrait" else [shots]; blocks = []
    for row in rows:
        lines = min(max(len(b) for _, _, b in row), 9) + 1; hh = max(i.height for _, i, _ in row); widths = [max(i.width, 225) for _, i, _ in row]
        s = Image.new("RGB", (sum(widths) + pad * (len(row) + 1), hh + 34 + 16 * lines), (30, 32, 40)); d = ImageDraw.Draw(s); x = pad
        for (name, img, bad), wide in zip(row, widths):
            d.text((x, 8), name, (235, 235, 240), font_size=15); mask = Image.new("L", img.size); ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width - 1, img.height - 1], 16, 255); s.paste(img.convert("RGB"), (x, 30), mask)
            text = [f"{n}: {t}" for n, t in bad]; text = text[:8] + ([f"and {len(text) - 8} more"] if len(text) > 8 else []) or ["fits"]
            for i, t in enumerate(text): d.text((x, 36 + img.height + 16 * i), t, (255, 130, 115) if bad else (130, 235, 175), font_size=12)
            x += wide + pad
        blocks.append(s)
    sheet = Image.new("RGB", (max(b.width for b in blocks), sum(b.height for b in blocks)), (30, 32, 40)); y = 0
    for b in blocks: sheet.paste(b, (0, y)); y += b.height
    sheet.save(path); return total


BAD = {"name": "bad", "turn": "landscape", "hands": 2, "parts": [
    {"name": "stick", "kind": "stick", "at": "bottom_left", "from": "screen", "x": 6, "y": 6, "w": 70, "h": 70, "main": True},
    {"name": "HIT", "kind": "button", "at": "bottom_right", "from": "screen", "x": 6, "y": 6, "w": 44, "h": 44, "main": True},
    {"name": "JUMP", "kind": "button", "at": "bottom_right", "from": "screen", "x": 54, "y": 6, "w": 44, "h": 44, "main": True},
    {"name": "DASH", "kind": "button", "at": "bottom_center", "x": 20, "y": 10, "w": 44, "h": 44, "main": True},
    {"name": "II", "kind": "button", "at": "top_left", "from": "screen", "x": 4, "y": 4, "w": 28, "h": 28, "hold_to": True},
    {"name": "life", "kind": "bar", "at": "top_left", "from": "screen", "x": 40, "y": 8, "w": 130, "h": 14}, {"name": "120 coins", "kind": "text", "at": "bottom_right", "from": "screen", "x": 8, "y": 30, "w": 60, "h": 9}]}
GOOD = {"name": "good", "turn": "landscape", "hands": 2, "parts": [
    {"name": "stick", "kind": "stick", "at": "bottom_left", "x": 28, "y": 26, "w": 116, "h": 116, "main": True},
    {"name": "HIT", "kind": "button", "at": "bottom_right", "x": 84, "y": 24, "w": 80, "h": 80, "main": True},
    {"name": "JUMP", "kind": "button", "at": "bottom_right", "x": 24, "y": 86, "w": 72, "h": 72, "main": True},
    {"name": "DASH", "kind": "button", "at": "bottom_right", "x": 112, "y": 116, "w": 64, "h": 64, "main": True},
    {"name": "GUARD", "kind": "button", "at": "bottom_right", "x": 30, "y": 172, "w": 56, "h": 56},
    {"name": "II", "kind": "button", "at": "top_right", "x": 20, "y": 18, "w": 48, "h": 48, "hold_to": True},
    {"name": "life", "kind": "bar", "at": "top_left", "x": 24, "y": 20, "w": 170, "h": 16}, {"name": "120", "kind": "text", "at": "top_left", "x": 24, "y": 46, "w": 60, "h": 14}]}
ONE = {"name": "one_hand", "turn": "portrait", "hands": 1, "parts": [
    {"name": "JUMP", "kind": "button", "at": "bottom_right", "x": 28, "y": 60, "w": 104, "h": 104, "main": True},
    {"name": "TURN", "kind": "button", "at": "bottom_right", "x": 150, "y": 28, "w": 80, "h": 80, "main": True},
    {"name": "II", "kind": "button", "at": "top_right", "x": 20, "y": 18, "w": 48, "h": 48, "hold_to": True},
    {"name": "120", "kind": "text", "at": "top_left", "x": 24, "y": 28, "w": 60, "h": 20}]}


def demo(out):
    wrong = 0
    for lay, want_good in ((BAD, False), (GOOD, True), (ONE, True)):
        json.dump(lay, open(os.path.join(out, lay["name"] + ".json"), "w"), indent=1); n = draw(lay, os.path.join(out, lay["name"] + ".png"))
        print(f"{lay['name']}: {n} faults on {len(SCREENS)} screens"); wrong += (n > 0) == want_good
        if want_good and n: print([(s[0], faults(lay, s)) for s in SCREENS])
    print("OK" if not wrong else "the demo is wrong"); return wrong


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "demo": os.makedirs(a[1], exist_ok=True); sys.exit(1 if demo(a[1]) else 0)
    if len(a) != 3 or a[0] != "check": sys.exit(__doc__)
    try: lay = json.load(open(a[1], encoding="utf-8")); n = draw(lay, a[2])
    except OSError as e: sys.exit(f"cannot open {e.filename}: {e.strerror}")
    except (ValueError, KeyError, TypeError, AttributeError) as e: sys.exit(f"{a[1]} is not a whole layout ({type(e).__name__}: {e}). Make good.json with the demo, copy it and change the numbers")
    for s in SCREENS:
        for part, what in faults(lay, s): print(f"{s[0]}: {part}: {what}")
    print(f"{n} faults"); sys.exit(1 if n else 0)
