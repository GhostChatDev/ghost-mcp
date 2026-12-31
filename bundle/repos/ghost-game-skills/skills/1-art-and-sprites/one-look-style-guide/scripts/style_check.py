#!/usr/bin/env python3
"""Checks a folder of pictures against the look written down in style.json, and shows every stray pixel.

  python3 scripts/style_check.py demo OUT_FOLDER
  python3 scripts/style_check.py check style.json FOLDER OUT.png [--json OUT.json]

style.json comes from style_page.py. The first word of a file name is what it shows (foe_walk_01.png is a foe): sizes and forbidden
colours are looked up by it. "mend" = breaks the rules, exit 1. "look" = a guess of the script, a person decides.
"kind": "pixel" wants the exact colours, "painted" allows colours that lie near them."""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pixels import lab, light, rgb


def zoom_of(a):
    """2 when every picture point is really 2 x 2 pixels, and so on: a picture blown up before it came into the game."""
    for k in (8, 6, 5, 4, 3, 2):
        if a.shape[0] % k == 0 and a.shape[1] % k == 0 and min(a.shape[:2]) >= 4 * k and (a == a[::k, ::k].repeat(k, 0).repeat(k, 1)).all(): return k
    return 1


def test(path, style):
    """Returns (picture, stray mask, [(mark, words)])."""
    im = Image.open(path).convert("RGBA"); a = np.array(im); out = []; pixel = style.get("kind") == "pixel"
    names = [(k, c) for k, v in style["ramps"].items() for c in v["colours"]]; pal = np.array([rgb(c) for _, c in names])
    solid = a[..., 3] > 127; cut = not solid.all(); first = re.split(r"[^a-z]", os.path.basename(path).lower())[0]
    if not solid.any(): return im, solid, [("mend", "nothing in the picture")]
    seen, back = np.unique(a[solid][:, :3], axis=0, return_inverse=True); back = back.reshape(-1); count = np.bincount(back)
    dist = np.sqrt(((lab(seen)[:, None] - lab(pal)[None]) ** 2).sum(2)); near = dist.argmin(1); far = dist.min(1)
    off = far > (0.002 if pixel else 0.06); part = count[off].sum() / count.sum(); stray = np.zeros_like(solid); stray[solid] = off[back]
    worst = sorted(np.where(off)[0], key=lambda i: -count[i])[:2]
    tips = ", ".join("%02x%02x%02x -> %s" % (*seen[i], names[near[i]][1]) for i in worst); limit = 0 if pixel else 0.05
    out.append(("mend", f"{part:.0%} of it is off the palette: {tips}") if part > limit else ("ok", "colours are in the palette"))
    if pixel:
        soft = ((a[..., 3] > 0) & (a[..., 3] < 255)).sum()
        if soft: out.append(("mend", f"{soft} half clear pixels: soft edges are not pixel art")); stray |= (a[..., 3] > 0) & (a[..., 3] < 255)
        z = zoom_of(a)
        if z > 1: out.append(("mend", f"drawn {z} x too big: shrink to {im.width // z} x {im.height // z}, nearest"))
    jobs = np.array([names[i][0] for i in near])[back]
    for job, where in style.get("only_in", {}).items():
        share = (jobs == job).mean()
        if share > 0.005 and first not in where: out.append(("mend", f"{share:.0%} in '{job}' colours, allowed only in: {', '.join(where)}"))
    want = style["sizes"].get(first)
    if want:
        ys = np.where(solid.any(1))[0]; h = int(ys[-1] - ys[0] + 1); fine = abs(h - want) <= max(1, 0.15 * want)
        out.append(("ok" if fine else "mend", f"{h} px high, the page says {want}"))
    if cut and style["line"].get("around"):
        pad = np.pad(solid, 1); edge = solid & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        dark = light(a)[edge] < light(rgb(style["ramps"]["line"]["colours"][0])) + 6; out.append(("ok", "line all round") if dark.mean() >= 0.8 else ("mend", f"only {dark.mean():.0%} of the edge is line"))
    if cut:                                                 # light: in most rows the lit side must be brighter than the other
        l = light(a); inner = solid & (l > light(rgb(style["ramps"]["line"]["colours"][0])) + 6); votes = []
        for y in range(a.shape[0]):
            row = l[y][inner[y]]; k = len(row) // 4
            if k >= 2: votes.append(np.sign(np.round(row[:k].mean() - row[-k:].mean())))
        v = float(np.mean(votes)) * (1 if style["light"]["from"] == "left" else -1) if votes else 0
        out.append(("look", "seems lit from the wrong side") if v < -0.25 else ("ok", f"light from the {style['light']['from']}"))
    return im, stray, out


