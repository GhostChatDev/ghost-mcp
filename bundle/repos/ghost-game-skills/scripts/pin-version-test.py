#!/usr/bin/env python3
"""python3 scripts/pin-version-test.py: pinned versions are made from commits, never change, and every kind of change is noticed."""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="pin ") as tmp:
    far, r = Path(tmp) / "far", Path(tmp) / "near"
    def sh(*a, at=r): p = subprocess.run(a, cwd=at, capture_output=True, text=True); assert p.returncode == 0, p.stderr; return p.stdout
    def pin(*a): p = subprocess.run([sys.executable, "scripts/pin-version.py", *a], cwd=r, capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
    def write(text):
        (r / "skills").mkdir(exist_ok=True); (r / "site").mkdir(exist_ok=True); (r / "skills/ä b.md").write_text(text, encoding="utf-8")
        (r / "site/files.json").write_text(json.dumps({"version": 1, "files": [{"path": "skills/ä b.md", "sha256": hashlib.sha256((r / "skills/ä b.md").read_bytes()).hexdigest(), "size": 1}]}), encoding="utf-8")
        return hashlib.sha256((r / "site/files.json").read_bytes()).hexdigest()
    def commit(): sh("git", "add", "-A"); sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "x")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(far)], check=True); subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True); sh("git", "remote", "add", "origin", str(far))
    (r / "scripts").mkdir(); shutil.copy(here / "pin-version.py", r / "scripts")
    push = lambda: (sh("git", "push", "-q", "origin", "main"), sh("git", "fetch", "-q"))
    one = write("one\r\n"); commit(); push(); assert pin()[0] == 0; assert (r / "v" / one / "skills/ä b.md").read_bytes() == b"one\r\n"
    commit(); push(); assert pin("--check")[0] == 0, pin("--check"); names = lambda: [x["version"] for x in json.loads((r / "v/index.json").read_text())]
    two = write("two"); assert "Commit your changes first" in pin()[1]; commit(); push()          # merged, and nobody pinned it
    three = write("three"); commit(); code, said = pin(); assert code == 0 and names() == [one, two, three], (said, names())
    before = (r / "v/index.json").read_text(); assert pin()[0] == 0 and (r / "v/index.json").read_text() == before; commit(); push()
    f = r / "v" / one / "skills/ä b.md"; good = f.read_bytes()
    f.write_bytes(b"other"); assert "was changed" in pin("--check")[1] and pin("--check")[0] == 1; f.write_bytes(good)
    (f.parent / "new.md").write_text("x"); assert "does not belong here" in pin("--check")[1]; (f.parent / "new.md").unlink()
    own = r / "v" / two / "site/files.json"; keep = own.read_bytes(); own.write_bytes(keep + b" "); assert "not the one the folder is named after" in pin("--check")[1]; own.write_bytes(keep)
    shutil.move(r / "v" / one, Path(tmp) / "aside"); (r / "v/index.json").write_text(json.dumps([x for x in json.loads(before) if x["version"] != one]))
    code, said = pin("--check"); assert code == 1 and "is on main and missing here" in said, said            # also when the list hides it
    shutil.move(Path(tmp) / "aside", r / "v" / one); (r / "v/index.json").write_text(before); assert pin("--check")[0] == 0
    (r / "skills/ä b.md").write_text("four"); commit(); code, said = pin(); assert code == 1 or names() == [one, two, three]; assert "than its list says" in pin(sh("git", "rev-parse", "HEAD").strip())[1] or names()[-1] == three
print("PASS: versions are pinned from commits, forgotten ones too, and a changed, added or missing pinned file is noticed")
