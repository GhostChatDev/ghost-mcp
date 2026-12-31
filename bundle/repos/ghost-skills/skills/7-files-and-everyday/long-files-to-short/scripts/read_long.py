#!/usr/bin/env python3
"""Read long files with proof. PDF needs the package pypdf; .txt .md .csv .docx need nothing.

  python3 read_long.py map     OUT FILE [FILE ...]    text of every page + map.md (size, headings, scans)
  python3 read_long.py find    "late fee" FILE [...]  every hit with its page and its sentence
  python3 read_long.py check   NOTES.md FILE [...]    is every quote and number on the page the notes name?
  python3 read_long.py demo    OUT                    small made-up example of all three, checks itself

Places in notes look like this:  "quoted words" [rules p. 4]   or, with one file only:  [p. 4]
Files without pages are cut into parts of about 400 words: [chat part 3].
"""
import re, sys, zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

CITE = re.compile(r"\[(?:([^\[\]]*?),?\s+)?(p|page|part)\.?\s*(\d+)(?:\s*-\s*(\d+))?\]", re.I)
QUOTE = re.compile(r'"([^"]{3,})"')
NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")
COUNTED = re.compile(r"(?i:chapter|part|section|article|annex|appendix)\s+\w+\b|\d{1,2}(?:\.\d+)*[.)]?\s+(?!(?:January|February|March|April|May|June|July|August|September|October|November|December|Januar|Februar|März|Mai|Juni|Juli|Oktober|Dezember)\b)\S")  # 3. Mai is a day


def is_head(line):
    """A short line that is counted (2.1 Boats, Chapter 4) or all in capitals."""
    word = re.sub(r"^[\d.) ]+", "", line)
    return 3 < len(line) < 80 and not line.endswith((".", ",", ";", ":")) and (
        bool(COUNTED.match(line) and word[:1].isupper()) or (line.isupper() and re.search(r"[^\W\d_]{4}", word) is not None))


def docx_text(path):
    word = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        if z.getinfo("word/document.xml").file_size > 80_000_000:
            raise ValueError("the document inside is too big")
        root = ElementTree.fromstring(z.read("word/document.xml"))
    said = lambda t: t.text or "" if t.tag == word + "t" else " " if t.tag in (word + "tab", word + "br") else ""
    return "\n\n".join("".join(map(said, p.iter())).strip() for p in root.iter(word + "p"))


def plain_file(path):
    raw = path.read_bytes()
    if b"\0" in raw[:4000] or path.suffix.lower() in (".xlsx", ".pptx", ".doc", ".odt"):
        raise ValueError(f"{path.name} is no text file: save it as PDF or .docx first")
    return raw.decode("cp1252" if "\ufffd" in raw.decode("utf-8", "replace") else "utf-8-sig", "replace")  # older Windows files


def load(path):
    """-> (word for a place, [text of page 1, page 2, ...])"""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        if b"%PDF" not in path.read_bytes()[:1100]:
            raise ValueError(f"{path.name} is no PDF, or it is broken: ask for a new copy")
        reader = PdfReader(str(path))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError(f"{path.name} has a password: ask the person for an open copy")
        return "p.", drop_running_lines([page.extract_text() or "" for page in reader.pages])
    text = docx_text(path) if path.suffix.lower() == ".docx" else plain_file(path)
    if not text.strip():
        raise ValueError(f"{path.name} is empty")
    if "\f" in text:
        return "p.", drop_running_lines(text.split("\f"))
    parts, now, count = [], [], 0
    for block in re.split(r"\n\s*\n" if re.search(r"\n\s*\n", text) else r"\n", text):
        now.append(block)
        count += len(block.split())
        if count >= 400:
            parts, now, count = parts + ["\n\n".join(now)], [], 0
    return "part", parts + (["\n\n".join(now)] if now else [])


def drop_running_lines(pages):
    """A line at the top or foot of more than half of the pages is a header, not content."""
    if len(pages) < 4:
        return pages
    same = lambda line: line.strip() if COUNTED.match(line.strip()) else re.sub(r"\d+", "#", line.strip())
    rows = [[r for r in p.splitlines() if r.strip()] for p in pages]
    seen = Counter(k for r in rows for k in {same(x) for x in r[:4] + r[-4:]})
    often = {k for k, n in seen.items() if n > len(pages) / 2}
    keep = lambda r: [x for i, x in enumerate(r) if not (same(x) in often and (i < 4 or i >= len(r) - 4))]
    return ["\n".join(keep(r)) for r in rows]


QUOTES = [(x, '"') for x in "\u201c\u201d\u201e\u00ab\u00bb"]  # also the quotes of other languages


