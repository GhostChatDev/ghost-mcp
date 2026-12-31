#!/usr/bin/env python3
"""Lay out a comic page, a picture-story page or a how-to page from JSON: pictures, balloons, captions, checks.

  python3 comic_page.py demo OUT_FOLDER          a whole small comic (snail_race.py draws its pictures) and its check
  python3 comic_page.py make page.json out.png   build the page; pictures are looked for beside page.json
  python3 comic_page.py sizes page.json          only say how big every picture must be

A panel without an "image" becomes a grey box with its "what" text: a rough page to judge before any picture is made.
All places ("at", "mouth", "keep") are parts of the panel from 0 to 1: [0.5, 0.2] is the middle, near the top.
Balloon kinds: speech, thought, shout, whisper, sound (big letters, no balloon). "\\n" in "say" breaks the line there.
Exit code 1 when a check fails. Needs Python 3.10 and Pillow 10.1 or newer.
"""
import json, math, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

SS = 3  # drawn twice as big, then made small: smooth edges
FONTS = ["ComicNeue-Bold.ttf", "Nunito-Bold.ttf", "Inter-SemiBold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"]


def font(size, name=""):
    for n in ([name] if name else []) + FONTS:
        for p in (n, f"/usr/share/fonts/opentype/inter/{n}", f"/usr/share/fonts/truetype/dejavu/{n}"):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default(size)


def layout(spec):
    """[(panel, x, y, w, h)] in reading order, in page pixels."""
    p = spec["page"]
    m, gx, gy = p.get("margin", 48), p.get("gap_x", 16), p.get("gap_y", 28)
    top = m + (p.get("size", 36) * 2.4 if spec.get("title") else 0)
    rows = spec["rows"]
    free = p["h"] - m - top - gy * (len(rows) - 1)
    total, y, out = sum(r.get("height", 1) for r in rows), top, []
    for r in rows:
        h = free * r.get("height", 1) / total
        wide = p["w"] - 2 * m - gx * (len(r["panels"]) - 1)
        tw, x = sum(q.get("width", 1) for q in r["panels"]), m
        for q in r["panels"]:
            w = wide * q.get("width", 1) / tw
            px = p["w"] - x - w if p.get("direction") == "rtl" else x
            out.append((q, round(px), round(y), round(w), round(h)))
            x += w + gx
        y += h + gy
    return out


def fill(img, w, h, focus):
    """Cut the picture to w x h, keeping the focus point inside."""
    k = max(w / img.width, h / img.height)
    img = img.resize((math.ceil(img.width * k), math.ceil(img.height * k)), Image.LANCZOS)
    x = min(max(0, int(img.width * focus[0] - w / 2)), img.width - w)
    y = min(max(0, int(img.height * focus[1] - h / 2)), img.height - h)
    return img.crop((x, y, x + w, y + h))


def wrap(text, f, width):
    lines, cur = [], ""
    for word in text.split():
        if cur and f.getlength(cur + " " + word) > width:
            lines, cur = lines + [cur], word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def set_words(text, f, size, max_w):
    """Break the words so that the balloon is wider than high and no line is much shorter than the rest."""
    best = (99, wrap(text, f, max_w), max_w, size * 1.18 * len(wrap(text, f, max_w)))
    for part in range(30, 101, 5):
        lines = text.split("\n") if "\n" in text else wrap(text, f, max_w * part / 100)
        ws = [f.getlength(t) for t in lines]
        w, h = max(ws), len(lines) * size * 1.18
        if w > max_w:
            continue
        lonely = 1.2 if min(ws) < 0.6 * w else 0
        cost = abs(math.log((w + size) / (h + size) / 1.9)) + lonely + 0.12 * len(lines)
        best = min(best, (cost, lines, w, h))
    return best[1:]


def outline(cx, cy, a, b, kind):
    pts = []
    for i in range(180):
        t = 2 * math.pi * i / 180
        c, s, n = math.cos(t), math.sin(t), 2 / 2.5
        r = 1.0
        if kind == "shout":
            if i % 6:
                continue
            r = (1.0 if i % 12 else 1.26) * (1 + 0.07 * math.sin(i * 1.7))
        if kind == "thought":
            r = 1 + 0.075 * abs(math.sin(t * 5))
        pts.append((cx + a * r * math.copysign(abs(c) ** n, c), cy + b * r * math.copysign(abs(s) ** n, s)))
    return pts


