#!/usr/bin/env python3
"""Find the beat, the bars and the parts of a song, and plan the cuts of its video.

  python3 beat_cuts.py demo OUT                      makes a song, finds its beat, plans cuts, makes a rough film, checks
  python3 beat_cuts.py plan SONG OUT [FPS] [PICTURES] [BPM]   writes cuts.csv, cuts.json, beat-map.png
        PICTURES: how many different pictures you have, 3 to 26 (starting value 6). A is the one that comes back.
        BPM: beats a minute, only if you know it, or when the found beat is half or twice as fast as you tap.
  python3 beat_cuts.py click SONG OUT/cuts.json CLICK.wav   the song with a tick on each beat, to judge by ear

Needs Python 3.10, numpy, Pillow, and ffmpeg for anything but a plain 16 bit wav and for the rough film.
"""
import csv, json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SR, HOP, WIN = 22050, 256, 1024
STEP = HOP / SR

def read(path):
    p = Path(path)
    if not p.is_file(): sys.exit(f"No such file: {p}")
    if p.suffix.lower() == ".wav":
        try:
            with wave.open(str(p)) as w:
                if w.getsampwidth() == 2 and w.getframerate() == SR:
                    return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1) / 32768
        except (wave.Error, EOFError): pass
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode or not r.stdout: sys.exit("ffmpeg could not read the song: " + r.stderr.decode()[-300:])
    return np.frombuffer(r.stdout, "<f4").astype(float)

def write(path, x):
    with wave.open(str(path), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())

