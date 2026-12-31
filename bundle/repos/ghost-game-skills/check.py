#!/usr/bin/env python3
"""Checks this repository: python3 check.py
Every skill has a header with its folder's name and a description that says when to use it, links to files work, every skill has a
row in skills/INDEX.md, and AGENTS.md names only skills that are here."""
import os, re, subprocess, sys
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
        if not f.endswith(".md") or "game-docs/references" in d: continue  # templates: their links are made in the game
        p = os.path.join(d, f); text = re.sub(r"```.*?```", "", open(p, encoding="utf-8").read(), flags=re.S)
        for to in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s#]+)", text):
            if not os.path.exists(os.path.join(d, to)): bad.append(f"{os.path.relpath(p, root)}: link to {to}, which is not here")
# A file that a skill's page names is here, or scripts/not-our-files.txt says it is the game's or somebody else's.
NAMED = re.compile(r"(?<![\w./*<>{}-])((?:[\w.$<>-]+/)*[\w-][\w.-]*\.(?:json|txt|gdshader|gd|py|mjs|md))(?![\w/*-])", re.A)
listed = os.path.join(root, "scripts", "not-our-files.txt")
not_ours = {w for l in open(listed, encoding="utf-8") if not l.startswith("#") for w in l.split()}
top = os.path.join(root, "skills"); used = set()
every = [os.path.join(d, f).replace(os.sep, "/") for d, _, fs in os.walk(top) for f in fs]
def here(name, page, skill):
    """The same places as mcp/files.mjs, but a path into a skill's own folders (scripts/, references/ ...) must be exact."""
    parts = name.split("/"); places = [os.path.dirname(page)]
    while skill.startswith(top) and skill != top: places.append(skill); skill = os.path.dirname(skill)
    if any(os.path.isfile(os.path.join(p, name)) for p in places + [top, root if parts[0] == "skills" else top]): return True
    other = next((i for i, p in enumerate(parts) if p != ".."), 0)
    if parts[other] in skills: return os.path.isfile(os.path.join(root, skills[parts[other]], *parts[other + 1:]))
    if parts[0] in ("..", "scripts", "references", "assets", "templates", "recipes"): return False
    ends = [f for f in every if f.endswith("/" + name)]
    return len(ends) == 1 or any(f.startswith(places[1].replace(os.sep, "/") + "/") for f in ends)
for n, rel in sorted(skills.items()):
    skill = os.path.join(root, rel)
    for d, _, fs in os.walk(skill):
        for f in sorted(fs):
            if not f.endswith(".md") or "game-docs/references" in d.replace(os.sep, "/"): continue
            page = os.path.join(d, f)
            text = re.sub(r"https?://[^\s)`\"]+", " ", open(page, encoding="utf-8").read())
            for name in sorted(set(NAMED.findall(text))):
                name = re.sub(r"^(.*skill>/|SKILL_FOLDER/|\$skill_dir/|\./)", "", name)
                if "<" in name or ">" in name: continue
                if name in not_ours: used.add(name)
                elif not here(name, page, skill): bad.append(f"{os.path.relpath(page, root)}: names {name}, which is not here")
for name in sorted(not_ours - used): bad.append(f"scripts/not-our-files.txt: {name} is named by no skill, take it out")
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
for f, all_of_them in (("skills/INDEX.md", True), ("AGENTS.md", False), ("skills/WISHES.md", False)):
    p = os.path.join(root, f)
    if not os.path.exists(p): bad.append(f"{f} is missing"); continue
    text = open(p, encoding="utf-8").read(); named = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+|[a-z0-9]+)`", text))
    for n in sorted(x for x in named - set(skills) if "-" in x and not re.fullmatch(r"ghost(-[a-z]+)?-skills", x)): bad.append(f"{f}: names {n}, which is not here")
    if all_of_them:
        for n in sorted(set(skills) - named): bad.append(f"{f}: has no row for {n}")
asks = dict(re.findall(r"(?m)^- `([a-z0-9-]+)`: (.*)$", open(os.path.join(root, "skills/ASKS.md"), encoding="utf-8").read()))  # how people ask for it
for n in sorted(set(skills) ^ set(asks)): bad.append(f"skills/ASKS.md: {'has no line for' if n in skills else 'names'} {n}" + ("" if n in skills else ", which is not here"))
for n in sorted(asks):
    if len(asks[n].split(" / ")) < 4: bad.append(f"skills/ASKS.md: {n} needs at least four ways of asking for it")
print("\n".join(bad) or f"OK: {len(skills)} skills")
site_check = os.path.join(root, "scripts", "check-site.py")
if os.path.exists(site_check):
    r = subprocess.run([sys.executable, site_check], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        bad.append("site check failed: " + r.stdout.strip())
pins = subprocess.run([sys.executable, os.path.join(root, "scripts", "pin-version.py"), "--check"], capture_output=True, text=True) if os.path.isdir(os.path.join(root, "v")) else None
if pins:
    print(pins.stdout.strip() or pins.stderr.strip()[-600:])
    if pins.returncode: bad.append("a pinned version was changed")
sys.exit(1 if bad else 0)
