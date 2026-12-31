#!/usr/bin/env python3
"""Turn spoken text into captions (.srt and .vtt) and check that people can read them in time.
  python3 scripts/captions.py demo  OUT_FOLDER
  python3 scripts/captions.py make  script.txt OUT_FOLDER [--chars 42] [--cps 17] [--wpm 145]
  python3 scripts/captions.py check captions.srt         [--chars 42] [--cps 17]

script.txt has one spoken part per line. Times and the speaker's name are optional:
  [0:01.2 - 0:05.0] Mara: The kettle broke first.
  [0:05.4 - 0:06.4] [glass breaks]
  Tom: No times yet? Then they are guessed from the speed of speech (--wpm).
  # a line that starts like this is a note and is skipped
Python 3.10+ with Pillow. Exit code 1 when something must be mended.
"""
import argparse, html, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

GAP, SHORTEST, LONGEST = 0.08, 1.0, 7.0          # seconds: between two captions, on the screen
WEAK = set("a an the to of in on at by for from with and or but if as is are was were be my your his her its our "
           "their this that i you he she we they no not very".split())    # bad last words of a line
LINE = re.compile(r"^\[\s*([\d:.,]+)\s*(?:-|\u2013|-->)\s*([\d:.,]+)\s*\]\s*(.*)$")
NAME = re.compile(r"^([A-Z][\w .'-]{0,24}):\s+(.+)$")


def seconds(t):
    total = 0.0
    for part in t.replace(",", ".").split(":"):
        total = total * 60 + float(part)
    return total


def stamp(t, mark):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{mark}{ms % 1000:03}"


def weight(word):
    """How long a word takes to say, in letters. Breaks after a comma or a sentence count too."""
    digits = sum(c.isdigit() for c in word)
    return len(word) + 1 + 4 * digits + (9 if word[-1] in ".!?" else 4 if word[-1] in ",;:" else 0)


def read_script(text, wpm):
    parts, now = [], 0.0
    for number, raw in enumerate(text.splitlines(), 1):
        raw = " ".join(re.sub(r"\[pause[^\]]*\]|<break[^>]*>", " ", raw).split())     # marks for the voice only
        if not raw or raw.startswith("#"): continue
        timed, start, end = LINE.match(raw), None, None
        if timed:
            start, end, raw = seconds(timed[1]), seconds(timed[2]), timed[3]
            if end <= start or start < now - 0.001:
                sys.exit(f"Line {number}: ends before it starts, or starts before the line above has ended.")
        named = NAME.match(raw)
        who, words = (named[1], named[2]) if named else ("", raw)
        if start is None:                        # about 6 letters with the space make one word
            start = now + (0.35 if parts else 0.0)
            end = start + max(SHORTEST, sum(weight(w) for w in words.split()) / (wpm * 6 / 60))
        parts.append((start, end, who, words))
        now = end
    return parts


def two_lines(text, chars):
    """One line if it fits, else the nicest place to break. None if it does not fit in two."""
    if len(text) <= chars:
        return [text]
    words, best = text.split(), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if max(len(a), len(b)) > chars:
            continue
        cost = abs(len(a) - len(b)) + (0 if a[-1] in ",.;:!?" else 6)
        cost += 14 if words[i - 1].lower() in WEAK else 0
        if best is None or cost < best[0]:
            best = (cost, [a, b])
    return best and best[1]


def split(words, chars, first=0):
    """Cut a long text into captions. Looks at all cuts and takes the cheapest set."""
    n, best = len(words), [(0, 0)] + [None] * len(words)
    for end in range(1, n + 1):
        for start in range(end - 1, -1, -1):
            text, room = " ".join(words[start:end]), 0 if start else first    # room for the name
            if len(text) + room > 2 * chars:
                break
            if best[start] is None or not two_lines("x" * room + text, chars):
                continue
            last = words[end - 1]
            cost = 12 + (0 if last[-1] in ".!?" else 10 if last[-1] in ",;:" else 26)
            cost += (30 if last.lower() in WEAK else 0) + (18 if len(text) < 14 and n > 3 else 0)
            cost += 40 * sum(w[-1] in ".!?" for w in words[start:end - 1]) * (len(text) > chars)
            cost += best[start][0]
            if best[end] is None or cost < best[end][0]:
                best[end] = (cost, start)
    if best[n] is None:
        sys.exit(f"A word is longer than a line of {chars} letters: {' '.join(words)[:60]}")
    cuts, end = [], n
    while end:
        cuts, end = [words[best[end][1]:end]] + cuts, best[end][1]
    return cuts


