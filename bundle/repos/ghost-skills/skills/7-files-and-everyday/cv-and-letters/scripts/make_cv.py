#!/usr/bin/env python3
"""One JSON file -> cv.pdf, letter.pdf and cv.txt (for web forms). Needs the package reportlab.

  python3 make_cv.py example           prints an example JSON to copy
  python3 make_cv.py OUT person.json   makes the files, then tells what is not proved, private, empty or missing
  python3 make_cv.py demo OUT          an invented person, checks itself

The text is real text in reading order, one column, no text in pictures: people and hiring software can read it.
A number in a result needs "proof": how the person knows it. Without it the script asks and ends with 1.
"""
import json, re, sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

FONTS = ["Carlito-Regular.ttf Carlito-Bold.ttf", "LiberationSans-Regular.ttf LiberationSans-Bold.ttf", "arial.ttf arialbd.ttf",
         "Arial.ttf Arial Bold.ttf", "DejaVuSans.ttf DejaVuSans-Bold.ttf"]
PLACES = ["/usr/share/fonts", "/usr/local/share/fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental", "C:/Windows/Fonts"]
WORDS = {"profile": "Profile", "experience": "Experience", "education": "Education", "skills": "Skills",
         "languages": "Languages", "more": "More", "now": "now"}
PRIVATE = r"\b(born|date of birth|age|married|single|divorced|religion|nationality|children|passport|height|weight|bank)\b"
EMPTY = ["responsible for", "team player", "hard-working", "hardworking", "passionate", "dynamic", "detail-oriented",
         "results-driven", "go-getter", "think outside the box", "various tasks", "proven track record", "helped with"]
INK, SOFT = HexColor("#1b2430"), HexColor("#5a6675")

EXAMPLE = {
    "paper": "A4", "color": "#1f5a68", "name": "Lena Marrow", "aim": "Shift leader, bakery and cafe",
    "contact": ["Brookfield", "lena.marrow@example.com", "+00 000 000 000"],
    "profile": "Trained baker, five years at the oven and at the counter. I plan the week, train new people and keep the waste low.",
    "experience": [
        {"title": "Deputy shift leader", "place": "Kettle & Crumb, Brookfield", "from": "2023-04", "to": "", "did": [
            {"text": "Plan the shifts of 7 people for two counters", "proof": "shift plan in the back office"},
            {"text": "Cut thrown-away bread from about 30 to 12 loaves a day with an evening list", "proof": "own waste list, January to June 2024"},
            "Train every new colleague at the till and the coffee machine"]},
        {"title": "Baker", "place": "Mill Lane Bakery, Brookfield", "from": "2020-09", "to": "2023-03", "did": [
            {"text": "Baked 400 rolls and 90 loaves each morning, alone from the second year on", "proof": "daily baking sheet"},
            "Wrote the card for allergens that the shop still uses"]}],
    "education": [{"title": "Trained baker, final exam passed", "place": "Brookfield Trade School", "from": "2017-09", "to": "2020-07", "did": []}],
    "skills": ["Shift planning", "Food hygiene certificate (2024)", "Till and stock program", "Ordering"],
    "languages": ["English: first language", "Spanish: enough for customers"], "more": ["Driving licence for cars"],
    "words": {}, "font": [],
    "advert": {"firm": "Rosehip Cafe", "asks": {"shift planning": True, "food hygiene": True, "stock": True, "latte art": False}},
    "letter": {"to": ["Rosehip Cafe", "Ms Ada Quill", "Orchard Street 4, Brookfield"], "date": "12 May 2026", "subject": "Shift leader, your advert of 4 May",
               "greeting": "Dear Ms Quill,", "text": [
        "Your advert asks for someone who can run the early shift from the first week. At Kettle & Crumb I do that today: I plan the shifts for two counters, open the shop on four mornings a week and train everybody who starts with us.",
        "What I am proud of is small and useful. We threw away about 30 loaves a day. I started an evening list of what was left, and we baked to that list. Half a year later it was 12 a day.",
        "I have not done latte art yet. I would like to learn it, and I learn fast at a machine I use every day.",
        "Rosehip bakes in the shop where guests can see it. That is the work I was trained for and miss at the counter. I can start on 1 July and would be glad to come for a trial morning."],
        "bye": "Kind regards"}}


