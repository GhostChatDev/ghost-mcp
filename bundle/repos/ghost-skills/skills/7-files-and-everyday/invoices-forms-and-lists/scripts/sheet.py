#!/usr/bin/env python3
"""A checklist, a booking list, a menu or a certificate from JSON as a page ready to print.

  python3 sheet.py example KIND        prints an example JSON; KIND: checklist, bookings, menu, certificate
  python3 sheet.py OUT sheet.json      writes OUT/<name>.html, and the PDF if a browser is there
  python3 sheet.py demo OUT            makes all four, checks them

checklist: groups of points with a box; "who" and "when" get lines to write on.
bookings:  sorted by day and time; two bookings of one place at one time are found, and too many guests.
           Other language: "days" (7 names), "months" (12 names), "guests_word".
menu:      groups with prices, what is in it (allergens) with its key at the foot; every price must be a number.
           Other language: "prices_word", "language".
certificate: only what the giver confirms; without a giver and a reason it stays a DRAFT.
"""
import html, json, re, sys, unicodedata
from datetime import datetime
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True  # writes only into OUT
from page_to_pdf import finish, in_plain_words

e = lambda x: html.escape(str(x))
BASE = """@page{size:PAPER;margin:MARGIN}*{box-sizing:border-box}
body{font:11pt/1.45 "Inter","Segoe UI",system-ui,sans-serif;color:#1b2430;margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}
h1{font-size:25pt;line-height:1.15;margin:0;color:COLOR}h2{font-size:13.5pt;margin:8mm 0 2mm;color:COLOR;break-after:avoid}.sub{color:#5a6675;margin:1.5mm 0 6mm}
small{color:#5a6675;font-size:9.5pt}table{width:100%;border-collapse:collapse}thead{display:table-header-group}tr,li,.dish{break-inside:avoid}ul{list-style:none;margin:0;padding:0}
@media screen{html{background:#e6e8eb}body{background:#fff;max-width:WIDTH;margin:24px auto;padding:MARGIN;box-shadow:0 2px 18px #0002}}@media screen and (max-width:640px){body{margin:0;padding:20px 16px}}
.draft{position:fixed;top:38%;left:0;right:0;text-align:center;font-size:100pt;font-weight:800;color:#c2281a;opacity:.14;transform:rotate(-20deg)}"""
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
MONTHS = "January February March April May June July August September October November December".split()
EXAMPLES = {
    "checklist": {"kind": "checklist", "title": "Closing the shop", "sub": "Every evening. Tick, then sign.", "color": "#1f5a68", "paper": "A4", "columns": ["Who", "Time"], "sign": "Name and date",
                  "groups": [{"title": "Kitchen", "points": ["Oven off and door open", {"text": "Cooling room shut", "note": "Write the temperature here: ______ \u00b0C"}, "Bins out", "Floor wiped"]},
                             {"title": "Counter", "points": ["Till counted by two people", "Coffee machine rinsed", "Bread that is left goes on the evening list"]},
                             {"title": "Last round", "points": ["Windows shut", "Back door locked", "Lights off, alarm on"]}]},
    "bookings": {"kind": "bookings", "title": "Tables", "sub": "Rosehip Cafe, week of 11 May 2026", "color": "#7a3b2e", "paper": "A4", "columns": ["Time", "Place", "Name", "Guests", "Note"], "minutes": 90, "seats": {"Window": 4, "Garden": 8, "Corner": 2},
                 "bookings": [{"when": "2026-05-15 19:00", "place": "Garden", "name": "Okoro", "guests": 7, "note": "Birthday, cake at 20:30"}, {"when": "2026-05-15 18:00", "place": "Window", "name": "Marrow", "guests": 4, "note": ""},
                              {"when": "2026-05-15 19:30", "place": "Window", "name": "Quill", "guests": 2, "note": "No nuts"}, {"when": "2026-05-16 12:30", "place": "Corner", "name": "Fern", "guests": 2, "note": ""}, {"when": "2026-05-16 13:00", "place": "Garden", "name": "Lindqvist", "guests": 6, "note": "High chair"}]},
    "menu": {"kind": "menu", "title": "Rosehip Cafe", "sub": "Lunch, 12 to 15, Monday to Friday", "color": "#7a3b2e", "paper": "A5", "currency": "\u20ac", "comma": ".", "key": {"a": "wheat", "b": "milk", "c": "egg", "d": "nuts", "e": "celery"}, "foot": "Ask us if you must avoid something. We tell you what is in every dish.",
             "groups": [{"title": "Warm", "points": [{"text": "Tomato soup with basil", "note": "with a slice of our bread", "price": "6.50", "has": "ae"}, {"text": "Potato pancakes", "note": "apple sauce or sour cream", "price": "8.90", "has": "bc"}, {"text": "Pasta with roast pumpkin", "note": "sage, brown butter", "price": "10.50", "has": "abe"}]},
                        {"title": "Sweet", "points": [{"text": "Plum cake", "note": "from the tray, still warm", "price": "4.20", "has": "abc"}, {"text": "Walnut bun", "note": "", "price": "3.10", "has": "abd"}]}]},
    "certificate": {"kind": "certificate", "title": "Certificate", "color": "#1f5a68", "paper": "A4 landscape", "says": "This confirms that", "name": "Lena Marrow", "reason": "took part in the course \u201cBread for beginners\u201d and baked four loaves on her own.",
                    "facts": ["9 and 10 May 2026", "12 hours", "Brookfield"], "giver": "Mill Lane Bakery", "signers": ["Ada Quill, course teacher"], "date": "10 May 2026"}}


