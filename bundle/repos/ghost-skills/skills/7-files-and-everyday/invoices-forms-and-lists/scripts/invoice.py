#!/usr/bin/env python3
"""One invoice, offer, receipt or credit note from JSON as a page ready to print, with the sums proved.

  python3 invoice.py example            prints an example JSON to copy
  python3 invoice.py OUT invoice.json   writes OUT/<kind>-<number>.html (and .pdf if a browser is there), one line in OUT/register.csv
  python3 invoice.py demo OUT           an invented shop, and 300 random invoices to test the sums

Money is counted in exact decimals, never in floats. Tax is rounded once for each tax rate.
Then the finished page is read back and every sum is worked out a second time from the printed numbers.
Something missing: the page gets a big DRAFT and the script ends with 1. A number that is used is refused.
"""
import base64, csv, html, json, random, re, sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True  # writes only into OUT
from page_to_pdf import finish, in_plain_words

KINDS = {"invoice": "Invoice", "offer": "Offer", "receipt": "Receipt", "credit note": "Credit note"}
WORDS = {"number": "Number", "date": "Date", "delivered": "Delivered", "due": "Pay by", "valid": "Valid until", "refers": "For invoice", "to": "For",
         "what": "What", "qty": "How many", "price": "Price each", "tax": "Tax", "sum": "Sum", "net": "Sum without tax", "taxof": "Tax {rate} % of {base}",
         "gross": "Total", "back": "Total given back", "within": "of it tax {rate} % ({base} without tax)", "left": "Still to pay", "off": "off", "pay": "How to pay", "refund": "How you get it back", "amounts": "All amounts in {currency}", "page": "page", "of": "of", "taxid": "Tax number"}
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp"}
EXAMPLE = {
    "kind": "invoice", "number": "2026-014", "date": "12 May 2026", "delivered": "8 to 10 May 2026", "due": "26 May 2026",
    "currency": "EUR", "decimals": 2, "comma": ".", "paper": "A4", "color": "#7a3b2e", "language": "en", "logo": "", "words": {},
    "seller": {"name": "Tilda Fern Garden Work", "lines": ["Mill Path 3", "00000 Brookfield"], "tax_id": "XX 000 000 000", "contact": ["hello@example.com", "+00 000 000 000"]},
    "buyer": {"name": "Rosehip Cafe", "lines": ["Ms Ada Quill", "Orchard Street 4", "00000 Brookfield"], "tax_id": ""},
    "prices_include_tax": False,
    "items": [{"text": "Hedge cut, both sides", "note": "42 m long, waste taken away", "qty": "42", "unit": "m", "price": "6.35", "tax": "20"},
              {"text": "Work on the herb bed", "note": "", "qty": "3.5", "unit": "hours", "price": "48.00", "tax": "20"},
              {"text": "Lavender in pots", "note": "", "qty": "18", "unit": "", "price": "4.95", "tax": "10", "discount": "10"}],
    "discount": {"text": "Thank you for the second year", "percent": "3"}, "no_tax_reason": "", "refers_to": "",
    "paid": [{"text": "Paid ahead on 2 May 2026", "amount": "100.00"}],
    "pay": ["To: Tilda Fern Garden Work", "Account: XX00 0000 0000 0000 0000 00", "Please write: {number}"], "notes": ["Thank you for your order."]}


def cents(x, places):
    return x.quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP)


def exact(x, where):
    if re.fullmatch(r"[+-]?\d{1,15}(\.\d{1,10})?", str(x)):
        return Decimal(str(x))
    raise ValueError(f'{where}: "{x}" is not a number. Write it with a point and nothing else, like 1234.50')


def work_out(d):
    places, rates, lines = int(d.get("decimals", 2)), {}, []
    for n, i in enumerate(d["items"], 1):
        part = lambda key: exact(i.get(key) if key in ("qty", "price") else i.get(key) or 0, f'line {n}, "{key}"')
        off = part("discount")
        s = cents(part("qty") * part("price") * (100 - off) / 100, places)
        lines.append(s)
        rate = part("tax")
        rates[rate] = rates.get(rate, Decimal(0)) + s
    cut = exact((d.get("discount") or {}).get("percent") or 0, "discount")
    offs = {r: cents(b * cut / 100, places) for r, b in rates.items()}
    base = {r: b - offs[r] for r, b in rates.items()}
    if d.get("prices_include_tax"):
        tax = {r: cents(b * r / (100 + r), places) for r, b in base.items()}
        net, total = {r: base[r] - tax[r] for r in base}, sum(base.values())
    else:
        tax, net = {r: cents(b * r / 100, places) for r, b in base.items()}, base
        total = sum(base.values()) + sum(tax.values())
    paid = [cents(exact(p["amount"], "paid"), places) for p in d.get("paid") or []]
    return {"lines": lines, "off": sum(offs.values()), "net": net, "tax": tax, "total": total, "paid": paid, "left": total - sum(paid), "places": places}


