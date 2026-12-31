#!/usr/bin/env python3
"""Checks this repository: python3 check.py
Every skill has a header with its folder's name and a description that says when to use it, links to files work, every skill has a
row in skills/INDEX.md, and AGENTS.md names only skills that are here."""
import os, re, sys
root = os.path.dirname(os.path.abspath(__file__)); bad = []; skills = {}
for d, ds, fs in os.walk(os.path.join(root, "skills")):
    ds.sort()
    if "SKILL.md" in fs:
        name = os.path.basename(d); rel = os.path.relpath(d, root)
        if name in skills: bad.append(f"{rel}: two skills with this name ({skills[name]})")
        skills[name] = rel
        text = open(os.path.join(d, "SKILL.md"), encoding="utf-8").read()
        head = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if not head: bad.append(f"{rel}: no header"); continue
        n = re.search(r"^name:\s*(\S+)", head[1], re.M)
        about = re.search(r"^description:\s*(.*?)(?=^\S|\Z)", head[1] + "\n", re.M | re.S)
        words = re.sub(r"^[>|][+-]?\s*", "", about[1].strip()) if about else ""
        if not n or n[1].strip("\"'") != name: bad.append(f"{rel}: the name in the header is not the folder's")
        if not 20 <= len(words) <= 1100: bad.append(f"{rel}: the description has {len(words)} letters")
        if text.count("\n") > 520: bad.append(f"{rel}: over 520 lines, move detail into references/")
    for f in fs:
        if not f.endswith(".md"): continue
        p = os.path.join(d, f); text = re.sub(r"```.*?```", "", open(p, encoding="utf-8").read(), flags=re.S)
        for to in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s#]+)", text):
            if not os.path.exists(os.path.join(d, to)): bad.append(f"{os.path.relpath(p, root)}: link to {to}, which is not here")
if sys.argv[1:] == ["index"]:  # python3 check.py index: writes skills/INDEX.md from the headers
    out = ["# All skills", "", "Made by `python3 check.py index`. Which ones to read for your task: `AGENTS.md`.", ""]; last = ""
    for n, rel in sorted(skills.items(), key=lambda x: x[1]):
        pack = rel.split("/")[1]
        if pack != last: out += ([""] if last else []) + [f"## {pack}", "", "| Skill | What for |", "|---|---|"]; last = pack
        head = re.match(r"---\n(.*?)\n---\n", open(os.path.join(root, rel, "SKILL.md"), encoding="utf-8").read(), re.S)[1] + "\n"
        words = " ".join(re.sub(r"^[>|][+-]?\s*", "", re.search(r"^description:\s*(.*?)(?=^\S|\Z)", head, re.M | re.S)[1].strip()).split()).strip("\"'")
        first = re.split(r"(?<=[a-z0-9)])\. (?=[A-Z])", words)[0].rstrip(".").replace("|", "/")
        out.append(f"| [`{n}`]({rel[7:]}/SKILL.md) | {first[:220]} |")
    open(os.path.join(root, "skills/INDEX.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
for f, all_of_them in (("skills/INDEX.md", True), ("AGENTS.md", False)):
    p = os.path.join(root, f)
    if not os.path.exists(p): bad.append(f"{f} is missing"); continue
    text = open(p, encoding="utf-8").read(); named = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+|[a-z0-9]+)`", text))
    for n in sorted(x for x in named - set(skills) if "-" in x and not re.fullmatch(r"ghost(-[a-z]+)?-skills", x)): bad.append(f"{f}: names {n}, which is not here")
    if all_of_them:
        for n in sorted(set(skills) - named): bad.append(f"{f}: has no row for {n}")
print("\n".join(bad) or f"OK: {len(skills)} skills")
sys.exit(1 if bad else 0)
