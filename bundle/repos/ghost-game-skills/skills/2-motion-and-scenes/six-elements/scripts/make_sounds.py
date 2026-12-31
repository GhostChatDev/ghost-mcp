#!/usr/bin/env python3
"""python3 make_sounds.py OUT_FOLDER: one hit sound per element from the "sound" entry of elements.json.
Standard library only. A sound IDEA to start from: layers of noise and tones. Listen before you keep one."""
import json, math, os, random, struct, sys, wave

RATE = 22050
HERE = os.path.dirname(os.path.abspath(__file__))


def make(s, seed=1):
    rng = random.Random(seed)
    length = max(s["noise_ms"], s["decay_ms"] * 2 if s["tones"] else 0) / 1000 + 0.05
    out, low = [], 0.0
    pass_ = 1 - math.exp(-2 * math.pi * s["noise_low"] / RATE)   # high-pass corner: above it is crack
    for i in range(int(length * RATE)):
        t = i / RATE
        white = rng.uniform(-1, 1)
        low += pass_ * (white - low)
        grain = low if s["noise_low"] < 1000 else white - low     # thud and air are low, crack is high
        part = min(1.0, t * 1000 / s["noise_ms"])
        swell = math.sin(math.pi * part) if s["rise"] > 0.2 and not s["tones"] else 1 - part
        v = 0.55 * grain * max(0.0, swell)
        for k, f in enumerate(s["tones"]):
            start = k * 0.035 if s["rise"] else 0.0               # rise: bubbles one after another
            if t >= start:
                bend = 1 + s["rise"] * 0.6 * min(1.0, (t - start) / 0.12)
                v += 0.22 * math.sin(2 * math.pi * f * bend * (t - start)) * math.exp(-(t - start) * 1000 / s["decay_ms"] * 3)
        out.append(v * min(1.0, t / 0.002) * min(1.0, (length - t) / 0.01))
    top = max(map(abs, out))
    return [v / top * 0.8 for v in out]


def main(folder):
    os.makedirs(folder, exist_ok=True)
    data = os.path.join(HERE, "elements.json")  # beside a copy in a game, one up in the skill folder
    with open(data if os.path.isfile(data) else os.path.join(HERE, "..", "elements.json")) as f:
        rows = json.load(f)
    made = {}
    for row in rows:
        data = make(row["sound"])
        with wave.open(os.path.join(folder, row["name"] + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
            w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in data))
        cross = sum(1 for a, b in zip(data, data[1:]) if a * b < 0) / (len(data) / RATE) / 2
        made[row["name"]] = (len(data) / RATE, cross, data[0], data[-1])
        print(f"{row['name']:6s} {made[row['name']][0]:.2f} s  zero-cross pitch {cross:5.0f} Hz  ({row['sound']['idea']})")
    ok = (len(made) == 6 and all(abs(a) < 0.02 and abs(b) < 0.02 for _, _, a, b in made.values())
          and made["earth"][1] < made["water"][1] < made["ice"][1])
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "sounds"))
