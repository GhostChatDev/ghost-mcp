#!/usr/bin/env python3
"""Publishes versions of the website's download files under folders that never change: v/<sha256 of site/files.json>/.
  python3 scripts/pin-version.py            the version of the last commit, and versions that main had since the first pinned one
  python3 scripts/pin-version.py COMMIT     the version of that commit
  python3 scripts/pin-version.py --check    every pinned file still has the checksum its files.json says; nothing added, nothing gone
A folder holds site/files.json and every file it lists, at the same paths. It is made from Git's own copy, so the state of the working
folder does not matter. Commit first, then pin, then commit v/. The website follows main: a version is public when v/ is merged."""
import hashlib, json, re, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
v = root / "v"
LIMIT = 900  # MB: GitHub Pages carries 1 GB


def git(*a, text=True, **k):
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=text, **k)
    return r.stdout if r.returncode == 0 else None


def listed():
    return json.loads((v / "index.json").read_text(encoding="utf-8")) if (v / "index.json").exists() else []


def pin(commit):
    """Makes the folder of a commit's version. Returns its name, or None when that commit's list does not fit its files."""
    raw = git("show", f"{commit}:site/files.json", text=False)
    if not raw: return None
    name = hashlib.sha256(raw).hexdigest()
    if (v / name).exists(): return name
    files = json.loads(raw)["files"]
    out = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input="".join(f"{commit}:{f['path']}\n" for f in files).encode(), capture_output=True, check=True).stdout
    at, ready = 0, []
    for f in files:
        end = out.index(b"\n", at); head = out[at:end].split(b" ")
        if head[-1] == b"missing" or f["path"].startswith("/") or ".." in f["path"].split("/"): print(f"not pinned: {commit[:7]} lists {f['path']} and does not have it"); return None
        size = int(head[-1]); body = out[end + 1:end + 1 + size]; at = end + 1 + size + 1
        if hashlib.sha256(body).hexdigest() != f["sha256"]: print(f"not pinned: {commit[:7]} has another {f['path']} than its list says"); return None
        ready.append((f["path"], body))
    for path, body in [*ready, ("site/files.json", raw)]:
        to = v / name / path; to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(body)
    date = git("log", "-1", "--format=%cs", commit).strip()
    (v / "index.json").write_text(json.dumps([*listed(), {"version": name, "date": date, "files": len(files)}], indent=1) + "\n", encoding="utf-8")
    print(f"pinned v/{name}/ ({date}, {len(files)} files)")
    return name


def check():
    bad, total = [], 0; names = {d.name for d in v.iterdir() if d.is_dir()} if v.exists() else set()
    for gone in sorted({x["version"] for x in listed()} - names): bad.append(f"v/{gone} is gone: a pinned version stays for ever")
    before = git("ls-tree", "-d", "--name-only", "origin/main", "v/") or ""
    for gone in sorted({l.split("/")[-1] for l in before.split()} - names): bad.append(f"v/{gone} is on main and missing here: a pinned version stays for ever")
    for name in sorted(names):
        folder = v / name; own = folder / "site/files.json"
        if not own.exists() or hashlib.sha256(own.read_bytes()).hexdigest() != name: bad.append(f"v/{name}: its files.json is not the one the folder is named after"); continue
        want = {f["path"]: f["sha256"] for f in json.loads(own.read_bytes())["files"]}; have = {p.relative_to(folder).as_posix(): p for p in folder.rglob("*") if p.is_file()}
        for path, sha in want.items():
            if path not in have: bad.append(f"v/{name}: {path} is gone")
            elif hashlib.sha256(have[path].read_bytes()).hexdigest() != sha: bad.append(f"v/{name}: {path} was changed")
        for path in sorted(set(have) - set(want) - {"site/files.json"}): bad.append(f"v/{name}: {path} does not belong here")
        if name not in {x["version"] for x in listed()}: bad.append(f"v/index.json does not name {name}")
        total += sum(p.stat().st_size for p in have.values())
    if total > LIMIT * 1048576: bad.append(f"v/ has {total // 1048576} MB, the website carries 1 GB: ask the owner where older versions shall live")
    print("\n".join(bad) or f"OK: {len(names)} pinned versions, {total / 1048576:.0f} MB, none was changed")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]: sys.exit(check())
    if sys.argv[1:]:
        commit = git("rev-parse", "--verify", f"{sys.argv[1]}^{{commit}}")
        if not commit: sys.exit(f"There is no commit {sys.argv[1]}")
        sys.exit(0 if pin(commit.strip()) else 1)
    dirty = git("status", "--porcelain", "--", "skills", "mcp", "site/files.json", "studio.mjs", "AGENTS.md", "MCP.md")
    if dirty: sys.exit("Commit your changes first, a version is made from a commit")
    first = listed()[0]["version"] if listed() else None; todo = []
    for c in (git("log", "--first-parent", "--format=%H", "-400", "origin/main", "--", "site/files.json") or "").split():
        raw = git("show", f"{c}:site/files.json", text=False)
        todo.append(c)
        if not first or hashlib.sha256(raw).hexdigest() == first: break  # nothing older than the first pinned one
    for c in reversed(todo): pin(c)
    sys.exit(0 if pin(git("rev-parse", "HEAD").strip()) else 1)