def fonts(own, letters=""):
    """(normal, bold): the first font here that has every letter of the text; a letter without a font would be an empty box."""
    lacking = {c for c in letters if c > " " and not c.encode("cp1252", "ignore")}
    for pair in ([own] if own else [f.split(".ttf ") for f in FONTS]):
        names = [n if n.lower().endswith(".ttf") else n + ".ttf" for n in pair]
        found = [Path(n) if Path(n).is_file() else next((p for d in PLACES for p in Path(d).rglob(n)), None) for n in names]
        if len(found) == 2 and all(found):
            face = TTFont("CV", str(found[0]))
            gone = {c for c in letters if c > " " and ord(c) not in face.face.charToGlyph}
            if gone:
                lacking = gone
                continue
            pdfmetrics.registerFont(face)
            pdfmetrics.registerFont(TTFont("CVB", str(found[1])))
            return "CV", "CVB"
    if lacking:
        raise ValueError(f"no font here can write {' '.join(sorted(lacking)[:12])}. Give one that can: \"font\": [\"normal.ttf\", \"bold.ttf\"]")
    return "Helvetica", "Helvetica-Bold"


class Row(Flowable):
    """What on the left, when on the right. A long name takes a second line, it is not made smaller."""
    def __init__(self, left, right, size, bold, normal):
        super().__init__()
        self.args = left, right, size, bold, normal

    def wrap(self, width, _):
        left, right, size, bold, normal = self.args
        self.width, self.lines = width, simpleSplit(left, bold, size, width - pdfmetrics.stringWidth(right, normal, size) - 12)
        return width, size * 1.32 * len(self.lines)

    def draw(self):
        left, right, size, bold, normal = self.args
        self.canv.setFillColor(INK)
        self.canv.setFont(bold, size)
        for n, line in enumerate(reversed(self.lines)):
            self.canv.drawString(0, 3 + n * size * 1.32, line)
        self.canv.setFillColor(SOFT)
        self.canv.setFont(normal, size)
        self.canv.drawRightString(self.width, 3 + (len(self.lines) - 1) * size * 1.32, right)


def when(job, now):
    turn = lambda d: "/".join(reversed(d.split("-")))
    return turn(job["from"]) + " \u2013 " + (turn(job["to"]) if job.get("to") else now)


def said(item):
    return item["text"] if isinstance(item, dict) else item


