"""Calculate a workbook, find errors and typed results, and look at it. Needs openpyxl and, to calculate, LibreOffice.

    python3 scripts/check_xlsx.py demo OUT_FOLDER
    python3 scripts/check_xlsx.py check    in.xlsx              error cells, typed results, short sums, wrong kinds
    python3 scripts/check_xlsx.py results  in.xlsx out.xlsx     puts the calculated results next to the formulas
    python3 scripts/check_xlsx.py pictures in.xlsx OUT_FOLDER [80]      pages as PNG (also needs pdftoppm)

Why "results": a workbook written by a program holds formulas without their results. Excel calculates when it
opens, but a phone preview, a chat window or a program that reads the file shows empty cells or zeros.
"""
import re, shutil, subprocess, sys, tempfile, zipfile
from contextlib import contextmanager
from pathlib import Path
from xml.sax.saxutils import escape
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter as L, range_boundaries
from openpyxl.utils.exceptions import InvalidFileException


@contextmanager
def office(path, kind):
    """The same file, calculated and written once more by LibreOffice, in a folder that goes away."""
    tool = shutil.which("soffice") or shutil.which("libreoffice")
    if not tool:
        sys.exit("LibreOffice is not here, so nothing was calculated. Say so, and ask the person to open the file and look at the checks.")
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([tool, f"-env:UserInstallation=file://{t}/profile", "--headless", "--convert-to", kind, "--outdir", f"{t}/out", str(path)], capture_output=True, timeout=100)
        made = Path(t) / "out" / f"{Path(path).stem}.{kind}"
        if not made.exists():
            sys.exit("LibreOffice could not open the file.")
        yield made


def is_formula(c):
    return c.data_type == "f"


def check(path):
    book, found, formulas = load_workbook(path), [], 0
    with office(path, "xlsx") as made:
        done = load_workbook(made, data_only=True)
    for ws in book.worksheets:
        name = ws.title
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                at = f"{name}!{c.coordinate}"
                if is_formula(c):
                    formulas += 1
                    result = done[name][c.coordinate].value
                    if isinstance(result, str) and re.match(r"#(REF|DIV/0|VALUE|N/A|NAME|NUM|NULL)|Err:", result):
                        found.append(f"{at}: error {result} from {c.value}")
                    # a sum that stops one line too early
                    m = re.fullmatch(r"=SUM\(\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)\)", str(c.value))
                    if m and m[1] == m[3] == c.column_letter:
                        for r in range(int(m[4]) + 1, c.row):
                            if isinstance(ws[f"{m[1]}{r}"].value, (int, float)):
                                found.append(f"{at}: {c.value} leaves out the number in row {r}")
                        above = ws[f"{m[1]}{int(m[2]) - 1}"].value if int(m[2]) > 1 else None
                        if isinstance(above, (int, float)):
                            found.append(f"{at}: {c.value} leaves out the number above row {m[2]}")
                elif isinstance(c.value, (int, float)) and not isinstance(c.value, bool):
                    near = [ws.cell(r, c.column) for r in (c.row - 1, c.row + 1) if 0 < r <= ws.max_row]
                    if len(near) == 2 and all(is_formula(n) for n in near):
                        found.append(f"{at}: the number {c.value} is typed between formulas")
                elif isinstance(c.value, str):
                    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?|-?\d+[.,]\d+|[1-9]\d{0,9}", c.value.strip()) and c.number_format != "@":
                        found.append(f"{at}: {c.value!r} looks like a number but is text, so no sum counts it")
                    elif re.fullmatch(r"\d{4}-\d\d-\d\d|\d{1,2}[./]\d{1,2}[./]\d{2,4}", c.value.strip()):
                        found.append(f"{at}: {c.value!r} looks like a date but is text")
        for col in ws.iter_cols(min_row=2):
            words = [c for c in col if isinstance(c.value, str) and not is_formula(c)]
            if 0 < len(words) < 0.2 * sum(isinstance(c.value, (int, float)) for c in col):
                found += [f"{name}!{c.coordinate}: the word {c.value!r} stands in a column of numbers" for c in words[:3]]
        if ws.max_row > 25 and ws.max_column > 2 and not ws.freeze_panes:
            found.append(f"{name}: a long table without a frozen first row")
        for r in ws.merged_cells.ranges:
            if range_boundaries(str(r))[1] > 3:
                found.append(f"{name}!{r}: joined cells inside the table break sorting and filters")
    if not formulas:
        found.append("no formula at all: are these results typed in?")
    print(f"{path}: {formulas} formulas in {len(book.worksheets)} sheets")
    print("\n".join(f"- {f}" for f in found) or "Nothing to mend found. Now look at the pages.")
    return found


