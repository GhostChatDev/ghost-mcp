#!/usr/bin/env python3
"""Check an explainer script: length in seconds, long sentences, missing pictures, numbers without a source.

  python3 check_script.py demo OUT_FOLDER          checks the three worked scripts, and that a bad one is refused
  python3 check_script.py my-script.md OUT_FOLDER  checks yours; writes one scenes-N.json for each script in it

The file: "## Title", lines "goal: 60 s", "who: ...", "question: ...", a table with | picture | words |,
then "left out: ..." and one "fact: ... | where from" for each number. scenes-N.json is what film.mjs of the
skill explainer-video-by-code reads (add "items", the drawn things). Needs Python 3.10 or newer, nothing else.
"""
import json
import re
import sys
from pathlib import Path

RATE = 145            # spoken words a minute; a calm voice 140, a lively one 150
LONG_SENTENCE = 20    # words; longer ones are hard to follow by ear
LONG_PICTURE = 15.0   # seconds one picture may carry
FILLER = ["in this video", "welcome back", "let's dive", "let us dive", "obviously", "basically", "as we all know",
          "it is important to note", "without further ado", "smash that"]


def spoken_words(text):
    """Words as the mouth counts them: 365 is four words, 1900 is two."""
    n = 0
    for w in re.findall(r"[^\s]+", text):
        digits = re.sub(r"[^\d]", "", w)
        if not digits:
            n += bool(re.search(r"\w", w))
        elif re.fullmatch(r"(1[1-9]|20)\d\d\W*", w):
            n += 2 if digits.endswith("00") else 3
        else:
            whole, _, rest = re.sub(r"[^\d.]", "", w).strip(".").partition(".")
            n += {1: 1, 2: 1.5, 3: 4, 4: 5, 5: 6, 6: 8}.get(len(whole), 9) + (1 + len(rest) if rest else 0)
    return n


def read(text):
    scripts = []
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        s = {"title": title.strip(), "scenes": [], "facts": []}
        for line in body.splitlines():
            if m := re.match(r"(goal|who|question|left out|fact):\s*(.+)", line):
                key, value = m.groups()
                s["facts"].append(value) if key == "fact" else s.update({key: value})
            elif line.startswith("|") and not re.match(r"\|[\s:|-]+$|\|\s*picture\s*\|", line, re.I):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                s["scenes"].append({"picture": cells[0], "say": cells[1] if len(cells) > 1 else ""})
        if s["scenes"]:
            scripts.append(s)
    return scripts


def check(s):
    """Gives (what is wrong, what to look at)."""
    wrong, look, t = [], [], 0.0
    for i, c in enumerate(s["scenes"], 1):
        c["words"] = spoken_words(c["say"])
        c["seconds"] = round(max(2.0, c["words"] / RATE * 60), 1)
        c["start"] = round(t, 1)
        t += c["seconds"]
        if len(c["picture"]) < 12:
            wrong.append(f"scene {i}: no picture")
        if c["seconds"] > LONG_PICTURE:
            look.append(f"scene {i}: {c['seconds']} s on one picture, let something new happen in it, or cut it in two")
        for sentence in re.split(r"(?<=[.!?])\s+", c["say"]):
            if (n := len(sentence.split())) > LONG_SENTENCE:
                look.append(f"scene {i}: {n} words in one sentence: \"{sentence[:50]}...\"")
        for f in FILLER:
            if f in c["say"].lower():
                wrong.append(f"scene {i}: empty words \"{f}\"")
    s["seconds"] = round(t, 1)
    goal = float(re.search(r"[\d.]+", s.get("goal", "0"))[0]) if re.search(r"\d", s.get("goal", "")) else 0
    if not goal:
        wrong.append("no line \"goal: 60 s\"")
    elif abs(t - goal) > goal * .1:
        words = round((t - goal) * RATE / 60)
        wrong.append(f"{t:.0f} s instead of {goal:.0f} s: " + (f"take out {words} words" if words > 0 else f"room for {-words} words"))
    if not 60 * .9 <= t <= 180 * 1.05:
        look.append(f"{t:.0f} s is outside 60 to 180 s")
    asked = next((c["start"] for c in s["scenes"] if "?" in c["say"]), None)
    if asked is None or asked > 15:
        look.append("no question is asked in the first 15 s")
    for need in ("who", "question", "left out"):
        if need not in s:
            wrong.append(f"no line \"{need}: ...\"")
    if any(re.search(r"\d", c["say"]) for c in s["scenes"]) and not s["facts"]:
        wrong.append("numbers are spoken, but there is no line \"fact: ... | where from\"")
    wrong += [f"fact without a source: {f[:50]}" for f in s["facts"] if "|" not in f]
    return wrong, look


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    job, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parent.parent / "references" / "worked-scripts.md" if job == "demo" else Path(job)
    if not source.is_file():
        sys.exit(f"WRONG: not found: {source}")
    scripts, bad = read(source.read_text(encoding="utf-8-sig", errors="replace")), False
    if not scripts:
        sys.exit("WRONG: no script found (## title, then a table | picture | words |)")
    for n, s in enumerate(scripts, 1):
        wrong, look = check(s)
        print(f"\n{s['title']}\n  {s['seconds']} s, {sum(c['words'] for c in s['scenes']):.0f} spoken words, {len(s['scenes'])} pictures")
        for c in s["scenes"]:
            print(f"  {c['start']:6.1f} s  {c['seconds']:4.1f} s  {c['picture'][:78]}")
        for w in wrong:
            print("  WRONG:", w)
        for w in look:
            print("  LOOK: ", w)
        bad |= bool(wrong)
        scenes = [{k: c[k] for k in ("seconds", "say", "picture")} for c in s["scenes"]]
        (out / f"scenes-{n}.json").write_text(json.dumps({"size": [1280, 720], "fps": 30, "scenes": scenes, "items": []}, indent=1, ensure_ascii=False), encoding="utf-8")
    if job == "demo":
        trap = read("## Trap\ngoal: 60 s\n| picture | words |\n|---|---|\n| | In this video we look at 12 things. |\n")[0]
        found = check(trap)[0]
        if len(found) < 6 or len(scripts) != 3:
            sys.exit(f"WRONG: the check itself missed something: {found}")
        print(f"\nThe bad example is refused for {len(found)} reasons, as it should be.")
    print("\nWRONG" if bad else f"\nGOOD: scenes-1.json to scenes-{len(scripts)}.json are in {out}")
    sys.exit(bad)


if __name__ == "__main__":
    main()
