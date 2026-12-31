#!/usr/bin/env python3
"""A chart that grows, from a small CSV: bars or lines, with honest axes and the source on screen.

  python3 moving_chart.py demo OUT_FOLDER       makes two charts (bars.csv, line.csv and their films) and checks them
  python3 moving_chart.py my.csv OUT_FOLDER     yours; add --at 2,5.5 to get only these seconds as PNG

The CSV: first column names or years, then one column of numbers for bars, one to three for lines. Lines with # say the rest:
  #kind: bars            or line
  #title: A year on Mars lasts almost two of ours     what the numbers mean, not "Orbital periods"
  #unit: days            behind every number       #what: days for one trip around the Sun    small line under the title
  #source: NASA fact sheet, looked up 2026-12       must be there
  #light: Mars           the one bar or line in the strong colour
  #mark: 365.2 one Earth year                       a line to compare with
  #from: 300             lines only: axis does not start at 0; then the picture says so      #to: 24
  #size: 1080x1350       #seconds: 8
Bars always start at 0 and all grow at the same speed: a bar that is twice as long takes twice the time.
Needs Python 3.10+, Pillow; ffmpeg for mp4. paint.py lies beside it.
"""
import csv
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True          # nothing is written beside the script
from paint import box, ease, film, font, line, mix, wrap

PAGE, INK, SOFT, QUIET, STRONG = "#e6eff0", "#10262e", "#4d6670", "#6b8c98", "#d9401f"


