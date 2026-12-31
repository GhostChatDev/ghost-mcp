"""Make a Word file (.docx) with real styles from a small JSON file. Needs the Python package python-docx.

    python3 scripts/make_docx.py demo OUT_FOLDER         a whole example, made and checked
    python3 scripts/make_docx.py build in.json out.docx  your own text

The JSON: {"title", "subtitle", "author", "lang": "en-GB", "page": "A4" or "letter", "font": "Calibri",
"accent": "1F5F5B", "contents": true, "blocks": [...]}. One block is one of:
  {"h1": "..."}  {"h2": "..."}  {"p": "text with **bold** and [words](https://link)"}
  {"list": ["...", "..."]}  {"steps": ["...", "..."]}  {"note": "..."}  {"break": true}
  {"table": {"head": [...], "rows": [[...]], "align": "lrr", "widths": [3, 1, 1], "total": true, "caption": "..."}}
  {"image": "file.png", "alt": "what it shows", "caption": "...", "width_cm": 12}
The contents list gets its page numbers with LibreOffice if it is there; else Word asks to fill it when it opens.
"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

INK, SOFT = "1D2526", "566163"
FOOT = {"en": "Page {} of {}", "de": "Seite {} von {}", "fr": "Page {} sur {}", "es": "Página {} de {}", "it": "Pagina {} di {}", "nl": "Pagina {} van {}",
        "pt": "Página {} de {}", "pl": "Strona {} z {}"}  # chosen by "lang"


def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k), str(v))
    return e


def style(doc, name, font, size, color=INK, bold=None, before=0, after=0, line=None, base=None):
    s = doc.styles[name] if name in doc.styles else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    if base:
        s.base_style = doc.styles[base]
    rpr = s.element.get_or_add_rPr()
    for old in rpr.findall(qn("w:rFonts")) + rpr.findall(qn("w:spacing")):  # the fonts of the template would win over ours
        rpr.remove(old)
    s.font.name, s.font.size, s.font.bold, s.font.italic = font, Pt(size), bold, False
    for letters in ("w:eastAsia", "w:cs"):
        rpr.rFonts.set(qn(letters), font)
    s.font.color.rgb = RGBColor.from_string(color)
    f = s.paragraph_format
    f.space_before, f.space_after = Pt(before), Pt(after)
    f.line_spacing = line
    return s


def set_styles(doc, d):
    font, accent = d.get("font", "Calibri"), d.get("accent", "1F5F5B").lstrip("#")
    if not re.fullmatch("[0-9a-fA-F]{6}", accent):
        raise ValueError(f'"accent" is a colour like 1F5F5B, not {accent}')
    style(doc, "Normal", font, 11, after=7, line=1.2)
    doc.styles["Normal"].element.get_or_add_rPr().append(el("w:lang", val=d.get("lang", "en-GB")))
    t = style(doc, "Title", font, 26, bold=True, after=2, line=1.05)
    [t.element.pPr.remove(b) for b in t.element.pPr.findall(qn("w:pBdr"))]
    style(doc, "Subtitle", font, 13, SOFT, after=16)
    style(doc, "Heading 1", font, 17, accent, True, 18, 5, 1.1).paragraph_format.keep_with_next = True
    style(doc, "Heading 2", font, 13, INK, True, 12, 3, 1.1).paragraph_format.keep_with_next = True
    [style(doc, name, font, 11, after=3) for name in ("List Bullet", "List Number")]
    style(doc, "Caption", font, 9.5, SOFT, False, 8, 4).paragraph_format.keep_with_next = True
    style(doc, "Table Text", font, 10, before=2.5, after=2.5, line=1.05, base="Normal")
    [style(doc, name, font, 9, SOFT) for name in ("Header", "Footer")]
    n = style(doc, "Note", font, 11, before=14, after=18, base="Normal")
    edge = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="{room}" w:color="EEF3F2"/>' for side, room in (("top", 6), ("left", 8), ("bottom", 6), ("right", 8)))
    for i, xml in enumerate((f'<w:pBdr {nsdecls("w")}>{edge}</w:pBdr>', f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="EEF3F2"/>')):
        n.element.get_or_add_pPr().insert(i, parse_xml(xml))
    n.paragraph_format.left_indent = n.paragraph_format.right_indent = Cm(0.3)
    for level in (1, 2):
        s = style(doc, f"TOC {level}", font, 11, INK if level == 1 else SOFT, after=2, base="Normal")
        s.paragraph_format.left_indent = Cm(0.6 * (level - 1))
        s.paragraph_format.tab_stops.add_tab_stop(width_of(doc), WD_TAB_ALIGNMENT.RIGHT)
    line = lambda where, size, color: f'<w:{where} w:val="single" w:sz="{size}" w:space="0" w:color="{color}"/>'
    doc.styles.element.append(parse_xml(
        f'<w:style {nsdecls("w")} w:type="table" w:customStyle="1" w:styleId="ReportTable"><w:name w:val="Report Table"/><w:basedOn w:val="TableNormal"/><w:uiPriority w:val="59"/><w:qFormat/>'
        f'<w:tblPr><w:tblBorders>{line("bottom", 4, "CFD6D6")}{line("insideH", 4, "CFD6D6")}</w:tblBorders></w:tblPr>'
        f'<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:tcBorders>{line("bottom", 8, accent)}</w:tcBorders></w:tcPr></w:tblStylePr>'
        f'<w:tblStylePr w:type="lastRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:tcBorders>{line("top", 8, accent)}</w:tcBorders></w:tcPr></w:tblStylePr></w:style>'))


def width_of(doc):
    s = doc.sections[0]
    return s.page_width - s.left_margin - s.right_margin


def field(p, code, shown="1"):
    """A blank that Word fills in itself, such as the page number."""
    for kind, text in (("begin", None), (None, code), ("separate", None), ("shown", shown), ("end", None)):
        r = p.add_run(shown if kind == "shown" else "")
        if kind in ("begin", "separate", "end"):
            r._r.append(el("w:fldChar", fldCharType=kind))
        elif kind is None:
            i = el("w:instrText"); i.text = f" {text} "; i.set(qn("xml:space"), "preserve"); r._r.append(i)


def write(p, text, accent):
    for bit in re.split(r"(\*\*.+?\*\*|\[.+?\]\((?:https?|mailto):[^)\s]+\))", text):
        link = re.fullmatch(r"\[(.+?)\]\((.+)\)", bit)
        if link:
            h = el("w:hyperlink")
            h.set(qn("r:id"), p.part.relate_to(link[2], "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True))
            r = p.add_run(link[1]); r.font.underline = True; r.font.color.rgb = RGBColor.from_string(accent)
            h.append(r._r); p._p.append(h)
        elif bit.startswith("**") and bit.endswith("**") and len(bit) > 4:
            p.add_run(bit[2:-2]).bold = True
        elif bit:
            p.add_run(bit)
    return p


def restart(doc):
    """Give this list its own counter, so that it starts at 1 again."""
    numbering = doc.part.numbering_part.element
    num_id = doc.styles["List Number"].element.pPr.numPr.numId.val
    num = numbering.add_num(next(n for n in numbering.num_lst if n.numId == num_id).abstractNumId.val)
    num.add_lvlOverride(ilvl=0).add_startOverride(1)
    return num.numId


def table(doc, t, accent):
    head, rows, align = t["head"], t["rows"], t.get("align", "l" * len(t["head"]))
    wrong = [n for n, r in enumerate(rows, 1) if len(r) != len(head)]
    if wrong or not head:
        raise ValueError(f'the table "{" | ".join(head)}" has {len(head)} columns, row {wrong[:5]} has another number of cells')
    tb = doc.add_table(len(rows) + 1, len(head), style="Report Table")
    tb.autofit = False
    [tb._tbl.tblPr.remove(old) for old in tb._tbl.tblPr.findall(qn("w:tblLook"))]
    tb._tbl.tblPr.append(el("w:tblLook", val="0660" if t.get("total") else "0620", firstRow=1, lastRow=int(bool(t.get("total"))), firstColumn=0, lastColumn=0, noHBand=1, noVBand=1))
    share = t.get("widths") or [max(6, min(34, max(len(str(r[i])) for r in [head, *rows]))) for i in range(len(head))]
    widths = [int((width_of(doc) + Cm(0.38)) * s / sum(share)) for s in share]  # the edges hang out, the words stand in line
    for n, (row, texts) in enumerate(zip(tb.rows, [head, *rows])):
        row._tr.get_or_add_trPr().extend([el("w:cantSplit")] + [el("w:tblHeader")] * (n == 0))
        for i, (cell, text) in enumerate(zip(row.cells, texts)):
            cell.width = tb.columns[i].width = widths[i]
            p = write(cell.paragraphs[0], str(text), accent)
            p.style = doc.styles["Table Text"]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if align[i] == "r" else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.keep_with_next = n == 0 or n == len(rows) - 1 or None
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def build(d, out, base=".", pages=None):
    doc = Document()
    accent, sec = d.get("accent", "1F5F5B").lstrip("#"), doc.sections[0]
    sec.page_width, sec.page_height = (Cm(21.59), Cm(27.94)) if d.get("page") == "letter" else (Cm(21), Cm(29.7))
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.3)
    set_styles(doc, d)
    c = doc.core_properties
    c.title, c.author, c.subject, c.comments, c.language = d["title"], d.get("author", ""), d.get("subtitle", ""), "", d.get("lang", "en-GB")
    foot = sec.footer.paragraphs[0]
    [t.getparent().remove(t) for t in doc.styles["Footer"].element.pPr.findall(qn("w:tabs"))]
    foot.paragraph_format.tab_stops.add_tab_stop(width_of(doc), WD_TAB_ALIGNMENT.RIGHT)
    page, of, _ = FOOT.get(d.get("lang", "en")[:2].lower(), "{} / {}").split("{}")
    short = d["title"] if len(d["title"]) <= 70 else d["title"][:68].rsplit(" ", 1)[0] + "…"  # must not run into the page number
    foot.add_run(short + "\t" + page); field(foot, "PAGE"); foot.add_run(of); field(foot, "NUMPAGES")
    for kind in ("title", "subtitle"):
        doc.add_paragraph(d[kind], style=kind.capitalize()) if d.get(kind) else None
    heads = [(k, b[k]) for b in d["blocks"] for k in ("h1", "h2") if k in b]
    if d.get("contents") and heads:
        for n, (kind, words) in enumerate(heads):
            p = doc.add_paragraph(style=f"TOC {kind[1]}")
            if n == 0:
                field(p, 'TOC \\o "1-2" \\h \\z \\u', "")
                end = p.runs[-1]._r  # the field stays open until the last entry
            p.add_run(f"{words}\t{(pages or {}).get(n, '')}")
        p._p.append(end)
        if not pages:
            after = [qn("w:" + name) for name in ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat")]
            next(e for e in doc.settings.element if e.tag in after).addprevious(el("w:updateFields", val="true"))
    for b in d["blocks"]:
        kind = next(iter(b)); v = b[kind]
        cap = b.get("caption") or (v.get("caption") if isinstance(v, dict) else None)
        doc.add_paragraph(cap, style="Caption") if kind in ("table", "image") and cap else None
        if kind in ("h1", "h2"):
            doc.add_heading(v, int(kind[1]))
        elif kind in ("p", "note"):
            write(doc.add_paragraph(style="Note" if kind == "note" else "Normal"), v, accent)
        elif kind in ("list", "steps"):
            own = restart(doc) if kind == "steps" else None
            for x in v:
                p = write(doc.add_paragraph(style="List Number" if own else "List Bullet"), x, accent)
                if own:
                    num = p._p.get_or_add_pPr().get_or_add_numPr()
                    num.get_or_add_ilvl().val, num.get_or_add_numId().val = 0, own
        elif kind == "table":
            table(doc, v, accent)
        elif kind == "image":
            pic = doc.add_picture(str(Path(base) / v), width=min(Cm(b.get("width_cm", 16)), width_of(doc)))
            for side in "TBLR":
                pic._inline.set("dist" + side, "0")
            pic._inline.docPr.set("descr", b.get("alt") or sys.exit(f"The picture {v} needs 'alt': say in one line what it shows."))
        elif kind == "break":
            doc.add_page_break()
        else:
            sys.exit(f"Unknown block: {kind}")
    doc.save(out)
    if d.get("contents") and heads and not pages:
        pages = find_pages(out, [w for _, w in heads])
        build(d, out, base, pages) if pages else None


def find_pages(docx, heads):
    """Print once with LibreOffice and look on which page each heading stands."""
    office, reader = shutil.which("soffice") or shutil.which("libreoffice"), shutil.which("pdftotext")
    if not (office and reader):
        return None
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([office, f"-env:UserInstallation=file://{t}/profile", "--headless", "--convert-to", "pdf", "--outdir", t, str(docx)], capture_output=True, timeout=90)
        got = subprocess.run([reader, "-layout", str(Path(t) / (Path(docx).stem + ".pdf")), "-"], capture_output=True, text=True).stdout
    plain = lambda text: " ".join(text.split())
    lines = [(n, plain(line)) for n, page in enumerate(got.split("\f"), 1) for line in page.split("\n")]
    found, at = [], -1
    for words in heads * 2:  # first the contents list, then the headings themselves
        at = next((k for k in range(at + 1, len(lines)) if lines[k][1] == plain(words)), None)
        if at is None:
            return None
        found.append(lines[at][0])
    return dict(enumerate(found[len(heads):]))


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    [shutil.copy(Path(__file__).parent.parent / "references" / name, folder / name) for name in ("example.json", "kitchen.png")]
    d = json.loads((folder / "example.json").read_text(encoding="utf-8"))
    build(d, out := folder / "handbook.docx", folder)
    doc = Document(out)
    heads, contents = ([p.text for p in doc.paragraphs if p.style.name.lower().startswith(kind)] for kind in ("heading", "toc"))
    body, tables = doc.element.body.xml, doc.tables
    faults = [what for bad, what in [
        ([c.split("\t")[0] for c in contents] != heads, "contents list and headings differ"), (shutil.which("soffice") and shutil.which("pdftotext") and not all(c.split("\t")[1].isdigit() for c in contents), "contents list without page numbers"),
        (body.count("<w:tblHeader") != len(tables), "a table head does not come back on the next page"), ('descr="' not in body, "picture without words"),
        (body.count('fldCharType="begin"') != body.count('fldCharType="end"'), "a field is left open"), ("NUMPAGES" not in doc.sections[0].footer._element.xml, "no page numbers")] if bad]
    print(f"{out}: {len(heads)} headings, {len(tables)} tables, faults: {faults or 'none'}")
    return 1 if faults else 0

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo": sys.exit(demo(Path(sys.argv[2])))
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(__doc__)
    try:
        build(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), sys.argv[3], Path(sys.argv[2]).parent)
    except KeyError as x:
        sys.exit(f"STOP  {x} is missing in the JSON. The top of this script shows what each block needs.")
    except (OSError, ValueError, TypeError, AttributeError) as x:
        sys.exit(f"STOP  there is no file {x.filename}" if isinstance(x, FileNotFoundError) else f"STOP  {str(x)[:300]}")
    print("Made", sys.argv[3], "- now look at the pages as pictures.")
