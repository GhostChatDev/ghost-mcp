"""Make a workbook with living formulas from a clean CSV file. Needs the Python package openpyxl.

    python3 scripts/make_xlsx.py demo OUT_FOLDER
    python3 scripts/make_xlsx.py build clean.csv out.xlsx [--sum Amount] [--group Kind] [--date Date]
                                 [--title "Flower stand"] [--money "€"] [--report clean-report.json]

Sheets: Summary (total, sums by group and by month, a chart, checks), Data (a real table: new lines under
it are counted by the formulas), Notes (where the data is from, what was assumed, what to ask).
Without --sum the lines are counted, for a list of customers for example.
Every result is a formula. Text from the CSV never becomes one. Dates in the CSV are 2027-01-31, numbers 1234.5: clean_csv.py writes them so.
"""
import argparse, csv, json, math, re, sys
from datetime import date
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.text import CharacterProperties, ParagraphProperties
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.table import Table, TableStyleInfo

INK, SOFT, ACCENT, RULE = "1D2526", "566163", "1F5F5B", "CFD6D6"
FONT = "Calibri"


def value(x):
    if re.match(r"'[=+@-]", x):  # clean_csv.py put the ' there
        x = x[1:]
    if x == "":
        return None
    if re.fullmatch(r"\d{4}-\d\d-\d\d", x):
        return date.fromisoformat(x)
    if re.fullmatch(r"-?(0|[1-9]\d{0,14})(\.\d+)?", x):
        return float(x) if "." in x else int(x)
    return x


def is_code(name, cells):
    """Postcodes, phone and customer numbers stay text as a whole column, or 01067 and 10117 would be two kinds."""
    return any(re.fullmatch(r"0\d+|\+\d[\d ]+", c) for c in cells) or bool(re.search(r"\b(phone|tel|zip|post ?code|id|no|nr|sku|iban)\b", name, re.I))


def put(ws, where, what, bold=False, size=11, color=INK, fmt=None, side=None, line=None, wrap=False, data=False):
    c = ws[where]
    c.value = what
    if data and isinstance(what, str):  # words of the person stay words, also "=1+1"
        c.data_type, c.quotePrefix = "s", what[:1] in "=+-@"
    c.font = Font(name=FONT, bold=bold, size=size, color=color)
    c.alignment = Alignment(horizontal=side, vertical="top" if wrap else "center", wrap_text=wrap)
    if fmt:
        c.number_format = fmt
    if line:
        c.border = Border(**{line: Side("thin" if line == "bottom" else "medium", color=RULE if line == "bottom" else ACCENT)})
    return c


def page(ws, wide=False):
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape" if wide else "portrait"
    ws.page_setup.paperSize = 9
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.left.text, ws.oddFooter.right.text = "&A", "Page &P of &N"


def bars(ws, title, first, last, fmt, at, minus):
    """One colour, no legend, no grid: the number stands on each bar."""
    ch, left = BarChart(), 0.24 if max(len(str(ws.cell(r, 1).value)) for r in range(first, last + 1)) < 24 else 0.4
    ch.type, ch.style, ch.title, ch.legend, ch.gapWidth = "bar", 10, title, None, 60
    ch.add_data(Reference(ws, min_col=2, min_row=first, max_row=last))
    ch.set_categories(Reference(ws, min_col=1, min_row=first, max_row=last))
    ch.layout = Layout(ManualLayout(layoutTarget="inner", xMode="edge", yMode="edge", x=left, y=0.2, w=0.78 - left, h=0.74))  # room for long names and numbers
    s = ch.series[0]
    s.graphicalProperties = GraphicalProperties(solidFill=ACCENT)
    s.dLbls = DataLabelList(showVal=True, showSerName=False, showCatName=False, showLegendKey=False, numFmt=fmt.replace(".00", ""))
    ch.x_axis.delete, ch.y_axis.delete, ch.y_axis.majorGridlines = False, True, None
    ch.x_axis.scaling.orientation = "maxMin"  # the first line of the table is the top bar
    if not minus:
        ch.y_axis.scaling.min = 0  # bars that do not start at zero lie
    ch.x_axis.majorTickMark, ch.x_axis.tickLblPos, ch.x_axis.tickLblSkip = "none", "low", 1
    ch.title.tx.rich.p[0].pPr = ParagraphProperties(defRPr=CharacterProperties(sz=1200, b=True, solidFill=INK))
    ch.width, ch.height = 15 if left < 0.3 else 19, max(5, 2.2 + 0.95 * (last - first + 1))
    ws.add_chart(ch, at)
    return math.ceil(ch.height / 0.52)