def bands(x):
    """Loudness of 40 pitch bands, 86 times a second."""
    x = np.pad(x, WIN // 2); n = 1 + (len(x) - WIN) // HOP; hz = np.fft.rfftfreq(WIN, 1 / SR)
    edge = np.geomspace(30, 10000, 42); k = np.array([np.clip(np.minimum((hz - a) / (b - a), (c - hz) / (c - b)), 0, 1) for a, b, c in zip(edge, edge[1:], edge[2:])])
    for i, row in enumerate(k):
        if row.sum() < .5: k[i, np.abs(hz - edge[i + 1]).argmin()] = 1
    out = np.empty((n, 40)); w = np.hanning(WIN)
    for s in range(0, n, 2000):
        i = np.arange(s, min(s + 2000, n)); out[i] = np.abs(np.fft.rfft(x[i[:, None] * HOP + np.arange(WIN)] * w)) ** 2 @ k.T
    return out

def find_beats(x, near=None):
    if len(x) < 6 * SR or np.abs(x).max() < .001: sys.exit("The song is silent or shorter than 6 seconds.")
    b = bands(x); log = np.log1p(1000 * b / (b.max() + 1e-12)); up = np.maximum(np.diff(log, axis=0, prepend=log[:1]), 0)
    hits = up.mean(1); smooth = np.convolve(hits, np.ones(43) / 43, "same"); hits = np.maximum(hits - smooth, 0); hits /= hits.std() + 1e-9
    lag = np.arange(int(60 / 190 / STEP), int(60 / 55 / STEP) + 1); n = len(hits)
    ac = np.fft.irfft(np.abs(np.fft.rfft(hits, 2 * n)) ** 2)[:4 * lag[-1] + 2]
    score = (ac[lag] + .5 * np.maximum(ac[2 * lag - 1], np.maximum(ac[2 * lag], ac[2 * lag + 1])) + .25 * ac[4 * lag]) * np.exp(-.5 * (np.log2(60 / (lag * STEP) / (near or 112)) / (.08 if near else .75)) ** 2)
    per = float(lag[score.argmax()])
    for _ in range(2):                                           # walk through the song: each beat wants a hit and an even step
        lo, hi = int(per * .7), int(per * 1.4) + 1; back = np.arange(-hi, -lo + 1); cost = -120 * np.log(-back / per) ** 2
        total, prev = hits.copy(), np.full(n, -1)
        for t in range(hi, n):
            v = total[t + back] + cost; j = v.argmax()
            if v[j] > 0: total[t] += v[j]; prev[t] = t + back[j]
        t = n - hi + int(total[n - hi:].argmax()); path = [t]
        while prev[path[-1]] >= 0: path.append(prev[path[-1]])
        path = np.array(path[::-1]); per = float(np.median(np.diff(path)))
    k = np.arange(len(path)); s, o = np.polyfit(k, path, 1); even = np.abs(path - (s * k + o)).max() * STEP < .07
    beats = (s * k + o if even else path.astype(float)) * STEP      # a machine's beat is a straight line, a drummer's is not
    s = s * STEP if even else per * STEP
    while beats[0] - s > -.02: beats = np.insert(beats, 0, beats[0] - s)
    while beats[-1] + s < len(x) / SR: beats = np.append(beats, beats[-1] + s)
    return np.maximum(beats, 0), 60 / s, bool(even), b, log, up

def find_bars(beats, b, log, up):
    """Which of four beats is the 'one'? Where the lowest sounds hit and the harmony changes."""
    i = np.clip(np.round(beats / STEP).astype(int), 0, len(b) - 1); low = np.array([up[max(0, a - 3):a + 4, :9].sum() for a in i])
    mid = np.array([log[a + 2:max(a + 3, z - 2), 8:30].mean(0) if a + 3 < len(log) else log[-1, 8:30] for a, z in zip(i, np.append(i[1:], i[-1] + 40))])
    new = np.append(0, np.abs(np.diff(mid, axis=0)).sum(1)); z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    s = z(low) + 1.2 * z(new); four = [s[k::4].mean() for k in range(4)]; order = np.sort(four)
    return int(np.argmax(four)), float(order[-1] - order[-2])

def find_parts(beats, one, b, log):
    """Cut the song where the sound of the bars changes; call a part loud, middle or quiet."""
    bars = beats[one::4]; ends = np.append(bars[1:], bars[-1] + 4 * np.median(np.diff(beats))); f = []
    if one > 0: bars, ends = np.insert(bars, 0, beats[0]), np.insert(ends, 0, bars[0])
    keep = (ends - bars) > .5; bars, ends = bars[keep], ends[keep]
    for a, z in zip(bars, ends):
        i, j = int(a / STEP), max(int(a / STEP) + 1, int(z / STEP)); f.append(np.append(log[i:j].mean(0), log[i:j].std(0)) if i < len(log) else f[-1])
    f = np.array(f); gap = np.zeros(len(f)); loud = lambda a, z: 10 * np.log10(b[int(a / STEP):int(z / STEP) + 1].sum(1).mean() + 1e-12)
    db = np.array([loud(a, z) if a / STEP < len(b) else -120 for a, z in zip(bars, ends)]); db = np.maximum(db, db.max() - 25)
    for k in range(1, len(f)):                                   # two bars before against two bars after: other sound, other loudness
        gap[k] = np.linalg.norm(f[max(0, k - 2):k].mean(0) - f[k:k + 2].mean(0)) + .8 * abs(db[max(0, k - 2):k].mean() - db[k:k + 2].mean())
    cut = [0]
    for k in range(1, len(f)):
        if gap[k] > max(6, np.median(gap[1:])) and gap[k] == gap[max(1, k - 1):k + 2].max() and k - cut[-1] >= 2 and len(f) - k >= 2: cut.append(k)
    parts = [dict(start=float(bars[c]), end=float(ends[(cut + [len(f)])[i + 1] - 1])) for i, c in enumerate(cut)]
    for p in parts: p["db"] = loud(p["start"], p["end"])
    top = max(p["db"] for p in parts)
    for p in parts: d = top - p.pop("db"); p["below_loudest_db"] = round(d, 1); p["kind"] = "loud" if d < 2.5 else "middle" if d < 9 else "quiet"
    return parts

def plan_cuts(beats, one, parts, length, fps, many):
    """Loud parts cut every 2 beats, middle every bar, quiet every 2 bars. Then the rule is broken on purpose."""
    names = [chr(65 + i) for i in range(many)]; turn = names[1:]; used = 0; cuts = []; beat = float(np.median(np.diff(beats)))
    inner = np.append(beats, [beats[-1] + beat * i for i in range(1, 9)])
    for n, p in enumerate(parts):
        step = {"loud": 2, "middle": 4, "quiet": 8}[p["kind"]]; first = int(np.abs(inner - p["start"]).argmin()); last = int(np.abs(inner - p["end"]).argmin())
        spots = [dict(t=float(inner[k]), beat=k, why="on the beat") for k in range(first, last, step)]
        if p is parts[-1]:                                       # the last picture needs time
            while len(spots) > 1 and length - spots[-1]["t"] < max(1.5, 3 * beat): spots.pop()
        elif len(spots) > 1 and last - spots[-1]["beat"] < step / 2: spots.pop()
        if p["kind"] == "loud":
            for i, s in enumerate(spots):
                if i % 8 == 5: s.update(t=s["t"] - beat / 2, why="half a beat early, on purpose")
            if len(spots) > 4: spots.pop(3)                          # one shot is held twice as long, so the ear leads
        for i, s in enumerate(spots):
            s["part"], s["kind"] = n + 1, p["kind"]
            if i == 0: s["why"] = "a new part starts"
            back = (i == 0 and (p["kind"] == "loud" or n == 0) or s is spots[-1] and p is parts[-1]) and not (cuts and i == 0 and cuts[-1]["picture"] == "A")
            s["picture"] = "A" if back else turn[used % len(turn)]; used += not back
            if back and cuts: s["why"] += ": picture A comes back"
        cuts += spots
    cuts[0].update(t=0.0, why="the film starts"); out = []
    for i, c in enumerate(cuts):                                     # never late: the eye forgives early, not late
        c["frame"] = int(c["t"] * fps + .25); c["on_beat"] = "half" not in c["why"]
        if out and c["frame"] - out[-1]["frame"] < 5: continue
        out.append(c)
    end = int(length * fps)
    for a, z in zip(out, [c["frame"] for c in out[1:]] + [end]):
        a.update(start=round(a["frame"] / fps, 3), end=round(z / fps, 3), frames=z - a["frame"], bar=(a["beat"] - one) // 4 + 1, beat_in_bar=(a["beat"] - one) % 4 + 1); a.pop("t"); a.pop("beat")
    return [c for c in out if c["frames"] > 0]

def picture(path, x, beats, one, parts, cuts, length):
    W, H = 1500, 330; im = Image.new("RGB", (W, H), (22, 23, 27)); d = ImageDraw.Draw(im); X = lambda t: 10 + t / length * (W - 20); font = ImageFont.load_default(16)
    tone = {"quiet": (44, 62, 84), "middle": (72, 84, 72), "loud": (120, 66, 48)}
    for p in parts: d.rectangle([X(p["start"]), 0, X(p["end"]) - 2, 200], fill=tone[p["kind"]]); d.text((X(p["start"]) + 6, 5), f"{p['kind']}  {p['start']:.1f} s", fill=(240, 236, 226), font=font)
    n = W - 20; q = np.abs(x[:len(x) // n * n].reshape(n, -1)).max(1); q /= q.max() + 1e-9
    for i, v in enumerate(q): d.line([(10 + i, 115 - 70 * v), (10 + i, 115 + 70 * v)], fill=(212, 206, 190))
    for i, t in enumerate(beats): d.line([(X(t), 200 if (i - one) % 4 == 0 else 212), (X(t), 226)], fill=(255, 210, 110) if (i - one) % 4 == 0 else (130, 130, 136), width=2)
    hue = lambda s: (228, 160, 74) if s == "A" else [(84, 122, 150), (110, 142, 106), (150, 108, 128), (120, 118, 160), (150, 132, 96)][(ord(s) - 66) % 5]
    for c in cuts:
        d.rectangle([X(c["start"]) + 1, 240, X(c["end"]) - 1, 300], fill=hue(c["picture"])); d.text(((X(c["start"]) + X(c["end"])) / 2, 270), c["picture"], fill=(16, 16, 18), font=font, anchor="mm")
        if not c["on_beat"]: d.polygon([(X(c["start"]) - 6, 318), (X(c["start"]) + 6, 318), (X(c["start"]), 304)], fill=(250, 90, 80))
    im.save(path)

def analyse(song, out, fps=25, many=6, near=None):
    x = read(song); out = Path(out); out.mkdir(parents=True, exist_ok=True); length = len(x) / SR
    beats, bpm, even, b, log, up = find_beats(x, near); one, sure = find_bars(beats, b, log, up); parts = find_parts(beats, one, b, log); cuts = plan_cuts(beats, one, parts, length, fps, many)
    r = dict(song=Path(song).name, seconds=round(length, 3), fps=fps, bpm=round(bpm, 2), steady_machine_beat=even, first_bar_starts=round(float(beats[one]), 3), bars_sure=sure > .4, beats=[round(float(t), 3) for t in beats], first_one=one, parts=parts, cuts=cuts)
    (out / "cuts.json").write_text(json.dumps(r, indent=1))
    keys = ["start", "end", "frames", "picture", "part", "kind", "bar", "beat_in_bar", "on_beat", "why"]
    with open(out / "cuts.csv", "w", newline="") as f: w = csv.DictWriter(f, keys, extrasaction="ignore"); w.writeheader(); w.writerows(cuts)
    picture(out / "beat-map.png", x, beats, one, parts, cuts, length)
    print(f"{length:.1f} s, {bpm:.1f} beats a minute, {'even as a machine' if even else 'moves like a player'}, {len(parts)} parts, {len(cuts)} shots of {np.mean([c['frames'] for c in cuts]) / fps:.1f} s on average")
    if not r["bars_sure"]: print("note: not sure where a bar begins. Listen, count 1-2-3-4, and shift the cuts by whole beats if needed.")
    return r

def click(song, plan, out):
    x = read(song) * .6; r = json.loads(Path(plan).read_text(encoding="utf-8-sig")); t = np.arange(int(.04 * SR)) / SR
    for i, b in enumerate(r["beats"]):
        s = int(b * SR); c = np.sin(2 * np.pi * (1760 if (i - r["first_one"]) % 4 == 0 else 1100) * t) * np.exp(-t * 90) * .5; n = min(len(c), len(x) - s)
        if n > 0: x[s:s + n] += c[:n]
    write(out, x)

def main(a):
    if len(a) == 2 and a[0] == "demo":
        from demo_song import demo
        return demo(a[1])
    if a and a[0] == "plan" and 3 <= len(a) <= 6:
        fps, many = float(a[3]) if len(a) > 3 else 25, int(a[4]) if len(a) > 4 else 6
        if not (12 <= fps <= 60 and 3 <= many <= 26): sys.exit("FPS 12 to 60, PICTURES 3 to 26")
        near = float(a[5]) if len(a) > 5 else None
        if near and not 55 <= near <= 190: sys.exit("BPM 55 to 190")
        analyse(a[1], a[2], int(fps) if fps == int(fps) else fps, many, near); return 0
    if len(a) == 4 and a[0] == "click": apart(a[3], a[1], a[2]); click(*a[1:]); return 0
    print(__doc__); return 2

def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "JSONDecodeError": f"the plan is not proper JSON: {e}"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)

def apart(out, *read):
    if any(Path(out).resolve() == Path(r).resolve() for r in read): sys.exit(f"{out} is the original: give the new file another name. Nothing was written.")

if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
