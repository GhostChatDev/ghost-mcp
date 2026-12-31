"""Check any PowerPoint file and put all its slides on one picture. Needs python-pptx; pictures need LibreOffice and pdftoppm.

    python3 scripts/check_slides.py demo OUT_FOLDER
    python3 scripts/check_slides.py check    deck.pptx               too much text, small letters, things outside, no notes ...
    python3 scripts/check_slides.py pictures deck.pptx OUT_FOLDER    slide-1.png ... and all.png with every slide

The text check is an estimate from letter widths. The pictures are the proof: look at them.
"""
import math, shutil, subprocess, sys, tempfile
from pathlib import Path
from pptx import Presentation
from pptx.exc import PackageNotFoundError
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

PT = 12700


def font_size(shape, run_pr, level):
    """Ask the run, the shape, its layout and the master in turn, as PowerPoint does."""
    if run_pr is not None and run_pr.get("sz"):
        return int(run_pr.get("sz")) / 100
    tag, homes = qn(f"a:lvl{level + 1}pPr"), [shape._element]
    if shape.is_placeholder:
        idx, kind = shape.placeholder_format.idx, shape.placeholder_format.type
        layout = shape.part.slide_layout
        homes += [p._element for p in layout.placeholders if p.placeholder_format.idx == idx]
        style = "p:titleStyle" if kind in (1, 3) else "p:bodyStyle"
        homes.append(layout.slide_master._element.find(".//" + qn(style)))
    for home in homes:
        for pr in home.iter(tag) if home is not None else []:
            d = pr.find(qn("a:defRPr"))
            if d is not None and d.get("sz"):
                return int(d.get("sz")) / 100
    return 18


def text_height(shape):
    """Estimated height of the text in points, and the smallest letters in it."""
    body = shape.text_frame._txBody.find(qn("a:bodyPr"))
    fit = body.find(qn("a:normAutofit"))
    scale = int(fit.get("fontScale", 100000)) / 100000 if fit is not None else 1
    inset = sum(int(body.get(k, 91440)) for k in ("lIns", "rIns"))
    width, total, smallest = max(1, (shape.width - inset) / PT), 0, 999
    for p in shape.text_frame.paragraphs:
        text = "".join(r.text for r in p.runs)
        size = max([font_size(shape, r._r.find(qn("a:rPr")), p.level) for r in p.runs if r.text.strip()] or [font_size(shape, None, p.level)]) * scale
        if text.strip():
            smallest = min(smallest, size)
        rows = 1 if body.get("wrap") == "none" else max(1, math.ceil(len(text) * size * 0.49 / width))
        after = p.space_after.pt if hasattr(p.space_after, "pt") else 0
        total += rows * size * 1.2 + after
    return total, smallest


def check(path):
    prs, found = Presentation(str(path)), []
    W, H = prs.slide_width, prs.slide_height
    titles = []
    for n, slide in enumerate(prs.slides, 1):
        say = lambda text: found.append(f"slide {n}: {text}")
        words, boxes = 0, []
        for s in slide.shapes:
            if None in (s.left, s.top, s.width, s.height):
                continue
            if s.left < -PT or s.top < -PT or s.left + s.width > W + PT or s.top + s.height > H + PT:
                say(f"'{s.name}' sticks out of the slide")
            if s.shape_type == 13 and not s._element.nvPicPr.cNvPr.get("descr"):
                say(f"'{s.name}' has no words for blind people (alt text)")
            if s.is_placeholder and s.has_text_frame and not s.text_frame.text.strip():
                say(f"empty box '{s.name}': delete it")
            if s.has_text_frame and s.text_frame.text.strip():
                words += len(s.text_frame.text.split())
                tall, small = text_height(s)
                if tall > s.height / PT * 1.08 + 4:
                    say(f"'{s.name}' has about {tall:.0f} pt of text in a box of {s.height / PT:.0f} pt: {s.text_frame.text[:40]!r}")
                if small < 14:
                    say(f"letters of {small:g} pt in '{s.name}': nobody reads that from the back")
                boxes.append((s.name, s.left, s.top, s.left + s.width, s.top + min(s.height, tall * PT)))
            elif s.shape_type in (3, 13, 19) or getattr(s, "has_chart", False):
                boxes.append((s.name, s.left, s.top, s.left + s.width, s.top + s.height))
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                over = [min(a[k + 2], b[k + 2]) - max(a[k], b[k]) for k in (1, 2)]
                if min(over) > Inches(0.12):
                    say(f"'{a[0]}' and '{b[0]}' lie on each other")
        title = slide.shapes.title
        if title is None or not title.text.strip():
            say("no title: it is missing in the outline and for blind people")
        else:
            titles.append(title.text)
        if words > 45:
            say(f"{words} words: people read or listen, not both. Under 30 is good")
        if not (slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip()):
            say("no notes for the speaker")
    for t in {t for t in titles if titles.count(t) > 1}:
        found.append(f"two slides have the same title: {t!r}")
    print("The story, title by title:\n" + "\n".join(f"  {i}. {t}" for i, t in enumerate(titles, 1)))
    print("\n".join(f"- {f}" for f in found) or "Nothing to mend found. Now look at the pictures.")
    return found


