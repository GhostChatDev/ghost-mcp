#!/usr/bin/env python3
"""A scanned place (Gaussian splats in a .ply) made ready for a game: cropped, cleaned, smaller, and drawn as pictures.

  python3 splat_place.py demo OUT_FOLDER            builds a small test courtyard with the usual scan mess and does all of it
  python3 splat_place.py facts scan.ply             how many splats, how big, how much is mess
  python3 splat_place.py clean scan.ply OUT_FOLDER --box x,y,z,X,Y,Z    keeps the box, makes .compressed.ply, .sog and a web viewer
  python3 splat_place.py layers scan.ply OUT_FOLDER --eye 0,1.6,8 --to 0,1.2,0 --cuts 5,8 [--size 1280x540] [--fov 45]
                                                    near, middle and far as PNGs for a 2D game, and a sheet with sizes and colours

Needs numpy and Pillow. "clean" writes only the cropped place.ply without the free tool splat-transform (Node 22 or newer), all
four with it: on the PATH, or its file cli.mjs in the variable SPLAT_TRANSFORM. Metres, y up, as SuperSplat shows it (the file itself is turned by 180 degrees round z)."""
import json, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

C0 = 0.28209479177387814                      # colour in a splat file = (rgb - 0.5) / C0
NAMES = "x y z scale_0 scale_1 scale_2 f_dc_0 f_dc_1 f_dc_2 opacity rot_0 rot_1 rot_2 rot_3".split()
TURN = np.array([-1.0, -1.0, 1.0])


def read(path):
    if not os.path.isfile(path): sys.exit(f"{path}: there is no such file")
    raw = open(path, "rb").read(); end = raw.find(b"end_header\n") + 11
    if not raw.startswith(b"ply") or end < 11 or b"opacity" not in raw[:end]: sys.exit(f"{path}: not a .ply with splats")
    head = raw[:end].decode("latin1").split("\n")
    if "binary_little_endian" not in head[1] or any(h.startswith("element chunk") for h in head):
        sys.exit("only a plain .ply: turn others back with  splat-transform scan.sog scan.ply")
    n = next(int(h.split()[2]) for h in head if h.startswith("element vertex"))
    kinds = {"float": "<f4", "double": "<f8", "uchar": "u1"}
    d = np.frombuffer(raw, np.dtype([(h.split()[2], kinds[h.split()[1]]) for h in head if h.startswith("property")]), n, end)
    get = lambda *k: np.stack([d[i].astype(float) for i in k], 1)
    q = get("rot_0", "rot_1", "rot_2", "rot_3"); w, x, y, z = (q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]).T
    rot = np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                    [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]]).transpose(2, 0, 1)
    return {"pos": get("x", "y", "z") * TURN, "arms": TURN[None, :, None] * rot * np.exp(get("scale_0", "scale_1", "scale_2"))[:, None, :],
            "rgb": np.clip(get("f_dc_0", "f_dc_1", "f_dc_2") * C0 + 0.5, 0, 1), "a": 1 / (1 + np.exp(-np.clip(d["opacity"].astype(float), -30, 30)))}


def write(path, pos, normal, size, rgb, alpha):
    """Flat discs that lie on a surface: size across, a tenth of it thick."""
    p = pos * TURN; n = normal * TURN; q = np.stack([1 + n[:, 2], -n[:, 1], n[:, 0], 0 * n[:, 0]], 1)
    q[n[:, 2] < -0.9999] = [0, 1, 0, 0]; q /= np.linalg.norm(q, axis=1)[:, None]
    a = np.clip(alpha, 0.001, 0.999)
    cols = np.column_stack([p, np.log(size), np.log(size), np.log(size * 0.1), (rgb - 0.5) / C0, np.log(a / (1 - a)), q]).astype("<f4")
    head = "ply\nformat binary_little_endian 1.0\nelement vertex %d\n" % len(p) + "".join(f"property float {k}\n" for k in NAMES) + "end_header\n"
    open(path, "wb").write(head.encode() + cols.tobytes())


