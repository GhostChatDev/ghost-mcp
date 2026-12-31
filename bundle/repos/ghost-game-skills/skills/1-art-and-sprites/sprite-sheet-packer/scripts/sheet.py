#!/usr/bin/env python3
"""Loose frames into one sheet with a JSON, and apart again; a GIF of every clip with the game's own timing. Needs numpy and Pillow.

  python3 scripts/sheet.py pack FRAMES_FOLDER OUT/hero.png [--pad 2] [--max 2048] [--atlas]
  python3 scripts/sheet.py cut  OUT/hero.json OUT_FOLDER                        back to whole frames, plus clips.json
  python3 scripts/sheet.py cut  GRID.png OUT_FOLDER --cell 52x58 --rows idle:4,walk:8     a plain grid, one clip per row
  python3 scripts/sheet.py gif  OUT/hero.json OUT_FOLDER [--scale 6]
  python3 scripts/sheet.py demo OUT_FOLDER

Frames are called <clip>_<number>.png (walk_00.png, walk_01.png ...), all drawn on pictures of one size, with the figure standing on one spot.
clips.json beside them is optional: {"feet": [26, 54], "clips": {"slash": {"ticks": [8, 3, 2, 6, 9], "loop": false, "hit": [2]}}}
  ticks: how long each picture stands, 60 = one second. Without it: 6 each, and the clip loops. feet: the spot on the ground.
The JSON written: {"image", "size": [w, h] of a whole frame, "frames": [{x, y, w, h, px, py, ms, ticks, name}], "clips": {name: {frames, loop, hit}}}
  px, py = the feet, counted from the frame's own corner. They may lie outside the frame: that is right for somebody in the air.
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image


def load(path):
    return Image.open(path).convert("RGBA")


def read_folder(folder):
    """-> [(clip, name, picture)] in play order, and what clips.json says."""
    found = []
    for f in os.listdir(folder):
        m = re.fullmatch(r"(.+?)[_-]?(\d+)\.png", f)
        if m:
            found.append((m[1], int(m[2]), f[:-4]))
    if not found:
        sys.exit(f"{folder}: no pictures called like walk_00.png")
    note = os.path.join(folder, "clips.json")
    return [(c, n, load(os.path.join(folder, n + ".png"))) for c, _, n in sorted(found)], json.load(open(note)) if os.path.exists(note) else {}


def find_feet(picture):
    """The middle of the lowest tenth of the figure, and the row under it."""
    a = np.asarray(picture)[..., 3] > 127
    rows = np.nonzero(a.any(1))[0]
    low, high = rows.max(), rows.min()
    cols = np.nonzero(a[low - max((low - high) // 10, 1):low + 1].any(0))[0]
    return [int(cols[0] + cols[-1] + 1) // 2, int(low) + 1]


def shelves(sizes, width, pad):
    """Tall ones first, side by side, a new shelf when the row is full -> places, height."""
    places, x, y, high = [None] * len(sizes), pad, pad, 0
    for i in sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0], i)):
        w, h = sizes[i]
        if x + w + pad > width and x > pad:
            x, y, high = pad, y + high + pad, 0
        places[i] = (x, y)
        x, high = x + w + pad, max(high, h)
    return places, y + high + pad


def pack(folder, out, pad=2, most=2048, atlas=False):
    frames, note = read_folder(folder)
    sizes = {p.size for _, _, p in frames}
    first = next((p for c, _, p in frames if c.startswith(("idle", "stand"))), frames[0][2])
    feet = note.get("feet") or find_feet(first)
    if len(sizes) > 1:
        print(f"careful: the pictures have {len(sizes)} sizes, so each one is put on its own lowest middle. Jumps and lunges will be wrong; "
              "draw all frames on one size.")
    cut, records, clips = {}, [], {}
    for clip, name, p in frames:
        box = p.getchannel("A").getbbox()
        if not box:
            sys.exit(f"{name}: is empty; delete it, or draw one pixel")
        foot = feet if len(sizes) == 1 else find_feet(p)
        piece = p.crop(box)
        key = (piece.size, piece.tobytes())
        cut.setdefault(key, len(cut))                                      # the same picture twice is kept once
        c = clips.setdefault(clip, {"frames": [], "loop": True, **{k: v for k, v in note.get("clips", {}).get(clip, {}).items() if k != "ticks"}})
        ticks = note.get("clips", {}).get(clip, {}).get("ticks", 6)
        if isinstance(ticks, list):
            many = sum(1 for f in frames if f[0] == clip)
            if len(ticks) != many:
                sys.exit(f"{clip}: {many} pictures, but clips.json has {len(ticks)} ticks")
            ticks = ticks[len(c["frames"])]
        c["frames"].append(len(records))
        records.append({"piece": cut[key], "w": piece.width, "h": piece.height, "px": foot[0] - box[0], "py": foot[1] - box[1],
                        "ms": round(ticks * 1000 / 60, 3), "ticks": ticks, "name": name})
    pieces = [Image.frombytes("RGBA", k[0], k[1]) for k in cut]
    widest = max(p.width for p in pieces) + 2 * pad
    tries = [(w, *shelves([p.size for p in pieces], w, pad)) for w in range(-(-widest // 4) * 4, most + 1, 4)]
    tries = [t for t in tries if t[2] <= most]
    if not tries:
        sys.exit(f"does not fit into {most} x {most}: make one sheet for every two or three clips")
    width, places, height = min(tries, key=lambda t: (t[0] * t[2] * (1 + 0.1 * abs(np.log2(t[0] / t[2]))), t[0]))   # small, and rather square
    sheet = Image.new("RGBA", (width, -(-height // 4) * 4))
    for p, at in zip(pieces, places):
        sheet.paste(p, at)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out, optimize=True)
    records = [{"x": places[r["piece"]][0], "y": places[r.pop("piece")][1], **r} for r in records]
    data = {"image": os.path.basename(out), "size": list(max(sizes)), "feet": feet, "frames": records, "clips": clips}
    text = json.dumps(data, indent=1)
    text = re.sub(r"\{([^{}]*?\"px\"[^{}]*?)\}", lambda m: "{" + " ".join(m[1].split()) + "}", text)       # one frame per line
    open(out[:-4] + ".json", "w").write(re.sub(r"\[([\d\s,]*?)\]", lambda m: "[" + " ".join(m[1].split()) + "]", text) + "\n")
    if atlas:                                                              # the shape Phaser and PixiJS load; `anchor` 0..1 is the feet
        w, h = data["size"]
        hashed = {r["name"]: {"frame": {k: r[k] for k in "xywh"}, "rotated": False, "trimmed": True, "sourceSize": {"w": w, "h": h}, "duration": r["ms"],
                              "spriteSourceSize": {"x": feet[0] - r["px"], "y": feet[1] - r["py"], "w": r["w"], "h": r["h"]},
                              "anchor": {"x": feet[0] / w, "y": feet[1] / h}} for r in records}
        json.dump({"frames": hashed, "animations": {c: [records[i]["name"] for i in v["frames"]] for c, v in clips.items()},
                   "meta": {"image": data["image"], "format": "RGBA8888", "size": {"w": sheet.width, "h": sheet.height}, "scale": "1"}},
                  open(out[:-4] + ".atlas.json", "w"), indent=1)
    print(f"{out}: {len(records)} frames, {len(pieces)} different, {sheet.width} x {sheet.height}, feet at {feet}, clips {', '.join(clips)}")
    return data


def whole_frames(path):
    """A sheet's JSON -> data and every frame on its full picture again, feet on one spot."""
    data = json.load(open(path))
    sheet, fr = load(os.path.join(os.path.dirname(path), data["image"])), data["frames"]
    if "feet" in data and "size" in data:
        size, feet = tuple(data["size"]), data["feet"]
    else:                                                                  # a JSON from another tool: the smallest picture that holds all
        feet = [max(f["px"] for f in fr), max(f["py"] for f in fr)]
        size = (max(feet[0] + f["w"] - f["px"] for f in fr), max(feet[1] + f["h"] - f["py"] for f in fr))
    out = []
    for f in fr:
        im = Image.new("RGBA", size)
        im.paste(sheet.crop((f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"])), (feet[0] - f["px"], feet[1] - f["py"]))
        out.append(im)
    return data, out, feet


def cut(path, out, cell=None, rows=None):
    os.makedirs(out, exist_ok=True)
    if path.endswith(".json"):
        data, pictures, feet = whole_frames(path)
        clips = {c: {**v, "ticks": [round(data["frames"][i]["ms"] * 0.06, 2) for i in v["frames"]]} for c, v in data["clips"].items()}
        named = [(f"{c}_{n:02d}", pictures[i]) for c, v in data["clips"].items() for n, i in enumerate(v["frames"])]
        json.dump({"feet": feet, "clips": {c: {k: x for k, x in v.items() if k != "frames"} for c, v in clips.items()}},
                  open(os.path.join(out, "clips.json"), "w"), indent=1)
    else:
        sheet, (w, h) = load(path), map(int, cell.split("x"))
        if sheet.width % w or sheet.height % h:
            sys.exit(f"{path} is {sheet.width} x {sheet.height}: that is no whole number of {w} x {h} cells. Find the true cell size first")
        rows = [r.split(":") for r in rows.split(",")] if rows else [(f"row{y}", sheet.width // w) for y in range(sheet.height // h)]
        if len(rows) * h > sheet.height or max(int(n) for _, n in rows) * w > sheet.width:
            sys.exit(f"{path} has {sheet.width // w} x {sheet.height // h} cells, --rows asks for more")
        named = [(f"{c}_{x:02d}", sheet.crop((x * w, y * h, x * w + w, y * h + h))) for y, (c, n) in enumerate(rows) for x in range(int(n))]
    for name, p in named:
        p.save(os.path.join(out, name + ".png"))
    print(f"{out}: {len(named)} frames")


def gifs(path, out, scale=6, back=(58, 62, 78)):
    """One GIF per clip. A GIF counts in 1/100 s and browsers show nothing shorter than 2/100: the rest is carried to the next picture,
    so the whole clip lasts as long as in the game, but a picture of one tick stands 20 ms instead of 17."""
    os.makedirs(out, exist_ok=True)
    data, pictures, feet = whole_frames(path)
    for clip, c in data["clips"].items():
        big, times, owed = [], [], 0.0
        for i in c["frames"]:
            im = Image.new("RGBA", pictures[i].size, (*back, 255))
            im.paste((44, 47, 60, 255), (0, feet[1], im.width, im.height))                     # the floor: feet must stay on it
            im.alpha_composite(pictures[i])
            big.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST).convert("RGB"))
            owed += data["frames"][i]["ms"] / 10
            times.append(max(round(owed), 2))
            owed -= times[-1]
        if not c["loop"]:
            times[-1] += 50                                                # a move that plays once: half a second to breathe
        big[0].save(os.path.join(out, clip + ".gif"), save_all=True, append_images=big[1:], duration=[t * 10 for t in times], loop=0)
        print(f"{clip}.gif: {len(big)} pictures, {sum(data['frames'][i]['ms'] for i in c['frames']) / 1000:.2f} s")


def option(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "pack":
        pack(a[1], a[2], int(option("--pad", 2)), int(option("--max", 2048)), "--atlas" in a)
    elif len(a) >= 3 and a[0] == "cut" and (a[1].endswith(".json") or "--cell" in a):
        cut(a[1], a[2], option("--cell"), option("--rows"))
    elif len(a) >= 3 and a[0] == "gif":
        gifs(a[1], a[2], int(option("--scale", 6)))
    elif len(a) == 2 and a[0] == "demo":
        sys.dont_write_bytecode = True
        import demo_jelly
        sys.exit(demo_jelly.run(a[1]))
    else:
        sys.exit(__doc__)
