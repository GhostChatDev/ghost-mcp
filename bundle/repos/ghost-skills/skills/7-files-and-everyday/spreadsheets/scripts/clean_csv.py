"""Clean a messy table file (CSV, or text copied from somewhere). Plain Python, no packages.

    python3 scripts/clean_csv.py demo OUT_FOLDER
    python3 scripts/clean_csv.py clean messy.csv clean.csv [--day-first | --month-first] [--drop-copies]

Finds by itself: the letters code, the separator, the line with the column names, comma or point in
numbers, the order in dates. Writes clean.csv (numbers like 1234.5, dates like 2027-01-31) and
clean-report.json with everything that was changed, assumed or not understood. Nothing is thrown away
silently: lines that do not fit go to clean-left-out.csv. A cell that a spreadsheet would run as a formula
(=..., @...) gets a ' in front. The first file is never written over.
"""
import csv, io, json, re, sys
from collections import Counter
from datetime import date
from pathlib import Path

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
EMPTY = {"", "-", "n/a", "na", "null", "none", "?", "#n/a"}
MONEY = re.compile(r"[€$£¥₹₺]|(?<![a-z])(EUR|USD|GBP|CHF|SEK|NOK|DKK|PLN|CZK|JPY|CAD|AUD|INR|TRY|kr|zł)\.?(?![a-zł])", re.I)
RUNS = re.compile(r"[=@]|[+-](?![\d\s().,/-]+%?$)")  # +49 30 12 and -5.00 are harmless


def tidy(x):
    x = re.sub(r"[\u00a0\u2007\u202f\t\r\n ]+", " ", x.replace("\ufeff", "").replace("\u200b", "")).strip()
    return "" if x.lower() in EMPTY else x


def load(path):
    raw = Path(path).read_bytes()
    if not raw.strip() or b"\0" in raw and raw[:2] not in (b"\xff\xfe", b"\xfe\xff"):
        raise ValueError(f"{path} is empty or is no text file. An Excel file: save it as CSV first.")
    code = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
    try:
        text = raw.decode(code)
    except UnicodeDecodeError:
        code, text = "cp1252", raw.decode("cp1252", "replace")
    best = None
    for sep in ";\t,|":
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=sep))
        wide, times = (Counter(len(r) for r in rows if any(map(tidy, r))).most_common(1) or [(0, 0)])[0]
        if wide > 1 and (best is None or times * min(wide, 6) > best[0]):
            best = (times * min(wide, 6), sep, wide, rows)
    if not best:
        raise ValueError("No separator found (; , tab or |): this looks like one column of text. Give it a second column, or use it as it is.")
    return code, *best[1:]


def number(x, comma):
    """'1.234,50 €' or '(1,234.50)' becomes 1234.5; None if it is no number."""
    x = MONEY.sub("", x).replace(" ", "").replace("'", "").replace("\u2212", "-")
    minus = x.startswith("(") and x.endswith(")") or x.endswith("-")
    x = x.strip("()").rstrip("-")
    share = x.endswith("%")
    x = x.rstrip("%")
    big, point = (".", ",") if comma else (",", ".")
    if not re.fullmatch(rf"[+-]?(\d+|\d{{1,3}}(\{big}\d{{3}})+)?(\{point}\d+)?", x) or not re.search(r"\d", x):
        return None
    v = float(x.replace(big, "").replace(point, "."))
    v = round(-v if minus else v, 10)
    return round(v / 100, 12) if share else v


def a_date(x, day_first):
    x = re.sub(r"[ T]\d{1,2}:\d{2}(:\d{2})?.*$", "", x)
    try:
        if m := re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", x):
            return date(*map(int, m.groups()))
        if m := re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})", x):
            a, b, y = map(int, m.groups())
            return date(y + 2000 if y < 100 else y, *((b, a) if day_first else (a, b)))
        m = re.fullmatch(r"(\d{1,2})\.? ([A-Za-z]{3})[a-z]*\.?,? (\d{4})", x) or re.fullmatch(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})", x)
        if m:
            d, mon = (m[1], m[2]) if m[1].isdigit() else (m[2], m[1])
            return date(int(m[3]), MONTHS[mon.lower()], int(d))
    except (ValueError, KeyError):
        pass
    return None


