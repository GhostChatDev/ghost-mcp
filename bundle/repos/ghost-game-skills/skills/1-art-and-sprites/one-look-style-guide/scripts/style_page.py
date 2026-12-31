#!/usr/bin/env python3
"""One page that holds the whole look of a game, as a picture, plus palette.json, palette.hex and palette.gpl.

  python3 scripts/style_page.py demo OUT_FOLDER
  python3 scripts/style_page.py page style.json OUT_FOLDER [hero.png]

Start from the demo's style.json: change words, colours and sizes, run "page" again. The palette is measured too: 12 to 24
colours, steps you can see, a hero lighter than the world, danger that colour-blind players can tell from the loud colour."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pixels import Px, hero, foe, pot, hive, block, tree, scene, lab, light, see_as, rgb

STYLE = {
    "name": "Night orchard", "kind": "pixel", "feeling": "Cold blue night, one warm thing that somebody left for you.",
    "screen": [640, 360],
    "ramps": {
        "line": {"job": "line round things, deepest dark", "colours": ["17182e"]},
        "far": {"job": "sky, far hills, cloth", "colours": ["262a4c", "3f4c7c", "6a7fae", "a9c3c4"]},
        "world": {"job": "stone you stand on", "colours": ["382f45", "564c63", "7d7288", "b0a6ab"]},
        "grow": {"job": "moss, leaves: soft edges", "colours": ["1f4245", "2f6a55", "6c9f4f", "b9c65e"]},
        "hero": {"job": "hero, letters: lightest", "colours": ["b8956a", "ead7a6", "fbf3d8"]},
        "skin": {"job": "faces and hands", "colours": ["a65f52", "d98f6c"]},
        "loud": {"job": "light, things to take", "colours": ["b4602c", "f7b43a", "ffe08a"]},
        "danger": {"job": "what hurts, nothing else", "colours": ["8c2340", "e0455a"]}},
    "share": {"big": ["line", "far"], "medium": ["world", "grow"], "small and loud": ["hero", "skin", "loud", "danger"]},
    "only_in": {"danger": ["foe", "trap", "hit"]},
    "line": {"px": 1, "around": True, "words": "1 px, darkest colour, all round. Never inside the shape, never on far layers."},
    "light": {"from": "left", "words": "From the top left, always. Light edge 1 px, shadow lower right a quarter of the shape."},
    "texture": {"words": "Calm fields, marks in groups of 3, half of every surface stays empty."},
    "shapes": {"round": "helps you", "blocks": "carries you", "points": "hurts you"},
    "sizes": {"hero": 48, "foe": 42, "pot": 17, "hive": 27, "door": 72, "tile": 32},
    "never": ["pure black or pure white", "a second pixel size, or soft edges", "danger red on harmless things",
              "light from the right", "more detail than the hero has"]}
NEED = {"line": 1, "far": 4, "world": 4, "grow": 4, "hero": 3, "skin": 2, "loud": 3, "danger": 2}
BG, TEXT, SOFT = "#e9e8e0", "#17182e", "#5a5f73"


def font(n): return ImageFont.load_default(n)


def judge(style):
    """The palette in numbers. Returns [(ok, words)]."""
    r = {k: v["colours"] for k, v in style["ramps"].items()}; every = list(dict.fromkeys(c.lower() for v in r.values() for c in v)); out = []
    out.append((12 <= len(every) <= 24, f"{len(every)} colours (12 to 24)"))
    flat = [k for k, v in r.items() if any(light(rgb(b)) - light(rgb(a)) < 8 for a, b in zip(v, v[1:]))]
    out.append((not flat, "each step of a ramp is 8 or more lighter" + (f": not in {', '.join(flat)}" if flat else "")))
    near = min(((float(np.linalg.norm(lab(rgb(a)) - lab(rgb(b)))), a, b) for i, a in enumerate(every) for b in every[:i]))
    out.append((near[0] >= 0.03, f"no two colours nearly the same (closest: {near[1]} and {near[2]})"))
    gap = light(rgb(r["hero"][-2])) - light(rgb(r["world"][len(r["world"]) // 2])); out.append((abs(gap) >= 25, f"hero is {abs(gap):.0f} {'lighter' if gap > 0 else 'darker'} than the stone (25 or more)"))
    for eye in ("no green", "no red"):
        d = float(np.linalg.norm(lab(see_as(rgb(r["danger"][-1]), eye)) - lab(see_as(rgb(r["loud"][len(r["loud"]) // 2]), eye)))
                  ); out.append((d >= 0.12, f"danger and loud apart for eyes with {eye}: {d:.2f} (0.12 or more)"))
    out.append((not {"000000", "ffffff"} & {c.lower() for c in every}, "no pure black, no pure white")); return out


def grow(im, z): return im.resize((im.width * z, im.height * z), Image.NEAREST)


def page(style, out, hero_png=None):
    os.makedirs(out, exist_ok=True); r = {k: v["colours"] for k, v in style["ramps"].items()}
    for k, n in NEED.items():
        if len(r.get(k, [])) < n: sys.exit(f"style.json: ramp '{k}' needs {n} colours, dark to light (a colour may stand in two ramps)")
    im = Image.new("RGB", (1600, 1210), BG); d = ImageDraw.Draw(im)
    def words(x, y, text, size=17, colour=TEXT, wide=10**6, gap=5):                          # writes text, breaks lines, gives the next y
        line = ""
        for w in text.split() + [None]:
            if w is None or d.textlength(line + w, font(size)) > wide: d.text((x, y), line, colour, font(size)); y += size + gap; line = ""
            line += (w or "") + " "
        return y
    d.text((40, 24), style["name"], TEXT, font(40)); d.text((40, 76), style["feeling"], SOFT, font(21))
    own = Image.open(hero_png).convert("RGBA") if hero_png else hero(r); own = own.crop(own.getchannel("A").getbbox())
    if own.height != style["sizes"]["hero"]: own = own.resize((round(own.width * style["sizes"]["hero"] / own.height), style["sizes"]["hero"]), Image.NEAREST)
    picture = scene(r, own); im.paste(grow(picture, 2), (40, 116))                            # the key picture, 500 x 230 px of game
    g = light(np.array(picture)) * 2.55; im.paste(Image.fromarray(g.astype(np.uint8)), (1064, 116))
    words(1064, 352, "The same picture in grey: hero, danger and way must still be found.", 16, SOFT, 490)
    y = 408; d.text((1064, y), "How much of each", TEXT, font(20)); x = 1064
    for (word, names), part in zip(style["share"].items(), (0.70, 0.25, 0.05)):
        cs = [c for n in names for c in r[n]]; w = 496 * part
        for i, c in enumerate(cs): d.rectangle([x + w * i / len(cs), y + 32, x + w * (i + 1) / len(cs), y + 78], fill="#" + c)
        left = part > 0.1; d.text((x if left else 1560, y + (84 if left else 104)), f"{word} {part:.0%}", SOFT, font(15), anchor=None if left else "ra"); x += w
    d.text((40, 592), "Colours and their jobs", TEXT, font(24)); x = 40
    size = min(60, (1520 - 14 * (len(r) - 1)) // sum(map(len, r.values())))
    for name, v in style["ramps"].items():
        x0 = x
        for c in v["colours"]: d.rectangle([x, 630, x + size - 1, 630 + 70], fill="#" + c); d.text((x + 3, 704), c, SOFT, font(13)); x += size
        wide = max(x - x0 + 4, 60); words(x0, 726, name, 17); words(x0, 748, v["job"], 14, SOFT, wide, 3); x += 14
    y = 832; col = [40, 250, 505, 715, 1290]; d.line([(40, y - 14), (1560, y - 14)], "#c3c3ba", 2)
    for cx, t in zip(col, ("Shapes", "Line", "Light", "Sizes, in game pixels", "Never")): d.text((cx, y), t, TEXT, font(24))
    # shapes: three black forms and what each promises
    for i, (k, w) in enumerate(style["shapes"].items()):
        bx, by = 40, y + 44 + i * 96; ink = "#" + r["line"][0]
        if k == "round": d.ellipse([bx, by, bx + 76, by + 76], ink)
        elif k == "blocks": d.rounded_rectangle([bx, by + 6, bx + 80, by + 72], 6, ink)
        else: d.polygon([(bx + 40, by - 4), (bx + 54, by + 30), (bx + 84, by + 26), (bx + 60, by + 48), (bx + 72, by + 78), (bx + 38, by + 60), (bx + 4, by + 76), (bx + 22, by + 46), (bx, by + 22), (bx + 28, by + 28)], ink)
        d.text((bx + 100, by + 16), k, TEXT, font(18)); d.text((bx + 100, by + 40), w, SOFT, font(16))
    def tick(cx, cy, good):
        if good: d.line([(cx, cy + 8), (cx + 7, cy + 16), (cx + 22, cy - 4)], "#2c7a52", 5)
        else: d.line([(cx, cy - 4), (cx + 18, cy + 16)], "#c03440", 5); d.line([(cx + 18, cy - 4), (cx, cy + 16)], "#c03440", 5)
    # line and texture: right beside wrong, zoomed
    a = pot(r); b = pot(r, line=False).resize((9, 10), Image.BILINEAR).resize((a.width, a.height), Image.BILINEAR)
    for i, (pic, ok) in enumerate(((a, True), (b, False))): p = grow(pic, 5); im.paste(p, (250 + i * 118, y + 46), p); tick(285 + i * 118, y + 160, ok)
    yy = words(250, y + 190, style["line"]["words"], 15, SOFT, 225)
    for i, noise in enumerate((False, True)): im.paste(grow(block(r, noise), 2), (250 + i * 104, yy + 10)); tick(320 + i * 104, yy + 52, not noise)
    words(250, yy + 82, style["texture"]["words"], 15, SOFT, 225)
    # light: a ball and a block with the arrow
    p = Px(44, 46); p.oval(22, 14, 12, 12, r["world"], 2, 6); p.box(10, 29, 35, 44, r["world"], 2, 4); p = grow(p.image(r), 4); im.paste(p, (530, y + 50), p)
    d.line([(506, y + 52), (546, y + 84)], "#" + r["loud"][1], 7); d.polygon([(562, y + 97), (534, y + 90), (550, y + 68)], "#" + r["loud"][1])
    words(505, y + 250, style["light"]["words"], 15, SOFT, 185)
    # sizes: a row on a grid of tiles
    base, z = y + 262, 2.2; tile = style["sizes"].get("tile", 32); things = {"hero": own, "foe": foe(r), "pot": pot(r), "hive": hive(r)}; x = 725
    for i in range(4): yy = base - i * tile * z; d.line([(715, yy), (1262, yy)], "#c3c3ba", 2)
    for k, px in style["sizes"].items():
        h = round(px * z); pic = things.get(k)
        if pic: p = pic.resize((round(pic.width * h / pic.height), h), Image.NEAREST); im.paste(p, (int(x), int(base - h)), p); w = p.width
        else: w = int(h * (0.56 if k == "door" else 1)); d.rectangle([x, base - h, x + w, base], fill="#" + r["world"][2 if k == "tile" else 1])
        d.text((x + w / 2, base + 16), k, TEXT, font(15), anchor="mm"); d.text((x + w / 2, base + 36), str(px), SOFT, font(15), anchor="mm"); x += w + 13
    words(715, base + 58, f"Lines: every {tile} px, one tile. Screen {style['screen'][0]} x {style['screen'][1]}, shown larger only by whole numbers.", 15, SOFT, 530)
    yy = y + 50
    for w in style["never"]: tick(1292, yy + 2, False); yy = words(1326, yy, w, 17, TEXT, 240) + 14
    im.save(f"{out}/style_page.png")
    json.dump(style, open(f"{out}/style.json", "w"), indent=1); flat = [(c, f"{k} {i + 1}") for k, v in r.items() for i, c in enumerate(v)]
    json.dump({"name": style["name"], "colours": [{"hex": c, "name": n, "job": style["ramps"][n.split()[0]]["job"]} for c, n in flat]}, open(f"{out}/palette.json", "w"), indent=1)
    open(f"{out}/palette.hex", "w").write("".join(c + "\n" for c, _ in flat))
    open(f"{out}/palette.gpl", "w").write(f"GIMP Palette\nName: {style['name']}\n#\n" + "".join("%3d %3d %3d\t%s\n" % (*rgb(c), n) for c, n in flat))
    notes = judge(style); [print("ok  " if ok else "mend", w) for ok, w in notes]; return all(ok for ok, _ in notes)


def demo(out):
    good = page(STYLE, out); used = {tuple(c) for c in np.array(scene({k: v["colours"] for k, v in STYLE["ramps"].items()}, hero({k: v["colours"] for k, v in STYLE["ramps"].items()}))).reshape(-1, 3)}
    known = {rgb(c) for v in STYLE["ramps"].values() for c in v["colours"]}; ok = good and used <= known
    print("PASS: palette is sound, the key picture uses only its colours" if ok else f"FAIL: {len(used - known)} colours that are not in the palette"); return ok


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]
    if len(v) == 2 and v[0] == "demo": sys.exit(0 if demo(v[1]) else 1)
    if len(v) in (3, 4) and v[0] == "page": sys.exit(0 if page(json.load(open(v[1])), v[2], *v[3:]) else 1)
    sys.exit(__doc__)