def balloon(d, b, box, mouth, size, ink, f, lines):
    """White shape with a tail to the mouth; black first, white on top, so shape and tail are one line."""
    kind, (x0, y0, x1, y1) = b.get("kind", "speech"), box
    cx, cy, a, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    shapes, lw = [outline(cx, cy, a, h, kind)], max(3, size * 0.1)
    if mouth:
        dx, dy = mouth[0] - cx, mouth[1] - cy
        dist = math.hypot(dx, dy) or 1
        edge = 1 / max(abs(dx) / a, abs(dy) / h, 1e-6)  # where the way to the mouth leaves the balloon
        ex, ey = cx + dx * min(edge, 1) * 0.8, cy + dy * min(edge, 1) * 0.8
        k = max(0.0, 1 - size * 0.55 / dist)            # stops just before the mouth
        tx, ty = cx + dx * k, cy + dy * k
        if kind == "thought":
            for q, r in ((0.35, 0.36), (0.66, 0.25), (0.95, 0.15)):
                e = min(edge, 1) + (k - min(edge, 1)) * q
                px, py = cx + dx * e, cy + dy * e
                shapes.append([(px + size * r * math.cos(t / 6), py + size * r * math.sin(t / 6)) for t in range(38)])
        else:
            nx, ny, wide = -dy / dist, dx / dist, size * 0.42
            bend = size * 0.45 * (1 if dx > 0 else -1)
            left, right = [], []
            for q in (i / 12 for i in range(13)):
                px = ex + (tx - ex) * q + nx * bend * math.sin(math.pi * q)
                py = ey + (ty - ey) * q + ny * bend * math.sin(math.pi * q)
                left.append((px + nx * wide * (1 - q), py + ny * wide * (1 - q)))
                right.append((px - nx * wide * (1 - q), py - ny * wide * (1 - q)))
            shapes.append(left + right[::-1])
    for s in shapes:
        d.line(s + s[:2], fill="#8d8a94" if kind == "whisper" else ink, width=int(lw * 2), joint="curve")
    for s in shapes:
        d.polygon(s, fill="white")
    y = cy - len(lines) * size * 1.18 / 2 + size * 0.59
    for t in lines:
        d.text((cx, y), t, font=f, fill="#6b6873" if kind == "whisper" else ink, anchor="mm")
        y += size * 1.18