def column(name, values, order, report):
    """Decide once for the whole column what it holds, then change every cell the same way."""
    full = [v for v in values if v]
    if not full:
        return values
    note = lambda text: report["assumed"].append(f"{name}: {text}")
    if any(re.fullmatch(r"0\d+|\+\d[\d ]+", v) for v in full) or re.search(r"\b(phone|tel|zip|post ?code|id|no|nr|sku|iban)\b", name, re.I):
        note("kept as text, because it is a code or a phone number, not an amount")
        return values
    parts = [re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})", re.sub(r" \d{1,2}:.*$", "", v)) for v in full]
    first, second = [max((int(m[i]) for m in parts if m), default=0) for i in (1, 2)]
    if order is None:
        day_first = second <= 12
        dotted = any(m and "." in m[0] for m in parts)
        doubt = any(parts) and first <= 12 and second <= 12 and not dotted
    else:
        day_first, doubt = order, False
    if sum(a_date(v, day_first) is not None for v in full) >= 0.6 * len(full):
        if first > 12 and second > 12:
            report["ask"].append(f"{name}: some dates put the day first and some the month. They come from two places: ask which is which.")
        if doubt:
            report["ask"].append(f"{name}: 03/04 can be 3 April or March 4. Day first was taken. Ask, or run again with --month-first.")
        elif any(parts):
            note("dates read as " + ("day, month, year" if day_first else "month, day, year"))
        if any(re.search(r"\d:\d\d", v) for v in full):
            note("the time of day was taken away, only the day stayed")
        kind, turn = "date", lambda v: (lambda d: d and d.isoformat())(a_date(v, day_first))
    else:
        vote = 0
        for v in full:
            v = MONEY.sub("", v).strip(" ()-%")
            if "," in v and "." in v:
                vote += 5 if v.rfind(",") > v.rfind(".") else -5
            elif m := re.search(r"([.,])(\d+)$", v):
                if len(m[2]) != 3 or v.startswith("0"):
                    vote += 1 if m[1] == "," else -1
        comma = vote > 0
        if sum(number(v, comma) is not None for v in full) < 0.6 * len(full):
            return values
        if vote == 0 and any(re.search(r"\d[.,]\d{3}$", v) for v in full):
            report["ask"].append(f"{name}: 1,234 was read as one thousand two hundred thirty-four. Ask if it is right.")
        signs = {m.group(0).upper() for v in full if (m := MONEY.search(v))}
        if len(signs) > 1:
            report["ask"].append(f"{name}: more than one currency ({', '.join(sorted(signs))}). They must not be added up.")
        whole = not any(re.search(r"[.,]\d", v) for v in full)
        note(("whole numbers" if whole else "numbers with " + ("a comma" if comma else "a point") + " before the decimals") + (f", currency {signs.pop()}" if len(signs) == 1 else ""))
        if any("%" in v for v in full):
            note("percent became a share: 5 % is 0.05")
        kind, turn = "number", lambda v: (lambda n: None if n is None else f"{n:.10f}".rstrip("0").rstrip("."))(number(v, comma))
    out = []
    for i, v in enumerate(values, 1):
        new = turn(v) if v else ""
        if new is None:
            report["not understood"].append(f"{name}, clean line {i}: {v!r} is no {kind}. It was left as it is.")
        out.append(v if new is None else new)
    report["kinds"][name] = kind
    return out


