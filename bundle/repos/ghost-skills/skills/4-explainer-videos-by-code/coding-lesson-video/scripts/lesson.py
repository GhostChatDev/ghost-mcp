#!/usr/bin/env python3
"""Make a short video that teaches one thing about code, from a JSON of steps.

  python3 lesson.py demo OUT_FOLDER                 a whole 17 second lesson for the phone, then checks it
  python3 lesson.py my-lesson.json OUT_FOLDER       your lesson
  python3 lesson.py my-lesson.json OUT_FOLDER --at 3,8.5    only these seconds as PNG, to look at while you write

Needs Python 3.10+ and Pillow; ffmpeg for lesson.mp4 (without it: lesson.gif). Makes also
lesson-sheet.png (12 pictures of it) and demo.json.
What the lesson shows as result is not believed: the code of each step is RUN here (python, or js with node), and the
results must be the same. So write only code that may run. --no-run leaves that out, for languages that are not here.
"""
import json
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True          # nothing is written beside the script
from highlight import CARD, COLOUR, INK, tokens
from paint import PLAIN, box, corners, ease, film, font, line as stroke, mix
from run_code import prints, values

DEMO = {"size": [1080, 1920], "fps": 30, "seconds": 17, "language": "python", "steps": [
    {"say": "Three prices.\nWhat do they cost together?", "type": ["prices = [4, 7, 5]", "total = 0", "for p in prices:", "    total = p", "print(total)"]},
    {"say": "It runs. No error.\nBut the answer is wrong.", "run": "5", "good": False, "note": "should be 16", "hold": 2.4},
    {"say": "Watch the box total.\nIt forgets every time.", "watch": 4, "names": ["p", "total"], "each": 0.8},
    {"say": "One sign mends it:\n+= adds on top.", "change": 4, "to": "    total += p", "hold": 1.5},
    {"say": "Now the box remembers.", "watch": 4, "names": ["p", "total"], "each": 0.6},
    {"say": "4 + 7 + 5 = 16", "run": "16", "good": True, "hold": 1.5}]}

PAGE = {"calm": "#4a3fd1", "bad": "#c92a52", "good": "#0b7f62"}     # the whole page tells how it stands
DIM, YELLOW, PAPER = "#8a82b3", "#ffd23f", "#fffdf5"
SPEED, REST = 22, 0.2          # letters a second while typing, seconds of rest after each line


