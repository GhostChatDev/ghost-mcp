#!/usr/bin/env python3
"""Mix voice, music and effects so that every word is heard, then check the levels.

  python3 scripts/mix.py demo    OUT_FOLDER                               three made-up tracks, mixed and checked
  python3 scripts/mix.py mix     OUT_FOLDER voice.wav music.wav [fx.wav]  [--duck 10] [--loud -14]
  python3 scripts/mix.py measure sound.wav                                loudness and highest peak

All WAV files 16 or 24 bit with the same rate (48000 is best). Change others first:
  ffmpeg -i in.mp3 -ar 48000 -ac 2 -c:a pcm_s16le out.wav
Writes mix.wav, mix.png (what happens when) and says what is wrong. Exit code 1 if something is.
Python 3.10+, numpy, Pillow. Loudness is measured as in ITU-R BS.1770 (LUFS).
"""
import argparse, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VOICE, MUSIC, EFFECTS = -16.0, -22.0, -20.0     # loudness of each track alone, before the whole is set
STEP = 0.01                                     # the turning down is counted in steps of 10 ms
db = lambda x: 20 * np.log10(np.maximum(np.abs(x), 1e-9))
gain = lambda d: 10 ** (np.asarray(d) / 20)
round_up = lambda n: -(-n // 65536) * 65536              # lengths that are quick to count with


def load(path):
    try:
        with wave.open(str(path), "rb") as f:
            rate, channels, size, raw = f.getframerate(), f.getnchannels(), f.getsampwidth(), f.readframes(f.getnframes())
    except OSError:
        sys.exit(f"Stopped: cannot open {path}")
    except (wave.Error, EOFError):
        sys.exit(f"Stopped: {path} is no 16 or 24 bit WAV. See the ffmpeg line at the top of this file.")
    if not raw:
        sys.exit(f"Stopped: {path} holds no sound")
    if size == 2:
        x = np.frombuffer(raw, "<i2") / 32768.0
    elif size == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        x = ((b[:, 0] << 8 | b[:, 1] << 16 | b[:, 2] << 24) >> 8) / 8388608.0
    else:
        sys.exit(f"{path}: only 16 or 24 bit WAV. See the ffmpeg line at the top of this file.")
    x = x.reshape(-1, channels)[:, :2]
    return rate, np.repeat(x, 2, 1) if x.shape[1] == 1 else x


def save(path, rate, x):
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, rate, 0, "NONE", ""))
        f.writeframes((np.clip(x, -1, 1) * 32767).round().astype("<i2").tobytes())


def band(x, rate, low=0, high=1e9):
    """Keep what lies between two pitches, in Hz, with soft edges."""
    f = np.fft.rfftfreq(len(x), 1 / rate) + 1e-6
    keep = 1 / np.sqrt(1 + (low / f) ** 6) / np.sqrt(1 + (f / high) ** 6)
    return np.fft.irfft(np.fft.rfft(x) * keep, len(x))


def heard(x, rate):
    """The two filters of BS.1770: how strongly the ear takes each pitch."""
    n = round_up(len(x) + rate // 2)
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(n, 1 / rate) / 48000)
    curve = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z * z) \
        / (1 - 1.69065929318241 * z + 0.73248077421585 * z * z) \
        * (1 - 2 * z + z * z) / (1 - 1.99004745483398 * z + 0.99007225036621 * z * z)
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * curve[:, None], n, axis=0)[:len(x)]


def blocks(x, rate, long=0.4, step=0.1):
    """Power of each block of 0.4 s, one every 0.1 s."""
    total = np.vstack([[0, 0], np.cumsum(heard(x, rate) ** 2, axis=0)]).sum(1)
    n, starts = int(long * rate), (np.arange(0, max(1, len(x) / rate - long + 1e-6), step) * rate).astype(int)
    return (total[np.minimum(starts + n, len(x))] - total[starts]) / n


def lufs(x, rate):
    p = blocks(x, rate)
    p = p[p > 10 ** ((-70 + 0.691) / 10)]
    if not len(p):
        return -99.0
    p = p[p > p.mean() / 10]
    return float(-0.691 + 10 * np.log10(p.mean()))


def peak(x):
    """Highest point in dB, also between the samples (4 times finer)."""
    n = round_up(len(x))
    return float(db(np.fft.irfft(np.fft.rfft(x, n, axis=0), 4 * n, axis=0) * 4).max())