def money(x, d):
    text = f"{x:,.{max(int(d.get('decimals', 2)), -x.as_tuple().exponent)}f}"  # a price like 0.1234 keeps its places
    return text.translate(str.maketrans(",.", ".,")) if d.get("comma") == "," else text


def number(x, d):
    text = f"{Decimal(str(x)).normalize():f}"
    return text.replace(".", ",") if d.get("comma") == "," else text


def missing(d):
    kind, need = d.get("kind"), []
    for key, words in {"number": "a number", "date": "the date", "currency": "the currency"}.items():
        need += [] if d.get(key) else [words]
    need += [f"{w} of the {who}" for who in ("seller", "buyer") for w, key in (("the name", "name"), ("the address", "lines"))
             if not d.get(who, {}).get(key) and not (who == "buyer" and kind == "receipt")]
    if kind == "invoice":
        need += [w for key, w in (("delivered", "the day of delivery or work"), ("due", "the day to pay by"), ("pay", "how to pay")) if not d.get(key)]
    taxed = any(Decimal(str(i.get("tax") or 0)) for i in d["items"])
    need += [f'what line {n} is for: "text"' for n, i in enumerate(d["items"], 1) if not i.get("text")]
    need += ["the seller's tax number"] if taxed and not d["seller"].get("tax_id") else []
    need += ['"no_tax_reason": why a line has no tax (ask the tax office for the right sentence)'] if any(not Decimal(str(i.get("tax") or 0)) for i in d["items"]) and not d.get("no_tax_reason") else []
    need += ["which invoice this credit note is for"] if kind == "credit note" and not d.get("refers_to") else []
    return need + (["until when the offer is valid"] if kind == "offer" and not d.get("valid_until") else [])


CSS = """@page{size:PAPER;margin:18mm 18mm 20mm;@bottom-right{content:"TITLE, PAGE " counter(page) " OF " counter(pages);font:8.5pt system-ui,sans-serif;color:#66707c}}
*{box-sizing:border-box}body{font:10.5pt/1.45 "Inter","Segoe UI",system-ui,sans-serif;color:#1b2430;margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}
header{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;padding-bottom:14px;border-bottom:2px solid COLOR}header img{height:18mm;max-width:70mm;object-fit:contain;object-position:left;display:block}
header b{font-size:15pt;color:COLOR}address{font-style:normal;color:#505b68;font-size:9.5pt;text-align:right;flex:none;max-width:50%}.two{display:flex;justify-content:space-between;gap:32px;margin:11mm 0 9mm}
small{color:#66707c;font-size:9pt;display:block}dl{display:grid;grid-template-columns:auto auto;gap:3px 18px;margin:0;align-content:start}dt{color:#66707c}dd{margin:0;text-align:right;font-weight:600}
h1{font-size:22pt;line-height:1.2;margin:0 0 5mm;color:COLOR}table{width:100%;border-collapse:collapse}thead{display:table-header-group}tr{break-inside:avoid}
th{font-size:9pt;font-weight:600;color:#505b68;text-align:left;border-bottom:1.2px solid #1b2430;padding:0 0 6px}td{padding:8px 0;border-bottom:1px solid #dfe3e8;vertical-align:top}
.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;padding-left:14px}.sums{width:112mm;max-width:100%;margin:5mm 0 0 auto;break-inside:avoid}.sums td{border:0;padding:3px 0}
.sums .big td{font-weight:700;font-size:13pt;border-top:1.6px solid COLOR;padding-top:7px}.end{break-inside:avoid;margin-top:10mm;padding:4mm 5mm;background:#f4f5f7;border-left:3px solid COLOR}.end b{display:block}p{margin:5mm 0 0}
.draft{position:fixed;top:38%;left:0;right:0;text-align:center;font-size:110pt;font-weight:800;color:#c2281a;opacity:.13;transform:rotate(-24deg);pointer-events:none}
@media screen{html{background:#e6e8eb}body{background:#fff;max-width:210mm;margin:24px auto;padding:18mm;box-shadow:0 2px 18px #0002;position:relative}}
@media screen and (max-width:640px){body{margin:0;padding:20px 16px}header,.two{flex-direction:column;gap:14px}address{text-align:left;max-width:none}dl{width:100%}.n{padding-left:8px}.draft{font-size:70pt}}"""


