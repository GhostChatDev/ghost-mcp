#!/usr/bin/env python3
"""Finds flicker, jumping frames, sudden changes and stalls in a clip and marks them.

  python3 find_flicker.py demo OUT                     draws a clip with five known faults and must find them, and none in a clean one
  python3 find_flicker.py check CLIP.mp4 OUT           any video (needs ffmpeg), or a folder of numbered pictures with --fps 24
  python3 find_flicker.py check CLIP.mp4 OUT --keen 1.5   finds smaller things too (0.7 finds only the big ones)

Kinds: jump = one frame out of place; flicker = the light trembles; patch = only one place trembles;
change = something is suddenly other and stays so (coat, thing that pops up); stall = a frame stands still in the
middle of movement; cut = a real new shot, no fault.
OUT gets marks.json, faults.png (before, at, after, with the place in a red box), shots.png (each shot at its start,
middle and end, to compare clothes and faces by eye) and, with ffmpeg, marked.mp4.
It ends with 1 when it found faults. Needs Python 3.10, numpy, Pillow.
"""
import argparse, json, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GX, GY = 24, 14                                                     # the picture in 24 x 14 tiles
COL = {"jump": (232, 60, 50), "flicker": (240, 150, 20), "patch": (214, 180, 0), "change": (190, 60, 200), "stall": (40, 140, 220), "cut": (120, 120, 128)}


