#!/usr/bin/env python3
"""Makes, checks and zips a pack of game art that other people can use.

  python3 scripts/asset_pack.py demo OUT_FOLDER
  python3 scripts/asset_pack.py new PACK_FOLDER "Title"              empty pack: folders, readme, licence, changes
  python3 scripts/asset_pack.py stamp PACK_FOLDER --by "Pen name" --from "drawn by hand" --licence CC0-1.0
                                                                     writes size, hash and origin of NEW files, makes preview.png
  python3 scripts/asset_pack.py check PACK_FOLDER                    exit 1 when something must be mended
  python3 scripts/asset_pack.py zip PACK_FOLDER OUT_FOLDER           check, then name-1.0.0.zip, opened again and compared

stamp never changes the origin of a file it already knows. For files from different places run it once per place."""
import hashlib, json, os, re, sys, zipfile
from PIL import Image, ImageDraw, ImageFont

NEED = ["README.md", "LICENSE.txt", "CHANGELOG.md", "manifest.json", "preview.png"]; FOLDERS = ["sprites", "sheets", "tiles", "palette", "source"]
SHARE = {"CC0-1.0": "", "CC-BY-4.0": "credit needed", "CC-BY-SA-4.0": "changed files must stay under the same licence", "own": "your own terms in LICENSE.txt"}
NAME = re.compile(r"^[a-z0-9]+([_-][a-z0-9]+)*\.[a-z0-9]+$"); CELL = re.compile(r"_(\d+)x(\d+)\.png$")
README = """# {title}

One line: what it is, for which kind of game, in which style. TODO

## Inside
- sprites/: single pictures. sheets/: moves, all frames in one row, the size of one frame is in the name: walk_32x32.png. TODO

## Use it
Godot: copy the folder into your project. Pixel art: Project Settings, Rendering, Textures, Default Texture Filter = Nearest.
Sheets: Sprite2D, Animation, Hframes = width of the sheet / width of a frame. TODO: frames per second of each move.

## Licence
See LICENSE.txt. In one line: TODO

## Made with
TODO: tools, and honestly which pictures were made with an AI model, or that none was.
"""