def results(src, out):
    """Writes each result behind its formula, straight into the file, so that nothing else changes."""
    if Path(src).resolve() == Path(out).resolve():
        sys.exit("Give the result another name.")
    with office(src, "xlsx") as made:
        done = load_workbook(made, data_only=True)
    book = load_workbook(src)
    count = 0

    def one(ws, m):
        nonlocal count
        v = ws[m[1]].value
        if v is None:
            return m[0]
        count += 1
        attrs = re.sub(r'\s+t="\w+"', "", m[2])
        if isinstance(v, bool):
            kind, text = ' t="b"', str(int(v))
        elif isinstance(v, (int, float)):
            kind, text = "", repr(v)
        elif isinstance(v, str):
            kind, text = ' t="e"' if v.startswith("#") else ' t="str"', escape(v)
        else:
            from openpyxl.utils.datetime import to_excel
            kind, text = "", repr(to_excel(v))
        return f'<c r="{m[1]}"{attrs}{kind}>{m[3]}<v>{text}</v></c>'

    with zipfile.ZipFile(src) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        rels = dict(re.findall(r'Target="/?(?:xl/)?([^"]+)"[^>]*?Id="([^"]+)"', a.read("xl/_rels/workbook.xml.rels").decode()))
        rels |= {t: i for i, t in re.findall(r'Id="([^"]+)"[^>]*?Target="/?(?:xl/)?([^"]+)"', a.read("xl/_rels/workbook.xml.rels").decode())}
        ids = {i: re.sub("&amp;", "&", n) for n, i in re.findall(r'<sheet [^>]*?name="([^"]+)"[^>]*?r:id="([^"]+)"', a.read("xl/workbook.xml").decode())}
        for item in a.infolist():
            data = a.read(item)
            title = ids.get(rels.get(item.filename.removeprefix("xl/")))
            if title in book.sheetnames:
                text = re.sub(r'<c r="([A-Z]+\d+)"([^>]*)>(<f[^>]*>[^<]*</f>)(?:<v\s*/>|<v>[^<]*</v>)?</c>', lambda m: one(done[title], m), data.decode("utf-8"))
                data = text.encode("utf-8")
            b.writestr(item, data)
    print(f"{out}: {count} results written")
    return count


def pictures(path, folder, dpi="80"):
    painter = shutil.which("pdftoppm") or sys.exit("pdftoppm is not here.")
    Path(folder).mkdir(parents=True, exist_ok=True)
    with office(path, "pdf") as made:
        subprocess.run([painter, "-r", str(dpi), "-png", str(made), str(Path(folder) / "page")], check=True)
    print(f"{len(list(Path(folder).glob('page-*.png')))} pictures in {folder}. Look at every one.")


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    def book(name, rows):
        wb = Workbook()
        ws = wb.active
        ws.title = "Costs & income"
        for r in rows:
            ws.append(r)
        wb.save(folder / name)
        return folder / name
    good = book("good.xlsx", [["Thing", "Pieces", "Each", "Together"], ["Soil", 11, 6.5, "=B2*C2"], ["Box", 11, 9, "=B3*C3"], ["Total", None, None, "=SUM(D2:D3)"], ["Fits 200?", None, None, '=IF(D4<=200,"yes","no")']])
    bad = book("bad.xlsx", [["Thing", "Pieces", "Each", "Together"], ["Soil", 11, 6.5, "=B2*C2"], ["Box", "11", 9, 99], ["Seeds", 3, 2.2, "=B4*C4"], ["Pots", 0, 8, "=C5/B5"], ["Pan", 1, 4, 4], ["Total", None, None, "=SUM(D2:D5)"]])
    found = " ".join(check(bad))
    print()
    clean = check(good)
    n = results(good, folder / "good-with-results.xlsx")
    ws = load_workbook(folder / "good-with-results.xlsx", data_only=True).active
    kept = load_workbook(folder / "good-with-results.xlsx").active["D4"].value
    ok = [all(w in found for w in ("error #DIV/0", "'11' looks like", "99 is typed", "leaves out the number in row 6")), not clean, n == 4, ws["D4"].value == 170.5, ws["D5"].value == "yes", kept == "=SUM(D2:D3)"]
    print("faults:", "none" if all(ok) else ok)
    return 0 if all(ok) else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "demo":
        sys.exit(demo(Path(a[1])))
    jobs = {"check": (check, 2, 2), "results": (results, 3, 3), "pictures": (pictures, 3, 4)}
    if not a or a[0] not in jobs or not jobs[a[0]][1] <= len(a) <= jobs[a[0]][2]:
        sys.exit(__doc__)
    try:
        jobs[a[0]][0](*a[1:])
    except FileNotFoundError as x:
        sys.exit(f"STOP  there is no file {x.filename}")
    except (InvalidFileException, zipfile.BadZipFile, KeyError) as x:
        sys.exit(f"STOP  this is no .xlsx file, or it is broken ({str(x)[:120]}). An old .xls: open it and save it as .xlsx.")
    except (OSError, ValueError, subprocess.TimeoutExpired) as x:
        sys.exit(f"STOP  {str(x)[:300]}")