def build(src, out, total=None, group=None, when=None, title=None, money="", report=None):
    rows = list(csv.reader(open(src, encoding="utf-8-sig", newline="")))
    head, body = rows[0] if rows else [], [r for r in rows[1:] if any(r)]
    if not body or any(len(r) != len(head) for r in body) or len(set(map(str.lower, head))) < len(head) or not all(head):
        raise ValueError(f"{src} needs one line of names, all different, and then lines with as many cells. Run clean_csv.py on it first.")
    codes = [is_code(name, [r[i] for r in body]) for i, name in enumerate(head)]
    body = [[(c or None) if code and not c.startswith("'") else value(c) for c, code in zip(r, codes)] for r in body]
    for name in filter(None, (total, group, when)):
        if name not in head:
            sys.exit(f"There is no column {name!r}. There are: {', '.join(head)}")
    if total and not any(isinstance(r[head.index(total)], (int, float)) for r in body):
        raise ValueError(f"The column {total!r} holds no numbers, so there is nothing to add up.")
    if when and not any(isinstance(r[head.index(when)], date) for r in body):
        raise ValueError(f"The column {when!r} holds no dates like 2027-01-31.")
    amount = (lambda r: r[head.index(total)]) if total else (lambda r: 1)
    noun = total or "Lines"
    fmt = "#,##0" if not total else '#,##0.00' + (f'\\ "{money}"' if money else "") if any(isinstance(r[head.index(total)], float) for r in body) or money else "#,##0"
    col = lambda name: "Data[" + re.sub(r"([\[\]#@'])", r"'\1", name) + "]"  # these signs need a ' in front
    wb = Workbook()
    s, d, n = wb.active, wb.create_sheet("Data"), wb.create_sheet("Notes")
    s.title = "Summary"

    for i, name in enumerate(head, 1):
        vals = [r[i - 1] for r in body]
        nums = sum(isinstance(v, (int, float)) for v in vals) > len(vals) / 2
        dates = sum(isinstance(v, date) for v in vals) > len(vals) / 2
        put(d, f"{L(i)}1", name, True, color="FFFFFF", side="right" if nums else "left", data=True).fill = PatternFill("solid", fgColor=ACCENT)
        for k, v in enumerate(vals, 2):
            put(d, f"{L(i)}{k}", v, fmt="yyyy-mm-dd" if isinstance(v, date) else fmt if name == total else "@" if isinstance(v, str) and v.isdigit() else None,
                side="right" if nums else "left", data=True)
        d.column_dimensions[L(i)].width = min(45, max(12 if dates else 0, len(name) + 5, *(len(str(v)) + (6 if name == total else 3) for v in vals)))
    t = Table(displayName="Data", ref=f"A1:{L(len(head))}{len(body) + 1}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
    d.add_table(t)
    d.freeze_panes, d.print_title_rows = "A2", "1:1"

    put(s, "A1", title or Path(src).stem, True, 18, data=True)
    s.row_dimensions[1].height = 28
    put(s, "A2", "All results are formulas. They follow the sheet Data.", color=SOFT)
    put(s, "A4", f"{noun}, all together", True, 13, data=True); put(s, "B4", f"=SUM({col(total)})" if total else f"=ROWS({col(head[0])})", True, 13, fmt=fmt, side="right")
    if total:
        put(s, "A5", "Lines", color=SOFT); put(s, "B5", f"=ROWS({col(total)})", color=SOFT, fmt="#,##0", side="right")
    of = f"SUMIFS({col(total)}," if total else "COUNTIFS("
    r, right, parts = 7, 1, []

    def block(name, keys, formula, key_fmt=None):
        nonlocal r, right
        put(s, f"A{r}", name, True, line="bottom", data=True); put(s, f"B{r}", noun, True, side="right", line="bottom", data=True)
        first = r + 1
        for k in keys:
            r += 1
            put(s, f"A{r}", k, fmt=key_fmt, side="left", data=True); put(s, f"B{r}", formula(r), fmt=fmt, side="right")
        put(s, f"A{r + 1}", "Together", True, line="top"); put(s, f"B{r + 1}", f"=SUM(B{first}:B{r})", True, fmt=fmt, side="right", line="top")
        parts.append((name, r + 1))
        seen = r if name != group else min(r, first + 11)  # a picture with 80 bars says nothing
        tall = bars(s, f"{noun} by {name}" + (", the 12 biggest" if seen < r else ""), first, seen, fmt, f"D{right}", any(isinstance(amount(x), (int, float)) and amount(x) < 0 for x in body))
        right += tall + 1
        r += 4

    if group:
        g = head.index(group)
        size, first_way = {}, {}
        for x in body:
            key = first_way.setdefault(str(x[g]).lower(), x[g])  # for a formula "pots" and "Pots" are the same
            size[key] = size.get(key, 0) + (amount(x) if isinstance(amount(x), (int, float)) else 0)
        def exact(k):  # * ? ~ < > = have a meaning for SUMIFS: switch it off where a name holds one
            return f'"="&SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(A{k},"~","~~"),"*","~*"),"?","~?")' if re.search(r"^[<>=]|[*?~]", str(s[f"A{k}"].value)) else f"A{k}"
        block(group, sorted((k for k in size if k is not None), key=lambda k: -size[k]) + ["(empty)"] * (None in size),
              lambda k: f'={of}{col(group)},IF(A{k}="(empty)","",{exact(k)}))')
    if when:
        m = sorted({x[head.index(when)].replace(day=1) for x in body if isinstance(x[head.index(when)], date)})
        months = [date(y, mo, 1) for y in range(m[0].year, m[-1].year + 1) for mo in range(1, 13) if m[0] <= date(y, mo, 1) <= m[-1]]
        step, keys, name, look = (1, months, "Month", "mmm yyyy") if len(months) <= 24 else (12, [date(y, 1, 1) for y in range(m[0].year, m[-1].year + 1)], "Year", "yyyy")
        rest = ["(no date)"] * any(x[head.index(when)] is None for x in body)
        block(name, keys + rest, lambda k: f'={of}{col(when)},"")' if s[f"A{k}"].value == "(no date)" else f'={of}{col(when)},">="&A{k},{col(when)},"<"&EDATE(A{k},{step}))', look)
    put(s, f"A{r}", "Checks", True, line="bottom"); put(s, f"B{r}", None, line="bottom")
    first = r + 1
    tests = [(f"{name}: the parts make the whole", f'=IF(ABS(B{at}-B4)<0.005,"OK","LOOK HERE")') for name, at in parts]
    tests += [(f"{total}: every line has a number", f'=IF(COUNT({col(total)})=B5,"OK",B5-COUNT({col(total)})&" without")')] if total else []
    for what, f in tests:
        r += 1
        put(s, f"A{r}", what, data=True); put(s, f"B{r}", f, True, side="right")
    s.conditional_formatting.add(f"B{first}:B{r}", CellIsRule(operator="equal", formula=['"OK"'], font=Font(color="2E7D32", bold=True)))
    s.conditional_formatting.add(f"B{first}:B{r}", CellIsRule(operator="notEqual", formula=['"OK"'], font=Font(color="B3261E", bold=True), fill=PatternFill(bgColor="FBE9E7")))
    longest = max(len(str(s.cell(k, 1).value or "")) for k in range(3, r + 1))
    s.column_dimensions["A"].width, s.column_dimensions["B"].width, s.column_dimensions["C"].width = max(36, min(64, longest + 2)), 20, 4

    told = json.loads(Path(report).read_text(encoding="utf-8")) if report else {}
    put(n, "A1", "Notes", True, 18)
    lines = [("From", [told.get("file", Path(src).name)]), ("Assumed", told.get("assumed", [])), ("To ask", told.get("ask", [])),
             ("Not understood", told.get("not understood", [])), ("Left out", told.get("lines left out", [])),
             ("How to add lines", ["Write under the last line of Data. The table grows and the sums follow. A new group or month needs a new line in Summary: the check turns red until it is there."])]
    k = 3
    for name, texts in lines:
        for i, text in enumerate(texts):
            put(n, f"A{k}", name if i == 0 else None, True, wrap=True); put(n, f"B{k}", text, wrap=True, data=True)
            n.row_dimensions[k].height = 16 * math.ceil(len(text) / 95)
            k += 1
    n.column_dimensions["A"].width, n.column_dimensions["B"].width = 18, 84
    for ws, wide in ((s, True), (d, len(head) > 6), (n, True)):
        page(ws, wide)
    wb.properties.title, wb.properties.creator = title or Path(src).stem, ""
    wb.save(out)
    print(f"Made {out}: {len(body)} lines. Now run check_xlsx.py check on it.")


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    kinds, lines = [("Cut flowers", 4.5), ("Pots", 14.9), ("Things", 9.5), ("Bouquets", 28)], [["Date", "What", "Kind", "Pieces", "Amount"]]
    for i in range(64):
        kind, price = kinds[(i * 5 + i // 7) % 4]
        many = 1 + i * 7 % 6 + i // 13
        lines.append([f"2027-{1 + i // 13:02}-{1 + i * 11 % 28:02}", f"{kind}, no {1 + i % 9}", kind, many, f"{many * price:.2f}"])
    lines[1:] = sorted(lines[1:])
    csv.writer(open(folder / "sales.csv", "w", newline="", encoding="utf-8")).writerows(lines)
    build(folder / "sales.csv", folder / "sales.xlsx", "Amount", "Kind", "Date", "Flower stand, January to May", "€")
    wb = load_workbook(folder / "sales.xlsx")
    s = wb["Summary"]
    typed = [c.coordinate for r in s["B4:B40"] for c in r if isinstance(c.value, (int, float))]
    ok = not typed and wb["Data"].freeze_panes == "A2" and wb["Data"]["A2"].is_date and len(s._charts) == 2 and s["B4"].value == "=SUM(Data[Amount])"
    print("faults:", "none" if ok else f"typed results {typed}")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        sys.exit(demo(Path(sys.argv[2])))
    if len(sys.argv) < 4 or sys.argv[1] != "build":
        sys.exit(__doc__)
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("out"); 
    for name in ("sum", "group", "date", "title", "money", "report"):
        p.add_argument("--" + name)
    a = p.parse_args(sys.argv[2:])
    try:
        build(a.src, a.out, a.sum, a.group, a.date, a.title, a.money or "", a.report)
    except FileNotFoundError as x:
        sys.exit(f"STOP  there is no file {x.filename}")
    except (OSError, ValueError, csv.Error) as x:
        sys.exit(f"STOP  {x}")