def build(parts, chars, cps):
    """Captions as dicts: start, end, who, show (name is shown), lines."""
    several, before, out = len({p[2] for p in parts if p[2]}) > 1, None, []
    for start, end, who, words in parts:
        new = several and who and who != before
        before = who or before
        cuts = split(words.split(), chars, len(who) + 2 if new else 0)
        loads = [sum(weight(w) for w in c) for c in cuts]
        now = start
        for i, cut in enumerate(cuts):
            stop = now + (end - start) * loads[i] / sum(loads)
            text = (f"{who.upper()}: " if new and i == 0 else "") + " ".join(cut)
            out.append(dict(start=now, end=stop, who=who, lines=two_lines(text, chars)))
            now = stop
    for i, c in enumerate(out):                  # use the silence after a caption, keep a small gap
        limit = out[i + 1]["start"] - GAP if i + 1 < len(out) else c["end"] + 1.5
        want = max(c["end"], c["start"] + max(SHORTEST, letters(c) / (cps * 0.92)))
        c["end"] = min(want, limit, c["start"] + LONGEST)
    return out


letters = lambda c: len(" ".join(c["lines"]))


def check(caps, chars, cps):
    bad = []
    for i, c in enumerate(caps, 1):
        long = max(0.001, c["end"] - c["start"])
        say = lambda text: bad.append(f"Caption {i} at {c['start']:.1f} s: {text}")
        if len(c["lines"]) > 2:
            say(f"{len(c['lines'])} lines, at most 2")
        for line in c["lines"]:
            if len(line) > chars:
                say(f"line of {len(line)} letters, at most {chars}: {line}")
        if letters(c) / long > cps:
            say(f"{letters(c) / long:.0f} letters a second, at most {cps:g}. Say it in {int(long * cps)} letters or fewer, or speak slower")
        if long < SHORTEST - 0.21:
            say(f"only {long:.2f} s on the screen, at least 0.8")
        if long > LONGEST + 0.01:
            say(f"{long:.1f} s on the screen, at most {LONGEST:g}: cut it in two")
        if i < len(caps) and c["end"] > caps[i]["start"] + 0.001:
            say("still there when the next one comes")
    return bad


def srt(caps):
    return "\n".join(f"{i}\n{stamp(c['start'], ',')} --> {stamp(c['end'], ',')}\n" + "\n".join(c["lines"]) + "\n"
                     for i, c in enumerate(caps, 1))


def vtt(caps):
    safe = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out = ["WEBVTT\n"]
    for c in caps:
        voice = f"<v {safe(c['who'])}>" if c["who"] else ""
        out.append(f"{stamp(c['start'], '.')} --> {stamp(c['end'], '.')}\n{voice}{safe(chr(10).join(c['lines']))}\n")
    return "\n".join(out)


def read_captions(text):
    caps = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").lstrip("\ufeff")):
        rows = block.strip().split("\n")
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is not None:
            a, b = rows[at].split("-->")
            lines = [html.unescape(re.sub(r"<[^>]+>", "", r)) for r in rows[at + 1:]]
            caps.append(dict(start=seconds(a.strip()), end=seconds(b.split()[0]), who="", lines=lines))
    return caps


