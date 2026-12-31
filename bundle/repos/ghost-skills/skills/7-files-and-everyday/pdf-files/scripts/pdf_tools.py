"""Read, join, split, turn, fill in, shrink and check PDF files. Needs the Python package pypdf.
Shrinking also needs Pillow. "pictures" needs the program pdftoppm (part of poppler).

    python3 scripts/pdf_tools.py demo OUT_FOLDER             every job once, checked (also needs reportlab)
    python3 scripts/pdf_tools.py check   in.pdf              pages, sizes, scans, tags, letters, links
    python3 scripts/pdf_tools.py text    in.pdf [out.txt]
    python3 scripts/pdf_tools.py join    out.pdf a.pdf b.pdf c.pdf
    python3 scripts/pdf_tools.py pages   in.pdf out.pdf 1-3,7,9-     takes these pages, in this order (1-2,4- leaves out page 3)
    python3 scripts/pdf_tools.py turn    in.pdf out.pdf 90 [2,4-5]   to the right; all pages if none are named
    python3 scripts/pdf_tools.py fields  in.pdf              the blanks of a form, as JSON to fill in
    python3 scripts/pdf_tools.py fill    in.pdf out.pdf answers.json
    python3 scripts/pdf_tools.py shrink  in.pdf out.pdf [120]        largest pictures to this many dots per inch
    python3 scripts/pdf_tools.py pictures in.pdf OUT_FOLDER [80]     each page as a PNG, to look at
The file that comes in is never written over.
"""
import io, json, re, shutil, subprocess, sys
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError


def read(path):
    r = PdfReader(str(path))
    if r.is_encrypted and not r.decrypt(""):
        sys.exit(f"{path} is locked with a password. Ask the person for it, do not try to get around it.")
    return r


def save(w, out, *sources):
    if any(Path(out).resolve() == Path(s).resolve() for s in sources):
        sys.exit("Give the result another name, so that the first file stays as it was.")
    w.write(str(out))
    print(f"{out}: {len(w.pages)} pages, {Path(out).stat().st_size / 1024:.0f} KB")


def numbers(words, count):
    """'1-3,7,9-' becomes a list that counts from 0."""
    out = []
    for part in words.replace(" ", "").split(","):
        if not re.fullmatch(r"\d+|\d+-\d*|-\d+", part):
            sys.exit(f"'{part}' is no page. Write pages like 1-3,7,9-")
        a, dash, b = part.partition("-")
        first, last = int(a or 1), int(b or count) if dash else int(a)
        if not 1 <= first <= last <= count:
            sys.exit(f"'{part}' does not fit: the file has {count} pages.")
        out += range(first - 1, last)
    return out


def check(path):
    r = read(path)
    root, fonts, bare, links = r.trailer["/Root"], {}, [], 0
    for n, p in enumerate(r.pages, 1):
        res = p.get("/Resources", {}).get_object()
        for f in res.get("/Font", {}).get_object().values() if "/Font" in res else []:
            f = f.get_object()
            f = f["/DescendantFonts"][0].get_object() if "/DescendantFonts" in f else f
            d = f.get("/FontDescriptor", {}).get_object() if "/FontDescriptor" in f else {}
            fonts[str(f.get("/BaseFont", "?"))] = any(k in d for k in ("/FontFile", "/FontFile2", "/FontFile3")) or f.get("/Subtype") == "/Type3"
        if not (p.extract_text() or "").strip():
            bare.append(n)
        links += sum("/A" in a.get_object() for a in p.get("/Annots", []) or [])
    mark = root.get("/MarkInfo", {})
    facts = {"pages": len(r.pages), "sizes in mm": sorted({f"{float(p.mediabox.width) / 72 * 25.4:.0f} x {float(p.mediabox.height) / 72 * 25.4:.0f}" for p in r.pages}),
             "title": r.metadata.title if r.metadata else None, "language": root.get("/Lang"), "tagged for screen readers": bool(mark and mark.get_object().get("/Marked")),
             "bookmarks": len(r.outline), "links": links, "form blanks": len(r.get_fields() or {}),
             "letters not inside the file": [f for f, ok in fonts.items() if not ok], "pages without text (a scan, a picture or empty)": bare}
    print(json.dumps(facts, indent=1, ensure_ascii=False))
    return facts


