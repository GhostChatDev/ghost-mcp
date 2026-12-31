#!/usr/bin/env python3
"""Finds and mends what people see in sprite frames: jumping feet, wobbling size, soft edges, halos, stray pixels, wrong colours, empty
and double frames. For pixel art. Needs numpy and Pillow.
  python3 scripts/sprite_check.py check FRAMES_FOLDER OUT [--free jump,slash] [--palette hero.hex] [--key none]
  python3 scripts/sprite_check.py mend  FRAMES_FOLDER OUT [the same]       mended frames in OUT/mended, the old ones are not touched
  python3 scripts/sprite_check.py demo  OUT                                plants every fault in a good sheet and proves that it is found

Frames are called <clip>_<number>.png, all of one size. A sheet: cut it first (skill sprite-sheet-packer, `cut`).
--free: clips that leave the ground, strike or burst; feet, size, side and loose bits are not judged there.
--palette: a text file, one #rrggbb per line; every other colour is a fault. Without it only near doubles of a colour are found.
--key: the ground the figure was cut from: magenta, green, white, none, or #rrggbb. Without it the first three are tried.
Exit 1: something was found (check) or is still there (mend). OUT/marked.png shows the places, OUT/report.json the numbers."""
import json, os, re, shutil, sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw

KEYS = {"magenta": (255, 0, 255), "green": (0, 255, 0), "white": (255, 255, 255)}
CROSS = ((0, 1), (0, -1), (1, 0), (-1, 0))
SIZE, SIDE, SPECK, NEAR = 0.06, 0.05, 3, 26   # size may differ 6 %, the chest 5 % of the height; a speck has 3 px; colours nearer than 26 are one


def moved(a, dy, dx, fill=0):
    h, w = a.shape[:2]
    return np.pad(a, [(1, 1), (1, 1)] + [(0, 0)] * (a.ndim - 2), constant_values=fill)[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]


def rim(solid):
    return solid & ~np.all([moved(solid, *d, False) for d in CROSS], 0)