def pictures(path, folder):
    from PIL import Image
    Presentation(str(path))  # stops here if it is no PowerPoint file
    office, painter = shutil.which("soffice") or shutil.which("libreoffice"), shutil.which("pdftoppm")
    if not (office and painter):
        sys.exit("LibreOffice or pdftoppm is not here. Ask the person to look through the slides, and say that you did not see them.")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([office, f"-env:UserInstallation=file://{t}/profile", "--headless", "--convert-to", "pdf", "--outdir", t, str(path)], capture_output=True, timeout=100)
        subprocess.run([painter, "-scale-to-x", "1280", "-scale-to-y", "-1", "-png", str(Path(t) / (Path(path).stem + ".pdf")), str(folder / "slide")], check=True)
    shots = [Image.open(f) for f in sorted(folder.glob("slide-*.png"))]
    w, h, across = 640, round(640 * shots[0].height / shots[0].width), 3 if len(shots) > 4 else 2
    sheet = Image.new("RGB", (across * (w + 12) + 12, math.ceil(len(shots) / across) * (h + 12) + 12), "#8a8f8f")
    for i, shot in enumerate(shots):
        sheet.paste(shot.resize((w, h), Image.LANCZOS), (12 + i % across * (w + 12), 12 + i // across * (h + 12)))
    sheet.save(folder / "all.png")
    print(f"{len(shots)} slides in {folder}. Look at all.png first, then at each one that is full.")


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    good = prs.slides.add_slide(prs.slide_layouts[5])
    good.shapes.title.text = "One thought stands here"
    good.notes_slide.notes_text_frame.text = "Say it, then wait."
    bad = prs.slides.add_slide(prs.slide_layouts[5])
    bad.shapes.title.text = "Everything about our year"
    for x, y, w, h, size, many in ((1, 2, 5, 1, 20, 40), (4, 2.2, 5, 1, 11, 6), (11, 5, 4, 1, 20, 3)):
        box = bad.shapes.add_textbox(*map(Inches, (x, y, w, h)))
        box.text_frame.word_wrap = True
        r = box.text_frame.paragraphs[0].add_run()
        r.text, r.font.size = "too many words " * (many // 3), Pt(size)
    prs.save(folder / "bad.pptx")
    found = check(folder / "bad.pptx")
    ok = not any(f.startswith("slide 1") for f in found) and all(any(w in f for f in found) for w in ("pt of text in a box", "letters of 11 pt", "sticks out", "lie on each other", "words: people", "no notes"))
    print("faults:", "none" if ok else "the check missed something")
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "demo":
        sys.exit(demo(Path(a[1])))
    if (a[:1], len(a)) not in ((["check"], 2), (["pictures"], 3)):
        sys.exit(__doc__)
    try:
        if a[0] == "pictures":
            pictures(a[1], a[2])
        else:
            sys.exit(1 if check(a[1]) else 0)
    except (PackageNotFoundError, KeyError):
        sys.exit(f"STOP  there is no file {a[1]}, or it is no .pptx. An old .ppt: open it and save it as .pptx first.")
    except (OSError, ValueError, subprocess.SubprocessError) as x:
        sys.exit(f"STOP  {str(x)[:300]}")