def plain(text):
    """One form for comparing: no line breaks or split words, straight quotes, small letters."""
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    for a, b in (*QUOTES, ("\u2019", "'"), ("\u2018", "'"), ("\u00a0", " "), ("\u00ad", "")):
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip().lower()


def sentences(pages):
    """[(page, sentence)]; a heading is a sentence of its own."""
    out = []
    for n, page in enumerate(pages, 1):
        block = ""
        for line in re.sub(r"(\w)-\n(\w)", r"\1\2", page).splitlines() + [""]:
            line = line.strip()
            head = is_head(line)
            if head or not line:
                out += [(n, s.strip()) for s in re.split(r"(?<=[.!?])\s+(?=[\"\u201c\u201e\u00abA-Z\u00c0-\u00de0-9(])", block) if s.strip()]
                block = ""
                if head:
                    out.append((n, line))
            else:
                block += " " + line
    return out


def make_map(out, files):
    rows = ["# Map", ""]
    for f in map(Path, files):
        word, pages = load(f)
        total = sum(len(p.split()) for p in pages)
        thin = [n for n, p in enumerate(pages, 1) if len(p.split()) < 8]
        body = "".join(f"\n===== {f.stem} {word} {n} =====\n{p}\n" for n, p in enumerate(pages, 1))
        (out / f"{f.name}.pages.txt").write_text(body, "utf-8")
        rows += [f"## {f.name}", "", f"- {len(pages)} {'pages' if word == 'p.' else 'parts'}, {total} words, "
                 f"{max(1, round(total / 230))} min to read"]
        if thin:
            rows.append(f"- ALMOST NO TEXT on {word} {', '.join(map(str, thin))}: a picture or a scan. "
                        "Look at these pages with your eyes, or say that you could not read them.")
        heads = {}
        for n, s in sentences(pages):
            if is_head(s):
                heads.setdefault(re.sub(r"\s+", " ", s), []).append(n)
        rows += [f"- {word} {n[0]}: {s}" + (f" (again on {n[1]})" if len(n) > 1 else "") for s, n in list(heads.items())[:150]] + [""]
    (out / "map.md").write_text("\n".join(rows), "utf-8")
    return rows


def find(words, files):
    hits = []
    for f in map(Path, files):
        word, pages = load(f)
        hits += [f"{f.stem} {word} {n}: {s}" for n, s in sentences(pages) if plain(words) in plain(s)]
    return hits


def check(notes, files):
    """Every quote must stand on the page that is named; every number of that line too."""
    if len({Path(f).stem.lower() for f in files}) < len(files):
        raise ValueError("two files have the same name: rename one, so that a place says which is meant")
    books = {Path(f).stem.lower(): [plain(p) for p in load(f)[1]] for f in files}
    good, wrong, look = 0, [], []
    for row, line in enumerate(Path(notes).read_text("utf-8").splitlines(), 1):
        line = line.translate({ord(a): b for a, b in QUOTES})
        start, cites = 0, list(CITE.finditer(line))
        if not cites and (QUOTE.search(line) or (NUMBER.search(line) and not line.startswith("#"))):
            look.append(f"line {row}: a number or quote without a place: {line.strip()[:80]}")
        for c in cites:
            said, start = line[start:c.start()], c.end()
            name = (c[1] or "").strip().lower()
            pages = books.get(name) if name else next(iter(books.values())) if len(books) == 1 else None
            if pages is None:
                wrong.append(f"line {row}: which file is meant by {c[0]}?")
                continue
            first, last = int(c[3]), int(c[4] or c[3])
            if not 1 <= first <= last <= len(pages):
                wrong.append(f"line {row}: {c[0]} does not exist, the file has {len(pages)}")
                continue
            here = " ".join(pages[first - 1:last])
            for q in QUOTE.findall(said):
                if plain(q).rstrip(".,") in here:
                    good += 1
                else:
                    other = [str(n) for n, p in enumerate(pages, 1) if plain(q).rstrip(".,") in p]
                    wrong.append(f'line {row}: "{q[:60]}" is not at {c[0]}' + (f", it is at {', '.join(other)}" if other else ", nor anywhere in the file"))
            for num in NUMBER.findall(re.sub(r"^\s*\d+[.)]\s", "", QUOTE.sub("", said))):
                if re.search(rf"(?<![\d.,]){re.escape(num)}(?!\d)(?![.,]\d)", here):
                    good += 1
                else:
                    look.append(f"line {row}: the number {num} is not at {c[0]} as digits: worked out, or wrong?")
    return good, wrong, look


