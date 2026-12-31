"""Make a clean PDF report from a small JSON file. Needs the Python package reportlab.

    python3 scripts/make_pdf.py demo OUT_FOLDER        a whole example, made and checked
    python3 scripts/make_pdf.py build in.json out.pdf  your own text

The JSON: {"title", "subtitle", "author", "lang": "en", "page": "A4" or "letter",
"accent": "#1f5f5b", "contents": true, "blocks": [...]}. "lang" also chooses the words at the foot of the
page and comma or point in the numbers of a chart. One block is one of:
  {"h1": "..."}  {"h2": "..."}  {"p": "text with **bold** and [words](https://link)"}
  {"list": ["...", "..."]}  {"steps": ["...", "..."]}  {"note": "..."}  {"break": true}
  {"table": {"head": [...], "rows": [[...]], "align": "lrr", "total": true, "caption": "..."}}
  {"bars": {"rows": [["label", 12], ...], "unit": " h", "caption": "..."}}
  {"image": "file.png", "caption": "...", "width_mm": 120}
"""
import json, os, re, sys
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, Image, KeepTogether,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.doctemplate import LayoutError
from reportlab.platypus.tableofcontents import TableOfContents

FONTS = [("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"), ("arial.ttf", "arialbd.ttf"),
         ("Arial.ttf", "Arial Bold.ttf"), ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"), ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf")]
PLACES = ["/usr/share/fonts", "/usr/local/share/fonts", "~/.fonts", "~/.local/share/fonts", "/Library/Fonts",
          "/System/Library/Fonts/Supplemental", "C:/Windows/Fonts"]
FOOT = {"en": "Page {} of {}", "de": "Seite {} von {}", "fr": "Page {} sur {}", "es": "Página {} de {}", "it": "Pagina {} di {}", "nl": "Pagina {} van {}",
        "pt": "Página {} de {}", "pl": "Strona {} z {}", "tr": "Sayfa {} / {}"}
INK, SOFT, RULE = colors.HexColor("#1d2526"), colors.HexColor("#566163"), colors.HexColor("#cfd6d6")


def load_fonts(text):
    """Take the first font pair that has every letter of the text, and put it inside the PDF."""
    found = {}
    for place in PLACES:
        for folder, _, files in os.walk(os.path.expanduser(place)):
            for f in files:
                found.setdefault(f, os.path.join(folder, f))
    lacking = "no TrueType font found"
    for normal, bold in FONTS:
        if normal in found and bold in found:
            font = TTFont("Body", found[normal])
            lacking = {c for c in text if c > " " and ord(c) not in font.face.charToGlyph}
            if not lacking:
                pdfmetrics.registerFont(font)
                pdfmetrics.registerFont(TTFont("Body-Bold", found[bold]))
                pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body", boldItalic="Body-Bold")
                return
    sys.exit(f"No font here can write: {lacking}. Add a font that has these letters to FONTS, or change the text.")