def clean(src, out, order=None, drop=False):
    if Path(src).resolve() == Path(out).resolve():
        raise ValueError("Give the result another name, so that the first file stays as it was.")
    code, sep, wide, rows = load(src)
    report = {"file": Path(src).name, "letters code": code, "separator": {"\t": "tab"}.get(sep, sep), "assumed": [], "ask": [], "not understood": [], "kinds": {}}
    gone = sum(bool(c.strip()) and not tidy(c) for r in rows for c in r)
    if gone:
        report["assumed"].append(f"cells that said something like n/a or - and are empty now: {gone}")
    rows = [(n, [tidy(c) for c in r]) for n, r in enumerate(rows, 1)]
    empty = sum(not any(r) for _, r in rows)
    rows = [(n, r) for n, r in rows if any(r)]
    start = next((i for i, (_, r) in enumerate(rows) if len(r) == wide and all(r[:2]) and sum(map(bool, r)) >= wide - 1), None)
    if start is None:
        raise ValueError(f"No line with the names of the {wide} columns was found. Write one above the data.")
    head, left_out, body = rows[start][1], [(n, "above the table", r) for n, r in rows[:start]], []
    names = []
    for i, h in enumerate(head, 1):
        h = h or f"Column {i}"
        names.append(h if h not in names else f"{h} {i}")
    for n, r in rows[start + 1:]:
        r = r[:wide] if not any(r[wide:]) else r
        r += [""] * (wide - len(r)) if len(r) >= wide - 1 else []
        if r == head:
            left_out.append((n, "the column names once more", r))
        elif not all(r) and re.fullmatch(r"((grand |sub ?)?total|sum|summe|gesamt|zusammen|together|totale|suma)[ :.=]*", next(c for c in r if c), re.I):
            left_out.append((n, "a total: it would be counted twice", r))
        elif len(r) != wide:
            left_out.append((n, f"has {len(r)} cells, not {wide}", r))
        else:
            body.append(r)
    seen = Counter(map(tuple, body))
    copies = sum(c - 1 for c in seen.values())
    if copies and drop:
        body = [list(r) for r in seen]
        report["assumed"].append(f"exact copies of another line that are gone: {copies}")
    elif copies:
        report["ask"].append(f"Exact copies of another line: {copies}. They were kept. Ask if they are real; --drop-copies takes them out.")
    for i, name in enumerate(names):  # the same mail twice is most often the same person
        if re.search("mail", name, re.I):
            many = [m for m, n in Counter(r[i].lower() for r in body if r[i]).items() if n > 1]
            if many:
                report["ask"].append(f"{name}: {len(many)} stand on more than one line ({', '.join(many[:3])}). Is that the same person? Nothing was joined.")
    cols = [column(names[i], [r[i] for r in body], order, report) for i in range(wide)]
    if any(RUNS.match(v) for c in [names, *cols] for v in c):
        report["assumed"].append("a ' was put in front of cells that a spreadsheet would run as a formula")
    safe = lambda v: "'" + v if RUNS.match(v) else v
    out = Path(out)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([list(map(safe, r)) for r in [names, *zip(*cols)]])
    if left_out:
        with open(out.with_name(out.stem + "-left-out.csv"), "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows([["line", "why", "what"], *[[n, why, safe(" | ".join(r))] for n, why, r in left_out]])
    report.update({"lines in": len(rows) + empty, "empty lines": empty, "lines out": len(body), "lines left out": [f"line {n}: {why}" for n, why, _ in left_out]})
    out.with_name(out.stem + "-report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return report


DEMO = """Flower stand;;;;;
Sales, copied from the till;;;;;

Date;What ;Kind;Pieces;Amount;Receipt no
02.01.2027;Tulips, red;Cut flowers;283;"1.018,80 €";0017
05.01.2027; Fern ;Pots;3;44,70 €;0018
5 January 2027;Clay pot;Things;2;19,00 €;0019

17.01.2027;Roses;Cut flowers;8;36,00 €;0020
17.01.2027;Roses;Cut flowers;8;36,00 €;0020
Date;What;Kind;Pieces;Amount;Receipt no
03.02.2027;Cactus;Pots;5;42,50 €;0021
14.02.2027;Roses;Cut flowers;60;270,00 €;0022
15.02.2027;Broken vase, money back;Things;-1;-14,00 €;0023
20.02.2027;Ribbon;Things;n/a;ask Tom;0024
22.02.2027;=1+1;Things;1;0,00 €;0027
06.03.2027;Tulips;Cut flowers;40;60,00 €;0025
21.03.2027;Café table plant;Pots;4;58,00 €;0026
Total;;;;1.571,00 €;
"""


def demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "messy.csv").write_bytes(DEMO.encode("cp1252"))
    r = clean(folder / "messy.csv", folder / "clean.csv")
    rows = list(csv.DictReader(open(folder / "clean.csv", encoding="utf-8-sig")))
    total = round(sum(float(x["Amount"]) for x in rows if x["Amount"] != "ask Tom"), 2)
    ok = [len(rows) == 12, rows[9]["What"] == "'=1+1", total == 1571.0, rows[0]["Amount"] == "1018.8", rows[2]["Date"] == "2027-01-05", rows[0]["Receipt no"] == "0017",
          rows[-1]["What"] == "Café table plant", len(r["not understood"]) == 1, len(r["lines left out"]) == 4, number("(1,234.50)", False) == -1234.5]
    print("sum", total, "- the total in the messy file says 1571.00 - faults:", "none" if all(ok) else ok)
    return 0 if all(ok) else 1


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    flags = set(sys.argv[1:]) - set(a)
    if len(a) == 2 and a[0] == "demo":
        sys.exit(demo(Path(a[1])))
    if len(a) != 3 or a[0] != "clean" or flags - {"--day-first", "--month-first", "--drop-copies"}:
        sys.exit(__doc__)
    try:
        clean(a[1], a[2], True if "--day-first" in flags else False if "--month-first" in flags else None, "--drop-copies" in flags)
    except FileNotFoundError as x:
        sys.exit(f"STOP  there is no file {x.filename}")
    except (OSError, ValueError, csv.Error) as x:
        sys.exit(f"STOP  {x}")
