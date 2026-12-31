#!/usr/bin/env python3
"""python3 agent_test.py  ->  can an agent find the three feel skills and use their commands?"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROOT = os.path.dirname(SKILLS)
sys.path[:0] = [HERE, os.path.join(SKILLS, "7-plan-test-publish", "studio-project", "scripts")]
sys.dont_write_bytecode = True
from add import FILES, add
from start import start

bad = []


def says(ok, words):
    print(("ok   " if ok else "bad  ") + words)
    if not ok:
        bad.append(words)


def text(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


# The skills an agent already reads must name the new ones.
for path, names in {
    "AGENTS.md": ["feel-tricks", "feel-playtest", "studio-project"],
    "skills/0-start-here/router/references/routing-table.md": ["feel-tricks", "feel-playtest", "studio-project"],
    "skills/5-design-and-feel/game-feel/SKILL.md": ["feel-tricks", "feel-playtest"],
    "skills/6-genres/platformer/SKILL.md": ["feel-tricks"],
    "skills/3-ideas-places-and-release/combat-design/SKILL.md": ["feel-tricks", "feel-playtest"],
    "skills/3-ideas-places-and-release/idea-to-game-plan/SKILL.md": ["studio-project"],
    "skills/2-motion-and-scenes/film-look-improve/SKILL.md": ["feel-playtest"],
    "skills/7-plan-test-publish/game-loop/SKILL.md": ["studio-project", "feel-tricks", "feel-playtest"],
}.items():
    missing = [n for n in names if f"`{n}`" not in text(ROOT, path)]
    says(not missing, f"{path} names {', '.join(names)}")

# The commands in the skills must exist and be written down.
says("scripts/add.py GAME_FOLDER" in text(HERE, "..", "SKILL.md"), "feel-tricks says how to add the tricks")
says("scripts/start.py GAME_FOLDER" in text(SKILLS, "7-plan-test-publish", "studio-project", "SKILL.md"), "studio-project says how to start")

with tempfile.TemporaryDirectory() as game:
    says(bool(add(game)) and not os.path.exists(os.path.join(game, "feel")), "add refuses a folder that is not a Godot game")
    open(os.path.join(game, "project.godot"), "w").close()
    says(add(game) == [] and all(os.path.isfile(os.path.join(game, "feel", n)) for n in FILES), "add puts in all five files")
    says(add(game) == [] and text(game, "AGENTS.md").count("## Feel tricks") == 1, "add twice changes nothing")
    mine = os.path.join(game, "feel", FILES[0])
    with open(mine, "w") as f:
        f.write("mine")
    says(bool(add(game)) and text(mine) == "mine", "add never overwrites your change")
    with open(os.path.join(game, "GAME.md"), "w") as f:
        f.write("my game")
    start(game)
    says(text(game, "GAME.md") == "my game" and os.path.isfile(os.path.join(game, "BOARD.md")), "start keeps your GAME.md and adds BOARD.md")
    says(start(game) == [] and "## Feel tricks" in text(game, "AGENTS.md"), "start twice changes nothing and keeps other notes")

print("PASS" if not bad else "FAIL: " + "; ".join(bad))
sys.exit(1 if bad else 0)