def speaks(voice, rate):
    """For each 10 ms: is somebody speaking? Gaps under 0.4 s count as speech, so music does not pump."""
    n = int(STEP * rate)
    p = band(voice.mean(1), rate, 120, 6000)[:len(voice) // n * n].reshape(-1, n)
    level = db(np.sqrt(np.convolve((p ** 2).mean(1), np.ones(5) / 5, "same")))
    on = level > max(-55, np.percentile(level, 95) - 26)
    at = np.flatnonzero(on)
    for a, b in zip(at[:-1], at[1:]):
        if b - a < 0.4 / STEP:
            on[a:b] = True
    return on


def duck(on, depth, down=0.25, up=0.7):
    """Curve in dB. It is already down when the first word comes and rises slowly after the last."""
    g = np.where(on, -float(depth), 0.0)
    for i in range(1, len(g)):
        g[i] = min(g[i], g[i - 1] + depth * STEP / up)
    for i in range(len(g) - 2, -1, -1):
        g[i] = min(g[i], g[i + 1] + depth * STEP / down)
    return g


def limit(x, rate, top=-1.5):
    """Turns single high points down softly, some 5 ms before and after them."""
    need = np.minimum(1, gain(top) / np.maximum(np.abs(x).max(1), 1e-9))
    n = int(0.005 * rate)
    parts = np.pad(need, (0, -len(need) % n), constant_values=1).reshape(-1, n).min(1)     # lowest in each 5 ms
    low = np.min([np.pad(parts, 2, constant_values=1)[i:i + len(parts)] for i in range(1, 4)], axis=0)
    return x * np.interp(np.arange(len(x)), (np.arange(len(parts)) + 0.5) * n, low)[:, None]


def fade(x, rate, into=0.01, out=0.01):
    x, a, b = x.copy(), max(1, int(into * rate)), max(1, int(out * rate))
    x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None] ** 2
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None] ** 2
    return x


def mix(voice, music, fx, rate, depth, loud):
    n = max(len(voice) + int(1.5 * rate), len(fx))       # the music may ring on after the last word
    fit = lambda x: np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0)))
    level = lambda x, to: x * gain(np.clip(to - lufs(x, rate), -60, 40)) if x.any() else x
    voice = fit(fade(level(voice, VOICE), rate))
    music = fade(fit(level(music, MUSIC)), rate, 0.3, 1.5)
    fx = fade(fit(level(fx, EFFECTS)), rate)
    on = speaks(voice, rate)
    curve = duck(on, depth)
    times = np.arange(n) / rate
    under = music * gain(np.interp(times, (np.arange(len(curve)) + 0.5) * STEP, curve))[:, None]
    parts = [voice, under, fx * gain(0.4 * np.interp(times, np.arange(len(curve)) * STEP, curve))[:, None]]
    whole = sum(parts)
    for _ in range(3):                                   # set the loudness, tame the peaks, look again
        k = gain(loud - lufs(whole, rate))
        whole, parts = limit(whole * k, rate), [p * k for p in parts]
    return whole, parts, on, curve


def check(whole, parts, on, rate, loud, depth):
    """Numbers for a person, and a list of what is wrong."""
    wide = lambda m: np.pad(np.repeat(m, int(STEP * rate))[:len(whole)], (0, max(0, len(whole) - len(m) * int(STEP * rate))))
    talk = wide(on)
    calm = np.convolve(on, np.ones(int(1.5 / STEP)), "same") < 0.5       # pauses, away from the words
    calm[:int(0.5 / STEP)] = calm[-int(2 / STEP):] = False               # and from the fades of the music
    calm = wide(calm)
    part = lambda x, m: lufs(x[m], rate) if m.sum() > rate // 2 else None
    v, m, f = part(parts[0], talk), part(parts[1], talk), part(parts[2], talk)
    free = part(parts[1], calm)
    facts = {"loudness of the whole": lufs(whole, rate), "highest peak": peak(whole), "voice above music": v and m and v - m,
             "voice above effects": v and f and f > -60 and v - f or None, "music comes back by": free and m and free - m,
             "loudest end": float(db(np.concatenate([whole[:48], whole[-48:]])).max())}
    mono = lufs(np.repeat(whole.mean(1, keepdims=True), 2, 1), rate) - facts["loudness of the whole"]
    facts["lost on one speaker"] = -mono
    low = lambda key, least: facts[key] is not None and facts[key] < least
    wrong = [text for bad, text in [
        (abs(facts["loudness of the whole"] - loud) > 0.5, f"The whole is not at {loud:g} LUFS."),
        (facts["highest peak"] > -1, "A peak is over -1 dB: it can crackle on phones."),
        (low("voice above music", 12), "Music is too loud under the voice: use a bigger --duck."),
        (low("voice above effects", 4), "Effects cover the voice: turn them down or move them into a pause."),
        (depth >= 6 and low("music comes back by", 4), "The music does not come back in the pauses."),
        (facts["loudest end"] > -50, "The start or end is not silent: a click can be heard."),
        (-mono > 3, "Much is lost on a phone with one speaker: the sides cancel each other.")] if bad]
    return facts, wrong