def preview(caps, path):
    """The first 9 captions on a dark, a bright and a busy test picture."""
    W, H = 640, 360
    font = ImageFont.load_default(24)            # a font that comes with Pillow
    sheet = Image.new("RGB", (3 * W + 40, (min(9, len(caps)) + 2) // 3 * (H + 10) + 10), "#777")
    for i, c in enumerate(caps[:9]):
        frame = Image.new("RGB", (W, H), ("#16252b", "#eef3f0", "#5f7f86")[i % 3])
        d = ImageDraw.Draw(frame, "RGBA")
        if i % 3 == 2:
            for x in range(-H, W, 34):
                d.line((x, H, x + H, 0), fill="#d9c48b", width=13)
        text = "\n".join(c["lines"])
        box = d.multiline_textbbox((W / 2, H * 0.93), text, font=font, anchor="md", align="center", spacing=7)
        d.rounded_rectangle((box[0] - 12, box[1] - 8, box[2] + 12, box[3] + 9), 5, fill=(0, 0, 0, 200))
        d.multiline_text((W / 2, H * 0.93), text, font=font, anchor="md", align="center", spacing=7, fill="white")
        note = f"{c['start']:.2f} to {c['end']:.2f} s, {letters(c) / (c['end'] - c['start']):.0f} letters a second"
        d.rectangle((0, 0, W, 30), fill=(0, 0, 0, 200))
        d.text((10, 5), note, font=font.font_variant(size=16), fill="#ffe08a")
        sheet.paste(frame, (10 + i % 3 * (W + 10), 10 + i // 3 * (H + 10)))
    sheet.save(path)


def make(text, folder, a):
    caps = build(read_script(text, a.wpm), a.chars, a.cps)
    caps or sys.exit("No spoken lines found.")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "captions.srt").write_text(srt(caps), encoding="utf-8")
    (folder / "captions.vtt").write_text(vtt(caps), encoding="utf-8")
    preview(caps, folder / "captions-preview.png")
    return caps


DEMO = """\
# An invented radio story. Times come from the recording.
[0:00.8 - 0:06.2] Mara: The lighthouse had been empty for eleven years. So who was turning the lamp?
[0:06.8 - 0:08.0] [a door creaks]
[0:08.2 - 0:14.8] Tom: I went up with a torch, a sandwich and absolutely no plan, which is how I do most things.
[0:15.4 - 0:17.2] Mara: And what did you find?
[0:18.1 - 0:19.4] Tom: A gull.
[0:20.0 - 0:27.0] Tom: One very proud gull, sitting on the switch, and forty-one fish bones in a perfect circle.
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("job", choices=["demo", "make", "check"])
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--chars", type=int, default=42, help="letters in a line: 42 wide, 32 for phones held upright")
    p.add_argument("--cps", type=float, default=17, help="letters a second: 17 for all, 20 for quick adults, 13 for children")
    p.add_argument("--wpm", type=float, default=145, help="speed of speech, when a line has no times")
    a = p.parse_args()
    sys.excepthook = lambda kind, e, trace: print("Stopped:", f"not found: {e.filename}" if kind is FileNotFoundError else e, file=sys.stderr)
    if min(a.chars, a.cps, a.wpm) <= 0 or len(a.paths) != (2 if a.job == "make" else 1):
        p.error("make needs script.txt and OUT_FOLDER, demo and check need one path; numbers must be over 0")
    if a.job == "check":
        caps = read_captions(a.paths[0].read_text(encoding="utf-8"))
    elif a.job == "make":
        caps = make(a.paths[0].read_text(encoding="utf-8-sig"), a.paths[1], a)
    else:
        caps = make(DEMO, a.paths[0], a)
        for name in ("captions.srt", "captions.vtt"):        # what was written must read back the same
            back = read_captions((a.paths[0] / name).read_text(encoding="utf-8"))
            if [(b["lines"], round(b["start"], 2)) for b in back] != [(c["lines"], round(c["start"], 2)) for c in caps]:
                sys.exit(f"{name} does not read back the same.")
        fast = [dict(start=0, end=1, who="", lines=["Far too many words for one short second."])]
        assert len(check(fast, 42, 17)) == 1, "The check did not see a caption that is too fast."
    bad = check(caps, a.chars, a.cps) if caps else ["No captions found."]
    print(f"{len(caps)} captions, {caps[-1]['end'] if caps else 0:.1f} s, fastest "
          f"{max((letters(c) / max(0.001, c['end'] - c['start']) for c in caps), default=0):.1f} letters a second")
    print("\n".join(bad) if bad else "All can be read in time.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
