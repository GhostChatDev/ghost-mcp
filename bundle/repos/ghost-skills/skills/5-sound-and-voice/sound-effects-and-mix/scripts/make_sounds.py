#!/usr/bin/env python3
"""Simple sound effects made by code, with clean ends, and three made-up tracks to try a mix with.

  python3 scripts/make_sounds.py demo OUT_FOLDER     eight effects as WAV, a picture of them, and a check
  python3 scripts/make_sounds.py one  OUT_FOLDER whoosh [--long 0.6] [--pitch 1.0] [--seed 1]

Names: click, pop, whoosh, rise, hit, chime, wrong, rain. No rights to clear: every sound is counted, not recorded.
Python 3.10+, numpy, Pillow. Exit code 1 if a sound is silent, too loud or would click at an end.
"""
import argparse, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True                  # nothing is written outside the folder given
from mix import band, db, fade, save

RATE = 48000
LONG = dict(click=0.06, pop=0.14, whoosh=0.6, rise=2.0, hit=1.2, chime=1.8, wrong=0.45, rain=4.0)
clock = lambda long: np.arange(int(long * RATE)) / RATE
tone = lambda hz: np.sin(2 * np.pi * np.cumsum(hz) / RATE)              # hz: one number for each sample
both = lambda left, right=None: np.stack([left, left if right is None else right], 1)


