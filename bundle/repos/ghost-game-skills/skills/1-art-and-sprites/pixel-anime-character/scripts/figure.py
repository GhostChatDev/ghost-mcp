#!/usr/bin/env python3
"""Standing pixel people with an anime face, from letter grids (heads.txt) and simple shapes (outfits.json). Needs numpy and Pillow.
  python3 figure.py demo  OUT                    figures, all faces, all hair styles, sizes, black shapes; checks them, exit 1 when wrong
  python3 figure.py make  OUT/me.png outfit=coat hair=bob look=calm build=woman height=75 palette=my.json item=spear add=scarf,beard,hat
  python3 figure.py heads OUT/heads.png view=right palette=my.json     every look and every hair style, enlarged and at real size
  python3 figure.py stamp hair=bob look=calm     one flat grid with its colours, to paste into a body of the Godot kit "draw"
  python3 figure.py body  ../references/keeper_body.gd OUT/keeper_hurt.gd hair=bob look=hurt palette=my.json     the same body with another head
  python3 figure.py sizes                        proportions in pixels for 48, 64, 75 and 96
  python3 figure.py check some.png               stray pixels, half-transparent pixels, number of colours
A palette is JSON: {"hair": "#8a5fc0", "coat": ["#1b2040", ... 5 colours dark to light], "eye": [3 colours], ...}; one colour alone becomes a ramp."""
import colorsys, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
GROUND = (74, 80, 106)
# letter -> (material, tone). Hair has 6 tones, cloth 5 (line, deep shadow, shadow, body, light)
LETTERS = {**{str(i): ("hair", i) for i in range(6)}, "o": ("skin", 0), "s": ("skin", 1), "S": ("skin", 2), "F": ("skin", 3), "b": ("blush", 0),
           "e": ("lash", 0), "W": ("white", 0), "w": ("white", 0), "c": ("white", 1), "p": ("eye", 0), "i": ("eye", 1), "j": ("eye", 2), "t": ("tear", 0),
           "m": ("mouth", 0), "M": ("mouth", 1), "T": ("mouth", 2), "B": ("hair", 1), "R": ("clip", 0), "r": ("clip", 1),
           **{c: ("coat", i) for i, c in enumerate("ACDEG")}}
EYE = set("eWpijc")
# Shoulder, waist, crotch, knee, ankle as a part of the way from chin to ground; and how wide each of them is against the slim woman.
BUILDS = {"woman": ((0.052, 0.27, 0.42, 0.68, 0.92), (1.0, 1.0, 1.0, 1.0, 1.0)), "man": ((0.045, 0.30, 0.44, 0.69, 0.92), (1.14, 1.12, 1.0, 1.08, 1.1)),
          "broad": ((0.03, 0.32, 0.47, 0.71, 0.92), (1.45, 1.42, 1.3, 1.35, 1.3)), "child": ((0.05, 0.36, 0.52, 0.73, 0.90), (0.86, 1.0, 1.0, 1.0, 1.05))}
ROWS75 = [17, 20, 32.7, 41.4, 56.4, 70.4, 75]          # what outfits.json is drawn for: chin, shoulder, waist, crotch, knee, ankle, ground


def grids():
    out = {}; name = None
    for line in open(os.path.join(HERE, "heads.txt"), encoding="utf-8").read().split("\n"):
        head = re.match(r"\[(.+)\](?: at (-?\d+) (-?\d+))?", line)
        if head: name = head[1]; out[name] = ((int(head[2] or 0), int(head[3] or 0)), [])
        elif name and line.strip(): out[name][1].append(line)
    return out


GRIDS = grids()
BOOK = json.load(open(os.path.join(HERE, "outfits.json"), encoding="utf-8"))
OUTFITS = [k for k in BOOK if k not in ("palette", "cast", "scarf", "items")]; ADD = ("scarf", "beard", "hat")


def wrong(text): sys.exit("WRONG: " + text)
def pick(word, value, there):
    if value not in there: wrong(f"{word} {value} is not known. There are: {', '.join(there)}")
    return value


def names(kind, view):
    """Looks or hair styles there are for a view: right, front, side or small."""
    return [n.split()[2 if kind == "look" else 1] for n in GRIDS if (n.startswith(f"look {view} ") if kind == "look" else re.fullmatch(rf"hair \S+ {view} front", n))]