def demo_pdf(path, pages):
    """A tiny PDF written by hand, so the example needs no second package."""
    objects = ["<</Type/Catalog/Pages 2 0 R>>", "", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    for lines in pages:
        text = "BT /F1 12 Tf 60 780 Td 18 TL " + " ".join("(%s) Tj T*" % x.replace("(", "\\(").replace(")", "\\)") for x in lines) + " ET"
        objects += [f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents {len(objects) + 2} 0 R>>", f"<</Length {len(text)}>>stream\n{text}\nendstream"]
    objects[1] = f"<</Type/Pages/Count {len(pages)}/Kids[{' '.join(f'{4 + 2 * i} 0 R' for i in range(len(pages)))}]>>"
    data, at = "%PDF-1.4\n", []
    for n, o in enumerate(objects, 1):
        at.append(len(data))
        data += f"{n} 0 obj\n{o}\nendobj\n"
    data += f"xref\n0 {len(at) + 1}\n0000000000 65535 f \n" + "".join(f"{x:010d} 00000 n \n" for x in at) + f"trailer<</Size {len(at) + 1}/Root 1 0 R>>\nstartxref\n{len(data)}\n%%EOF"
    Path(path).write_bytes(data.encode("latin-1"))


def demo_book(path, fee, days, extra=()):
    """Five pages of invented club rules; page 4 is empty, like a scan."""
    body = [["1. Joining", "Anyone from the age of 16 may join the club.", f"The fee is {fee} euros a year and is due on 1 March."],
            ["2. Boats", "A boat may be kept out for 3 hours.", "Whoever breaks a boat tells the har-", "bour master on the same day."],
            ["3. Leaving", f"A member may leave with {days} days of notice.", "Fees already paid are not given back."], [],
            ["4. Changes", "The board may change these rules once a year.", "Members get 60 days of notice before a change.", *extra]]
    demo_pdf(path, [["Harbour Lane Boat Club", *b, f"Page {n} of 5"] if b else [] for n, b in enumerate(body, 1)])


def demo(out):
    rules, notes = out / "rules.pdf", out / "notes.md"
    demo_book(rules, 55, 60)
    notes.write_text('# Notes\n- The fee is 55 euros a year [p. 1]\n- Damage: "tells the harbour master on the same day" [p. 2]\n'
                     '- "Fees already paid are not given back" [p. 1]\n- "Dogs are welcome on board" [p. 2]\n- Leaving takes 90 days [p. 3]\n', "utf-8")
    shown, hits = "\n".join(make_map(out, [rules])), find("harbour master", [rules])
    good, wrong, look = check(notes, [rules])
    print("The example notes have three mistakes on purpose:", *wrong, *look, sep="\n  ")
    tests = {"5 pages": "5 pages" in shown, "scan found": "p. 4: a picture" in shown, "headings": "p. 3: 3. Leaving" in shown,
             "running title gone": "Boat Club" not in (out / "rules.pdf.pages.txt").read_text("utf-8"),
             "split word found": len(hits) == 1 and " p. 2:" in hits[0], "good notes pass": good == 2,
             "wrong page named": any("it is at 3" in w for w in wrong), "made-up quote caught": any("nor anywhere" in w for w in wrong),
             "wrong number caught": any("90" in x for x in look)}
    for name, ok in tests.items():
        print("ok   " if ok else "WRONG", name)
    return all(tests.values())


def main(a):
    [Path(a[1]).mkdir(parents=True, exist_ok=True)] if len(a) > 1 and a[0] in ("demo", "map") else None
    if len(a) == 2 and a[0] == "demo":
        return 0 if demo(Path(a[1])) else 1
    if len(a) >= 3 and a[0] == "map":
        print("\n".join(make_map(Path(a[1]), a[2:])))
    elif len(a) >= 3 and a[0] == "find":
        print("\n".join(find(a[1], a[2:])) or "Not found. Try another word for it before you say it is not in there.")
    elif len(a) >= 3 and a[0] == "check":
        good, wrong, look = check(a[1], a[2:])
        print("\n".join(["WRONG " + w for w in wrong] + ["LOOK  " + x for x in look] + [f"{good} proved, {len(wrong)} wrong, {len(look)} to look at"]))
        return 1 if wrong else 0
    else:
        print(__doc__)
        return 2
    return 0


def run(main):
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as x:
        if not isinstance(x, (OSError, ValueError, KeyError, zipfile.BadZipFile, ElementTree.ParseError)) and "pypdf" not in type(x).__module__: raise
        sys.exit(f"STOP  there is no file {x.filename}" if isinstance(x, FileNotFoundError) else f"STOP  the file is broken or cannot be read: {x}")


if __name__ == "__main__":
    run(main)