def check(style, folder, out, report=None):
    files = sorted(os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs if f.lower().endswith((".png", ".webp", ".bmp")))
    if not files: print("no pictures in", folder); return False, {}
    res = {os.path.relpath(f, folder): test(f, style) for f in files}; rows = (len(res) + 1) // 2; f1, f2 = ImageFont.load_default(20), ImageFont.load_default(15)
    board = Image.new("RGB", (1560, 60 + rows * 190), "#e9e8e0"); d = ImageDraw.Draw(board)
    d.text((24, 16), f"{style['name']}: the picture, its stray pixels in pink, what to mend", "#17182e", ImageFont.load_default(24))
    for i, (name, (im, stray, notes)) in enumerate(res.items()):
        x, y = 24 + i % 2 * 768, 60 + i // 2 * 190; bad = any(m == "mend" for m, _ in notes); d.rectangle([x, y, x + 748, y + 178], fill="#d5d6cf")
        k = min(150 / im.width, 150 / im.height); k = max(1, int(k)) if k >= 1 else k; size = (max(1, int(im.width * k)), max(1, int(im.height * k)))
        s = np.array(im); g = (light(s) * 1.6 + 60).astype(np.uint8); s[..., :3] = g[..., None]; s[stray] = (255, 0, 170, 255)
        for j, pic in enumerate((im, Image.fromarray(s))): p = pic.resize(size, Image.NEAREST); board.paste(p, (x + 14 + j * 160 + (150 - size[0]) // 2, y + 164 - size[1]), p)
        d.text((x + 340, y + 12), name, "#b0322c" if bad else "#17182e", f1); ty = y + 44
        for m, w in notes:
            colour = {"ok": "#2c6a4c", "look": "#8a5a10", "mend": "#b0322c"}[m]; line = m + " "
            for word in w.split() + [None]:
                if word is None or d.textlength(line + word, f2) > 390: d.text((x + 340, ty), line, colour, f2); ty += 20; line = "     "
                line += (word or "") + " "
        print(f"{name}: {'mend' if bad else 'ok'}"); [print("   ", m, w) for m, w in notes if m != "ok"]
    board.save(out); plain = {n: [list(x) for x in notes] for n, (_, _, notes) in res.items()}
    if report: json.dump(plain, open(report, "w"), indent=1)
    return not any(m == "mend" for v in plain.values() for m, _ in v), plain


def demo(out):
    from style_page import STYLE, page; from pixels import hero, foe, pot, hive
    page(STYLE, out); r = {k: v["colours"] for k, v in STYLE["ramps"].items()}; good, bad = f"{out}/good", f"{out}/bad"
    os.makedirs(good, exist_ok=True); os.makedirs(bad, exist_ok=True); h = hero(r)
    for n, pic in (("hero_stand", h), ("foe_stand", foe(r)), ("pot", pot(r)), ("hive", hive(r))): pic.save(f"{good}/{n}.png")
    a = np.array(h); a[..., 0] = np.clip(a[..., 0] * 1.12 + 6, 0, 255); Image.fromarray(a).save(f"{bad}/hero_too_red.png")
    h.resize((h.width * 2 // 3, h.height * 2 // 3), Image.BILINEAR).resize(h.size, Image.BILINEAR).save(f"{bad}/hero_soft.png")
    p = foe(r); p.resize((p.width * 2, p.height * 2), Image.NEAREST).save(f"{bad}/foe_big_pixels.png"); pot(r, line=False).save(f"{bad}/pot_no_line.png")
    pot(dict(r, loud=[r["danger"][0], r["danger"][1], r["hero"][2]])).save(f"{bad}/pot_red.png"); hive(r).transpose(Image.FLIP_LEFT_RIGHT).save(f"{bad}/hive_wrong_light.png")
    fine, _ = check(STYLE, good, f"{out}/good_board.png"); _, n = check(STYLE, bad, f"{out}/bad_board.png")
    must = {"hero_too_red.png": "off the palette", "hero_soft.png": "half clear", "foe_big_pixels.png": "2 x too big", "pot_no_line.png": "of the edge is line", "pot_red.png": "'danger'", "hive_wrong_light.png": "wrong side"}
    lost = [f for f, w in must.items() if not any(m != "ok" and w in x for m, x in n[f])]; ok = fine and not lost
    print("PASS: 4 good pictures pass, 6 faults are found" if ok else f"FAIL: good={fine}, not found: {lost}"); return ok


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]; rep = None
    if v and v[-1] in ("--json",): sys.exit(f"{v[-1]} needs a word or a number behind it")
    if "--json" in v: i = v.index("--json"); rep = v[i + 1]; del v[i:i + 2]
    if len(v) == 2 and v[0] == "demo": sys.exit(0 if demo(v[1]) else 1)
    if len(v) == 4 and v[0] == "check": sys.exit(0 if check(json.load(open(v[1])), v[2], v[3], rep)[0] else 1)
    sys.exit(__doc__)
