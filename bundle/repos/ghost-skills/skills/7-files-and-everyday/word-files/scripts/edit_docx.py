"""Look into a Word file, change words in it without breaking its look, and check it. Needs python-docx.

    python3 scripts/edit_docx.py demo OUT_FOLDER                 a whole example, made and checked
    python3 scripts/edit_docx.py show    in.docx                 every paragraph with its style, tables, pictures
    python3 scripts/edit_docx.py replace in.docx out.docx words.json     {"old words": "new words", ...}
    python3 scripts/edit_docx.py check   in.docx                 finds what a careful person would mend
    python3 scripts/edit_docx.py pictures in.docx OUT_FOLDER [80]        pages as PNG (needs LibreOffice and pdftoppm)

Words are found also when Word has cut them into pieces inside, in the text, tables, links, text boxes,
headers and footers. The new words take the look of the first old letter. The first file is never written over.
"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

BLANK = re.compile(r"\{\{.*?\}\}|\[[A-Z][A-Z _-]{2,}\]|\bTODO\b|\bXXX+|lorem ipsum", re.I | re.S)


def parts(doc):
    """The text itself, then every header and footer that is really there."""
    yield "text", doc.element.body
    seen = set()
    for s in doc.sections:
        for name in ("header", "footer", "first_page_header", "first_page_footer", "even_page_header", "even_page_footer"):
            h = getattr(s, name)
            if not h.is_linked_to_previous and id(h.part) not in seen:
                seen.add(id(h.part))
                yield name.replace("_", " "), h._element


def letters(p):
    """The text pieces that belong to this paragraph itself, not to a text box inside it."""
    return [t for t in p.iter(qn("w:t")) if next(t.iterancestors(qn("w:p"))) is p]


def replace_in(p, words, done):
    """Finds the words in the joined text, then writes each piece back into its own place."""
    pieces, start = letters(p), 0
    # the longest first, and all in one walk, so that new words are never replaced again
    any_of = re.compile("|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)))
    while hit := any_of.search("".join(t.text or "" for t in pieces), start):
        at, end, new, here, first = hit.start(), hit.end(), words[hit[0]], 0, True
        for t in pieces:
            text = t.text or ""
            a, b = max(at - here, 0), min(end - here, len(text))
            here += len(text)
            if a < b:
                t.text = text[:a] + (new if first else "") + text[b:]
                t.set(qn("xml:space"), "preserve")
                first = False
        done[hit[0]] += 1
        start = at + len(new)


def replace(src, out, words):
    if Path(src).resolve() == Path(out).resolve():
        sys.exit("Give the result another name, so that the first file stays as it was.")
    words = words if isinstance(words, dict) else json.loads(Path(words).read_text(encoding="utf-8"))
    if not words or "" in words:
        sys.exit("Name at least one word to look for.")
    doc, done = Document(str(src)), dict.fromkeys(words, 0)
    for _, root in parts(doc):
        for p in root.iter(qn("w:p")):
            replace_in(p, words, done)
    doc.save(str(out))
    for old, n in done.items():
        print(f"{n:4} x  {old!r} -> {words[old]!r}" + ("   NOT FOUND" if not n else ""))
    return done


def show(src):
    doc = Document(str(src))
    for name, root in parts(doc):
        print(f"--- {name} ---")
        for p in root.iter(qn("w:p")):
            q = Paragraph(p, doc)
            text = "".join(t.text or "" for t in letters(p))
            where = "table" if next(p.iterancestors(qn("w:tbl")), None) is not None else ""
            pictures = len(list(p.iter(qn("wp:docPr"))))
            if text.strip() or pictures:
                print(f"{q.style.name[:18]:18} {where:5} {text}" + (f"  [{pictures} picture]" if pictures else ""))
    print(f"{len(doc.tables)} tables, {len(doc.inline_shapes)} pictures, {len(doc.sections)} sections")


def check(src):
    doc, found = Document(str(src)), []
    body = doc.element.body
    levels, empty = [], 0
    for p in doc.paragraphs:
        text, style = p.text.strip(), p.style.name
        if m := re.match(r"Heading (\d)", style):
            if levels and int(m[1]) > levels[-1] + 1:
                found.append(f"heading jumps from {levels[-1]} to {m[1]}: {text[:50]}")
            levels.append(int(m[1]))
            if not text:
                found.append("an empty heading")
        elif text and style == "Normal" and len(text) < 70 and text[-1] not in ".:!?," and p.runs and all(r.bold for r in p.runs if r.text.strip()):
            found.append(f"looks like a heading but is only bold text: {text[:50]}")
        if style == "Normal" and re.match(r"([-•*\u2013]|\d+[.)])\s", text):
            found.append(f"a list typed by hand: {text[:50]}")
        quiet = not text and not p._p.findall(".//" + qn("w:drawing")) and not p._p.findall(".//" + qn("w:br")) and p._p.find(".//" + qn("w:sectPr")) is None
        empty = empty + 1 if quiet else 0
        if empty == 2:
            found.append("empty lines are used as space: set the space in the style")
    for name, root in parts(doc):
        for p in root.iter(qn("w:p")):
            for m in BLANK.finditer("".join(t.text or "" for t in letters(p))):
                found.append(f"left to fill in ({name}): {m[0][:50]}")
    for n, t in enumerate(doc.tables, 1):
        if len(t.rows) > 1 and t.rows[0]._tr.find(".//" + qn("w:tblHeader")) is None:
            found.append(f"table {n}: its head does not come back on the next page")
    for d in body.iter(qn("wp:docPr")):
        if not d.get("descr"):
            found.append(f"picture without words for blind readers: {d.get('name')}")
    if len(body.findall(".//" + qn("w:ins")) + body.findall(".//" + qn("w:del"))):
        found.append("there are tracked changes: ask the person if they stay")
    print("\n".join(f"- {f}" for f in found) or "Nothing to mend found. Now look at the pages.")
    return found


def pictures(src, folder, dpi="80"):
    office, painter = shutil.which("soffice") or shutil.which("libreoffice"), shutil.which("pdftoppm")
    if not (office and painter):
        sys.exit("LibreOffice or pdftoppm is not here. Ask the person to open the file and look, and say that you did not see it.")
    Document(str(src))  # stops here if it is no Word file
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([office, f"-env:UserInstallation=file://{t}/profile", "--headless", "--convert-to", "pdf", "--outdir", t, str(src)], capture_output=True, timeout=90)
        subprocess.run([painter, "-r", str(dpi), "-png", str(Path(t) / (Path(src).stem + ".pdf")), str(folder / "page")], check=True)
    print(f"{len(list(folder.glob('page-*.png')))} pictures in {folder}. Look at every one.")


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "{{firm}}, tools for rent"
    doc.add_heading("Rental agreement", 1)
    p = doc.add_paragraph("This is between {{firm}} and ")
    for piece, bold in (("{{na", True), ("me", True), ("}}", True), (". It starts on {{d", None), ("ate}} and costs ", None), ("{{price}}", True), (" a day.", None)):
        p.add_run(piece).bold = bold  # Word cuts words into pieces like this by itself
    t = doc.add_table(2, 2, style="Light Grid Accent 1")
    for cell, text in zip((c for r in t.rows for c in r.cells), ("Tool", "Back on", "Floor sander", "{{date}}")):
        cell.text = text
    src, out = folder / "agreement-blank.docx", folder / "agreement.docx"
    doc.save(str(src))
    before = src.read_bytes()
    words = {"{{firm}}": "Holm & Daughter", "{{name}}": "Mira Olsen", "{{date}}": "4 March", "{{price}}": "18 euros"}
    done = replace(src, out, words)
    show(out)
    new, old = Document(str(out)), Document(str(src))
    runs = {r.text: r.bold for r in new.paragraphs[1].runs if r.text}
    faults = [what for bad, what in [
        (done != {"{{firm}}": 2, "{{name}}": 1, "{{date}}": 2, "{{price}}": 1}, "not every place was found"),
        (new.paragraphs[1].text != "This is between Holm & Daughter and Mira Olsen. It starts on 4 March and costs 18 euros a day.", "the sentence is wrong"),
        (not runs.get("Mira Olsen") or not runs.get("18 euros"), "bold was lost"), (new.styles.element.xml != old.styles.element.xml, "the styles changed"),
        (any("fill in" in f for f in check(out)), "a blank is left"), (not any("fill in" in f for f in check(src)), "the check sees no blanks"), (src.read_bytes() != before, "the first file changed")] if bad]
    print("faults:", faults or "none")
    return 1 if faults else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "demo":
        sys.exit(demo(Path(a[1])))
    jobs = {"show": (show, 2, 2), "replace": (replace, 4, 4), "check": (check, 2, 2), "pictures": (pictures, 3, 4)}
    if not a or a[0] not in jobs or not jobs[a[0]][1] <= len(a) <= jobs[a[0]][2]:
        sys.exit(__doc__)
    try:
        jobs[a[0]][0](*a[1:])
    except (PackageNotFoundError, KeyError):
        sys.exit(f"STOP  there is no file {a[1]}, or it is no .docx. An old .doc: open it and save it as .docx first.")
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as x:
        sys.exit(f"STOP  {str(x)[:300]}")