def lumps(solid):
    """Groups of touching pixels (also over a corner), the biggest first -> list of masks."""
    left, out = solid.copy(), []
    while left.any():
        m, more = None, np.zeros_like(left)
        more[np.unravel_index(np.argmax(left), left.shape)] = True
        while m is None or (more != m).any():
            m = more
            more = np.any([moved(m, dy, dx, False) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0) & left
        out.append(m)
        left &= ~m
    return sorted(out, key=lambda m: -m.sum())


def words(a):
    return a[..., 0].astype(int) * 65536 + a[..., 1].astype(int) * 256 + a[..., 2]


def rgb(v):
    return np.stack([np.asarray(v) >> k & 255 for k in (16, 8, 0)], -1).astype(float)


def shift(a, dx, dy):
    out, (h, w) = np.zeros_like(a), a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def resized(a, k, foot):
    """k times as big around the feet, by whole pixels."""
    y, x = np.mgrid[:a.shape[0], :a.shape[1]] + 0.5
    sy, sx = np.floor((y - foot[1]) / k + foot[1]).astype(int), np.floor((x - foot[0]) / k + foot[0]).astype(int)
    ok = (sy >= 0) & (sx >= 0) & (sy < a.shape[0]) & (sx < a.shape[1])
    out = np.zeros_like(a)
    out[ok] = a[sy[ok], sx[ok]]
    return out


def colours_of(frames, keys, palette):
    """-> {wrong colour: right colour} for halos and for colours outside the palette, looked up over all frames together."""
    all_, edge = Counter(), Counter()
    for a in frames.values():
        s = a[..., 3] > 0
        all_.update(words(a)[s].tolist())
        edge.update(words(a)[rim(s)].tolist())
    halo, wrong = {}, {}
    keep = {int(h, 16) for h in palette} if palette else set()
    for k in keys:
        for c in [c for c in all_ if edge[c] >= 0.85 * all_[c] and c not in keep]:          # a halo is seen only along the outline
            others = [p for p in all_ if p != c and p not in halo and (p in keep or not palette)]
            if not others or np.abs(rgb(c) - k).max() < 10 and k != KEYS["white"]:
                halo[c] = None                                                            # the pure key colour: the pixel goes away
                continue
            p, away = rgb(others), np.array(k) - rgb(others)
            t = np.clip(((rgb(c) - p) * away).sum(1) / np.maximum((away ** 2).sum(1), 1), 0, 1)
            miss = np.abs(p + away * t[:, None] - rgb(c)).max(1) + 8 * t                     # c = a bit of the key mixed into p?
            good = (t > 0.18) & (miss < 12) & (np.abs(away * t[:, None]).max(1) > 30)
            if good.any():
                halo[c] = others[int(np.argmin(np.where(good, miss, 999)))]
    fine = [c for c in all_ if c not in halo and (c in keep if palette else all_[c] > 3)]
    for c in all_:
        if c not in halo and c not in fine and fine:
            d = np.abs(rgb(fine) - rgb(c)).sum(1)
            if palette or d.min() <= NEAR * 1.5:
                wrong[c] = fine[int(np.argmin(d))]
    return halo, wrong


def look(frames, free=(), keys=tuple(KEYS.values()), palette=None):
    """frames: {name: array h, w, 4}. -> (findings, mended frames). A finding: {frame, fault, much, say, at: mask or None}."""
    found, out = [], {n: a.copy() for n, a in frames.items()}

    def say(name, fault, much, text, at=None):
        found.append({"frame": name, "fault": fault, "much": round(float(much), 3), "say": text, "at": at})
    for n, a in out.items():
        soft = (a[..., 3] > 0) & (a[..., 3] < 255)
        if soft.any():
            say(n, "soft edge", soft.sum(), f"{soft.sum()} half see-through pixels", soft)
            a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
        a[a[..., 3] == 0] = 0
    halo, wrong = colours_of(out, keys, palette)
    for n, a in out.items():
        v, s = words(a), a[..., 3] > 0
        h = np.isin(v, list(halo)) & rim(s)
        if h.sum() >= max(3, 0.03 * rim(s).sum()):
            say(n, "halo", h.sum(), f"{h.sum()} outline pixels tinted by the old ground", h)
            for c in np.unique(v[h]):
                a[h & (v == c)] = (*rgb(halo[int(c)]), 255) if halo[int(c)] is not None else 0
        w = np.isin(v, list(wrong)) & s
        if w.any():
            say(n, "colour", w.sum(), f"{w.sum()} pixels in {len(np.unique(v[w]))} colours that do not belong to the palette", w)
            a[w, :3] = [rgb(wrong[c]) for c in v[w].tolist()]
        s, clip = a[..., 3] > 0, clip_of(n)
        around = [moved(s, *d, False) for d in CROSS]
        hole = ~s & np.all(around, 0)
        if hole.any():
            say(n, "hole", hole.sum(), f"{hole.sum()} single see-through pixels inside", hole)
            a[hole] = moved(a, -1, 0)[hole]
            s = a[..., 3] > 0
        if clip not in free:
            stray = [m for m in lumps(s)[1:] if m.sum() <= SPECK]
            if stray:
                at = np.any(stray, 0)
                say(n, "stray", at.sum(), f"{len(stray)} loose bits, {at.sum()} pixels", at)
                a[at] = 0
        edge = np.r_[s[0], s[-1], s[:, 0], s[:, -1]].sum()
        if edge:
            say(n, "cut off", edge, f"{edge} pixels lie on the border of the picture: something is cut off (not mended: draw on a bigger picture)")
    for clip in dict.fromkeys(map(clip_of, out)):
        names, before = [n for n in out if clip_of(n) == clip], None
        for n in list(names):
            if out[n][..., 3].any() and (before is None or (out[n] != out[before]).any()):
                before = n
                continue
            say(n, "double" if out[n][..., 3].any() else "empty", 1, f"the same picture as {before}: give that one the time of both" if out[n][..., 3].any() else "nothing in it")
            names.remove(n)
            del out[n]
        if clip in free or len(names) < 3:
            continue
        box = {n: Image.fromarray(out[n]).getbbox() for n in names}
        floor, tall = Counter(b[3] for b in box.values()).most_common(1)[0][0], {n: b[3] - b[1] for n, b in box.items()}
        area = {n: float((out[n][..., 3] > 0).sum()) ** 0.5 for n in names}
        for n in names:                                                   # size first, since it moves the feet; a crouch changes the height only
            kh, ka = tall[n] / np.median(list(tall.values())), area[n] / np.median(list(area.values()))
            if min(abs(kh - 1), abs(ka - 1)) > SIZE and (kh > 1) == (ka > 1) and abs(kh - ka) < 0.08:
                say(n, "size", (kh + ka) / 2, f"{(kh + ka) * 50:.0f} % as big as the others of {clip}")
                out[n] = resized(out[n], 2 / (kh + ka), ((box[n][0] + box[n][2]) / 2, box[n][3]))
                box[n] = Image.fromarray(out[n]).getbbox()
        for n in names:
            if box[n][3] != floor:
                say(n, "feet", box[n][3] - floor, f"feet {abs(box[n][3] - floor)} px too {'low' if box[n][3] > floor else 'high'}")
                out[n] = shift(out[n], 0, floor - box[n][3])
        middle = {n: chest(out[n]) for n in names}
        usual = float(np.median(list(middle.values())))
        for n in names:
            if abs(middle[n] - usual) > max(1.6, SIDE * np.median(list(tall.values()))):
                say(n, "side", middle[n] - usual, f"stands {abs(middle[n] - usual):.0f} px too far {'right' if middle[n] > usual else 'left'}")
                out[n] = shift(out[n], round(usual - middle[n]), 0)
    return found, out


def chest(a):
    """Where the upper half of the figure stands: half of its pixels lie left of it, half right, so that arms and tails count little."""
    s = a[..., 3] > 0
    rows = np.nonzero(s.any(1))[0]
    return float(np.median(np.nonzero(s[rows[0]:(rows[0] + rows[-1]) // 2 + 1])[1]))


def clip_of(name):
    return re.sub(r"[_-]?\d+$", "", name)


def read(folder):
    names = sorted((f[:-4] for f in os.listdir(folder) if re.search(r"\d\.png$", f)), key=lambda n: (clip_of(n), int(re.search(r"\d+$", n)[0])))
    frames = {n: np.array(Image.open(os.path.join(folder, n + ".png")).convert("RGBA")) for n in names}
    if not frames or len({a.shape for a in frames.values()}) > 1:
        sys.exit(f"{folder}: " + ("the pictures have different sizes: put them on one size first" if frames else "no pictures called like walk_00.png"))
    return frames


def marked(frames, found, path, resized_=(), scale=5, columns=6):
    """All frames enlarged; red frame and words where something is wrong, a bright ring round every bad pixel; yellow: made smaller or bigger."""
    h, w = next(iter(frames.values())).shape[:2]
    w2, h2 = max(w * scale + 8, 150), h * scale + 32
    im = Image.new("RGB", (columns * w2, -(-len(frames) // columns) * h2), (30, 32, 42))
    d = ImageDraw.Draw(im)
    for i, (n, a) in enumerate(frames.items()):
        x, y = i % columns * w2 + 4, i // columns * h2 + 4
        mine = [f for f in found if f["frame"] == n]
        im.paste((92, 98, 116), (x, y, x + w * scale, y + h * scale))
        im.paste(big := Image.fromarray(a).resize((w * scale, h * scale), Image.NEAREST), (x, y), big)
        for f in mine:
            for py, px in np.argwhere(f["at"]) if f["at"] is not None else ():
                d.rectangle([x + px * scale - 1, y + py * scale - 1, x + px * scale + scale, y + py * scale + scale], outline=(255, 240, 60))
        text, colour = (", ".join(f["fault"] for f in mine), (255, 90, 80)) if mine else ("resized: redraw it", (240, 190, 70)) if n in resized_ else ("good", (90, 190, 115))
        d.rectangle([x - 2, y - 2, x + w * scale + 1, y + h * scale + 1], outline=colour, width=2)
        d.text((x, y + h * scale + 3), n, fill=(200, 205, 215))
        d.text((x, y + h * scale + 14), text, fill=colour)
    im.save(path)


def run(mode, folder, out, **how):
    frames = read(folder)
    os.makedirs(out, exist_ok=True)
    found, good = look(frames, **how)
    marked(frames, found, os.path.join(out, "marked.png"))
    json.dump([{k: v for k, v in f.items() if k != "at"} for f in found], open(os.path.join(out, "report.json"), "w"), indent=1)
    print("\n".join(f"{f['frame']:14} {f['fault']:10} {f['say']}" for f in found) or f"{len(frames)} frames: nothing found")
    if mode == "check": return 1 if found else 0
    os.makedirs(os.path.join(out, "mended"), exist_ok=True)
    for n, a in good.items(): Image.fromarray(a).save(os.path.join(out, "mended", n + ".png"))
    clips = os.path.join(folder, "clips.json")                          # the packer reads times, loops and hits from it
    if os.path.exists(clips): shutil.copy(clips, os.path.join(out, "mended", "clips.json"))
    still = look(good, **how)[0] + [f for f in found if f["fault"] == "cut off"]            # what is not in the picture cannot come back
    sized = [f["frame"] for f in found if f["fault"] == "size"]
    marked(good, still, os.path.join(out, "mended.png"), sized)
    print(f"\n{len(frames)} frames, {len(found)} faults; {len(good)} mended frames in {os.path.join(out, 'mended')}, {len(still)} faults left")
    print("\n".join([f"  still: {f['frame']} {f['say']}" for f in still] + [f"  redraw: {n} was resized by whole pixels, its outline has gaps" for n in sized]))
    return 1 if still else 0


def plain(kind, err, trace):
    """A wrong file or word gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError)): return sys.__excepthook__(kind, err, trace)
    print(f"This does not work: {f'{err.filename}: {err.strerror}' if getattr(err, 'strerror', None) else err}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    a, sys.excepthook = sys.argv[1:], plain
    opt = dict(zip(a[3::2], a[4::2]))
    if len(a) == 2 and a[0] == "demo":
        sys.dont_write_bytecode = True
        import plant_faults
        sys.exit(plant_faults.prove(a[1]))
    if len(a) < 3 or a[0] not in ("check", "mend") or set(opt) - {"--free", "--palette", "--key"}: sys.exit(__doc__)
    key = opt.get("--key")
    keys = tuple(KEYS.values()) if key is None else () if key == "none" else (KEYS.get(key) or tuple(int(v) for v in rgb(int(key.lstrip("#"), 16))),)
    pal = re.findall(r"\b[0-9a-fA-F]{6}\b", open(opt["--palette"]).read()) if "--palette" in opt else None
    sys.exit(run(a[0], a[1], a[2], free=tuple(opt.get("--free", "").split(",")), keys=keys, palette=pal))
