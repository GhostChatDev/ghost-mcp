#!/usr/bin/env python3
"""Twelve sounds for a game out of nothing but maths, brought to loudnesses that fit together, and checked.

  python3 make_sounds.py demo OUT_FOLDER       makes the set, sounds.png (what each one looks like) and all_in_a_row.wav
  python3 make_sounds.py check FOLDER          measures your own .wav files (16 bit) and draws FOLDER/sounds.png; names with "loop" must join without a seam

Needs numpy and Pillow. To make your own: copy a line of SOUNDS and change its layers. Same seed, same sound, every time."""
import os, struct, sys, wave
import numpy as np
from PIL import Image, ImageDraw

RATE = 44100
_rng = np.random.default_rng(1)


def times(length): return np.arange(int(length * RATE)) / RATE


def ends(t, attack): return np.minimum(t / attack, 1) * np.clip((t[-1] - t) / .02, 0, 1)       # every layer fades out by itself: no click in the middle


def tone(f0, f1, bend, length, decay, vol=1.0, parts=((1, 1.0),), at=0.0, attack=0.001):
    """A voice whose pitch slides from f0 to f1 Hz (bend: how fast) and dies away (decay: bigger is shorter).
    parts: overtones as (times the pitch, how loud); whole numbers sound like a string, crooked ones like metal."""
    t = times(length); turn = np.cumsum(f1 + (f0 - f1) * np.exp(-bend * t)) / RATE * 2 * np.pi
    s = sum(v * np.sin(turn * k) * np.exp(-decay * t * k ** 0.5) for k, v in parts)
    return at, vol * s * ends(t, attack)


def noise(c0, c1, bend, length, decay, vol=1.0, wide=0.9, at=0.0, attack=0.001):
    """Hiss round a pitch that slides from c0 to c1 Hz. wide: in octaves. Slides because ten narrow bands take turns."""
    t = times(length); n = len(t); f = np.fft.rfftfreq(n, 1 / RATE) + 1e-9; mid = c1 + (c0 - c1) * np.exp(-bend * t); s = np.zeros(n)
    for band in np.geomspace(90, 15000, 10):
        part = np.fft.irfft(np.fft.rfft(_rng.normal(size=n)) * np.exp(-(np.log2(f / band) / .45) ** 2), n)
        s += part / (part.std() + 1e-9) * np.exp(-(np.log2(band / mid) / wide) ** 2)
    return at, vol * s * np.exp(-decay * t) * ends(t, attack) * 0.5


def mix(*layers, squash=0.0):
    """Layers on top of each other. squash > 0 presses the loudest moments down: thicker, and less peak for the same loudness."""
    n = max(int(at * RATE) + len(s) for at, s in layers); out = np.zeros(n)
    for at, s in layers: i = int(at * RATE); out[i:i + len(s)] += s
    out /= np.abs(out).max() + 1e-9
    return np.tanh(out * (1 + squash)) if squash else out


# ---- the set: a blow is a thump (weight), a crack in the first 0.03 s (contact) and a tail of noise (room) ----
METAL = ((1, 1.0), (2.76, .7), (5.40, .45), (8.93, .25)); GLOCK = ((1, 1.0), (2, .25), (3, .12), (4.2, .06)); PLUCK = ((1, 1.0), (2, .5), (3, .28), (4, .15), (5, .08))


def step(pitch): return mix(tone(150 * pitch, 80 * pitch, 50, .08, 45, .8), noise(1900 * pitch, 800 * pitch, 40, .09, 55, 1.0, .7), noise(4200 * pitch, 3000, 20, .03, 120, .4, at=.012))


def wind(length=8.0):
    """Made in a circle: the noise repeats by itself, and every swell goes round a whole number of times."""
    n = int(length * RATE); f = np.fft.rfftfreq(n, 1 / RATE) + 1e-9; t = np.arange(n) / n * 2 * np.pi; out = np.zeros(n)
    for band, rounds, turn in ((260, 1, 0.), (420, 2, 1.1), (700, 3, 2.0), (1150, 2, 3.9)):
        s = np.fft.irfft(np.fft.rfft(_rng.normal(size=n)) * np.exp(-(np.log2(f / band) / .55) ** 2), n)
        out += s / s.std() * (260 / band) ** .7 * (.55 + .45 * np.sin(rounds * t + turn)) ** 1.5
    return out / np.abs(out).max()