def draw(s, eye, to, fov, wh, near=0.2, far=1e9, flat=0.0):
    """Paints the splats from far to near. fov in degrees up and down; flat > 0: no perspective, so many metres high. Gives RGBA."""
    w, h = wh; eye = np.array(eye, float); f = np.array(to, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); view = np.array([r, -np.cross(r, f), f])
    c = (s["pos"] - eye) @ view.T; z = c[:, 2]
    ok = np.isfinite(c).all(1) & (z > near) & (z < far) & (s["a"] > 0.02); c = c[ok]; z = c[:, 2]
    k = np.full(len(z), h / flat) if flat else h / 2 / np.tan(np.radians(fov) / 2) / z
    x = w / 2 + c[:, 0] * k; y = h / 2 + c[:, 1] * k
    arms = view @ s["arms"][ok]
    if not flat: arms = arms - np.stack([c[:, 0] / z, c[:, 1] / z, z * 0], 1)[:, :, None] * arms[:, 2:3, :]
    j = arms[:, :2] * k[:, None, None]; cov = j @ j.transpose(0, 2, 1)
    A = cov[:, 0, 0] + 0.3; B = cov[:, 0, 1]; D = cov[:, 1, 1] + 0.3; det = A * D - B * B
    rx = np.minimum(3 * np.sqrt(A), 400); ry = np.minimum(3 * np.sqrt(D), 400)
    rgb = s["rgb"][ok]; a = s["a"][ok]; out = np.zeros((h, w, 4), np.float32)
    for i in np.argsort(-z):
        x0 = max(int(x[i] - rx[i]), 0); x1 = min(int(x[i] + rx[i]) + 2, w); y0 = max(int(y[i] - ry[i]), 0); y1 = min(int(y[i] + ry[i]) + 2, h)
        if x0 >= x1 or y0 >= y1: continue
        dx = np.arange(x0, x1) - x[i]; dy = (np.arange(y0, y1) - y[i])[:, None]
        m = (a[i] * np.exp(-0.5 * (D[i] * dx * dx - 2 * B[i] * dx * dy + A[i] * dy * dy) / det[i]))[..., None]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - m) + m * np.append(rgb[i], 1)
    out[..., :3] /= np.maximum(out[..., 3:], 1e-4)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def facts(s, box=None):
    good = np.isfinite(s["pos"]).all(1); p = s["pos"][good]; lo, hi = np.percentile(p, [1, 99], axis=0)
    out = {"splats": len(good), "broken": int((~good).sum()), "faint, under 5 percent": int((s["a"] < 0.05).sum()),
           "whole size in m": np.round(np.ptp(p, axis=0), 1).tolist(), "98 percent lie from": np.round(lo, 2).tolist(), "to": np.round(hi, 2).tolist()}
    if box: out["outside the box"] = int((~((p >= box[:3]) & (p <= box[3:])).all(1)).sum())
    return out


def tool():
    t = os.environ.get("SPLAT_TRANSFORM") or shutil.which("splat-transform")
    return None if not t else ["node", t] if t.endswith(".mjs") else [t]


def run(args):
    r = subprocess.run(tool() + ["-w"] + args, capture_output=True, text=True, timeout=600)
    if r.returncode: sys.exit("splat-transform: " + (r.stderr or r.stdout)[-600:])
    return r.stdout


def clean(path, out, box):
    """Crop, throw away broken and nearly invisible splats, write the smaller kinds. '-g cpu': also works without a graphics card."""
    base = os.path.join(out, "place"); lim = ",".join(f"{v:g}" for v in box)
    run([path, "--filter-nan", "--filter-box", lim, "-V", "opacity,gt,0.05", base + ".ply"])
    run([base + ".ply", base + ".compressed.ply"]); run(["-g", "cpu", base + ".ply", base + ".sog"]); run(["-g", "cpu", base + ".sog", base + ".html"])
    return {k: os.path.getsize(base + k) for k in (".ply", ".compressed.ply", ".sog", ".html")}