def files(pack): return sorted(os.path.relpath(os.path.join(d, f), pack).replace(os.sep, "/") for d, _, fs in os.walk(pack) for f in fs)
def digest(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()
def load(pack): return json.load(open(os.path.join(pack, "manifest.json"), encoding="utf-8"))


def new(pack, title):
    if os.path.exists(pack) and os.listdir(pack): sys.exit(f"{pack} is not empty")
    for f in FOLDERS: os.makedirs(os.path.join(pack, f), exist_ok=True)
    def put(n, text): open(os.path.join(pack, n), "w", encoding="utf-8", newline="\n").write(text)
    put("README.md", README.format(title=title)); put("CHANGELOG.md", "# Changes\n\n## 1.0.0\n- First version.\n"); put("LICENSE.txt", "TODO: name of the licence, who made the pack, what others may and may not do.\n")
    put("manifest.json", json.dumps({"name": os.path.basename(os.path.abspath(pack)), "title": title, "version": "1.0.0", "files": []}, indent=1) + "\n")


def stamp(pack, by, origin, licence):
    m = load(pack); known = {f["path"]: f for f in m["files"]}; out = []
    for p in files(pack):
        if p in NEED: continue
        full = os.path.join(pack, p); f = known.get(p) or {"path": p, "made_by": by, "from": origin, "licence": licence}; f.update(sha256=digest(full), bytes=os.path.getsize(full))
        if p.endswith(".png"):
            f["size"] = list(Image.open(full).size); c = CELL.search(p)
            if c: f["frame"] = [int(c[1]), int(c[2])]; f["frames"] = f["size"][0] // int(c[1]) * (f["size"][1] // int(c[2]))
        out.append(f)
    m["files"] = out; open(os.path.join(pack, "manifest.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(m, indent=1, ensure_ascii=False) + "\n"); preview(pack, m)


def preview(pack, m, w=1260, h=1000):
    """The first thing people see: the art itself, big, on one calm colour, with name and count. 1260 x 1000 also shrinks well to 630 x 500."""
    pics = []
    for f in m["files"]:
        if f["path"].endswith(".png") and f["path"].split("/")[0] in ("sprites", "sheets", "tiles"):
            im = Image.open(os.path.join(pack, f["path"])).convert("RGBA"); c = f.get("frame"); pics.append(im.crop((0, 0, *c)) if c else im)
    im = Image.new("RGB", (w, h), "#2b3560"); d = ImageDraw.Draw(im); big = 74
    while d.textlength(m["title"], ImageFont.load_default(big)) > w - 120: big -= 4
    d.text((60, 44), m["title"], "#fbf3d8", ImageFont.load_default(big)); frames = sum(f.get("frames", 1) for f in m["files"] if f["path"].endswith(".png")); sizes = {p.size for p in pics}
    d.text((62, 140), f"{len(pics)} things, {frames} pictures, " + (f"{pics[0].width} x {pics[0].height} px each" if len(sizes) == 1 else "PNG with clear background"), "#a9c3c4", ImageFont.load_default(32))
    if pics:
        top, room = 215, (w - 100, h - 215 - 45); best = None
        for cols in range(1, len(pics) + 1):                                             # the grid with the largest whole zoom and the fewest holes
            rows = -(-len(pics) // cols); cell = min(room[0] / cols, room[1] / rows); z = cell * 0.86 / max(max(p.size) for p in pics); z = max(1, int(z)) if z >= 1 else z; score = (z, -(cols * rows - len(pics)), cell)
            if best is None or score > best[0]: best = (score, cols, rows, z)
        _, cols, rows, z = best; cw, ch = room[0] / cols, room[1] / rows
        for i, p in enumerate(pics):
            row = i // cols; missing = cols * rows - len(pics) if row == rows - 1 else 0; p = p.resize((max(1, round(p.width * z)), max(1, round(p.height * z))), Image.NEAREST if z >= 1 else Image.LANCZOS)
            cx, cy = 50 + (i % cols + 0.5 + missing / 2) * cw, top + (row + 0.5) * ch; d.ellipse([cx - cw * 0.40, cy + p.height * 0.36, cx + cw * 0.40, cy + p.height * 0.36 + ch * 0.16], fill="#222a4f"); im.paste(p, (int(cx - p.width / 2), int(cy - p.height / 2)), p)
    im.save(os.path.join(pack, "preview.png"), optimize=True)


def check(pack):
    """Returns [(mark, words)]: "mend" must be put right before others get the pack, "look" needs a person's eye."""
    out = []; have = files(pack); mend = lambda w: out.append(("mend", w)); look = lambda w: out.append(("look", w))
    [mend(f"{n} is missing") for n in NEED if n not in have]
    if "manifest.json" not in have: return out
    m = load(pack); listed = {f["path"]: f for f in m["files"]}; version = str(m.get("version", "")); seen = {}
    if not re.fullmatch(r"\d+\.\d+\.\d+", version): mend(f"version '{version}': three numbers wanted, 1.0.0")
    def text(n): return open(os.path.join(pack, n), encoding="utf-8").read() if n in have else ""
    top = re.search(r"^## (\S+)", text("CHANGELOG.md"), re.M)
    if not top or top[1] != version: mend(f"CHANGELOG.md begins with {top[1] if top else 'nothing'}, the manifest says {version}")
    for n in ("README.md", "LICENSE.txt"):
        if "TODO" in text(n): mend(f"{n} still says TODO")
    for word in ("## Inside", "## Use it", "## Licence", "## Made with"):
        if word not in text("README.md"): mend(f"README.md has no part '{word[3:]}'")
    for p in have:
        full = os.path.join(pack, p); base = os.path.basename(p)
        if base.startswith(".") or base.lower() in ("thumbs.db", "desktop.ini") or base.endswith(("~", ".tmp", ".bak")): mend(f"{p}: does not belong in a pack"); continue
        if p in NEED: continue
        if not NAME.match(base): mend(f"{p}: small letters, digits, _ and - only")
        f = listed.get(p)
        if not f: mend(f"{p}: not in the manifest, nobody knows where it is from"); continue
        if f["sha256"] != digest(full): mend(f"{p}: changed since the last stamp")
        if not f.get("from") or not f.get("made_by"): mend(f"{p}: origin is empty")
        if f.get("licence") not in SHARE: mend(f"{p}: licence '{f.get('licence')}' does not allow passing it on, or is unknown")
        elif f["licence"] == "CC-BY-4.0" and f["made_by"] not in text("LICENSE.txt"): mend(f"{p}: LICENSE.txt must name {f['made_by']}")
        if f["sha256"] in seen: mend(f"{p}: the same picture as {seen[f['sha256']]}")
        seen[f["sha256"]] = p
        if p.endswith(".png"): picture(full, p, mend, look)
    [mend(f"{p}: in the manifest, but not in the pack") for p in listed if p not in have]
    for p in have:
        if p.endswith((".md", ".txt", ".json")) and re.search(r"/home/|/Users/|[A-Z]:\\\\?Users|[\w.]+@[\w-]+\.\w+", text(p)): look(f"{p}: names a folder of your computer or a mail address")
    return out


def picture(full, p, mend, look):
    im = Image.open(full); c = CELL.search(p); notes = [k for k in im.info if isinstance(im.info[k], (str, bytes)) and k not in ("transparency", "icc_profile")]; w, h = im.size
    if notes: look(f"{p}: hidden words in the file ({', '.join(notes)}). Do you want others to read them?")
    if max(w, h) > 2048: look(f"{p}: {w} x {h}, over 2048 is too big for some phones")
    if p.startswith("sheets/") and not c: mend(f"{p}: the size of one frame must be in the name, like walk_32x32.png")
    if c and (w % int(c[1]) or h % int(c[2])): mend(f"{p}: {w} x {h} cannot be cut into {c[1]} x {c[2]}"); return
    if p.startswith(("sprites/", "sheets/")):
        a = im.convert("RGBA").getchannel("A"); cw, ch = (int(c[1]), int(c[2])) if c else (w, h)
        if a.getextrema()[0] == 255: mend(f"{p}: no clear background"); return
        for i in range(w // cw * (h // ch)):
            x, y = i % (w // cw) * cw, i // (w // cw) * ch; b = a.crop((x, y, x + cw, y + ch)).getbbox()
            if not b: mend(f"{p}: frame {i + 1} is empty")
            elif b[0] == 0 or b[1] == 0 or b[2] == cw: look(f"{p}: frame {i + 1} touches the rim, is something cut off?")


def report(pack):
    notes = check(pack); [print(mark, w) for mark, w in notes]; bad = any(mark == "mend" for mark, _ in notes); print(f"{pack}: {'mend first' if bad else 'ready'}, {len(files(pack))} files"); return not bad


def pack_up(pack, out):
    if not report(pack): return None
    m = load(pack); name = f"{m['name']}-{m['version']}"; os.makedirs(out, exist_ok=True); target = os.path.join(out, name + ".zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files(pack):                                                              # fixed date and order: the same pack gives the same zip
            i = zipfile.ZipInfo(f"{m['name']}/{p}", (2000, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, open(os.path.join(pack, p), "rb").read())
    with zipfile.ZipFile(target) as z: same = z.testzip() is None and all(hashlib.sha256(z.read(f"{m['name']}/{p}")).hexdigest() == digest(os.path.join(pack, p)) for p in files(pack))
    print(f"{target}: {os.path.getsize(target) / 1000:.1f} kB, {'opens and is the same' if same else 'BROKEN'}"); return target if same else None


def demo(out):
    import demo_items as art, shutil
    pack = os.path.join(out, "night-orchard-items"); os.makedirs(out, exist_ok=True)
    if os.path.exists(pack) and '"made_by": "example"' not in open(f"{pack}/manifest.json", encoding="utf-8").read(): sys.exit(f"{pack} is there already and is not the example: give the demo an empty folder")
    shutil.rmtree(pack, ignore_errors=True); new(pack, "Night orchard items")
    for n, im in art.items().items(): im.save(f"{pack}/sprites/{n}.png")
    sheet = Image.new("RGBA", (128, 32)); [sheet.paste(art.bee(i), (32 * i, 0)) for i in range(4)]; sheet.save(f"{pack}/sheets/bee_fly_32x32.png"); os.rmdir(f"{pack}/tiles")
    ramps = {c for r in (art.COLD, art.STONE, art.LEAF, art.STRAW, art.GOLD, [art.INK]) for c in r}; open(f"{pack}/palette/palette.hex", "w", newline="\n").write("\n".join(sorted(ramps)) + "\n")
    shutil.copy(art.__file__, f"{pack}/source/demo_items.py")
    open(f"{pack}/README.md", "w", encoding="utf-8", newline="\n").write("# Night orchard items\n\n16 things to find and a flying bee, for a side view adventure at night. Pixel art, light from the upper left.\n\n## Inside\n"
        "- sprites/: 16 PNG, 32 x 32 px, clear background, line of 1 px\n- sheets/bee_fly_32x32.png: 4 frames in one row, 12 pictures a second, loops\n- palette/palette.hex: all colours, one in a line\n- source/: the Python script that draws everything\n\n"
        "## Use it\nGodot 4: copy the folder into your project. Project Settings, Rendering, Textures, Default Texture Filter = Nearest.\nBee: Sprite2D, Animation, Hframes 4. Show everything 2, 3 or 4 times as big, never 1.5 times.\n\n"
        "## Licence\nCC0 1.0: use it for anything, also in games you sell. No credit needed.\n\n## Made with\nDrawn by a script (source/), with Python, numpy and Pillow. No picture came out of an AI picture model. An AI assistant wrote the script.\n")
    open(f"{pack}/LICENSE.txt", "w", newline="\n").write("Night orchard items, version 1.0.0\n\nCC0 1.0 Universal (public domain dedication)\nhttps://creativecommons.org/publicdomain/zero/1.0/\n\nYou may copy, change, sell and pass on every file in this pack. You need not name anyone.\n")
    stamp(pack, "example", "drawn by source/demo_items.py", "CC0-1.0"); first = pack_up(pack, out); one = digest(first) if first else ""; again = pack_up(pack, out); fine = bool(first) and digest(again) == one
    bad = os.path.join(out, "bad-pack"); shutil.rmtree(bad, ignore_errors=True); shutil.copytree(pack, bad); shutil.copy(f"{bad}/sprites/key.png", f"{bad}/sprites/Key Copy.png"); open(f"{bad}/.DS_Store", "w").close(); os.remove(f"{bad}/sprites/pear.png")
    Image.open(f"{bad}/sprites/coin.png").convert("RGB").save(f"{bad}/sprites/coin.png"); Image.new("RGBA", (100, 32)).save(f"{bad}/sheets/bee_fly_32x32.png"); m = load(bad); m["version"] = "1.1.0"; m["files"][3]["licence"] = "CC-BY-NC-4.0"; json.dump(m, open(f"{bad}/manifest.json", "w"))
    said = "\n".join(w for mark, w in check(bad) if mark == "mend"); must = ["small letters", "does not belong", "pear.png: in the manifest", "coin.png: no clear", "cannot be cut", "CHANGELOG.md begins", "does not allow passing", "changed since", "not in the manifest"]
    lost = [w for w in must if w not in said]; shutil.rmtree(bad); ok = fine and not lost; print(f"PASS: the pack is ready, the same zip twice, {len(must)} faults found in a bad copy" if ok else f"FAIL: ready={fine}, faults not found: {lost}"); return ok


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    v = sys.argv[1:]; opt = {}
    if v and v[-1] in ("--by", "--from", "--licence"): sys.exit(f"{v[-1]} needs a word or a number behind it")
    if v[:1] in (["check"], ["zip"], ["stamp"]) and len(v) > 1 and not os.path.isdir(v[1]): sys.exit(f"{v[1]}: there is no such folder")
    for k in ("--by", "--from", "--licence"):
        if k in v: i = v.index(k); opt[k] = v[i + 1]; del v[i:i + 2]
    if v[:1] == ["demo"] and len(v) == 2: sys.exit(0 if demo(v[1]) else 1)
    if v[:1] == ["new"] and len(v) == 3: sys.exit(new(v[1], v[2]))
    if v[:1] == ["stamp"] and len(v) == 2 and len(opt) == 3: sys.exit(stamp(v[1], opt["--by"], opt["--from"], opt["--licence"]))
    if v[:1] == ["check"] and len(v) == 2: sys.exit(0 if report(v[1]) else 1)
    if v[:1] == ["zip"] and len(v) == 3: sys.exit(0 if pack_up(v[1], v[2]) else 1)
    sys.exit(__doc__)