def ramp(colour, tones):
    """A ramp from one colour: shadows turn towards blue violet and lights towards yellow, never only darker and lighter."""
    r, g, b = (int(colour[k:k + 2], 16) / 255 for k in (1, 3, 5)); h, l, s = colorsys.rgb_to_hls(r, g, b); out = []
    for i in range(tones):
        d = (i - (tones - 2)) / (tones - 2)                               # -1 the line, 0 the colour itself, above it the light
        aim = 0.72 if d < 0 else 0.14; way = (aim - h + 0.5) % 1 - 0.5
        hue = (h + max(-0.11, min(0.11, way)) * min(1, abs(d) * 1.1)) % 1
        light = l * (1 + 0.80 * d) if d < 0 else l + (0.96 - l) * 0.5 * min(1, d * 2.2)
        out.append("#%02x%02x%02x" % tuple(round(255 * v) for v in colorsys.hls_to_rgb(hue, light, s * (1 - 0.15 * abs(d)))))
    return out


def palette(more=None):
    p = dict(BOOK["palette"])
    if not isinstance(more or {}, dict): wrong('a palette is {"hair": "#c8683c", ...}')
    for k, v in (more or {}).items():
        tones = len(p[pick("palette colour", k, p)])
        if any(not re.fullmatch("#[0-9a-fA-F]{6}", str(c)) for c in (v if isinstance(v, list) else [v])) or isinstance(v, list) and len(v) != tones:
            wrong(f'the colour of {k} must be "#rrggbb" or a list of {tones} of them, dark to light')
        p[k] = ramp(v, tones) if isinstance(v, str) and tones > 2 else [v] * tones if isinstance(v, str) else v
    return {k: [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in v] for k, v in p.items()}


def head_layers(view="right", hair="bob", look="calm", add=()):
    """Two dictionaries (x, y) -> letter: what lies behind the body and what lies before it."""
    def lay(name, on, only=None):
        (ax, ay), rows = GRIDS[name]
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c != "." and (only is None or (c in only) == (only == "B")): on[(x + ax, y + ay)] = c
    behind, front = {}, {}
    if f"hair {hair} {view} back" in GRIDS: lay(f"hair {hair} {view} back", behind)
    lay("small right" if view == "small" else f"face {view}", front)
    lay(f"look {view} {look}", front, "~")
    if hair != "none":
        skull = {q for q in front if q[1] <= (5 if view == "small" else 8)}; lay(f"hair {hair} {view} front", front)
        for y in range(18):                                                # nor behind a pony tail
            row = [x for x, v in front if v == y and front[(x, v)] in "012345"]
            for q in [q for q in front if row and q[1] == y and q[0] < min(row) and front[q] in "osSF"]: del front[q]
        skull = {q for q in skull if front.get(q, "0") in "osSF"}; more = True
        while more:                                                        # the bald skull must not peep out beside the hair
            more = {q for q in skull if any((q[0] + dx, q[1] + dy) not in front for dx, dy in ((1, 0), (-1, 0), (0, -1)))}
            for q in more: del front[q]; skull.discard(q)
    lay(f"look {view} {look}", front, "B")                                 # brows shine through the fringe
    for a in ("beard", "hat"):
        if a in add and f"add {view} {a}" not in GRIDS: wrong(f"no {a} is drawn for view={view}, only for right and small")
        for on in (behind, front) if a in add and a == "hat" else ():      # no hair above the brim
            for q in [q for q in on if q[1] < 3]: del on[q]
        if a in add: lay(f"add {view} {a}", front)
    return behind, front


def put(img, letters, pal, x0, y0):
    for (x, y), c in letters.items():
        m, t = LETTERS[c]
        if 0 <= y + y0 < img.shape[0] and 0 <= x + x0 < img.shape[1]: img[y + y0, x + x0] = (*pal[m][t], 255)


def mask(points, w, h, line=0.0):
    k = 8; im = Image.new("L", (w * k, h * k)); d = ImageDraw.Draw(im); pts = [(x * k, y * k) for x, y in points]
    if line: d.line(pts, fill=255, width=max(1, round(line * k)), joint="curve")
    else: d.polygon(pts, fill=255)
    return np.asarray(im, float).reshape(h, k, w, k).mean((1, 3)) >= (105 if line else 127)


def shift(m, dx, dy):
    out = np.zeros_like(m); h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def rows_of(build, height, chin):
    parts, wide = BUILDS[build]; long = height - chin
    return [chin] + [chin + p * long for p in parts] + [height], wide, long / 58.0