def build(spec, folder):
    p, bad = spec["page"], []
    size, ink, W, H = p.get("size", 36), p.get("ink", "#1d1b22"), p["w"], p["h"]
    if size < W * 11 / 390:
        bad.append(f"letters of {size} px are too small for a phone: take {math.ceil(W * 11 / 390)} or more")
    page = Image.new("RGB", (W * SS, H * SS), p.get("paper", "#fbf7ee"))
    d, S, face, m = ImageDraw.Draw(page), size * SS, p.get("font", ""), p.get("margin", 48) * SS
    f = font(S, face)
    if spec.get("title"):
        d.text((m, m + S * 0.85), spec["title"], font=font(int(S * 1.5), face), fill=ink, anchor="lm")
    for q, x, y, w, h in layout(spec):
        name, X, Y, PW, PH = q.get("id", "?"), x * SS, y * SS, w * SS, h * SS
        if q.get("image"):
            src = ImageOps.exif_transpose(Image.open(folder / q["image"])).convert("RGB")
            if src.width < w * 0.8 or src.height < h * 0.8:
                bad.append(f"panel {name}: the picture ({src.width} x {src.height}) is too small for {w} x {h}")
            pic = fill(src, PW, PH, q.get("focus", [0.5, 0.5]))
        else:
            pic = Image.new("RGB", (PW, PH), "#d9d6cf")
            g = font(int(S * 0.8), face)
            ImageDraw.Draw(pic).multiline_text((PW / 2, PH * 0.72), "\n".join(wrap(q.get("what", ""), g, PW * 0.8)), font=g, fill="#77737f", anchor="mm", align="center")
        c, done, covered, last = ImageDraw.Draw(pic), [], 0, None
        if q.get("caption"):
            ls, o = wrap(q["caption"], f, PW * 0.76), S * 2.3 if q.get("number") else 0  # o: room for the number
            cw, ch = max(f.getlength(t) for t in ls) + S * 1.1 + o, max(len(ls) * S * 1.18 + S * 0.6, o * 1.2)
            c.rectangle((0, 0, cw, ch), fill="#fff3c9", outline=ink, width=int(S * 0.1))
            for i, t in enumerate(ls):
                c.text((S * 0.55 + o, ch / 2 + S * 1.18 * (i + 0.5 - len(ls) / 2)), t, font=f, fill=ink, anchor="lm")
            done.append((0, 0, cw, ch))
        if q.get("number"):
            c.ellipse((S * 0.4, S * 0.4, S * 2.4, S * 2.4), fill=ink)
            c.text((S * 1.4, S * 1.4), str(q["number"]), font=font(int(S * 1.2), face), fill="white", anchor="mm")
            done.append((S * 0.4, S * 0.4, S * 2.4, S * 2.4))
        for b in q.get("balloons", []):
            say, at = b["say"], b["at"]
            if b.get("kind") == "sound":
                g = font(int(S * b.get("big", 2)), face)
                layer = Image.new("RGBA", pic.size)
                ImageDraw.Draw(layer).text((at[0] * PW, at[1] * PH), say, font=g, fill=b.get("colour", "#ffd23e"), stroke_width=int(S * 0.14), stroke_fill=ink, anchor="mm")
                layer = layer.rotate(b.get("turn", 8), center=(at[0] * PW, at[1] * PH), resample=Image.BICUBIC)
                pic.paste(layer, (0, 0), layer)
                continue
            if len(say.split()) > 20:
                bad.append(f"panel {name}: {len(say.split())} words in one balloon, 20 is the most: cut or make two")
            lines, tw, th = set_words(say, f, S, PW * b.get("max", 0.5))
            a, e = tw / 2 + S * 0.55, th / 2 + S * 0.4
            while any((f.getlength(t) / 2 / a) ** 2.5 + (abs((i + 0.5) * S * 1.18 - th / 2) + S * 0.42) ** 2.5 / e ** 2.5 > 0.9 for i, t in enumerate(lines)):
                a, e = a + S * 0.06, e + S * 0.05
            pad = S * (0.75 if b.get("kind") == "shout" else 0.3)
            if 2 * (a + pad) > PW or 2 * (e + pad) > PH:
                bad.append(f"panel {name}: '{say[:24]}' does not fit: fewer words or a bigger panel")
            cx = min(max(at[0] * PW, a + pad), PW - a - pad)
            cy = min(max(at[1] * PH, e + pad), PH - e - pad)
            box = (cx - a, cy - e, cx + a, cy + e)
            mouth = (b["mouth"][0] * PW, b["mouth"][1] * PH) if b.get("mouth") else None
            hit = lambda r: box[0] < r[2] and r[0] < box[2] and box[1] < r[3] and r[1] < box[3]
            if any(hit(r) for r in done):
                bad.append(f"panel {name}: '{say[:24]}' lies on another balloon or caption")
            if any(hit((k[0] * PW, k[1] * PH, k[2] * PW, k[3] * PH)) for k in q.get("keep", [])):
                bad.append(f"panel {name}: '{say[:24]}' covers a face or hand that must stay free")
            side = -1 if p.get("direction") == "rtl" else 1
            if last and cy < last[1] + last[2] and side * (cx - last[0]) < 0:
                bad.append(f"panel {name}: '{say[:24]}' is read before the balloon it answers")
            balloon(c, b, box, mouth, S, ink, f, lines)
            covered += 4 * a * e / PW / PH
            last, done = (cx, cy, e), done + [box]
        if covered > 0.35:
            bad.append(f"panel {name}: balloons hide {covered:.0%} of the picture, 35% is the most")
        page.paste(pic, (X, Y))
        d.rectangle((X, Y, X + PW, Y + PH), outline=ink, width=int(p.get("frame", 5) * SS))
    return page.resize((W, H), Image.LANCZOS), bad


def main(a):
    if len(a) == 2 and a[0] == "demo":
        from snail_race import demo
        if not demo(Path(a[1])):
            return 1
        a = ["make", str(Path(a[1]) / "page.json"), str(Path(a[1]) / "page.png")]
    if a[:1] not in (["make"], ["sizes"]) or len(a) != (3 if a[0] == "make" else 2):
        print(__doc__)
        return 2
    spec = json.loads(Path(a[1]).read_text(encoding="utf-8-sig"))
    for q, _, _, w, h in layout(spec):
        print(f"panel {q.get('id', '?')}: {w} x {h} px, that is {w / h:.2f} to 1")
    if a[0] == "sizes":
        return 0
    apart(a[2], a[1], *(Path(a[1]).parent / q["image"] for r in spec["rows"] for q in r["panels"] if q.get("image")))
    page, bad = build(spec, Path(a[1]).parent)
    page.save(a[2])
    print("\n".join("BAD  " + b for b in bad) or "good: words fit, faces are free, order is right", "\nsaved", a[2])
    return 1 if bad else 0


def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError, TypeError, AttributeError)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "JSONDecodeError": f"the plan is not proper JSON: {e}"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)


def apart(out, *read):
    if any(Path(out).resolve() == Path(r).resolve() for r in read): sys.exit(f"{out} is the original: give the new file another name. Nothing was written.")


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
