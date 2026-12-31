#!/usr/bin/env python3
"""What changed between two versions of a file, with pages, changed numbers first.
Stands beside read_long.py, which reads the files (PDF needs pypdf; .txt .md .docx nothing).

  python3 compare_versions.py OUT OLD NEW     prints the changes and writes OUT/compare.html
  python3 compare_versions.py demo OUT        two versions of invented club rules, checks itself
"""
import difflib, html, sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True  # writes only into OUT
from read_long import NUMBER, demo_book, load, plain, run, sentences


def words_marked(a, b):
    a, b, left, right = a.split(), b.split(), [], []
    for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        x, y = html.escape(" ".join(a[i:j])), html.escape(" ".join(b[k:m]))
        left.append(x if op == "equal" else f"<del>{x}</del>" if x else "")
        right.append(y if op == "equal" else f"<ins>{y}</ins>" if y else "")
    return " ".join(left), " ".join(right)


def alike(a, b):
    a, b = Counter(plain(a).split()), Counter(plain(b).split())
    return 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))


def compare(old, new):
    """[(kind, old place, old words, new place, new words)], changed numbers first."""
    (w1, p1), (w2, p2) = load(old), load(new)
    a, b, rows = sentences(p1), sentences(p2), []
    for op, i, j, k, m in difflib.SequenceMatcher(None, [plain(s) for _, s in a], [plain(s) for _, s in b], False).get_opcodes():
        if op == "equal":
            continue
        gone, come = list(a[i:j]), list(b[k:m])
        for page, s in gone:
            near = max(come, key=lambda t: alike(s, t[1]), default=None)
            if near and alike(s, near[1]) > 0.5:
                come.remove(near)
                number = NUMBER.findall(s) != NUMBER.findall(near[1])
                rows.append(("number changed" if number else "words changed", f"{w1} {page}", s, f"{w2} {near[0]}", near[1]))
            else:
                rows.append(("taken out", f"{w1} {page}", s, "", ""))
        rows += [("new", "", "", f"{w2} {page}", s) for page, s in come]
    moved = {plain(r[2]) for r in rows if r[0] == "taken out"} & {plain(r[4]) for r in rows if r[0] == "new"}
    rows = [r for r in rows if not (r[0] == "taken out" and plain(r[2]) in moved)]
    rows = [("moved",) + r[1:] if plain(r[4]) in moved and r[0] == "new" else r for r in rows]
    return sorted(rows, key=lambda r: ["number changed", "taken out", "new", "words changed", "moved"].index(r[0]))


CSS = """body{font:16px/1.5 system-ui,sans-serif;color:#1c2430;background:#fff;max-width:1000px;margin:32px auto;padding:0 20px}
h1{font-size:26px;margin:0 0 4px}p{color:#55606e;margin:0 0 20px}table{border-collapse:collapse;width:100%;table-layout:fixed}
th{text-align:left;font-size:13px;color:#55606e;padding:6px 14px;border-bottom:2px solid #1c2430}
td{vertical-align:top;padding:12px 14px;border-bottom:1px solid #dde2e8;overflow-wrap:break-word}tr{break-inside:avoid}
th:first-child,td:first-child{width:130px;font-weight:600;padding-left:0}small{display:block;color:#6b7684;font-size:13px}
del{background:#fde3df;color:#8c2412}ins{background:#dcf3e3;color:#125c2f;text-decoration:none;font-weight:600}
@media(max-width:600px){td,th{padding:10px 8px}th:first-child,td:first-child{width:78px}body{font-size:15px;margin:20px auto;padding:0 12px}}"""


def compare_page(out, old, new):
    rows, body = compare(old, new), ""
    for kind, p, s, q, t in rows:
        left, right = words_marked(s, t) if s and t else (f"<del>{html.escape(s)}</del>" if s else "", f"<ins>{html.escape(t)}</ins>" if t else "")
        cell = lambda n, x: f"<td><small>{n or 'not there'}</small>{x}</td>"
        body += f"<tr><td>{kind}</td>{cell(p, left)}{cell(q, right)}</tr>\n"
    count = ", ".join(f"{k}: {n}" for k, n in Counter(r[0] for r in rows).items()) or "no change found"
    (Path(out) / "compare.html").write_text(f"<!doctype html><html lang=en><meta charset=utf-8>"
        f"<meta name=viewport content='width=device-width'><title>What changed</title><style>{CSS}</style>"
        f"<h1>What changed</h1><p>{count}. Changed numbers stand first.</p><table><thead><tr><th>What<th>{html.escape(Path(old).name)}<th>{html.escape(Path(new).name)}</thead>{body}</table></html>", "utf-8")
    return rows


def main(a):
    if len(a) == 2 and a[0] == "demo":
        out = Path(a[1])
        out.mkdir(parents=True, exist_ok=True)
        demo_book(out / "rules-old.pdf", 40, 30)
        demo_book(out / "rules-new.pdf", 55, 60, ["Votes may also be given by letter."])
        a = [out, out / "rules-old.pdf", out / "rules-new.pdf"]
        want = {"number changed": 2, "new": 1}
    elif len(a) == 3:
        want = None
    else:
        print(__doc__)
        return 2
    Path(a[0]).mkdir(parents=True, exist_ok=True)
    rows = compare_page(*a)
    for kind, p, s, q, t in rows:
        print(f"{kind} | old {p or '-'}: {s} | new {q or '-'}: {t}")
    if want is None:
        print(f"{len(rows)} changes")
        return 0
    right = Counter(r[0] for r in rows) == want and "<ins>55</ins>" in (Path(a[0]) / "compare.html").read_text("utf-8")
    print("ok    two numbers and one new sentence found" if right else "WRONG the changes that were put in are not the ones found")
    return 0 if right else 1


if __name__ == "__main__":
    run(main)