def checklist(d):
    out, cols = "", d.get("columns", [])
    for g in d["groups"]:
        out += f'<h2>{e(g["title"])}</h2><table class="c"><thead><tr><th><th>{"".join(f"<th>{e(c)}" for c in cols)}</thead>'
        for p in g["points"]:
            p = p if isinstance(p, dict) else {"text": p}
            out += f'<tr><td><i></i><td>{e(p["text"])}{"<br><small>" + e(p["note"]) + "</small>" if p.get("note") else ""}{"<td><u></u>" * len(cols)}</tr>'
        out += "</table>"
    out += f'<p class="sign"><u></u>{e(d["sign"])}</p>' if d.get("sign") else ""
    css = ("i{display:block;width:5mm;height:5mm;border:1.4px solid #1b2430;border-radius:1mm;margin-top:.3mm}.c td{padding:2.3mm 0;border-bottom:1px solid #dfe3e8;vertical-align:top}.c td:first-child,.c th:first-child{width:10mm}"
           ".c th{text-align:left;font-size:9pt;font-weight:600;color:#5a6675}.c td:nth-child(n+3),.c th:nth-child(n+3){width:27mm;padding-left:4mm}u{display:block;border-bottom:1px solid #8b95a1;height:5mm}.sign{width:75mm;margin:14mm 0 0;font-size:9.5pt;color:#5a6675;break-inside:avoid}")
    return out, css, []


