#!/usr/bin/env python3
"""Writes the plan of a first game into a game folder: GAME.md, ROOMS.md, numbers.json, CHECKLIST.md.
A file that is already there is kept. What you leave out stays empty, and check_plan.py then says FAIL.

python3 new_plan.py GAME_FOLDER --name "Soup Road" --kind 2d-action --hero "Bo" --tool "a long ladle" \
  --feel "quick and warm, one swing clears the way" --room "Gate|2|learn to walk and swing|a gate that opens when hit|1 crab"
"""
import argparse, json, os

KINDS = ["2d-action", "turns-rpg", "run-shoot", "castle", "runner", "duel", "3d-action", "3d-adventure", "cozy-farm"]


def numbers(kind):
    """Starting points, not laws. Steps are 1/60 s, H is the hero's body height."""
    n = {"about": "Starting points. Tune by watching, then lock each with a check.",
         "steps_per_second": 60,
         "look": {"thin_dark_line": True, "outline_px_at_240px_hero": 2, "hero_covered_by_effects_max": 0.35},
         "film": {"fps": 30, "size": [1280, 720], "seed": 7},
         "marks": {"pass": 7, "goal": 9, "stop_polishing_if_two_rounds_gain_less_than": 0.3},
         "budgets": {"picture_memory_per_place_mb": 160, "download_mb": 16, "draw_batches_per_effect": 2},
         "robot": {"stuck_after_steps": 6000, "reading_words_per_minute": 180}}
    if kind != "cozy-farm":
        n["hit"] = {"stop_steps": {"light": 3, "mid": 4, "heavy": 6, "finisher": 8}, "flash_steps": [2, 3],
                    "shake_max_of_screen_height": 0.03, "squash": [0.10, 0.25], "shove_in_H": 0.1}
        n["motion"] = {"planted_foot_slide_max_H": 0.01, "melt_between_moves_steps": [3, 12], "trail_life_steps": [8, 16]}
    if kind not in ("turns-rpg", "cozy-farm"):
        n["moves"] = {"light": {"startup": [3, 4], "active": 2, "recovery": 5}, "heavy": {"startup": [9, 12], "active": 3, "recovery": [16, 20]}}
        n["input"] = {"press_buffer_steps": 6, "ledge_forgiveness_steps": 6, "cancel_only_after_a_hit": True, "safe_after_damage_steps": 48}
        n["fair"] = {"warning_min_steps": 10, "foes_start_attacks_off_screen": False}
    if kind in ("duel", "2d-action", "castle", "3d-action"):
        n["guard"] = {"repel_window_steps": {"hard": 10, "normal": 16, "easy": 24},
                      "damage_times": {"hard": 1.0, "normal": 0.75, "easy": 0.35},
                      "warning_times": {"hard": 1.0, "normal": 1.15, "easy": 1.35}}
    return n


def rooms_table(rooms):
    out = ["# Rooms of the first game", "", "The minutes add up to 10 or less. Every room has a trick no other room has.", "",
           "| Room | Minutes | What happens | Its own trick | Foes |", "|---|---|---|---|---|"]
    for r in rooms:
        cells = [c.strip().replace("\n", " ") for c in r.split("|")] + [""] * 5
        out.append("| " + " | ".join(cells[:5]) + " |")
    return "\n".join(out) + "\n\n## Later (not in the first game)\n\n"


def total(rooms):
    s = 0.0
    for r in rooms:
        try:
            s += float(r.split("|")[1])
        except (IndexError, ValueError):
            pass
    return s


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--kind", choices=KINDS, default="2d-action")
    for a in ("name", "hero", "tool", "feel", "world", "foe"):
        p.add_argument("--" + a, default="")
    p.add_argument("--room", action="append", default=[], help='"name|minutes|what happens|its own trick|foes"')
    a = p.parse_args(argv)
    os.makedirs(a.folder, exist_ok=True)
    rooms = a.room or ["", "", ""]
    mins = f"{total(a.room):g}" if a.room else ""
    game = f"""# {a.name}

Kind: {a.kind}
Hero: {a.hero}
Hero tool: {a.tool}
One-line feeling: {a.feel}
World: {a.world}
First foe: {a.foe}
First game minutes: {mins}

This file is the only order of work. If another file disagrees, this one is right.
Numbers are in numbers.json, rooms in ROOMS.md. Where they disagree with a note, the data wins.

## Decided by the person (date, their words)

## Weak now

## Not checked
"""
    checklist = """# 10-minute game first

Finish this small game before you plan a big one. Tick a box only with its proof.

- [ ] 1 Idea: check_plan.py says PASS.
- [ ] 2 Story: the person said yes to ROOMS.md. Nothing is built before that.
- [ ] 3 Gray boxes: move and hit feel good with no art. The person says "one more".
- [ ] 4 Room one in full beauty, filmed. Then room two, as good as room one.
- [ ] 5 Every move filmed and looked at, step by step.
- [ ] 6 The worst thing fixed and filmed again (before and after side by side).
- [ ] 7 One command runs all checks and reads the log. A robot finishes the game.
- [ ] 8 Played on the real phone. 3 friends played it without help.

## Marks (from someone who did not build it)

| Date | What was judged | Who | Marks of each part | Weakest | Out of 10 |
|---|---|---|---|---|---|
"""
    files = {"GAME.md": game, "ROOMS.md": rooms_table(rooms),
             "numbers.json": json.dumps(numbers(a.kind), indent=2) + "\n", "CHECKLIST.md": checklist}
    for f, text in files.items():
        path = os.path.join(a.folder, f)
        if os.path.exists(path):
            print("kept  ", path)
        else:
            open(path, "w", encoding="utf-8").write(text)
            print("wrote ", path)
    print("next: python3 check_plan.py", a.folder)


if __name__ == "__main__":
    main()