def sweep(noise, centre, width=0.6):
    """Noise whose pitch moves: short windows, each let through around its own pitch (centre, in Hz)."""
    n, out = 1024, np.zeros(len(noise) + 1024)
    win, f = np.hanning(n), np.fft.rfftfreq(n, 1 / RATE) + 1
    for i in range(0, len(noise), n // 4):
        piece = np.pad(noise[i:i + n], (0, max(0, n - len(noise[i:i + n]))))
        keep = np.exp(-0.5 * (np.log2(f / centre[min(i, len(centre) - 1)]) / width) ** 2)
        out[i:i + n] += np.fft.irfft(np.fft.rfft(piece * win) * keep, n) * win / 1.5
    return out[:len(noise)]


def effect(name, long=None, pitch=1.0, seed=1):
    long, rng = max(long or LONG[name], 0.03 if name == "click" else 0.12), np.random.default_rng(seed)
    t = clock(long)
    u, noise, one = t / long, rng.standard_normal(len(t)), np.ones(len(t))
    if name == "click":                          # a dry tick and a tiny body below it
        x = both(band(noise, RATE, 1800 * pitch, 7000) * np.exp(-t * 900) + 0.7 * tone(one * 420 * pitch) * np.exp(-t * 160))
    elif name == "pop":                          # a pitch that jumps up, like a cork
        x = both(tone((260 + 900 * u ** 0.5) * pitch) * np.exp(-t * 32))
    elif name == "whoosh":                       # noise that rises, passes and falls, from left to right
        s = sweep(noise, (300 + 2600 * np.sin(np.pi * u ** 0.8) ** 2) * pitch) * np.sin(np.pi * u ** 0.8) ** 3
        x = both(s * np.cos(u * np.pi / 2), s * np.sin(u * np.pi / 2)) * 1.4
    elif name == "rise":                         # tension before a cut: end it exactly on the cut
        s = sweep(noise, 250 * pitch * 2 ** (4.2 * u)) + 0.35 * tone(110 * pitch * 2 ** (2 * u * u))
        x = both(s * u ** 2.2)
    elif name == "hit":                          # three layers: snap, body, long low tail
        body = tone((52 + 120 * np.exp(-t * 26)) * pitch) * np.exp(-t * 4.5)
        snap = band(noise, RATE, 900, 9000) * np.exp(-t * 70)
        air = band(rng.standard_normal(len(t)), RATE, 60, 420) * np.exp(-t * 3.4)
        x = both(body + 0.45 * snap + 0.7 * air, body + 0.4 * snap + 0.7 * np.roll(air, 700))
    elif name in ("chime", "wrong"):             # good: a fifth upwards. wrong: a small step down, dull
        notes = [(0, 784, 1), (0.11, 1175, 0.9)] if name == "chime" else [(0, 311, 1), (0.13, 233, 1)]
        s = 0 * t
        for at, hz, much in notes:
            late = np.maximum(0, t - at)
            for over, part, die in [(1, 1, 3.2), (2.76, 0.35, 7), (5.4, 0.12, 13)] if name == "chime" else [(1, 1, 9), (2, 0.4, 14)]:
                s += (t >= at) * much * part * np.sin(2 * np.pi * hz * over * pitch * late) * np.exp(-late * die) * np.minimum(1, late * 400)
        x = both(s, np.roll(s, 90) * (t > 0.002))
    elif name == "rain":                         # a soft bed, a hiss, and single drops left and right
        bed = [band(rng.standard_normal(len(t)), RATE, 500, 5200) * 0.35 for _ in range(2)]
        for _ in range(int(55 * long)):
            i, side, hz = rng.integers(0, max(1, len(t) - 2000)), rng.integers(0, 2), rng.uniform(1400, 4200) * pitch
            d = clock(0.04)[:len(t) - i]
            bed[side][i:i + len(d)] += rng.uniform(0.15, 0.9) * np.sin(2 * np.pi * hz * d) * np.exp(-d * 190) * np.minimum(1, d * 2500)
        x = both(*bed)
    else:
        sys.exit(f"Unknown sound: {name}. There are {', '.join(LONG)}.")
    edge = 0.3 if name == "rain" else 0.02       # a fade at each end: no click
    fast = name in ("click", "hit", "pop", "chime", "wrong")
    return fade(x / np.abs(x).max() * 0.7, RATE, 0.001 if fast else min(edge, long / 3), min(edge, long / 3))


def babble(words, seed=3):
    """A voice that says nothing: a buzzing throat and three moving mouths. Only for trying the mix."""
    rng, t = np.random.default_rng(seed), clock(sum(w[1] for w in words))
    out, at = np.zeros(len(t)), 0.0
    mouths = [(730, 1090, 2440), (300, 2200, 3000), (500, 900, 2400), (530, 1840, 2480), (320, 800, 2240)]
    for speaking, long in words:
        while speaking and long > 0.05:
            one = min(long, rng.uniform(0.13, 0.26))
            s = clock(one)
            buzz = 2 * (np.cumsum((1.12 - 0.25 * s / one + rng.uniform(-0.1, 0.1)) * 118) / RATE % 1) - 1
            sound = sum(band(buzz, RATE, f * 0.88, f * 1.12) * g for f, g in zip(mouths[rng.integers(5)], (1, 0.7, 0.4)))
            sound += 0.12 * band(rng.standard_normal(len(s)), RATE, 3500, 8000) * (s < 0.05)
            i = int(at * RATE)
            out[i:i + len(s)] += (sound * np.sin(np.pi * s / one) ** 0.6)[:len(out) - i]
            at, long = at + one, long - one
        at += long
    return both(out / np.abs(out).max() * 0.6)


def song(long, bpm=96):
    """Four chords on a soft organ, a bass and a plucked line."""
    t, beat = clock(long), 60 / bpm
    x, chords = np.zeros((len(t), 2)), [(45, 57, 60, 64), (41, 57, 60, 65), (48, 55, 60, 64), (43, 55, 59, 62)]
    hz = lambda note: 440 * 2 ** ((note - 69) / 12)
    for i in range(int(long / beat * 2)):
        a = int(i * beat / 2 * RATE)
        chord, s = chords[i // 8 % 4], t[:len(t) - a]
        if i % 8 == 0:
            s = s[:int(beat * 4.2 * RATE)]
            shape = np.minimum(1, s * 6) * np.minimum(1, (s[-1] - s) * 5)
            for k, note in enumerate(chord):
                part = shape * (0.5 if k == 0 else 0.22) * (np.sin(2 * np.pi * hz(note) * s) + 0.3 * np.sin(2 * np.pi * hz(note) * 2.003 * s))
                x[a:a + len(s)] += part[:, None] * (1.2 - 0.25 * k, 0.45 + 0.25 * k)
        s = s[:int(0.5 * RATE)]
        note = chord[(1, 3, 2, 3, 1, 2, 3, 2)[i % 8]] + 12
        x[a:a + len(s)] += (0.3 * np.sin(2 * np.pi * hz(note) * s + 1.5 * np.exp(-s * 9) * np.sin(4 * np.pi * hz(note) * s))
                            * np.exp(-s * 8) * np.minimum(1, s * 400) * np.minimum(1, (s[-1] - s) * 50))[:, None]
    return x / np.abs(x).max() * 0.6


def scene(folder):
    """12 seconds: words, a pause with a rise and a hit, words. Returns the three files."""
    fx = np.zeros((int(13 * RATE), 2))
    for name, end, much in (("rise", 6.0, 0.6), ("hit", None, 1.0), ("whoosh", 1.05, 0.7), ("chime", None, 0.35)):
        s = effect(name)
        a = int(end * RATE) - len(s) if end else int({"hit": 6.0, "chime": 10.9}[name] * RATE)
        fx[a:a + len(s)] += s * much
    tracks = dict(voice=babble([(0, 1), (1, 3.1), (0, 3.3), (1, 3.5), (0, 0.4)]), music=song(13), effects=fx)
    for name, x in tracks.items():
        save(folder / f"{name}.wav", RATE, x)
    return [folder / f"{name}.wav" for name in tracks]


def faults(name, x):
    ends = db(np.concatenate([x[:3], x[-48:]])).max()        # a hit may start fast, but from silence
    return [f"{name}: {text}" for bad, text in [
        (db(x).max() < -12, "too quiet"), (db(x).max() > -1, "too loud"), (ends > -45, f"clicks at an end ({ends:.0f} dB)"),
        (abs(x.mean()) > 0.01, "stands off the middle line")] if bad]


def picture(path, sounds):
    """Each sound: its shape, and below it which pitches it holds from left to right (low is down)."""
    W, H, font = 350, 270, ImageFont.load_default(20)
    img = Image.new("RGB", (4 * W, (len(sounds) + 3) // 4 * H), "#13201f")
    d = ImageDraw.Draw(img)
    for i, (name, x) in enumerate(sounds.items()):
        X, Y, n = i % 4 * W + 15, i // 4 * H + 10, 1024
        d.text((X, Y), f"{name}, {len(x) / RATE:g} s", font=font, fill="#f4c95d")
        for k, c in enumerate(np.array_split(x.mean(1), W - 30)):
            d.line((X + k, Y + 62 + c.min() * 40, X + k, Y + 62 + c.max() * 40 + 1), fill="#63c7b2")
        mono, map_ = np.pad(x.mean(1), n // 2), []
        for a in np.linspace(0, len(mono) - n, W - 30).astype(int):
            power = np.abs(np.fft.rfft(mono[a:a + n] * np.hanning(n)))
            map_.append(np.interp(np.geomspace(18000, 60, 130), np.fft.rfftfreq(n, 1 / RATE), power))
        light = np.clip((db(np.array(map_).T / max(1e-9, np.max(map_))) + 60) / 60, 0, 1)[..., None]
        rgb = np.array([19, 40, 42]) * (1 - light) + np.array([244, 201, 93]) * light
        img.paste(Image.fromarray(rgb.astype(np.uint8)), (X, Y + 112))
    img.save(path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("job", choices=["demo", "one"])
    p.add_argument("folder", type=Path)
    p.add_argument("name", nargs="?", choices=list(LONG), default="whoosh")
    p.add_argument("--long", type=float, help="seconds, at least 0.12 (click 0.03)")
    p.add_argument("--pitch", type=float, default=1.0, help="0.5 is deeper, 2 is higher")
    p.add_argument("--seed", type=int, default=1, help="another number gives a sister of the sound")
    a = p.parse_args()
    if not 0.1 <= a.pitch <= 8 or a.long is not None and not 0 < a.long <= 60:
        p.error("--pitch goes from 0.1 to 8, --long is over 0 and at most 60 seconds")
    a.folder.mkdir(parents=True, exist_ok=True)
    sounds = {n: effect(n, a.long, a.pitch, a.seed) for n in (LONG if a.job == "demo" else [a.name])}
    for name, x in sounds.items():
        save(a.folder / f"{name}.wav", RATE, x)
    picture(a.folder / "sounds.png", sounds)
    wrong = [w for name, x in sounds.items() for w in faults(name, x)]
    if a.job == "demo" and not faults("cut off", sounds["rain"][RATE:2 * RATE]):
        wrong.append("The check did not see a sound that is cut off in the middle.")
    print("\n".join(wrong) if wrong else f"{len(sounds)} sounds, all with clean ends.")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