def bookings(d):
    rows, faults, out, day, days, months = [], [] if d["bookings"] else ["there is no booking in the list"], "", None, d.get("days") or DAYS, d.get("months") or MONTHS
    for b in d["bookings"]:
        try:
            rows.append((datetime.strptime(b["when"], "%Y-%m-%d %H:%M"), {**b, "guests": int(b["guests"])}))
        except ValueError:
            faults.append(f'{b["name"]}, left out: "when" must look like 2026-05-15 19:00 and "guests" must be a whole number, not {b["when"]} and {b["guests"]}')
            continue
        most = d.get("seats", {}).get(b["place"])
        if d.get("seats") and most is None:
            faults.append(f'{b["name"]}: there is no place called {b["place"]}')
        elif most and rows[-1][1]["guests"] > most:
            faults.append(f'{b["name"]}: {b["guests"]} guests, but {b["place"]} has {most} seats')
    rows.sort(key=lambda x: (x[0], x[1]["place"]))
    for n, (t, b) in enumerate(rows):
        faults += [f'{b["name"]} and {c["name"]}: both at {b["place"]}, {t:%H:%M} and {u:%H:%M} on {t.date()}' for u, c in rows[n + 1:] if c["place"] == b["place"] and (u - t).total_seconds() < d.get("minutes", 90) * 60]
        if t.date() != day:
            guests = sum(c["guests"] for u, c in rows if u.date() == t.date())
            out += ("</table>" if day else "") + f'<h2>{e(days[t.weekday()])}, {t.day} {e(months[t.month - 1])} <small>{guests} {e(d.get("guests_word", "guests"))}</small></h2><table class="b"><thead><tr>{"".join(f"<th>{e(c)}" for c in d["columns"])}</thead>'
            day = t.date()
        out += f'<tr><td><b>{t:%H:%M}</b><td>{e(b["place"])}<td>{e(b["name"])}<td>{e(b["guests"])}<td>{e(b.get("note", ""))}</tr>'
    css = ".b{table-layout:fixed}.b th{text-align:left;font-size:9pt;color:#5a6675;padding:0 3mm 1.5mm 0;border-bottom:1.2px solid #1b2430}.b td{padding:2.4mm 3mm 2.4mm 0;border-bottom:1px solid #dfe3e8;vertical-align:top}.b th:nth-child(1){width:15%}.b th:nth-child(2){width:18%}.b th:nth-child(3){width:23%}.b th:nth-child(4){width:14%}"
    return out + ("</table>" if day else ""), css, faults


def menu(d):
    out, faults, used = "", [], set()
    for g in d["groups"]:
        out += f'<h2>{e(g["title"])}</h2>'
        for p in g["points"]:
            has = p.get("has", "")
            used |= set(has)
            if not re.fullmatch(r"\d+(\.\d{1,2})?", str(p.get("price", ""))):
                faults.append(f'{p["text"]}: the price "{p.get("price", "")}" is not a number like 6.50')
                continue
            price = f'{Decimal(str(p["price"])):.2f}'.replace(".", d.get("comma", "."))
            out += f'<div class="dish"><b>{e(p["text"])}{"<sup>" + e(",".join(has)) + "</sup>" if has else ""}</b><span></span><b>{price}</b>{"<small>" + e(p["note"]) + "</small>" if p.get("note") else ""}</div>'
    key = d.get("key", {})
    faults += [f'the letter "{x}" stands at a dish and has no meaning in "key"' for x in sorted(used - set(key))]
    faults += [] if used else ["no dish says what is in it: many countries ask for that, check the rule"]
    foot = "<br>".join(filter(None, [f'{e(d.get("prices_word", "All prices in"))} {e(d.get("currency", ""))}', ", ".join(f"<b>{e(k)}</b> {e(v)}" for k, v in key.items() if k in used), e(d.get("foot", ""))]))
    css = ".dish{display:grid;grid-template-columns:auto 1fr auto;align-items:baseline;gap:0 2.5mm;margin:0 0 3.2mm}.dish b{font-weight:600}.dish span{border-bottom:1.5px dotted #aab2bc}.dish small{grid-column:1/-1}sup{font-weight:400;font-size:7.5pt;color:#5a6675;margin-left:1mm;line-height:0}.foot{margin-top:8mm;padding-top:3mm;border-top:1px solid #cfd5dc;font-size:8.5pt;color:#5a6675;break-inside:avoid}h1,.sub{text-align:center}"
    return out + f'<p class="foot">{foot}</p>', css, faults


