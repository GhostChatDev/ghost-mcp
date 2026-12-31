#!/usr/bin/env python3
"""Join two clips, or make a clip run round without an end, and mend the jump.

  python3 join_loop.py demo OUT_FOLDER
  python3 join_loop.py join first.mp4 second.mp4 OUT_FOLDER      finds the pictures that fit best near the join, brings the
                                                                 second clip to the first one's light, lets it fade back in 1 s
  python3 join_loop.py loop clip.mp4 OUT_FOLDER                  finds a start and an end that look alike, melts the last bit
Makes joined.mp4 or looped.mp4 (a GIF without ffmpeg) and a picture of the join, before and after.
Sound is left out on purpose: lay one sound under the whole film afterwards, a cut in sound is heard more than a cut in the picture.
Needs Python 3.10+, numpy and Pillow; ffmpeg for mp4 and mov. No network. Writes only in OUT_FOLDER.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SMALL = (160, 90)


def info(path):
    if Path(path).suffix.lower() == ".gif":
        g = Image.open(path)
        return *g.size, 1000 / g.info.get("duration", 100)
    a = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True).stdout.strip().split(",")
    over, under = a[2].split("/")
    return int(a[0]), int(a[1]), float(over) / float(under)


def stream(path, w, h, fps):
    """One picture after the other, so that long and big clips fit into memory."""
    if Path(path).suffix.lower() == ".gif":
        g = Image.open(path)
        for i in range(g.n_frames):
            g.seek(i)
            yield np.asarray(g.convert("RGB").resize((w, h), Image.LANCZOS), np.float32)
        return
    fit = f"fps={fps:.4f},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    run = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", fit, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while len(data := run.stdout.read(w * h * 3)) == w * h * 3:
        yield np.frombuffer(data, np.uint8).reshape(h, w, 3).astype(np.float32)
    run.stdout.close()
    run.wait()


def write(pics, out, name, fps):
    out.mkdir(parents=True, exist_ok=True)
    run, count, keep = None, 0, []
    for p in pics:
        p = p.clip(0, 255).astype(np.uint8)
        if not shutil.which("ffmpeg"):
            keep.append(Image.fromarray(p))
        else:
            if run is None:
                run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{p.shape[1]}x{p.shape[0]}", "-r", f"{fps:.4f}",
                                        "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", str(out / f"{name}.mp4")], stdin=subprocess.PIPE)
            run.stdin.write(p.tobytes())
        count += 1
    if run:
        run.stdin.close()
        run.wait()
    else:
        keep[0].save(out / f"{name}.gif", save_all=True, append_images=keep[1:], duration=round(1000 / fps), loop=0)
    return count


def dist(a, b):
    return float(np.abs(a - b).mean())


def light(a, b):
    """What to do to b so that it has the light and colour of a: times and plus, for red, green, blue."""
    gain = (a.std((0, 1)) + 2) / (b.std((0, 1)) + 2)
    gain = gain.clip(.7, 1.4)
    return gain, a.mean((0, 1)) - b.mean((0, 1)) * gain


def find_join(a, b, fps):
    """Look in the last and the first 0.8 s. Two neighbours are compared, so that the movement goes the same way."""
    n, best = max(3, round(.8 * fps)), None
    for i in range(max(1, len(a) - n), len(a)):
        for j in range(0, min(n, len(b) - 1)):
            gain, plus = light(a[i], b[j])
            cost = dist(a[i], b[j] * gain + plus) + dist(a[i - 1], (b[j - 1] if j else b[j]) * gain + plus) * (1 if j else 1.4)
            cost += .02 * (len(a) - 1 - i + j)                                    # do not throw away more than needed
            if best is None or cost < best[0]:
                best = (cost, i, j, gain, plus)
    return best[1:]


def find_loop(f, fps):
    """A start i and an end j, at least 1.5 s apart or half the clip, that look and move alike."""
    short, best = max(4, int(min(1.5 * fps, len(f) * .5))), None
    for i in range(1, len(f) - short):
        for j in range(i + short, len(f)):
            cost = dist(f[i], f[j]) + dist(f[i - 1], f[j - 1]) - .01 * (j - i)     # longer loops are nicer
            if best is None or cost < best[0]:
                best = (cost, i, j)
    return best[1], best[2]


def small(path, w, h, fps):
    return [np.asarray(Image.fromarray(p.astype(np.uint8)).resize(SMALL, Image.BILINEAR), np.float32) for p in stream(path, w, h, fps)]


def fits(w, h, limit=1920):
    k = min(1, limit / max(w, h))
    return int(w * k) // 2 * 2, int(h * k) // 2 * 2


def proof(before, after, words, path, shape):
    """Seven pictures around the join, before and after, with the size of each step."""
    font = ImageFont.load_default(15)
    k = min(200 / shape[0], 200 / shape[1])
    w, h = max(40, round(shape[0] * k)), max(40, round(shape[1] * k))
    img = Image.new("RGB", (7 * (w + 6) + 6, 2 * (h + 62) + 6), (246, 243, 237))
    d = ImageDraw.Draw(img)
    for r, (row, title) in enumerate(zip((before, after), words)):
        y = 6 + r * (h + 62)
        d.text((6, y), title, font=font, fill=(40, 36, 46))
        for k, p in enumerate(row):
            img.paste(Image.fromarray(p.clip(0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), (6 + k * (w + 6), y + 22))
            if k:
                s = dist(row[k - 1], p)
                x = 6 + k * (w + 6) - 3
                d.rectangle((x - 3, y + 50 + h - min(24, s), x + 3, y + 50 + h), fill=(204, 62, 48) if k == 4 else (120, 112, 160))
                d.text((x + 8, y + 32 + h), f"{s:.1f}", font=font, fill=(90, 84, 98))
    img.save(path)


def join(one, two, out):
    w, h, fps = info(one)
    w, h = fits(w, h)
    a, b = small(one, w, h, fps), small(two, w, h, fps)
    i, j, gain, plus = find_join(a, b, fps)
    j2, soft = j + 1, max(1, round(fps))                                          # b[j] is the same moment as a[i]: go on with the next

    def mend(p, k):
        m = max(0.0, 1 - k / soft)
        m = m * m * (3 - 2 * m)
        return p * (1 + (gain - 1) * m) + plus * m

    def film():
        for n, p in enumerate(stream(one, w, h, fps)):
            if n <= i:
                yield p
        for n, p in enumerate(stream(two, w, h, fps)):
            if n >= j2:
                yield mend(p, n - j2)
    n = write(film(), out, "joined", fps)
    plain, new = dist(a[-1], b[0]), dist(a[i], mend(b[j2], 0))
    proof(a[-4:] + b[:3], a[max(0, i - 3): i + 1] + [mend(b[j2 + k], k) for k in range(3)],
          ("before: the clips one after the other", f"after: first clip to picture {i}, second from picture {j2}, light mended"), out / "join.png", (w, h))
    usual = np.median([dist(p, q) for p, q in zip(a, a[1:])])
    print(f"joined: {n} pictures at {fps:.0f} a second. Step at the join: {plain:.1f} before, {new:.1f} after, {usual:.1f} is usual here")
    return i, j, plain, new


def loop(clip, out):
    w, h, fps = info(clip)
    w, h = fits(w, h)
    f = small(clip, w, h, fps)
    i, j = find_loop(f, fps)
    usual = np.median([dist(p, q) for p, q in zip(f, f[1:])])
    if dist(f[-1], f[0]) <= 1.6 * usual:                                         # it is a loop already
        i, j = 0, len(f)
    melt = min(round(.4 * fps), i, (j - i) // 3)                                 # the pictures before the start melt into the end

    def film(source):
        early = []
        for n, p in enumerate(source):
            if i - melt <= n < i:
                early.append(p)
            if i <= n < j:
                k = n - (j - melt)
                yield p if k < 0 else p + (early[k] - p) * ((k + 1) / (melt + 1))
    n = write(film(stream(clip, w, h, fps)), out, "looped", fps)
    done = list(film(iter(f)))
    plain, new = dist(f[-1], f[0]), dist(done[-1], done[0])
    proof(f[-4:] + f[:3], done[-4:] + done[:3], ("before: end of the clip, then its beginning", f"after: pictures {i} to {j - 1}, the last {melt} melted"), out / "loop.png", (w, h))
    print(f"looped: {n} pictures, {n / fps:.1f} s. Step at the seam: {plain:.1f} before, {new:.1f} after, {usual:.1f} is usual here")
    return i, j, plain, new


def demo(out):
    """Clips with a known answer: B begins 6 pictures before the end of A and is warmer and darker."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from move_picture import paint, place
    out.mkdir(parents=True, exist_ok=True)
    back, near = paint()

    def shot(x, y=0.0):
        img = place(back, 1.3, x, y, (480, 270))
        for k, layer in enumerate(near, 1):
            top = place(layer, 1.3, x * (1 + .8 * k), y * (1 + .8 * k), (480, 270))
            img.paste(top, (0, 0), top)
        return np.asarray(img, np.float32)
    a = [shot(-.07 + .0022 * n) for n in range(34)]
    b = [shot(-.07 + .0022 * (n + 28)) * np.array([.98, .84, .72], np.float32) for n in range(30)]
    c = [shot(.03 * np.sin(n / 32 * 2 * np.pi) + .0003 * n, .008 * np.cos(n / 32 * 2 * np.pi)) for n in range(52)]
    ending = ".mp4" if shutil.which("ffmpeg") else ".gif"
    for name, clip in (("clip-a", a), ("clip-b", b), ("clip-c", c)):
        write(clip, out, name, 16)
    i, j, plain, new = join(out / f"clip-a{ending}", out / f"clip-b{ending}", out)
    li, lj, lplain, lnew = loop(out / f"clip-c{ending}", out)
    good = i - j == 28 and new < plain / 3 and abs(lj - li - 32) <= 3 and lnew < lplain / 2
    print(f"true answers: shift 28, found {i - j}; round about 32, found {lj - li}")
    return 0 if good else 1


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the film",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the film is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film. Is the name right?"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "demo":
        sys.exit(demo(Path(a[1])))
    if len(a) == 4 and a[0] == "join":
        join(a[1], a[2], Path(a[3]))
    elif len(a) == 3 and a[0] == "loop":
        loop(a[1], Path(a[2]))
    else:
        sys.exit(__doc__)