def page(d, r, draft, folder):
    e, w, m = lambda x: html.escape(str(x)), {**WORDS, **d.get("words", {})}, lambda x: money(x, d)
    title, seller, buyer = w.get("title") or KINDS[d["kind"]], d["seller"], d.get("buyer", {})
    logo = Path(folder, d["logo"]) if d.get("logo") else None
    if logo and (logo.suffix.lower() not in TYPES or not logo.is_file()):
        raise ValueError(f'the logo {d["logo"]} is not next to the JSON, or is no PNG, JPG, SVG or WEBP')
    mark = f'<img alt="{e(seller["name"])}" src="data:{TYPES[logo.suffix.lower()]};base64,{base64.b64encode(logo.read_bytes()).decode()}">' if logo else f'<b>{e(seller["name"])}</b>'
    who = lambda p: "<br>".join(e(x) for x in p.get("lines", []) + ([f'{w["taxid"]}: {p["tax_id"]}'] if p.get("tax_id") else []) + p.get("contact", []))
    facts = [("number", "number"), ("date", "date"), ("delivered", "delivered"), ("due", "due"), ("valid", "valid_until"), ("refers", "refers_to")]
    whom = f'<small>{w["to"]}</small><b>{e(buyer["name"])}</b><br>{who(buyer)}' if buyer.get("name") else ""
    rows = ""
    for i, s in zip(d["items"], r["lines"]):
        off = f' <span data-off="{e(i["discount"])}">(\u2212{e(number(i["discount"], d))} % {w["off"]})</span>' if Decimal(str(i.get("discount") or 0)) else ""
        rows += (f'<tr class="line"><td>{e(i.get("text", ""))}{off}{"<small>" + e(i["note"]) + "</small>" if i.get("note") else ""}<td class="n"><span class="q">{number(i["qty"], d)}</span> {e(i.get("unit") or "")}'
                 f'<td class="n p">{m(Decimal(str(i["price"])))}<td class="n t">{number(i.get("tax") or 0, d)} %<td class="n s">{m(s)}</tr>\n')
    sums = lambda cls, text, x: f'<tr class="{cls}"><td>{e(text)}<td class="n">{x}</tr>\n'
    out = sums("all", w["sum"], m(sum(r["lines"]))) + sums("cut", f'{d["discount"].get("text", "")} (\u2212{number(d["discount"]["percent"], d)} %)', "\u2212" + m(r["off"])) if r["off"] else ""
    taxes = "".join(sums("tax", w["within" if d.get("prices_include_tax") else "taxof"].format(rate=number(t, d), base=m(r["net"][t])), m(x)) for t, x in r["tax"].items() if t)
    out += ("" if d.get("prices_include_tax") else sums("net", w["net"], m(sum(r["net"].values()))) + taxes) + sums("big total", w["back" if d["kind"] == "credit note" else "gross"], f'{e(d["currency"])} {m(r["total"])}')
    out += taxes if d.get("prices_include_tax") else ""
    if r["paid"]:
        out += "".join(sums("paid", p["text"], "\u2212" + m(x)) for p, x in zip(d["paid"], r["paid"])) + sums("big left", w["left"], f'{e(d["currency"])} {m(r["left"])}')
    name = f'{title} {d.get("number", "")}'.strip()
    css = CSS.replace("PAPER", re.sub(r"[^\w .]", "", d.get("paper", "A4"))).replace("COLOR", re.sub(r"[^#\w]", "", d.get("color", "#1f5a68"))).replace("TITLE", re.sub(r'["\\<>]', "", name)).replace("PAGE", w["page"]).replace(" OF ", f' {w["of"]} ')
    pay = f'<div class="end"><b>{w["refund" if d["kind"] == "credit note" else "pay"]}</b>{"<br>".join(e(x.replace("{number}", d.get("number", ""))) for x in d["pay"])}</div>' if d.get("pay") else ""
    notes = "".join(f"<p>{e(n)}</p>" for n in ([d["no_tax_reason"]] if d.get("no_tax_reason") else []) + d.get("notes", []))
    return (f'<!doctype html><html lang="{e(d.get("language", "en"))}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(name)}</title><style>{css}</style>'
            f'{"<div class=draft>DRAFT</div>" if draft else ""}<header><div>{mark}</div><address>{"<b style=font-size:inherit>" + e(seller["name"]) + "</b><br>" if logo else ""}{who(seller)}</address></header>'
            f'<div class="two"><div>{whom}</div><dl>{"".join(f"<dt>{w[k]}<dd>{e(d[v])}" for k, v in facts if d.get(v))}</dl></div>'
            f'<h1>{e(name)}</h1><table><thead><tr><th>{w["what"]}<th class="n">{w["qty"]}<th class="n">{w["price"]}<th class="n">{w["tax"]}<th class="n">{w["sum"]}</thead>\n{rows}</table>'
            f'<table class="sums">\n{out}</table><p><small>{e(w["amounts"].format(currency=d["currency"]))}</small></p>{pay}{notes}</html>')


