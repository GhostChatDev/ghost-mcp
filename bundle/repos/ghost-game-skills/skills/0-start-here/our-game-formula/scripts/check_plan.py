#!/usr/bin/env python3
"""python3 check_plan.py GAME_FOLDER
Ends with PASS or FAIL. It reads GAME.md, ROOMS.md and numbers.json written by new_plan.py.
It checks that the plan is complete and small. It cannot tell whether the idea is good."""
import json, os, re, sys

LIMIT = 10  # minutes of the first game


def empty(v):
    """True for nothing and for a slot nobody filled: ___  [hero]  <name>  TODO  ?  -"""
    v = v.strip()
    return not v or bool(re.fullmatch(r"_+|\[.*\]|<.*>|(?i:todo|tbd|none)|\?+|-+|\.+", v))


def number(v):
    try:
        n = float(v)
    except ValueError:
        return None
    return n if 0 < n < float("inf") else None


def read(folder, name, bad):
    try:
        return open(os.path.join(folder, name), encoding="utf-8").read()
    except OSError:
        bad.append(f"{name} is missing")
        return ""


def check(folder):
    bad = []
    game = read(folder, "GAME.md", bad)
    rooms = read(folder, "ROOMS.md", bad)
    numbers = read(folder, "numbers.json", bad)
    fields = {}
    for line in game.splitlines():
        m = re.match(r"([A-Za-z][A-Za-z -]*):(.*)$", line)
        if m:
            fields.setdefault(m[1].strip().lower(), m[2].strip())
    title = re.search(r"^#(?!#)[ \t]*(.*)$", game, re.M)
    if not title or empty(title[1]):
        bad.append("the game's name is empty (first line of GAME.md)")
    if empty(fields.get("hero", "")):
        bad.append("the hero's name is empty")
    if empty(fields.get("hero tool", "")):
        bad.append("no hero tool: what does the hero act with?")
    feel = fields.get("one-line feeling", "")
    if empty(feel):
        bad.append("no one-line feeling")
    elif len(feel.split()) > 20:
        bad.append(f"the feeling has {len(feel.split())} words, say it in 20 or fewer")
    said = number(fields.get("first game minutes", ""))
    if said is None:
        bad.append("First game minutes is not a number above 0")
    elif said > LIMIT:
        bad.append(f"the first game is {said:g} minutes, at most {LIMIT}")
    table = []
    for line in rooms.split("## Later")[0].splitlines():
        if line.lstrip().startswith("|"):
            table.append([c.strip() for c in line.strip().strip("|").split("|")])
    body = [r for r in table[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
    if not body:
        bad.append("ROOMS.md has no rooms")
    total, names, tricks = 0.0, {}, {}
    for i, r in enumerate(body, 1):
        r = r + [""] * (5 - len(r))
        name, minutes, trick = r[0], number(r[1]), r[3]
        label = f"room {i}" if empty(name) else f"room {name!r}"
        if empty(name):
            bad.append(f"{label}: the name is empty")
        elif name.lower() in names:
            bad.append(f"{label}: the same name as room {names[name.lower()]}")
        names.setdefault(name.lower(), i)
        if minutes is None:
            bad.append(f"{label}: minutes is not a number above 0")
        total += minutes or 0
        key = " ".join(trick.lower().split())
        if empty(trick):
            bad.append(f"{label}: no trick of its own")
        elif key in tricks:
            bad.append(f"{label}: the same trick as room {tricks[key]}")
        tricks.setdefault(key, i)
    if total > LIMIT:
        bad.append(f"the rooms add up to {total:g} minutes, at most {LIMIT}")
    if numbers:
        try:
            if json.loads(numbers).get("steps_per_second") != 60:
                bad.append("numbers.json: steps_per_second is not 60")
        except (ValueError, AttributeError):
            bad.append("numbers.json cannot be read")
    return bad, len(body), total


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    bad, n, total = check(sys.argv[1])
    for b in bad:
        print("- " + b)
    print(f"FAIL ({len(bad)} to mend)" if bad else f"PASS ({n} rooms, {total:g} minutes)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
