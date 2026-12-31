#!/usr/bin/env python3
"""python3 add.py GAME_FOLDER  ->  the trick scripts and their test go into GAME_FOLDER/feel/,
and GAME_FOLDER/AGENTS.md gets a short note so the next agent uses them.
A file of yours with other content is never overwritten: then nothing is copied."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["tricks_jump.gd", "tricks_hit.gd", "tricks_fair.gd", "tricks_world.gd", "tricks_test.gd", "feel_panel.gd"]
MARK = "## Feel tricks"
NOTE = MARK + """
- Ready functions are in `feel/` (hit, jump, fairness, world). Use them, do not write them again:
  `const Hit = preload("res://feel/tricks_hit.gd")`
- Something feels stiff, unfair or flat? Add ONE trick (skill `feel-tricks`), then judge it (skill `feel-playtest`).
- Numbers to be found by playing? `add_child(preload("res://feel/feel_panel.gd").new())` in the first script: F2 shows sliders, F3 is before and after. Take it out before the release.
- After a change: `godot --headless --path . -s feel/tricks_test.gd` must end in PASS.
"""


def read(path):
    with open(path, "rb") as f:
        return f.read()


def add(game):
    """Returns the problems; an empty list means the tricks are in."""
    if not os.path.isfile(os.path.join(game, "project.godot")):
        return [f"{game}: no project.godot here, so this is not a Godot game"]
    to = os.path.join(game, "feel")
    pairs = [(os.path.join(HERE, n), os.path.join(to, n)) for n in FILES]
    bad = [f"{b}: already here with other content" for a, b in pairs if os.path.exists(b) and read(a) != read(b)]
    if bad:
        return bad
    os.makedirs(to, exist_ok=True)
    for a, b in pairs:
        with open(b, "wb") as f:
            f.write(read(a))
    notes = os.path.join(game, "AGENTS.md")
    old = read(notes).decode("utf-8") if os.path.exists(notes) else ""
    if MARK not in old:
        with open(notes, "a", encoding="utf-8") as f:
            f.write(("\n" if old else "") + NOTE)
    return []


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 add.py GAME_FOLDER")
    bad = add(sys.argv[1])
    print("\n".join(bad) or "OK: added feel/. Now run: godot --headless --path GAME_FOLDER -s feel/tricks_test.gd")
    sys.exit(1 if bad else 0)