def prove(text, d):
    """Works from the numbers printed on the page, with whole cents and fractions. -> list of faults"""
    comma, unit, faults = d.get("comma") == ",", 10 ** int(d.get("decimals", 2)), []
    val = lambda s: Fraction((s.replace(".", "").replace(",", ".") if comma else s.replace(",", "")).strip(" %"))
    rnd = lambda f: (2 * abs(f) * unit + 1) // 2 * (1 if f >= 0 else -1)
    one = lambda cls: [int(val(re.sub(r"[^\d.,-]", "", x.replace("\u2212", "-"))) * unit) for x in re.findall(rf'<tr class="{cls}"><td>.*?<td class="n">(.*?)</tr>', text)]
    groups = {}
    for row in re.findall(r'<tr class="line">(.*?)</tr>', text, re.S):
        q, p, t, s = (val(re.search(rf'class="{k}">(.*?)(?:</span>|<|$)', row)[1]) for k in ("q", "n p", "n t", "n s"))
        off = Fraction((re.search(r'data-off="(.*?)"', row) or [0, "0"])[1])
        if rnd(q * p * (1 - off / 100)) != s * unit:
            faults.append(f"a line does not multiply: {re.sub('<.*?>', ' ', row)}")
        groups[t] = groups.get(t, 0) + int(s * unit)
    share = Fraction(str((d.get("discount") or {}).get("percent") or 0)) / 100
    cut = {t: rnd(Fraction(b, unit) * share) for t, b in groups.items()}
    left = {t: b - cut[t] for t, b in groups.items()}
    inside = bool(d.get("prices_include_tax"))
    tax = {t: rnd(Fraction(b, unit) * (t / (100 + t) if inside else t / 100)) for t, b in left.items()}
    total = sum(left.values()) + (0 if inside else sum(tax.values()))
    for name, printed, want in (("discount", -sum(one("cut")), sum(cut.values())), ("tax", sorted(one("tax")), sorted(x for t, x in tax.items() if t)), ("total", one("big total"), [total]),
                                ("sum without tax", one("net"), [] if inside else [sum(left.values())]), ("still to pay", one("big left"), [total + sum(one("paid"))] if one("paid") else [])):
        if printed != want:
            faults.append(f"{name}: printed {printed}, worked out {want} (smallest coins)")
    return faults


