#!/usr/bin/env python3
"""Cuts frames of a game into a trailer of about 20 seconds, checks the order of the shots, and makes a GIF that loops.

  python3 trailer.py demo OUT_FOLDER
  python3 trailer.py cut shots.json OUT_FOLDER [--sound music.wav]
  python3 trailer.py gif FRAMES_FOLDER out.gif [--from 0] [--to 60] [--fps 30] [--wide 480] [--kb 3000]

shots.json: {"fps": 30, "size": [1280, 720], "shots": [
   {"kind": "play", "frames": "hook", "from": 0, "to": 66, "words": ""},     frames: a folder with numbered pictures, beside the json
   {"kind": "title", "picture": "key.png", "seconds": 3, "words": "Name of the game", "small": "Out in spring"}]}
kind: play, special (what only this game has), place, foe, build (faster and faster), title (or logo).
Needs numpy and Pillow; ffmpeg for the video. Without ffmpeg there is still sheet.png, the GIF and the check."""
import functools, glob, json, os, shutil, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw


def files(folder): return sorted(glob.glob(os.path.join(folder, "*.png")) + glob.glob(os.path.join(folder, "*.jpg")))


@functools.lru_cache(4)
def opened(p): return Image.open(p).convert("RGB")


def words(img, text, small="", y=.88, size=.088, strength=1.0):
    """Few words, large, in the lower third, on a soft dark band so that they read on any picture."""
    if not text or strength <= 0: return img
    w, h = img.size; lay = Image.new("RGBA", img.size); d = ImageDraw.Draw(lay); f = int(h * size); a = int(255 * strength)
    while d.textlength(text, font_size=f) > w * .86: f -= 1
    band = Image.fromarray((np.exp(-((np.arange(h) / h - y) / (size * .95)) ** 2) * 165 * strength).astype(np.uint8)[:, None].repeat(w, 1)); lay.paste((4, 8, 14, 255), (0, 0), band)
    d.text((w / 2, h * y), text, (255, 250, 238, a), anchor="mm", font_size=f, stroke_width=max(f // 22, 1), stroke_fill=(255, 250, 238, a))
    if small: d.text((w / 2, h * y + f * 1.05), small, (232, 226, 210, a), anchor="mm", font_size=int(f * .42))
    img = img.convert("RGBA"); img.alpha_composite(lay); return img.convert("RGB")


def timeline(plan, base):
    """One entry for each frame of the film: (shot number, picture, seconds into the shot)."""
    fps = plan["fps"]; out = []
    for n, s in enumerate(plan["shots"]):
        if s.get("frames"):
            pics = files(os.path.join(base, s["frames"]))[s.get("from", 0):s.get("to")]
            if not pics: sys.exit(f"shot {n + 1}: no pictures in {s['frames']}")
        else: pics = [os.path.join(base, s["picture"])] * int(s["seconds"] * fps)
        out += [(n, p, i / fps) for i, p in enumerate(pics)]
    return out


def problems(plan, line):
    """What the order gets wrong. The numbers are starting values of ours, not laws."""
    fps = plan["fps"]; shots = plan["shots"]; long = [sum(1 for n, _, _ in line if n == k) / fps for k in range(len(shots))]; total = len(line) / fps; bad = []
    if shots[0]["kind"] in ("title", "logo"): bad.append("starts with a logo: start in the middle of the best moment")
    if not 15 <= total <= 25: bad.append(f"{total:.1f} s long, wanted 15 to 25")
    if shots[-1]["kind"] != "title": bad.append("no title at the end: nobody knows what to look for")
    elif not 2 <= long[-1] <= 4: bad.append(f"title {long[-1]:.1f} s, wanted 2 to 4")
    seen = 0.0; found = None
    for s, l in zip(shots, long):
        if s["kind"] == "special" and found is None: found = seen
        seen += l
    if found is None: bad.append("no shot is marked special: what does only this game have?")
    elif found > 8: bad.append(f"the special thing comes after {found:.0f} s, wanted before 8")
    for n, (s, l) in enumerate(zip(shots, long)):
        t = s.get("words", ""); need = .6 + .35 * len(t.split())
        if t and l < need: bad.append(f"shot {n + 1}: {len(t.split())} words need {need:.1f} s, it has {l:.1f}")
        if len(t) > 34: bad.append(f"shot {n + 1}: more than 34 letters, nobody reads that in a film")
        if s["kind"] != "title" and not .8 <= l <= 4.5: bad.append(f"shot {n + 1}: {l:.1f} s, wanted 0.8 to 4.5")
    small = [np.asarray(Image.open(p).convert("L").resize((64, 36)), float) for _, p, _ in line[:int(fps * 3)]]
    if small[0].mean() < 24: bad.append("the first picture is nearly black: it is also the one people see before they press play")
    if np.mean([np.abs(a - b).mean() for a, b in zip(small, small[1:])]) < .8: bad.append("hardly anything moves in the first 3 seconds")
    return bad, long


def picture(plan, line, i, size, long):
    n, p, t = line[i]; s = plan["shots"][n]; im = opened(p); w, h = size
    if s["kind"] == "title":                                                             # a slow push in, so that even the title moves
        k = 1.0 + .05 * t / long[n]; cw, ch = im.width / k, im.height / k; im = im.resize(size, Image.Resampling.BICUBIC, ((im.width - cw) / 2, (im.height - ch) / 2, (im.width + cw) / 2, (im.height + ch) / 2))
        return words(im, s.get("words", ""), s.get("small", ""), .80, .15, min(t / .25, 1))
    if im.size != size: im = im.resize(size, Image.Resampling.NEAREST if plan.get("pixel_art") else Image.Resampling.LANCZOS)
    return words(im, s.get("words", ""), strength=min(t / .2, (long[n] - t) / .2, 1))


def film(plan, line, long, path, sound=None):
    """Sends the pictures to ffmpeg one by one. yuv420p and faststart: plays everywhere, also in a browser."""
    w, h = plan["size"]; cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(plan["fps"]), "-i", "-"]
    if sound: cmd += ["-i", sound, "-c:a", "aac", "-b:a", "160k", "-shortest"]
    p = subprocess.Popen(cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    for i in range(len(line)): p.stdin.write(picture(plan, line, i, (w, h), long).tobytes())
    p.stdin.close(); return p.wait() == 0


def sheet(plan, line, long, path):
    """The film on one page: a picture for every half second, a coloured line for every shot."""
    fps = plan["fps"]; tw, th = 256, 144; every = [int(k * fps / 2) for k in range(int(len(line) / fps * 2))]; cols = 6
    out = Image.new("RGB", (cols * tw, -(-len(every) // cols) * (th + 22)), (20, 22, 30)); d = ImageDraw.Draw(out); C = ((240, 130, 90), (110, 200, 170), (240, 205, 110), (120, 170, 240), (210, 140, 220))
    for k, i in enumerate(every):
        x, y = k % cols * tw, k // cols * (th + 22); n = line[i][0]; out.paste(picture(plan, line, i, tuple(plan["size"]), long).resize((tw, th), Image.Resampling.LANCZOS), (x, y)); d.rectangle([x, y + th, x + tw, y + th + 3], C[n % 5]); d.text((x + 4, y + th + 5), f"{i / fps:.1f} s  {plan['shots'][n]['kind']}", (200, 205, 215), font_size=12)
    out.save(path)


def palette(mix, colours):
    """A quarter of the places goes to the strongest colours: otherwise a small red scarf turns grey, because few points have it."""
    a = np.asarray(mix).reshape(-1, 3).astype(int); strong = np.ptp(a, axis=1); row = lambda v: Image.fromarray(v[None].astype(np.uint8)); few = colours // 4
    top = row(a[strong >= max(np.percentile(strong, 99.3), 40)]) if (strong > 40).any() else row(a); one = top.quantize(few, kmeans=2).getpalette()[:few * 3]; two = row(a).quantize(colours - few, kmeans=2).getpalette()[:(colours - few) * 3]
    p = Image.new("P", (1, 1)); p.putpalette((one + two + [0] * 768)[:768]); return p


def gif(pics, path, fps, wide=480, kb=3000):
    """One set of colours for all pictures (no flicker), no dots, and smaller steps until it fits."""
    step = max(round(fps / 15), 1); size = wide; colours = 128; raw = [Image.open(p).convert("RGB") for p in pics[::step]]
    while True:
        hh = int(raw[0].height * size / raw[0].width); im = [i.resize((size, hh), Image.Resampling.LANCZOS) for i in raw]
        mix = Image.new("RGB", (size, hh * min(len(im), 6))); [mix.paste(im[int(k * len(im) / min(len(im), 6))], (0, k * hh)) for k in range(min(len(im), 6))]; pal = palette(mix, colours)
        im = [i.quantize(palette=pal, dither=Image.Dither.NONE) for i in im]; im[0].save(path, save_all=True, append_images=im[1:], duration=round(step * 100 / fps) * 10, loop=0, optimize=True); now = os.path.getsize(path) / 1024
        if now <= kb or size <= 200: return now, size
        if colours > 48: colours //= 2
        else: size = int(size * .85)


def cut(plan, base, out, sound=None):
    line = timeline(plan, base); bad, long = problems(plan, line); os.makedirs(out, exist_ok=True); sheet(plan, line, long, os.path.join(out, "sheet.png")); print(f"{len(line) / plan['fps']:.1f} s, shots:", [round(l, 1) for l in long])
    if shutil.which("ffmpeg"):
        if not film(plan, line, long, os.path.join(out, "trailer.mp4"), sound): bad.append("ffmpeg could not write the film")
    else: print("no ffmpeg here: no film, look at sheet.png")
    print("\n".join(bad) or "OK"); return bad, len(line) / plan["fps"]


def beat(path, line, plan):
    """A stand-in for music: a low tone that grows, a thump on every cut and four quick ones before the title."""
    rate = 22050; fps = plan["fps"]; n = int(len(line) / fps * rate); t = np.arange(n) / rate; cuts = [i / fps for i in range(len(line)) if i == 0 or line[i][0] != line[i - 1][0]]; end = cuts[-1]
    s = (np.sin(2 * np.pi * 55 * t) + .6 * np.sin(2 * np.pi * 82.4 * t) + .3 * np.sin(2 * np.pi * 110.3 * t)) * (.05 + .10 * np.clip(t / end, 0, 1)) * np.clip((t[-1] - t) / 1.2, 0, 1)
    for k, c in enumerate(cuts + [end - .6 + .15 * q for q in range(4)]):
        q = np.clip(t - c, 0, None); s += (t >= c) * np.sin(2 * np.pi * (45 * q + 90 / 22 * (1 - np.exp(-22 * q)))) * np.exp(-6 * q) * (.75 if k < len(cuts) else .45) * np.minimum(q / .002, 1)
    with wave.open(path, "wb") as w: w.setparams((1, 2, rate, 0, "NONE", "")); w.writeframes((np.tanh(s) * .8 * 32767).astype("<i2").tobytes())


def demo(out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import test_game; raw = os.path.join(out, "frames"); test_game.make(raw); fps = test_game.FPS
    say = {"light": "Your lamp is the only day", "red": "Three lands without a sun", "boss": "Something old is awake"}; kinds = {"hook": "play", "leap": "play", "light": "special", "red": "place", "ice": "place", "boss": "foe", "combo": "build"}
    plan = {"fps": fps, "size": [640, 360], "shots": [{"kind": kinds[k], "frames": k, "words": say.get(k, "")} for k in test_game.SHOTS] + [{"kind": "title", "picture": "key.png", "seconds": 3, "words": "QUIET LAMP", "small": "a game that is not there, made to show a trailer"}]}
    json.dump(plan, open(os.path.join(raw, "shots.json"), "w"), indent=1); beat(os.path.join(out, "beat.wav"), timeline(plan, raw), plan)
    bad, sec = cut(plan, raw, out, os.path.join(out, "beat.wav")); film_ = os.path.join(out, "trailer.mp4")
    if shutil.which("ffprobe") and os.path.exists(film_):
        got = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", film_], capture_output=True, text=True).stdout or 0); print(f"the film is {got:.1f} s")
        if abs(got - sec) > .3: bad.append("the film has the wrong length")
    kb, wide = gif(files(os.path.join(raw, "hook"))[8:40], os.path.join(out, "hook.gif"), fps, 440, 900); print(f"GIF {kb:.0f} kB, {wide} px wide"); bad += ["the GIF is too large"] if kb > 900 else []
    worse = dict(plan, shots=[dict(plan["shots"][-1], kind="logo")] + plan["shots"][:-1]); wrong = problems(worse, timeline(worse, raw))[0]; print("a logo first is found:", wrong)
    return bad + ([] if len(wrong) >= 2 else ["the check is blind"])


if __name__ == "__main__":
    a = sys.argv[1:]; o = {a[i]: a[i + 1] for i in range(len(a) - 1) if a[i].startswith("--")}
    if len(a) < 2 or a[0] not in ("demo", "cut", "gif") or (a[0] != "demo" and len(a) < 3): sys.exit(__doc__)
    if a[0] == "demo": sys.exit(1 if demo(a[1]) else 0)
    if a[0] == "cut":
        try: sys.exit(1 if cut(json.load(open(a[1], encoding="utf-8")), os.path.dirname(os.path.abspath(a[1])), a[2], o.get("--sound"))[0] else 0)
        except OSError as e: sys.exit(f"cannot open {e.filename or e}")
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as e: sys.exit(f"{a[1]} is not a whole list of shots ({type(e).__name__}: {e}): see the top of this file, or frames/shots.json of the demo")
    pics = files(a[1])[int(o.get("--from", 0)):int(o["--to"]) if "--to" in o else None]; most = int(o.get("--kb", 3000))
    if len(pics) < 2: sys.exit(f"{a[1]}: fewer than 2 pictures (.png or .jpg) there between --from and --to")
    kb, wide = gif(pics, a[2], int(o.get("--fps", 30)), int(o.get("--wide", 480)), most)
    print(f"{kb:.0f} kB, {wide} px wide" + (": still too large, take fewer pictures" if kb > most else "")); sys.exit(1 if kb > most else 0)
