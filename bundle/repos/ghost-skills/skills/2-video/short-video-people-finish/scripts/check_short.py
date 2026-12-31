#!/usr/bin/env python3
"""Look at a finished short video the way a stranger on a phone does. Reads GIF, and mp4 or mov when ffmpeg is there.

  python3 check_short.py demo OUT_FOLDER             checks a good example and a planted bad one
  python3 check_short.py video.mp4 OUT_FOLDER        checks yours: short-check.png and a list in words
The picture: twelve moments with the parts that apps cover (dark red), and a line of how much changes.
The list is a hint, not a judge: LOOK at the picture, then watch the video once on a phone.
Needs Python 3.10+, numpy and Pillow. No network. Writes only in OUT_FOLDER.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 10                                                 # ten looks a second are enough here
COVERED = ((0, 0, 1, .14), (0, .78, 1, 1), (.86, .46, 1, .78))      # left, top, right, bottom: typical, not exact


def read(path, height=320):
    """Ten pictures a second, small, and the shape of the whole video."""
    if Path(path).suffix.lower() == ".gif":
        g, pics, ends, now = Image.open(path), [], [], 0
        for i in range(g.n_frames):
            g.seek(i)
            now += g.info.get("duration", 100) / 1000
            pics.append(g.convert("RGB"))
            ends.append(now)
        picks = [min(int(np.searchsorted(ends, k / FPS, "right")), len(pics) - 1) for k in range(max(2, round(now * FPS)))]
        w, h = g.size
        small = [p.resize((round(w * height / h), height), Image.BILINEAR) for p in pics]
        return [small[i] for i in picks], (w, h), now
    if not shutil.which("ffmpeg"):
        raise SystemExit("this file needs ffmpeg; a GIF works without it")
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                           "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout.replace("\n", ",").split(",")
    w, h, long = int(info[0]), int(info[1]), float(info[2])
    sw = round(w * height / h / 2) * 2
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps={FPS},scale={sw}:{height}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    data = np.frombuffer(raw, np.uint8).reshape(-1, height, sw, 3)
    return [Image.fromarray(f) for f in data], (w, h), long


def sound(path):
    """Loudness at each 0.1 s and the share of cut-off tops, or None when there is no sound."""
    if Path(path).suffix.lower() == ".gif" or not shutil.which("ffmpeg"):
        return None
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw[: len(raw) // 2 * 2], np.int16).astype(float) / 32768
    return None if len(a) < 800 else (np.sqrt((a[: len(a) // 800 * 800].reshape(-1, 800) ** 2).mean(1)), (np.abs(a) > .985).mean())


def look(pics, shape, long, loud=None):
    g = np.stack([np.asarray(p.convert("L"), float) for p in pics])
    step = np.abs(np.diff(g, axis=0))
    amount = step.mean((1, 2))                            # how much moves, for the line
    n, h, w = step.shape
    tiles = step[:, : h // 32 * 32, : w // 20 * 20].reshape(n, h // 32, 32, w // 20, 20).mean((2, 4))
    new = (tiles > 14).mean((1, 2))                       # the part of the picture that is suddenly another one
    strong = [i + 1 for i in range(n) if new[i] >= .10 and new[i] >= new[max(0, i - 3): i + 4].max()]
    marks = [0.0] + [i / FPS for i in strong] + [long]
    gaps = [(b - a, a) for a, b in zip(marks, marks[1:])]
    still, run, where = 0.0, 0, 0.0
    for i, a in enumerate(amount):
        run = run + 1 if a < .25 else 0
        if run / FPS > still:
            still, where = run / FPS, (i + 1 - run) / FPS
    light, flips = g.mean((1, 2)), []
    for i in range(1, len(light) - 1):
        a, b = light[i] - light[i - 1], light[i + 1] - light[i]
        if a * b < 0 and min(abs(a), abs(b)) > 25:
            flips.append(i / FPS)
    flash = max((sum(t <= f < t + 1 for f in flips) for t in flips), default=0)
    seam, usual = np.abs(g[-1] - g[0]).mean(), float(np.median(amount))
    out = []

    def say(ok, good, bad):
        out.append((ok, good if ok else bad))
    say(abs(shape[0] / shape[1] - 9 / 16) < .02, "upright, 9 to 16", f"shape is {shape[0]} x {shape[1]}, not 9 to 16 (1080 x 1920)")
    say(9 <= round(long, 1) <= 45, f"{long:.1f} s long", f"{long:.1f} s long: 9 to 45 s is the range here")
    say(amount[:10].max() > .6, "something moves in the first second", "the first second stands still: start in the middle of a movement")
    say(max(gaps)[0] <= 3.6, f"a clear change at least every {max(gaps)[0]:.1f} s", f"nothing new for {max(gaps)[0]:.1f} s, from {max(gaps)[1]:.1f} s on")
    say(still <= 1.5, "never dead still for long", f"dead still for {still:.1f} s, from {where:.1f} s on")
    say(flash < 6, "no fast flashes", "more than 3 flashes in one second: this can make people ill. Take it out")
    say(seam < max(3 * usual, 6), "the end runs into the beginning", f"the end jumps to the beginning ({seam:.0f}; an ordinary step is {usual:.1f})")
    say(light[-3:].mean() > 8, "the last picture shows something", "ends on black: the last second is lost")
    if loud is not None:
        say(loud[0][:3].max() > .01, "sound from the first moment", "the first 0.3 s are silent")
        say(loud[1] < .001, "sound is not too loud", "the sound is cut off at the top: make it 3 dB quieter")
    return out, amount, marks[1:-1]


def font(size):
    for n in ("Inter-Medium.otf", "DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def sheet(pics, result, amount, marks, long, path):
    w, h = pics[0].size
    k, gap = 12, 8
    img = Image.new("RGB", (k * (w + gap) + gap, h + 190 + 26 * len(result)), (246, 243, 237))
    d = ImageDraw.Draw(img)
    for i in range(k):
        n = round(i * (len(pics) - 1) / (k - 1))
        pic, veil = pics[n].copy(), Image.new("RGB", (w, h), (120, 20, 40))
        mask = Image.new("L", (w, h), 0)
        for a, b, c, e in COVERED:
            ImageDraw.Draw(mask).rectangle((a * w, b * h, c * w, e * h), fill=120)
        pic.paste(veil, (0, 0), mask)
        img.paste(pic, (gap + i * (w + gap), 34))
        d.text((gap + i * (w + gap), 9), f"{n / FPS:.1f} s", font=font(15), fill=(60, 56, 66))
    top, base, full = h + 50, h + 150, img.width - 2 * gap
    d.line((gap, base, gap + full, base), fill=(180, 172, 166))
    high = max(6.0, float(np.percentile(amount, 97)))
    line = [(gap + full * (i + 1) / FPS / long, base - (base - top) * min(1, a / high)) for i, a in enumerate(amount)]
    d.polygon([(line[0][0], base)] + line + [(line[-1][0], base)], fill=(210, 205, 226))
    d.line(line, fill=(84, 74, 148), width=2)
    for t in marks:
        x = gap + full * t / long
        d.line((x, top, x, base), fill=(220, 120, 60), width=2)
    d.text((gap, base + 5), "how much changes; orange: a clear new picture or line", font=font(14), fill=(110, 104, 112))
    for i, (ok, words) in enumerate(result):
        d.text((gap, h + 182 + i * 26), ("ok      " if ok else "MEND  ") + words, font=font(18), fill=(40, 110, 74) if ok else (190, 44, 40))
    img.save(path)


def check(path, out, name="short-check.png"):
    out.mkdir(parents=True, exist_ok=True)
    pics, shape, long = read(path)
    result, amount, marks = look(pics, shape, long, sound(path))
    sheet(pics, result, amount, marks, long, out / name)
    for ok, words in result:
        print(("  ok    " if ok else "  MEND  ") + words)
    return [w for ok, w in result if not ok]


def demo(out):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from example_short import demo as draw
    draw(out)
    good = check(out / "moth-post.gif", out, "good.png")
    bad, start = [], Image.open(out / "moth-post.gif").convert("RGB").resize((360, 480))      # wrong shape, slow, flashes, black end
    for i in range(70):
        flash = 40 <= i < 52 and i % 2
        bad.append(Image.new("RGB", start.size, (255, 255, 255) if flash else (0, 0, 0)) if flash or i > 60 else start)
    bad[0].save(out / "bad.gif", save_all=True, append_images=bad[1:], duration=100, loop=0)
    print("planted mistakes:")
    found = check(out / "bad.gif", out, "bad.png")
    (out / "bad.gif").unlink()                           # it flashes: nobody should open it
    return 0 if not good and len(found) >= 6 else 1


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
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(demo(Path(sys.argv[2])) if sys.argv[1] == "demo" else (1 if check(sys.argv[1], Path(sys.argv[2])) else 0))
