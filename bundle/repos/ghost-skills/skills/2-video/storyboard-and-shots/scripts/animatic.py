#!/usr/bin/env python3
"""Play the storyboard at its true speed before a clip is paid for: each drawing stays as long as its shot.

  python3 animatic.py demo OUT_FOLDER             the example film of storyboard.py
  python3 animatic.py board.json OUT_FOLDER       your own plan
Makes animatic.gif, and animatic.mp4 when ffmpeg is there (put your music or voice under it).
Needs Python 3.10+ and Pillow. No network. Writes only in OUT_FOLDER.
"""
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sketch import INK, PAPER, draw_shot, font  # noqa: E402
from storyboard import DEMO, check, seconds  # noqa: E402

FPS, BIG = 8, 1.36


def ease(t):
    return t * t * (3 - 2 * t)


def window(camera, t, w, h):
    """Which part of the bigger drawing the camera sees at t (0 to 1)."""
    e, room = ease(t), 1 - 1 / BIG
    zoom, x, y = 1 / BIG + room * .5, .5, .5
    if camera == "still":
        zoom = 1.0
    elif camera == "push-in":
        zoom = 1 - room * e
    elif camera == "pull-back":
        zoom = 1 / BIG + room * e
    elif camera in ("pan", "follow", "orbit"):
        x = .2 + .6 * e
    elif camera in ("tilt", "rise"):
        y = .8 - .6 * e
    ww, hh = w * zoom, h * zoom
    left, top = (w - ww) * x, (h - hh) * y
    return left, top, left + ww, top + hh


def frames(board, w):
    a, b = (float(v) for v in board.get("shape", "16:9").split(":"))
    h = round(w * b / a / 2) * 2
    total, before = seconds(board), 0.0
    for n, s in enumerate(board["shots"], 1):
        big = draw_shot(s, round(w * BIG), round(h * BIG), board.get("accent", "#d9482b"), random.Random(n))
        count = max(1, round((before + s["seconds"]) * FPS) - round(before * FPS))
        for i in range(count):
            t = i / max(1, count - 1)
            img = Image.new("RGB", (w, h + 46), PAPER)
            img.paste(big.resize((w, h), Image.BILINEAR, box=window(s["camera"], t, *big.size)), (0, 0))
            d = ImageDraw.Draw(img)
            now = before + i / FPS
            d.rectangle((0, h, w * now / total, h + 5), fill=board.get("accent", "#d9482b"))
            d.text((10, h + 26), f"{n}/{len(board['shots'])}  {now:4.1f} s", font=font(15, "bold"), fill=INK, anchor="lm")
            note = s.get("say") or s.get("words") or s.get("sound", "")
            d.text((w - 10, h + 26), note[: w // 9], font=font(15), fill=(104, 96, 90), anchor="rm")
            yield img
        before += s["seconds"]


def make(board, out, w=560):
    out.mkdir(parents=True, exist_ok=True)
    bad, _ = check(board)
    if bad:
        print("\n".join("MEND  " + line for line in bad))
        return 0
    a, b = board.get("shape", "16:9").split(":")
    pics = list(frames(board, w if float(a) >= float(b) else 320))
    pal = Image.new("RGB", (pics[0].width, pics[0].height * 4))
    for k in range(4):
        pal.paste(pics[len(pics) * k // 4 + len(pics) // 9], (0, k * pics[0].height))
    pal = pal.quantize(96, dither=Image.Dither.NONE)
    small = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in pics]
    small[0].save(out / "animatic.gif", save_all=True, append_images=small[1:], duration=[120, 130] * (len(small) // 2) + [120] * (len(small) % 2), loop=0)
    if shutil.which("ffmpeg"):
        run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{pics[0].width}x{pics[0].height}",
                                "-r", str(FPS), "-i", "-", "-r", "24", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out / "animatic.mp4")], stdin=subprocess.PIPE)
        for p in pics:
            run.stdin.write(p.tobytes())
        run.stdin.close()
        if run.wait():
            print("ffmpeg could not write the mp4, the GIF is there")
    print(f"{len(pics)} pictures, {len(pics) / FPS:g} s: animatic.gif" + (", animatic.mp4" if (out / "animatic.mp4").exists() else ""))
    return len(pics)


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the plan is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film. Is the name right?"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    demo = sys.argv[1] == "demo"
    plan = DEMO if demo else json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    n = make(plan, Path(sys.argv[2]))
    ok = n and abs(n / FPS - seconds(plan)) < 0.2
    if ok:
        with Image.open(Path(sys.argv[2]) / "animatic.gif") as g:         # the GIF must last as long as the plan
            ms = 0
            for i in range(g.n_frames):
                g.seek(i)
                ms += g.info["duration"]
        ok = abs(ms / 1000 - seconds(plan)) < 0.6
    sys.exit(0 if ok else 1)
