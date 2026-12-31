#!/usr/bin/env python3
"""Throws ideas together that never met, always the same ones for the same number.

  python3 idea_dice.py demo OUT_FOLDER       checks both lists and writes ideas.md with three throws
  python3 idea_dice.py throw 42 OUT_FOLDER   three new throws for the number 42, written to ideas.md
  python3 idea_dice.py throw 42 OUT_FOLDER action   only ideas of one part: phones, action, story, puzzle, friend, strange

Reads references/60-ideas.md and references/60-twists.md. Exit 1: a list is broken (count, doubles, too long)."""
import os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.isdir(os.path.join(HERE, "references")):  # in the skill folder it is one up
    HERE = os.path.dirname(HERE)
JOBS = ["a piano tuner", "a night nurse", "a map printer", "a bee keeper", "a stage hand", "a chimney sweep", "a ferry cook", "a glass cutter", "a lost-property clerk",
        "a dike guard", "a puppet mender", "a snow clearer", "a grave digger's child", "a salt trader", "a bell ringer", "a tram conductor"]
SOUNDS = ["a wet rope that creaks", "a kettle just before it whistles", "ice that talks", "one shoe on a stone stair", "a flag in hard wind", "a drawer that sticks",
          "rain on a tin boat", "somebody humming behind a wall", "a chain that runs out", "a match", "a very old lift", "gravel under a cart"]
LIMITS = ["one button", "one room", "two colours", "no words at all", "a whole game in 90 seconds", "nobody gets hurt", "you can't stop", "only one foe in the whole game",
          "the camera never moves", "you may do each thing only once", "you never see your hero", "everything is made of circles"]
TURN = ["What you collect makes you weaker.", "The foe has your buttons.", "You start at the end and walk to the beginning.", "Winning a room makes the next one harder and more beautiful.",
        "You protect what others would fight.", "Health is a place, not a number.", "You see only what you have touched.", "Time is what you pay with.", "The map is the hero.", "Falling is how you travel."]

def read(name):
    """{part: [lines]} of a list in references/."""
    parts, part = {}, None
    for line in open(os.path.join(HERE, "references", name), encoding="utf-8"):
        if line.startswith("## "): part = line[3:].strip(); parts[part] = []
        m = re.match(r"\d+\. (.+)", line)
        if m and part: parts[part].append(m[1].strip())
    return parts

def check(ideas, twists):
    bad = []; all_lines = [(p, x) for d in (ideas, twists) for p, xs in d.items() for x in xs]
    if [len(v) for v in ideas.values()] != [10] * 6: bad.append(f"ideas: {[len(v) for v in ideas.values()]} lines, 6 parts of 10 are wanted")
    if [len(v) for v in twists.values()] != [20] * 3: bad.append(f"twists: {[len(v) for v in twists.values()]} lines, 3 parts of 20 are wanted")
    words = [set(re.findall(r"[a-z]{5,}", x.lower())) for _, x in all_lines]
    for i, (p, x) in enumerate(all_lines):
        if not 4 <= len(x.split()) <= 34: bad.append(f"{p}: {len(x.split())} words: {x}")
        for j in range(i):
            if len(words[i] & words[j]) >= 4: bad.append(f"nearly the same: {x} / {all_lines[j][1]}")
    return bad

def throw(rng, ideas, twists, part=""):
    lines = [x for p, xs in ideas.items() if part in p.lower() for x in xs]
    fights, places, foes = twists.values()
    return {"The idea": rng.choice(lines), "In this place": rng.choice(places), "With this foe": rng.choice(foes), "Fights have a twist": rng.choice(fights),
            "Or start from nothing": f"{rng.choice(JOBS)}, the sound of {rng.choice(SOUNDS)}, {rng.choice(LIMITS)}. {rng.choice(TURN)}"}

def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("demo", "throw"): print(__doc__); return 2
    if sys.argv[1] == "throw" and (len(sys.argv) < 4 or not sys.argv[2].isdigit()): print("say: throw NUMBER OUT_FOLDER [part], for example: throw 42 ideas"); return 2
    demo = sys.argv[1] == "demo"; seed = 7 if demo else int(sys.argv[2]); out = sys.argv[2] if demo else sys.argv[3]; part = "" if demo or len(sys.argv) < 5 else sys.argv[4].lower()
    ideas, twists = read("60-ideas.md"), read("60-twists.md"); bad = check(ideas, twists); os.makedirs(out, exist_ok=True)
    if part and not any(part in p.lower() for p in ideas): print("No such part. There are: " + ", ".join(ideas)); return 2
    rng = random.Random(seed); text = [f"# Three throws, number {seed}", "", "Keep one line of each throw, throw the rest away. Then say it in one sentence of your own.", ""]
    for i in range(3): text += [f"## Throw {i + 1}", ""] + [f"- **{k}:** {v}" for k, v in throw(rng, ideas, twists, part).items()] + [""]
    open(os.path.join(out, "ideas.md"), "w", encoding="utf-8").write("\n".join(text)); print("\n".join(text)); print("\n".join(bad) or "PASS: 60 ideas and 60 twists, none twice")
    return 1 if bad else 0

if __name__ == "__main__": sys.exit(main())