def tune(bpm=96):
    """Four bars that go round. A note that rings past the end is laid over the beginning, so nothing is cut."""
    beat = 60 / bpm; n = int(round(16 * beat * RATE)); out = np.zeros(n); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def put(b, layer):
        at, s = layer; i = (int((b * beat + at) * RATE) + np.arange(len(s))) % n; np.add.at(out, i, s)
    chords = ((50, 57, 62, 65), (46, 58, 62, 65), (53, 57, 60, 65), (48, 55, 60, 64)); lead = ((0, 69), (1.5, 72), (2.5, 74), (4, 77), (5.5, 74), (7, 72), (8, 69), (9.5, 67), (10.5, 69), (12, 67), (13.5, 64), (15, 67))
    for bar, (low, *up) in enumerate(chords):
        for b in (0, 1.5, 2.5): put(bar * 4 + b, tone(hz(low - 12), hz(low - 12), 1, .9, 3.2, .60, ((1, 1), (2, .35), (3, .12)), attack=.006))
        for k in range(8): put(bar * 4 + k * .5, tone(hz(up[(0, 1, 2, 1)[k % 4]]), hz(up[(0, 1, 2, 1)[k % 4]]), 1, .7, 5.5, .22 if k % 2 else .30, PLUCK, attack=.003))
        for b in (0, 2): put(bar * 4 + b, tone(120, 48, 28, .22, 16, .55))
        for b in (1, 3): put(bar * 4 + b, noise(2600, 1500, 20, .14, 30, .16, .8))
        for k in range(8): put(bar * 4 + k * .5, noise(9000, 9000, 1, .05, 90, .05 if k % 2 else .08, .5))
    for b, m in lead: put(b, tone(hz(m), hz(m), 1, 1.3, 2.6, .30, GLOCK, attack=.004))
    return np.tanh(out * 1.1)


# name: (how loud its loudest 0.4 s shall be, in LUFS; the sound)
SOUNDS = {
    "swing": (-26, lambda: mix(noise(700, 4200, 9, .24, 9, 1.0, .75, attack=.07), noise(5200, 2400, 8, .16, 20, .25, .5, at=.05, attack=.02))),
    "hit_light": (-21, lambda: mix(tone(420, 190, 45, .10, 32, 1.0), noise(6500, 4200, 40, .03, 90, 1.1, 1.0, attack=.0006), noise(2600, 1300, 15, .15, 32, .4), squash=.8)),
    "hit_heavy": (-16, lambda: mix(tone(170, 44, 20, .50, 7.5, 1.5), tone(330, 95, 40, .10, 28, .5, ((1, 1), (2, .5), (3, .3))), noise(7000, 3500, 30, .05, 60, 1.3, 1.1, attack=.0006), noise(1800, 420, 8, .50, 9.5, .45, at=.02, attack=.008), squash=1.6)),
    "block": (-20, lambda: mix(tone(620, 600, 10, .34, 11, .7, METAL), noise(5200, 3600, 30, .05, 70, .8, .8, attack=.0006), tone(260, 180, 30, .10, 30, .5), squash=.5)),
    "step_1": (-34, lambda: step(1.0)), "step_2": (-34, lambda: step(1.12)), "step_3": (-34, lambda: step(0.9)),
    "coin": (-25, lambda: mix(tone(1174.7, 1174.7, 1, .09, 16, .8, GLOCK), tone(1760, 1760, 1, .38, 8.5, .9, GLOCK, at=.07))),
    "menu_move": (-34, lambda: mix(tone(880, 820, 30, .05, 55, 1.0, ((1, 1), (2, .3))))),
    "menu_ok": (-28, lambda: mix(tone(659.3, 659.3, 1, .10, 18, .8, GLOCK), tone(987.8, 987.8, 1, .22, 13, .9, GLOCK, at=.055))),
    "wind_loop": (-36, wind), "tune_loop": (-27, tune)}