class Numbered(Canvas):
    """Holds all pages back until the end, so that 'page 2 of 7' is known."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.kept = []

    def showPage(self):
        self.kept.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        for state in self.kept:
            self.__dict__.update(state)
            self.setFont("Body", 8.5)
            self.setFillColor(SOFT)
            self.drawRightString(self._pagesize[0] - 22 * mm, 12 * mm, self.foot.format(self._pageNumber, len(self.kept)))
            super().showPage()
        super().save()


class Report(BaseDocTemplate):
    def afterFlowable(self, f):
        level = {"h1": 0, "h2": 1}.get(getattr(getattr(f, "style", None), "name", ""))
        if level is not None:
            key = f"part-{self.page}-{id(f)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.getPlainText(), key, level, closed=False)
            self.notify("TOCEntry", (level, f.getPlainText(), self.page, key))


class Bars(Flowable):
    """Lying bars with the label in front and the number behind: no legend, no grid needed."""
    def __init__(self, rows, unit, color, comma):
        super().__init__()
        self.rows, self.unit, self.color, self.step, self.signs = rows, unit, color, 8 * mm, str.maketrans(",.", ".,") if comma else {}

    def wrap(self, width, height):
        self.width = width
        return width, self.step * len(self.rows)

    def draw(self):
        c, size = self.canv, 9.5
        while size > 6 and max(pdfmetrics.stringWidth(r[0], "Body", size) for r in self.rows) > self.width / 2:
            size -= 0.5
        left = max(pdfmetrics.stringWidth(r[0], "Body", size) for r in self.rows) + 4 * mm
        room = self.width - left - 22 * mm
        top = max(r[1] for r in self.rows) or 1
        for i, (label, value) in enumerate(self.rows):
            y = self.step * (len(self.rows) - i - 1) + 1.5 * mm
            c.setFillColor(INK); c.setFont("Body", size)
            c.drawRightString(left - 3 * mm, y + 1.5 * mm, label)
            c.drawString(left + room * value / top + 2 * mm, y + 1.5 * mm, f"{value:,.2f}".rstrip("0").rstrip(".").translate(self.signs) + self.unit)
            c.setFillColor(self.color)
            c.rect(left, y, room * value / top, 5 * mm, stroke=0, fill=1)


def rich(text, accent):
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text))
    return re.sub(r"\[(.+?)\]\(((?:https?|mailto):[^)\s\x22]+)\)", rf'<a href="\2" color="{accent}"><u>\1</u></a>', text)


def table(t, width, st, accent):
    wrong = [n for n, r in enumerate(t["rows"], 1) if len(r) != len(t["head"])]
    if wrong or not t["head"]:
        raise ValueError(f'the table "{" | ".join(t["head"])}" has {len(t["head"])} columns, row {wrong[:5]} has another number of cells')
    align = t.get("align", "l" * len(t["head"]))
    cell = lambda x, i, s: Paragraph(rich(str(x), accent), st[s + ("r" if align[i] == "r" else "")])
    last = len(t["rows"]) - 1
    data = [[cell(x, i, "th") for i, x in enumerate(t["head"])]]
    data += [[cell(x, i, "tt" if t.get("total") and n == last else "td") for i, x in enumerate(r)] for n, r in enumerate(t["rows"])]
    # a column asks for its longest entry; if all together ask too much, the wide ones give way
    want = [max(pdfmetrics.stringWidth(str(r[i]), "Body-Bold", 9.5) for r in [t["head"], *t["rows"]]) + 14 for i in range(len(align))]
    fair = width / len(want)
    if sum(want) > width:
        over = sum(w - fair for w in want if w > fair)
        cut = (sum(want) - width) / over
        want = [w - (w - fair) * cut if w > fair else w for w in want]
    else:
        want = [w * width / sum(want) for w in want]
    rules = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("FONT", (0, 0), (-1, -1), "Body"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
             ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
             ("LINEBELOW", (0, 0), (-1, 0), 1, st["accent"]), ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE)]
    if t.get("total"):
        rules += [("LINEABOVE", (0, -1), (-1, -1), 1, st["accent"]), ("NOSPLIT", (0, -3), (-1, -1))]
    return Table(data, colWidths=want, repeatRows=1, style=TableStyle(rules), spaceAfter=10)


def build(doc, out, base="."):
    load_fonts(json.dumps(doc, ensure_ascii=False) + "•…")
    accent, lang = "#" + doc.get("accent", "#1f5f5b").lstrip("#"), doc.get("lang", "en").lower()[:2]
    if not re.fullmatch("#[0-9a-fA-F]{6}", accent):
        raise ValueError(f'"accent" is a colour like #1f5f5b, not {accent}')
    Numbered.foot, title = FOOT.get(lang, "{} / {}"), doc["title"]
    size = letter if doc.get("page") == "letter" else A4
    base_style = dict(fontName="Body", textColor=INK, fontSize=10.5, leading=15.5)
    mk = lambda name, **k: ParagraphStyle(name, **{**base_style, **k})
    small = dict(fontSize=9.5, leading=12.5)
    st = {"accent": colors.HexColor(accent), "p": mk("p", spaceAfter=8, allowWidows=0, allowOrphans=0),
          "title": mk("title", fontName="Body-Bold", fontSize=25, leading=30, spaceAfter=4),
          "sub": mk("sub", fontSize=12, leading=17, textColor=SOFT, spaceAfter=18),
          "h1": mk("h1", fontName="Body-Bold", fontSize=16, leading=21, spaceBefore=16, spaceAfter=6),
          "h2": mk("h2", fontName="Body-Bold", fontSize=12, leading=16, spaceBefore=10, spaceAfter=3),
          "cap": mk("cap", fontSize=9, leading=12, textColor=SOFT, spaceAfter=5, spaceBefore=4),
          "li": mk("li", leftIndent=16, bulletIndent=0, spaceAfter=3, bulletColor=colors.HexColor(accent), bulletFontName="Body", bulletFontSize=10.5),
          "note": mk("note", backColor=colors.HexColor("#eef3f2"), borderPadding=(8, 10, 8, 10), leftIndent=10, rightIndent=10, spaceBefore=12, spaceAfter=18)}
    for n, bold in (("th", 1), ("td", 0), ("tt", 1)):
        for side in ("", "r"):
            st[n + side] = mk(n + side, fontName="Body-Bold" if bold else "Body", alignment=TA_RIGHT if side else 0, **small)
    pdf = Report(str(out), pagesize=size, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=22 * mm, bottomMargin=24 * mm,
                 title=doc["title"], author=doc.get("author", ""), subject=doc.get("subtitle", ""), lang=doc.get("lang", "en"), displayDocTitle=True, initialFontName="Body")

    def every_page(c, d):
        c.setFont("Body", 8.5); c.setFillColor(SOFT)
        c.drawString(22 * mm, 12 * mm, title)
    while pdfmetrics.stringWidth(title, "Body", 8.5) > pdf.width - 32 * mm:  # a long title must not run into the page number
        title = title.rstrip("…").rsplit(" ", 1)[0] + "…" if " " in title else title[:40]
    frame = Frame(pdf.leftMargin, pdf.bottomMargin, pdf.width, pdf.height, 0, 0, 0, 0)
    pdf.addPageTemplates(PageTemplate("all", [frame], onPage=every_page))
    story = [Paragraph(escape(doc["title"]), st["title"]), Paragraph(escape(doc.get("subtitle", "")), st["sub"])]
    if doc.get("contents"):
        toc = TableOfContents(dotsMinLevel=-1, tableStyle=TableStyle([("FONT", (0, 0), (-1, -1), "Body"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]), levelStyles=[mk("t0", leading=14), mk("t1", leading=14, leftIndent=14, textColor=SOFT)])
        story += [toc, Spacer(1, 10)]
    heads = []  # headings wait here, so that none is left alone at the foot of a page
    for b in doc["blocks"]:
        kind = next(iter(b))
        v = b[kind]
        cap = [Paragraph(rich(b.get("caption") or (v.get("caption") if isinstance(v, dict) else "") or "", accent), st["cap"])]
        if kind in ("h1", "h2"):
            heads.append(Paragraph(rich(v, accent), st[kind]))
            continue
        if kind in ("p", "note"):
            part, room = [Paragraph(rich(v, accent), st[kind])], 22 * mm
        elif kind in ("list", "steps"):
            part = [Paragraph(rich(x, accent), st["li"], bulletText="•" if kind == "list" else f"{n}.") for n, x in enumerate(v, 1)]
            part, room = part + [Spacer(1, 6)], 22 * mm
        elif kind == "table":
            part, room = cap + [table(v, pdf.width, st, accent)], 60 * mm
        elif kind == "bars":
            if not v["rows"] or any(not isinstance(r[1], (int, float)) or r[1] < 0 for r in v["rows"]):
                raise ValueError('"bars" needs rows like ["April", 12], with numbers from 0 up')
            part, room = cap + [Bars(v["rows"], v.get("unit", ""), st["accent"], lang in FOOT and lang != "en"), Spacer(1, 10)], 0
        elif kind == "image":
            if not (Path(base) / v).is_file():
                raise ValueError(f"there is no picture {v} next to the JSON file")
            pic = Image(str(Path(base) / v))
            w = min(b.get("width_mm", 166) * mm, pdf.width, pdf.height * 0.8 * pic.imageWidth / pic.imageHeight)
            pic.drawWidth, pic.drawHeight, pic.hAlign = w, w * pic.imageHeight / pic.imageWidth, "LEFT"
            part, room = cap + [pic, Spacer(1, 10)], 0
        elif kind == "break":
            part, room = [PageBreak()], 1
        else:
            sys.exit(f"Unknown block: {kind}")
        story += [CondPageBreak(room if not heads else room + 12 * mm), *heads, *part] if room else [KeepTogether(heads + part)]
        heads = []
    pdf.multiBuild(story + heads, canvasmaker=Numbered)


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    text = (Path(__file__).parent.parent / "references" / "example-report.json").read_text(encoding="utf-8")
    (folder / "report.json").write_text(text, encoding="utf-8")
    build(json.loads(text), folder / "report.pdf")
    from pypdf import PdfReader
    r = PdfReader(folder / "report.pdf")
    text = [p.extract_text() for p in r.pages]
    table_pages = [t for t in text if "Mended?" in t]
    links = sum(a.get_object().get("/A", {}).get("/URI") is not None for p in r.pages for a in p.get("/Annots", []))
    faults = [m for bad, m in [(len(table_pages) < 2, "table head is not repeated"), (links != 1, "link is missing"), (len(r.outline) < 3, "no bookmarks"),
              (any(f"Page {i} of {len(text)}" not in t for i, t in enumerate(text, 1)), "page numbers wrong"), (r.trailer["/Root"].get("/Lang") != "en", "no language"),
              (any("Helvetica" in str(f.get_object()["/BaseFont"]) for p in r.pages for f in p["/Resources"]["/Font"].values()), "a font is not inside the file"),
              (not re.search(r"Total\s+46 things", " ".join(text)), "the total row is missing")] if bad]
    print(f"{folder / 'report.pdf'}: {len(text)} pages, faults: {faults or 'none'}")
    return 1 if faults else 0

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        sys.exit(demo(Path(sys.argv[2])))
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(__doc__)
    try:
        build(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), sys.argv[3], Path(sys.argv[2]).parent)
    except KeyError as x:
        sys.exit(f"STOP  {x} is missing in the JSON. The top of this script shows what each block needs.")
    except (OSError, ValueError, TypeError, AttributeError, LayoutError) as x:
        sys.exit(f"STOP  {str(x)[:400]}")
    print("Made", sys.argv[3], "- now look at the pages as pictures.")
