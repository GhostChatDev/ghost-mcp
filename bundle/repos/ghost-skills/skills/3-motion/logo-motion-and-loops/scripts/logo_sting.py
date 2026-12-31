#!/usr/bin/env python3
"""A logo that arrives in 3.4 seconds: a hanging lamp swings over the name and leaves every letter lit.

  python3 logo_sting.py demo OUT_FOLDER            the invented shop "wickmoor": GIF, last picture, sheet, checks (MP4 if ffmpeg is there)
  python3 logo_sting.py make OUT_FOLDER "your name" "small line" [FONT.ttf]

The motion comes from what the shop does (it mends lamps). For another shop change lamp() and the swing, not only the word.
The last second is the plain, finished logo: film and page can stop there. Needs Python 3.10, numpy, Pillow. No network.
"""
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, STEP, LENGTH = 800, 450, 40, 3400          # pixels, and ms: one picture, the whole length
NIGHT, LIT, GLOW = np.array([17, 34, 38], np.float32), (255, 238, 208), np.array([255, 184, 92], np.float32)
HOOK, CORD = (W / 2, -70), 190                   # where the cord hangs (above the picture) and how long it is
ON, GO = 160, 320                                # ms: the light clicks on, the lamp is let go
SWING, FADE = 1240, 1300                         # ms: one swing there and back, and how fast it calms down
DONE = 2300                                      # ms: from here on nothing moves

def part(t, start, ms):
    return min(1.0, max(0.0, (t - start) / ms))

def soft(k):
    return k * k * (3 - 2 * k)

def angle(t):
    """The swing of the lamp in radians, plus to the right. Like a real lamp: less each time, then still."""
    if t < GO:
        return -0.98
    a = -0.98 * math.cos(2 * math.pi * (t - GO) / SWING) * math.exp(-(t - GO) / FADE)
    return a * (1 - soft(part(t, DONE - 700, 700)))

def lamp_at(t):
    a = angle(t)
    return HOOK[0] + CORD * math.sin(a), HOOK[1] + CORD * math.cos(a), a