def read(path, kind="bars"):
    info, rows = {"kind": kind, "size": "1080x1350", "seconds": "8", "unit": ""}, []
    try:
        text = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"WRONG: cannot read {path}: {e.strerror if isinstance(e, OSError) else 'save it as CSV UTF-8'}")
    head = next((x for x in text if x.strip() and not x.lstrip('" ').startswith("#")), "")
    cut = ";" if head.count(";") > head.count(",") else ","          # some spreadsheets write 5,5;7 instead of 5.5,7
    for row in csv.reader(text, delimiter=cut):
        text = cut.join(row).strip().rstrip(",;")                     # and leave empty cells at the end
        if text.startswith("#"):
            key, _, value = text[1:].partition(":")
            info[key.strip()] = value.strip()
        elif text:
            rows.append([c.strip() for c in row])
            while len(rows[-1]) > (len(rows[0]) if len(rows) > 1 else 1) and not rows[-1][-1]:
                rows[-1].pop()
    for need in ("title", "source"):
        if not info.get(need):
            sys.exit(f"WRONG: no line \"#{need}: ...\" in {path}")
    if len(rows) < 3 or any(len(r) != len(rows[0]) or len(r) < 2 for r in rows):
        sys.exit(f"WRONG: {path} needs a row with the names of the columns, then at least two rows, each with a name and as many numbers")
    info["head"], info["names"] = rows[0], [r[0] for r in rows[1:]]

    def value(c):
        c = c.replace(" ", "").replace("\u202f", "").replace("\u00a0", "")
        if cut == ";" and "," in c:
            return float(c.replace(".", "").replace(",", "."))
        return float(c.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", c) else c)     # 1,250 is one number
    try:
        info["data"] = [[value(c) for c in r[1:]] for r in rows[1:]]
    except ValueError as e:
        sys.exit(f"WRONG: not a number in {path}: {e}. An empty place is not zero: leave the row out and say so in #what")
    if info["kind"] == "bars" and (min(d[0] for d in info["data"]) < 0 or "from" in info):
        sys.exit("WRONG: bars start at 0 and have no numbers below it; take #kind: line")
    if info["kind"] not in ("bars", "line", "map"):
        sys.exit(f"WRONG: #kind is bars or line, not {info['kind']}")
    if info["kind"] == "bars" and (max(d[0] for d in info["data"]) <= 0 or len(rows[0]) > 2):
        sys.exit("WRONG: bars need one column of numbers, and one of them must be over 0")
    if not re.fullmatch(r"\d{3,4}x\d{3,4}", info["size"]) or not re.fullmatch(r"\d+(\.\d+)?", info["seconds"]) or not 5 <= float(info["seconds"]) <= 60:
        sys.exit("WRONG: write #size: 1080x1350 and #seconds: 8 (5 to 60; the last 2.5 are for reading)")
    info["size"], info["seconds"] = [int(x) // 2 * 2 for x in info["size"].split("x")], float(info["seconds"])
    return info


def number(v, like):
    """Written like the numbers in the file: as many digits after the point, thin space for thousands."""
    digits = max((len(f"{x:.10g}".partition(".")[2]) for x in like), default=0)
    return f"{v:,.{min(digits, 2)}f}".replace(",", "\u202f")


def frame(c, t):
    """Page, title, small line, source. Gives the picture and the room left for the chart."""
    W, H = c["size"]
    k, pad = min(W, H) / 1080, round(min(W, H) * .065)
    im = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(im)
    size = 76 * k
    lines = wrap(c["title"], int((W - 2 * pad) / (size * .56)))
    d.multiline_text((pad, pad), "\n".join(lines), font=font(size), fill=INK, spacing=size * .18)
    y = pad + len(lines) * size * 1.25 + 14 * k
    what = wrap(c.get("what", c["unit"]), int((W - 2 * pad) / (19.5 * k)))
    d.multiline_text((pad, y), "\n".join(what), font=font(38 * k, "text"), fill=SOFT, spacing=10 * k)
    y += 48 * k * (len(what) - 1)
    d.multiline_text((pad, H - pad), "\n".join(wrap("Source: " + c["source"], int((W - 2 * pad) / (15 * k)))), font=font(28 * k, "text"), fill=SOFT, anchor="ld", spacing=8 * k)
    return im, d, k, (pad, y + 100 * k, W - 2 * pad, H - pad - 70 * k - y - 100 * k)


def bars(c, t):
    im, d, k, (x, y, w, h) = frame(c, t)
    data, most = [r[0] for r in c["data"]], max(r[0] for r in c["data"])
    step, big = h / len(data), 54 * k
    room = w - max(d.textlength(number(v, data) + " " + c["unit"], font(big)) - (most - v) / most * w * .8 for v in data) - 24 * k
    now = most * max(0, (t - .7) / (c["seconds"] - 3.2))           # one clock for all bars
    if "mark" in c:
        at, _, name = c["mark"].partition(" ")
        mx, seen = x + float(at) / most * room, ease((now - float(at)) / most * 8)
        if seen > 0:
            for yy in range(round(y - 8 * k), round(y - 8 * k + (h + 8 * k) * seen), round(16 * k)):
                line(im, [(mx, yy), (mx, yy + 7 * k)], 3 * k, SOFT, ends=False)
            d.text((mx + 14 * k, y - 8 * k), name, font=font(32 * k, "text"), fill=mix(PAGE, SOFT, seen), anchor="lm")
    for i, (name, v) in enumerate(zip(c["names"], data)):
        top, tall, strong = y + i * step + 30 * k, min(step * .44, 96 * k), name == c.get("light")
        done, long = now >= v, min(now, v) / most * room
        d.text((x, top + 22 * k), name, font=font(42 * k), fill=INK, anchor="lm")
        colour = STRONG if strong else QUIET
        box(im, x, top + 52 * k, max(8 * k, long), tall, 10 * k, colour)
        box(im, x, top + 52 * k, 8 * k, tall, 0, colour)            # flat at zero, round where the number is
        says, tx = number(min(now, v), data if done else [0]) + " " + c["unit"], x + max(8 * k, long) + 20 * k
        box(im, tx - 8 * k, top + 48 * k, d.textlength(says, font(big)) + 20 * k, tall + 8 * k, 0, PAGE)    # the line to compare with stops beside a number
        d.text((tx, top + 52 * k + tall / 2), says, font=font(big), fill=INK if done else SOFT, anchor="lm")
    return im


def nice_step(span):
    raw = span / 4
    ten = 10 ** math.floor(math.log10(raw))
    return next(m * ten for m in (1, 2, 2.5, 3, 5, 6, 10) if m * ten >= raw - 1e-9)


def lines(c, t):
    im, d, k, (x, y, w, h) = frame(c, t)
    every = [v for r in c["data"] for v in r]
    low, high = float(c.get("from", min(0, min(every)))), float(c.get("to", max(every)))
    if min(every) < low or max(every) > high:
        sys.exit(f"WRONG: numbers from {min(every)} to {max(every)} do not fit the axis {low} to {high}")
    step = nice_step(high - low)
    high = math.ceil(high / step - 1e-9) * step
    left, right, foot = x + 70 * k, x + w - 250 * k, y + h - (70 if low == 0 else 130) * k
    try:
        pos = [float(n) for n in c["names"]]                         # years: true distances
    except ValueError:
        pos = list(range(len(c["names"])))
    px = lambda p: left + (p - pos[0]) / (pos[-1] - pos[0]) * (right - left)
    py = lambda v: foot - (v - low) / (high - low) * (foot - y)
    v = low
    while v <= high + 1e-9:
        d.line((left, py(v), right, py(v)), fill=mix(PAGE, INK, .75 if v == 0 else .14), width=round(3 * k))
        d.text((left - 16 * k, py(v)), number(v, [step]), font=font(32 * k, "text"), fill=SOFT, anchor="rm")
        v += step
    if low != 0:
        d.text((left, foot + 106 * k), f"The axis starts at {number(low, [low])}, not at 0.", font=font(32 * k), fill=INK, anchor="lm")
    skip = math.ceil(len(pos) * 90 * k / (right - left))
    for i, n in enumerate(c["names"]):
        if (len(pos) - 1 - i) % skip == 0:
            d.text((px(pos[i]), foot + 40 * k), n, font=font(32 * k, "text"), fill=SOFT, anchor="mm")
    share = min(1, max(0, (t - .7) / (c["seconds"] - 3.2)))
    here, ends = pos[0] + share * (pos[-1] - pos[0]), []
    for j, name in enumerate(c["head"][1:]):
        vals, colour = [r[j] for r in c["data"]], STRONG if name == c.get("light") or len(c["head"]) == 2 else [QUIET, INK][j % 2]
        pts = [(px(p), py(v)) for p, v in zip(pos, vals) if p <= here]
        i = min(len(pos) - 2, max(0, sum(p <= here for p in pos) - 1))
        v = vals[i] + (vals[i + 1] - vals[i]) * (here - pos[i]) / (pos[i + 1] - pos[i])
        pts.append((px(here), py(v)))
        line(im, pts, (12 if colour == STRONG else 8) * k, colour)
        line(im, [pts[-1]], 30 * k, colour)
        ends.append([pts[-1][1], name, vals[-1], vals])
        top = vals.index(max(vals))
        if colour == STRONG and px(here) > px(pos[top]) + 80 * k and 0 < top < len(pos) - 1:
            line(im, [(px(pos[top]), py(vals[top]))], 22 * k, colour)
            d.text((px(pos[top]), py(vals[top]) - 40 * k), number(vals[top], vals), font=font(44 * k), fill=INK, anchor="mm", stroke_width=round(8 * k), stroke_fill=PAGE)
    ends.sort()
    for a, b in zip(ends, ends[1:]):                                  # names never lie on each other
        b[0] = max(b[0], a[0] + 96 * k)
    for yy, name, v, vals in ends:
        d.text((px(here) + 30 * k, yy - 20 * k), name, font=font(34 * k), fill=SOFT, anchor="lm", stroke_width=round(8 * k), stroke_fill=PAGE)
        if share == 1:                                                # on the way the point lies between two measured numbers: no number then
            d.text((px(here) + 30 * k, yy + 24 * k), f"{number(v, vals)} {c['unit']}", font=font(48 * k), fill=INK, anchor="lm", stroke_width=round(8 * k), stroke_fill=PAGE)
    return im


def daylight(degrees, month):
    """Hours from sunrise to sunset on day 21 of the month; the sun's edge and the bending of light counted in."""
    day = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][month] + 21
    lat, sun = math.radians(degrees), math.radians(-23.44) * math.cos(2 * math.pi / 365 * (day + 10))
    return 24 / math.pi * math.acos((math.sin(math.radians(-.833)) - math.sin(lat) * math.sin(sun)) / (math.cos(lat) * math.cos(sun)))


def demo(out):
    (out / "bars.csv").write_text("#kind: bars\n#title: A year on Mars lasts almost two of ours\n#what: Earth days for one trip around the Sun\n#unit: days\n"
        "#source: NASA Planetary Fact Sheet\n#light: Mars\n#mark: 365.2 one Earth year\nplanet,days\nMercury,88.0\nVenus,224.7\nEarth,365.2\nMars,687.0\n", encoding="utf-8")
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    rows = "".join(f"{m},{daylight(60, i):.1f},{daylight(0, i):.1f}\n" for i, m in enumerate(months))
    (out / "line.csv").write_text("#kind: line\n#title: At 60° north, a winter day is six hours long\n#what: Hours from sunrise to sunset, on the 21st of each month\n#unit: h\n#to: 24\n"
        "#source: own sum from the tilt of the Earth, 23.44°\n#light: 60° north\nmonth,60° north,Equator\n" + rows, encoding="utf-8")
    c = read(out / "bars.csv")                                        # is the picture true? Measure the bars in it.
    im = bars(c, c["seconds"])
    long = []
    for i in range(4):
        _, _, k, (x, y, w, h) = frame(c, 0)
        row = int(y + i * h / 4 + 30 * k + 52 * k + 20 * k)
        want = mix(STRONG if i == 3 else QUIET, INK, 0)
        long.append(sum(im.getpixel((xx, row)) == want for xx in range(im.width)))
    for got, (v,) in zip(long, c["data"]):
        if abs(got / long[3] - v / 687) > .01:
            sys.exit(f"WRONG: bar lengths {long} do not fit the numbers")
    return ["bars.csv", "line.csv"]


def main():
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for f in [out / n for n in demo(out)] if sys.argv[1] == "demo" else [Path(sys.argv[1])]:
        c = read(f)
        picture = lambda t: (bars if c["kind"] == "bars" else lines)(c, t)
        if len(sys.argv) == 5:
            for t in map(float, sys.argv[4].split(",")):
                picture(t).save(out / f"{f.stem}-at-{t:.2f}.png")
            continue
        end = c["seconds"] - 2                                        # all has arrived: the last two seconds are for reading
        print("GOOD:", film(picture, c["seconds"], 30, out, f.stem, still=lambda t: t > end), "and", out / f"{f.stem}-sheet.png")


if __name__ == "__main__":
    main()
