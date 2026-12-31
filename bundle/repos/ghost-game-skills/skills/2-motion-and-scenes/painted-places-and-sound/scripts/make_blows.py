#!/usr/bin/env python3
"""Fight sounds from nothing, standard library only.
  python3 make_blows.py make OUT    writes the .wav files and measures them, ends in PASS or FAIL
  python3 make_blows.py check OUT   measures the files again
"""
import math, os, random, sys, wave
from array import array

RATE = 32000
STEP = 1.0 / 60.0

# ---------------------------------------------------------------- voices
def noise_source(seed):
    r = (seed & 0x7FFF) or 0x4A35
    held = 1.0
    def tick():
        nonlocal r, held
        bit = (r ^ (r >> 1)) & 1
        r = (r >> 1) | (bit << 14)
        held = (r & 255) / 127.5 - 1.0
        return held
    return tick

def voice(out, wav, length, f0, f1=0.0, bend=12.0, vol=1.0, at=0.0, attack=0.002, release=0.01, decay=0.0,
          lp=0.0, lp1=0.0, hp=0.0, drive=0.0, duty=0.5, vib_hz=0.0, vib=0.0, seed=0x4A35):
    """One wave with a falling or rising pitch, two low-passes, a high-pass and an envelope. Adds into out."""
    start, n = int(at * RATE), int(length * RATE)
    if len(out) < start + n:
        out.extend([0.0] * (start + n - len(out)))
    tick, held = noise_source(seed), 1.0
    phase = lo1 = lo2 = hlo = 0.0
    step = k = 0.0
    for i in range(n):
        t = i / RATE
        if i % 32 == 0:
            f = f0 if not f1 else f1 + (f0 - f1) * math.exp(-bend * t)
            if vib:
                f *= 2.0 ** (vib * math.sin(2 * math.pi * vib_hz * t) / 12.0)
            step = min(f / RATE, 1.0 if wav == "noise" else 0.45)
            cut = lp if not lp1 else lp1 + (lp - lp1) * math.exp(-bend * t)
            k = 1.0 - math.exp(-2 * math.pi * cut / RATE) if cut else 1.0
        phase += step
        wrapped = phase >= 1.0
        phase -= int(phase)
        if wav == "sine":
            s = math.sin(2 * math.pi * phase)
        elif wav == "tri":
            s = 1.0 - 4.0 * abs((phase + 0.25) % 1.0 - 0.5)
        elif wav == "saw":
            s = 2.0 * phase - 1.0
        elif wav == "pulse":
            s = (1.0 if phase < duty else -1.0) - (2 * duty - 1)
        else:
            if wrapped:
                held = tick()
            s = held
        lo1 += k * (s - lo1)
        lo2 += k * (lo1 - lo2)
        s = lo2
        if hp:
            hlo += (1.0 - math.exp(-2 * math.pi * hp / RATE)) * (s - hlo)
            s -= hlo
        if drive:
            s = math.tanh(s * (1 + drive))
        e = vol * (math.exp(-decay * t) if decay else 1.0)
        e *= min(1.0, t / attack) if attack else 1.0
        e *= min(1.0, (length - t) / release) if release else 1.0
        out[start + i] += s * e

def modes(out, f0, parts, decay, length, at=0.0, vol=1.0):
    """Struck things: each [ratio, loud] is one ringing resonator."""
    start, n = int(at * RATE), int(length * RATE)
    if len(out) < start + n:
        out.extend([0.0] * (start + n - len(out)))
    for ratio, loud in parts:
        f = f0 * ratio
        if f >= 0.45 * RATE:
            continue
        q, w = math.exp(-decay / RATE), 2 * math.pi * f / RATE
        c, a, b = 2 * q * math.cos(w), 0.0, -loud * math.sin(w) / q
        for i in range(n):
            s = c * a - q * q * b
            b, a = a, s
            out[start + i] += s * vol * min(1.0, (n - i) / (0.01 * RATE))