def figure(outfit="coat", hair="bob", look="calm", build="woman", height=75, pal=None, item=None, add=""):
    """(picture, letters of the head on the picture). Light comes from the front above, so the side to the left is the shadow side."""
    pal = pal or palette(); add = [pick("add", a, ADD) for a in add.split(",") if a]
    height = int(height); big = height >= 70 or build == "child"; view = "right" if big else "small"; chin = 17 if big else 13
    if not big:
        near = {"spiky": "messy", "tail": "long", "buns": "bob", "laugh": "smile", "shout": "angry", "hurt": "shut", "sad": "calm", "cool": "calm", "surprised": "calm"}
        for word, v in (("hair", hair), ("look", look)):
            if v in near: print(f"note: {word}={v} is not drawn for the small head (under 70 px), {near[v]} is taken")
        hair, look = near.get(hair, hair), near.get(look, look)
    rows, wide, k = rows_of(build, height, chin); w = int(76 * max(1, k) * max(1, wide[0])) + 8; h = height + 48; cx = w // 2; top = 44
    wides = [min(wide[0], 1.12), *wide, wide[-1]]
    def at(p): return cx + p[0] * float(np.interp(p[1], ROWS75, wides)) * k, top + (float(np.interp(p[1], ROWS75, rows)) if p[1] >= 17 else rows[0] + (p[1] - 17) * k)
    img = np.zeros((h, w, 4), np.uint8); behind, front = head_layers(view, hair, look, add); hx = cx - (10 if big else 7); parts = []
    for part in BOOK[outfit]:
        if part == "head" and "scarf" in add: parts += BOOK["scarf"]
        if "hand" not in part: parts.append(part); continue
        what = item or part.get("own", "none"); (ax, ay), side = at(part["hand"]), -1 if part.get("flip") else 1          # the thing in the hand; long ones stand on the ground
        def held(p): return ax + side * p[0] * k, at((0, p[1]))[1] if what in ("spear", "staff") else ay + p[1] * k
        parts += [{**q, "p": [held(p) for p in q["p"]], "folds": [[f[0], f[1], [held(p) for p in f[2]]] for f in q.get("folds", [])], "there": 1} for q in BOOK["items"][what]]
    for part in parts:
        if part == "hair back": put(img, behind, pal, hx, top); continue
        if part == "head": put(img, front, pal, hx, top); continue
        tones = pal[part["m"]]; to = (lambda p: p) if "there" in part else at; m = mask([to(p) for p in part["p"]], w, h, part.get("line", 0) * k)
        base = part.get("base", 3); tone = np.full((h, w), base)
        s = max(1, round(part.get("shade", 2) * k)) if part.get("shade", 2) else 0; far = m
        for i in range(1, s + 2): far = far & shift(m, i, 0)
        if s: tone[m & ~far] = base - 1
        if part.get("light", 1): tone[m & far & ~(shift(m, -2, 0) & shift(m, -1, 1))] = min(4, base + 1)
        for t, thick, pts in part.get("folds", []): tone[mask([to(p) for p in pts], w, h, thick * max(0.75, k))] = t
        if part.get("edge", 1):
            tone[m & ~(shift(m, -1, 0) & shift(m, 0, 1))] = part.get("edge", 1 + (part["m"] == "skin"))        # towards the light: a softer line
            tone[m & ~(shift(m, 1, 0) & shift(m, 0, -1))] = int(part["m"] == "skin")      # small hands need a soft line
        for t in range(5): img[m & (tone == t)] = (*tones[min(t, len(tones) - 1)], 255)
    return img, {(x + hx, y + top): c for (x, y), c in front.items()}


