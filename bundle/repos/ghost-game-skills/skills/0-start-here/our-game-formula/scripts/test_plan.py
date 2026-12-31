#!/usr/bin/env python3
"""python3 test_plan.py: a good plan passes, each spoiled copy fails for its own reason,
and every skill this skill names is in the repository. Ends with PASS or FAIL."""
import contextlib, io, json, os, re, shutil, sys, tempfile
import check_plan, new_plan

GOOD = ["--name", "Soup Road", "--kind", "2d-action", "--hero", "Bo", "--tool", "a long ladle",
        "--feel", "quick and warm, one swing clears the way", "--world", "a mountain kitchen", "--foe", "a pot crab",
        "--room", "Yard|2|learn to walk and swing|a gate that opens when struck|1 pot crab",
        "--room", "Steam Stairs|3|climb to the roof|steam lifts you when you stir it|2 pot crabs",
        "--room", "Cold Store|2|cross the ice|the floor slides until you break it|1 frost jar",
        "--room", "Great Oven|2|the first boss|its door must be propped open before a hit counts|the oven golem"]

# (file, what to find, what to put there, a piece of the reason that must be printed)
SPOIL = [("GAME.md", "Hero tool: a long ladle", "Hero tool:", "no hero tool"),
         ("GAME.md", "One-line feeling: quick and warm, one swing clears the way", "One-line feeling: [feeling]", "no one-line feeling"),
         ("GAME.md", "# Soup Road", "# ", "game's name is empty"),
         ("GAME.md", "Hero: Bo", "Hero: TODO", "hero's name is empty"),
         ("GAME.md", "First game minutes: 9", "First game minutes: 25", "the first game is 25 minutes"),
         ("ROOMS.md", "| Yard | 2 |", "|  | 2 |", "the name is empty"),
         ("ROOMS.md", "a gate that opens when struck", "", "no trick of its own"),
         ("ROOMS.md", "the floor slides until you break it", "a gate that opens when struck", "the same trick"),
         ("ROOMS.md", "| Great Oven | 2 |", "| Great Oven | 8 |", "add up to 15 minutes"),
         ("ROOMS.md", "| Great Oven | 2 |", "| Great Oven | soon |", "minutes is not a number"),
         ("numbers.json", '"steps_per_second": 60', '"steps_per_second": 30', "not 60")]


def quiet(args):
    with contextlib.redirect_stdout(io.StringIO()):
        new_plan.main(args)


def main():
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "good")
        quiet([good] + GOOD)
        bad, _, total = check_plan.check(good)
        if bad or total != 9:
            failed.append(f"the good plan: {bad}")
        for i, (f, find, put, why) in enumerate(SPOIL):
            d = os.path.join(tmp, str(i))
            shutil.copytree(good, d)
            path = os.path.join(d, f)
            text = open(path, encoding="utf-8").read()
            assert find in text, find
            open(path, "w", encoding="utf-8").write(text.replace(find, put, 1))
            bad = check_plan.check(d)[0]
            if not any(why in b for b in bad):
                failed.append(f"spoiled '{why}' was not caught: {bad}")
        blank = os.path.join(tmp, "blank")
        quiet([blank])
        if not check_plan.check(blank)[0]:
            failed.append("an empty plan passed")
        quiet([good, "--name", "Another"])
        if "# Soup Road" not in open(os.path.join(good, "GAME.md"), encoding="utf-8").read():
            failed.append("a file that was there was written over")
        for kind in new_plan.KINDS:
            json.dumps(new_plan.numbers(kind))
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skills = os.path.dirname(os.path.dirname(here))
    have = {os.path.basename(d) for d, _, fs in os.walk(skills) if "SKILL.md" in fs}
    for d, _, fs in os.walk(here):
        for f in fs:
            if f.endswith(".md"):
                text = open(os.path.join(d, f), encoding="utf-8").read()
                text = re.sub(r"```.*?```", "", text, flags=re.S)
                for name in re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+|rpg|platformer)`", text):
                    if name not in have and name not in new_plan.KINDS:
                        failed.append(f"{f} names a skill that is not here: {name}")
    for x in failed:
        print("- " + x)
    print("FAIL" if failed else f"PASS (good plan, {len(SPOIL)} spoiled copies, empty plan, skill names)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