def picture(path, whole, parts, curve, rate, loud):
    W, H, L = 1400, 760, 150
    img, font = Image.new("RGB", (W, H), "#13201f"), ImageFont.load_default(19)
    d, long = ImageDraw.Draw(img), len(whole) / rate
    x_of = lambda t: L + t / long * (W - L - 30)
    for row, (name, x, color) in enumerate(zip(("Voice", "Music", "Effects", "All"), [*parts, whole],
                                               ("#f4c95d", "#63c7b2", "#ef7b6c", "#e8efe9"))):
        mid = 85 + row * 140
        cuts = np.array_split(np.abs(x).max(1), W - L - 30)
        for i, c in enumerate(cuts):
            h = c.max() * 62
            d.line((L + i, mid - h, L + i, mid + h), fill=color)
        d.text((20, mid - 12), name, font=font, fill=color)
        if name == "Music":                              # the curve: high is open, low is turned down
            line = [(x_of(i * STEP), mid - 62 - g * 5) for i, g in enumerate(curve)]
            d.line(line, fill="white", width=2)
            d.text((W - 32, mid + 40), "white line: turned down under the voice", font=font, fill="white", anchor="ra")
    y_of = lambda v: 600 + (-8 - np.clip(v, -38, -8)) * 4
    short = -0.691 + 10 * np.log10(np.maximum(blocks(whole, rate, 1.0), 1e-9))
    d.line([(x_of(0.5 + i * 0.1), y_of(v)) for i, v in enumerate(short)], fill="#e8efe9", width=3)
    d.line((L, y_of(loud), W - 30, y_of(loud)), fill="#f4c95d")
    d.text((20, y_of(loud) - 12), f"{loud:g} LUFS", font=font, fill="#f4c95d")
    for s in range(0, int(long) + 1, max(1, int(long / 14))):
        d.text((x_of(s), H - 30), f"{s} s", font=font, fill="#8fa5a0", anchor="ma")
    img.save(path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("job", choices=["demo", "mix", "measure"])
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--duck", type=float, default=10, help="how far music goes down under the voice, in dB: 6 to 15")
    p.add_argument("--loud", type=float, default=-14, help="loudness of the whole: -14 for the web, -16 for spoken shows")
    a = p.parse_args()
    if a.job == "measure":
        rate, x = load(a.paths[0])
        print(f"{len(x) / rate:.2f} s, {lufs(x, rate):.1f} LUFS, highest peak {peak(x):.1f} dB")
        return
    out = a.paths[0]
    out.mkdir(parents=True, exist_ok=True)
    if a.job == "demo":
        sys.dont_write_bytecode = True
        import make_sounds
        rate, a.paths = make_sounds.RATE, [out, *make_sounds.scene(out)]
    tracks = [load(x) for x in a.paths[1:4]]
    if len(tracks) < 2 or len({t[0] for t in tracks}) != 1:
        sys.exit("Stopped: give a voice and a music WAV of the same rate, and effects if there are any. Here: " + ", ".join(f"{p.name} {t[0]}" for p, t in zip(a.paths[1:4], tracks)))
    rate = tracks[0][0]
    fx = tracks[2][1] if len(tracks) > 2 else np.zeros((rate, 2))
    whole, parts, on, curve = mix(tracks[0][1], tracks[1][1], fx, rate, a.duck, a.loud)
    save(out / "mix.wav", rate, whole)
    picture(out / "mix.png", whole, parts, curve, rate, a.loud)
    facts, wrong = check(load(out / "mix.wav")[1], parts, on, rate, a.loud, a.duck)
    for name, value in facts.items():
        print(f"{name:>22}: {'-' if value is None else f'{value:.1f}'}")
    if a.job == "demo":                                  # the check must see a bad mix too
        flat = mix(tracks[0][1], tracks[1][1], fx, rate, 0, a.loud)
        if not any("Music is too loud" in w for w in check(flat[0], *flat[1:3], rate, a.loud, 0)[1]):
            sys.exit("The check did not hear that the music covers the voice.")
    print("\n".join(wrong) if wrong else "The mix is clean.")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
