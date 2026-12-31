"""Make a PowerPoint file (.pptx) from a small JSON plan. Needs the Python package python-pptx (and Pillow, which it brings).

    python3 scripts/make_pptx.py demo OUT_FOLDER
    python3 scripts/make_pptx.py build plan.json deck.pptx

The plan: {"title", "lang": "en-GB", "font": "Calibri", "accent": "1F5F5B", "paper": "F6F8F7", "ink": "1D2526", "slides": [...]}.
Each slide has "title" (a whole thought), "notes" (what the speaker says) and one "kind":
  title    "under": one line                          also good for the last slide
  points   "points": [1 to 4 short lines]             with "image" and "alt": picture on the right
  number   "number": "38", "words": "of 46 things"
  chart    "rows": [["April", 10], ...], "as": "bars" or "line", "unit": " h", "show": "April", "source": "..."
  picture  "image": "file.png", "alt": "...", "source": "..."
  compare  "left": {"head": "...", "points": [...]}, "right": {...}
  steps    "steps": [["Buy parts", "by 3 May"], ...]  2 to 4
Text that does not fit is not made smaller: the script stops and says which slide needs fewer words.
"""
import json, re, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True  # writes only the deck
from read_plan import read
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_THEME_COLOR as THEME
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

W, H, EDGE = 13.333, 7.5, 0.8
STAND_IN = {"Calibri": "Carlito", "Arial": "LiberationSans", "Cambria": "Caladea"}
problems = []


def lines(text, size, width, font, bold=False):
    """How many lines the text takes. With no font file at hand, a letter counts as half its height."""
    for name in (f"{STAND_IN.get(font, font)}-{'Bold' if bold else 'Regular'}.ttf", f"{font}{'b' if bold else ''}.ttf".lower(), f"{font}{' Bold' if bold else ''}.ttf"):
        try:
            face = ImageFont.truetype(name, 100)
            long = lambda s: face.getlength(s) / 100 * size / 72
            break
        except OSError:
            long = lambda s: len(s) * size * (0.54 if bold else 0.5) / 72
    count, now = 1, ""
    for word in text.split():
        if long(word) > width:
            return 99
        longer = f"{now} {word}".strip()
        count, now = (count + 1, word) if long(longer) > width else (count, longer)
    return count