def plan(lesson, really):
    """Steps -> beats: what is on the picture from t0 on. The picture at time t needs only its beat."""
    beats, t, lang = [], 0.0, lesson.get("language", "python")
    s = {"lines": [], "say": "", "out": None, "tone": "calm", "values": None, "mark": None}

    def beat(long, **more):
        nonlocal t
        beats.append({**s, "lines": list(s["lines"]), "t0": t, "long": long, "kind": "hold", "was": beats[-1]["tone"] if beats else "calm", **more})
        t += long
    for n, step in enumerate(lesson["steps"], 1):
        since = t
        for key in ("change", "watch", "mark"):
            if key in step and step[key] not in range(1, len(s["lines"]) + 1):
                sys.exit(f"WRONG: step {n}: \"{key}\" names line {step[key]}, there are {len(s['lines'])} lines")
        if "change" in step and "to" not in step or "watch" in step and "names" not in step:
            sys.exit(f"WRONG: step {n}: \"change\" needs \"to\", \"watch\" needs \"names\"")
        s["say"], s["mark"] = step.get("say", s["say"]), step.get("mark")
        code = "\n".join(s["lines"])
        if "type" in step:
            for line in step["type"]:
                s["lines"].append("")
                beat(len(line.strip()) / step.get("speed", SPEED) + REST, kind="type", line=len(s["lines"]) - 1, text=line)
                s["lines"][-1] = line
        elif "change" in step:
            i, new = step["change"] - 1, step["to"]
            old = s["lines"][i]
            a = next((k for k, (x, y) in enumerate(zip(old, new)) if x != y), min(len(old), len(new)))
            b = next((k for k, (x, y) in enumerate(zip(old[a:][::-1], new[a:][::-1])) if x != y), min(len(old), len(new)) - a)
            letter = lambda c: c.isalnum() or c == "_"
            while a and letter(old[a - 1]) and any(map(letter, old[a:a + 1] + new[a:a + 1])):     # whole words, not half ones
                a -= 1
            while b and letter(old[-b]) and any(map(letter, old[a:len(old) - b][-1:] + new[a:len(new) - b][-1:])):
                b -= 1
            s.update(out=None, tone="calm", values=None, mark=step["change"])
            beat(.9 + (len(new) - a - b) / 12, kind="change", line=i, head=old[:a], gone=old[a:len(old) - b], text=new[a:len(new) - b], tail=old[len(old) - b:])
            s["lines"][i] = new
            s["fresh"] = (i, a, len(new) - b)
        elif "watch" in step:
            rows = values(code, step["watch"], step["names"]) if really and lang == "python" else step.get("values")
            if not rows:
                sys.exit(f"WRONG: step {n}: line {step['watch']} never runs, or give \"values\" by hand")
            s.update(mark=step["watch"], out=None, tone="calm")
            for k, row in enumerate(rows):
                s["values"] = list(zip(step["names"], row, [k == 0 or v != rows[k - 1][j] for j, v in enumerate(row)]))
                beat(step.get("each", .8), kind="watch")
        elif "run" in step:
            step = {**step, "run": str(step["run"])}
            if really and (got := prints(lang, code)) != step["run"]:
                sys.exit(f"WRONG: step {n} shows {step['run']!r}, but the code gives {got!r}")
            s.update(out=(step["run"], step.get("good", True), step.get("note", "")), tone="good" if step.get("good", True) else "bad")
            beat(.35, kind="run")
        elif s["out"] and "mark" in step:
            s["tone"] = "calm"                                        # while we look for the reason, the page is quiet again
        if step.get("hold", 0) or "say" in step and len(step) == 1:
            beat(step.get("hold", 1.5))
        if "change" not in step:
            s.pop("fresh", None)
        if n < len(lesson["steps"]) and (need := .3 * len(step.get("say", "").split())) > t - since + .01:
            print(f"LOOK: step {n} stands {t - since:.1f} s, reading \"{step['say'][:30].splitlines()[0]}...\" needs {need:.1f}: more \"hold\" or fewer words")
    if want := lesson.get("seconds"):
        if t > want + .01:
            sys.exit(f"WRONG: the steps need {t:.1f} s, the lesson may have {want} s: fewer letters or steps")
        beats[-1]["long"] += want - t
        t = want
    return beats, t


