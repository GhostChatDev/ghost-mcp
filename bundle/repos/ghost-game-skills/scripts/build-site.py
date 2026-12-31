#!/usr/bin/env python3
"""Writes site/data.js and site/files.json from what is really in the repository:
python3 scripts/build-site.py"""
import hashlib, json, re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
skills, tools = [], []
for f in sorted(root.glob("skills/**/SKILL.md")):
    head = re.match(r"---\n(.*?)\n---\n", f.read_text(encoding="utf-8"), re.S)[1] + "\n"
    found = re.search(r"^description:\s*(.*?)(?=^\S|\Z)", head, re.M | re.S)
    words = " ".join(re.sub(r"^[>|][+-]?\s*", "", found[1].strip()).split()).strip("\"'")
    name, path = f.parent.name, f.parent.relative_to(root).as_posix()
    about = re.split(r"(?<=[a-z0-9)])\. (?=[A-Z])", words)[0].rstrip(".")
    if len(about) > 180:  # cut at a whole word and say so
        about = about[:179].rsplit(" ", 1)[0].rstrip(",;:( ") + "…"
    files = sorted(
        p.relative_to(f.parent).as_posix()
        for p in f.parent.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and ".godot" not in p.parts and p.suffix not in (".gif", ".png", ".wav")
    )
    skills.append({"name": name, "path": path, "group": path.split("/")[1], "about": about, "files": files})
    scripts = sorted(p.name for p in (f.parent / "scripts").glob("*") if p.is_file() and p.suffix in (".py", ".gd", ".mjs", ".js")) if (f.parent / "scripts").is_dir() else []
    if scripts:
        tools.append({"name": name, "path": path, "about": about, "files": scripts})

feel = root / "skills/2-motion-and-scenes/feel-tricks"
skill_md = (feel / "SKILL.md").read_text(encoding="utf-8")
fn_by_n, name_by_n = {}, {}
for row in skill_md.splitlines():
    m = re.match(r"\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*[^|]+\|\s*\[[^\]]+\]\(([^)]+)\)\s*\|\s*([^|]+?)\s*\|", row)
    if m:
        n = int(m.group(1))
        name_by_n[n] = m.group(2).strip()
        fn = m.group(4).strip("` ")
        fn_by_n[n] = (fn, "tricks_hit.gd" if fn == "mercy_hp" else "tricks_fair.gd" if fn == "warning_over" else None)

# Map each function to the script that defines it
script_sources = {}
for gd in (feel / "scripts").glob("tricks_*.gd"):
    if gd.stem == "tricks_test":
        continue
    text = gd.read_text(encoding="utf-8")
    for m in re.finditer(r"static func (\w+)\([\s\S]*?(?=\n\n\n|\Z)", text):
        script_sources[m.group(1)] = m.group(0).strip()

gifs = {}
for g in (feel / "gifs").glob("*.gif"):
    n = int(g.stem.split("-", 1)[0])
    gifs[n] = g.relative_to(root).as_posix()

def field(block, key):
    m = re.search(rf"^- \*\*{re.escape(key)}:\*\*\s*(.+)$", block, re.M)
    if not m:
        return ""
    val = m.group(1).strip()
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", val)

tricks = []
for ref in sorted(feel.glob("references/*.md")):
    text = ref.read_text(encoding="utf-8")
    parts = re.split(r"^## (\d+)\.\s*(.+)$", text, flags=re.M)
    for i in range(1, len(parts), 3):
        n, title, body = int(parts[i]), parts[i + 1].strip(), parts[i + 2]
        fn, _ = fn_by_n.get(n, ("", ""))
        code = script_sources.get(fn, "")
        if n == 18:
            code = "# No code: play 3 layers on the same step\n# crack: short noise burst (5 ms, pitch +-5%)\n# thump: 90 Hz -> 50 Hz sine, fades in 0.3 s\n# room echo: quiet noise tail at 0.12 loudness, 80 ms late\nplay(\"crack.wav\", pitch=1.05)\nplay(\"thump.wav\", pitch=0.97)\nplay(\"room.wav\", volume_db=-18)"
        short_name = title if not title.lower().startswith(name_by_n.get(n, title).split(" ")[0].lower()[:4]) else name_by_n[n]
        tricks.append({
            "n": n,
            "name": name_by_n.get(n, title),
            "kind": ref.stem,
            "gif": gifs.get(n),
            "poster": f"site/posters/{n:02d}.png",
            "wav": (feel / "18-off-then-on.wav").relative_to(root).as_posix() if n == 18 else None,
            "idea": field(body, "Idea"),
            "build": field(body, "Build"),
            "mistake": field(body, "Common mistake"),
            "numbers": field(body, "Numbers"),
            "check": field(body, "Check"),
            "fn": fn,
            "code": code,
            "ref": (feel / "references" / f"{ref.stem}.md").relative_to(root).as_posix(),
        })
tricks.sort(key=lambda t: t["n"])
assert len(tricks) == 19, f"expected 19 tricks, got {len(tricks)}"

proof = []
marks_md = (feel / "trial/MARKS.md").read_text(encoding="utf-8")
for line in marks_md.splitlines():
    m = re.match(r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
    if m and m.group(1) not in ("Mark", "---") and not m.group(1).startswith("---"):
        proof.append({"mark": m.group(1), "before": m.group(2), "after": m.group(3), "seen": m.group(4)})

data = {"skills": skills, "tools": tools, "tricks": tricks, "proof": proof}
(root / "site").mkdir(exist_ok=True)
(root / "site/data.js").write_text("// Made by scripts/build-site.py. Do not edit.\nwindow.DATA = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")

# File list for the one-command installer. Only public files from the website.
manifest_files = []
for p in sorted(root.glob("skills/**/*")):
    if p.is_file() and "__pycache__" not in p.parts and ".godot" not in p.parts:
        manifest_files.append(p)
for folder in ("mcp",):
    for p in sorted(root.glob(f"{folder}/**/*")):
        if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith("-test.mjs"):
            manifest_files.append(p)
for name in ("studio.mjs", "AGENTS.md", "MCP.md", "LICENSE-awesome-gamedev", "LICENSE-blender-skills", "NOTICE-awesome-gamedev"):
    if (root / name).is_file():
        manifest_files.append(root / name)
files_json = {
    "version": 1,
    "files": [{"path": p.relative_to(root).as_posix(), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "size": p.stat().st_size} for p in manifest_files],
}
(root / "site/files.json").write_text(json.dumps(files_json, separators=(",", ":")), encoding="utf-8")
print(f"{len(skills)} skills, {len(tools)} with tools, {len(tricks)} tricks, {len(manifest_files)} downloadable files ({sum(f['size'] for f in files_json['files'])/1048576:.1f} MB)")