def layers(s, out, eye, to, cuts, wh=(1280, 540), fov=45):
    """The place in three slices of depth, laid over each other to check, and calmed to 24 colours as a base to paint over."""
    ends = [0.2] + list(cuts) + [1e9]; names = ["near", "middle", "far"]; whole = Image.new("RGBA", wh, (150, 176, 196, 255)); done = []
    for n in (2, 1, 0):
        img = draw(s, eye, to, fov, wh, ends[n], ends[n + 1]); back = img.filter(ImageFilter.MedianFilter(7)); back.alpha_composite(img); img = back      # small holes closed
        img.save(os.path.join(out, names[n] + ".png")); whole.alpha_composite(img); done.append(img)
    whole.convert("RGB").save(os.path.join(out, "all.png"))
    base = whole.convert("RGB").filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.ModeFilter(5))
    base = base.quantize(24, Image.Quantize.MAXCOVERAGE, kmeans=8, dither=Image.Dither.NONE).convert("RGB")
    base.save(os.path.join(out, "paint_over_base.png"))
    gif = []; k = 480 / (wh[0] - 280)                       # a look to the left and right: the far layer moves least
    for t in range(20):
        f = Image.new("RGBA", (wh[0] - 280, wh[1]), (150, 176, 196, 255))
        for img, far in zip(done, (22, 60, 135)): x = 140 + int(round(far * np.sin(t / 20 * 2 * np.pi))); f.alpha_composite(img.crop((x, 0, x + wh[0] - 280, wh[1])))
        gif.append(f.convert("RGB").resize((480, int(wh[1] * k)), Image.Resampling.LANCZOS))
    pal = gif[0].quantize(48); gif = [g.quantize(palette=pal, dither=Image.Dither.NONE) for g in gif]
    gif[0].save(os.path.join(out, "pan.gif"), save_all=True, append_images=gif[1:], duration=90, loop=0); return whole, done


def sizes(s, out, lo, hi):
    """Seen from the front without perspective: a line every metre, a grown-up of 1.7 m beside it, and the eight main colours."""
    k = 110; w, h = int((hi[0] - lo[0] + 1.6) * k), int((hi[1] - lo[1] + 0.6) * k); mid = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]
    img = Image.new("RGBA", (w, h), (236, 238, 240, 255)); img.alpha_composite(draw(s, [*mid, hi[2] + 5], [*mid, 0], 0, (w, h), flat=h / k)); d = ImageDraw.Draw(img, "RGBA")
    X = lambda x: w / 2 + (x - mid[0]) * k; Y = lambda y: h / 2 - (y - mid[1]) * k
    for m in range(0, int(hi[1]) + 1): d.line([0, Y(m), w, Y(m)], (20, 30, 60, 130), 1); d.text((4, Y(m) - 14), f"{m} m", (20, 30, 60, 255), font_size=13)
    x = X(lo[0] - 0.4); top, foot = Y(1.7), Y(0); u = (foot - top) / 7                             # a body is about seven heads high
    d.ellipse([x - u * .42, top, x + u * .42, top + u], (200, 60, 50, 255)); d.rounded_rectangle([x - u * .75, top + u * 1.15, x + u * .75, top + u * 3.8], u * .4, (200, 60, 50, 255))
    for side in (-1, 1): d.rounded_rectangle([x + side * u * .4 - u * .3, top + u * 3.5, x + side * u * .4 + u * .3, foot], u * .2, (200, 60, 50, 255))
    img = img.convert("RGB"); sheet = Image.new("RGB", (w, h + 46), "white"); sheet.paste(img, (0, 0)); d = ImageDraw.Draw(sheet)
    seen = s["rgb"][s["a"] > 0.5] * 255; pal = Image.fromarray(seen[None].astype(np.uint8)).quantize(8, Image.Quantize.MEDIANCUT).getpalette()[:24]
    for i in range(8):
        c = tuple(pal[i * 3:i * 3 + 3]); d.rectangle([i * w / 8, h + 4, (i + 1) * w / 8 - 4, h + 28], c); d.text((i * w / 8 + 2, h + 30), "#%02x%02x%02x" % c, "black", font_size=12)
    sheet.save(os.path.join(out, "sizes_and_colours.png"))