def layout(lesson):
    W, H = lesson["size"]
    rows = [l for s in lesson["steps"] for l in s.get("type", []) + ([s["to"]] if "to" in s else [])]
    count, longest, tall, k = sum(len(s.get("type", [])) for s in lesson["steps"]), max(map(len, rows)), H > W, min(W, H) / 1080
    pad = round(56 * k)
    cw = W - 2 * pad if tall else round(W * .58)
    room = H * (.74 if tall else .8) - (420 * k if tall else 190 * k)          # what the code card may take
    size = int(min((cw - pad * 2.1) / (longest * .6 + .9), room / (count * 1.45 + .8), 84 * k))
    step = round(min(size * 1.85, (room - pad * 1.5) / count))
    ch = round(count * step + pad * 1.5)
    below = 370 * k if tall else 0
    top = round(H * (.46 if tall else .54) - (ch + below) / 2 + 80 * k)          # code and result in the middle of what a phone app leaves free
    if size < 40 * k:
        print(f"LOOK: letters are only {size} px high in {W}x{H}: under {40 * k:.0f} a phone shows them too small. Shorter lines ({longest} letters) or fewer ({count}).")
    for say in (x for s in lesson["steps"] for x in s.get("say", "").split("\n")):
        if font(66 * k).getlength(say) > W - 2 * pad:
            print(f"LOOK: \"{say}\" is too long for one line, break it with \\n")
    side = (pad, top + ch + pad // 2, W - 2 * pad) if tall else (pad + cw + pad // 2, top, W - cw - pad * 5 // 2)
    return dict(W=W, H=H, k=k, pad=pad, card=(pad, top, cw, ch), size=size, step=step, side=side)


def draw(b, t, L):
    k, pad, (cx, cy, cw, ch), size = L["k"], L["pad"], L["card"], L["size"]
    u, mono = t - b["t0"], font(size, "mono")
    page = mix(PAGE[b["was"]], PAGE[b["tone"]], ease(u / .3))
    im = Image.new("RGB", (L["W"], L["H"]), page)
    d = ImageDraw.Draw(im)
    d.multiline_text((pad, cy - round(40 * k)), b["say"], font=font(round(66 * k)), fill="#ffffff", anchor="ld", spacing=round(16 * k))
    box(im, cx, cy, cw, ch, round(36 * k), CARD)
    adv, x0 = mono.getlength("m"), cx + pad * .7 + size * .9
    row = lambda i: cy + pad * .75 + i * L["step"]
    if b["mark"]:
        y = row(b["mark"] - 1)
        box(im, cx + pad // 4, y, cw - pad // 2, L["step"], round(16 * k), "#3b3266")
        box(im, cx + pad // 4, y, round(12 * k), L["step"], round(6 * k), YELLOW)
    for i, line in enumerate(b["lines"]):
        mid, mine = row(i) + L["step"] / 2, b.get("line") == i
        quiet = b["mark"] and b["mark"] != i + 1
        d.text((cx + pad * .7, mid), str(i + 1), font=font(round(size * .5), "mono"), fill=DIM, anchor="lm")
        cursor = None
        if b["kind"] == "type" and mine:
            bare = b["text"].lstrip()
            n = int(u / max(.01, b["long"] - REST) * len(bare)) if u < b["long"] - REST else len(bare)
            line = b["text"][:len(b["text"]) - len(bare) + n]
            cursor = len(line)
        elif b["kind"] == "change" and mine:                       # red, gone, green
            n = max(0, min(len(b["text"]), int((u - .6) * 12) + 1)) if u > .6 else 0
            gone = b["gone"] if u < .5 else ""
            a = len(b["head"])
            if gone:
                box(im, x0 + a * adv, mid - size * .62, len(gone) * adv, size * 1.24, 10, "#c92a52")
            elif n:
                box(im, x0 + a * adv, mid - size * .62, n * adv, size * 1.24, 10, "#0b7f62")
            line, cursor = b["head"] + gone + b["text"][:n] + b["tail"], a + len(gone) + n
        elif b.get("fresh", (-1,))[0] == i:
            _, a, e = b["fresh"]
            box(im, x0 + a * adv, mid - size * .62, (e - a) * adv, size * 1.24, 10, "#0b7f62")
        x = 0
        for word, colour in tokens(line):
            d.text((x0 + x * adv, mid), word, font=mono, fill=mix(colour, CARD, .6) if quiet else colour, anchor="lm", features=PLAIN)
            x += len(word)
        if cursor is not None:
            d.rectangle((x0 + cursor * adv + 2, mid - size * .55, x0 + cursor * adv + 2 + size * .12, mid + size * .55), fill=YELLOW)
    sx, sy, sw = L["side"]
    if b["values"] and not b["out"]:                               # boxes that hold the values
        gap, n = pad // 2, len(b["values"])
        w, h = (sw - gap * (n - 1)) // n, round(290 * k)
        for j, (name, value, changed) in enumerate(b["values"]):
            hot = min(1, max(0, (.34 - u) / .1)) if changed and b["kind"] == "watch" else 0
            lift, x = round(8 * k * hot), sx + j * (w + gap)
            box(im, x, sy - lift, w, h, round(30 * k), mix(CARD, YELLOW, round(hot)))
            d.text((x + w / 2, sy + 52 * k - lift), name, font=font(46 * k, "mono"), fill=mix(COLOUR["comment"], CARD, round(hot)), anchor="mm")
            big = min(round(150 * k), int(w * .86 / (.6 * len(value))))
            d.text((x + w / 2, sy + 176 * k - lift), value, font=font(big, "mono"), fill=mix(INK, CARD, round(hot)), anchor="mm")
    if b["out"]:                                                   # a slip of paper with what the program printed
        text, good, note = b["out"]
        for big in range(round(150 * k), round(24 * k), -2):      # as large as it can be in four lines
            fit = int((sw - pad * 2 - 130 * k) / (.6 * big))
            lines = [w for x in text.split("\n") for w in textwrap.wrap(x, fit, break_long_words=False) or [""]]
            if len(lines) <= max(4, text.count("\n") + 1) and max(map(len, lines)) <= fit and big * 1.25 * len(lines) < L["H"] * .3:
                break
        full = round(big * 1.25 * len(lines) + (170 if note else 110) * k)
        h = round(full * (ease(u / .3) if b["kind"] == "run" else 1))
        slip = Image.new("RGB", (sw, full), PAPER)
        s = ImageDraw.Draw(slip)
        s.text((pad * .8, 48 * k), "it prints", font=font(round(38 * k)), fill="#6a6480", anchor="lm")
        s.multiline_text((pad * .8, 78 * k), "\n".join(lines), font=font(big, "mono"), fill=CARD, spacing=big * .2)
        if note:
            s.text((pad * .8, full - 48 * k), note, font=font(round(46 * k)), fill=PAGE["good" if good else "bad"], anchor="lm")
        r, mx, my, c = 46 * k, sw - pad * .8 - 60 * k, full / 2, PAGE["good" if good else "bad"]
        for path in ([[(-1, 0), (-.3, .8), (1, -.8)]] if good else [[(-.9, -.9), (.9, .9)], [(.9, -.9), (-.9, .9)]]):
            stroke(slip, [(mx + x * r, my + y * r) for x, y in path], 20 * k, c)
        if h > 2:
            im.paste(slip.crop((0, full - h, sw, full)), (sx, sy), corners(sw, h, 20 * k))
    return im


def main():
    args = [a for a in sys.argv[1:] if a != "--no-run"]
    if len(args) not in (2, 4):
        sys.exit(__doc__)
    out = Path(args[1])
    out.mkdir(parents=True, exist_ok=True)
    try:
        lesson = DEMO if args[0] == "demo" else json.loads(Path(args[0]).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        sys.exit(f"WRONG: cannot read {args[0]}: {e.strerror if isinstance(e, OSError) else 'no proper JSON, ' + str(e)}")
    lesson = {"size": [1080, 1920], **lesson} if isinstance(lesson, dict) else {}
    if not lesson.get("steps") or not lesson["steps"][0].get("type"):
        sys.exit("WRONG: the lesson needs \"steps\", and the first one needs \"type\": a list of lines of code")
    if args[0] == "demo":
        (out / "demo.json").write_text(json.dumps(DEMO, indent=1), encoding="utf-8")
    beats, seconds = plan(lesson, "--no-run" not in sys.argv)
    L, fps = layout(lesson), lesson.get("fps", 30)
    now = lambda t: next(b for b in reversed(beats) if b["t0"] <= t + 1e-6)
    at = lambda t: draw(now(t), t, L)
    still = lambda t: t - now(t)["t0"] > .6 and now(t)["kind"] not in ("type", "change")
    if len(args) == 4:
        return [at(float(t)).save(out / f"at-{float(t):.2f}.png") for t in args[3].split(",")]
    film_path = film(at, seconds, fps, out, "lesson", still)
    print(f"GOOD: {film_path}  {L['W']}x{L['H']}, {seconds:.1f} s, letters {L['size']} px. Look at {out / 'lesson-sheet.png'}")


if __name__ == "__main__":
    main()
