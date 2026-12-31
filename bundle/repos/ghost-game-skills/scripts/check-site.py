#!/usr/bin/env python3
"""Checks that site/data.js is fresh and every trick poster is a real, non-blank picture.
Run: python3 scripts/check-site.py"""
import json, struct, subprocess, sys, zlib
from pathlib import Path

root = Path(__file__).resolve().parent.parent

def decode_png(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, width, height, bit_depth, color_type, idat = 8, 0, 0, 0, 0, b""
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos+4])[0]
        kind = data[pos+4:pos+8]
        chunk = data[pos+8:pos+8+length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk[:10])
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
    assert bit_depth == 8 and color_type in (2, 6), f"unsupported PNG format bit_depth={bit_depth} color_type={color_type}"
    bpp = 3 if color_type == 2 else 4
    raw = zlib.decompress(idat)
    stride = width * bpp
    prev = bytearray(stride)
    rows = []
    off = 0
    for y in range(height):
        ftype = raw[off]
        row = bytearray(raw[off+1:off+1+stride])
        off += 1 + stride
        if ftype == 1:
            for i in range(bpp, stride): row[i] = (row[i] + row[i - bpp]) & 255
        elif ftype == 2:
            for i in range(stride): row[i] = (row[i] + prev[i]) & 255
        elif ftype == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 255
        elif ftype == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 255
        rows.append([tuple(row[x:x+3]) for x in range(0, stride, bpp)])
        prev = row
    return width, height, rows

problems = []
# 1) data.js freshness: run build-site.py in a temporary copy check by rebuilding to a temp file?
# Simpler and exact: import build-site's data by running it in a temporary worktree copy of the inputs.
import tempfile, shutil
with tempfile.TemporaryDirectory() as tmp:
    troot = Path(tmp)
    shutil.copytree(root / "skills", troot / "skills")
    shutil.copytree(root / "scripts", troot / "scripts")
    shutil.copytree(root / "mcp", troot / "mcp")
    for extra in ("studio.mjs", "AGENTS.md", "MCP.md", "LICENSE-awesome-gamedev", "LICENSE-blender-skills", "NOTICE-awesome-gamedev"):
        if (root / extra).is_file():
            shutil.copy(root / extra, troot / extra)
    (troot / "site").mkdir()
    subprocess.run([sys.executable, str(troot / "scripts/build-site.py")], check=True, cwd=troot, capture_output=True)
    fresh = (troot / "site/data.js").read_text(encoding="utf-8")
    current_path = root / "site/data.js"
    current = current_path.read_text(encoding="utf-8") if current_path.exists() else ""
    if fresh != current:
        problems.append("site/data.js is out of date. Run: python3 scripts/build-site.py")
    # The installer refuses any file whose checksum differs, so a stale list breaks the one-command setup.
    listed = root / "site/files.json"
    if not listed.exists() or listed.read_text(encoding="utf-8") != (troot / "site/files.json").read_text(encoding="utf-8"):
        problems.append("site/files.json is out of date. Run: python3 scripts/build-site.py")

# 2) Trick count and every poster exists, is 480x200 and is not a blank single-colour image.
start = current.index("window.DATA = ") + len("window.DATA = ")
data = json.loads(current[start:].rstrip().rstrip(";"))
if len(data["tricks"]) != 19:
    problems.append(f"expected 19 tricks in data.js, got {len(data['tricks'])}")
for t in data["tricks"]:
    rel = t.get("poster")
    p = root / rel if rel else None
    if not p or not p.is_file():
        problems.append(f"trick {t['n']} poster is missing: {rel}")
        continue
    try:
        w, h, rows = decode_png(p.read_bytes())
        distinct = len({px for row in rows for px in row[::8]})
        if (w, h) != (480, 200):
            problems.append(f"{rel} is {w}x{h}, expected 480x200")
        if distinct < 4:
            problems.append(f"{rel} looks blank (only {distinct} sampled colours)")
        # The still is all a reduced-motion visitor sees: these three must carry the ON side's cue ("hold", "dodged", "!").
        if t["n"] in (3, 8, 9) and not any(sum(px) < 600 for row in rows[38:66] for px in row[244:470]):
            problems.append(f"{rel} does not show the trick: nothing marks the ON half")
        # Trick 18's title must not have the middle line drawn through it.
        if t["n"] == 18 and any(row[x] == (52, 55, 74) for row in rows[:40] for x in range(238, 243)):
            problems.append(f"{rel}: the middle line crosses the title")
    except Exception as e:
        problems.append(f"{rel} is not a readable PNG poster: {e}")

# 3) The link preview: no solid block may sit on top of the headline.
_, _, rows = decode_png((root / "site/share.png").read_bytes())
mint = (91, 227, 168)
def longest_run(row):
    best = run = 0
    for px in row:
        run = run + 1 if px == mint else 0
        best = max(best, run)
    return best
if any(longest_run(row) > 150 for row in rows[170:310]):
    problems.append("site/share.png: a box covers the headline")

print("\n".join(problems) if problems else f"OK: data.js is up to date and all {len(data['tricks'])} posters are real 480x200 images")
sys.exit(1 if problems else 0)