def build(path, p, size, letter=False, air=1.0):
    """Makes one PDF and returns (pages, share of the page that is filled). air: more or less room between the parts."""
    normal, bold = fonts(p.get("font"), plain(p) + json.dumps(p.get("letter", {}), ensure_ascii=False))
    main, words = HexColor(p.get("color", "#1f5a68")), {**WORDS, **p.get("words", {})}
    style = lambda name, **k: ParagraphStyle(name, **{**dict(fontName=normal, fontSize=size, leading=size * 1.36, textColor=INK), **k})
    text, page = style("text"), LETTER if p.get("paper", "A4").lower() == "letter" else A4
    dot = style("dot", leftIndent=11, bulletIndent=1, spaceAfter=size * 0.18 * air)
    para = lambda t, s=text, **k: Paragraph(escape(t), s, **k)
    out = [para(p["name"], style("name", fontName=bold, fontSize=size * 2.3, leading=size * 2.7, spaceAfter=size * 0.25, textColor=main))]
    if p.get("aim") and not letter:
        out.append(para(p["aim"], style("aim", fontSize=size * 1.22, leading=size * 1.7)))
    rows, room = [""], page[0] - (144 if letter else 124)
    for c in p["contact"]:  # no line ends with a lonely stroke
        longer = f"{rows[-1]}  |  {c}" if rows[-1] else c
        rows = rows[:-1] + [longer] if pdfmetrics.stringWidth(longer, normal, size) < room or not rows[-1] else rows + [c]
    out += [para(r, style("contact", textColor=SOFT)) for r in rows]
    out.append(HRFlowable(width="100%", thickness=0.9, color=main, spaceBefore=size * 0.6, spaceAfter=size * 0.3))
    head = lambda key: [Spacer(1, size * 0.8 * air), para(words[key], style("head", fontName=bold, fontSize=size * 1.16, leading=size * 1.6, textColor=main, spaceAfter=size * 0.25))]
    if letter:
        x = p["letter"]
        gap = style("gap", spaceAfter=size * 0.95)
        out += [Spacer(1, size * 2)] + [para(t) for t in x["to"]] + [Spacer(1, size * 1.6), para(x["date"], style("date", textColor=SOFT)), Spacer(1, size * 1.6),
                para(x["subject"], style("subject", fontName=bold, spaceAfter=size * 1.1)), para(x["greeting"], gap)]
        out += [para(t, gap) for t in x["text"]] + [KeepTogether([para(x["bye"]), Spacer(1, size * 3.4), para(p["name"])])]
    else:
        if p.get("profile"):
            out += head("profile") + [para(p["profile"])]
        for key in ("experience", "education"):
            for n, job in enumerate(p.get(key, [])):
                block = (head(key) if n == 0 else [Spacer(1, size * 0.6 * air)]) + [Row(job["title"], when(job, words["now"]), size, bold, normal), para(job["place"], style("place", textColor=SOFT, spaceAfter=size * 0.25))]
                out.append(KeepTogether(block + [para(said(d), dot, bulletText="\u2022") for d in job.get("did", [])]))
        for key in ("skills", "languages", "more"):
            if p.get(key):
                out.append(KeepTogether(head(key) + [para(", ".join(p[key]) if key == "skills" else "; ".join(p[key]))]))
    left = []
    out.append(type("End", (Spacer,), {"draw": lambda self: left.append(self.canv.absolutePosition(0, 0)[1])})(1, 1))
    side = 62 if not letter else 72
    doc = SimpleDocTemplate(str(path), pagesize=page, leftMargin=side, rightMargin=side, topMargin=50, bottomMargin=46,
                            title=f"{p['name']}: {'letter' if letter else 'CV'}", author=p["name"])
    doc.build(out)
    return doc.page, 1 - left[0] / page[1]


def plain(p):
    words, rows = {**WORDS, **p.get("words", {})}, [p["name"], p.get("aim", ""), *p["contact"], ""]
    if p.get("profile"):
        rows += [words["profile"].upper(), p["profile"], ""]
    for key in ("experience", "education"):
        rows += [words[key].upper()] if p.get(key) else []
        for job in p.get(key, []):
            rows += [f"{job['title']}, {job['place']}, {when(job, words['now'])}", *("- " + said(d) for d in job.get("did", [])), ""]
    for key in ("skills", "languages", "more"):
        rows += [words[key].upper(), *("- " + s for s in p[key]), ""] if p.get(key) else []
    return "\n".join(rows)


