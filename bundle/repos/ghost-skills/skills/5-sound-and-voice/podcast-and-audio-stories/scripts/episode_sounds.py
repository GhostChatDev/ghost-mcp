#!/usr/bin/env python3
"""Sounds for make_episode.py made from numbers: a small plucked theme, bell, tick, knock, steps, rain; and test voices.

  python3 episode_sounds.py demo OUT        writes each as OUT/<name>.wav and checks that none is silent or clipped

Needs Python 3.10 and numpy. The test voices come from ffmpeg when it has "flite" inside, else they only mumble.
"""
import math, os, shutil, subprocess, sys, wave
import numpy as np

SR = 44100


def save(path, a):
    a = np.atleast_2d(a.T).T
    with wave.open(path, "wb") as f:
        f.setnchannels(a.shape[1]); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def load(path):
    """Mono, at our speed."""
    try: f = wave.open(path)
    except (wave.Error, EOFError): sys.exit(f"{path} is no plain wav: ffmpeg -i in.mp3 -c:a pcm_s16le out.wav")
    with f:
        if f.getsampwidth() != 2: sys.exit(f"{path} is not 16 bit: ffmpeg -i in -c:a pcm_s16le out.wav")
        a, sr = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()).mean(1) / 32768, f.getframerate()
    if sr != SR and len(a):
        m = int(len(a) * SR / sr) // 2 * 2
        a = np.fft.irfft(np.fft.rfft(a), m) * m / len(a)
    return a


def pluck(f, length, bright=1.0):
    t = np.arange(int(length * SR)) / SR
    s = sum(np.sin(math.tau * f * h * (1 + .0002 * h * h) * t) * math.exp(-.55 * h / bright) * np.exp(-t * (1.1 + .55 * h)) for h in range(1, 10))
    return s * np.minimum(1, t / .004)


def theme(length=9.0):
    """Five soft bars that open like a question and come home on the last chord."""
    out, beat, rng = np.zeros(int((length + 2) * SR)), .36, np.random.default_rng(5)
    bars = [(146.8, 220, 293.7, 370), (123.5, 185, 293.7, 370), (98, 196, 293.7, 392), (110, 220, 277.2, 329.6), (146.8, 220, 293.7, 440)]
    tune = [587.3, 0, 554.4, 440, 0, 493.9, 587.3, 0, 493.9, 0, 440, 392, 0, 329.6, 440, 0, 587.3]
    def put(at, s, g):
        i = int((at + rng.uniform(0, .012)) * SR); s = s[:max(0, len(out) - i)]; out[i:i + len(s)] += s * g
    for k in range(int(length / beat)):
        b = bars[min(k // 4, 4)] if k < 17 else bars[4]
        if k > 16: break
        put(k * beat, pluck(b[(0, 2, 1, 3)[k % 4]], 2.4, .8), .5 if k % 4 == 0 else .3)
        if tune[k]: put(k * beat, pluck(tune[k], 1.8, 1.2), .34)
    for i, f in enumerate(bars[4]): put(17 * beat + i * .05, pluck(f, 3, .8), .45)
    out *= np.minimum(1, np.linspace(len(out) / SR / 1.2, 0, len(out)))
    return out / np.abs(out).max() * .7


def bell(f=392, length=3.6):
    t = np.arange(int(length * SR)) / SR
    s = sum(g * np.sin(math.tau * f * r * t + k) * np.exp(-t * d) for k, (r, g, d) in enumerate(((.5, .5, .7), (1, 1, 1.1), (1.19, .7, 1.5), (1.5, .4, 2), (2, .6, 2.4), (2.74, .3, 4), (4.1, .2, 7))))
    return s / np.abs(s).max() * .6 * np.minimum(1, t / .002)


def hits(times, f, body, length, seed=1, noise=.5):
    """Short knocks on something hollow: clock, door, shoes."""
    rng, out = np.random.default_rng(seed), np.zeros(int(length * SR))
    for k, at in enumerate(times):
        t = np.arange(int(.22 * SR)) / SR
        s = np.sin(math.tau * f * (1 + .12 * (k % 2)) * t) * np.exp(-t * body) + noise * rng.normal(0, 1, len(t)) * np.exp(-t * body * 5)
        i = int(at * SR); s = s[:max(0, len(out) - i)]; out[i:i + len(s)] += s * rng.uniform(.8, 1)
    return out / np.abs(out).max() * .5


def rain(length=6.0):
    rng, n = np.random.default_rng(3), int(length * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.fft.irfft(np.fft.rfft(rng.normal(0, 1, n)) * np.where(f < 200, f / 200, (200 / np.maximum(f, 200)) ** .55), n); s /= np.abs(s).max()
    for i in rng.integers(0, n - 2000, int(length * 16)):
        t = np.arange(1800) / SR; s[i:i + 1800] += rng.uniform(.08, .35) * np.sin(math.tau * rng.uniform(1400, 3800) * t) * np.exp(-t * 190)
    return s / np.abs(s).max() * .5


MADE = {"theme": theme, "bell": bell, "rain": rain,
        "tick": lambda n=6.0: hits(np.arange(.1, n - .2, .5), 2300, 110, n),
        "knock": lambda: hits((.05, .3, .5), 165, 30, .9),
        "steps": lambda: hits(np.arange(.05, 2.6, .53), 110, 55, 3, 4, .9)}


def voice(text, who, path):
    """A stand-in voice: who is 0 or 1."""
    if shutil.which("ffmpeg"):
        words = path + ".txt"
        with open(words, "w", encoding="utf-8") as fh: fh.write(text)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"flite=textfile={os.path.basename(words)}:voice={('slt', 'rms')[who]}", "-c:a", "pcm_s16le", os.path.basename(path)], capture_output=True, cwd=os.path.dirname(path) or ".")
        os.remove(words)
        if r.returncode == 0 and os.path.getsize(path) > 4000: return "flite"
    rng, bits, f0 = np.random.default_rng(len(text) + who), [np.zeros(2000)], (205, 118)[who]
    for w in text.split():
        for _ in range(max(1, len(w) // 3)):
            t = np.arange(int(SR * rng.uniform(.12, .19))) / SR; a, b = rng.uniform(300, 850), rng.uniform(900, 2300)
            s = sum(np.sin(math.tau * f0 * h * (1 - .1 * t) * t) * (math.exp(-((f0 * h - a) / 160) ** 2) + .5 * math.exp(-((f0 * h - b) / 220) ** 2)) for h in range(1, 20))
            bits.append(s * np.sin(np.pi * np.arange(len(t)) / len(t)) ** .6)
        bits.append(np.zeros(int(SR * (.25 if w[-1] in ".:!,?" else .02))))
    a = np.concatenate(bits); save(path, a / np.abs(a).max() * .5)
    return "mumble"


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo": sys.exit(__doc__)
    os.makedirs(sys.argv[2], exist_ok=True); ok = True
    for name, make in MADE.items():
        a = make(); save(os.path.join(sys.argv[2], name + ".wav"), a)
        top, end = np.abs(a).max(), np.abs(a[-50:]).max()
        good = .2 < top < .95 and (end < .02 or name == "rain"); ok &= good
        print(f"{name:6} {len(a) / SR:4.1f} s  peak {top:.2f}  end {end:.3f}  {'good' if good else 'RED'}")
    sys.exit(0 if ok else 1)