def read(src, fps):
    if os.path.isdir(src):
        names = sorted(n for n in os.listdir(src) if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
        ims = [Image.open(os.path.join(src, n)).convert("RGB") for n in names]
        if not ims: sys.exit("no pictures in " + src)
        if len({i.size for i in ims}) > 1: sys.exit("the pictures in " + src + " are not all of one size")
        w = min(640, ims[0].width)
        return np.stack([np.asarray(i.resize((w, round(i.height * w / i.width)))) for i in ims]), fps or 24.0
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg is not here: give a folder of numbered pictures instead of a video")
    q = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate:stream_side_data=rotation", "-of", "json", src], capture_output=True, text=True)
    if q.returncode or not json.loads(q.stdout or "{}").get("streams"): sys.exit("cannot read " + src)
    st = json.loads(q.stdout)["streams"][0]
    w, h = st["width"], st["height"]
    if any(abs(int(s.get("rotation", 0))) % 180 == 90 for s in st.get("side_data_list", [])): w, h = h, w
    a, b = map(int, st["avg_frame_rate"].split("/"))
    nw = min(640, w) // 2 * 2; nh = round(h * nw / w / 2) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-t", "120", "-vf", f"scale={nw}:{nh}", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, nh, nw, 3), fps or a / max(1, b)


def tiles(f):
    """Mean colour of each tile, per frame."""
    n, h, w, _ = f.shape
    h2, w2 = h // GY * GY, w // GX * GX
    return np.stack([x[:h2, :w2].reshape(GY, h2 // GY, GX, w2 // GX, 3).mean((1, 3), dtype=np.float32) for x in f])


def spans(on, gap=2):
    out = []
    for i in np.flatnonzero(on):
        if out and i - out[-1][1] <= gap: out[-1][1] = int(i)
        else: out.append([int(i), int(i)])
    return out


def find(f, keen=1.0):
    n = len(f)
    T = tiles(f)
    small = f[:, ::4, ::4].mean(-1, dtype=np.float32)
    dist = lambda a, b: np.abs(small[a] - small[b]).mean((1, 2))
    i = np.arange(1, n)
    d = np.r_[0, dist(i, i - 1)]                                    # how much each frame differs from the one before
    usual = np.array([np.median(np.r_[d[max(1, k - 8):k], d[k + 1:k + 9]]) for k in range(n)])
    tstep = np.r_[np.zeros((1, GY, GX)), np.abs(np.diff(T, axis=0)).max(-1)]
    cut = (tstep > 14).mean((1, 2)) > .6                            # most of the picture is new
    marks = [dict(kind="cut", start=int(k), end=int(k), size=float(d[k])) for k in np.flatnonzero(cut)]
    shot = np.cumsum(cut)
    inner = np.zeros(n, bool)
    inner[1:-1] = (shot[:-2] == shot[2:]) & (shot[:-2] == shot[1:-1])
    # one frame out of place: the frames before and after look like each other, this one like neither
    k = np.flatnonzero(inner)
    back = np.zeros(n); back[k] = dist(k - 1, k + 1)
    near = np.minimum(d, np.r_[d[1:], 0])
    light = T.mean((1, 2, 3))
    even = np.zeros(n); even[k] = light[k] - (light[k - 1] + light[k + 1]) / 2
    flat = np.zeros((n, GY, GX))                                    # out and back per tile, without the light of the whole frame
    a = T.mean(-1)
    flat[k] = a[k] - (a[k - 1] + a[k + 1]) / 2
    out_back = np.zeros((n, GY, GX), bool)
    lim = 2.4 / keen
    out_back[k] = (np.abs(a[k] - a[k - 1]) > lim) & (np.abs(a[k] - a[k + 1]) > lim) & (np.abs(a[k + 1] - a[k - 1]) < .4 * np.abs(flat[k]) + .6)
    many = out_back.mean((1, 2))
    whole = (np.abs(even) > .9 / keen) & (np.abs(flat - even[:, None, None]).mean((1, 2)) < np.abs(even) * .75 + .3)
    for s, e in spans(whole, 3):
        marks.append(dict(kind="flicker" if e > s else "jump", start=s, end=e, size=float(np.abs(even[s:e + 1]).max())))
    lit = np.zeros(n, bool)
    for m in marks:
        if m["kind"] in ("flicker", "jump"): lit[max(0, m["start"] - 1):m["end"] + 2] = True
    jump = inner & ~lit & (near > np.maximum(2.2 * usual, 2.5 / keen)) & (back < .75 * near)
    for s in np.flatnonzero(jump):
        marks.append(dict(kind="jump", start=int(s), end=int(s), size=float(near[s] / max(.1, usual[s]))))
        lit[max(0, s - 1):s + 2] = True
    # one place that trembles: the same tiles go out and back again and again
    for s, e in spans((many * GX * GY >= 2) & ~lit, 2):
        hits = out_back[s:e + 1].sum(0)
        if e - s >= 2 and (hits >= 2).sum() >= 2:
            marks.append(dict(kind="patch", start=s, end=e, size=float(np.abs(flat[s:e + 1])[:, hits >= 2].mean()), tiles=hits >= 2))
            lit[s:e + 1] = True
    # something is other from one frame to the next, and stays so
    for t in range(4, n - 4):
        if lit[t] or shot[t - 4] != shot[t + 3]: continue
        a0, a1 = T[t - 4:t], T[t:t + 4]
        step = np.abs(a1[0] - a0[-1]).max(-1)                       # colour of the tile jumps
        calm = np.maximum(np.abs(np.diff(a0, axis=0)).max((0, -1)), np.abs(np.diff(a1, axis=0)).max((0, -1)))
        hit = (step > 16 / keen) & (step > 2.2 * calm + 4)
        if hit.sum() >= 3:
            marks.append(dict(kind="change", start=t, end=t, size=float(step[hit].mean()), tiles=hit))
    # a frame that stands still while everything around it moves
    for s in np.flatnonzero(inner & (d < .12 * usual) & (usual > .25)):
        if d[s - 1] > .4 * usual[s] and d[s + 1] > .4 * usual[s]:
            marks.append(dict(kind="stall", start=int(s), end=int(s), size=float(usual[s])))
    for m in marks:
        if m["kind"] in ("jump", "flicker") and "tiles" not in m: m["tiles"] = None
        on = m.pop("tiles", None)
        if on is not None:
            y, x = np.nonzero(on)
            m["box"] = [round(float(v), 3) for v in (x.min() / GX, y.min() / GY, (x.max() + 1) / GX, (y.max() + 1) / GY)]
    return sorted(marks, key=lambda m: m["start"]), d


def boxed(im, m, w):
    k = w / im.shape[1]
    p = Image.fromarray(im).resize((w, round(im.shape[0] * k)))
    if m:
        b = m.get("box", [0, 0, 1, 1])
        ImageDraw.Draw(p).rectangle([b[0] * p.width + 1, b[1] * p.height + 1, b[2] * p.width - 2, b[3] * p.height - 2], outline=COL[m["kind"]], width=4)
    return p


def clock(k, fps):
    return f"{int(k / fps // 60)}:{k / fps % 60:05.2f}"


def picture(f, fps, marks, d, out):
    big, sm = ImageFont.load_default(20), ImageFont.load_default(15)
    faults = [m for m in marks if m["kind"] != "cut"]
    tw = 380; th = round(f.shape[1] * tw / f.shape[2])
    show = faults[:12]
    page = Image.new("RGB", (3 * tw + 100, 260 + len(show) * (th + 44)), (250, 248, 244))
    g = ImageDraw.Draw(page)
    g.text((24, 14), f"{len(faults)} faults in {len(f) / fps:.1f} seconds" if faults else "no faults found", font=big, fill=(30, 28, 36))
    x = lambda k: 24 + k / max(1, len(f) - 1) * (page.width - 48)
    top = np.percentile(d, 98) * 1.6 + .5
    for m in marks:
        g.rectangle([x(m["start"]) - 3, 70, x(m["end"]) + 3, 200], fill=COL[m["kind"]])
    for (a, va), (b, vb) in zip(enumerate(d[:-1]), enumerate(d[1:], 1)):
        g.line([x(a), 200 - min(1, va / top) * 126, x(b), 200 - min(1, vb / top) * 126], fill=(40, 38, 48), width=2)
    for s in range(0, int(len(f) / fps) + 1, max(1, int(len(f) / fps / 12))): g.text((x(s * fps), 206), f"{s} s", font=sm, fill=(110, 106, 116))
    lx = 24
    for kind, col in COL.items():
        g.rectangle([lx, 46, lx + 13, 59], fill=col); g.text((lx + 19, 43), kind, font=sm, fill=(60, 56, 66)); lx += 100
    y = 240
    for m in show:
        g.text((24, y), f"{m['kind']}  {clock(m['start'], fps)}" + (f" to {clock(m['end'], fps)}" if m["end"] > m["start"] else "") + f"   frame {m['start']}   (before, at, after)", font=big, fill=COL[m["kind"]])
        for c, k in enumerate((m["start"] - 1, m["start"], min(len(f) - 1, m["end"] + 1))):
            page.paste(boxed(f[max(0, k)], m if c == 1 else None, tw), (24 + c * (tw + 14), y + 28))
        y += th + 44
    page.save(os.path.join(out, "faults.png"))
    edges = [0] + [m["start"] for m in marks if m["kind"] == "cut"] + [len(f)]
    shots = list(zip(edges, edges[1:]))[:12]
    page = Image.new("RGB", (3 * tw + 100, 20 + len(shots) * (th + 44)), (250, 248, 244))
    for r, (a, b) in enumerate(shots):
        y = 12 + r * (th + 44)
        ImageDraw.Draw(page).text((24, y), f"shot {r + 1}: start, middle, end. Same clothes, hair, face, things?", font=big, fill=(30, 28, 36))
        for c, k in enumerate((min(a + 1, b - 1), (a + b) // 2, max(a, b - 2))):
            page.paste(boxed(f[k], None, tw), (24 + c * (tw + 14), y + 28))
    page.save(os.path.join(out, "shots.png"))


def film(f, fps, marks, out):
    if not shutil.which("ffmpeg"): return
    h, w = f.shape[1] // 2 * 2, f.shape[2] // 2 * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps:.4f}", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", os.path.join(out, "marked.mp4")], stdin=subprocess.PIPE)
    ft = ImageFont.load_default(18)
    for k in range(len(f)):
        now = [m for m in marks if m["start"] - 1 <= k <= m["end"] + fps * .4]     # stays a moment, so that the eye can read it
        im = boxed(f[k], now[-1] if now else None, f.shape[2])
        if now:
            g = ImageDraw.Draw(im); t = f"{now[-1]['kind']} {clock(now[-1]['start'], fps)}"
            g.rectangle([0, 0, g.textlength(t, font=ft) + 16, 28], fill=COL[now[-1]["kind"]]); g.text((8, 3), t, font=ft, fill="white")
        p.stdin.write(np.asarray(im)[:h, :w].tobytes())
    p.stdin.close(); p.wait()


def check(src, out, fps=None, keen=1.0):
    os.makedirs(out, exist_ok=True)
    f, fps = read(src, fps)
    if len(f) < 10: sys.exit("fewer than 10 frames: nothing to compare")
    marks, d = find(f, keen)
    for m in marks: print(f"{m['kind']:8} {clock(m['start'], fps)}  frames {m['start']} to {m['end']}  size {m['size']:.1f}  {m.get('box', '')}")
    with open(os.path.join(out, "marks.json"), "w") as fh: json.dump(dict(fps=fps, frames=len(f), marks=marks), fh, indent=1)
    picture(f, fps, marks, d, out)
    film(f, fps, marks, out)
    bad = sum(m["kind"] != "cut" for m in marks)
    print(bad, "faults, see", out)
    if bad > 1.5 * len(f) / fps: print("so many: is this drawn in steps, a game, or cut to a beat? Then most marks are meant so. Look, or try --keen 0.6")
    return marks


def demo(out):
    from demo_clip import CUT, FAULTS, write
    ok = True
    for name in ("clean", "faulty"):
        write(os.path.join(out, name), name == "faulty")
        print("--", name)
        marks = check(os.path.join(out, name), os.path.join(out, name + "-result"))
        want = [("cut", CUT, CUT)] + ([(k, *v) for k, v in FAULTS.items()] if name == "faulty" else [])
        for k, s, e in want:
            ok &= any(m["kind"] == k and abs(m["start"] - s) <= 1 and abs(m["end"] - e) <= 1 for m in marks) or bool(print("NOT FOUND", k, s, e))
        ok &= len(marks) == len(want) or bool(print("wrongly marked:", len(marks) - len(want)))
    return ok


def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "JSONDecodeError": f"the plan is not proper JSON: {e}"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="job", required=True)
    sub.add_parser("demo").add_argument("out")
    c = sub.add_parser("check"); c.add_argument("clip"); c.add_argument("out")
    c.add_argument("--fps", type=float); c.add_argument("--keen", type=float, default=1.0)
    a = p.parse_args()
    if a.job == "demo": sys.exit(0 if demo(a.out) else 1)
    sys.exit(1 if any(m["kind"] != "cut" for m in check(a.clip, a.out, a.fps, a.keen)) else 0)