class Deck:
    def __init__(self, plan, base):
        self.plan, self.base, self.font = plan, Path(base), plan.get("font", "Calibri")
        self.prs = p = Presentation()
        p.slide_width, p.slide_height = Inches(W), Inches(H)
        p.core_properties.title, p.core_properties.author, p.core_properties.language = plan["title"], plan.get("author", ""), plan.get("lang", "en-GB")
        self.look()
        for layout in [x for i, x in enumerate(p.slide_layouts) if i not in (0, 1, 5)]:
            p.slide_layouts.remove(layout)
        self.first, self.text, self.free = p.slide_layouts

    def look(self):
        """Colours, letters and places go into theme, master and layouts: change them there once, and all slides follow."""
        plan, master = self.plan, self.prs.slide_master
        theme = master.part.part_related_by(RT.THEME)
        xml = theme.blob.decode("utf-8")
        for name, color in (("dk1", plan.get("ink", "1D2526")), ("lt1", plan.get("paper", "F6F8F7")), ("dk2", "566163"), ("lt2", "DCE4E2"), ("accent1", plan.get("accent", "1F5F5B")), ("accent2", "A9BDB9")):
            xml = re.sub(rf"<a:{name}>.*?</a:{name}>", f'<a:{name}><a:srgbClr val="{color}"/></a:{name}>', xml, flags=re.S)
        theme._blob = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', rf"\g<1>{self.font}", xml).encode("utf-8")
        for style, size, bold in (("titleStyle", 38, 1), ("bodyStyle", 30, 0)):
            pr = master._element.find(".//" + qn("p:" + style)).find(qn("a:lvl1pPr"))
            pr.set("algn", "l")
            pr.find(qn("a:defRPr")).attrib.update({"sz": str(size * 100), "b": str(bold)})
        layouts = self.prs.slide_layouts
        for home in (layouts[0], layouts[1], layouts[5]):
            for ph in [x for x in home.placeholders if x.placeholder_format.type in (13, 15, 16)]:  # date, foot, number
                ph._element.getparent().remove(ph._element)
        for home in (master, layouts[1], layouts[5]):
            for ph in home.placeholders:
                if ph.placeholder_format.type == 1:
                    self.place(ph, EDGE, 0.55, W - 2 * EDGE, 1.35, MSO_ANCHOR.TOP)
                elif ph.placeholder_format.type in (2, 7):
                    self.place(ph, EDGE, 2.15, W - 2 * EDGE, 4.4, MSO_ANCHOR.TOP)
        layouts[0].background.fill.solid()
        layouts[0].background.fill.fore_color.theme_color = THEME.ACCENT_1
        for ph in layouts[0].placeholders:
            top = ph.placeholder_format.type == 3
            self.place(ph, EDGE, 1.7 if top else 4.55, 10.4, 2.7 if top else 1.2, MSO_ANCHOR.BOTTOM if top else MSO_ANCHOR.TOP)
            style = ph._element.txBody.find(qn("a:lstStyle"))
            style.clear()
            style.append(parse_xml(f'<a:lvl1pPr {nsdecls("a")} marL="0" indent="0" algn="l"><a:buNone/><a:defRPr sz="{5400 if top else 2400}" b="{int(top)}" cap="none"><a:solidFill><a:schemeClr val="bg1"/></a:solidFill></a:defRPr></a:lvl1pPr>'))

    @staticmethod
    def place(shape, x, y, w, h, anchor=None):
        shape.left, shape.top, shape.width, shape.height = map(Inches, (x, y, w, h))
        if anchor is not None:
            t = shape.text_frame
            t.vertical_anchor, t.word_wrap = anchor, True
            t.margin_left = t.margin_right = t.margin_top = t.margin_bottom = 0

    def fits(self, what, text, size, width, most, bold=False):
        n = lines(text, size, width, self.font, bold)
        if n > most:
            problems.append(f"slide {self.number}, {what}: takes {n if n < 99 else 'too many'} lines, {most} fit. Say it with fewer words: {text[:60]}")
        return n

    def words(self, slide, text, x, y, w, h, size, color=THEME.TEXT_1, bold=False, anchor=MSO_ANCHOR.TOP, name="Text", under=None):
        box = slide.shapes.add_textbox(0, 0, 0, 0)
        box.name = name
        self.place(box, x, y, w, h, anchor)
        self.fits(name.lower(), text, size, w, max(1, int((h - (0.8 if under else 0)) * 72 / size / 1.2 + 0.05)), bold)
        for i, (words, big, tone, fat) in enumerate([(text, size, color, bold)] + ([(under, 20, THEME.TEXT_2, False)] if under else [])):
            p = box.text_frame.paragraphs[0] if i == 0 else box.text_frame.add_paragraph()
            p.space_before, r = Pt(8 * i), p.add_run()
            r.text, r.font.size, r.font.bold, r.font.color.theme_color = words, Pt(big), fat, tone

    def points(self, frame, points, width, room, size=30):
        used, size = 0, size if len(points) < 4 else size - 4
        for i, text in enumerate(points):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.text, p.space_after, p.line_spacing = text, Pt(14), 1.05
            pr = p._p.get_or_add_pPr()
            pr.set("marL", "342900"); pr.set("indent", "-342900")
            for xml in ('<a:buClr {}><a:schemeClr val="accent1"/></a:buClr>', '<a:buFont {} typeface="Arial"/>', '<a:buChar {} char="•"/>'):
                pr.append(parse_xml(xml.format(nsdecls("a"))))
            p.runs[0].font.size = Pt(size)
            used += self.fits("point", text, size, width - 0.4, 2) * size * 1.26 / 72 + 14 / 72
        if len(points) > 4 or used > room:
            problems.append(f"slide {self.number}: {len(points)} points are too much. Make two slides, or say the rest aloud.")

    def picture(self, slide, s, x, y, w, h):
        """Fills the frame; what does not fit is cut off evenly at two sides."""
        path, alt = self.base / s["image"], s.get("alt") or problems.append(f"slide {self.number}: the picture needs 'alt', one line that says what it shows")
        with Image.open(path) as im:
            have, want = im.width / im.height, w / h
        pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
        pic.crop_left = pic.crop_right = max(0, (1 - want / have) / 2)
        pic.crop_top = pic.crop_bottom = max(0, (1 - have / want) / 2)
        pic._element.nvPicPr.cNvPr.set("descr", alt or "")

    def chart(self, slide, s, x, y, w, h):
        bars, rows, unit = s.get("as", "bars") == "bars", s["rows"], s.get("unit", "").replace('"', "")
        data = CategoryChartData()
        data.categories = [r[0] for r in rows]
        data.add_series(s["title"], [r[1] for r in rows])
        kind = XL_CHART_TYPE.BAR_CLUSTERED if bars else XL_CHART_TYPE.LINE_MARKERS
        frame = slide.shapes.add_chart(kind, *map(Inches, (x, y, w, h)), data)
        frame._element.nvGraphicFramePr.cNvPr.set("descr", "Chart. " + ", ".join(f"{a}: {b}{unit}" for a, b in rows))
        c = frame.chart
        c.has_legend = c.has_title = False
        c.font.size, c.font.name = Pt(20), self.font
        c.font.color.theme_color = THEME.TEXT_1
        c.value_axis.visible = c.value_axis.has_major_gridlines = False
        c.value_axis.minimum_scale = 0 if min(r[1] for r in rows) >= 0 else None
        c.value_axis.maximum_scale = max(r[1] for r in rows) * 1.12
        c.category_axis.format.line.color.theme_color = THEME.ACCENT_2
        c.category_axis.major_tick_mark, c.category_axis.tick_label_position = XL_TICK_MARK.NONE, XL_TICK_LABEL_POSITION.LOW
        plot, series = c.plots[0], c.plots[0].series[0]
        plot.has_data_labels = True
        d = plot.data_labels
        d.number_format, d.number_format_is_linked, d.position = f'#,##0.##"{unit}"' if any(r[1] % 1 for r in rows) else f'#,##0"{unit}"', False, XL_LABEL_POSITION.OUTSIDE_END if bars else XL_LABEL_POSITION.ABOVE
        if bars:
            plot.gap_width, c.category_axis.reverse_order = 45, True
        else:
            series.smooth = False
            series.format.line.width, series.format.line.color.theme_color = Pt(3.5), THEME.ACCENT_1
        for i, (label, _) in enumerate(rows):  # one bar speaks, the others are quiet
            loud = s.get("show") in (None, label)
            f = series.points[i].format if bars else series.points[i].marker.format
            f.fill.solid()
            f.fill.fore_color.theme_color = THEME.ACCENT_1 if loud else THEME.ACCENT_2

    def add(self, number, s):
        self.number, kind = number, s["kind"]
        slide = self.prs.slides.add_slide(self.first if kind == "title" else self.text if kind == "points" else self.free)
        slide.shapes.title.text, wide = s["title"], W - 2 * EDGE
        self.fits("title", s["title"], *((54, 10.4, 3) if kind == "title" else (38, W - 2 * EDGE, 2)), bold=True)
        if kind == "title":
            slide.placeholders[1].text = s.get("under", "")
            self.fits("line under it", s.get("under", ""), 24, 10.4, 2)
        elif kind == "points":
            body, w = slide.placeholders[1], 6.0 if "image" in s else wide
            if "image" in s:
                self.place(body, EDGE, 2.15, w, 4.4)
                self.picture(slide, s, 7.3, 2.15, W - 7.3 - EDGE, 4.4)
            self.points(body.text_frame, s["points"], w, 4.4)
        elif kind == "number":
            self.words(slide, s["number"], EDGE, 2.0, wide, 2.9, 166, THEME.ACCENT_1, True, MSO_ANCHOR.BOTTOM, "Number")
            self.words(slide, s["words"], EDGE, 5.05, wide, 1.1, 30, name="Words")
        elif kind == "chart":
            self.chart(slide, s, EDGE - 0.1, 2.0, wide + 0.2, 4.55)
        elif kind == "picture":
            self.picture(slide, s, EDGE, 2.0, wide, 4.6)
        elif kind == "compare":
            half = (wide - 0.8) / 2
            for x, side, color in ((EDGE, s["left"], THEME.TEXT_2), (EDGE + half + 0.8, s["right"], THEME.ACCENT_1)):
                self.words(slide, side["head"], x, 2.15, half, 0.65, 30, color, True, name="Head")
                box = slide.shapes.add_textbox(0, 0, 0, 0)
                self.place(box, x, 3.0, half, 3.5, MSO_ANCHOR.TOP)
                self.points(box.text_frame, side["points"], half, 3.5, 26)
        elif kind == "steps":
            n = len(s["steps"])
            each = (wide - 0.5 * (n - 1)) / n
            for i, (what, when) in enumerate(s["steps"]):
                x = EDGE + i * (each + 0.5)
                rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *map(Inches, (x, 2.75, each, 0.07)))
                rule.fill.solid(); rule.fill.fore_color.theme_color = THEME.ACCENT_1; rule._element.remove(rule._element.find(qn("p:style")))
                self.words(slide, str(i + 1), x, 3.0, each, 0.8, 40, THEME.ACCENT_1, True, name="Step number")
                self.words(slide, what, x, 4.0, each, 2.3, 28, bold=True, name="What", under=when)
                self.fits("when", when, 20, each, 2)
        if s.get("source"):
            self.words(slide, s["source"], EDGE, 6.8, wide, 0.32, 14, THEME.TEXT_2, name="Source")
        slide.notes_slide.notes_text_frame.text = s.get("notes") or problems.append(f"slide {number}: no notes for the speaker") or ""