def grains(out, rng, count, t0, t1, f0, f1, vol):
    for i in range(count):
        w = (i + rng.random()) / count
        at = t0 + (t1 - t0) * (w * w * 0.5 + w * 0.5)          # dense first
        voice(out, "noise", 0.012, f0 * (f1 / f0) ** rng.random(), at=at, decay=300, hp=900,
              vol=vol * rng.uniform(0.45, 1.0) * (1 - 0.75 * w), seed=rng.randrange(1, 32767))

# ---------------------------------------------------------------- measuring
def loudness(x):
    """RMS of the strongest 50 ms, with the deep end turned down (as small speakers do)."""
    low, k = 0.0, 1.0 - math.exp(-2 * math.pi * 180 / RATE)
    sq = []
    for v in x:
        low += k * (v - low)
        sq.append((v - 0.8 * low) ** 2)
    win, total, best = int(0.05 * RATE), 0.0, 0.0
    for i, v in enumerate(sq):
        total += v
        if i >= win:
            total -= sq[i - win]
        best = max(best, total)
    return math.sqrt(best / win)

def peak_time(x, win=0.005):
    n = int(win * RATE)
    rms = [sum(v * v for v in x[i:i + n]) for i in range(0, max(len(x) - n, 1), n // 2)]
    return (rms.index(max(rms)) * (n // 2) + n / 2) / RATE

def heard_length(x):
    top = max(map(abs, x))
    for i in range(len(x) - 1, 0, -1):
        if abs(x[i]) > top * 0.03:
            return i / RATE
    return 0.0

def low_energy(x, cut=200.0):
    a = b = e = 0.0
    k = 1.0 - math.exp(-2 * math.pi * cut / RATE)
    for v in x:
        a += k * (v - a)
        b += k * (a - b)
        e += b * b
    return e

def high_share(x, cut=300.0):
    low, e, total = 0.0, 0.0, 1e-12
    k = 1.0 - math.exp(-2 * math.pi * cut / RATE)
    for v in x:
        low += k * (v - low)
        e += (v - low) ** 2
        total += v * v
    return e / total

def crossings(x):
    return sum(1 for a, b in zip(x, x[1:]) if (a < 0) != (b < 0)) / max(len(x) / RATE, 1e-9)

def deep_part(x, cut=250.0):
    a = b = 0.0
    k = 1.0 - math.exp(-2 * math.pi * cut / RATE)
    out = []
    for v in x:
        a += k * (v - a)
        b += k * (a - b)
        out.append(b)
    return out

def pulses(x, win=0.01):
    """How many separate beats one hears: rises above 40 % of the top after a fall below 15 %."""
    n = int(win * RATE)
    env = [math.sqrt(sum(v * v for v in x[i:i + n]) / n) for i in range(0, len(x) - n, n)]
    top, count, quiet = max(env), 0, True
    for v in env:
        if quiet and v > 0.4 * top:
            count, quiet = count + 1, False
        elif v < 0.15 * top:
            quiet = True
    return count

def strongest_near(x, f, spread=0.05):
    """The strongest frequency within +-5 % of f (Goertzel), from 0.15 to 0.55 s."""
    part = x[int(0.15 * RATE):int(0.55 * RATE)]
    best = (0.0, f)
    for i in range(-25, 26):
        g = f * (1 + spread * i / 25)
        c = 2 * math.cos(2 * math.pi * g / RATE)
        s1 = s2 = 0.0
        for v in part:
            s1, s2 = v + c * s1 - s2, s1
        best = max(best, (s1 * s1 + s2 * s2 - c * s1 * s2, g))
    return best[1]

def finish(x, loud, squash=0.0):
    low, k = 0.0, 1.0 - math.exp(-2 * math.pi * 25 / RATE)
    y = []
    for v in x:
        low += k * (v - low)
        y.append(v - low)
    if squash:
        top = max(map(abs, y)) or 1.0
        y = [math.tanh(v / top * (1 + squash)) for v in y]
    a, b = int(0.0015 * RATE), int(0.012 * RATE)
    for i in range(min(a, len(y))):
        y[i] *= i / a
    for i in range(min(b, len(y))):
        y[-1 - i] *= i / b
    gain = loud / (loudness(y) or 1.0)
    gain = min(gain, 0.95 / (max(map(abs, y)) or 1.0))      # only a ceiling: a floor would break the balance
    return [v * gain for v in y]

def mix(*layers):
    out = [0.0] * max(len(x) for x in layers)
    for x in layers:
        for i, v in enumerate(x):
            out[i] += v
    top = max(map(abs, out))
    return [v * min(1.0, 0.97 / top) for v in out] if top else out

# ---------------------------------------------------------------- a blow of four layers
# weight 1 light, 2 mid, 3 heavy
def crack(w):
    x = []
    hp, dec, length = (2600, 1500, 900)[w - 1], (150, 100, 74)[w - 1], (0.035, 0.05, 0.075)[w - 1]
    voice(x, "noise", length, 22000, attack=0.0004, hp=hp, decay=dec)
    wav, f0, f1, bend, ln = (("sine", 1900, 620, 220, 0.014), ("tri", 1300, 330, 170, 0.024), ("pulse", 900, 170, 120, 0.035))[w - 1]
    voice(x, wav, ln, f0, f1, bend, vol=0.8, attack=0.0004, duty=0.3, release=0.004)
    if w >= 3:
        voice(x, "noise", 0.03, 22000, at=0.013, attack=0.0004, hp=hp, decay=dec, vol=0.7, seed=77)
    return finish(x, (0.09, 0.115, 0.15)[w - 1], (0.6, 1.0, 1.6)[w - 1])

def body(w):
    x = []
    f0, f1, bend, dec = ((520, 210, 60, 38), (330, 104, 42, 19), (250, 68, 30, 11))[w - 1]
    length, at, drive = (0.1, 0.21, 0.38)[w - 1], (0.002, 0.003, 0.004)[w - 1], 0.8 if w == 3 else 0.0
    voice(x, "sine", length, f0, f1, bend, at=at, decay=dec, drive=drive)
    if w >= 2:
        a, b = ((660, 200), (420, 130))[w - 2]
        voice(x, "tri", length * 0.7, a, b, bend, at=at, decay=dec * 1.4, vol=0.45)   # for phone speakers
    if w >= 3:
        voice(x, "noise", 0.12, 18000, at=at, lp=1100, lp1=260, decay=22, vol=0.6, bend=30)
    return finish(x, (0.11, 0.15, 0.22)[w - 1], (0.6, 1.0, 1.4)[w - 1])

def tail(w):
    x = []
    lp, lp1 = ((2600, 900), (2400, 600), (2100, 350))[w - 1]
    voice(x, "noise", (0.12, 0.28, 0.62)[w - 1], 20000, lp=lp, lp1=lp1, hp=(300, 200, 120)[w - 1], bend=8,
          decay=(32, 15, 7.5)[w - 1], seed=1234)
    if w >= 3:
        voice(x, "noise", 0.06, 20000, at=0.115, lp=2000, hp=200, decay=50, vol=0.4, seed=99)
    return finish(x, (0.035, 0.05, 0.075)[w - 1])

def material(name, w):
    x, rng, big = [], random.Random(sum(map(ord, name)) + w), w >= 3
    if name == "stone":
        modes(x, 640 if big else 1320, [(1, 1), (1.58, .8), (2.24, .6), (3.1, .4), (4.3, .25)], 42 if big else 62, 0.16, at=0.0015)
        voice(x, "noise", 0.03, 24000, at=0.0015, hp=2500, decay=120, vol=0.5, seed=5)
        grains(x, rng, 12 if big else 4, 0.02, 0.2 if big else 0.08, 3000, 14000, 0.35)
    elif name == "wood":
        modes(x, 330 if big else 640, [(1, 1), (2.57, .6), (4.2, .35)], 19 if big else 24, 0.2, at=0.0015)
        voice(x, "noise", 0.02, 20000, at=0.0015, lp=4000, decay=160, vol=0.4, seed=6)
    elif name == "metal":
        modes(x, 690 if big else 1480, [(1, 1), (1.007, .8), (1.53, .6), (2.76, .45), (2.78, .4), (5.4, .2)],
              6.5 if big else 10, 0.7 if big else 0.4, at=0.0015)
        voice(x, "noise", 0.025, 24000, at=0.0015, hp=3000, decay=150, vol=0.5, seed=7)
    else:                                                    # cloth: no ring
        voice(x, "noise", 0.11, 16000, at=0.0015, lp=900 if big else 850, lp1=300 if big else 330, bend=25, decay=30)
        voice(x, "sine", 0.09, 260, 130, 30, at=0.0015, decay=35, vol=0.6)
    loud = {"stone": (.125, .145), "wood": (.145, .16), "metal": (.12, .14), "cloth": (.12, .15)}[name][big]
    return finish(x, loud)

MATERIALS = ("stone", "wood", "metal", "cloth")

def blow(w, name="stone"):
    return mix(crack(w), body(w), material(name, w), tail(w))

# Which sound an event gets. What happened (blocked, parried) is asked BEFORE what was hit.
def sound_for(material_name="stone", weight=1, result="hit"):
    if result in ("block", "parry"):
        return result
    if material_name not in MATERIALS:
        print("note: unknown material '%s', using stone" % material_name)
        material_name = "stone"
    return "blow_%s_%d" % (material_name, weight)

def block():
    x = []
    voice(x, "sine", 0.14, 150, 82, 30, decay=24)
    modes(x, 290, [(1, .7), (2.57, .35)], 46, 0.12)
    voice(x, "noise", 0.08, 14000, lp=800, decay=40, vol=0.6, seed=8)
    return finish(x, 0.12, 0.8)

# ---------------------------------------------------------------- whoosh, scheduled from the hit
# (peak attack seconds, low-pass opening from/to, high-pass, low-pass closing from/to, total length, loudness)
AIR = ((0.05, 1500, 11000, 1300, 12650, 2200, 0.13, 0.05), (0.075, 1000, 8500, 750, 9775, 1500, 0.18, 0.07),
       (0.12, 600, 6000, 380, 6900, 900, 0.27, 0.095))

def whoosh(n):
    attack, a0, a1, hp, c0, c1, length, loud = AIR[n - 1]
    x = []
    # the swell: the filter opens and the level climbs, fastest at the end
    noise, lo1, lo2, hlo = noise_source(321 + n), 0.0, 0.0, 0.0
    for i in range(int(length * RATE)):
        t = i / RATE
        if t < attack:
            u = t / attack
            cut, e = a0 * (a1 / a0) ** u, u ** 2.5
        else:
            u = (t - attack) / (length - attack)
            cut, e = c0 * (c1 / c0) ** u, (1 - u) ** 3
        k = 1.0 - math.exp(-2 * math.pi * cut / RATE)
        s = noise()
        lo1 += k * (s - lo1)
        lo2 += k * (lo1 - lo2)
        hlo += (1.0 - math.exp(-2 * math.pi * hp / RATE)) * (lo2 - hlo)
        x.append((lo2 - hlo) * e)
    return finish(x, loud)

def resample(x, pitch):
    out = []
    for i in range(int(len(x) / pitch)):
        p = i * pitch
        j = int(p)
        out.append(x[j] + (x[min(j + 1, len(x) - 1)] - x[j]) * (p - j))
    return out

def swing_pitch(startup):
    return min(1.2, max(0.85, (8.0 / startup) ** 0.15))

def fitting_whoosh(startup, peaks):
    """The biggest whoosh whose climb still fits into the wind-up."""
    fits = [n for n in peaks if peaks[n] / swing_pitch(startup) / STEP <= startup - 2]
    return max(fits) if fits else min(peaks)

def place_swing(sound, peak, startup):
    """A timeline that begins when the move begins; the hit is at step `startup`."""
    pitch = swing_pitch(startup)
    x = resample(sound, pitch)
    start = startup - 2.0 - peak / pitch / STEP
    cut = int(max(0.0, -start) * STEP * RATE)                # a late start plays from inside the sound
    return [0.0] * int(max(0.0, start) * STEP * RATE) + x[cut:]

# ---------------------------------------------------------------- repel, warnings, feet
NOTES = {"D6": 1174.66, "E6": 1318.51, "G6": 1567.98, "A6": 1760.0, "C7": 2093.0, "D7": 2349.32}
LADDER = ("D6", "E6", "G6", "A6", "C7", "D7")      # use your own tune's scale here

def repel(n):
    n = min(max(n, 1), len(LADDER))
    ring = NOTES[LADDER[n - 1]]
    x = []
    voice(x, "noise", 0.012, 28000, hp=3500, decay=250, vol=0.7, seed=11)
    voice(x, "noise", 0.05, 24000, hp=1500, lp=8000, decay=70, vol=0.5, seed=12)
    voice(x, "sine", 0.1, 240, 95, 40, decay=30, vol=0.7)
    modes(x, ring / 2, [(1, .5), (2.71, .3), (4.9, .15)], 22, 0.25)
    long_vol = 0.95 + 0.19 * (n - 1) / 5
    modes(x, ring, [(1, 1), (1.0035, .7), (1.503, .35), (2.137, .25), (2.142, .2), (2.94, .14), (3.86, .1),
                    (5.05, .07), (6.4, .05)], 5.2, 1.2, vol=0.35 * long_vol)
    return finish(x, 0.17 * 10 ** (0.25 * (n - 1) / 20))

def warning(kind):
    x = []
    if kind == "thrust":                     # one rise
        voice(x, "saw", 0.45, 98, 196, 2.2, attack=0.1, release=0.05, lp=900, lp1=2600)
        voice(x, "sine", 0.45, 65, 98, 2.2, attack=0.1, release=0.05, vol=0.5)
    elif kind == "sweep":                    # three beats
        for i in range(3):
            at = i * 0.17
            voice(x, "sine", 0.08, 110, 82, 30, at=at, decay=30)
            voice(x, "noise", 0.05, 16000, at=at, lp=2500, decay=80, vol=0.35, seed=20 + i)
            voice(x, "sine", 0.08, 330, 247, 30, at=at, decay=35, vol=0.8)
    else:                                    # grab: a low growl that wobbles and sinks
        voice(x, "saw", 0.62, 73, 55, 3, drive=2, attack=0.06, release=0.1, lp=900, vib_hz=11, vib=1.0)
        voice(x, "saw", 0.62, 311, 233, 3, drive=2, attack=0.06, release=0.1, lp=1400, vib_hz=11, vib=1.0, vol=0.6)
        voice(x, "sine", 0.62, 52, 46, 3, attack=0.06, release=0.1, vol=0.6)
    return finish(x, 0.13)

GROUNDS = ("stone", "wood", "metal", "wet", "earth", "grass", "sand", "snow", "water")

def step(ground, brother=0):
    if ground not in GROUNDS:
        print("note: unknown ground '%s', using stone" % ground)
        ground = "stone"
    rng = random.Random(sum(map(ord, ground)) * 31 + brother * 7919)
    p = 2 ** (rng.uniform(-0.9, 0.9) / 12) if brother else 1.0
    d = rng.uniform(0.9, 1.12) if brother else 1.0
    seed = rng.randrange(1, 32767)
    x = []
    def puff(at=0.0, length=0.05, lp=0.0, hp=0.0, decay=80.0, vol=1.0):
        voice(x, "noise", length, 20000 * p, at=at, lp=lp, hp=hp, decay=decay / d, vol=vol, seed=seed + int(at * 1000))
    def thump(a, b, vol=1.0):
        voice(x, "sine", 0.07, a * p, b * p, 40, decay=45 / d, vol=vol)
    if ground == "stone":
        modes(x, 1150 * p, [(1, .5), (1.58, .35), (2.24, .2)], 110 / d, 0.03); thump(190, 95); puff(0.034, 0.03, hp=2000, vol=0.25)
    elif ground == "wood":
        modes(x, 235 * p, [(1, 1), (2.57, .5), (4.2, .2)], 40 / d, 0.12); puff(0.036, 0.03, lp=3000, vol=0.25)
    elif ground == "metal":
        modes(x, 820 * p, [(1, .7), (1.007, .5), (2.76, .4), (5.4, .2)], 18 / d, 0.3); thump(210, 110, 0.6)
    elif ground == "wet":
        modes(x, 1050 * p, [(1, .4), (1.58, .25)], 120 / d, 0.03); thump(180, 90); puff(0, 0.09, hp=2600, decay=40, vol=0.5)
        for i in range(3):
            f = rng.uniform(700, 1500)
            voice(x, "sine", 0.025, f, f * 1.7, 90, at=0.02 + 0.025 * i, decay=120, vol=0.3)
    elif ground == "earth":
        puff(0, 0.07, lp=1500, decay=55); thump(140, 70)
        grains(x, rng, 5, 0.01, 0.1, 1500, 6000, 0.3)
    elif ground == "grass":
        for i in range(5):
            puff(0.014 * i, 0.03, lp=8500, hp=2600, decay=90, vol=0.6)
        thump(125, 72, 0.25)
    elif ground == "sand":
        puff(0, 0.08, lp=5000, hp=600, decay=45); puff(0.05, 0.09, lp=4000, hp=500, decay=40, vol=0.6); thump(115, 66, 0.4)
    elif ground == "snow":
        for i in range(22):
            modes(x, rng.uniform(480, 1150) * p, [(1, .5), (1.7, .35)], 400, 0.012, at=0.17 * i / 22 + rng.uniform(0, 0.004))
        puff(0, 0.17, lp=3500, decay=20, vol=0.2)
    else:                                                    # water
        puff(0, 0.05, lp=3000, decay=60); puff(0.012, 0.2, hp=1800, decay=18, vol=0.5)
        for i in range(6):
            f = rng.uniform(380, 900)
            voice(x, "sine", 0.03, f, f * 1.8, 80, at=0.03 + 0.03 * i, decay=100, vol=0.4)
    return finish(x, rng.uniform(0.042, 0.055))

# ---------------------------------------------------------------- files
def save(path, x):
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes(array("h", (int(max(-1.0, min(1.0, v)) * 32767) for v in x)).tobytes())

def load(path):
    with wave.open(path, "rb") as f:
        a = array("h", f.readframes(f.getnframes()))
    return [v / 32767 for v in a]

NAMES = ("light", "mid", "heavy")
STARTUPS = (5, 9, 14, 24)
KINDS = ("thrust", "sweep", "grab")

def make(out):
    os.makedirs(out, exist_ok=True)
    w = lambda name, x: save(os.path.join(out, name + ".wav"), x)
    for i, name in enumerate(NAMES):
        w("blow_" + name, blow(i + 1))
    for m in MATERIALS:
        w("mid_on_" + m, blow(2, m))
    w("block", block())
    air = {n: whoosh(n) for n in (1, 2, 3)}
    for n, x in air.items():
        w("whoosh_%d" % n, x)
    peaks = {n: peak_time(x) for n, x in air.items()}
    for startup in STARTUPS:
        n = fitting_whoosh(startup, peaks)
        swing = place_swing(air[n], peaks[n], startup)
        w("swing_%02d_air" % startup, swing)
        hit = blow(1 if startup < 8 else 2 if startup < 20 else 3)
        w("swing_%02d_full" % startup, mix(swing, [0.0] * int(startup * STEP * RATE) + hit))
    for n in range(1, len(LADDER) + 1):
        w("repel_%d" % n, repel(n))
    for k in KINDS:
        w("warn_" + k, warning(k))
    for g in GROUNDS:
        for i in range(4):
            w("step_%s_%d" % (g, i + 1), step(g, i))

def check(out):
    bad, seen = [], [0]
    def ok(yes, what):
        seen[0] += 1
        if not yes:
            bad.append(what)
    get = lambda name: load(os.path.join(out, name + ".wav"))
    every = sorted(f[:-4] for f in os.listdir(out) if f.endswith(".wav"))
    ok(len(every) >= 60, "files are missing: %d" % len(every))
    for name in every:
        x = get(name)
        ok(max(map(abs, x)) <= 0.99 and abs(x[0]) < 0.02 and abs(x[-1]) < 0.02, name + ": clips, or does not start and end at zero")
    blows = [get("blow_" + n) for n in NAMES]
    for i, x in enumerate(blows):
        print("  %-6s loudness %.3f  low end %6.1f  length %.2f s  peak at %2.0f ms" %
              (NAMES[i], loudness(x), low_energy(x), heard_length(x), peak_time(x) * 1000))
        ok(peak_time(x) <= 0.03, NAMES[i] + ": the hit comes late")
        ok(high_share(x) > 0.25, NAMES[i] + ": nothing for a phone speaker")
    for a, b, n in zip(blows, blows[1:], NAMES[1:]):
        ok(20 * math.log10(loudness(b) / loudness(a)) > 1.2, n + ": not 1.2 dB louder than the one below")
        ok(low_energy(b) > 1.3 * low_energy(a), n + ": not 1.3 times more low end")
        ok(heard_length(b) > 1.25 * heard_length(a), n + ": not 1.25 times longer")
    on = {m: get("mid_on_" + m) for m in MATERIALS}
    for m in MATERIALS:
        for other in MATERIALS:
            if m < other:
                a, b = crossings(on[m][:RATE // 8]), crossings(on[other][:RATE // 8])
                ok(abs(a - b) / max(a, b) > 0.04 or abs(heard_length(on[m]) - heard_length(on[other])) > 0.04,
                   "%s and %s sound alike" % (m, other))
    ok(all(sound_for(m, 2, r) == r for m in MATERIALS for r in ("block", "parry")), "a blocked blow sounds like its target")
    peaks = {n: peak_time(get("whoosh_%d" % n)) for n in (1, 2, 3)}
    for startup in STARTUPS:
        x = get("swing_%02d_air" % startup)
        early = startup - peak_time(x) / STEP
        print("  wind-up %2d steps: whoosh %d peaks %.1f steps before the hit" % (startup, fitting_whoosh(startup, peaks), early))
        ok(1.0 <= early <= 3.0, "wind-up %d: the whoosh peaks %.1f steps early, wanted 1 to 3" % (startup, early))
    louds, last = [], 0.0
    for n in range(1, len(LADDER) + 1):
        x = get("repel_%d" % n)
        want = NOTES[LADDER[n - 1]]
        f = strongest_near(x, want)
        louds.append(loudness(x))
        ok(abs(f / want - 1) < 0.01 and f > last, "repel %d rings at %.0f Hz, not %.0f" % (n, f, want))
        last = f
    ok(all(b > a for a, b in zip(louds, louds[1:])), "the ladder does not grow")
    print("  repel ladder %s, last ring %.0f Hz" % (" ".join(LADDER), last))
    w = {k: get("warn_" + k) for k in KINDS}
    def half(x):             # how often the deep part crosses zero, first half and second: rising or sinking
        d = deep_part(x)
        return crossings(d[:len(d) // 2]), crossings(d[len(d) // 2:int(len(d) * 0.9)])
    beats = {k: pulses(x) for k, x in w.items()}
    print("  warnings: beats %s; crossings first/second half %s" %
          (beats, {k: "%.0f/%.0f" % half(x) for k, x in w.items()}))
    ok(beats == {"thrust": 1, "sweep": 3, "grab": 1}, "warnings: rhythm is not 1, 3, 1 beats")
    ok(half(w["thrust"])[1] > 1.15 * half(w["thrust"])[0], "thrust does not rise")
    ok(half(w["grab"])[1] < 0.95 * half(w["grab"])[0], "grab does not sink")
    ok(all(high_share(x) > 0.1 for x in w.values()), "a warning is lost on a phone speaker")
    light = loudness(blows[0])
    for g in GROUNDS:
        four = [get("step_%s_%d" % (g, i + 1)) for i in range(4)]
        ok(all(loudness(x) < light / 2 for x in four), g + ": steps are not quiet")
        ok(len({tuple(x[:2000]) for x in four}) == 4, g + ": the four steps are not different")
    for b in bad:
        print("  wrong:", b)
    print("PASS: %d checks on %d files" % (seen[0], len(every)) if not bad else "FAIL: %d of %d checks" % (len(bad), seen[0]))
    return 0 if not bad else 1

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("make", "check"):
        sys.exit(__doc__)
    if sys.argv[1] == "make":
        make(sys.argv[2])
    sys.exit(check(sys.argv[2]))