def loudness(s, rate=RATE):
    """The loudest 0.4 s in LUFS, the way broadcasters measure it (ITU-R BS.1770: highs count more, very lows hardly)."""
    pad = np.concatenate([np.zeros(int(.4 * rate)), s, np.zeros(int(.4 * rate))]); w = np.fft.rfftfreq(len(pad)) * 2 * np.pi; z = np.exp(-1j * w)
    K = np.tan(np.pi * 1681.97 / rate); Q = .70718; Vh = 10 ** (3.99984 / 20); Vb = Vh ** .49967; a0 = 1 + K / Q + K * K
    H = ((Vh + Vb * K / Q + K * K) + 2 * (K * K - Vh) * z + (Vh - Vb * K / Q + K * K) * z * z) / (a0 + 2 * (K * K - 1) * z + (1 - K / Q + K * K) * z * z)
    K = np.tan(np.pi * 38.1355 / rate); Q = .50033; H = H * (1 - z) ** 2 / (1 + 2 * (K * K - 1) / (1 + K / Q + K * K) * z + (1 - K / Q + K * K) / (1 + K / Q + K * K) * z * z)
    e = np.cumsum(np.fft.irfft(np.fft.rfft(pad) * H, len(pad)) ** 2); n = int(.4 * rate); return -.691 + 10 * np.log10(np.max(e[n:] - e[:-n]) / n + 1e-12)


def finish(s, want, loop):
    """Ends at nothing (0.5 ms in, 8 ms out; a loop needs no ends), then the loudness it shall have."""
    if not loop:
        s = s - s.mean() * np.hanning(len(s)) * 2; n = int(.0005 * RATE); m = int(.008 * RATE); s[:n] *= np.linspace(0, 1, n); s[-m:] *= np.linspace(1, 0, m) ** 2
    return s * 10 ** ((want - loudness(s)) / 20)


def save(path, s, loop=False):
    data = (np.clip(s, -1, 1) * 32767).round().astype("<i2").tobytes(); extra = b""
    if loop: extra = b"smpl" + struct.pack("<I9I6I", 60, 0, 0, int(1e9 / RATE), 60, 0, 0, 0, 1, 0, 0, 0, 0, len(s) - 1, 0, 0)     # tells the engine: goes round
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16); body = b"WAVE" + fmt + b"data" + struct.pack("<I", len(data)) + data + extra
    open(path, "wb").write(b"RIFF" + struct.pack("<I", len(body)) + body)


def load(path):
    try: w = wave.open(path)
    except (OSError, EOFError, wave.Error) as e: sys.exit(f"{path}: not a .wav file that can be read {e}")
    with w:
        if w.getsampwidth() != 2: sys.exit(path + ": only 16 bit .wav")
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1) / 32768, w.getframerate()