def courtyard(path):
    """The test place: 11 x 6 m of stones, a well with a roof, a wall with an arch, two trees, a pillar, and the mess every scan has."""
    g = np.random.default_rng(7); P, N, S, R = [], [], [], []
    def add(p, n, size, col, vary=0.05):
        P.append(p); N.append(n); S.append(np.full(len(p), size) * g.uniform(.8, 1.25, len(p)))
        R.append(np.clip(np.array(col) * (1 + g.normal(0, vary, (len(p), 1))) + g.normal(0, .012, (len(p), 3)), 0, 1))
    def stones(u, v, a, b):                    # which stone, and how near its joint: dark lines, each stone its own tone
        row = np.floor(v / b); uu = u + (row % 2) * a / 2; col = np.floor(uu / a)
        edge = np.minimum(np.minimum(uu / a - col, 1 - uu / a + col) * a, np.minimum(v / b - row, 1 - v / b + row) * b)
        return (.72 + .42 * np.modf(np.abs(np.sin(row * 12.99 + col * 78.23)) * 437.5)[0]) * np.where(edge < .018, .5, 1)
    def box(mid, half, col, size, dens, st=None, tilt=0.0):
        half = np.array(half, float); ct, sn = np.cos(tilt), np.sin(tilt); M = np.array([[ct, -sn, 0], [sn, ct, 0], [0, 0, 1]])
        for ax in range(3):
            for sg in (-1, 1):
                o = [i for i in range(3) if i != ax]; n = max(int(4 * half[o[0]] * half[o[1]] * dens), 8); p = g.uniform(-1, 1, (n, 3)) * half; p[:, ax] = sg * half[ax]
                nn = np.zeros((n, 3)); nn[:, ax] = sg; t = stones(p[:, o[0]] + mid[o[0]], p[:, o[1]] + mid[o[1]], *st)[:, None] if st else 1
                add(p @ M.T + mid, nn @ M.T, size, np.array(col) * t)
    n = 27000; p = np.column_stack([g.uniform(-5.5, 5.5, n), np.zeros(n), g.uniform(-3, 3, n)]); add(p, np.tile([0, 1., 0], (n, 1)), .036, np.array([.56, .53, .47]) * stones(p[:, 0], p[:, 2], .5, .34)[:, None])
    n = 22000; p = np.column_stack([g.uniform(-5.5, 5.5, n), g.uniform(0, 2.6, n), np.full(n, -2.9)]); a = np.abs(p[:, 0] - 1.5); hole = (a < .6) & ((p[:, 1] < 1.5) | (a**2 + (p[:, 1] - 1.5)**2 < .36))
    p = p[~hole]; add(p, np.tile([0, 0, 1.], (len(p), 1)), .030, np.array([.66, .57, .45]) * stones(p[:, 0], p[:, 1], .44, .22)[:, None])
    n = 3000; t = g.uniform(0, np.pi, n); r = g.uniform(.6, .78, n); add(np.column_stack([1.5 + r * np.cos(t), 1.5 + r * np.sin(t), np.full(n, -2.84)]), np.tile([0, 0, 1.], (n, 1)), .02, np.array([.78, .7, .58]) * np.where(np.modf(t * 3.2)[0] < .08, .55, 1)[:, None])
    n = 7000; t = g.uniform(0, 2 * np.pi, n); y = g.uniform(0, .8, n); m = np.column_stack([np.cos(t), 0 * t, np.sin(t)]); add(m * .62 + np.column_stack([0 * y, y, 0 * y]), m, .019, np.array([.6, .59, .56]) * stones(t * .62, y, .32, .2)[:, None])
    n = 2500; r = np.sqrt(g.uniform(.45**2, .66**2, n)); t = g.uniform(0, 2 * np.pi, n); add(np.column_stack([r * np.cos(t), np.full(n, .82), r * np.sin(t)]), np.tile([0, 1., 0], (n, 1)), .02, [.7, .68, .63])
    n = 900; r = np.sqrt(g.uniform(0, .45**2, n)); t = g.uniform(0, 2 * np.pi, n); add(np.column_stack([r * np.cos(t), np.full(n, .5), r * np.sin(t)]), np.tile([0, 1., 0], (n, 1)), .026, [.10, .19, .22])
    for x in (-.55, .55): box([x, 1.25, 0], [.05, .5, .05], [.36, .24, .15], .016, 3500)
    box([0, 1.5, 0], [.55, .035, .035], [.33, .22, .14], .015, 3500)
    for sg in (-1, 1): box([sg * .4, 1.93, 0], [.5, .03, .55], [.60, .25, .17], .02, 3600, (.2, .16), -sg * .62)
    n = 2200; t = g.uniform(0, 2 * np.pi, n); y = g.uniform(0, 1.7, n); r = .13 - .03 * y; m = np.column_stack([np.cos(t), 0 * t, np.sin(t)]); add(m * r[:, None] + np.column_stack([-2.05 + .08 * np.sin(y * 2.4), y, -1.5 + 0 * y]), m, .02, [.37, .27, .19], .16)
    for c, rad in (((-2.05, 2.3, -1.7), .75), ((-2.5, 1.95, -1.35), .48), ((-1.5, 2.05, -1.35), .5), ((-1.95, 2.8, -1.7), .5), ((3.9, .5, -1.9), .8), ((4.7, .4, -1.7), .6), ((-1.95, .1, 2.0), .36), ((-1.55, .02, 2.15), .24)):
        n = int(8000 * rad * max(rad, .5)); m = g.normal(size=(n, 3)); m /= np.linalg.norm(m, axis=1)[:, None]; q = np.array(c) + m * rad * g.uniform(.78, 1.05, (n, 1)); add(q[q[:, 1] > 0], m[q[:, 1] > 0], .038, [.31, .46, .18], .2)
    box([1.72, .75, 2.1], [.15, .75, .15], [.62, .56, .48], .013, 5000, (.3, .2)); box([1.72, 1.54, 2.1], [.2, .05, .2], [.74, .68, .58], .013, 5000)
    for c, hh in (((2.2, .3, -.4), .3), ((2.45, .22, .4), .22), ((2.2, .78, -.42), .18)): box(c, [hh] * 3, [.58, .41, .24], .017, 3000, (.8, .11))
    p, nn, size, rgb = np.concatenate(P), np.concatenate(N), np.concatenate(S), np.concatenate(R)
    sun = np.array([.55, .75, .5]); sun /= np.linalg.norm(sun); e1 = np.cross(sun, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(sun, e1)     # baked light, as in a real scan
    cell = (np.stack([p @ e1, p @ e2], 1) / .055).astype(int) + 300; depth = p @ sun; high = np.full((600, 600), -1e9); np.maximum.at(high, (cell[:, 0], cell[:, 1]), depth)
    lit = np.mean([depth > high[cell[:, 0] + i, cell[:, 1] + j] - .14 for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0)
    rgb = np.clip(rgb * (np.array([.44, .50, .62]) * (.75 + .25 * nn[:, 1:2]) + (np.maximum(nn @ sun, 0) * lit)[:, None] * np.array([.98, .84, .60])), 0, 1)
    m = 1500; mess = g.uniform([-15, -3, -14], [15, 9, 14], (m, 3)); mess = mess[(np.abs(mess) > [5.8, 3.6, 3.6]).any(1)][:1200]; m = len(mess); mess[:12] = np.nan      # floaters and broken ones
    n = 2500; haze = g.uniform([-5, .1, -3], [5, 3.2, 3], (n, 3)); up = np.tile([0, 1., 0], (m + n, 1))
    write(path, np.vstack([p, mess, haze]), np.vstack([nn, up]), np.concatenate([size, g.uniform(.1, .5, m), np.full(n, .05)]), np.vstack([rgb, g.uniform(.4, .8, (m + n, 3))]),
          np.concatenate([np.full(len(p), .97), g.uniform(.2, .7, m), np.full(n, .03)]))
    return len(p)


def trim(path, out, box):
    """The same without splat-transform: takes whole records out of the file and changes none, so nothing of a splat is lost."""
    s = read(path); lo, hi = np.array(box[:3]), np.array(box[3:]); keep = np.isfinite(s["pos"]).all(1) & (s["pos"] >= lo).all(1) & (s["pos"] <= hi).all(1) & (s["a"] > .05)
    if not keep.any(): sys.exit("nothing lies in this box: ask  facts  where the place is")
    raw = open(path, "rb").read(); end = raw.index(b"end_header\n") + 11; n = len(keep); size = (len(raw) - end) // n; to = os.path.join(out, "place.ply")
    rows = np.frombuffer(raw, np.uint8, n * size, end).reshape(n, size)[keep]
    open(to, "wb").write(raw[:end].replace(b"element vertex %d" % n, b"element vertex %d" % len(rows)) + rows.tobytes()); return {"splats": len(rows), ".ply": os.path.getsize(to)}


def demo(out):
    scan = os.path.join(out, "scan.ply"); real = courtyard(scan); s = read(scan); box = [-5.55, -.15, -3.05, 5.55, 3.5, 3.05]; bad = []
    print(json.dumps(facts(s, box))); draw(s, [5.2, 3.6, 8.6], [0, .8, -.4], 42, (640, 400)).save(os.path.join(out, "before.png"))
    if tool():
        kb = clean(scan, out, box); t = read(os.path.join(out, "place.ply"))
        run([os.path.join(out, "place.sog"), os.path.join(out, "back.ply")]); b = read(os.path.join(out, "back.ply"))
        print("bytes:", kb, "| splats after a round through .sog:", len(b["a"]))
        if len(b["a"]) != len(t["a"]): bad.append("the .sog lost splats")
        if kb[".sog"] > .5 * kb[".ply"]: bad.append(".sog is not smaller")
    else:
        print("splat-transform is not here: only place.ply, no .sog, no viewer.", trim(scan, out, box)); t = read(os.path.join(out, "place.ply"))
    if len(t["a"]) != real: bad.append(f"{len(t['a'])} splats left, but the place has {real}")
    if not np.isfinite(t["pos"]).all() or (t["pos"] < np.array(box[:3]) - .001).any() or (t["pos"] > np.array(box[3:]) + .001).any(): bad.append("something lies outside the box")
    draw(t, [5.2, 3.6, 8.6], [0, .8, -.4], 42, (640, 400)).save(os.path.join(out, "after.png"))
    _, parts = layers(t, out, [0, 1.4, 6.3], [0, 1.3, 0], (4.9, 7.05), (1280, 620), 32); sizes(t, out, [-3.3, 0, -3], [3.2, 3.4, 3])
    for n, img in zip(("far", "middle", "near"), parts):
        share = (np.asarray(img)[..., 3] > 128).mean(); print(n, "covers", round(float(share), 2))
        if share < .02: bad.append(n + " is empty: move the cuts")
    print("\n".join(bad) or "OK"); return bad


if __name__ == "__main__":
    a = sys.argv[1:]; opt = {a[i]: a[i + 1] for i in range(len(a) - 1) if a[i].startswith("--")}; nums = lambda k, d: [float(v) for v in opt.get(k, d).split(",")]
    if len(a) < 2 or a[0] not in ("demo", "facts", "clean", "layers"): sys.exit(__doc__)
    if a[0] == "facts": print(json.dumps(facts(read(a[1])), indent=1)); sys.exit()
    out = a[1] if a[0] == "demo" else a[2]; os.makedirs(out, exist_ok=True)
    if a[0] == "demo": sys.exit(1 if demo(out) else 0)
    if a[0] == "clean":
        try: box = nums("--box", "-3,0,-3,3,3,3")
        except ValueError: box = []
        if len(box) != 6: sys.exit("--box is six numbers: x,y,z of one corner, then of the other, for example -3,0,-3,3,3,3")
        if not tool(): print("splat-transform is not here: only place.ply, no .compressed.ply, no .sog, no viewer")
        read(a[1]); print(clean(a[1], out, box) if tool() else trim(a[1], out, box))
    else:
        s = read(a[1]); layers(s, out, nums("--eye", "0,1.6,8"), nums("--to", "0,1.2,0"), nums("--cuts", "5,8"), tuple(int(v) for v in opt.get("--size", "1280x540").split("x")), float(opt.get("--fov", 45)))
        lo, hi = np.percentile(s["pos"][np.isfinite(s["pos"]).all(1)], [1, 99], axis=0); sizes(s, out, lo, hi); print(f"near, middle, far, all, paint_over_base, sizes_and_colours (.png) and pan.gif are in {out}")