def text(path, out=None):
    words = "\n\n".join(f"--- page {n} ---\n{p.extract_text()}" for n, p in enumerate(read(path).pages, 1))
    Path(out).write_text(words, encoding="utf-8") if out else print(words)


def take(path, out, which):
    r, w = read(path), PdfWriter()
    for i in numbers(which, len(r.pages)):
        w.add_page(r.pages[i])
    save(w, out, path)


def join(out, *paths):
    w = PdfWriter()
    for p in paths:
        w.append(read(p), outline_item=Path(p).stem)
    save(w, out, *paths)


def turn(path, out, angle, which=None):
    if int(angle) % 90:
        sys.exit("Pages turn by 90, 180 or 270.")
    w = PdfWriter(clone_from=read(path))
    for i in numbers(which or "1-", len(w.pages)):
        w.pages[i].rotate(int(angle))
    save(w, out, path)


def fields(path):
    out = {}
    for name, f in (read(path).get_fields() or {}).items():
        kind = {"/Tx": "text", "/Btn": "tick", "/Ch": "choice", "/Sig": "signature"}.get(f.get("/FT"), "?")
        out[name] = {"kind": kind, "now": str(f.get("/V", "")), "may be": [str(s) for s in f.get("/_States_", [])]}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return out


def fill(path, out, answers):
    if not isinstance(answers, dict):
        answers = json.loads(Path(answers).read_text(encoding="utf-8"))
    r = read(path)
    if not r.get_fields():
        sys.exit("This file has no blanks to fill in: the lines are only drawn. Offer a new page with the answers.")
    unknown = set(answers) - set(r.get_fields())
    if unknown:
        sys.exit(f"The form has no blank called {sorted(unknown)}. Look at 'fields' first.")
    w = PdfWriter(clone_from=r)
    for p in w.pages:
        if "/Annots" in p:
            w.update_page_form_field_values(p, answers, auto_regenerate=False)
    save(w, out, path)


def shrink(path, out, dpi="120"):
    from PIL import Image
    w = PdfWriter(clone_from=read(path))
    for p in w.pages:
        # a picture is never wider than its page, so the page tells how many dots are enough
        limit = float(max(p.mediabox.width, p.mediabox.height)) / 72 * int(dpi)
        for im in p.images:
            if im.image is None or im.indirect_reference is None:
                continue
            raw, pic = len(im.data), im.image
            if max(pic.size) > limit:
                pic = pic.resize([max(1, round(s * limit / max(pic.size))) for s in pic.size], Image.LANCZOS)
            pic = pic.convert("L" if pic.mode in ("1", "L") else "RGB")
            trial = io.BytesIO()
            pic.save(trial, "JPEG", quality=72)
            if trial.tell() < raw * 0.9 and im.image.mode not in ("RGBA", "LA"):
                im.replace(pic, quality=72)
        p.compress_content_streams()
    w.compress_identical_objects()
    save(w, out, path)
    if Path(out).stat().st_size >= Path(path).stat().st_size:
        print("Not smaller. The pictures are small already: give the person the first file.")


def pictures(path, folder, dpi="80"):
    tool = shutil.which("pdftoppm")
    if not tool:
        sys.exit("pdftoppm is not here. Open the PDF in a browser and take a picture of every page instead.")
    Path(folder).mkdir(parents=True, exist_ok=True)
    subprocess.run([tool, "-r", str(dpi), "-png", str(path), str(Path(folder) / "page")], check=True)
    print(f"{len(list(Path(folder).glob('page-*.png')))} pictures in {folder}. Look at every one.")


