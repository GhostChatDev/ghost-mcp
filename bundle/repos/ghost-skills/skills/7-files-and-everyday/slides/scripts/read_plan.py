"""Reads the plan of a deck and says in plain words what is wrong in it. make_pptx.py uses it before it builds.

    python3 scripts/read_plan.py plan.json          "Nothing wrong in the plan.", or one line for each fault
    python3 scripts/read_plan.py demo OUT_FOLDER    a good and a bad plan, checked
"""
import json, re, sys
from pathlib import Path

NEEDS = {"title": [], "points": ["points"], "number": ["number", "words"], "chart": ["rows"], "picture": ["image"], "compare": ["left", "right"], "steps": ["steps"]}


def wrong(plan, base="."):
    """-> list of faults; a deck can only be built if it is empty"""
    if not isinstance(plan, dict) or not plan.get("title") or not plan.get("slides"):
        return ['the plan needs a "title" and at least one slide in "slides"']
    out = [f'"{k}" is a colour like 1F5F5B, not {plan[k]}' for k in ("accent", "paper", "ink") if k in plan and not re.fullmatch("[0-9a-fA-F]{6}", str(plan[k]))]
    words = lambda x: isinstance(x, list) and all(isinstance(t, str) and t.strip() for t in x)
    for n, s in enumerate(plan["slides"], 1):
        say = lambda text: out.append(f"slide {n}: {text}")
        kind = s.get("kind")
        if kind not in NEEDS:
            say(f'"kind" is {kind!r}, it must be one of {", ".join(NEEDS)}')
            continue
        gone = [k for k in ["title", *NEEDS[kind]] if not s.get(k)]
        if gone:
            say(f"missing: {', '.join(gone)}")
            continue
        if s.get("image") and not (Path(base) / s["image"]).is_file():
            say(f"there is no picture {s['image']} next to the plan")
        if kind == "points" and not words(s["points"]):
            say('"points" is a list of short lines')
        if kind == "chart":
            rows = s["rows"]
            if not all(isinstance(r, list) and len(r) == 2 and isinstance(r[1], (int, float)) for r in rows):
                say('"rows" must look like [["April", 10], ["May", 12]], with real numbers')
            elif len(rows) > (8 if s.get("as", "bars") == "bars" else 14):
                say(f"{len(rows)} values are too many to read: show the biggest and put the rest together as \"others\"")
            elif s.get("show") and s["show"] not in [r[0] for r in rows]:
                say(f'"show" names {s["show"]!r}, and no row has that name')
        if kind == "compare" and not all(isinstance(s[x], dict) and s[x].get("head") and words(s[x].get("points")) for x in ("left", "right")):
            say('"left" and "right" both need a "head" and a list of "points"')
        if kind == "steps" and not (2 <= len(s["steps"]) <= 4 and all(words(x) and len(x) == 2 for x in s["steps"])):
            say('"steps" needs 2 to 4 pairs like ["Buy parts", "by 3 May"]')
    return out


def read(path):
    """The plan, or a stop with every fault named."""
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"STOP  there is no file {path}")
    except ValueError as x:
        sys.exit(f"STOP  {path} is no clean JSON: {x}")
    faults = wrong(plan, Path(path).parent)
    if faults:
        sys.exit("STOP  nothing was built\n" + "\n".join("- " + f for f in faults))
    for s in plan["slides"]:  # 38 and "38" are both fine
        s.update({k: str(v) for k, v in s.items() if isinstance(v, (int, float))})
    return plan


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        home = Path(__file__).parent.parent / "references"
        good = json.loads((home / "example.json").read_text(encoding="utf-8"))
        bad = {"title": "Bad", "slides": [{"kind": "chart", "title": "a", "rows": [["x", "5"]]}, {"kind": "steps", "title": "b", "steps": [["one", "now"]]}, {"kind": "song"}, {"kind": "picture", "title": "c", "image": "no.png"}]}
        Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)
        (Path(sys.argv[2]) / "bad-plan.json").write_text(json.dumps(bad, indent=1), encoding="utf-8")
        found = wrong(bad, home)
        print("\n".join(found))
        ok = not wrong(good, home) and len(found) == 4
        print("faults:", "none" if ok else "the check missed something")
        sys.exit(not ok)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    read(sys.argv[1])
    print("Nothing wrong in the plan.")