def build(plan, out, base="."):
    problems.clear()
    deck = Deck(plan, base)
    for n, s in enumerate(plan["slides"], 1):
        deck.add(n, s)
    deck.prs.save(str(out))
    print(f"{out}: {len(plan['slides'])} slides\n" + ("\n".join("- " + p for p in problems) or "Everything fits. Now look at each slide as a picture."))
    return problems


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).parent.parent / "references"
    [shutil.copy(here / name, folder / name) for name in ("example.json", "table.png")]
    plan = json.loads((folder / "example.json").read_text(encoding="utf-8"))
    ok = not build(plan, folder / "deck.pptx", folder)
    prs = Presentation(folder / "deck.pptx")
    ok = ok and all(s.shapes.title.text and s.notes_slide.notes_text_frame.text for s in prs.slides) and len(prs.slides) == len(plan["slides"])
    plan["slides"][1]["title"] = "We mended a lot of things this spring and that was very good for all of us and also for the town, " * 2
    ok = ok and len(build(plan, folder / "too-long.pptx", folder)) == 1  # the script must notice this
    return print("faults:", "none" if ok else "something is missing") or int(not ok)

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        sys.exit(demo(Path(sys.argv[2])))
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(__doc__)
    sys.exit(1 if build(read(sys.argv[2]), sys.argv[3], Path(sys.argv[2]).parent) else 0)