class Logo:
    def __init__(self, name="wickmoor", small="lamps, mended", font=None):
        self.name = name
        f = lambda px: ImageFont.truetype(font, px * 2) if font else ImageFont.load_default(px * 2)
        gap, size = 9, 92
        while True:                              # as big as fits into 76 percent of the width
            big = f(size)
            wide = [big.getlength(c) / 2 + gap for c in name]
            if sum(wide) - gap <= W * 0.76 or size < 20:
                break
            size -= 2
        x, self.letters, self.centre = (W - sum(wide) + gap) / 2, [], []
        for c, w in zip(name, wide):
            m = Image.new("L", (W * 2, H * 2))
            ImageDraw.Draw(m).text((x * 2, 300 * 2), c, font=big, fill=255, anchor="ls", stroke_width=0 if font else 3)
            here = slice(150, 380), slice(max(0, int(x) - 20), min(W, int(x + w) + 20))      # only this piece is worked on
            self.letters.append((here, np.asarray(m.resize((W, H), Image.LANCZOS), float)[here] / 255))
            self.centre.append(x + (w - gap) / 2)
            x += w
        m = Image.new("L", (W * 2, H * 2))
        ImageDraw.Draw(m).text((W, 360 * 2), small, font=f(24), fill=255, anchor="ms")
        self.small = np.asarray(m.resize((W, H), Image.LANCZOS), float) / 255
        self.lit = [self.when(c) for c in self.centre]
        self.yy, self.xx = np.mgrid[0:H:2, 0:W:2].astype(np.float32)      # light is soft: half as fine is enough

    def when(self, cx):
        """The first moment the middle of the beam stands on this letter, or as near as the first swing brings it."""
        first = range(GO, GO + SWING // 2 + 1, 5)
        reach = [lamp_at(t)[0] + math.tan(lamp_at(t)[2]) * (270 - lamp_at(t)[1]) for t in first]
        return next(t for t, r in zip(first, reach) if r >= min(cx, max(reach)))

    def draw(self, t):
        x, y, a = lamp_at(t)
        on = soft(part(t, ON, 60)) if t < ON + 60 else 1.0
        dx, dy = self.xx - x, self.yy - y
        along, across = dx * math.sin(a) + dy * math.cos(a), dx * math.cos(a) - dy * math.sin(a)
        wide = 40 + np.maximum(along, 0) * (0.62 + 0.5 * soft(part(t, DONE - 700, 700)))      # the beam opens when the lamp comes to rest
        beam = np.clip(1.25 - np.abs(across) / wide, 0, 1) ** 1.3 * (along > 8) * np.exp(-np.maximum(along, 0) / 330)
        beam = np.asarray(Image.fromarray((np.clip(beam, 0, 1) * on).astype(np.float32)).resize((W, H), Image.BICUBIC))
        im = NIGHT + (GLOW - NIGHT) * (beam * 0.42)[..., None]
        for (here, mask), t0 in zip(self.letters, self.lit):
            k = soft(part(t, t0 - 40, 120))
            hot = k * (1 - part(t, t0 + 80, 500))                                             # bright when the beam is on it, then calm
            colour = np.array(LIT) * k + (NIGHT + 12) * (1 - k)
            im[here] += (colour + hot * np.array([0, 14, 40]) - im[here]) * (mask * min(1, 0.25 * on + k))[..., None]
        im += (np.array(LIT) * 0.86 - im) * (self.small * soft(part(t, DONE - 650, 400)))[..., None]
        out = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
        left = int(min(x, HOOK[0])) - 70                                     # the lamp is drawn three times as big in its own piece
        piece = out.crop((left, 0, left + 340, 180)).resize((1020, 540), Image.BICUBIC)
        self.lamp(ImageDraw.Draw(piece), x - left, y, a, on)
        out.paste(piece.resize((340, 180), Image.LANCZOS), (left, 0))
        return out

    def lamp(self, d, x, y, a, on):
        """Cord, brass cap, shade and bulb. All points turn with the swing."""
        put = lambda pts: [((x + p * math.cos(a) + q * math.sin(a)) * 3, (y - p * math.sin(a) + q * math.cos(a)) * 3) for p, q in pts]
        hook = x - CORD * math.sin(a), HOOK[1]
        d.line([(hook[0] * 3, hook[1] * 3), *put([(0, -34)])], fill=(96, 116, 116), width=7)
        bulb = put([(0, 7)])[0]
        c = tuple(int(v) for v in np.array([90, 96, 92]) * (1 - on) + np.array([255, 244, 214]) * on)
        d.ellipse([bulb[0] - 37, bulb[1] - 37, bulb[0] + 37, bulb[1] + 37], fill=c)
        dome = [(-46 * math.cos(u), 6 - 36 * math.sin(u)) for u in np.linspace(0, math.pi, 40)]
        d.polygon(put(dome), fill=(226, 120, 66))
        d.polygon(put([p for p in dome if p[0] > 14] + [(14, 6)]), fill=(196, 92, 52))
        d.polygon(put([(-9, -42), (9, -42), (11, -28), (-11, -28)]), fill=(236, 196, 120))

def save(frames, out):
    # GIF: 640 wide, one set of colours for all pictures, and a fixed fine grain, so that the soft light shows no rings
    small = [f.resize((640, 360), Image.LANCZOS) for f in frames]
    tile = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 15 - 0.5
    grain = np.tile(tile, (90, 160))[..., None] * 5
    rough = [Image.fromarray(np.clip(np.asarray(f) + grain, 0, 255).astype(np.uint8)) for f in small]
    shade = frames[-1].crop((W // 2 - 60, 60, W // 2 + 60, 150)).resize((640, 360))        # counts extra, so the lamp keeps its colours
    pal = Image.fromarray(np.vstack([np.asarray(f) for f in (small[6], small[20], small[-1], shade)])).quantize(128, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in rough]
    q[0].save(out / "logo.gif", save_all=True, append_images=q[1:], duration=STEP, optimize=False)      # no loop word: plays once and stays
    frames[-1].save(out / "logo-last.png")
    sheet = Image.new("RGB", (4 * 406, 4 * 231), "white")
    for i in range(16):
        sheet.paste(frames[min(len(frames) - 1, 3 + i * 4)].resize((400, 225), Image.LANCZOS), (i % 4 * 406, i // 4 * 231))
    sheet.save(out / "logo-sheet.png")
    if shutil.which("ffmpeg"):
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(1000 / STEP), "-i", "-",
                              "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / "logo.mp4")], stdin=subprocess.PIPE)
        p.communicate(b"".join(f.tobytes() for f in frames))

def check(logo, frames, out):
    good = True
    def say(ok, words):
        nonlocal good
        good &= bool(ok)
        print("ok   " if ok else "WRONG", words)
    with Image.open(out / "logo.gif") as g:
        ms = 0
        for i in range(g.n_frames):
            g.seek(i)
            ms += g.info["duration"]
        say(2000 <= ms <= 4000 and "loop" not in g.info, f"{ms} ms long, plays once")
    a = [np.asarray(f, float) for f in frames]
    still = 1 + max(i for i, b in enumerate(a) if np.abs(b - a[-1]).max() >= 3)
    say((len(a) - still) * STEP >= 1000, f"the finished logo stands for {(len(a) - still) * STEP} ms")
    say(logo.lit == sorted(logo.lit), "letters light up in reading order: " + " ".join(str(t) for t in logo.lit))
    dark = min(a[-1][here][m > 0.95].mean() for here, m in logo.letters if m.max() > 0.95)
    say(dark > 215, f"every letter is bright at the end (darkest {dark:.0f} of 255)")
    light = [f.mean() for f in a]
    turns = np.diff(np.sign([v for v in np.diff(light) if abs(v) > 2]))
    say(np.count_nonzero(turns) <= 6, "no flashing: the light goes up and down fewer than 3 times")
    say((out / "logo.gif").stat().st_size < 2_000_000, f"logo.gif has {(out / 'logo.gif').stat().st_size // 1024} KB")
    return good

def main(a):
    if len(a) < 2 or a[0] not in ("demo", "make") or (a[0] == "make" and len(a) < 4):
        print(__doc__)
        return 2
    if a[0] == "make" and not a[2].strip():
        sys.exit("Stopped: the name is empty")
    if len(a) > 4 and not Path(a[4]).is_file():
        sys.exit(f"Stopped: no font file at {a[4]}. Leave it out for the built-in letters")
    out = Path(a[1])
    out.mkdir(parents=True, exist_ok=True)
    logo = Logo(*a[2:5]) if a[0] == "make" else Logo()
    frames = [logo.draw(t) for t in range(0, DONE + STEP, STEP)]
    frames += [frames[-1]] * (LENGTH // STEP - len(frames))
    save(frames, out)
    return 0 if check(logo, frames, out) else 1

def plain(kind, e, trace):
    """A wrong file or number gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", f"not found: {e.filename}" if kind is FileNotFoundError else e, file=sys.stderr)

if __name__ == "__main__":
    sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