def certificate(d):
    faults = [f"missing: {w}" for w, k in (("the name", "name"), ("what is confirmed", "reason"), ("who gives it", "giver"), ("who signs", "signers"), ("the date", "date")) if not d.get(k)]
    facts = "<b>\u00b7</b>".join(f"<span>{e(f)}</span>" for f in d.get("facts", []))
    signs = "".join(f"<div><u></u>{e(s)}</div>" for s in d.get("signers", []))
    out = (f'<main><h1>{e(d["title"])}</h1><p>{e(d.get("says", ""))}</p><p class="name">{e(d.get("name", ""))}</p><p class="why">{e(d.get("reason", ""))}</p>'
           f'<p class="facts">{facts}</p><footer><div>{e(d.get("giver", ""))}<br>{e(d.get("date", ""))}</div>{signs}</footer></main>')
    css = ("main{border:1.6px solid COLOR;outline:.6px solid COLOR;outline-offset:-3mm;height:181mm;padding:20mm 24mm 14mm;text-align:center;display:flex;flex-direction:column;align-items:center}main p{margin:0}h1{font-size:38pt;margin:auto 0 9mm}"
           ".name{font-size:31pt;font-weight:700;margin:5mm 0!important;line-height:1.2}.why{font-size:14pt;max-width:165mm;text-wrap:balance}.facts{color:#5a6675;margin-top:7mm!important}.facts b{margin:0 3mm}.facts span{white-space:nowrap}footer{margin-top:auto;width:100%;display:flex;justify-content:space-between;align-items:flex-end;gap:20mm;text-align:left;font-size:10.5pt}"
           "footer u{display:block;width:70mm;border-bottom:1px solid #1b2430;margin-bottom:2mm}@media screen and (max-width:640px){main{height:auto;padding:32px 20px}h1{font-size:28pt}.name{font-size:24pt}footer{flex-direction:column;align-items:center;gap:32px;margin-top:40px;text-align:center}}")
    return out, css, faults


MAKERS = {"checklist": checklist, "bookings": bookings, "menu": menu, "certificate": certificate}


def make(out, d):
    if d.get("kind") not in MAKERS:
        return ['"kind" must be one of ' + ", ".join(MAKERS)]
    body, css, faults = MAKERS[d["kind"]](d)
    wide, paper = d["kind"] == "certificate", d.get("paper", "A4")
    css = (BASE + css).replace("PAPER", re.sub(r"[^\w .]", "", paper)).replace("MARGIN", "14mm" if wide or paper == "A5" else "18mm").replace("WIDTH", "297mm" if wide else "148mm" if paper == "A5" else "210mm").replace("COLOR", re.sub(r"[^#\w]", "", d.get("color", "#1f5a68")))
    head = "" if wide else f'<h1>{e(d["title"])}</h1><p class="sub">{e(d.get("sub", ""))}</p>'
    draft = '<div class="draft">DRAFT</div>' if faults else ""
    out.mkdir(parents=True, exist_ok=True)
    name = f'{d["kind"]}-{d.get("name") or d["title"]}'.lower().translate(str.maketrans({"\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue", "\u00df": "ss", "\u00f8": "o", "\u0142": "l"}))
    name = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode())[:70].strip("-")  # plain letters: some browsers and mail programs trip over others
    (out / f"{name}.html").write_text(f'<!doctype html><html lang="{e(d.get("language", "en"))}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(d["title"])}</title><style>{css}</style>{draft}{head}{body}</html>', "utf-8")
    finish(out / f"{name}.html")
    return faults


def demo(out):
    clean = [f for d in EXAMPLES.values() for f in make(out, d)]
    b, m, c = (json.loads(json.dumps(EXAMPLES[k])) for k in ("bookings", "menu", "certificate"))
    b["bookings"][2].update(when="2026-05-15 19:00", guests=9)
    m["groups"][0]["points"][0].update(price="six", has="z")
    c["giver"] = ""
    found = [len(bookings(b)[2]), len(menu(m)[2]), len(certificate(c)[2])]
    good = not clean and found == [2, 2, 1]
    print("ok    four clean pages; double booking, too many guests, a wrong price, a letter without meaning and a missing giver are found" if good else f"WRONG {clean} {found}")
    return good


def main(a):
    if len(a) == 2 and a[0] == "example" and a[1] in EXAMPLES:
        print(json.dumps(EXAMPLES[a[1]], indent=1, ensure_ascii=False))
    elif len(a) == 2 and a[0] == "demo":
        return 0 if demo(Path(a[1])) else 1
    elif len(a) == 2 and a[0] != "example":
        faults = make(Path(a[0]), json.loads(Path(a[1]).read_text("utf-8")))
        print("\n".join(faults) or "nothing missing")
        return 1 if faults else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as problem:
        sys.exit(in_plain_words(problem))