def judge(p):
    """(must be mended or asked, good to know)"""
    ask, know, text = [], [], plain(p)
    for job in p.get("experience", []) + p.get("education", []):
        for d in filter(None, (job.get("from"), job.get("to"))):
            if not re.fullmatch(r"\d{4}(-(0[1-9]|1[0-2]))?", d):
                raise ValueError(f'{job["title"]}: write the month as 2023-04, not "{d}"')
        if job.get("to") and job["to"] < job["from"]:
            ask.append(f'{job["title"]}: it ends before it begins ({job["from"]}, {job["to"]}).')
    for job in p.get("experience", []) + p.get("education", []):
        for d in job.get("did", []):
            if re.search(r"\d|%", said(d)) and not (isinstance(d, dict) and d.get("proof")):
                ask.append(f'How do you know this number? "{said(d)}" Add "proof", or say it without the number.')
    ask += [f'The advert asks for "{w}" and the person has it, but the CV does not say so.' for w, has in p.get("advert", {}).get("asks", {}).items() if has and w.lower() not in text.lower()]
    know += [f'"{w}" is asked for and not there. Do not claim it. Say in the letter how you would learn it, or leave it.' for w, has in p.get("advert", {}).get("asks", {}).items() if not has]
    letter = p.get("letter", {})
    all_text = text + " " + " ".join(letter.get("text", []))
    know += [f'Private detail "{m}": leave it out unless it is usual and wanted in that country.' for m in sorted(set(re.findall(PRIVATE, all_text, re.I)))]
    know += [f'"{w}" says little: write what was done instead.' for w in EMPTY if w in all_text.lower()]
    month = lambda d: int(d[:4]) * 12 + int((d[5:7] or "1")) if d else 10 ** 6
    jobs = p.get("experience", [])
    if [month(j["from"]) for j in jobs] != sorted((month(j["from"]) for j in jobs), reverse=True):
        ask.append("The newest job must stand first.")
    for new, old in zip(jobs, jobs[1:]):
        if month(new["from"]) - month(old.get("to", "")) > 6:
            know.append(f"More than 6 months between {old['title']} and {new['title']}: have one honest sentence ready.")
    count = sum(len(t.split()) for t in letter.get("text", []))
    if letter and not 120 <= count <= 350:
        ask.append(f"The letter has {count} words: aim at 150 to 300.")
    if letter and p.get("advert", {}).get("firm", "") not in " ".join(letter["to"] + letter["text"]):
        ask.append("The letter does not name the firm of the advert.")
    return ask, know


def make(out, p):
    p = {"contact": [], **p}
    ask, know = judge(p)
    out.mkdir(parents=True, exist_ok=True)
    for name, letter in (("cv.pdf", False), ("letter.pdf", True)):
        if letter and not p.get("letter"):
            continue
        for size, air in ((11.4, 1.9), (11.2, 1.5), (11, 1.2), (10.6, 1), (10.2, 1), (9.8, 1), (9.5, 0.9)):
            pages, full = build(out / name, p, size, letter, air)
            if pages <= (1 if letter else p.get("pages", 1)):
                break
        else:
            ask.append(f"{name} has {pages} pages even with small letters: cut the oldest and the weakest lines.")
        print(f"{name}: {pages} page(s), letters {size} pt, last page {full:.0%} full")
    (out / "cv.txt").write_text(plain(p), "utf-8")
    print("\n".join(["ASK   " + a for a in ask] + ["KNOW  " + k for k in know]))
    return ask, know


def main(a):
    if a == ["example"]:
        print(json.dumps(EXAMPLE, indent=1, ensure_ascii=False))
    elif len(a) == 2 and a[0] == "demo":
        out = Path(a[1])
        ask, know = make(out, EXAMPLE)
        bad = json.loads(json.dumps(EXAMPLE))
        bad["experience"][0]["did"] = ["Raised sales by 45 %"]
        bad["skills"], bad["profile"] = ["Ordering"], "Born 1998, a passionate team player."
        ask2, know2 = judge(bad)
        good = not ask and len(know) == 1 and len(ask2) >= 3 and len(know2) >= 4 and (out / "cv.pdf").stat().st_size > 5000
        print("ok    clean example passes, a made-up number, a missing skill and private data are caught" if good else f"WRONG {ask2} {know2}")
        return 0 if good else 1
    elif len(a) == 2:
        return 1 if make(Path(a[0]), json.loads(Path(a[1]).read_text("utf-8")))[0] else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyError as x:
        sys.exit(f"STOP  {x} is missing in the JSON. The command 'example' shows where it belongs.")
    except (OSError, ValueError, TypeError, AttributeError) as x:
        sys.exit(f"STOP  there is no file {x.filename}" if isinstance(x, FileNotFoundError) else f"STOP  {x}")
