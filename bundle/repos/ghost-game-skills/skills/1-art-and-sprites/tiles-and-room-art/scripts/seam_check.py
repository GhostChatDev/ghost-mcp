#!/usr/bin/env python3
"""Finds seams in any tile sheet: lays every pair of tiles that may stand together and measures the joint.

  python3 scripts/seam_check.py demo OUT_FOLDER
  python3 scripts/seam_check.py check tiles.png layout.json OUT.png

layout.json as make_tiles.py writes it: "tile" (size), "tiles": [{"at": [column, row], "neighbours": bits, "variation": n}], and
"corners": false when the set has only 16 cases (bits 1 up, 4 right, 16 down, 64 left). A joint is a seam when the jump over it is
more than twice the usual jump between two neighbour columns inside the same two tiles. OUT.png shows the worst joints."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LIMIT = 2.0


def eye(a):
    """Colours as numbers that fit the eye (Oklab), times how solid the pixel is."""
    c = a[..., :3].astype(float) / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = c @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376], [0.0514459929, 0.1073969566, 0.6299787005]])
    lab = np.cbrt(m) @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662], [-0.0040720468, 0.4505937099, -0.8086757660]])
    s = a[..., 3:4] / 255.0; return np.concatenate([lab * s, s], 2)


def may_join(a, b, corners):
    """May b stand to the right of a? Both must tell the same story about the cells they both see."""
    if not (a & 4 and b & 64): return False
    if (a & 1 > 0) != (b & 128 > 0) and corners and b & 1: return False                      # the cell above a
    if (a & 16 > 0) != (b & 32 > 0) and corners and b & 16: return False                     # below a
    if (b & 1 > 0) != (a & 2 > 0) and corners and a & 1: return False                        # above b
    if (b & 16 > 0) != (a & 8 > 0) and corners and a & 16: return False                      # below b
    return True


def turn(mask):
    """The same tile seen after swapping x and y, so that up-down joints can be tested as left-right ones."""
    return sum(1 << {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 0, 7: 7}[b] for b in range(8) if mask >> b & 1)


def joints(sheet, layout):
    n = layout["tile"]; a = np.array(sheet.convert("RGBA")); corners = layout.get("corners", True); res = []
    cut = [(t, a[t["at"][1] * n:(t["at"][1] + 1) * n, t["at"][0] * n:(t["at"][0] + 1) * n]) for t in layout["tiles"]]
    for way in ("beside", "above"):
        ts = [(t, p if way == "beside" else p.transpose(1, 0, 2)) for t, p in cut]; ms = [t["neighbours"] if way == "beside" else turn(t["neighbours"]) for t, _ in ts]
        es = [eye(p) for _, p in ts]; inner = [np.linalg.norm(np.diff(e, axis=1), axis=2).mean(0) for e in es]
        for i, (t, p) in enumerate(ts):
            for j, (u, q) in enumerate(ts):
                if may_join(ms[i], ms[j], corners):
                    jump = np.linalg.norm(es[i][:, -1] - es[j][:, 0], axis=1).mean(); usual = np.concatenate([inner[i], inner[j]]); res.append((jump / max(usual.mean(), usual.max() / 3, 0.006), way, t, u, p, q))
    return sorted(res, key=lambda r: -r[0])


def check(sheet, layout, out):
    res = joints(sheet, layout); n = layout["tile"]; bad = [r for r in res if r[0] > LIMIT]; z = max(1, 128 // n)
    im = Image.new("RGB", (4 * 300 + 20, 2 * 330 + 60), "#e9e8e0"); d = ImageDraw.Draw(im); f = ImageFont.load_default(17)
    d.text((20, 16), f"{len(res)} joints, {len(bad)} seams. The 8 worst, the joint is between the two marks:", "#17182e", ImageFont.load_default(22))
    for k, (r, way, t, u, p, q) in enumerate(res[:8]):
        both = np.concatenate([p, q], 1); both = both if way == "beside" else both.transpose(1, 0, 2); pic = Image.fromarray(both).resize((both.shape[1] * z, both.shape[0] * z), Image.NEAREST)
        x, y = 20 + k % 4 * 300, 60 + k // 4 * 330; d.rectangle([x, y, x + 280, y + 270], fill="#6a7fae"); px, py = x + (280 - pic.width) // 2, y + (270 - pic.height) // 2; im.paste(pic, (px, py), pic); pink = "#ff00aa"
        if way == "beside": m = x + 140; d.line([(m, py - 14), (m, py - 3)], pink, 3); d.line([(m, py + pic.height + 3), (m, py + pic.height + 14)], pink, 3)
        else: m = y + 135; d.line([(px - 14, m), (px - 3, m)], pink, 3); d.line([(px + pic.width + 3, m), (px + pic.width + 14, m)], pink, 3)
        d.text((x, y + 276), f"{t['at']} {way} {u['at']}: {r:.1f} x", "#b0322c" if r > LIMIT else "#2c6a4c", f)
    im.save(out); print(f"{'ok  ' if not bad else 'mend'} {len(res)} joints measured, worst jump {res[0][0]:.2f} x the usual, {len(bad)} seams"); return not bad


def demo(out):
    from make_tiles import RAMPS, make
    sheet, _, _ = make(out, RAMPS); layout = json.load(open(f"{out}/layout.json")); good = check(sheet, layout, f"{out}/seams_good.png"); n = layout["tile"]; missed = 0
    broken = sheet.copy(); a = np.array(sheet)
    for t in layout["tiles"]:                                                    # the usual fault: a tile drawn alone, 5 px off its neighbours
        if t["neighbours"] in (124, 241) and t["variation"] == 0:
            c, r = (k * n for k in t["at"]); broken.paste(Image.fromarray(np.roll(a[r:r + n, c:c + n], 5, axis=0)), (c, r))
    broken.save(f"{out}/tiles_broken.png"); found = not check(broken, layout, f"{out}/seams_broken.png"); ok = good and found
    print("PASS: no seam in the set, and the two tiles moved by 5 px are found" if ok else f"FAIL: good={good}, broken found={found}"); return ok


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]
    if len(v) == 2 and v[0] == "demo": sys.exit(0 if demo(v[1]) else 1)
    if len(v) == 4 and v[0] == "check": sys.exit(0 if check(Image.open(v[1]), json.load(open(v[2])), v[3]) else 1)
    sys.exit(__doc__)