def demo(folder):
    from PIL import Image, ImageFilter
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas
    folder.mkdir(parents=True, exist_ok=True)
    f = lambda n: folder / n
    c = Canvas(str(f("form.pdf")), pagesize=(420, 300))
    c.setTitle("Borrow a tool"); c.setFont("Helvetica-Bold", 18); c.drawString(36, 250, "Borrow a tool")
    c.setFont("Helvetica", 11); c.drawString(36, 206, "Your name"); c.drawString(36, 166, "Which tool"); c.drawString(60, 126, "I bring it back within a week")
    c.acroForm.textfield(name="name", x=120, y=198, width=250, height=22, borderWidth=0.5, fontSize=11)
    c.acroForm.textfield(name="tool", x=120, y=158, width=250, height=22, borderWidth=0.5, fontSize=11)
    c.acroForm.checkbox(name="promise", x=36, y=122, size=16, borderWidth=0.5)
    c.save()
    grain = Image.effect_noise((2400, 1600), 60).filter(ImageFilter.GaussianBlur(2))
    sky = Image.linear_gradient("L").resize((2400, 1600))
    c = Canvas(str(f("photos.pdf")), pagesize=(595, 842))
    for n in range(1, 4):
        c.setFont("Helvetica", 14); c.drawString(40, 790, f"Photo page {n}")
        c.drawImage(ImageReader(Image.merge("RGB", [Image.blend(grain, sky, 0.2 * n), Image.blend(grain, sky, 0.3), Image.blend(sky, grain, 0.7)])), 40, 420, 510, 340); c.showPage()
    c.save()
    faults = []
    want = lambda ok, what: None if ok else faults.append(what)
    want(set(fields(f("form.pdf"))) == {"name", "tool", "promise"}, "the blanks of the form")
    fill(f("form.pdf"), f("form-filled.pdf"), {"name": "Mira Olsen", "tool": "Cordless drill", "promise": "/Yes"})
    got = read(f("form-filled.pdf")).get_fields()
    want(got["name"].get("/V") == "Mira Olsen" and got["promise"].get("/V") == "/Yes", "filling in")
    shrink(f("photos.pdf"), f("photos-small.pdf"))
    want(f("photos-small.pdf").stat().st_size < f("photos.pdf").stat().st_size / 3, "shrinking")
    join(f("joined.pdf"), f("form-filled.pdf"), f("photos-small.pdf"))
    want(check(f("joined.pdf"))["pages"] == 4, "joining")
    take(f("joined.pdf"), f("taken.pdf"), "4,2-3")
    want("Photo page 3" in read(f("taken.pdf")).pages[0].extract_text(), "taking pages in order")
    turn(f("taken.pdf"), f("turned.pdf"), 90, "1")
    want([p.rotation for p in read(f("turned.pdf")).pages] == [90, 0, 0], "turning")
    if shutil.which("pdftoppm"):
        pictures(f("joined.pdf"), folder / "pages")
    print("faults:", faults or "none")
    return 1 if faults else 0


if __name__ == "__main__":
    # the job, and how many words may follow it
    jobs = {"check": (check, 1, 1), "text": (text, 1, 2), "join": (join, 2, 999), "pages": (take, 3, 3), "turn": (turn, 3, 4), "fields": (fields, 1, 1),
            "fill": (fill, 3, 3), "shrink": (shrink, 2, 3), "pictures": (pictures, 2, 3)}
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "demo":
        sys.exit(demo(Path(a[1])))
    if not a or a[0] not in jobs or not jobs[a[0]][1] <= len(a) - 1 <= jobs[a[0]][2]:
        sys.exit(__doc__)
    try:
        jobs[a[0]][0](*a[1:])
    except FileNotFoundError as x:
        sys.exit(f"STOP  there is no file {x.filename}")
    except PyPdfError as x:
        sys.exit(f"STOP  this is no PDF, or it is broken ({x}). Ask for a new copy, or open it in a browser and print it to a new PDF.")
    except (OSError, ValueError) as x:
        sys.exit(f"STOP  {x}")
