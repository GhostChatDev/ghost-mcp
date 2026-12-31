#!/usr/bin/env python3
"""A talk or a story for listening: checks the words, then lays voices, sounds and music together.

  python3 make_episode.py demo OUT                    a 50 second episode with two stand-in voices, checks itself
  python3 make_episode.py plan script.txt OUT         before any voice is made: length, shares, dull spots; OUT/lines/001-MARA.txt ...
  python3 make_episode.py join script.txt VOICES OUT  VOICES holds 001.wav, 002.wav ... (one for each spoken line) and your own
                                                      sounds, theme.wav too; what is missing there is made by episode_sounds.py

script.txt:   title: The Clock That Is Wrong on Purpose
              [music]                      the theme alone for a moment, then under the next words
              # Five minutes               a new part: becomes a chapter
              MARA: Spoken words.          TOM+: cuts in, a little over the end of the line before
              [pause 1.2]  [sound: bell]   waits, or plays between two lines
              [under: tick 8]              plays 8 seconds quietly beneath the next lines
OUT gets episode.wav (and .mp3 with ffmpeg), notes.md with chapters, timeline.png. Needs Python 3.10, numpy, Pillow.
"""
import os, re, shutil, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True          # nothing is written beside the script
from episode_sounds import MADE, SR, load, save, voice

DEMO = """title: The Clock That Is Wrong on Purpose
[music]
# Five minutes
MARA: The station clock in Lower Wick is five minutes fast. Everybody knows. Nobody mends it.
TOM: Hang on. They know?
MARA: Tom, there is a man with a ladder. Every Monday he climbs up, and sets it wrong again.
TOM+: He sets it wrong?
MARA: Five minutes. To the second.
# The man with the ladder
[under: tick 9]
TOM: Okay, let me guess. So that people catch their train.
MARA: That is what I thought. I asked him. He said, trains have nothing to do with it.
[pause 0.7]
MARA: In nineteen sixty-one, his mother missed a goodbye. By four minutes.
[sound: bell]
TOM: And so the whole town is early.
MARA: The whole town is early. This place is made up, by the way. And so are our voices.
[music]
"""
K_SHELF, K_LOW = (1681.97, 3.99984, .7071752), (38.135, None, .5003270)


def read(text):
    """The script as a list of (kind, a, b)."""
    title, out = "Without a title", []
    for no, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line: continue
        m = re.match(r"\[(\w+)\s*:?\s*([\w-]*\.?\w*)\s*([\d.]*)\]$", line)
        if line.lower().startswith("title:"): title = line[6:].strip()
        elif line.startswith("#"): out.append(("part", line.lstrip("# "), None))
        elif m and m[1] == "pause" and m[2] and not re.fullmatch(r"\d+(\.\d+)?", m[2]): sys.exit(f"line {no}: a pause needs seconds, for example [pause 1.2]")
        elif m and m[1] in ("music", "pause", "sound", "under"): out.append((m[1], float(m[2] or .8) if m[1] == "pause" else m[2], float(m[3]) if m[3] else None))
        elif (m := re.match(r"([A-Z][\w .'-]{0,24}?)(\+?):\s+(.+)$", line)): out.append(("say", m[1], (m[3], bool(m[2]))))
        else: sys.exit(f"line {no} is not understood: {line}")
    return title, out