def register(out, d, r):
    """One line for each number. A used number with other content is refused; a hole in the row is told."""
    safe = lambda x: "'" + str(x) if str(x)[:1] in "=+-@\t\r" else str(x)  # a spreadsheet must not take a name for a formula
    book, line = out / "register.csv", [d["kind"], *(safe(x) for x in (d["number"], d["date"], d.get("buyer", {}).get("name", ""))), str(r["total"]), safe(d["currency"])]
    rows = list(csv.reader(book.open(encoding="utf-8", newline=""))) if book.exists() else []
    same = [x for x in rows if x[:2] == line[:2]]
    if same:
        return [] if same[0] == line else [f"number {d['number']} is used already for {same[0][3]}, {same[0][4]}. Take the next one; to mend a sent invoice make a credit note. Never sent? Then take its line out of register.csv."]
    tail = lambda s: (re.sub(r"\d+$", "", s), int(re.search(r"\d+$", s)[0])) if re.search(r"\d+$", s) else (s, 0)
    before = [tail(x[1])[1] for x in rows if x[0] == d["kind"] and tail(x[1])[0] == tail(d["number"])[0]]
    if before and tail(d["number"])[1] != max(before) + 1:
        print(f"LOOK  the last number was {max(before)}: is the hole or the step back meant?")
    with book.open("a", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(line)
    return []


def make(out, d, folder="."):
    if d.get("kind") not in KINDS or not d.get("items"):
        return ['"kind" must be one of ' + ", ".join(KINDS) + ', and "items" must not be empty']
    d = {"currency": "", **d, "number": str(d.get("number") or ""), "seller": {"name": "", **d.get("seller", {})}}
    r, need = work_out(d), missing(d)
    text = page(d, r, bool(need), folder)
    out.mkdir(parents=True, exist_ok=True)
    faults = prove(text, d) or ([] if need else register(out, d, r))
    if not faults:
        file = out / f"{d['kind'].replace(' ', '-')}-{re.sub(r'[^A-Za-z0-9_-]+', '-', d.get('number') or 'x')}{'-DRAFT' if need else ''}.html"
        file.write_text(text, "utf-8")
        finish(file)
        print(f"sums proved: total {money(r['total'], d)} {d['currency']}" + (f", still to pay {money(r['left'], d)}" if r["paid"] else ""))
    return faults + ["missing, so it is a DRAFT: " + n for n in need]


def demo(out):
    out = out / "invoice-demo"  # its own folder: the real register is never touched
    (out / "register.csv").unlink(missing_ok=True)
    problems = make(out, EXAMPLE)
    r, rnd = work_out(EXAMPLE), random.Random(7)
    # by hand: 266.70 + 168.00 = 434.70, less 3 % (13.04) = 421.66, tax 84.33; 80.19 less 2.41 = 77.78, tax 7.78
    right = [str(x) for x in (r["off"], sum(r["net"].values()), sum(r["tax"].values()), r["total"], r["left"])] == ["15.45", "499.44", "92.11", "591.55", "491.55"]
    bad = 0
    for n in range(300):
        d = json.loads(json.dumps(EXAMPLE))
        d.update(decimals=rnd.choice([0, 2, 2, 3]), comma=rnd.choice(".,"), prices_include_tax=rnd.random() < 0.4, discount={"text": "x", "percent": rnd.choice([0, 2.5, 3, 12])})
        d["items"] = [{"text": "x", "qty": str(Decimal(rnd.randint(1, 9999)) / rnd.choice([1, 4, 100])), "price": str(Decimal(rnd.randint(1, 99999)) / 10 ** rnd.randint(0, d["decimals"] + 1)),
                       "tax": rnd.choice([0, 5, 5.5, 7, 10, 19, 20]), "discount": rnd.choice([0, 0, 5, 33])} for _ in range(rnd.randint(1, 12))]
        bad += bool(prove(page(d, work_out(d), False, "."), d))
    text = page(EXAMPLE, r, False, ".")
    caught = prove(text.replace("591.55", "591.56"), EXAMPLE) and prove(text.replace(">266.70<", ">267.70<"), EXAMPLE)
    again = {**EXAMPLE, "buyer": {"name": "Other", "lines": ["x"]}}
    tests = {"example is clean": not problems, "example is the same as by hand": right, "300 random invoices proved": not bad, "one wrong cent is caught": bool(caught),
             "a used number is refused": bool(register(out, again, r)), "a hole is a draft": bool(missing({**EXAMPLE, "delivered": ""}))}
    for name, ok in tests.items():
        print("ok   " if ok else "WRONG", name)
    return all(tests.values())


def main(a):
    if a == ["example"]:
        print(json.dumps(EXAMPLE, indent=1, ensure_ascii=False))
    elif len(a) == 2 and a[0] == "demo":
        Path(a[1]).mkdir(parents=True, exist_ok=True)
        return 0 if demo(Path(a[1])) else 1
    elif len(a) == 2:
        problems = make(Path(a[0]), json.loads(Path(a[1]).read_text("utf-8")), Path(a[1]).parent)
        print("\n".join(problems) or "nothing missing")
        return 1 if problems else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as problem:
        sys.exit(in_plain_words(problem))
