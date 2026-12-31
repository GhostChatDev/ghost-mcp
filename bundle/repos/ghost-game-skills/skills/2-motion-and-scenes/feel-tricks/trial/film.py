#!/usr/bin/env python3
"""python3 film.py before.json after.json out.mp4 -> 640x720 60 fps BEFORE over AFTER film.
Full run, then half-speed replays of steps 30-130 and 215-260. Needs Pillow and ffmpeg."""
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

CREAM, BLUE, PALE = "#FCFBF7", "#2445F5", "#C9CDF0"
FONT = ImageFont.load_default(size=18)
def draw_side(d, r, y0, label, has_sound, press_dot, slow):
    d.rectangle((0, y0, 640, y0 + 359), fill=CREAM)
    d.rectangle((0, y0 + 300, 640, y0 + 360), fill="black")
    d.rectangle((200, y0 + 250, 330, y0 + 300), fill=PALE)
    if r.get("hp", 0) > 0:
        fx = r.get("fx", 0) + max(-14, min(14, r.get("push", 0) / 10))
        kw = {"fill": "white", "outline": "black", "width": 2} if r.get("flash", 0) > 0 else {"fill": "#555555"}
        d.rectangle((fx - 10, y0 + 268, fx + 10, y0 + 300), **kw)
    x, y = r.get("x", 0), y0 + r.get("y", 0)
    d.rectangle((x - 8, y - 36, x + 8, y), fill=BLUE)
    sw = r.get("swing", -1)
    if (7 <= sw <= 13) if has_sound else (20 <= sw <= 25):
        d.line((x, y - 22, x + 40, y - 22), fill="black", width=5)
    d.text((10, y0 + 8), label, font=FONT, fill="black")
    if press_dot:
        d.ellipse((90, y0 + 12, 106, y0 + 28), fill="red", outline="black")
    if r.get("freeze", 0) > 0:
        d.text((120, y0 + 8), "FREEZE", font=FONT, fill="black")
    if slow:
        d.text((545, y0 + 8), "SLOW", font=FONT, fill="black")


def frames(b, a):
    n = max(len(b), len(a))
    order = list(range(n)) + [i for lo, hi in ((30, 130), (215, 260)) for i in range(lo, hi + 1) for _ in range(2) if i < n]
    sb = any(r.get("sounds", 0) > 0 for r in b)
    sa = any(r.get("sounds", 0) > 0 for r in a)
    dot = 0
    for k, i in enumerate(order):
        slow = k >= n
        rb, ra = b[min(i, len(b) - 1)], a[min(i, len(a) - 1)]
        if rb.get("press") or ra.get("press"):
            dot = 8
        img = Image.new("RGB", (640, 720), CREAM)
        d = ImageDraw.Draw(img)
        draw_side(d, rb, 0, "BEFORE", sb, dot > 0, slow)
        draw_side(d, ra, 360, "AFTER", sa, dot > 0, slow)
        dot = max(0, dot - 1)
        yield img.tobytes()
def main():
    if len(sys.argv) != 4:
        sys.exit("usage: python3 film.py before.json after.json out.mp4")
    b = json.load(open(sys.argv[1]))
    a = json.load(open(sys.argv[2]))
    b = b if isinstance(b, list) else b.get("steps", [])
    a = a if isinstance(a, list) else a.get("steps", [])
    if not b or not a:
        sys.exit("both records must have steps")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "640x720", "-r", "60", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", sys.argv[3]]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for raw in frames(b, a):
        proc.stdin.write(raw)
    proc.stdin.close()
    sys.exit(proc.wait())


if __name__ == "__main__":
    main()