def plan(title, items, out):
    """What can be known before a voice is made. Returns the list of things to mend."""
    say = [(i[1], *i[2]) for i in items if i[0] == "say"]
    if not say: sys.exit("nobody says anything")
    count = lambda t: len(re.findall(r"[\w']+", t))
    who = {w: sum(count(t) for n, t, _ in say if n == w) for w in dict.fromkeys(n for n, _, _ in say)}
    total = sum(who.values())
    print(f"{title}: {total} words, about {total / 145 + len(say) * .25 / 60:.1f} minutes. " + ", ".join(f"{w} {c / total:.0%}" for w, c in who.items()))
    red, sizes = [], [count(t) for _, t, _ in say]
    for k, (n, t, _) in enumerate(say, 1):
        if count(t) > (75 if len(who) > 1 else 140): red.append(f"{k:03d} {n} speaks {count(t)} words without a break: let someone ask, or cut")
        if re.match(r"(exactly|absolutely|great question|that's right|totally|wow)\b", t.lower()): red.append(f"{k:03d} {n} only agrees ({t.split()[0]}): doubt, guess wrong or ask instead")
        if max(map(count, re.split(r"[.!?]+", t))) > 24: red.append(f"{k:03d} {n} has a sentence over 24 words")
    if len(who) == 2 and min(who.values()) / total < .2: red.append("one voice has under 20 percent: give it a view of its own, or leave it out")
    for k in range(len(sizes) - 3):
        if len(set(n for n, _, _ in say[k:k + 4])) > 1 and min(sizes[k:k + 4]) > 8 and max(sizes[k:k + 4]) - min(sizes[k:k + 4]) < 4: red.append(f"{k + 1:03d} to {k + 4:03d} are all of one length: make one of them two words long")
    if re.match(r"(hello|hi|welcome|good (morning|evening))", say[0][1].lower()): red.append("001 begins with a greeting: begin with the odd fact, greet later")
    os.makedirs(os.path.join(out, "lines"), exist_ok=True)
    for k, (n, t, _) in enumerate(say, 1):
        with open(os.path.join(out, "lines", f"{k:03d}-{n.replace(' ', '-')}.txt"), "w", encoding="utf-8") as fh: fh.write(t + "\n")
    if own := [i[1] for i in items if i[0] in ("sound", "under") and i[1] not in MADE]: print("bring your own, or change the mark: " + ", ".join(f"{n}.wav" for n in dict.fromkeys(own)))
    print("\n".join("mend: " + r for r in red) or "nothing to mend in the plan")
    return red


def heard(a):
    """The sound as the ear weighs it (K weighting of BS.1770)."""
    n = 2 ** int(np.ceil(np.log2(len(a) + 2000))); z = np.exp(-2j * np.pi * np.fft.rfftfreq(n)); h = 1
    for f, g, q in (K_SHELF, K_LOW):
        k = np.tan(np.pi * f / SR); a0 = 1 + k / q + k * k
        if g: v = 10 ** (g / 20); vb = v ** .4996667741545416; b = (v + vb * k / q + k * k, 2 * (k * k - v), v - vb * k / q + k * k)
        else: b, a0 = (1, -2, 1), a0
        den = 1 + 2 * (k * k - 1) / a0 * z + (1 - k / q + k * k) / a0 * z * z
        h = h * (b[0] + b[1] * z + b[2] * z * z) / (a0 if g else 1) / den
    return np.fft.irfft(np.fft.rfft(a, n) * h, n)[:len(a)]


def loud(x):
    """LUFS of mono or stereo, silent parts left out."""
    x = np.atleast_2d(x.T); step = int(SR * .1)
    p = sum((np.add.reduceat(np.concatenate([heard(c[i:i + SR * 60]) for i in range(0, len(c), SR * 60)]) ** 2, np.arange(0, len(c), step)) for c in x)) / step
    p = np.convolve(p, np.ones(4) / 4, "valid") if len(p) > 4 else p
    db = lambda v: -.691 + 10 * np.log10(np.mean(v) + 1e-12)
    p = p[p > 10 ** ((-70 + .691) / 10)] if (p > 1e-7).any() else p
    return db(p[p > 10 ** ((db(p) - 10 + .691) / 10)])


