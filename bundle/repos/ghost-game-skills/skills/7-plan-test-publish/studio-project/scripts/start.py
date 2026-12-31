#!/usr/bin/env python3
"""python3 start.py GAME_FOLDER  ->  GAME.md and BOARD.md from the templates, and a note in AGENTS.md
so every agent reads them first. A GAME.md or BOARD.md that is already there is left as it is."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")  # beside a copy in a game, one up in the skill folder
if not os.path.isdir(TEMPLATES):
    TEMPLATES = os.path.join(os.path.dirname(HERE), "templates")
MARK = "## Start of every task"
NOTE = MARK + """
Read `GAME.md` and `BOARD.md`, then say three lines: which gate we are at, what you do now, how you prove it.
Never work behind a closed gate: write that wish under "Later" in GAME.md.
The gates are in skill `studio-project`. End with what is true now and what comes next in BOARD.md.
"""


def start(game):
    """Returns the files it wrote or added to."""
    os.makedirs(game, exist_ok=True)
    done = []
    for name in ("GAME.md", "BOARD.md"):
        to = os.path.join(game, name)
        if not os.path.exists(to):
            with open(os.path.join(TEMPLATES, name), encoding="utf-8") as a, open(to, "w", encoding="utf-8") as b:
                b.write(a.read())
            done.append(name)
    notes = os.path.join(game, "AGENTS.md")
    old = ""
    if os.path.exists(notes):
        with open(notes, encoding="utf-8") as f:
            old = f.read()
    if MARK not in old:
        with open(notes, "a", encoding="utf-8") as f:
            f.write(("\n" if old else "") + NOTE)
        done.append("AGENTS.md")
    return done


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 start.py GAME_FOLDER")
    done = start(sys.argv[1])
    print("OK: wrote " + ", ".join(done) if done else "OK: everything was already there")