def measure(name, s, rate):
    """The facts of one sound and what is wrong with it."""
    F = np.fft.rfft(s); peak = np.abs(np.fft.irfft(np.concatenate([F, np.zeros(len(s) * 3 // 2)]), len(s) * 4) * 4).max()     # also between the samples
    loop = "loop" in name; bad = []; top = np.abs(s).max(); fact = {"seconds": len(s) / rate, "peak": 20 * np.log10(peak + 1e-9), "loud": loudness(s, rate)}
    fact["start"] = np.argmax(np.abs(s) > top * .25) / rate * 1000
    if peak > 10 ** (-1 / 20): bad.append("peak over -1 dB: would crackle")
    if abs(s.mean()) > .01: bad.append("does not swing round zero")
    if loop:
        jump = np.abs(np.diff(np.concatenate([s, s[:1]]))); near = np.concatenate([jump[-133:-1], jump[:132]])
        fact["seam"] = jump[-1] / (near.max() + 1e-9)                                       # the step from the last sample to the first, against its neighbours
        if fact["seam"] > 1.5: bad.append("a click where the end meets the beginning")
    else:
        if abs(s[0]) > .002 or np.abs(s[-20:]).max() > .002 + .02 * top: bad.append("cut off: starts or ends with a click")
        if fact["start"] > (100 if "swing" in name else 25): bad.append("starts late: feels like lag")
    return fact, bad


def picture(path, rows):
    """Left the wave (loudness over time), right the pitches (low at the bottom, bright is loud)."""
    H = 84; img = Image.new("RGB", (900, H * len(rows) + 24), (22, 24, 32)); d = ImageDraw.Draw(img); d.text((150, 5), "wave", (150, 160, 180), font_size=13); d.text((530, 5), "pitches: 60 Hz at the bottom, 16000 Hz at the top", (150, 160, 180), font_size=13)
    for i, (name, s, f, bad) in enumerate(rows):
        y = 24 + i * H; mid = y + H // 2 - 3; col = (240, 120, 100) if bad else (120, 200, 170); lines = [name, f"{f['seconds']:.2f} s", f"loud {f['loud']:.0f} LUFS", f"peak {f['peak']:.1f} dB"]
        for k, line in enumerate(lines): d.text((8, y + 4 + k * 17), line, (235, 235, 240) if k == 0 else (150, 160, 180), font_size=14 if k == 0 else 12)
        for x, part in enumerate(np.array_split(s, 360)): p = np.abs(part).max() / np.abs(s).max() * (H / 2 - 6); d.line([150 + x, mid - p, 150 + x, mid + p], col)
        pad = np.pad(s, 1024); hop = max((len(s) - 1) // 350, 32); fr = np.stack([pad[k:k + 1024] * np.hanning(1024) for k in range(512, len(pad) - 1024, hop)])
        sp = 20 * np.log10(np.abs(np.fft.rfft(fr)) + 1e-6); rowf = np.interp(np.geomspace(16000, 60, H - 10), np.fft.rfftfreq(1024, 1 / RATE), np.arange(513)).round().astype(int)
        g = np.clip((sp[:, rowf].T - sp.max() + 62) / 62, 0, 1); rgb = np.stack([g ** .8, g ** 1.7 * .85, .18 + .5 * g * (1 - g) + g ** 4 * .4], 2)
        img.paste(Image.fromarray((rgb * 255).clip(0, 255).astype(np.uint8)).resize((360, H - 10)), (530, y + 2))
    img.save(path)


def check(folder, names=None):
    rows = []; all_bad = []; names = names or sorted(f[:-4] for f in (os.listdir(folder) if os.path.isdir(folder) else []) if f.endswith(".wav") and f != "all_in_a_row.wav")
    if not names: sys.exit(f"{folder}: no .wav files there")
    for name in names:
        s, rate = load(os.path.join(folder, name + ".wav")); f, bad = measure(name, s, rate); rows.append((name, s, f, bad)); all_bad += bad
        print(f"{name:12s} {f['seconds']:5.2f} s  loud {f['loud']:6.1f} LUFS  peak {f['peak']:6.1f} dB  " + (f"seam {f['seam']:.2f}" if "seam" in f else f"there after {f['start']:.0f} ms"), "|", "; ".join(bad) or "ok")
    picture(os.path.join(folder, "sounds.png"), rows); return {n: f for n, _, f, _ in rows}, all_bad


def demo(out):
    global _rng
    row = []
    for i, (name, (want, make)) in enumerate(SOUNDS.items()):
        _rng = np.random.default_rng(100 + i); s = finish(make(), want, "loop" in name); save(os.path.join(out, name + ".wav"), s, "loop" in name)
        row += [np.tile(s, 2) if "loop" in name else s, np.zeros(int(.45 * RATE))]          # loops twice: listen to the seam
    save(os.path.join(out, "all_in_a_row.wav"), np.concatenate(row)); facts, bad = check(out, list(SOUNDS))
    for name, (want, _) in SOUNDS.items():
        if abs(facts[name]["loud"] - want) > .7: bad.append(f"{name}: {facts[name]['loud']:.1f} LUFS, wanted {want}")
    w = load(os.path.join(out, "wind_loop.wav"))[0]; found = sum(bool(measure("cut_loop", w[:-900 * k], RATE)[1]) for k in range(1, 21))
    print(f"the seam check itself: {found} of 20 badly cut loops found (a soft corner can slip through: listen to it twice in a row)")
    if found < 12: bad.append("the seam check is blind")
    print("\n".join(bad) or "OK"); return bad


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("demo", "check"): sys.exit(__doc__)
    if sys.argv[1] == "demo": os.makedirs(sys.argv[2], exist_ok=True); sys.exit(1 if demo(sys.argv[2]) else 0)
    sys.exit(1 if check(sys.argv[2])[1] else 0)