def trim(a, name):
    """Without the silence at both ends, edges soft."""
    on = np.flatnonzero(np.abs(a) > max(.004, np.abs(a).max() * .015))
    if not len(on): sys.exit(name + " is silent")
    a = a[max(0, on[0] - 700):on[-1] + 2600].copy(); n = min(400, len(a) // 4)
    a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
    return a


def join(title, items, voices, out):
    os.makedirs(out, exist_ok=True)
    def sound(name, *length):
        own = os.path.join(voices, name + ".wav")
        if os.path.exists(own): return load(own)
        if name not in MADE: sys.exit(f"no {name}.wav in {voices}; made here: " + ", ".join(MADE))
        return MADE[name](*length)
    names = list(dict.fromkeys(i[1] for i in items if i[0] == "say"))
    pan = {n: (0 if len(names) == 1 else (-.16, .16, 0, -.3, .3)[k % 5]) for k, n in enumerate(names)}
    t, last, lead, clips, parts, spans, no = .25, None, 0.0, [], [], [], 0   # clips: start, sound, loudness, side, row
    for k, (kind, a, b) in enumerate(items):
        if kind == "part": parts.append((t, a)); t += .55 if last else 0; last = None
        elif kind == "pause": t += a; last = None
        elif kind == "music":
            s = sound("theme"); first = not spans
            at = t if first else t + .5
            clips.append((at, s, -21, 0, "music")); t = at + (4.2 if first else 2.4) if any(i[0] == "say" for i in items[k:]) else at + len(s) / SR
            last = None
        elif kind == "sound":
            s = sound(a); clips.append((t + .15, s, -22, 0, a)); t += .15 + min(len(s) / SR * .6, 2.2); last = None
        elif kind == "under":
            n = b or 6; s = sound(a, n) if a in ("tick", "rain") else sound(a); s = np.resize(s, int(n * SR)) * np.clip(np.minimum(np.arange(int(n * SR)) / SR / .8, (n - np.arange(int(n * SR)) / SR) / 1.5), 0, 1)
            clips.append((t, s, -38, 0, a))
        else:
            no += 1; path = os.path.join(voices, f"{no:03d}.wav")
            if not os.path.exists(path): sys.exit(f"missing: {path}  ({a}: {b[0][:50]})")
            s = trim(load(path), path)
            if last:                                                # how long people wait before they speak
                before, words = last
                gap = -.22 if b[1] else .42 if before == a else .13 if words.endswith("?") else .7 if words.endswith("...") else .24
                t += gap + (no * 7 % 5 - 2) * .015
            clips.append((t, s, -19, pan[a], a)); spans.append((t, t + len(s) / SR, a, b[0])); t += len(s) / SR; last = (a, b[0])
    end = max(at + len(s) / SR for at, s, *_ in clips) + .4
    mix, bed = np.zeros((int(end * SR) + 1, 2), np.float32), np.zeros((int(end * SR) + 1, 2), np.float32)
    talk = np.zeros(int(end * 100) + 2)
    for s, e, *_ in spans: talk[int(s * 100):int(e * 100) + 1] = 1
    near = np.convolve(np.pad(talk, 45, mode="edge"), np.ones(91), "valid") > 0  # music goes down .45 s before a word, stays down in short gaps
    duck = np.convolve(np.pad(near.astype(float), 25, mode="edge"), np.hanning(51) / np.hanning(51).sum(), "valid")
    for at, s, level, side, row in clips:
        s = s * 10 ** ((level - loud(s)) / 20) * np.minimum(1, np.minimum(np.arange(len(s)) / 60, np.arange(len(s))[::-1] / 600)); i = int(at * SR)
        to = bed if row == "music" else mix
        to[i:i + len(s)] += (s[:, None] * np.array((np.cos((side + 1) * np.pi / 4), np.sin((side + 1) * np.pi / 4))) * 1.0).astype(np.float32)
    bed *= 10 ** (-13 * np.interp(np.arange(len(bed)) / SR * 100, np.arange(len(duck)), duck) / 20)[:, None]
    mix += bed + np.random.default_rng(1).normal(0, 10 ** (-66 / 20), mix.shape)  # a breath of room: true silence sounds broken
    for _ in range(3):                                              # -16 LUFS, then no peak above -1.2 dB
        mix *= 10 ** ((-16 - loud(mix)) / 20)
        n = int(SR * .005); top = np.abs(mix[:len(mix) // n * n]).max(1).reshape(-1, n).max(1)
        top = np.max([np.roll(top, r) for r in range(-3, 4)], 0); g = np.convolve(np.pad(np.minimum(1, .87 / np.maximum(top, 1e-9)), 2, mode="edge"), np.ones(5) / 5, "valid")
        mix *= np.interp(np.arange(len(mix)), (np.arange(len(g)) + .5) * n, g)[:, None]
    level, peak = loud(mix), 20 * np.log10(np.abs(mix).max())
    save(os.path.join(out, "episode.wav"), mix)
    if shutil.which("ffmpeg"): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(out, "episode.wav"), "-b:a", "128k", "-metadata", "title=" + title, os.path.join(out, "episode.mp3")])
    stamp = lambda s: f"{int(s // 60):02d}:{int(s % 60):02d}"
    marks = [(0.0, "Start")] + parts if parts and parts[0][0] > 8 else [(0.0, parts[0][1])] + parts[1:] if parts else []
    with open(os.path.join(out, "notes.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# {title}\n\n(One sentence: the question, not the answer.)\n\n" + "\n".join(f"{stamp(s)} {n}" for s, n in marks) + "\n\nThe voices in this episode are made by a computer.\nSources: \n\n## Words\n\n" + "\n".join(f"{stamp(s)} **{w}:** {x}" for s, _, w, x in spans) + "\n")
    holes = [(a[1], b[0]) for a, b in zip(spans, spans[1:]) if b[0] - a[1] > 3]
    draw(title, clips, parts, spans, duck, mix, end, names, os.path.join(out, "timeline.png"))
    print(f"{stamp(end)} long, {level:.1f} LUFS (wanted -16), highest peak {peak:.1f} dB, {no} lines, longest hole {max([b[0] - a[1] for a, b in zip(spans, spans[1:])] or [0]):.1f} s" + "".join(f"\nmend: nobody speaks from {stamp(a)} to {stamp(b)}" for a, b in holes))
    return abs(level + 16) < .6 and peak < -.9 and not holes


def draw(title, clips, parts, spans, duck, mix, end, names, file):
    rows, col = names + ["music", "sounds"], ((196, 92, 64), (44, 120, 130), (150, 110, 40), (110, 80, 150))
    per = max(20, min(60, end)); lines = int(np.ceil(end / per)); hh = 34 * len(rows) + 110
    im = Image.new("RGB", (1500, 50 + lines * hh), (250, 248, 244)); d = ImageDraw.Draw(im); f, big = ImageFont.load_default(15), ImageFont.load_default(22)
    d.text((20, 10), title, font=big, fill=(30, 28, 36))
    def bar(a, b, r, c, text=""):
        for n in range(int(a // per), min(lines, int(b // per) + 1)):
            x0, x1 = 100 + max(0, a - n * per) / per * 1370, 100 + min(per, b - n * per) / per * 1370; y = 74 + n * hh + r * 34
            d.rounded_rectangle([x0, y, max(x0 + 3, x1), y + 26], 5, fill=c)
            while text and d.textlength(text, font=f) > x1 - x0 - 8: text = text[:-1]
            d.text((x0 + 5, y + 4), text, font=f, fill="white"); text = ""
    for n in range(lines):
        for r, name in enumerate(rows): d.text((12, 78 + n * hh + r * 34), name[:10], font=f, fill=(60, 56, 66))
        for s in range(0, int(per) + 1, 5): d.text((100 + s / per * 1370, 50 + n * hh), f"{int((n * per + s) // 60)}:{int((n * per + s) % 60):02d}", font=f, fill=(140, 136, 146))
        a = np.abs(mix[int(n * per * SR):int((n + 1) * per * SR)]).max(1); w = int(1370 * min(1, len(a) / SR / per)); q = len(a) // max(1, w)
        for x in range(w): v = a[x * q:(x + 1) * q + 1].max() * 26; y = 74 + n * hh + len(rows) * 34 + 28; d.line([100 + x, y - v, 100 + x, y + v], fill=(120, 116, 128))
    for at, s, _, _, row in clips:
        if row == "music": bar(at, at + len(s) / SR, len(names), (214, 160, 60), "theme")
        elif row not in names: bar(at, at + len(s) / SR, len(names) + 1, (120, 130, 110), row)
    for s, e, w, x in spans: bar(s, e, names.index(w), col[names.index(w) % 4], x)
    for s, name in parts:
        x, y = 100 + s % per / per * 1370, 74 + int(s // per) * hh
        d.line([x, y - 6, x, y + len(rows) * 34], fill=(30, 28, 36), width=2); d.text((x + 6, y - 40), name, font=f, fill=(30, 28, 36))
    im.save(file)


def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError, wave.Error)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "Error": f"no WAV file this script can read: {e}. Make one: ffmpeg -i in.mp3 -c:a pcm_s16le out.wav"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    a = sys.argv[1:]
    if a[:1] == ["demo"] and len(a) == 2:
        os.makedirs(os.path.join(a[1], "voices"), exist_ok=True)
        with open(os.path.join(a[1], "script.txt"), "w", encoding="utf-8") as fh: fh.write(DEMO)
        title, items = read(DEMO); red = plan(title, items, a[1])
        for k, (_, who, (text, _)) in enumerate((i for i in items if i[0] == "say"), 1): kind = voice(text, int(who == "TOM"), os.path.join(a[1], "voices", f"{k:03d}.wav"))
        print("stand-in voices:", kind)
        sys.exit(0 if join(title, items, os.path.join(a[1], "voices"), a[1]) and not red else 1)
    if a[:1] == ["plan"] and len(a) == 3 or a[:1] == ["join"] and len(a) == 4:
        with open(a[1], encoding="utf-8") as fh: title, items = read(fh.read())
        sys.exit((1 if plan(title, items, a[2]) else 0) if a[0] == "plan" else 0 if join(title, items, a[2], a[3]) else 1)
    sys.exit(__doc__)