def check(img, letters=None, most=60, loose_ok=0):
    """Faults in plain words. `letters`: of the head, only known for our own figures."""
    a = img[..., 3]; solid = a > 0; bad = []; pad = np.pad(solid, 1); n = sum(np.roll(pad, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)[1:-1, 1:-1]
    stray = int((solid & (n == 0)).sum()); half = int(((a > 0) & (a < 255)).sum()); colours = len(np.unique(img[solid][:, :3], axis=0))
    if stray > loose_ok: bad.append(f"{stray} single stray pixels")
    if half: bad.append(f"{half} half-transparent pixels")
    if colours > most: bad.append(f"{colours} colours, more than {most}")
    if solid[0].any() or solid[-1].any() or solid[:, 0].any() or solid[:, -1].any(): bad.append("the figure touches the border of its picture")
    eyes = [q for q, c in (letters or {}).items() if c in EYE]
    for x, y in eyes:
        if any(not (0 <= y + dy < len(a) and 0 <= x + dx < len(a[0]) and solid[y + dy, x + dx]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): bad.append(f"the eye at {x},{y} touches the edge of the head"); break
    if letters is not None and len(eyes) < 4: bad.append("the eyes are covered")
    return bad


def crop(img, air=2):
    ys, xs = np.nonzero(img[..., 3]); return np.pad(img[ys.min():ys.max() + 1, xs.min():xs.max() + 1], ((air, air), (air, air), (0, 0)))


def board(pics, zoom, across=99, ground=GROUND, real=True):
    """Pictures side by side on their feet, enlarged, each with its real size beside it."""
    rows = [pics[i:i + across] for i in range(0, len(pics), across)]; made = []
    for row in rows:
        h = max(p.shape[0] for p in row) * zoom; line = Image.new("RGB", (sum(p.shape[1] * (zoom + bool(real)) + 6 for p in row), h + 4), ground); x = 0
        for p in row:
            im = Image.fromarray(p)
            for z in (zoom, 1)[:1 + bool(real)]: b = im.resize((im.width * z, im.height * z), 0); line.paste(b, (x, h - b.height), b); x += b.width
            x += 6
        made.append(line)
    out = Image.new("RGB", (max(m.width for m in made), sum(m.height for m in made)), ground); y = 0
    for m in made: out.paste(m, (0, y)); y += m.height
    return out


def head_picture(view, hair, look, pal):
    img = np.zeros((44, 40, 4), np.uint8); behind, front = head_layers(view, hair, look); put(img, behind, pal, 10, 6); put(img, front, pal, 10, 6)
    return img, {(x + 10, y + 6): c for (x, y), c in front.items()}


def heads(view, pal, zoom=8):
    looks, hairs = names("look", view), names("hair", view); pics = [(hairs[i % len(hairs)] if view != "right" else "bob", l) for i, l in enumerate(looks)] + [(x, looks[0]) for x in hairs]
    made = [head_picture(view, x, l, pal) for x, l in pics]
    return board([crop(m[0], 1) for m in made], zoom, 5), [f"{view} {p}: {b}" for p, m in zip(pics, made) for b in check(*m)]


def main(args):
    if not args or args[0] not in ("demo", "make", "heads", "stamp", "body", "sizes", "check"): sys.exit(__doc__)
    job, o = args[0], dict(a.split("=", 1) for a in args[1:] if "=" in a); files = [a for a in args[1:] if "=" not in a]
    if len(files) < {"sizes": 0, "stamp": 0, "body": 2}.get(job, 1): sys.exit(__doc__)
    view = o.get("view", "right"); known = {"item": list(BOOK["items"]), "add": ADD, "view": ["right", "front", "side", "small"], "build": list(BUILDS), "look": names("look", view), "hair": names("hair", view), "outfit": OUTFITS}
    for k, v in o.items():
        if k not in (*known, "height", "palette"): sys.exit(f"{k}=: not a word I know. There is: {', '.join(known)}, height, palette")
        if k in ("item", "add") and job != "make" and not (v == "beard" and job in ("stamp", "body")): wrong(f"{k}={v} works only with make (add=beard with stamp and body too)")
        if k != "add" and v not in known.get(k, [v]): sys.exit(f"{k}={v} is not here. There is: {', '.join(known[k])}")
    if not o.get("height", "75").isdigit() or not 46 <= int(o.get("height", 75)) <= 110: sys.exit(f"height={o['height']}: pixels from 46 to 110, best 48 to 96")
    if job in ("make", "heads"):
        if not files[0].endswith(".png"): wrong(f"{files[0]}: the name of the picture must end in .png")
        os.makedirs(os.path.dirname(os.path.abspath(files[0])), exist_ok=True)
    pal = palette(json.load(open(o.pop("palette"), encoding="utf-8")) if "palette" in o else None); bad = []
    if job == "make":
        img, letters = figure(pal=pal, **o); img2 = crop(img); Image.fromarray(img2).save(files[0]); big = Image.fromarray(img2)
        big.resize((big.width * 8, big.height * 8), 0).save(files[0][:-4] + "_x8.png"); bad = check(img, letters)
    elif job == "heads": pic, bad = heads(o.get("view", "right"), pal); pic.save(files[0])
    elif job == "check": bad = check(np.asarray(Image.open(files[0]).convert("RGBA")))
    elif job in ("stamp", "body"):
        _, front = head_layers(o.get("view", "right"), o.get("hair", "bob"), o.get("look", "calm"), [o.get("add", "")]); used = sorted(set(front.values()))
        rows = ",\n".join('\t"%s"' % "".join(front.get((x, y), ".") for x in range(20)) for y in range(max(y for _, y in front) + 1))
        ink = "{%s}" % ", ".join('"%s": "#%02x%02x%02x"' % (c, *pal[LETTERS[c][0]][LETTERS[c][1]]) for c in used)
        if job == "stamp": print(f'"stamp": [\n{rows}],\n"colours": {ink}')
        else:
            text = open(files[0], encoding="utf-8").read(); text = re.sub(r"(const INK: Dictionary = )\{.*?\}", lambda m: m[1] + ink, text, flags=re.S)
            open(files[1], "w", encoding="utf-8").write(re.sub(r"(const FACE: Array = )\[.*?\]", lambda m: f"{m[1]}[\n{rows}]", text, flags=re.S))
    elif job == "sizes": import figure_demo; figure_demo.sizes()
    elif job == "demo": import figure_demo; bad = figure_demo.demo(files[0])
    print("\n".join("WRONG: " + b for b in bad) or "OK"); sys.exit(1 if bad else 0)


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is not known here" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err)
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__": sys.excepthook = plain; main(sys.argv[1:])
